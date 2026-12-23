#!/bin/bash
# my-kde follower: makes the whole desktop follow the global theme.
#
# System Settings' Global Theme page, Plasma's light/dark switch and install.sh all set the
# look-and-feel package, but the page applies only part of a package (it skips our application
# style, and kept the old colour scheme where install.sh had set one), and nothing in a
# look-and-feel package reaches Konsole, Kate or VS Code. This runs whenever kdeglobals changes
# (my-kde-follow.path); when the active package is one of ours and differs from the variant last
# applied, it applies every variant-dependent setting, the same ones install.sh does.
set -u
NAME="{{name}}"
LNF="{{lnf_id}}"
DEFAULT_ACCENT="{{accent_name}}"
HERE="$(cd "$(dirname "$0")" && pwd)"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/$NAME"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"

mkdir -p "$STATE"
log() { logger -t my-kde-follow -- "$*" 2>/dev/null || true; }
# One run at a time, and never alongside install.sh (it holds the same lock): two of them wrote
# kdeglobals and restarted the shell at once. A run that waits finds the work done and exits.
exec 9> "$STATE/lock"
flock -w 300 9 || { log "another my-kde run held the lock for 5 minutes; skipped"; exit 0; }

lnf="$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage)"
# ours: org.mykde.desktop[.light][.<accent>] -> my-kde[-light][-<accent>]; the default accent has no suffix
case "$lnf" in
    "$LNF"|"$LNF".*) ;;
    # another theme: not ours to follow. Noted, so coming back to the one of ours applied last
    # applies it again (it exited early before, and the desktop stayed half Breeze). The variant
    # and accent files stay: install.sh remembers the user's choice in them
    *) : > "$STATE/foreign"; exit 0 ;;
esac
rest="${lnf#"$LNF"}"; rest="${rest#.}"
variant=dark
[[ "$rest" == light || "$rest" == light.* ]] && { variant=light; rest="${rest#light}"; rest="${rest#.}"; }
accent="${rest:-$DEFAULT_ACCENT}"
pkg="$NAME"; [[ "$variant" == light ]] && pkg+="-light"; [[ -n "$rest" ]] && pkg+="-$rest"
grep -q "^$pkg"$'\t' "$HERE/names.tsv" || exit 0
qdbus="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus)"

# KDE's accent picker (System Settings > Colours: a swatch, any colour, or the wallpaper's) writes
# [General] AccentColor and tints our colour scheme with it, while the rest of the theme keeps its
# accent. The pick becomes the accent of ours it means (accent.py), as a theme switch; the key goes,
# so our scheme is drawn untinted (2026-12-21, the user's choice). "From the wallpaper" stays on:
# the shell writes its colour again when the wallpaper changes, and at every start. So a pick that
# means the accent already in use only puts the untinted scheme back, with no shell restart (the
# shell's own rewrite after a switch ends there), and a fourth switch within a minute is logged and
# left alone: a switch takes some 25 s, so only a loop makes that many (a package that would not
# apply, say, switching back and forth with the shell's every start).
pick="$(kreadconfig6 --file kdeglobals --group General --key AccentColor)"
if [[ -n "$pick" ]]; then
    kwriteconfig6 --notify --file kdeglobals --group General --key AccentColor --delete
    name="$(python3 "$HERE/accent.py" "$pick" 2>/dev/null)" || name=""
    [[ -z "$name" ]] && log "accent picker: $pick is not a colour accent.py reads; left alone"
    if [[ -n "$name" && "$name" == "$accent" && ! -e "$STATE/foreign" ]]; then
        log "accent picker: $pick is $name, the accent in use: the untinted scheme back"
        plasma-apply-colorscheme BreezeDark >/dev/null 2>&1
        plasma-apply-colorscheme "$pkg" >/dev/null 2>&1
        exit 0
    elif [[ -n "$name" ]]; then
        now_s="$(date +%s)"
        recent="$(awk -v t="$now_s" '$1 > t - 60' "$STATE/accent-switches" 2>/dev/null | wc -l)"
        if (( recent >= 3 )); then
            log "accent picker: $pick ignored, a fourth switch within a minute (a loop?)"
            plasma-apply-colorscheme BreezeDark >/dev/null 2>&1     # KDE's tint off all the same
            plasma-apply-colorscheme "$pkg" >/dev/null 2>&1
            exit 0
        fi
        { awk -v t="$now_s" '$1 > t - 60' "$STATE/accent-switches" 2>/dev/null; echo "$now_s"; } > "$STATE/accent-switches.new"
        mv -f "$STATE/accent-switches.new" "$STATE/accent-switches"
        target="$LNF"; [[ "$variant" == light ]] && target+=".light"; [[ "$name" != "$DEFAULT_ACCENT" ]] && target+=".$name"
        log "accent picker: $pick is $name: switching to $target"
        # -a applies the package's defaults only; never --resetLayout (the user's panels)
        plasma-apply-lookandfeel -a "$target" >/dev/null 2>&1 || log "plasma-apply-lookandfeel did not take $target"
        lnf="$target"; accent="$name"
        rest="${lnf#"$LNF"}"; rest="${rest#.}"; [[ "$rest" == light ]] && rest=""; rest="${rest#light.}"
        pkg="$NAME"; [[ "$variant" == light ]] && pkg+="-light"; [[ -n "$rest" ]] && pkg+="-$rest"
        grep -q "^$pkg"$'\t' "$HERE/names.tsv" || { log "no package $pkg"; exit 0; }
        : > "$STATE/foreign"   # forces the full run below, as a switch from elsewhere does
    fi
fi

[[ ! -e "$STATE/foreign" && "$(cat "$STATE/variant" 2>/dev/null)" == "$variant" && "$(cat "$STATE/accent" 2>/dev/null)" == "$accent" ]] && exit 0
# The state is written only once everything below is done: written first (as before), a run cut
# short (a logout, a crash) left it saying "applied" and every later switch exited early, with the
# desktop half switched. The writes below trigger this unit again; that run waits for the lock,
# then finds the state matching and exits.
log "switching to $pkg"
sleep 2                              # let the page finish writing its own settings first

w() { kwriteconfig6 --notify --file "$1" --group "$2" --key "$3" "$4"; }
# Plasma's own light/dark switch goes between the two packages of the accent now in use: install.sh
# sets the pair, and a switch to another accent here (the Global Theme page, the accent picker)
# left it on the old accent's
w kdeglobals KDE DefaultDarkLookAndFeel "$LNF${rest:+.$rest}"
w kdeglobals KDE DefaultLightLookAndFeel "$LNF.light${rest:+.$rest}"
shown="$(awk -F'\t' -v id="$pkg" '$1 == id { print $2 }' "$HERE/names.tsv")"

# application style (Union), when it is the one in use: before the colour scheme, because running
# applications reload their style when the palette changes, and must find the new one then
# Union keeps compiled styles in ~/.cache/union, and the shell kept drawing its menus from the
# other variant's entry: drop it
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/union"
w kdeglobals KDE unionStyle "$pkg"
# colour scheme: applying the name already active is a no-op, so step away first
w kdeglobals General ColorScheme "$pkg"
plasma-apply-colorscheme BreezeDark >/dev/null 2>&1
plasma-apply-colorscheme "$pkg" >/dev/null 2>&1
# icons, Plasma style, window decoration
changer="$(ls /usr/libexec/plasma-changeicons /usr/lib/plasma-changeicons /usr/lib/*/libexec/plasma-changeicons 2>/dev/null | head -1)"
w kdeglobals Icons Theme "$pkg"
[[ -n "$changer" ]] && "$changer" "$pkg" >/dev/null 2>&1
w plasmarc Theme name "$pkg"
plasma-apply-desktoptheme "$pkg" >/dev/null 2>&1
# either Aurorae plugin: KWin 6.8 renames org.kde.kwin.aurorae to org.kde.kwin.aurorae.v2 itself
if [[ "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" == org.kde.kwin.aurorae* ]]; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__$pkg"
    [[ -n "$qdbus" ]] && "$qdbus" org.kde.KWin /KWin reconfigure >/dev/null 2>&1
fi
# terminal (new windows), Kate and KWrite
w konsolerc "Desktop Entry" DefaultProfile "$pkg.profile"
# open terminals too, where a session still uses another of our variants' profiles
if [[ -n "$qdbus" ]]; then
    for svc in $("$qdbus" | grep -o 'org\.kde\.konsole-[0-9]*'); do
        for s in $("$qdbus" "$svc" | grep '^/Sessions/'); do
            old="$("$qdbus" "$svc" "$s" org.kde.konsole.Session.profile 2>/dev/null)"
            [[ "$old" != "$pkg" ]] && grep -q "^$old"$'\t' "$HERE/names.tsv" \
                && "$qdbus" "$svc" "$s" org.kde.konsole.Session.setProfile "$pkg" >/dev/null 2>&1
        done
    done
fi
# GTK apps: our layer in the user's gtk.css (they read it at start; GTK4's holds both variants, so open
# GTK4 windows have switched already, GTK3's switch at their next start)
[[ -f "$DATA/$NAME/gtk/gtk.py" ]] && python3 "$DATA/$NAME/gtk/gtk.py" apply "$DATA/$NAME/gtk/$pkg.css" >/dev/null 2>&1
for rc in katerc kwriterc; do w "$rc" "KTextEditor Renderer" "Color Theme" "$shown"; done
# Freelens and Teams, where install.sh dressed them: their theme file holds both variants of one
# accent, so it changes with the accent (Freelens reloads it at once, Teams at its next start)
apps_pkg="$NAME"; [[ -n "$rest" ]] && apps_pkg+="-$rest"
[[ -f "$DATA/$NAME/apps/apps.py" ]] && python3 "$DATA/$NAME/apps/apps.py" apply "$STATE" "$DATA/$NAME/apps" "$apps_pkg" "$variant" >/dev/null 2>&1
# VS Code and its siblings, where install.sh put our extension
if [[ -s "$STATE/vscode-editors" ]]; then
    while IFS= read -r cli; do
        python3 "$HERE/vscode.py" apply "$STATE" "$cli" "$shown" >/dev/null 2>&1
    done < "$STATE/vscode-editors"
fi
# The shell takes the new style from the notified change, but keeps every icon it has drawn: each
# variant has its own Yaru (Yaru-blue's folders, not Yaru's), so the dock and the desktop showed the
# old accent until the next login. It restarts once, here. The cache goes again because
# applications still running on the old style refill it in between,
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/union"
# and once more when everything has settled: running applications get the style and the palette
# change one after the other and can still write an entry made of the new style and the old
# palette (a file dialog then opened with black fields and invisible text)
sleep 5
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/union"
rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/icon-cache.kcache"
# systemd refuses a fourth start within a minute (three quick switches in System Settings did it,
# and the desktop was left with no shell): the count is cleared first, and a refusal is logged
systemctl --user reset-failed plasma-plasmashell >/dev/null 2>&1
systemctl --user restart plasma-plasmashell >/dev/null 2>&1 || {
    log "the shell did not restart; starting it again"
    sleep 2; systemctl --user reset-failed plasma-plasmashell >/dev/null 2>&1
    systemctl --user start plasma-plasmashell >/dev/null 2>&1 || log "the shell did not start: systemctl --user start plasma-plasmashell"
}
# The new shell writes an entry while it starts, and that entry drew the next Dolphin with the other
# variant's fields (dark path fields and an unreadable tab in the light variant, 2026-12-14): it goes
# once the shell is up
sleep 5
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/union"
echo "$variant" > "$STATE/variant"
echo "$accent" > "$STATE/accent"
rm -f "$STATE/foreign"
log "switched to $pkg"
# a switch made while this ran may have gone unseen (a path unit may not queue a change made
# while its service runs): if the theme moved on meanwhile, follow it now
now="$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage)"
if [[ "$now" != "$lnf" ]]; then
    flock -u 9
    exec "$0"
fi
exit 0
