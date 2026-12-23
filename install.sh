#!/usr/bin/env bash
# my-kde: install, update or remove the theme. Same command for first install and updates.
#
#   ./install.sh                    build + install/update every user component + apply
#   ./install.sh colors plasma      only the named components
#   ./install.sh --dry-run          show what would happen, touch nothing
#   ./install.sh --no-apply         install files, do not change the active theme
#   ./install.sh --light            switch to the light variant (--dark back); remembered, so a plain
#                                   ./install.sh keeps the variant last chosen
#   ./install.sh --accent=blue      switch to one of macOS's accent colours (blue, purple, pink, red,
#                                   orange, yellow, green, graphite); remembered
#   ./install.sh --layout           also replace the panel layout (backs up the old one)
#   ./install.sh --task-bar         add a bar with the open apps at the bottom (--no-task-bar removes it)
#   ./install.sh --system           also theme the login screen (asks for sudo once)
#   ./install.sh --uninstall        remove what was installed, restore previous settings
#                                   (with --system: the login screen too)
#   ./install.sh --doctor           check the installed theme after a Fedora or Plasma update,
#                                   change nothing; exits 1 when something needs attention
#   ./install.sh --list             list components
#
# Everything goes to ~/.local/share and ~/.config. Every file written is recorded in
# ~/.local/state/my-kde/manifest; every setting changed is backed up first in
# ~/.local/state/my-kde/backup so --uninstall can put it back.

set -Eeuo pipefail

NAME="my-kde"
LNF_ID="org.mykde.desktop"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD="$REPO/build"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/$NAME"
MANIFEST="$STATE/manifest"
BACKUP="$STATE/backup"

ALL_COMPONENTS=(fonts colors plasma decoration appstyle icons cursors gtk konsole kate vscode jetbrains apps wallpaper plasmoids switcher dolphin lookandfeel settings follow)

DRY_RUN=0
APPLY=1
LAYOUT=0
TASK_BAR=""
SYSTEM=0
UNINSTALL=0
DOCTOR=0
RESTART_SHELL=0   # set when widget code or the application style changed: the shell loads them only at start
ORDER_ASKED=0     # set when a bar script left a myKdeOrder: written with the shell stopped, at the end
VARIANT=""      # dark | light; empty: the one last applied (STATE/variant), else dark
ACCENT=""       # one of Ubuntu's accents; empty: the one last applied (STATE/accent), else the default
WANTED=()

# ------------------------------------------------------------------ output

if [[ -t 1 ]]; then
    C_DIM=$'\e[2m'; C_BLUE=$'\e[34m'; C_GREEN=$'\e[32m'; C_YELLOW=$'\e[33m'; C_RED=$'\e[31m'; C_OFF=$'\e[0m'
else
    C_DIM=""; C_BLUE=""; C_GREEN=""; C_YELLOW=""; C_RED=""; C_OFF=""
fi
CURRENT="setup"
step()  { printf '%s==>%s %-11s %s\n' "$C_BLUE" "$C_OFF" "$CURRENT" "$*"; }
ok() {
    local msg="$*"
    (( DRY_RUN )) && [[ "$msg" == applied* ]] && msg="would apply"
    printf '%s==>%s %-11s %s%s%s\n' "$C_BLUE" "$C_OFF" "$CURRENT" "$C_GREEN" "$msg" "$C_OFF"
}
warn()  { printf '%swarn%s  %-11s %s\n' "$C_YELLOW" "$C_OFF" "$CURRENT" "$*" >&2; }
die()   { printf '%sfail%s  %-11s %s\n' "$C_RED" "$C_OFF" "$CURRENT" "$*" >&2; exit 1; }
trap 'printf "%sfail%s  %-11s stopped at line %s: %s\n" "$C_RED" "$C_OFF" "$CURRENT" "$LINENO" "$BASH_COMMAND" >&2' ERR

# run a command, or only print it in --dry-run
run() {
    if (( DRY_RUN )); then
        printf '%s      would run: %s%s\n' "$C_DIM" "$*" "$C_OFF" >&2
    else
        "$@"
    fi
}

# ------------------------------------------------------------------ the shell and the follower

# Whatever stops the desktop shell or holds the follower goes through these, and the EXIT trap
# below puts both back on every way out (an error, die, Ctrl+C): an install that failed half-way
# left the desktop with no bar, or the follower off until the next login. systemd refuses a fourth
# start of plasmashell within a minute (StartLimitBurst=3), so every start clears that count first,
# and one run starts it at most twice (the end of the run, and the tray's bell with --layout).
SHELL_STOPPED=0
FOLLOW_HELD=0
shell_stop() {
    run systemctl --user stop plasma-plasmashell.service
    (( DRY_RUN )) || SHELL_STOPPED=1
}
shell_start() {
    run systemctl --user reset-failed plasma-plasmashell.service >/dev/null 2>&1 || true
    run systemctl --user start plasma-plasmashell.service
    (( DRY_RUN )) && return 0
    SHELL_STOPPED=0
    local _
    for _ in $(seq 30); do   # up to 15 s, until it answers (what follows may talk to it)
        "$QDBUS" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1 && return 0
        sleep 0.5
    done
    warn "the desktop shell did not answer within 15 s"
}
follow_hold() {
    (( DRY_RUN )) && return 0
    systemctl --user stop my-kde-follow.path >/dev/null 2>&1 || true
    FOLLOW_HELD=1
}
follow_release() {
    (( FOLLOW_HELD )) || return 0
    FOLLOW_HELD=0
    [[ -e "$CONF/systemd/user/my-kde-follow.path" ]] || return 0
    systemctl --user start my-kde-follow.path >/dev/null 2>&1 \
        || warn "the follower did not start (systemctl --user start my-kde-follow.path)"
}
on_exit() {
    local rc=$?
    trap - ERR
    if (( SHELL_STOPPED )); then
        printf '%swarn%s  %-11s the run stopped with the desktop shell down: starting it again\n' "$C_YELLOW" "$C_OFF" "$CURRENT" >&2
        systemctl --user reset-failed plasma-plasmashell.service >/dev/null 2>&1 || true
        systemctl --user start plasma-plasmashell.service >/dev/null 2>&1 \
            || printf '%sfail%s  %-11s the shell did not start: systemctl --user start plasma-plasmashell.service\n' "$C_RED" "$C_OFF" "$CURRENT" >&2
        SHELL_STOPPED=0
    fi
    follow_release
    exit "$rc"
}
trap on_exit EXIT
trap 'exit 130' INT TERM

# ------------------------------------------------------------------ args

usage() { sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; }

for arg in "$@"; do
    case "$arg" in
        --dry-run)   DRY_RUN=1 ;;
        --no-apply)  APPLY=0 ;;
        --layout)    LAYOUT=1 ;;
        --task-bar)    TASK_BAR=add ;;
        --no-task-bar) TASK_BAR=remove ;;
        --dock|--no-dock) die "the dock is gone from my-kde (2026-12-21); ./install.sh removes an old one by itself" ;;
        --system)    SYSTEM=1 ;;
        --uninstall) UNINSTALL=1 ;;
        --doctor)    DOCTOR=1 ;;
        --light)     VARIANT=light ;;
        --dark)      VARIANT=dark ;;
        --accent=*)  ACCENT="${arg#--accent=}" ;;
        --list)      printf '%s\n' "${ALL_COMPONENTS[@]}"; exit 0 ;;
        -h|--help)   usage; exit 0 ;;
        -*)          die "unknown option: $arg (see --help)" ;;
        *)           WANTED+=("$arg") ;;
    esac
done
if (( ${#WANTED[@]} == 0 )); then WANTED=("${ALL_COMPONENTS[@]}"); fi
for w in "${WANTED[@]}"; do
    [[ " ${ALL_COMPONENTS[*]} " == *" $w "* ]] || die "unknown component: $w (see --list)"
done

# ------------------------------------------------------------------ preflight

QDBUS=""
PLASMA_VER=""
preflight() {
    CURRENT="preflight"
    local missing=()
    for cmd in python3 kwriteconfig6 kreadconfig6 kpackagetool6 plasma-apply-colorscheme \
               plasma-apply-desktoptheme plasma-apply-wallpaperimage fc-cache; do
        command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd")
    done
    (( ${#missing[@]} == 0 )) || die "missing commands: ${missing[*]}"
    QDBUS="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
    [[ -n "$QDBUS" ]] || die "no qdbus found (qdbus6 / qdbus-qt6); on Fedora: sudo dnf install qt6-qttools"
    local ver
    # offscreen: without it, a shell with no session (ssh, a TTY) makes plasmashell abort while
    # looking for a display, and Plasma then shows a "plasmashell crashed" notification
    ver="$(QT_QPA_PLATFORM=offscreen plasmashell --version 2>/dev/null | awk '{print $2}')" || true
    [[ "${ver%%.*}" == "6" ]] || die "needs Plasma 6, found: ${ver:-none}"
    PLASMA_VER="$ver"
    step "Plasma $ver, ${XDG_SESSION_TYPE:-unknown} session"
    local d found=0
    for d in /usr/lib64/qt6/plugins /usr/lib/qt6/plugins /usr/lib/*/qt6/plugins; do
        [[ -e "$d/org.kde.kdecoration3/org.kde.kwin.aurorae.so" ]] && found=1
    done
    (( found )) || warn "Aurorae is not installed, window decoration stays as it is (Fedora: sudo dnf install aurorae)"
    mkdir -p "$STATE"
    touch "$MANIFEST" "$BACKUP"
    [[ -n "$VARIANT" ]] || VARIANT="$(cat "$STATE/variant" 2>/dev/null || echo dark)"
    [[ "$VARIANT" == dark || "$VARIANT" == light ]] || die "unknown variant in $STATE/variant: $VARIANT"
    if [[ -z "$ACCENT" ]]; then
        ACCENT="$(cat "$STATE/accent" 2>/dev/null || echo "$DEFAULT_ACCENT")"
        # the one remembered may be one of Ubuntu's accents, which macOS's replaced (2026-12-21)
        if [[ " ${ACCENTS[*]} " != *" $ACCENT "* ]]; then
            warn "the accent $ACCENT is gone (the theme has macOS's accents now): $DEFAULT_ACCENT instead"
            ACCENT="$DEFAULT_ACCENT"
        fi
    fi
    [[ " ${ACCENTS[*]} " == *" $ACCENT "* ]] || die "unknown accent: $ACCENT (one of: ${ACCENTS[*]})"
    PKG="$(pkg_name "$VARIANT" "$ACCENT")"
    LNF_PKG="$(lnf_name "$VARIANT" "$ACCENT")"
    step "variant: $VARIANT, accent: $ACCENT"
}

# Every variant's packages are installed, each of macOS's accents in dark and light (System
# Settings > Global Theme switches between them); the chosen one ($PKG, $LNF_PKG) is applied.
# Konsole, Kate and the application style follow the variant chosen here. The default accent keeps
# the bare names (my-kde, my-kde-light), the others add theirs (my-kde-blue, my-kde-light-blue).
mapfile -t ACCENTS < <(python3 -c 'import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8"))["accents"]
print(a["default"]); [print(x) for x in a["colors"] if x != a["default"]]' "$REPO/palette/my-kde.json")
DEFAULT_ACCENT="${ACCENTS[0]}"
pkg_name() { local n="$NAME"; [[ "$1" == light ]] && n+="-light"; [[ "$2" == "$DEFAULT_ACCENT" ]] || n+="-$2"; echo "$n"; }
lnf_name() { local n="$LNF_ID"; [[ "$1" == light ]] && n+=".light"; [[ "$2" == "$DEFAULT_ACCENT" ]] || n+=".$2"; echo "$n"; }
PKG="$NAME"
LNF_PKG="$LNF_ID"
PKGS=()
for _a in "${ACCENTS[@]}"; do PKGS+=("$(pkg_name dark "$_a")" "$(pkg_name light "$_a")"); done
all_lnf() { local a; for a in "${ACCENTS[@]}"; do lnf_name dark "$a"; lnf_name light "$a"; done; }

# ------------------------------------------------------------------ files

# install_tree SRC DST: replace DST with SRC, record DST in the manifest
install_tree() {
    local src="$1" dst="$2"
    [[ -e "$src" ]] || die "build output missing: $src"
    if [[ -e "$dst" ]] && diff -rq "$src" "$dst" >/dev/null 2>&1; then
        step "unchanged  ${dst/#$HOME/\~}"
        record "$dst"
        return 0
    fi
    step "write      ${dst/#$HOME/\~}"
    run mkdir -p "$(dirname "$dst")"
    # The new copy is made beside the old one and swapped in with one rename: removed first and
    # copied after, the active colour scheme, Plasma style or icon theme was gone while KWin and
    # running apps could read it, and a failure in between left a part of a package. mv --exchange
    # swaps two names in one step (coreutils 9.5, a filesystem with RENAME_EXCHANGE: btrfs, ext4,
    # xfs); without it a file is still replaced in one rename, a folder in two quick steps.
    local tmp
    tmp="$(dirname "$dst")/.$(basename "$dst").my-kde-new"
    run rm -rf "$tmp"
    run cp -r "$src" "$tmp"
    if [[ ! -e "$dst" && ! -L "$dst" ]]; then
        run mv -T "$tmp" "$dst"
    elif (( ! DRY_RUN )) && mv -T --exchange "$tmp" "$dst" 2>/dev/null; then
        rm -rf "$tmp"   # the old copy, now under the temporary name
    elif [[ -d "$dst" && ! -L "$dst" ]]; then
        run rm -rf "$dst"
        run mv -T "$tmp" "$dst"
    else
        run mv -T -f "$tmp" "$dst"
    fi
    record "$dst"
    CHANGED=1
}

record() {
    (( DRY_RUN )) && return 0
    grep -qxF "$1" "$MANIFEST" 2>/dev/null || printf '%s\n' "$1" >> "$MANIFEST"
}

# ------------------------------------------------------------------ settings

# setcfg FILE GROUP[/SUBGROUP...] KEY VALUE [DEFAULT]   (groups separated by '/')
# An absent key and an empty value are different: an empty value is written. DEFAULT is the
# program's own default for the key: an absent key then counts as DEFAULT, so keys that the
# program strips when they equal its default (KWin does) do not look changed on every run.
setcfg() {
    local file="$1" groups="$2" key="$3" value="$4" default="${5-__UNSET__}"
    local args=() g
    IFS='/' read -r -a gs <<< "$groups"
    for g in "${gs[@]}"; do args+=(--group "$g"); done
    local id="$file|$groups|$key" raw
    raw="$(kreadconfig6 --file "$file" "${args[@]}" --key "$key" --default __UNSET__ 2>/dev/null || echo __UNSET__)"
    if (( ! DRY_RUN )) && ! grep -qF "$id"$'\t' "$BACKUP"; then
        printf '%s\t%s\n' "$id" "$raw" >> "$BACKUP"
    fi
    local cur="$raw"
    [[ "$cur" == "__UNSET__" ]] && cur="$default"
    [[ "$cur" == "$value" ]] && return 0
    run kwriteconfig6 --notify --file "$file" "${args[@]}" --key "$key" "$value"
    CHANGED=1
}

delcfg() {
    local file="$1" groups="$2" key="$3"
    local args=() g
    IFS='/' read -r -a gs <<< "$groups"
    for g in "${gs[@]}"; do args+=(--group "$g"); done
    local old
    old="$(kreadconfig6 --file "$file" "${args[@]}" --key "$key" 2>/dev/null || true)"
    [[ -z "$old" ]] && return 0
    local id="$file|$groups|$key"
    (( DRY_RUN )) || grep -qF "$id"$'\t' "$BACKUP" || printf '%s\t%s\n' "$id" "$old" >> "$BACKUP"
    run kwriteconfig6 --notify --file "$file" "${args[@]}" --key "$key" --delete
}

kwin_reconfigure() { run "$QDBUS" org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true; }
# KWin's reconfigure does not make loaded effects re-read their own groups ([Effect-overview],
# [Effect-blur]); each one has to be told.
kwin_reconfigure_effect() { run "$QDBUS" org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect "$1" >/dev/null 2>&1 || true; }

# ------------------------------------------------------------------ components

c_fonts() {
    install_tree "$BUILD/fonts/$NAME" "$DATA/fonts/$NAME"
    if (( CHANGED )); then run fc-cache -f "$DATA/fonts/$NAME" >/dev/null; fi
    # rendering, through fontconfig so every toolkit draws text the same way
    install_tree "$BUILD/fonts/60-$NAME.conf" "$CONF/fontconfig/conf.d/60-$NAME.conf"
    (( APPLY )) || return 0
    setcfg kdeglobals General XftAntialias "true"
    setcfg kdeglobals General XftHintStyle "hintslight"
    setcfg kdeglobals General XftSubPixel "none"
    local ui
    ui="$(python3 -c 'import json;p=json.load(open("'"$REPO"'/palette/my-kde.json"));f=p["fonts"];print(f["ui"],f["ui_size"],f["small_size"],f["mono"],f["mono_size"],sep="|")')"
    IFS='|' read -r UI_FONT UI_SIZE SMALL_SIZE MONO_FONT MONO_SIZE <<< "$ui"
    local tail=",-1,5,400,0,0,0,0,0,0,0,0,0,0,1"
    setcfg kdeglobals General font "$UI_FONT,$UI_SIZE$tail"
    setcfg kdeglobals General menuFont "$UI_FONT,$UI_SIZE$tail"
    setcfg kdeglobals General toolBarFont "$UI_FONT,$UI_SIZE$tail"
    setcfg kdeglobals General smallestReadableFont "$UI_FONT,$SMALL_SIZE$tail"
    setcfg kdeglobals General fixed "$MONO_FONT,$MONO_SIZE$tail"
    setcfg kdeglobals WM activeFont "$UI_FONT,$UI_SIZE,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"
}

# plasma-apply-colorscheme does nothing for the scheme it believes is active, so step away first.
apply_scheme() {
    local other=BreezeDark
    [[ "$1" == BreezeDark ]] && other=BreezeLight
    run plasma-apply-colorscheme "$other" >/dev/null 2>&1 || true
    run plasma-apply-colorscheme "$1" >/dev/null
}

c_colors() {
    local v
    for v in "${PKGS[@]}"; do install_tree "$BUILD/color-schemes/$v.colors" "$DATA/color-schemes/$v.colors"; done
    (( APPLY )) || return 0
    setcfg kdeglobals General ColorScheme "$PKG" >/dev/null
    delcfg kdeglobals General AccentColor
    delcfg kdeglobals General LastUsedCustomAccentColor
    if (( CHANGED )); then
        apply_scheme "$PKG"
        ok "applied"
    fi
}

# Panel and tray icons are looked up in the Plasma style's icons/<file>.svg first, and a style
# without the file falls back to Plasma's default style (Breeze's drawings) before the icon theme.
# Our style holds an empty file for each of the default style's, so every one comes from the icon
# theme: Yaru. The list is the installed Plasma's, read at install time.
c_plasma() {
    local v tmp f stubs=()
    for f in /usr/share/plasma/desktoptheme/default/icons/*.svg*; do
        [[ -e "$f" ]] && stubs+=("$(basename "${f%.svgz}" .svg)")
    done
    tmp="$(mktemp -d)"
    for v in "${PKGS[@]}"; do
        cp -r "$BUILD/plasma-style/$v" "$tmp/$v"
        mkdir -p "$tmp/$v/icons"
        for f in "${stubs[@]}"; do
            printf '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22"/>\n' > "$tmp/$v/icons/$f.svg"
        done
        install_tree "$tmp/$v" "$DATA/plasma/desktoptheme/$v"
    done
    rm -rf "$tmp"
    (( APPLY )) || return 0
    setcfg plasmarc Theme name "$PKG" >/dev/null
    if (( CHANGED )); then
        run rm -rf "$CACHE"/plasma_theme_"$NAME"* "$CACHE"/plasma-svgelements* "$CACHE"/plasmarc
        run plasma-apply-desktoptheme breeze-dark >/dev/null 2>&1 || true
        run plasma-apply-desktoptheme "$PKG" >/dev/null
        ok "applied"
    fi
    panel_edge
    tray_battery
    menu_bar
    electron_menus
    control_center
    # the order the bar scripts above asked for is written at the end of the run, with the shell
    # stopped once for everything (the one shell restart at the end)
    desktop_markers
    meta_overview
}

# No "+" selection marker on the desktop's icons under the pointer (Dolphin's twin is in dolphinrc).
# The folder view keeps it per desktop; the previous values are saved once for --uninstall.
desktop_markers() {
    (( APPLY )) || return 0
    local js out
    js='var o=[];desktops().forEach(function(d){if(d.type!="org.kde.plasma.folder")return;d.currentConfigGroup=["General"];var v=d.readConfig("selectionMarkers",true);if(v===true||v=="true"){o.push(d.id);d.writeConfig("selectionMarkers",false);}});print(o.join(" "));'
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<turn off desktop selection markers>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>/dev/null || true)"
    [[ -n "$out" ]] || return 0
    [[ -e "$STATE/desktop-markers.orig" ]] || printf '%s\n' "$out" > "$STATE/desktop-markers.orig"
    ok "no selection marker on desktop icons"
}

# Meta alone opens Overview, like GNOME's Activities (2026-12-21, the user: the open windows to click
# and a search for a new program on one key); Overview shows the current desktop's windows and
# searches as you type, and the system menu (the bar's launcher widget) keeps its button and Alt+F1. Plasma 6 binds a lone
# Meta in the global shortcut service inside KWin (Plasma's own launcher holds it by default), not in
# kwinrc's ModifierOnlyShortcuts, which it no longer reads for this. Its keys are a list of key
# sequences of four Qt key codes; qdbus cannot pass that type, gdbus (glib2, which Qt itself
# requires) can. The old keys are saved once for --uninstall.
KEY_META=16777250            # Qt::Key_Meta, alone
KEY_META_W=268435543         # Meta+W, Overview's own
KEY_ALT_F1=150994992         # Alt+F1, Plasma's launcher key, now the system menu's
SC_LAUNCHER="['plasmashell','activate application launcher','','']"
SC_OVERVIEW="['kwin','Overview','','']"
sc_call() { gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel --method "org.kde.KGlobalAccel.$1" "${@:2}"; }
meta_overview() {
    (( APPLY )) || return 0
    command -v gdbus >/dev/null 2>&1 || { warn "gdbus missing (dnf install glib2): Meta still opens the system menu"; return 0; }
    local lcur ocur want_l
    want_l="([([$KEY_ALT_F1, 0, 0, 0],)],)"
    lcur="$(sc_call shortcutKeys "$SC_LAUNCHER" 2>/dev/null)" || { warn "the global shortcut service did not answer: Meta unchanged"; return 0; }
    ocur="$(sc_call shortcutKeys "$SC_OVERVIEW" 2>/dev/null)" || { warn "the global shortcut service did not answer: Meta unchanged"; return 0; }
    if [[ "$lcur" == "$want_l" && "$ocur" == *"[$KEY_META, 0, 0, 0]"* ]]; then return 0; fi
    if (( DRY_RUN )); then run gdbus call "<Meta: Overview, not the system menu>"; return 0; fi
    [[ -e "$STATE/shortcuts.orig" ]] || printf 'launcher\t%s\noverview\t%s\n' "$lcur" "$ocur" > "$STATE/shortcuts.orig"
    # the menu lets go of Meta first, or Overview's claim on it is refused as taken
    sc_call setForeignShortcutKeys "$SC_LAUNCHER" "[([$KEY_ALT_F1,0,0,0],)]" >/dev/null
    sc_call setForeignShortcutKeys "$SC_OVERVIEW" "[([$KEY_META_W,0,0,0],),([$KEY_META,0,0,0],)]" >/dev/null
    ok "Meta opens Overview (the system menu: its button and Alt+F1)"
}

# The my-kde bar sits on the top edge, not floating (2026-12-15, the user: no floating; it floated
# from 2026-12-11). Applies to any panel holding our clock
# (the panels --layout made, or one the user built with it). The previous value is saved once, so
# --uninstall can put it back.
panel_edge() {
    (( APPLY )) || return 0
    local js out
    js='var o=[];panels().forEach(function(p){if(p.widgets("org.mykde.clockdrawer").length){o.push(p.id+"="+(p.floating?1:0));p.floating=false;}});print(o.join(" "));'
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<fix the my-kde bar to the edge>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>/dev/null || true)"
    [[ -n "$out" ]] || return 0
    [[ -e "$STATE/panel-floating.orig" ]] || printf '%s\n' "$out" > "$STATE/panel-floating.orig"
    [[ "$out" == *"=1"* ]] && ok "the bar sits on the top edge now"
    return 0
}

# The battery always in the bar (2026-12-15, the user asked): Plasma hides it behind the arrow while
# it is plugged in and full, and with a charge limit that is at once. Each tray of a panel holding
# our clock gets it in its shown items once; a tray it was added to is remembered, so a later
# "Shown when relevant" in the tray's settings stays, and --uninstall takes out only ours.
tray_battery() {
    (( APPLY )) || return 0
    local seen js out t
    seen="$(sed 's/^[a-z]*://' "$STATE/tray-battery" 2>/dev/null | tr '\n' ',' || true)"
    js='var done=",'"$seen"'",o=[];panels().forEach(function(p){if(!p.widgets("org.mykde.clockdrawer").length)return;
p.widgets("org.kde.plasma.systemtray").forEach(function(t){if(done.indexOf(","+t.id+",")>=0)return;
t.currentConfigGroup=["General"];var s=t.readConfig("shownItems",[]);if(typeof s==="string")s=s?s.split(","):[];
if(s.indexOf("org.kde.plasma.battery")>=0){o.push("had:"+t.id);return;}
s.push("org.kde.plasma.battery");t.writeConfig("shownItems",s);o.push("added:"+t.id);});});print(o.join(" "));'
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<always show the battery in the tray>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>/dev/null || true)"
    for t in $out; do printf '%s\n' "$t" >> "$STATE/tray-battery"; done
    [[ "$out" == *added:* ]] && ok "the battery stays in the bar, plugged in too"
    return 0
}

# The bar as macOS's menu bar (2026-12-21, the user): the clock at the right end and Plasma's Global
# Menu after the active app's name (src/bar/menu-bar.js), once per bar; a bar done before is
# remembered in $STATE/menu-bar, so the user's later changes to it stay. The order is written after
# control_center, with the shell stopped (src/bar/panel_order.py, in the one shell restart at the end).
menu_bar() {
    (( APPLY )) || return 0
    local seen js out t
    seen="$(cut -d: -f2 "$STATE/menu-bar" 2>/dev/null | tr '\n' ',' || true)"
    js="$(sed "s/,DONE,/,$seen,/" "$REPO/src/bar/menu-bar.js")"
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<the clock to the bar's right end, the app's menus after its name>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>&1)" \
        || { warn "Plasma refused to rearrange the bar: $out"; return 0; }
    [[ "$out" == *done:* ]] || return 0
    for t in $out; do printf '%s\n' "$t" >> "$STATE/menu-bar"; done
    ORDER_ASKED=1
    ok "the clock is at the bar's right end, the app's menus after its name"
}

# Electron apps keep their menus in their windows: with the Global Menu on the bar they took them out
# and lost them on Wayland (src/bar/electron-menu.conf says why). The session's environment, from the
# next login (environment.d), at once for what systemd and D-Bus start from now on, and for what the
# bar launches after the shell's restart at the end. KWin's own launches (Overview's search) take it
# at the next login.
electron_menus() {
    (( APPLY )) || return 0
    local dst="$CONF/environment.d/60-my-kde-electron-menu.conf"
    install_tree "$REPO/src/bar/electron-menu.conf" "$dst"
    (( DRY_RUN )) && return 0
    if [[ "$(systemctl --user show-environment 2>/dev/null | grep -c '^ELECTRON_FORCE_WINDOW_MENU_BAR=1$')" == 0 ]]; then
        run systemctl --user set-environment ELECTRON_FORCE_WINDOW_MENU_BAR=1 || true
        run dbus-update-activation-environment --systemd ELECTRON_FORCE_WINDOW_MENU_BAR=1 >/dev/null 2>&1 || true
        # apps take their environment from what starts them: Overview's search (KWin) and KRunner
        # took theirs at login, so only the next login reaches every app
        ok "Electron apps keep their menus in their windows: log out and in once, then restart them"
    fi
    # the shell launches what the bar opens with its own environment: it takes the line at its restart
    local shell_pid; shell_pid="$(pgrep -xo plasmashell || true)"
    if [[ -n "$shell_pid" ]] && ! tr '\0' '\n' < "/proc/$shell_pid/environ" 2>/dev/null | grep -qx 'ELECTRON_FORCE_WINDOW_MENU_BAR=1'; then
        RESTART_SHELL=1
    fi
}

# The Control Center (2026-12-21, the user): our widget before the clock, and the tray's arrow gone
# with the items that sat behind it (src/bar/control-center.js says which and why), once per bar; a
# bar done before is remembered in $STATE/control-center with what was taken out, for --uninstall.
control_center() {
    (( APPLY )) || return 0
    local seen js out t
    seen="$(cut -d: -f2 "$STATE/control-center" 2>/dev/null | tr '\n' ',' || true)"
    js="$(sed "s/,DONE,/,$seen,/" "$REPO/src/bar/control-center.js")"
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<the Control Center before the clock, the tray's arrow gone>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>&1)" \
        || { warn "Plasma refused to add the Control Center: $out"; return 0; }
    [[ "$out" == *done:* ]] || return 0
    for t in $out; do printf '%s\n' "$t" >> "$STATE/control-center"; done
    ORDER_ASKED=1
    ok "the Control Center sits before the clock; the tray's arrow is gone"
}

# The Aurorae plugin to name in kwinrc. KWin 6.8 runs SVG Aurorae themes in its new plugin,
# org.kde.kwin.aurorae.v2, and writes that name back over the old one itself (seen 2026-12-16 and
# 17: the doctor kept finding it changed); naming it ourselves ends the tug of war. Older Plasma
# has only org.kde.kwin.aurorae.
aurorae_lib() {
    local d
    for d in /usr/lib64/qt6/plugins /usr/lib/qt6/plugins /usr/lib/*/qt6/plugins; do
        [[ -e "$d/org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so" ]] && { echo org.kde.kwin.aurorae.v2; return; }
    done
    echo org.kde.kwin.aurorae
}

c_decoration() {
    # Our own Aurorae (SVG) decoration, generated from the palette: square window, no outline, no frame,
    # no shadow (2026-12-16), Yaru's glyph buttons. Aurorae ships with Plasma (Fedora: package aurorae).
    local v
    # KWin 6.8 keeps a theme's sizes (its rc file) by name for the whole session, through the step to
    # Breeze below too (measured 2026-12-23: the same files under a new name were drawn right)
    local sizes=0
    if [[ -f "$DATA/aurorae/themes/$PKG/${PKG}rc" ]] && ! cmp -s "$BUILD/aurorae/$PKG/${PKG}rc" "$DATA/aurorae/themes/$PKG/${PKG}rc"; then sizes=1; fi
    for v in "${PKGS[@]}"; do install_tree "$BUILD/aurorae/$v" "$DATA/aurorae/themes/$v"; done
    (( APPLY )) || return 0
    setcfg kwinrc org.kde.kdecoration2 library "$(aurorae_lib)" org.kde.breeze
    setcfg kwinrc org.kde.kdecoration2 theme "__aurorae__svg__$PKG" Breeze
    setcfg kwinrc org.kde.kdecoration2 ButtonsOnLeft ""
    setcfg kwinrc org.kde.kdecoration2 ButtonsOnRight "IAX"
    # no side or bottom frame (2026-12-16, the user: beside the lighter toolbar the window-coloured
    # side frame left a step under the title bar); KWin keeps invisible resize borders outside the
    # window when the size is None
    setcfg kwinrc org.kde.kdecoration2 BorderSize "None"
    setcfg kwinrc org.kde.kdecoration2 BorderSizeAuto "false"
    if (( CHANGED )); then
        # KWin keeps rendered SVG pieces in memory and in ~/.cache/ksvg-elements: drop the file
        # and step through Breeze so the decoration is loaded again from the new SVGs. The theme
        # key steps too, with a notification: GTK's copies of the buttons (gtk-3.0/assets, drawn
        # by kde-gtk-config) are drawn again only when that key changes, and the same name written
        # again is no change.
        run rm -f "$CACHE/ksvg-elements"
        run kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
        run kwriteconfig6 --notify --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
        kwin_reconfigure
        (( DRY_RUN )) || sleep 1.5      # two reconfigures in a row collapse into one
        run kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$(aurorae_lib)"
        run kwriteconfig6 --notify --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__$PKG"
        kwin_reconfigure
        ok "applied"
        if (( sizes )); then warn "the title bar's new sizes show after you log in again: KWin keeps the old ones until then"; fi
    fi
}

# The Breeze (Union) style our application style is layered on, and the Union input format it
# speaks. Printed as "DIR|VERSION"; nothing when Union is not installed.
union_breeze() {
    local d IFS=:
    for d in ${XDG_DATA_DIRS:-/usr/local/share:/usr/share}; do
        if [[ -f "$d/union/styles/breeze/contents/css/style.css" ]]; then
            local v
            v="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("input-version",""))' \
                 "$d/union/styles/breeze/metadata.json" 2>/dev/null || true)"
            printf '%s|%s\n' "$d/union/styles/breeze/contents/css" "$v"
            return 0
        fi
    done
}

# Flatpak apps do not see ~/.local/share: each KDE one gets our Union style in its own data folder
# (~/.var/app/<id>/data), importing the Breeze style of its own runtime, which it finds at /usr inside
# the sandbox. Which variant it draws comes from kdeglobals, which the KDE runtime lets every app
# read, so a variant switch needs nothing here. An app installed later is covered at the next run.
flatpak_appstyle() {
    local want="$1" app runtime loc meta ver v tmp stage n=0 was="$CHANGED"
    command -v flatpak >/dev/null 2>&1 || return 0
    while read -r app runtime; do
        [[ -n "$app" && -n "$runtime" ]] || continue
        loc="$(flatpak info --show-location "runtime/$runtime" 2>/dev/null)" || continue
        meta="$loc/files/share/union/styles/breeze/metadata.json"
        [[ -f "$meta" ]] || continue
        ver="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("input-version",""))' "$meta" 2>/dev/null || true)"
        if [[ "$ver" != "$want" ]]; then
            warn "Flatpak $app: its runtime's Union CSS format is ${ver:-unknown}, not $want; it keeps Breeze"
            continue
        fi
        tmp="$(mktemp -d)"
        for v in "${PKGS[@]}"; do
            stage="$tmp/$v"
            cp -r "$BUILD/union/$v" "$stage"
            sed -i "s|@BREEZE_CSS@|/usr/share/union/styles/breeze/contents/css|" "$stage/contents/css/style.css"
            CHANGED=0
            install_tree "$stage" "$HOME/.var/app/$app/data/union/styles/$v"
            (( CHANGED )) && run rm -rf "$HOME/.var/app/$app/cache/union"
        done
        rm -rf "$tmp"
        n=$((n + 1))
    done < <(flatpak list --app --columns=application,runtime 2>/dev/null)
    CHANGED="$was"
    (( n )) && step "Flatpak: the application style reaches $n KDE app(s)"
    return 0
}

c_appstyle() {
    # Our application style is CSS for Union, Plasma's style engine, layered on the Breeze (Union)
    # style that ships with Plasma. Without Union, or when Union's CSS format moved on from the one
    # this was written for, applications keep the classic Breeze style: the theme degrades to plain
    # Breeze, it never breaks an application.
    local found dir ver want
    found="$(union_breeze)"
    IFS='|' read -r dir ver <<< "$found"
    want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["input-version"])' "$BUILD/union/$NAME/metadata.json")"
    if [[ -z "$dir" ]] || ! command -v union-styletool >/dev/null 2>&1; then
        warn "Union is not installed, applications keep the Breeze style (Fedora: sudo dnf install plasma-union)"
        (( APPLY )) && setcfg kdeglobals KDE widgetStyle Breeze
        return 0
    fi
    if [[ "$ver" != "$want" ]]; then
        warn "Union's CSS format is version ${ver:-unknown}, this style is written for $want; applications keep the Breeze style"
        (( APPLY )) && setcfg kdeglobals KDE widgetStyle Breeze
        return 0
    fi
    # the import of Breeze needs its real path on this machine
    local tmp stage v
    tmp="$(mktemp -d)"
    for v in "${PKGS[@]}"; do
        stage="$tmp/$v"
        cp -r "$BUILD/union/$v" "$stage"
        sed -i "s|@BREEZE_CSS@|$dir|" "$stage/contents/css/style.css"
        install_tree "$stage" "$DATA/union/styles/$v"
    done
    rm -rf "$tmp"
    flatpak_appstyle "$want"
    (( APPLY )) || return 0
    # Union keeps compiled styles in ~/.cache/union: drop them when the style or the variant changes.
    # New style files restart the shell (it compiles its style once, at start). A variant switch does
    # not: Plasma 6.8's shell takes the new unionStyle from the notified change (checked 2026-12-14,
    # menus and the launcher in both directions), and each restart leaked about 100 MB of graphics
    # memory in the VMware guest driver (vmwgfx), which filled an 8 GB machine within a test session.
    local was; was="$(kreadconfig6 --file kdeglobals --group KDE --key unionStyle || true)"
    if (( CHANGED )); then run rm -rf "$CACHE/union"; RESTART_SHELL=1
    elif [[ "$was" != "$PKG" ]]; then run rm -rf "$CACHE/union"; fi
    setcfg kdeglobals KDE unionStyle "$PKG" breeze
    setcfg kdeglobals KDE widgetStyle Union
    if (( CHANGED )); then ok "applied (running applications switch over; restart one if it does not)"; fi
}

# Icons are Ubuntu's Yaru (26.04), from the package kept in src/yaru: its themes go to the user's
# icons folder as they are, then the symbolic layer made from them (yaru.py), then each variant's
# theme, an index.theme over the two.
c_icons() {
    local v t yaru deb
    deb="$(ls "$REPO"/src/yaru/yaru-theme-icon_*.deb)"
    if (( DRY_RUN )); then
        printf '%s      would unpack: %s%s\n' "$C_DIM" "${deb##*/}" "$C_OFF" >&2
        for v in "${PKGS[@]}"; do install_tree "$BUILD/icons/$v" "$DATA/icons/$v"; done
        for t in my-kde-ion my-kde-ion-light; do install_tree "$BUILD/icons/$t" "$DATA/icons/$t"; done
    else
        # Ion, our own icons: every variant's theme looks there first
        for t in my-kde-ion my-kde-ion-light; do install_tree "$BUILD/icons/$t" "$DATA/icons/$t"; done
        yaru="$(python3 "$BUILD/icons/yaru.py" unpack "$deb" "$CACHE/$NAME")" || die "could not unpack ${deb##*/}"
        # only the Yaru themes a variant stands on (its index.theme's Inherits): Yaru ships one per
        # Ubuntu accent, and the ones no accent of ours maps onto would only sit there
        local need
        need=" $(for v in "${PKGS[@]}"; do sed -n 's/^Inherits=//p' "$BUILD/icons/$v/index.theme"; done \
            | tr ',' '\n' | grep '^Yaru' | sort -u | tr '\n' ' ')"
        for t in "$yaru"/Yaru*; do
            [[ "$need" == *" ${t##*/} "* ]] && install_tree "$t" "$DATA/icons/${t##*/}"
        done
        local layer; layer="$(mktemp -d)"
        python3 "$BUILD/icons/yaru.py" layer "$yaru" "$layer/my-kde-symbolic" >/dev/null || die "yaru.py layer failed"
        install_tree "$layer/my-kde-symbolic" "$DATA/icons/my-kde-symbolic"
        # each variant's theme is its index.theme alone: Ion draws KDE's own apps (it used to take
        # Ubuntu's Files and Settings here, which would win over Ion)
        for v in "${PKGS[@]}"; do install_tree "$BUILD/icons/$v" "$DATA/icons/$v"; done
        rm -rf "$layer"
    fi
    (( APPLY )) || return 0
    app_icon_names
    # the desktop's folder view keeps icons it has drawn until the shell restarts (seen with the file
    # type icons): a changed icon set restarts it once, at the end
    if (( CHANGED )); then run rm -f "$CACHE"/icon-cache.kcache; RESTART_SHELL=1; fi
    local changer
    changer="$(ls /usr/libexec/plasma-changeicons /usr/lib/plasma-changeicons /usr/lib/*/libexec/plasma-changeicons 2>/dev/null | head -1 || true)"
    if [[ -n "$changer" ]]; then
        local before; before="$(kreadconfig6 --file kdeglobals --group Icons --key Theme || true)"
        setcfg kdeglobals Icons Theme "$PKG" >/dev/null
        if (( CHANGED )) || [[ "$before" != "$PKG" ]]; then run "$changer" "$PKG" >/dev/null 2>&1 || true; ok "applied"; fi
        # another variant is another Yaru (Yaru-blue's folders, not Yaru's): the shell keeps every
        # icon it has drawn (the bar, the desktop) until it restarts, so it restarts once
        if [[ -n "$before" && "$before" != "$PKG" ]]; then RESTART_SHELL=1; fi
    else
        setcfg kdeglobals Icons Theme "$PKG"
    fi
}

# Apps that name their icon by file path (Icon=/usr/share/pixmaps/slack.png, an IDE's own entry:
# Icon=/opt/.../pycharm.svg, a web app installed from Chrome or Edge: Icon=~/.local/share/icons/hicolor/
# .../chrome-<id>-Default.png) show that picture whatever the icon theme. Where Ion draws the app
# (the file's base name is one of a drawing's names) the line becomes the bare name:
# - an entry in ~/.local/share/applications is changed in place, its old line saved once in
#   named-icons-user and put back by --uninstall; an app rewriting its entry undoes it until the
#   next install.
# - a system app gets a copy of its entry in ~/.local/share/applications, which KDE reads before the
#   system's: ours (manifest), made again from the system's entry at every install, gone when the
#   app is; a copy the user made is left alone.
app_icon_names() {
    local f icon base dst n=0 tmp own="$STATE/named-icons" new saved="$STATE/named-icons-user"
    (( DRY_RUN )) || mkdir -p "$STATE"
    for f in "$DATA"/applications/*.desktop; do
        [[ -f "$f" ]] || continue
        grep -qxF "$f" "$own" 2>/dev/null && continue
        icon="$(sed -n 's/^Icon=//p' "$f" | head -1)"
        [[ "$icon" == /* ]] || continue
        base="${icon##*/}"; base="${base%.*}"
        [[ -e "$DATA/icons/my-kde-ion/apps/scalable/$base.svg" ]] || continue
        if (( DRY_RUN )); then step "would name the icon of ${f##*/}: $base"; continue; fi
        grep -q "^${f}"$'\t' "$saved" 2>/dev/null || printf '%s\t%s\n' "$f" "$icon" >> "$saved"
        sed -i "s|^Icon=$icon\$|Icon=$base|" "$f"
        n=$((n + 1))
    done
    tmp="$(mktemp -d)"; new="$tmp/list"; : > "$new"
    for f in /usr/share/applications/*.desktop /usr/local/share/applications/*.desktop; do
        [[ -f "$f" ]] || continue
        icon="$(sed -n 's/^Icon=//p' "$f" | head -1)"
        [[ "$icon" == /* ]] || continue
        base="${icon##*/}"; base="${base%.*}"
        [[ -e "$DATA/icons/my-kde-ion/apps/scalable/$base.svg" ]] || continue
        dst="$DATA/applications/${f##*/}"
        if [[ -e "$dst" ]] && ! grep -qxF "$dst" "$own" 2>/dev/null; then continue; fi
        sed "s|^Icon=$icon\$|Icon=$base|" "$f" > "$tmp/${f##*/}"
        install_tree "$tmp/${f##*/}" "$dst"
        printf '%s\n' "$dst" >> "$new"
        n=$((n + 1))
    done
    if (( ! DRY_RUN )); then
        # a copy whose app was removed would be a launcher to nothing
        while IFS= read -r dst; do
            grep -qxF "$dst" "$new" || { step "remove     ${dst/#$HOME/\~}"; rm -f "$dst"; }
        done < <(cat "$own" 2>/dev/null || true)
        mkdir -p "$STATE"; cp "$new" "$own"
        (( n )) && run kbuildsycoca6 >/dev/null 2>&1
    fi
    rm -rf "$tmp"
    (( n )) && ok "named the icons of $n app(s) that gave a file path, Ion draws them"
    return 0
}

c_konsole() {
    local v f
    for v in "${PKGS[@]}"; do
        for f in "$v.colorscheme" "$v.profile"; do
            install_tree "$BUILD/konsole/$f" "$DATA/konsole/$f"
        done
    done
    (( APPLY )) || return 0
    setcfg konsolerc "Desktop Entry" DefaultProfile "$PKG.profile"
    # tabs are the application style's, as Dolphin's: a style sheet of our own (until 2026-12-23) was
    # read only when Konsole started, so open windows kept it through a dark/light switch
    setcfg konsolerc TabBar TabBarUseUserStyleSheet "false" "false"
    delcfg konsolerc TabBar TabBarUserStyleSheetFile
    # option A of the Konsole layout canvas (2026-12-16): one slim toolbar, New Tab and Split View as
    # icons (src/konsole/konsole_ui.py),
    # the tabs only with two or more (Konsole's default), each with its faint close x (taking it off
    # was tried and undone the same day: Konsole cannot show it on hover only), middle click closes
    # too, no Search Tabs button. Konsole's new tab button stays off (Ctrl+Shift+T): it sits at the bar's
    # far left, before the tabs, not after them as drawn. Open windows keep their look until closed.
    setcfg konsolerc TabBar CloseTabOnMiddleMouseButton true false
    setcfg konsolerc TabBar SearchTabsButton HideSearchTabsButton ShowSearchTabsButton
    if (( DRY_RUN )); then
        step "would trim the toolbars in Konsole's XMLGUI files"
    else
        local kind what
        while IFS=$'\t' read -r kind what; do
            case "$kind" in
                own)   record "$what" ;;
                write) step "write      ${what/#$HOME/\~}" ;;
                warn)  warn "$what" ;;
            esac
        done < <(python3 "$BUILD/konsole/konsole_ui.py" apply)
    fi
    # open terminals too, where a session uses another of our variants' profiles
    local svc ses prof
    # no Konsole running (a fresh login) is normal: grep finding nothing must not fail the step
    for svc in $("$QDBUS" 2>/dev/null | grep -o 'org\.kde\.konsole-[0-9]*' || true); do
        for ses in $("$QDBUS" "$svc" 2>/dev/null | grep '^/Sessions/' || true); do
            prof="$("$QDBUS" "$svc" "$ses" org.kde.konsole.Session.profile 2>/dev/null || true)"
            [[ " ${PKGS[*]} " == *" $prof "* && "$prof" != "$PKG" ]] || continue
            run "$QDBUS" "$svc" "$ses" org.kde.konsole.Session.setProfile "$PKG" >/dev/null 2>&1 || true
        done
    done
}

# The name a package shows (My KDE Dark), written by tools/build.py beside the packages
shown_name() {
    awk -F'\t' -v id="$1" '$1 == id { print $2 }' "$BUILD/names.tsv"
}

c_kate() {
    local v
    for v in "${PKGS[@]}"; do install_tree "$BUILD/kate/$v.theme" "$DATA/org.kde.syntax-highlighting/themes/$v.theme"; done
    (( APPLY )) || return 0
    # KTextEditor picks a theme matching the palette (Breeze Dark) unless auto selection is off
    local rc
    for rc in katerc kwriterc; do
        setcfg "$rc" "KTextEditor Renderer" "Auto Color Theme Selection" "false" "true"
        setcfg "$rc" "KTextEditor Renderer" "Color Theme" "$(shown_name "$PKG")"
    done
}

# GTK apps: Breeze GTK gets its colours from KDE (colors.css); our layer adds the theme's corners,
# hover, focus and tabs. Both variants' files go to the data folder (the follower switches with
# them); the active one is written into gtk-3.0 and gtk-4.0 gtk.css between markers (src/gtk/gtk.py).
# GTK apps read it when they start; GTK4's file holds the other variant too, so open windows switch.
c_gtk() {
    install_tree "$BUILD/gtk" "$DATA/$NAME/gtk"
    (( APPLY )) || return 0
    if (( DRY_RUN )); then
        step "would write the GTK layer into gtk-3.0/gtk.css and gtk-4.0/gtk.css"
    elif [[ -n "$(python3 "$DATA/$NAME/gtk/gtk.py" apply "$DATA/$NAME/gtk/$PKG.css")" ]]; then
        step "write      ~/.config/gtk-{3,4}.0/gtk.css (our block; GTK3 apps take it when they start)"
        CHANGED=1
    fi
    # Flatpak GTK apps see neither file from their sandbox: a read-only grant lets them (gtk.py)
    command -v flatpak >/dev/null 2>&1 || return 0
    if (( DRY_RUN )); then
        step "would let Flatpak apps read gtk-3.0 and gtk-4.0 (read-only, global override)"
    elif [[ -n "$(python3 "$DATA/$NAME/gtk/gtk.py" flatpak "$STATE")" ]]; then
        step "write      ~/.local/share/flatpak/overrides/global (Flatpak apps read gtk-3.0 and gtk-4.0)"
        CHANGED=1
    fi
}

# VS Code (and Insiders, VSCodium): the my-kde extension holds both variants as colour themes. It is
# installed through each editor's own command line, which is the only way the editor registers it;
# the variant chosen here is selected in its settings.json (src/vscode/vscode.py backs up the old one).
VSCODE_ID="mykde.my-kde-theme"
c_vscode() {
    local vsix="$BUILD/vscode/$NAME.vsix" cli found=0 label stamp
    label="$(shown_name "$PKG")"
    for cli in code code-insiders codium; do
        command -v "$cli" >/dev/null 2>&1 || continue
        found=1
        stamp="$STATE/vscode-$cli.sha256"
        if [[ "$(cat "$stamp" 2>/dev/null)" == "$(sha256sum "$vsix" | cut -d' ' -f1)" ]] \
           && "$cli" --list-extensions 2>/dev/null | grep -qixF "$VSCODE_ID"; then
            step "unchanged  $cli extension"
        else
            step "install    $cli extension $VSCODE_ID"
            # one editor's broken CLI (half-updated, say) skips that editor, not the rest of the run
            run "$cli" --install-extension "$vsix" --force >/dev/null 2>&1 \
                || { warn "$cli could not install $VSCODE_ID: skipped (try again after updating $cli)"; continue; }
            (( DRY_RUN )) || sha256sum "$vsix" | cut -d' ' -f1 > "$stamp"
            CHANGED=1
        fi
        (( DRY_RUN )) || { grep -qxF "$cli" "$STATE/vscode-editors" 2>/dev/null || echo "$cli" >> "$STATE/vscode-editors"; }
        (( APPLY )) || continue
        local res=set
        (( DRY_RUN )) || res="$(python3 "$BUILD/vscode/vscode.py" apply "$STATE" "$cli" "$label")"
        case "$res" in
            set)     ok "applied in $cli: $label (open windows switch on their own)" ;;
            skipped) warn "$cli settings.json is not plain JSON (comments?); pick \"$label\" with Ctrl+K Ctrl+T" ;;
        esac
    done
    (( found )) || step "VS Code not installed, skipped"
    return 0
}

# JetBrains IDEs (PyCharm, RustRover, IntelliJ...): a theme plugin, data only, copied into each IDE
# that has run once; only its theme choice is set (laf.xml, colors.scheme.xml), with "sync with OS"
# on our two variants so a running IDE follows a dark/light switch.
c_jetbrains() {
    local ides
    ides="$(python3 "$BUILD/jetbrains/jetbrains.py" list)"
    if [[ -z "$ides" ]]; then
        step "no JetBrains IDE has run on this machine yet, nothing to do"
        return 0
    fi
    (( APPLY )) || return 0
    if (( DRY_RUN )); then
        step "would install the theme plugin into: $(echo "$ides" | tr '\n' ' ')"
        return 0
    fi
    local how path
    while IFS=$'\t' read -r how path; do
        [[ "$how" == write ]] && step "write      ${path/#$HOME/\~}"
        record "$path"
    done < <(python3 "$BUILD/jetbrains/jetbrains.py" apply "$STATE" "$BUILD/jetbrains/$NAME-theme.jar" \
                 "$(pkg_name dark "$ACCENT")" "$(pkg_name light "$ACCENT")" "$VARIANT" "$(shown_name "$PKG")")
    # the native launcher (bin/pycharm, bin/rustrover...) runs the JVM in its own process
    if pgrep -f '/bin/(pycharm|rustrover|idea|clion|goland|webstorm|phpstorm|rubymine|rider|datagrip|dataspell)( |$)|com\.intellij\.idea\.Main' >/dev/null 2>&1; then
        warn "a JetBrains IDE is running: restart it to load the theme (it follows dark/light by itself after that)"
    else
        ok "selected $(shown_name "$PKG") in $(echo "$ides" | wc -l) IDE(s)"
    fi
}

# Third-party applications that have a theme format of their own: Freelens, Teams for Linux and
# KeePassXC, each only where it is installed (src/apps/apps.py). Each gets our theme in its own
# format and only the setting that selects it; the old values are saved for --uninstall. One file
# per accent holds both variants, because these applications follow Plasma's dark/light by
# themselves; the follower swaps the file when the accent changes. Teams' one-colour tray icon
# cannot follow, so it is set for the variant here and again by the follower on a switch.
c_apps() {
    install_tree "$BUILD/apps" "$DATA/$NAME/apps"
    (( APPLY )) || return 0
    if (( DRY_RUN )); then
        step "would give Freelens, Teams and KeePassXC the theme, where installed"
        return 0
    fi
    local kind what n=0
    while IFS=$'\t' read -r kind what; do
        case "$kind" in
            own)   record "$what" ;;
            write) step "write      ${what/#$HOME/\~}"; n=$((n + 1)) ;;
            set)   ok "$what"; n=$((n + 1)) ;;
            warn)  warn "$what" ;;
        esac
    done < <(python3 "$DATA/$NAME/apps/apps.py" apply "$STATE" "$DATA/$NAME/apps" "$(pkg_name dark "$ACCENT")" "$VARIANT")
    (( n )) || step "unchanged  (Freelens, Teams, KeePassXC: where installed)"
}

# The mouse pointer: macOS's (ful1e5's "macOS" cursors from src/cursors/, built under our own name).
# ~/.icons, not ~/.local/share/icons: Plasma 6.8's cursor settings look only there and in the system
# folders (KWin and GTK find it there too). Chosen once; a pointer the user picks later stays.
c_cursors() {
    local theme
    theme="$(basename "$(ls -d "$BUILD"/cursors/*/ | head -1)")"
    install_tree "$BUILD/cursors/$theme" "$HOME/.icons/$theme"
    (( APPLY )) || return 0
    if [[ "$(cat "$STATE/cursor" 2>/dev/null)" != "$theme" ]]; then
        setcfg kcminputrc Mouse cursorTheme "$theme" breeze_cursors
        run plasma-apply-cursortheme "$theme" >/dev/null 2>&1 || warn "plasma-apply-cursortheme did not take $theme"
        (( DRY_RUN )) || printf '%s\n' "$theme" > "$STATE/cursor"
        ok "applied"
    fi
    xwayland_cursor
}

# X11 apps (through Xwayland) take the pointer from the X resources, which Plasma writes only when
# Xwayland starts (plasma-setup-xwayland); plasma-apply-cursortheme leaves them alone, so they kept a
# pointer theme that no longer existed (2026-12-21: "macOS", from a trial). Written again from
# kcminputrc every run: the user's own later choice is what it writes, too.
xwayland_cursor() {
    local setup=/usr/libexec/plasma-setup-xwayland want
    [[ -x "$setup" && -n "${DISPLAY:-}" ]] || return 0
    want="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
    command -v xrdb >/dev/null && [[ "$(xrdb -query 2>/dev/null | sed -n 's/^Xcursor\.theme:[[:space:]]*//p')" == "$want" ]] && return 0
    run "$setup" >/dev/null 2>&1 || { warn "could not hand the pointer to X11 apps ($setup)"; return 0; }
    step "pointer handed to X11 apps (Xwayland)"
}

c_wallpaper() {
    install_tree "$BUILD/wallpaper/$NAME" "$DATA/wallpapers/$NAME"
    (( APPLY )) || return 0
    local img
    img="$(ls "$DATA/wallpapers/$NAME/contents/images/"*.jpg 2>/dev/null | head -1 || true)"
    [[ -n "$img" || $DRY_RUN -eq 1 ]] || die "wallpaper image missing"
    # apply when the files changed, or when the desktop shows something else (a reset, a manual change)
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc"
    if (( CHANGED )) || ! grep -qxF "Image=file://$DATA/wallpapers/$NAME" "$rc" 2>/dev/null; then
        # the same package path again would keep showing the cached picture: point the desktop at
        # the image file first, then back at the package, so a new picture shows at once
        (( CHANGED )) && [[ -n "$img" ]] && run plasma-apply-wallpaperimage "$img" >/dev/null
        run plasma-apply-wallpaperimage "$DATA/wallpapers/$NAME" >/dev/null
        setcfg kscreenlockerrc "Greeter/Wallpaper/org.kde.image/General" Image "file://$DATA/wallpapers/$NAME/contents/images/3840x2160.jpg"
        setcfg kscreenlockerrc "Greeter/Wallpaper/org.kde.image/General" PreviewImage "file://$DATA/wallpapers/$NAME/contents/images/3840x2160.jpg"
        ok "applied"
    fi
}

c_plasmoids() {
    local pkg id restart=0
    for pkg in "$BUILD"/plasmoids/*/; do
        id="$(basename "$pkg")"
        local dst="$DATA/plasma/plasmoids/$id"
        if [[ -e "$dst" ]] && diff -rq "$pkg" "$dst" >/dev/null 2>&1; then
            step "unchanged  $id"
        elif [[ -e "$dst" ]]; then
            step "upgrade    $id"
            run kpackagetool6 --type Plasma/Applet --upgrade "$pkg" >/dev/null
            restart=1
        else
            step "install    $id"
            run kpackagetool6 --type Plasma/Applet --install "$pkg" >/dev/null
            restart=1
        fi
        record "$dst"
    done
    # the shell loads widget code only at start: it restarts once, at the end
    (( restart )) && RESTART_SHELL=1
    return 0
}

c_switcher() {
    # Alt+Tab: a KWin window switcher package (QML), chosen in kwinrc
    local pkg="$BUILD/switcher/$NAME" dst="$DATA/kwin/tabbox/$NAME"
    if [[ -e "$dst" ]] && diff -rq "$pkg" "$dst" >/dev/null 2>&1; then
        step "unchanged  ${dst/#$HOME/\~}"
    elif [[ -e "$dst" ]]; then
        step "upgrade    ${dst/#$HOME/\~}"; run kpackagetool6 --type KWin/WindowSwitcher --upgrade "$pkg" >/dev/null
        CHANGED=1
    else
        step "install    ${dst/#$HOME/\~}"; run kpackagetool6 --type KWin/WindowSwitcher --install "$pkg" >/dev/null
        CHANGED=1
    fi
    record "$dst"
    (( APPLY )) || return 0
    setcfg kwinrc TabBox LayoutName "$NAME" thumbnail_grid
    if (( CHANGED )); then kwin_reconfigure; ok "applied"; fi
}

# Dolphin as a developer's commander (the user's pick, 2026-12-11): two panes, details in the
# monospace face, dot files, git state, an editable path, a terminal on F4 (closed by default),
# Midnight/Total Commander keys (F5 copy and F6 move to the other pane, F7 new folder, F8 trash,
# Tab to the other pane). Single keys go through setcfg; shortcuts and places sections
# through src/dolphin/dolphin.py, which backs up only what it changes.
c_dolphin() {
    (( APPLY )) || return 0
    command -v dolphin >/dev/null 2>&1 || { step "Dolphin not installed, skipped"; return 0; }
    local file group key value def
    while IFS=$'\t' read -r file group key value def; do
        setcfg "$file" "$group" "$key" "$value" "$def"
    done < "$BUILD/dolphin/settings.tsv"
    # the git column needs KDE's own dolphin-plugins (a Fedora package of its own)
    if ! ls /usr/lib*/qt6/plugins/dolphin/vcs/fileviewgitplugin.so >/dev/null 2>&1; then
        warn "git state in Dolphin needs dolphin-plugins: sudo dnf install dolphin-plugins"
    fi
    local done=""
    if (( DRY_RUN )); then
        step "would set Dolphin's shortcuts, panels and places sections"
    else
        mkdir -p "$STATE"
        # a file of Dolphin's it cannot read (edited by hand) skips Dolphin's settings, not the run
        done="$(python3 "$BUILD/dolphin/dolphin.py" apply "$STATE")" \
            || { warn "Dolphin's settings were not written (dolphin.py apply failed; its error is above)"; done=""; }
    fi
    # the places sidebar's inset: a style sheet Dolphin starts with, from its menu entry and its
    # D-Bus service (dolphin.py launch)
    install_tree "$BUILD/dolphin/style" "$DATA/$NAME/dolphin"
    if (( DRY_RUN )); then
        step "would start Dolphin with $NAME's style sheet (its menu entry, plasma-dolphin.service)"
    else
        local kind what wrote=0 out
        out="$(python3 "$BUILD/dolphin/dolphin.py" launch "$DATA/$NAME/dolphin/places.qss")" \
            || { warn "Dolphin keeps its old start (dolphin.py launch failed; its error is above)"; out=""; }
        while IFS=$'\t' read -r kind what; do
            case "$kind" in
                own)   record "$what" ;;
                write) step "write      ${what/#$HOME/\~}"; wrote=1 ;;
                warn)  warn "$what" ;;
            esac
        done <<< "$out"
        if (( wrote )); then
            run kbuildsycoca6 >/dev/null 2>&1 || true
            run systemctl --user daemon-reload
            done="${done:+$done, }sidebar inset"
        fi
    fi
    if (( CHANGED )) || [[ -n "$done" ]]; then
        ok "applied${done:+ ($done)}; restart Dolphin to see it"
    fi
}

c_lookandfeel() {
    local id pkg dst
    for id in $(all_lnf); do
        pkg="$BUILD/look-and-feel/$id" dst="$DATA/plasma/look-and-feel/$id"
        if [[ -e "$dst" ]] && diff -rq "$pkg" "$dst" >/dev/null 2>&1; then
            step "unchanged  $id"
        elif [[ -e "$dst" ]]; then
            step "upgrade    $id"; run kpackagetool6 --type Plasma/LookAndFeel --upgrade "$pkg" >/dev/null
        else
            step "install    $id"; run kpackagetool6 --type Plasma/LookAndFeel --install "$pkg" >/dev/null
        fi
        record "$dst"
    done
    (( APPLY )) || return 0
    setcfg kdeglobals KDE LookAndFeelPackage "$LNF_PKG" >/dev/null
}

# The follower: when the global theme is switched anywhere but here (System Settings, Plasma's
# light/dark switch), a systemd user unit applies what the look-and-feel package cannot (our
# application style, Konsole, Kate, VS Code) and what the page skips (the colour scheme).
UNITS="$CONF/systemd/user"
c_follow() {
    local stage; stage="$(mktemp -d)"
    cp -r "$BUILD/follow" "$stage/follow"
    rm -f "$stage/follow/my-kde-follow.path" "$stage/follow/my-kde-follow.service"
    cp "$BUILD/names.tsv" "$stage/follow/names.tsv"
    install_tree "$stage/follow" "$DATA/$NAME/follow"
    rm -rf "$stage"
    install_tree "$BUILD/follow/my-kde-follow.path" "$UNITS/my-kde-follow.path"
    install_tree "$BUILD/follow/my-kde-follow.service" "$UNITS/my-kde-follow.service"
    (( APPLY )) || return 0
    # Plasma's own light/dark switch goes between the dark and light packages of the chosen accent
    setcfg kdeglobals KDE DefaultDarkLookAndFeel "$(lnf_name dark "$ACCENT")"
    setcfg kdeglobals KDE DefaultLightLookAndFeel "$(lnf_name light "$ACCENT")"
    run systemctl --user daemon-reload
    run systemctl --user enable my-kde-follow.path >/dev/null 2>&1
}

c_settings() {
    # small behaviour settings that belong to the look
    (( APPLY )) || return 0
    setcfg kdeglobals KDE AnimationDurationFactor "0.8"
    # no spinning circle over a task manager's icon while its app starts (the user found it odd on
    # the dock's icons, 2026-12-14; kept for whoever adds a task manager): the pointer still waits
    setcfg klaunchrc FeedbackStyle TaskbarButton "false" "true"
    setcfg kwinrc Plugins blurEnabled "true"
    setcfg kwinrc Plugins contrastEnabled "true"
    # windows move like macOS (2026-12-15, the user asked): they grow in and shrink out (Scale,
    # Plasma's default, set in case it was changed) and minimise as a genie (Magic Lamp, KWin's
    # own) instead of Squash
    setcfg kwinrc Plugins scaleEnabled "true" "true"
    setcfg kwinrc Plugins glideEnabled "false" "false"
    setcfg kwinrc Plugins magiclampEnabled "true" "false"
    setcfg kwinrc Plugins squashEnabled "false" "true"
    setcfg kwinrc Effect-blur BlurStrength "10"
    setcfg kwinrc Effect-blur NoiseStrength "2"
    # The system menu sits in the top-left corner, so that corner must not also open Overview:
    # reaching for the menu would trigger it. Overview stays on Meta+W.
    setcfg kwinrc Effect-overview BorderActivate "9"
    # nothing bounces or blinks for attention: launch feedback is the plain busy pointer
    setcfg klaunchrc BusyCursorSettings Bouncing "false"
    setcfg klaunchrc BusyCursorSettings Blinking "false"
    # no store: hides every "Get New…" button (KNewStuff), so nothing from outside mixes into the theme
    setcfg kdeglobals "KDE Action Restrictions" ghns "false" "true"
    # one clock everywhere: the bar draws 24-hour time itself, the lock and login screens follow the
    # time format, so time (only time: language, numbers and money stay) uses a 24-hour English locale
    if locale -a 2>/dev/null | grep -qix 'en_GB.utf8'; then
        setcfg plasma-localerc Formats LC_TIME "en_GB.UTF-8"
    else
        warn "locale en_GB.UTF-8 missing (dnf install glibc-langpack-en): the lock screen keeps the 12-hour clock"
    fi
    # Night Light is the user's (2026-12-15: off, whoever wants it turns it on in System Settings >
    # Display > Night Light). Installs from 2026-12-12 turned it on; that is undone once, back to the
    # value from before, and the backup line goes, so a later choice of the user's stays.
    local nl_id="kwinrc|NightColor|Active" nl_old
    if (( ! DRY_RUN )) && grep -qF "$nl_id"$'\t' "$BACKUP" 2>/dev/null; then
        nl_old="$(grep -F "$nl_id"$'\t' "$BACKUP" | head -1 | cut -f2)"
        if [[ "$nl_old" == "__UNSET__" ]]; then
            run kwriteconfig6 --notify --file kwinrc --group NightColor --key Active --delete
        else
            run kwriteconfig6 --notify --file kwinrc --group NightColor --key Active "$nl_old"
        fi
        grep -vF "$nl_id"$'\t' "$BACKUP" > "$BACKUP.tmp" || true
        mv "$BACKUP.tmp" "$BACKUP"
        step "Night Light back to how it was before the theme"
        CHANGED=1
    fi
    # the command palette is KRunner (Alt+Space), centred on screen rather than hanging from the top edge
    setcfg krunnerrc General FreeFloating "true" "false"
    # The file dialog's places at 16 px, as Dolphin's sidebar and GNOME's: KIO grows their icons with
    # the panel's width by default and cut the names short (2026-12-21, the user's pick). Chosen once
    # (KIO writes these keys itself when the panel's icon size is changed from its menu): a size
    # picked there later stays, and --uninstall puts back what was there before.
    if [[ ! -e "$STATE/file-dialog-places" ]]; then
        if [[ -z "$(kreadconfig6 --file kdeglobals --group "KFileDialog Settings" --key "Places Icons Static Size")" ]]; then
            setcfg kdeglobals "KFileDialog Settings" "Places Icons Auto-resize" "false" "true"
            setcfg kdeglobals "KFileDialog Settings" "Places Icons Static Size" "16"
        fi
        (( DRY_RUN )) || : > "$STATE/file-dialog-places"
    fi
    if (( CHANGED )); then
        kwin_reconfigure
        kwin_reconfigure_effect overview
        kwin_reconfigure_effect blur
        ok "applied"
    fi
}

# The task bar: the open apps on the bottom edge (src/bar/task-bar.js). Panels are only changed when
# asked for (--task-bar); --layout and the Global Theme page's layout bring it with the top bar.
TASK_BAR_REMOVE='var n=0;panels().forEach(function(p){p.currentConfigGroup=["General"];if(p.readConfig("myKdeTaskBar","")==="true"){p.remove();n++;}});print("removed:"+n);'
task_bar() {
    CURRENT="task bar"
    local js="$TASK_BAR_REMOVE" out
    [[ "$1" == add ]] && js="$(sed "s/{{panel_height}}/$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["panel"]["height"])' "$REPO/palette/my-kde.json")/" "$REPO/src/bar/task-bar.js")"
    if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<$1 the task bar>"; return 0; fi
    out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" 2>&1)" || { warn "Plasma refused: $out"; return 0; }
    case "$out" in
        *added:*)    ok "the open apps are on a bar at the bottom" ;;
        *have*)      ok "the task bar is already there" ;;
        *removed:0*) ok "there was no task bar" ;;
        *removed:*)  ok "the task bar is gone" ;;
        *)           warn "Plasma's answer was not expected: ${out:-none}" ;;
    esac
}

apply_layout() {
    CURRENT="layout"
    local js="$BUILD/look-and-feel/$LNF_ID/contents/layouts/org.kde.plasma.desktop-layout.js"
    [[ -f "$js" ]] || die "layout script missing: $js"
    warn "replacing your panels with the my-kde top bar"
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc"
    if [[ ! -f "$STATE/plasma-org.kde.plasma.desktop-appletsrc.orig" && -f "$rc" ]]; then
        run cp "$rc" "$STATE/plasma-org.kde.plasma.desktop-appletsrc.orig"
    fi
    step "your panels are saved in ${STATE/#$HOME/\~}"
    (( DRY_RUN )) || : > "$STATE/layout-applied"
    run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$js")" >/dev/null
    drop_stale_widget_shortcuts
    tray_show_bell
    # The bar's desktop dots are drawn for a few desktops in one row; a single desktop
    # would leave them as one lonely pill. Only ever raises the count, never removes one.
    local n i
    n="$("$QDBUS" org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.count 2>/dev/null || echo 4)"
    if (( n < 4 )); then
        [[ -f "$STATE/desktops.orig" ]] || { (( DRY_RUN )) || echo "$n" > "$STATE/desktops.orig"; }
        for (( i = n; i < 4; i++ )); do
            run "$QDBUS" org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.createDesktop "$i" "Desktop $((i + 1))" >/dev/null
        done
        step "four virtual desktops in one row (was $n)"
    fi
    ok "panel layout applied"
}

# The tray's own containment is created after the layout script returns, so the script cannot
# reach it. Once the shell has written it, stop the shell (it saves on quit), add the bell to
# the shown items and start it again: the bell stays in the bar instead of behind the arrow.
tray_show_bell() {
    (( DRY_RUN )) && return 0
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc" section shown g
    local args=()
    sleep 2
    shell_stop
    # Plasma 6.8 keeps the tray's items under the tray applet itself; older releases in a
    # separate org.kde.plasma.private.systemtray containment. Take whichever this one wrote.
    section="$(awk '/^\[/ { h = $0 }
                    /^plugin=org\.kde\.plasma\.(private\.)?systemtray$/ { print h }' "$rc" | tail -1)"
    if [[ -n "$section" ]]; then
        section="${section#[}"; section="${section%]}"
        IFS='|' read -r -a gs <<< "${section//][/|}"
        for g in "${gs[@]}"; do args+=(--group "$g"); done
        shown="$(kreadconfig6 --file "$rc" "${args[@]}" --group General --key shownItems)"
        [[ ",$shown," == *",org.kde.plasma.notifications,"* ]] || \
            run kwriteconfig6 --file "$rc" "${args[@]}" --group General \
                --key shownItems "${shown:+$shown,}org.kde.plasma.notifications"
    else
        warn "could not find the tray; the bell stays behind the arrow"
    fi
    shell_start
}

# Removing a panel leaves its widgets' global shortcuts ("activate widget N") registered, so a
# second layout run would have two widgets fighting over Meta+Space. Drop every widget shortcut
# whose applet id no longer exists.
drop_stale_widget_shortcuts() {
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc" name id
    (( DRY_RUN )) && { printf '%s      would drop widget shortcuts of removed applets%s\n' "$C_DIM" "$C_OFF" >&2; return 0; }
    while IFS= read -r name; do
        id="${name##* }"
        [[ "$id" =~ ^[0-9]+$ ]] || continue
        if ! grep -q "^\[Containments\]\[[0-9]*\]\[Applets\]\[$id\]$" "$rc"; then
            "$QDBUS" org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel.unregister plasmashell "$name" >/dev/null 2>&1 || true
            step "dropped    stale shortcut: $name"
        fi
    done < <("$QDBUS" org.kde.kglobalaccel /component/plasmashell org.kde.kglobalaccel.Component.shortcutNames 2>/dev/null | grep '^activate widget ' || true)
}

# ------------------------------------------------------------------ uninstall

# The colour scheme the active look-and-feel package sets by default.
default_color_scheme() {
    local lnf dir f
    lnf="$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage || true)"
    [[ -n "$lnf" ]] || lnf="org.kde.breeze.desktop"
    for dir in "$DATA/plasma/look-and-feel" /usr/share/plasma/look-and-feel; do
        f="$dir/$lnf/contents/defaults"
        if [[ -f "$f" ]]; then
            kreadconfig6 --file "$f" --group kdeglobals --group General --key ColorScheme --default BreezeLight
            return 0
        fi
    done
    echo BreezeLight
}

uninstall() {
    CURRENT="uninstall"
    [[ -s "$MANIFEST" || -s "$BACKUP" ]] || { warn "nothing recorded, nothing to remove"; return 0; }
    # settings first, so the old theme names are back before files disappear
    local id old file groups key args g
    while IFS=$'\t' read -r id old; do
        [[ -n "$id" ]] || continue
        IFS='|' read -r file groups key <<< "$id"
        args=()
        IFS='/' read -r -a gs <<< "$groups"
        for g in "${gs[@]}"; do args+=(--group "$g"); done
        if [[ "$old" == "__UNSET__" ]]; then
            run kwriteconfig6 --notify --file "$file" "${args[@]}" --key "$key" --delete
        else
            run kwriteconfig6 --notify --file "$file" "${args[@]}" --key "$key" "$old"
        fi
    done < "$BACKUP"
    # app entries whose icon path app_icon_names named: their old line back
    local entry icon
    while IFS=$'\t' read -r entry icon; do
        if [[ -f "$entry" && -n "$icon" ]]; then run sed -i "s|^Icon=$(basename "${icon%.*}")\$|Icon=$icon|" "$entry"; fi
    done < <(cat "$STATE/named-icons-user" 2>/dev/null || true)
    run rm -f "$STATE/named-icons-user" "$STATE/named-icons"
    # a settings file we created holds nothing once its keys are gone: an empty file is the same
    # as none, so it goes (a fresh account kept empty katerc, plasmarc, krunnerrc...)
    while IFS= read -r file; do
        [[ -f "$CONF/$file" ]] && ! grep -q '[^[:space:]]' "$CONF/$file" && run rm -f "$CONF/$file"
    done < <(cut -f1 "$BACKUP" | cut -d'|' -f1 | sort -u)
    # Applying a scheme also copies its colours into kdeglobals ([Colors:*], [WM]); putting the old
    # name back is not enough, the old scheme has to be applied again. No name recorded means the
    # look-and-feel default (Fedora: BreezeLight).
    local scheme style unset=0
    scheme="$(kreadconfig6 --file kdeglobals --group General --key ColorScheme || true)"
    [[ -n "$scheme" ]] || { scheme="$(default_color_scheme)"; unset=1; }
    style="$(kreadconfig6 --file plasmarc --group Theme --key name || true)"
    if [[ -n "$scheme" && " ${PKGS[*]} " != *" $scheme "* ]]; then
        step "colour scheme back to $scheme"
        apply_scheme "$scheme" || true
        # it was the default before, keep it the default (the colours copied in are the same)
        (( unset )) && run kwriteconfig6 --notify --file kdeglobals --group General --key ColorScheme --delete
    fi
    [[ -n "$style" && " ${PKGS[*]} " != *" $style "* ]] && run plasma-apply-desktoptheme "$style" >/dev/null 2>&1 || true
    if [[ -d "$STATE/kdedefaults.orig" ]]; then
        step "look-and-feel defaults back"
        run rm -rf "$CONF/kdedefaults"
        run cp -a "$STATE/kdedefaults.orig" "$CONF/kdedefaults"
    elif [[ -e "$STATE/kdedefaults.absent" ]]; then
        run rm -rf "$CONF/kdedefaults"
    fi
    # GTK apps take the icon theme from their own settings files; plasma-changeicons rewrites them
    local icons changer
    icons="$(kreadconfig6 --file kdeglobals --group Icons --key Theme || true)"
    changer="$(ls /usr/libexec/plasma-changeicons /usr/lib/plasma-changeicons /usr/lib/*/libexec/plasma-changeicons 2>/dev/null | head -1 || true)"
    [[ -n "$icons" ]] || icons="$(kreadconfig6 --file "$CONF/kdedefaults/kdeglobals" --group Icons --key Theme --default breeze)"
    if [[ -n "$changer" ]]; then
        # like the colour scheme, the name it believes is active is a no-op: step away first
        local other=breeze-dark
        [[ "$icons" == breeze-dark ]] && other=breeze
        run "$changer" "$other" >/dev/null 2>&1 || true
        run "$changer" "$icons" >/dev/null 2>&1 || true
    fi
    # the cursor is pushed to the session, not only read from kcminputrc
    local cursor
    cursor="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
    [[ "$cursor" != "$NAME-cursors" ]] && { run plasma-apply-cursortheme "$cursor" >/dev/null 2>&1 || true; }
    retire_cursors
    xwayland_cursor
    # the session's Electron line goes with its file (the manifest); the running session forgets it too
    run systemctl --user unset-environment ELECTRON_FORCE_WINDOW_MENU_BAR >/dev/null 2>&1 || true
    # each app's restore on its own: one that fails (a file the user edited by hand) is named and the
    # rest goes on; it stopped the whole uninstall before, at the same place on every try. Its
    # backups stay in the state folder, so nothing is lost
    restore_failed=0
    restore() { run "$@" || { warn "could not undo: $(basename "$2") $3 (its backup stays in ${STATE/#$HOME/\~})"; restore_failed=1; }; }
    [[ -d "$STATE/dolphin" ]] && restore python3 "$REPO/src/dolphin/dolphin.py" restore "$STATE"
    restore python3 "$REPO/src/gtk/gtk.py" remove
    restore python3 "$REPO/src/gtk/gtk.py" unflatpak "$STATE"
    [[ -d "$STATE/jetbrains" ]] && restore python3 "$REPO/src/jetbrains/jetbrains.py" restore "$STATE"
    [[ -d "$STATE/apps" ]] && restore python3 "$REPO/src/apps/apps.py" restore "$STATE"
    if [[ -s "$STATE/vscode-editors" ]]; then
        restore python3 "$REPO/src/vscode/vscode.py" restore "$STATE"
        local cli
        while IFS= read -r cli; do
            command -v "$cli" >/dev/null 2>&1 || continue
            step "remove     $cli extension $VSCODE_ID"
            run "$cli" --uninstall-extension "$VSCODE_ID" >/dev/null 2>&1 || warn "$cli could not remove $VSCODE_ID"
        done < "$STATE/vscode-editors"
    fi
    # a dock an earlier release added goes while the shell still runs (it is a panel, not a file)
    if (( ! DRY_RUN )); then
        "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$REPO/src/retired/dock-remove.js")" >/dev/null 2>&1 || true
    fi
    # the follower stops before its files go
    run systemctl --user disable --now my-kde-follow.path >/dev/null 2>&1 || true
    # files go before the shell restarts, so it does not start against half-removed packages
    shell_stop
    if [[ -f "$STATE/layout-applied" && -f "$STATE/plasma-org.kde.plasma.desktop-appletsrc.orig" ]]; then
        step "restoring your previous panels"
        run cp "$STATE/plasma-org.kde.plasma.desktop-appletsrc.orig" "$CONF/plasma-org.kde.plasma.desktop-appletsrc"
    fi
    local path
    while IFS= read -r path; do
        [[ -n "$path" && "$path" == "$HOME"/* ]] || continue
        step "remove     ${path/#$HOME/\~}"
        run rm -rf "$path"
    done < "$MANIFEST"
    # the folder the follower lived in, and Dolphin's drop-in folder, once empty
    (( DRY_RUN )) || rmdir "$DATA/$NAME" "$CONF/systemd/user/plasma-dolphin.service.d" 2>/dev/null || true
    run systemctl --user daemon-reload >/dev/null 2>&1 || true
    # the menu entries we shadowed (Dolphin, KeePassXC) are gone: KDE's menu cache forgets them
    run kbuildsycoca6 >/dev/null 2>&1 || true
    run fc-cache -f >/dev/null 2>&1 || true
    run rm -rf "$CACHE"/icon-cache.kcache "$CACHE"/plasma_theme_*.kcache "$CACHE"/plasma-svgelements*
    shell_start
    local wp=""
    [[ -f "$STATE/layout-applied" ]] || wp="$(cat "$STATE/wallpaper.orig" 2>/dev/null || true)"
    if [[ -n "$wp" ]]; then
        sleep 3   # the shell has to be up to take a wallpaper
        run plasma-apply-wallpaperimage "${wp#file://}" >/dev/null 2>&1 || warn "could not put back wallpaper ${wp#file://}"
    fi
    # the bar's floating setting, as it was
    if [[ -s "$STATE/panel-floating.orig" ]]; then
        local pair js=""
        for pair in $(cat "$STATE/panel-floating.orig"); do
            js+="var p=panelById(${pair%%=*});if(p)p.floating=$([[ ${pair#*=} == 1 ]] && echo true || echo false);"
        done
        (( DRY_RUN )) || sleep 2
        run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" >/dev/null 2>&1 || true
    fi
    # the task bar, wherever it came from (the marker is ours)
    if grep -q '^myKdeTaskBar=true' "$CONF/plasma-org.kde.plasma.desktop-appletsrc" 2>/dev/null; then
        run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$TASK_BAR_REMOVE" >/dev/null 2>&1 || true
    fi
    # the battery we put in the trays' shown items
    if [[ -s "$STATE/tray-battery" ]]; then
        local t js=""
        for t in $(grep '^added:' "$STATE/tray-battery" | cut -d: -f2); do
            js+="panels().forEach(function(p){p.widgets(\"org.kde.plasma.systemtray\").forEach(function(w){if(w.id==$t){w.currentConfigGroup=[\"General\"];var s=w.readConfig(\"shownItems\",[]);if(typeof s===\"string\")s=s?s.split(\",\"):[];w.writeConfig(\"shownItems\",s.filter(function(x){return x!==\"org.kde.plasma.battery\";}));}});});"
        done
        [[ -n "$js" ]] && run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" >/dev/null 2>&1 || true
    fi
    # the Global Menu we put on the bar (Plasma's own widget: our clock goes with our widgets)
    if [[ -s "$STATE/menu-bar" ]]; then
        local m js=""
        for m in $(cut -d: -f3 "$STATE/menu-bar"); do
            [[ "$m" == - ]] && continue
            js+="panels().forEach(function(p){p.widgets(\"org.kde.plasma.appmenu\").forEach(function(w){if(w.id==$m)w.remove();});});"
        done
        [[ -n "$js" ]] && run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" >/dev/null 2>&1 || true
    fi
    # the Control Center we put on the bar, and the tray's items and Video Bridge icon as they were
    if [[ -s "$STATE/control-center" ]]; then
        local cc tray taken sni js=""
        while IFS=: read -r _ _ cc tray taken sni; do
            [[ "$cc" != - ]] && js+="panels().forEach(function(p){p.widgets(\"org.mykde.controlcenter\").forEach(function(w){if(w.id==$cc)w.remove();});});"
            [[ "$tray" == - ]] && continue
            js+="panels().forEach(function(p){p.widgets(\"org.kde.plasma.systemtray\").forEach(function(w){if(w.id!=$tray)return;w.currentConfigGroup=[\"General\"];"
            js+="function l(k){var v=w.readConfig(k,[]);return typeof v===\"string\"?(v?v.split(\",\"):[]):v;}"
            [[ "$taken" != - ]] && js+="var e=l(\"extraItems\");\"${taken//+/,}\".split(\",\").forEach(function(x){if(e.indexOf(x)<0)e.push(x);});w.writeConfig(\"extraItems\",e);"
            [[ "$sni" == 1 ]] && js+="w.writeConfig(\"disabledStatusNotifiers\",l(\"disabledStatusNotifiers\").filter(function(x){return x!==\"Xwayland Video Bridge\";}));"
            js+="});});"
        done < "$STATE/control-center"
        # the apps' passive icons the Control Center kept out of every tray (Background.qml) go back
        js+="panels().forEach(function(p){p.widgets(\"org.kde.plasma.systemtray\").forEach(function(w){w.currentConfigGroup=[\"General\"];"
        js+="function l(k){var v=w.readConfig(k,[]);return typeof v===\"string\"?(v?v.split(\",\"):[]):v;}"
        js+="var ours=l(\"myKdeHiddenPassive\");if(!ours.length)return;"
        js+="w.writeConfig(\"disabledStatusNotifiers\",l(\"disabledStatusNotifiers\").filter(function(x){return ours.indexOf(x)<0;}));"
        js+="w.writeConfig(\"myKdeHiddenPassive\",[]);});});"
        [[ -n "$js" ]] && run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" >/dev/null 2>&1 || true
    fi
    # the desktop's selection markers, where we turned them off
    if [[ -s "$STATE/desktop-markers.orig" ]]; then
        local d js=""
        for d in $(cat "$STATE/desktop-markers.orig"); do
            js+="desktops().forEach(function(x){if(x.id==$d){x.currentConfigGroup=[\"General\"];x.writeConfig(\"selectionMarkers\",true);}});"
        done
        run "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js" >/dev/null 2>&1 || true
    fi
    # the Meta key: the system menu's and Overview's keys as they were
    if [[ -s "$STATE/shortcuts.orig" ]] && command -v gdbus >/dev/null 2>&1; then
        local which keys
        while IFS=$'\t' read -r which keys; do
            keys="${keys#(}"; keys="${keys%,)}"
            case "$which" in
                launcher) run sc_call setForeignShortcutKeys "$SC_LAUNCHER" "$keys" >/dev/null 2>&1 || true ;;
                overview) run sc_call setForeignShortcutKeys "$SC_OVERVIEW" "$keys" >/dev/null 2>&1 || true ;;
            esac
        done < <(tac "$STATE/shortcuts.orig")
    fi
    # desktops the layout added: remove the last ones (their windows move to the others)
    if [[ -f "$STATE/desktops.orig" ]]; then
        local want n id
        want="$(cat "$STATE/desktops.orig")"
        n="$("$QDBUS" org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.count 2>/dev/null || echo 0)"
        while (( n > want && want >= 1 )); do
            id="$(kreadconfig6 --file kwinrc --group Desktops --key "Id_$n")"
            [[ -n "$id" ]] || break
            run "$QDBUS" org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.removeDesktop "$id" >/dev/null || break
            (( n-- ))
        done
        step "back to $want virtual desktop(s)"
    fi
    kwin_reconfigure
    if (( restore_failed )); then
        # the backups of what could not be restored are in it: kept, for a second try
        warn "the state folder stays (${STATE/#$HOME/\~}): fix what is named above and run --uninstall again"
        return 0
    fi
    (( DRY_RUN )) || rm -rf "$STATE"
    ok "removed; previous settings restored"
}

# What the first install changes outside single keys, saved once before anything is touched:
# - the panel file (restored on uninstall only if --layout replaced the panels),
# - the wallpaper the desktop showed,
# - ~/.config/kdedefaults, where Plasma writes the defaults of the active look-and-feel package
#   (it fills it from ours as soon as LookAndFeelPackage points at it).
snapshot_once() {
    (( DRY_RUN || ! APPLY )) && return 0
    [[ -e "$STATE/snapshot" ]] && return 0
    # an install from before snapshots existed: the current state is already ours, do not save it
    if [[ -s "$MANIFEST" ]]; then : > "$STATE/snapshot"; return 0; fi
    CURRENT="snapshot"
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc" defaults="$CONF/kdedefaults"
    [[ -f "$rc" ]] && cp "$rc" "$STATE/plasma-org.kde.plasma.desktop-appletsrc.orig"
    awk '/^\[Containments\]\[[0-9]+\]\[Wallpaper\]\[org\.kde\.image\]\[General\]$/ {w=1; next}
         /^\[/ {w=0} w && /^Image=/ {sub(/^Image=/, ""); print; exit}' "$rc" > "$STATE/wallpaper.orig" 2>/dev/null || true
    if [[ -d "$defaults" ]]; then cp -a "$defaults" "$STATE/kdedefaults.orig"; else : > "$STATE/kdedefaults.absent"; fi
    : > "$STATE/snapshot"
    step "saved your current panels, wallpaper and look-and-feel defaults"
}

# ------------------------------------------------------------------ login screen (root)
#
# Fedora 45 logs in with Plasma Login Manager. It has no theme packages: its greeter is a small
# Plasma session of the `plasmalogin` user, reading that user's own kdeglobals and plasmarc, and the
# wallpaper set in /etc/plasmalogin.conf. Theme and font files must be installed system-wide for it
# to see them. So --system puts copies of the installed my-kde files in /usr/local/share, writes the
# same settings System Settings' "Apply Plasma Settings" would, and sets the login wallpaper.
# Everything it changes is backed up once in /var/lib/my-kde and listed in /var/lib/my-kde/manifest;
# `--uninstall --system` puts it all back.

SYS_SHARE=/usr/local/share
SYS_STATE=/var/lib/my-kde

# A path, relative to /usr/local/share, that root may replace: under one of the folders the login
# screen needs, never a theme the system ships (hicolor, Breeze), never climbing out. Sent to root
# with sys_root; tools/check.py runs it on good and bad names.
sys_rel_ok() {
    case "$1" in
        ""|/*|*..*|*//*|*/) return 1 ;;
        icons/hicolor|icons/hicolor/*|icons/breeze*|icons/default|icons/default/*) return 1 ;;
        plasma/desktoptheme/?*|fonts/?*|color-schemes/?*.colors|icons/?*|union/styles/?*) return 0 ;;
    esac
    return 1
}

# An icon theme of ours (the variant's Ion, the symbolic layer, a Yaru it stands on), the only ones
# --system copies: Breeze and hicolor follow them in Inherits and the greeter has those itself.
own_icon_theme() {
    [[ "$1" =~ ^(my-kde|Yaru)(-[A-Za-z0-9]+)*$ ]]
}

# Runs as root (sent through sudo with declare -f). $1 install|uninstall, $2 the staging dir.
sys_root() {
    set -euo pipefail
    local mode="$1" stage="$2" share=/usr/local/share state=/var/lib/my-kde
    local home=/var/lib/plasmalogin conf=/etc/plasmalogin.conf
    as_greeter() { runuser -u plasmalogin -- env HOME="$home" XDG_CONFIG_HOME="$home/.config" "$@"; }
    if [[ "$mode" == uninstall ]]; then
        [[ -d "$state" ]] || { echo "nothing recorded"; return 0; }
        local f
        for f in kdeglobals plasmarc kcminputrc plasma-localerc; do
            if [[ -f "$state/greeter/$f" ]]; then
                install -o plasmalogin -g plasmalogin -m 600 "$state/greeter/$f" "$home/.config/$f"
            elif [[ -e "$state/greeter/$f.absent" ]]; then
                rm -f "$home/.config/$f"
            fi
        done
        if [[ -f "$state/plasmalogin.conf" ]]; then cp "$state/plasmalogin.conf" "$conf"
        elif [[ -e "$state/plasmalogin.conf.absent" ]]; then rm -f "$conf"; fi
        while IFS= read -r f; do
            [[ "$f" == "$share"/* || "$f" == "$home"/wallpapers/* ]] && rm -rf "$f"
        done < "$state/manifest"
        # folders this made, deepest first, if nothing else moved in
        [[ -f "$state/dirs" ]] && sort -r "$state/dirs" | while IFS= read -r f; do rmdir "$f" 2>/dev/null || true; done
        fc-cache -f /usr/local/share/fonts >/dev/null 2>&1 || true
        rm -rf "$state"
        echo "login screen back to how it was"
        return 0
    fi
    # first time: keep what we are about to change
    mkdir -p "$state/greeter"
    touch "$state/manifest" "$state/dirs"
    local f
    for f in kdeglobals plasmarc kcminputrc plasma-localerc; do
        [[ -e "$state/greeter/$f" || -e "$state/greeter/$f.absent" ]] && continue
        if [[ -f "$home/.config/$f" ]]; then cp "$home/.config/$f" "$state/greeter/$f"
        else : > "$state/greeter/$f.absent"; fi
    done
    if [[ ! -e "$state/plasmalogin.conf" && ! -e "$state/plasmalogin.conf.absent" ]]; then
        if [[ -f "$conf" ]]; then cp "$conf" "$state/plasmalogin.conf"; else : > "$state/plasmalogin.conf.absent"; fi
    fi
    # makes a folder, remembering every level that was not there yet
    mkdirs() {
        local d="$1" missing=()
        while [[ ! -d "$d" ]]; do missing+=("$d"); d="$(dirname "$d")"; done
        for d in "${missing[@]}"; do grep -qxF "$d" "$state/dirs" || echo "$d" >> "$state/dirs"; done
        mkdir -p "$1"
    }
    # files: the greeter only sees system-wide ones. What an earlier version copied and this one
    # no longer ships (its own cursors, once) goes first.
    local rel kept
    kept="$(mktemp)"
    while IFS= read -r f; do
        if [[ "$f" == "$share"/* ]] && ! grep -qxF "${f#"$share"/}" "$stage/files"; then rm -rf "$f"
        else echo "$f" >> "$kept"; fi
    done < "$state/manifest"
    mv "$kept" "$state/manifest"
    # every path root deletes and copies is one of ours, under a folder of ours: a name read from a
    # file the user can write (an index.theme's Inherits) never reaches rm -rf as root
    while IFS= read -r rel; do
        sys_rel_ok "$rel" || { echo "refused: $rel" >&2; return 1; }
    done < "$stage/files"
    while IFS= read -r rel; do
        rm -rf "${share:?}/$rel"
        mkdirs "$(dirname "$share/$rel")"
        cp -r "$stage/share/$rel" "$share/$rel"
        chmod -R a+rX "$share/$rel"
        grep -qxF "$share/$rel" "$state/manifest" || echo "$share/$rel" >> "$state/manifest"
    done < "$stage/files"
    fc-cache -f "$share/fonts" >/dev/null 2>&1 || true
    command -v restorecon >/dev/null && restorecon -R "$share" >/dev/null 2>&1 || true
    mkdirs "$home/wallpapers"
    chown plasmalogin:plasmalogin "$home/wallpapers"
    install -o plasmalogin -g plasmalogin -m 644 "$stage/wallpaper.jpg" "$home/wallpapers/my-kde.jpg"
    grep -qxF "$home/wallpapers/my-kde.jpg" "$state/manifest" || echo "$home/wallpapers/my-kde.jpg" >> "$state/manifest"
    # settings, as the greeter's own user so the files keep their owner
    local file group key value args g
    while IFS=$'\t' read -r file group key value; do
        args=()
        IFS='/' read -r -a gs <<< "$group"
        for g in "${gs[@]}"; do args+=(--group "$g"); done
        as_greeter kwriteconfig6 --file "$home/.config/$file" "${args[@]}" --key "$key" "$value"
    done < "$stage/settings"
    kwriteconfig6 --file "$conf" --group Greeter --group Wallpaper --group org.kde.image --group General \
        --key Image "file://$home/wallpapers/my-kde.jpg"
    echo "login screen themed"
}

system_greeter_ok() {
    [[ -x /usr/libexec/plasma-login-greeter ]] && id plasmalogin >/dev/null 2>&1
}

system_install() {
    CURRENT="system"
    if ! system_greeter_ok; then
        warn "no Plasma Login Manager here (SDDM is not supported yet); login screen left as it is"
        return 0
    fi
    # the login screen takes the variant the desktop has
    local need=("$DATA/plasma/desktoptheme/$PKG" "$DATA/fonts/$NAME" "$DATA/color-schemes/$PKG.colors"
                "$DATA/icons/$PKG" "$DATA/wallpapers/$NAME/contents/images/3840x2160.jpg")
    local f
    for f in "${need[@]}"; do
        [[ -e "$f" ]] || die "install the theme for your user first (./install.sh), then --system: missing ${f/#$HOME/\~}"
    done
    local stage; stage="$(mktemp -d)"
    mkdir -p "$stage/share"
    # what goes to /usr/local/share, relative paths
    local rels=("plasma/desktoptheme/$PKG" "fonts/$NAME" "color-schemes/$PKG.colors" "icons/$PKG")
    # the icon theme is an index over Ion, Yaru and the symbolic layer: they go too, and only they.
    # Breeze and hicolor come after them in Inherits, and the greeter has those in /usr/share; the
    # user's own ~/.local/share/icons/hicolor (Chrome's web apps, Teams) was copied system-wide
    # as root here once, and its removal emptied /usr/local/share/icons/hicolor of whatever else
    # had been installed there
    for f in $(sed -n 's/^Inherits=//p' "$DATA/icons/$PKG/index.theme" | tr ',' ' '); do
        own_icon_theme "$f" && [[ -d "$DATA/icons/$f" ]] && rels+=("icons/$f")
    done
    [[ -d "$DATA/union/styles/$PKG" ]] && rels+=("union/styles/$PKG")
    for f in "${rels[@]}"; do
        mkdir -p "$(dirname "$stage/share/$f")"
        cp -r "$DATA/$f" "$stage/share/$f"
        printf '%s\n' "$f" >> "$stage/files"
    done
    # the pointer the desktop uses, when it is ours: the greeter's KWin finds /usr/local/share/icons
    local cursor
    cursor="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
    if [[ -f "$HOME/.icons/$cursor/cursors/left_ptr" ]] && [[ -d "$BUILD/cursors/$cursor" ]]; then
        mkdir -p "$stage/share/icons"
        cp -r "$HOME/.icons/$cursor" "$stage/share/icons/$cursor"
        printf '%s\n' "icons/$cursor" >> "$stage/files"
    fi
    cp "$DATA/wallpapers/$NAME/contents/images/3840x2160.jpg" "$stage/wallpaper.jpg"
    # the settings "Apply Plasma Settings" would copy: colours, fonts, styles, icons
    python3 - "$DATA/color-schemes/$PKG.colors" > "$stage/settings" <<'EOF'
import sys
group = None
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.rstrip("\n")
    if line.startswith("["):
        group = line.strip("[]").replace("][", "/")
        continue
    if "=" not in line or group is None:
        continue
    if group.startswith(("Colors:", "ColorEffects:")) or group == "WM":
        k, v = line.split("=", 1)
        print("kdeglobals\t%s\t%s\t%s" % (group, k, v))
EOF
    local g key
    {
        printf 'kdeglobals\tGeneral\tColorScheme\t%s\n' "$PKG"
        for key in font fixed menuFont toolBarFont smallestReadableFont XftAntialias XftHintStyle XftSubPixel; do
            printf 'kdeglobals\tGeneral\t%s\t%s\n' "$key" "$(kreadconfig6 --file kdeglobals --group General --key "$key")"
        done
        printf 'kdeglobals\tWM\tactiveFont\t%s\n' "$(kreadconfig6 --file kdeglobals --group WM --key activeFont)"
        printf 'kdeglobals\tKDE\twidgetStyle\t%s\n' "$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle --default Breeze)"
        printf 'kdeglobals\tKDE\tunionStyle\t%s\n' "$(kreadconfig6 --file kdeglobals --group KDE --key unionStyle --default breeze)"
        printf 'kdeglobals\tIcons\tTheme\t%s\n' "$PKG"
        printf 'plasmarc\tTheme\tname\t%s\n' "$PKG"
        printf 'kcminputrc\tMouse\tcursorTheme\t%s\n' "$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
        local lct; lct="$(kreadconfig6 --file plasma-localerc --group Formats --key LC_TIME || true)"
        if [[ -n "$lct" ]]; then printf 'plasma-localerc\tFormats\tLC_TIME\t%s\n' "$lct"; fi
    } >> "$stage/settings"
    chmod -R a+rX "$stage"
    step "login screen: files to $SYS_SHARE, settings to the greeter, wallpaper (asks for sudo)"
    if (( DRY_RUN )); then
        run sudo bash -c "sys_root install $stage"
    else
        sudo bash -c "$(declare -f sys_root sys_rel_ok); sys_root install '$stage'" || die "could not theme the login screen"
        ok "login screen themed; you see it at the next login"
    fi
    rm -rf "$stage"
}

system_uninstall() {
    CURRENT="system"
    system_greeter_ok || return 0
    step "login screen: put back as it was (asks for sudo)"
    if (( DRY_RUN )); then run sudo bash -c "sys_root uninstall"; return 0; fi
    sudo bash -c "$(declare -f sys_root sys_rel_ok); sys_root uninstall /nonexistent" || die "could not restore the login screen"
}

# ------------------------------------------------------------------ retired parts

# What an earlier release installed and this one no longer has, taken away on update:
# - the accents (palette accents.retired: Ubuntu's, replaced by macOS's on 2026-12-21): every file of
#   theirs the manifest lists, so System Settings no longer offers their global themes. A Yaru icon
#   theme stays while a current accent stands on it (pink on Yaru-magenta, green on Yaru-olive,
#   graphite on Yaru-sage);
# - the dock (removed 2026-12-21, the user): its panel, its Dock editions of the global themes and
#   its two widgets (the Downloads stack and the trash);
# - Konsole's own tab style sheets and their close buttons (2026-12-23), once no Konsole is open.
retire_old() {
    local f n=0 rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc" out konsole_open=0
    # a Konsole still open draws its tabs' close button from the old files; they go once none is
    pgrep -u "$UID" -x konsole >/dev/null 2>&1 && konsole_open=1
    if (( APPLY )) && grep -q '^myKdeDock=true' "$rc" 2>/dev/null; then
        if (( DRY_RUN )); then run "$QDBUS" org.kde.plasmashell /PlasmaShell evaluateScript "<remove the old dock>"
        else
            out="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$REPO/src/retired/dock-remove.js")" 2>&1)" \
                || warn "Plasma refused to remove the old dock: $out"
            # the system menu goes back in its place on the bar in the one shell restart at the end
            ORDER_ASKED=1
            ok "the old dock is gone (the dock was removed from my-kde)"
        fi
    fi
    while IFS= read -r f; do
        [[ -n "$f" ]] || continue
        if [[ -e "$f" ]]; then run rm -rf "$f"; n=$((n + 1)); fi
        (( DRY_RUN )) || { grep -vxF "$f" "$MANIFEST" > "$MANIFEST.tmp" || true; mv "$MANIFEST.tmp" "$MANIFEST"; }
    done < <(python3 - "$REPO/palette/my-kde.json" "$MANIFEST" "$konsole_open" <<'PY'
import json, os, re, sys
a = json.load(open(sys.argv[1], encoding="utf-8"))["accents"]
kept_yaru = set(a["yaru"].values())
pats = [r"org\.mykde\.desktop(\.[a-z]+)*\.dock", r"org\.mykde\.(stack|trash)"]
if sys.argv[3] == "0":
    pats.append(r"my-kde(-[a-z]+)*-(tabs\.css|tab-close(-hover)?\.svg)")
for x in a.get("retired", []):
    x = re.escape(x)
    pats.append(r"my-kde(-light)?-%s(\.colors|\.colorscheme|\.profile|\.theme|-tabs\.css|-tab-close(-hover)?\.svg)?" % x)
    pats.append(r"org\.mykde\.desktop(\.light)?\.%s" % x)
    if x not in kept_yaru:
        pats.append(r"Yaru-%s(-dark)?" % x)
rx = re.compile("^(%s)$" % "|".join(pats))
for line in open(sys.argv[2], encoding="utf-8"):
    line = line.rstrip("\n")
    if line and rx.match(os.path.basename(line)):
        print(line)
PY
)
    (( DRY_RUN )) || rm -f "$STATE/edition" "$STATE/bar-elbow"
    (( n )) && ok "removed $n files of what this release no longer has (Ubuntu's accents, the dock, Konsole's tab style)"
    return 0
}

# Earlier installs from main shipped their own cursors; the theme now keeps Breeze's (the user's
# choice, 2026-12-11). An earlier install is put back: the cursor setting returns to what it was before
# that install (or Breeze), and the cursor files go.
retire_cursors() {
    local old="$DATA/icons/$NAME-cursors" defs="$CONF/kdedefaults/kcminputrc" cur prev
    # choosing the global theme wrote its cursor into Plasma's defaults layer: our defaults say Breeze now
    if [[ "$(kreadconfig6 --file "$defs" --group Mouse --key cursorTheme 2>/dev/null || true)" == "$NAME-cursors" ]]; then
        run kwriteconfig6 --file "$defs" --group Mouse --key cursorTheme breeze_cursors
        step "cursor default back to breeze_cursors"
        run plasma-apply-cursortheme breeze_cursors >/dev/null 2>&1 || true
    fi
    cur="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme || true)"
    if [[ "$cur" == "$NAME-cursors" ]]; then
        prev="$(grep -F "kcminputrc|Mouse|cursorTheme"$'\t' "$BACKUP" 2>/dev/null | head -1 | cut -f2 || true)"
        if [[ -z "$prev" || "$prev" == __UNSET__ || "$prev" == "$NAME-cursors" ]]; then
            run kwriteconfig6 --notify --file kcminputrc --group Mouse --key cursorTheme --delete
            prev=breeze_cursors
        else
            run kwriteconfig6 --notify --file kcminputrc --group Mouse --key cursorTheme "$prev"
        fi
        step "cursor back to $prev"
        run plasma-apply-cursortheme "$prev" >/dev/null 2>&1 || true
    fi
    if [[ -e "$old" ]]; then
        step "remove     ${old/#$HOME/\~}"
        run rm -rf "$old"
        if (( ! DRY_RUN )) && [[ -f "$MANIFEST" ]]; then
            grep -vxF "$old" "$MANIFEST" > "$MANIFEST.tmp" || true
            mv "$MANIFEST.tmp" "$MANIFEST"
        fi
    fi
    return 0
}

# ------------------------------------------------------------------ doctor

# What the last install left behind for --doctor: the Plasma version
remember_versions() {
    (( DRY_RUN )) && return 0
    echo "$PLASMA_VER" > "$STATE/plasma-version"
    rm -f "$STATE/breeze-icons"   # kept by installs before 1.3.0, when the theme drew its own icons
}

# --doctor: after an update, what of the theme still holds. Reads only; every finding says
# what to do. Exit status 1 when anything needs attention.
DOC_ISSUES=0
doc_bad() { warn "$*"; DOC_ISSUES=$((DOC_ISSUES + 1)); }

doctor() {
    local was f

    CURRENT="plasma"
    was="$(cat "$STATE/plasma-version" 2>/dev/null || true)"
    if [[ -z "$was" ]]; then
        step "Plasma $PLASMA_VER (no install recorded its version yet: ./install.sh does)"
    elif [[ "$was" != "$PLASMA_VER" ]]; then
        doc_bad "Plasma went from $was to $PLASMA_VER since the last install: run ./install.sh, then look at the findings below"
    else
        ok "Plasma $PLASMA_VER, as at the last install"
    fi

    CURRENT="aurorae"
    local d found=0
    for d in /usr/lib64/qt6/plugins /usr/lib/qt6/plugins /usr/lib/*/qt6/plugins; do
        [[ -e "$d/org.kde.kdecoration3/org.kde.kwin.aurorae.so" ]] && found=1
    done
    if (( found )); then ok "Aurorae is there (window decoration)"
    else doc_bad "Aurorae is gone, windows fall back to Breeze: sudo dnf install aurorae"; fi

    CURRENT="appstyle"
    local dir ver want
    IFS='|' read -r dir ver <<< "$(union_breeze)"
    want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["input-version"])' "$BUILD/union/$NAME/metadata.json")"
    if [[ -z "$dir" ]] || ! command -v union-styletool >/dev/null 2>&1; then
        doc_bad "Union is not installed, applications draw in Breeze: sudo dnf install plasma-union"
    elif [[ "$ver" != "$want" ]]; then
        doc_bad "Union's CSS format is now $ver, our style is written for $want: applications draw in Breeze until the style is ported"
    else
        ok "Union $ver, the format our style is written for"
    fi

    CURRENT="dolphin"
    # the places sidebar's inset rides on how Dolphin is started (dolphin.py launch): the D-Bus
    # service must still go through plasma-dolphin.service, and both ways must still carry the sheet
    if command -v dolphin >/dev/null 2>&1; then
        local svc entry="$DATA/applications/org.kde.dolphin.desktop" dropin="$CONF/systemd/user/plasma-dolphin.service.d/my-kde.conf"
        svc="$(grep -h '^SystemdService=' /usr/share/dbus-1/services/org.kde.dolphin.FileManager1.service 2>/dev/null || true)"
        if [[ "$svc" != "SystemdService=plasma-dolphin.service" ]]; then
            doc_bad "Dolphin's D-Bus service no longer starts plasma-dolphin.service: a folder opened from another app has no sidebar inset (src/dolphin/dolphin.py launch)"
        elif ! grep -q -- '-stylesheet' "$dropin" 2>/dev/null; then
            doc_bad "plasma-dolphin.service starts Dolphin without our style sheet: ./install.sh dolphin"
        elif ! grep -q -- '^Exec=.*-stylesheet' "$entry" 2>/dev/null; then
            doc_bad "Dolphin's menu entry starts it without our style sheet: ./install.sh dolphin"
        else
            ok "Dolphin starts with the sidebar's style sheet (menu entry, D-Bus service)"
        fi
    fi

    CURRENT="plasmoids"
    # the Control Center reads KDE's network, Bluetooth, audio, media and KDE Connect modules, some of
    # them Plasma's private ones: after an update each tile must still find its module and types
    local ccdir="$DATA/plasma/plasmoids/org.mykde.controlcenter/contents/ui" runner probe
    if [[ -d "$ccdir" ]]; then
        runner="$(command -v qml-qt6 || command -v qml6 || true)"
        local qmlroot mod gone=() bad=""
        qmlroot="$(qtpaths6 --query QT_INSTALL_QML 2>/dev/null || echo /usr/lib64/qt6/qml)"
        if [[ -n "$runner" ]]; then
            probe="$(QT_FORCE_STDERR_LOGGING=1 QT_QPA_PLATFORM=offscreen timeout 30 "$runner" "$REPO/src/bar/control-center-probe.qml" -- "$ccdir" 2>&1 || true)"
            bad="$(grep -o 'bad .*' <<< "$probe" | sed "s|file://$ccdir/||g" || true)"
            # the phones' row needs KDE Connect, which a machine may well not have: not a finding
            [[ -f "$qmlroot/org/kde/kdeconnect/qmldir" ]] || bad="$(grep -v '^bad Phones\.qml' <<< "$bad" || true)"
            if [[ -z "$bad" ]]; then ok "the Control Center's tiles find every module they read"
            else doc_bad "Control Center: $(tr '\n' ';' <<< "$bad") (a Plasma update moved it: that tile stays empty)"; fi
        else
            # without Qt's qml runner (qt6-qtdeclarative-devel), at least every module must be there
            for mod in $(sed -n 's/^import \(org\.kde\.[A-Za-z0-9_.]*\).*/\1/p' "$ccdir"/*.qml | sort -u); do
                [[ "$mod" == org.kde.kdeconnect ]] && continue   # optional, as above
                [[ -f "$qmlroot/${mod//.//}/qmldir" ]] || gone+=("$mod")
            done
            if (( ${#gone[@]} )); then doc_bad "Control Center: modules gone: ${gone[*]} (that tile stays empty)"
            else ok "the Control Center's modules are all installed (types not checked: no qml-qt6)"; fi
        fi
        # Klipper lives only while something in plasmashell holds it, the Control Center since the
        # tray's clipboard widget left (Klipper.qml): with it gone the history stops and Meta+V is dead
        local owner
        if grep -q '^done:[^:]*:[0-9]' "$STATE/control-center" 2>/dev/null && pgrep -x plasmashell >/dev/null; then
            owner="$(gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus \
                     --method org.freedesktop.DBus.NameHasOwner org.kde.klipper 2>/dev/null || true)"
            if [[ "$owner" == "(true,)" ]]; then ok "the clipboard's history runs (Klipper is on the bus)"
            else doc_bad "Klipper is not running: no clipboard history, Meta+V does nothing (the Control Center keeps it, Klipper.qml)"; fi
        fi
    fi

    CURRENT="settings"
    # what an install chose, as each component sets it; System Settings can change any of them
    local want_cfg=(
        "kdeglobals|General|ColorScheme|$PKG"
        "kdeglobals|Icons|Theme|$PKG"
        "kdeglobals|KDE|LookAndFeelPackage|$LNF_PKG"
        "plasmarc|Theme|name|$PKG"
        "kwinrc|org.kde.kdecoration2|theme|__aurorae__svg__$PKG"
        "kwinrc|TabBox|LayoutName|$NAME"
    )
    [[ -n "$dir" && "$ver" == "$want" ]] && want_cfg+=("kdeglobals|KDE|widgetStyle|Union" "kdeglobals|KDE|unionStyle|$PKG")
    local line file group key value cur off=0
    for line in "${want_cfg[@]}"; do
        IFS='|' read -r file group key value <<< "$line"
        cur="$(kreadconfig6 --file "$file" --group "$group" --key "$key" 2>/dev/null || true)"
        if [[ "$cur" != "$value" ]]; then
            doc_bad "$file [$group] $key is \"${cur:-unset}\", the theme sets \"$value\": ./install.sh puts it back"
            off=1
        fi
    done
    # either Aurorae plugin draws our SVG decoration; KWin 6.8 moves the old name to the new one itself
    cur="$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library 2>/dev/null || true)"
    if [[ "$cur" != org.kde.kwin.aurorae && "$cur" != org.kde.kwin.aurorae.v2 ]]; then
        doc_bad "kwinrc [org.kde.kdecoration2] library is \"${cur:-unset}\", the theme sets \"$(aurorae_lib)\": ./install.sh puts it back"
        off=1
    fi
    (( off )) || ok "colours, icons, Plasma style, decoration, application style and Alt+Tab are ours ($VARIANT, $ACCENT)"

    CURRENT="shortcuts"
    local ov
    ov="$(sc_call shortcutKeys "$SC_OVERVIEW" 2>/dev/null || true)"
    if [[ "$ov" == *"[$KEY_META, 0, 0, 0]"* ]]; then ok "Meta opens Overview"
    else doc_bad "Meta does not open Overview (now: ${ov:-no answer}): ./install.sh sets it again"; fi

    CURRENT="panels"
    # the bar lives in Plasma's own panel file, which a layout chosen in System Settings
    # or a reset replaces wholesale (2026-12-21: the panels were gone and every other check passed)
    local rc="$CONF/plasma-org.kde.plasma.desktop-appletsrc" have
    have="$(python3 - "$rc" <<'PY' 2>/dev/null || true
import configparser, sys
cp = configparser.RawConfigParser(strict=False, interpolation=None)
cp.optionxform = str
cp.read(sys.argv[1], encoding="utf-8")
panels, bar, dock = set(), False, False
for s in cp.sections():
    if cp.get(s, "plugin", fallback="") == "org.kde.panel" and s.count("][") == 1:
        panels.add(s)
for s in cp.sections():
    parent = next((p for p in panels if s.startswith(p + "][")), None)
    if parent and cp.get(s, "plugin", fallback="") == "org.mykde.clockdrawer":
        bar = True
    if s.endswith("][General") and s[:-len("][General")] in panels and cp.get(s, "myKdeDock", fallback="") == "true":
        dock = True
print(" ".join(x for x, on in (("bar", bar), ("dock", dock)) if on))
PY
)"
    if [[ -f "$STATE/layout-applied" && "$have" != *bar* ]]; then
        doc_bad "the my-kde top bar is gone from your panels: ./install.sh --layout puts it back (and saves the panels you have)"
    fi
    # the dock an earlier release added: ./install.sh takes it away (retire_old)
    [[ "$have" == *dock* ]] && doc_bad "the old my-kde dock is still there: ./install.sh removes it"
    [[ ( "$have" == *bar* || ! -f "$STATE/layout-applied" ) && "$have" != *dock* ]] && ok "the panels are ours${have:+ ($have)}"
    # a bar made anew (System Settings applying the theme's layout, a reset) is not in the once-per-bar
    # record, so its tray may hold the system items the Control Center took, and its arrow
    # (2026-12-23). A bar recorded there is the user's to change.
    local stray
    stray="$("$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
        'panels().forEach(function(p){if(!p.widgets("org.mykde.clockdrawer").length)return;p.widgets("org.kde.plasma.systemtray").forEach(function(t){t.currentConfigGroup=["General"];if(String(t.readConfig("extraItems","")).indexOf("org.kde.plasma.networkmanagement")>=0)print(p.id+" ");});});' 2>/dev/null || true)"
    for line in $stray; do
        cut -d: -f2 "$STATE/control-center" 2>/dev/null | grep -qx "$line" \
            || doc_bad "the bar was made anew and its tray holds the items the Control Center took: ./install.sh plasma takes them out"
    done

    CURRENT="files"
    # installed copies against a fresh build: an install that did not finish, or a git pull without one
    local pairs=() v id stale=() missing=()
    for v in "${PKGS[@]}"; do
        pairs+=("color-schemes/$v.colors|$DATA/color-schemes/$v.colors"
                "plasma-style/$v|$DATA/plasma/desktoptheme/$v"
                "aurorae/$v|$DATA/aurorae/themes/$v"
                "icons/$v|$DATA/icons/$v")
    done
    pairs+=("fonts/$NAME|$DATA/fonts/$NAME" "wallpaper/$NAME|$DATA/wallpapers/$NAME"
            "switcher/$NAME|$DATA/kwin/tabbox/$NAME")
    for id in $(all_lnf); do pairs+=("look-and-feel/$id|$DATA/plasma/look-and-feel/$id"); done
    for f in "$BUILD"/plasmoids/*/; do id="$(basename "$f")"; pairs+=("plasmoids/$id|$DATA/plasma/plasmoids/$id"); done
    local src dst
    for line in "${pairs[@]}"; do
        IFS='|' read -r src dst <<< "$line"
        if [[ ! -e "$dst" ]]; then missing+=("${dst/#$HOME/\~}")
        # only what the build holds counts: install adds files of its own to some (the Plasma
        # style's empty icon files, Yaru's app icons in the icon themes)
        elif diff -rq "$BUILD/$src" "$dst" 2>&1 | grep -qv "^Only in $dst"; then stale+=("${dst/#$HOME/\~}"); fi
    done
    while IFS= read -r f; do
        [[ -z "$f" || -e "$f" ]] && continue
        [[ " ${missing[*]} " == *" ${f/#$HOME/\~} "* ]] || missing+=("${f/#$HOME/\~}")
    done < "$MANIFEST"
    (( ${#missing[@]} )) && doc_bad "missing: ${missing[*]} (./install.sh writes them again)"
    (( ${#stale[@]} )) && doc_bad "older than this checkout: ${stale[*]} (./install.sh updates them)"
    (( ${#missing[@]} + ${#stale[@]} )) || ok "${#pairs[@]} installed packages match this checkout"

    CURRENT="style"
    # a Breeze Plasma style file we neither ship nor list as left out on purpose: Plasma draws
    # that part in Breeze (src/doctor/breeze-style-unshipped.txt lists the ones we leave out)
    local breeze=/usr/share/plasma/desktoptheme/default ours="$BUILD/plasma-style/$NAME" new=()
    if [[ -d "$breeze" ]]; then
        while IFS= read -r f; do
            [[ -e "$ours/$f.svg" || -e "$ours/$f.svgz" ]] && continue
            # icons/*: c_plasma puts an empty file in the installed style for each of Breeze's
            [[ -e "$DATA/plasma/desktoptheme/$NAME/$f.svg" ]] && continue
            grep -qxF "$f" "$REPO/src/doctor/breeze-style-unshipped.txt" && continue
            new+=("$f")
        done < <(cd "$breeze" && find . -name '*.svg*' | sed 's|^\./||; s/\.svgz\{0,1\}$//' | LC_ALL=C sort -u)
        if (( ${#new[@]} )); then
            doc_bad "Breeze's Plasma style has parts ours does not: ${new[*]} (they draw in Breeze; tools/build.py needs them)"
        else
            ok "every part of Breeze's Plasma style is ours or left out on purpose"
        fi
    fi

    CURRENT="icons"
    # Yaru and the layer are what every icon comes from; a variant's theme names them in Inherits
    off=0
    local t
    for t in $(sed -n 's/^Inherits=//p' "$DATA/icons/$PKG/index.theme" 2>/dev/null | tr ',' ' '); do
        [[ "$t" == breeze* || "$t" == hicolor ]] && continue
        [[ -e "$DATA/icons/$t/index.theme" ]] || { doc_bad "icon theme $t is missing: ./install.sh icons"; off=1; }
    done
    [[ -e "$DATA/icons/$PKG/index.theme" ]] || { doc_bad "icon theme $PKG is missing: ./install.sh icons"; off=1; }
    (( off )) || ok "Yaru and its symbolic layer are in place"

    CURRENT="cursors"
    # the pointer: ours, where install chose it once; a pointer the user picked later is theirs
    local ctheme cnow
    ctheme="$(cat "$STATE/cursor" 2>/dev/null || true)"
    if [[ -n "$ctheme" ]]; then
        cnow="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
        if [[ ! -f "$HOME/.icons/$ctheme/cursors/left_ptr" ]]; then doc_bad "the pointer $ctheme is missing: ./install.sh cursors"
        elif [[ "$cnow" == "$ctheme" ]]; then ok "the pointer is macOS's ($ctheme)"
        else ok "the pointer is $cnow (picked after install; ours, $ctheme, stays installed)"; fi
    fi
    # X11 apps read the pointer from the X resources, which Plasma writes only as Xwayland starts
    local xcur
    if [[ -n "${DISPLAY:-}" ]] && command -v xrdb >/dev/null; then
        xcur="$(xrdb -query 2>/dev/null | sed -n 's/^Xcursor\.theme:[[:space:]]*//p')"
        cnow="$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)"
        if [[ -n "$xcur" && "$xcur" != "$cnow" ]]; then doc_bad "X11 apps use the pointer $xcur, not $cnow: ./install.sh cursors"
        else ok "X11 apps use the same pointer"; fi
    fi

    CURRENT="plasma"
    # Electron apps keep their menus in their windows while the bar has the Global Menu
    if [[ ! -f "$CONF/environment.d/60-my-kde-electron-menu.conf" ]]; then doc_bad "Electron apps would lose their menus: ./install.sh plasma"
    elif ! systemctl --user show-environment 2>/dev/null | grep -qx 'ELECTRON_FORCE_WINDOW_MENU_BAR=1'; then doc_bad "Electron's menu line is not in this session yet: log in again, or ./install.sh plasma"
    else ok "Electron apps keep their menus in their windows"
        # an Electron app started before the line was set keeps its menu out of reach until restarted
        # the main process only: Electron's helpers carry --type= (and rewrite their command line)
        local ep name stale=()
        for ep in $(pgrep -f '^(/usr/share/code/code|/usr/lib/slack/slack|/opt/Freelens/freelens)( |$)' || true); do
            [[ "$(tr '\0' ' ' < "/proc/$ep/cmdline" 2>/dev/null)" == *--type=* ]] && continue
            tr '\0' '\n' < "/proc/$ep/environ" 2>/dev/null | grep -qx 'ELECTRON_FORCE_WINDOW_MENU_BAR=1' && continue
            name="$(basename "$(readlink "/proc/$ep/exe" 2>/dev/null || echo "?")")"
            [[ " ${stale[*]} " == *" $name "* ]] || stale+=("$name")
        done
        (( ${#stale[@]} )) && doc_bad "started before Electron's menu line, menus out of reach until restarted (after logging in again): ${stale[*]}"
    fi

    CURRENT="fonts"
    local fam fams; fams="$(fc-list : family 2>/dev/null)"
    off=0
    for fam in "$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["fonts"]["ui"])' "$REPO/palette/my-kde.json")" \
               "$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["fonts"]["mono"])' "$REPO/palette/my-kde.json")"; do
        grep -qxF "$fam" <<< "$fams" || { doc_bad "font $fam is not found by fontconfig: ./install.sh fonts"; off=1; }
    done
    (( off )) || ok "Ubuntu Sans and Ubuntu Sans Mono are found"

    CURRENT="follow"
    if [[ -e "$CONF/systemd/user/my-kde-follow.path" ]]; then
        if systemctl --user is-active --quiet my-kde-follow.path 2>/dev/null; then
            ok "the follower is running (a theme switch in System Settings reaches every component)"
        else
            doc_bad "the follower is not running: systemctl --user enable --now my-kde-follow.path"
        fi
    fi

    CURRENT="system"
    if [[ -d "$SYS_STATE" ]]; then
        step "the login screen keeps its own copy: after a theme update, ./install.sh --system"
    fi

    CURRENT="doctor"
    if (( DOC_ISSUES )); then
        warn "$DOC_ISSUES finding(s) above"
        return 1
    fi
    ok "the theme is whole"
}

# ------------------------------------------------------------------ main

preflight

if (( DOCTOR )); then
    CURRENT="build"
    python3 "$REPO/tools/build.py" >/dev/null
    if doctor; then exit 0; else exit 1; fi
fi

# One my-kde run at a time: the follower takes the same lock, so a theme switch made just before
# this does not run alongside it (both wrote kdeglobals and restarted the shell)
if (( ! DRY_RUN )); then
    exec 9> "$STATE/lock"
    if ! flock -n 9; then
        step "waiting for the follower or another install to finish (up to 2 minutes)"
        flock -w 120 9 || die "another my-kde run is still busy; try again in a minute"
    fi
fi

if (( UNINSTALL )); then
    uninstall
    if (( SYSTEM )); then system_uninstall
    elif [[ -d "$SYS_STATE" ]]; then warn "the login screen is still themed: ./install.sh --uninstall --system puts it back"
    fi
    exit 0
fi

snapshot_once

# the follower would react to the writes below while they are half done: hold it until the end
# (the EXIT trap lets it go on every way out)
follow_hold

CURRENT="build"
step "python3 tools/build.py"
python3 "$REPO/tools/build.py" >/dev/null

CURRENT="cursors"
retire_cursors
CURRENT="retired"
retire_old

for c in "${WANTED[@]}"; do
    CURRENT="$c"
    CHANGED=0
    "c_$c"
done
(( APPLY && ! DRY_RUN )) && { echo "$VARIANT" > "$STATE/variant"; echo "$ACCENT" > "$STATE/accent"; rm -f "$STATE/foreign"; }
remember_versions
follow_release

# One stop and start of the shell for everything this run needs it for: it loads widget code and
# its application style only at start, and the order the bar scripts asked for (myKdeOrder) is
# written while it is stopped, because it saves its own on quit: what a script wrote may reach the
# file only then. An order a failed run left behind is taken too.
appletsrc="$CONF/plasma-org.kde.plasma.desktop-appletsrc"
(( APPLY )) && python3 "$REPO/src/bar/panel_order.py" check "$appletsrc" && ORDER_ASKED=1
if (( APPLY && (RESTART_SHELL || ORDER_ASKED) )); then
    CURRENT="shell"; step "restart the shell (new widget code, application style, icons or the bar's order)"
    shell_stop
    if (( ! DRY_RUN )) && python3 "$REPO/src/bar/panel_order.py" check "$appletsrc"; then
        python3 "$REPO/src/bar/panel_order.py" apply "$appletsrc" || warn "could not write the bar's new order"
    fi
    # again here: applications still running on the old style refill Union's cache in between
    run rm -rf "$CACHE/union"
    shell_start
    if (( ! DRY_RUN )); then
        # and once more when everything has settled: applications that were running (the file
        # dialog portal, kded, akonadi agents...) get the style and the palette change one after the
        # other and can still write an entry compiled from the new style with the old palette; a
        # file dialog opened later then had black fields and invisible text in the light variant
        sleep 3
        rm -rf "$CACHE/union"
    fi
fi
if (( LAYOUT )); then apply_layout
elif [[ ! -f "$STATE/layout-applied" ]] && (( ! DRY_RUN )); then
    CURRENT="layout"; step "your panels were left as they are: ./install.sh --layout puts in the top bar (backs them up first)"
fi
if [[ -n "$TASK_BAR" ]]; then task_bar "$TASK_BAR"; fi
if (( SYSTEM )); then system_install
elif [[ -d "$SYS_STATE" ]] && (( ! DRY_RUN )); then
    CURRENT="system"; step "the login screen keeps its own copy: ./install.sh --system brings it up to date"
    # KDE reads a theme's icons from every folder of its name, so an icon this release no longer writes
    # still comes from that copy (2026-12-23: the sound's blue wave after it went)
    if [[ -d "/usr/local/share/icons/$PKG" && -n "$(comm -13 <(cd "$DATA/icons/$PKG" && find . -type f | sort) <(cd "/usr/local/share/icons/$PKG" && find . -type f | sort))" ]]; then
        warn "old icons of that copy show on your desktop until then"
    fi
fi

CURRENT="done"
if (( DRY_RUN )); then ok "dry run: nothing was changed"; else ok "my-kde is installed"; fi
