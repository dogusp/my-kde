#!/usr/bin/env python3
"""Dress third-party applications in the theme, each only if it is installed, and put back what
was there.

    apps.py apply STATE DIR PKG [VARIANT]
                                   DIR: the installed build/apps; PKG: the dark package name of the
                                   accent (my-kde, my-kde-orange...), which names its files there;
                                   VARIANT: dark (default) or light, the bar a tray icon sits on
    apps.py restore STATE          every setting this changed, back as it was (the theme files
                                   go with the manifest, like every other file install.sh wrote)

Each application gets only what selects the theme, never other settings (the rule the JetBrains
plugin follows: "only the theme"):

- Freelens: a theme file of its own format (both variants in one file, YAML) in
  ~/.config/Freelens/themes, which it watches; the preference "theme" names it and
  "themeVariant" is "system", so it follows Plasma's dark/light. Freelens rewrites its
  preferences from memory, so they are only changed while it is not running.
- Teams for Linux (Flatpak or not): a user theme (theme.json + theme.css) in its themes folder,
  selected with appearance.cssName "custom:my-kde", and appearance.followSystemTheme, so Teams'
  own light/dark follows Plasma's too. The CSS sets Fluent UI's colour tokens, which Teams draws
  with; both variants are in it, picked by prefers-color-scheme. Teams reads it at start.
  Its tray icon is the one-colour one Teams ships (tray.iconType: "light", white, on the dark bar;
  "dark" on the light bar) instead of the full-colour app icon, which filled its whole slot in the
  tray beside Yaru's glyphs. Teams cannot follow the variant there, so a switch rewrites it.
  A tray icon of the user's own (tray.icon) follows the same way when it comes in a pair: NAME.png
  for the dark bar beside NAME-light.png for the light one; a single file is left alone.
- KeePassXC (package and Flatpak): GUI/ApplicationTheme = classic, so it draws with the system's
  colours (our colour scheme) instead of its own dark and light themes. The package starts on
  Breeze's style, not Union (2026-12-16, the user's pick): Union ignores Qt's centring of the page
  lists' names and leaves a seam at each column of a selected row. A copy of its menu entry in
  DATA/applications adds "-style breeze" to Exec; it is ours (manifest), rewritten from the
  system's entry on every run, and never replaces an entry of the user's own.

- Google Chrome and Chromium (package and Flatpak, every profile): its GTK theme
  (extensions.theme.system_theme = 1; KDE's default is 2, Qt), so it keeps its own tab strip and
  toolbar but draws its window buttons and colours from GTK, that is our layer: the round title
  buttons of every other window (2026-12-21, the user's choice). Once per profile, remembered even
  when it already was GTK, so a later choice in Settings > Appearance stays; never over a theme
  from the Chrome Web Store, and only while the browser is closed (it writes its settings back
  when it quits). Chrome keeps no signature over this setting (checked on 2026-12-21, Chrome 14x:
  a profile changed outside kept it, with no "settings were reset" notice).

- Firefox (package and Flatpak, every profile that has run): its window buttons as every other
  title bar's, through the profile's chrome/userChrome.css (src: build/apps/firefox, generated
  from the palette), between markers so the user's own rules there stay; and the line that lets
  Firefox read that file (toolkit.legacyUserProfileCustomizations.stylesheets) in user.js,
  between markers too. Both are rewritten on every run and take effect at Firefox's next start.
  On restore the blocks go, a file or folder this made goes if nothing else is in it, and the
  preference Firefox copied into prefs.js goes too if the user had not set it (only while
  Firefox is closed: it writes prefs.js back when it quits).

The old values are saved once under STATE/apps/ (JSON), the first time a key is changed.
Standard library only. Output lines for install.sh, tab-separated: "own PATH" (a file of ours, for
the manifest), "write PATH" (it changed), "set WHAT", "warn TEXT".
"""

import json
import os
import shutil
import subprocess
import sys

# atomic writes (src/common/safe_write.py: copied next to this file by build.py)
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "common")]
from safe_write import write_text  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
THEME_ID = "my-kde"

FREELENS = os.path.join(CONF, "Freelens")
TEAMS = [os.path.join(CONF, "teams-for-linux"),
         os.path.join(HOME, ".var/app/com.github.IsmaelMartinez.teams_for_linux/config/teams-for-linux")]
DATA = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
CHROMIUMS = [   # (settings folder, process names, shown name)
    (os.path.join(CONF, "google-chrome"), ("chrome",), "Google Chrome"),
    (os.path.join(CONF, "google-chrome-beta"), ("chrome",), "Google Chrome Beta"),
    (os.path.join(CONF, "google-chrome-unstable"), ("chrome",), "Google Chrome Dev"),
    (os.path.join(CONF, "chromium"), ("chromium", "chromium-browser"), "Chromium"),
    (os.path.join(HOME, ".var/app/com.google.Chrome/config/google-chrome"), ("chrome",), "Google Chrome"),
    (os.path.join(HOME, ".var/app/org.chromium.Chromium/config/chromium"), ("chromium",), "Chromium"),
]
CHROME_KEY = "extensions.theme.system_theme"
CHROME_GTK = 1
FIREFOXES = [   # folders that hold profiles.ini: the XDG one (Firefox 147 on), the old one, Flatpak's
    os.path.join(CONF, "mozilla", "firefox"),
    os.path.join(HOME, ".mozilla", "firefox"),
    os.path.join(HOME, ".var/app/org.mozilla.firefox/config/mozilla/firefox"),
    os.path.join(HOME, ".var/app/org.mozilla.firefox/.mozilla/firefox"),
]
FIREFOX_PROCS = ("firefox", "firefox-bin")
FIREFOX_PREF = "toolkit.legacyUserProfileCustomizations.stylesheets"
CSS_BEGIN, CSS_END = "/* my-kde begin: the window buttons */", "/* my-kde end */"
JS_BEGIN, JS_END = "// my-kde begin: lets chrome/userChrome.css load (the window buttons)", "// my-kde end"
KEEPASSXC_ENTRY = "org.keepassxc.KeePassXC.desktop"
KEEPASSXC_MARK = "X-MyKDE-Style=breeze"
KEEPASSXC = [os.path.join(CONF, "keepassxc", "keepassxc.ini"),
             os.path.join(HOME, ".var/app/org.keepassxc.KeePassXC/config/keepassxc/keepassxc.ini")]


def out(kind, text):
    print("%s\t%s" % (kind, text))


def running(name):
    return subprocess.run(["pgrep", "-x", name], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def flatpak_has(app_id):
    if not shutil.which("flatpak"):
        return False
    return subprocess.run(["flatpak", "info", app_id], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


# ------------------------------------------------------------------ backup

def backup_path(state):
    return os.path.join(state, "apps", "backup.json")


def load_backup(state):
    try:
        with open(backup_path(state), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_backup(state, data):
    path = backup_path(state)
    write_text(path, json.dumps(data, indent=1, sort_keys=True), newline="\n")


def remember(state, where, key, had, value):
    """Save a key's own value the first time this changes it, never again."""
    data = load_backup(state)
    entry = data.setdefault(where, {})
    if key not in entry:
        entry[key] = {"had": had, "value": value}
        save_backup(state, data)


# ------------------------------------------------------------------ files

def same_file(src, dst):
    try:
        with open(src, "rb") as a, open(dst, "rb") as b:
            return a.read() == b.read()
    except OSError:
        return False


def put(src, dst):
    """Copy a file when it differs; say so. Either way it is ours (the manifest)."""
    out("own", dst)
    if same_file(src, dst):
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".my-kde.tmp"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    out("write", dst)
    return True


def load_json(path):
    """A dict; {} for a missing or empty file; None when it is not plain JSON."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def save_json(path, data, indent=2):
    # through safe_write: whole or not at all, and with the file's own mode (a browser's
    # Preferences is 0600 and holds private data; a plain replace made it 0644)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_text(path, json.dumps(data, indent=indent, ensure_ascii=False) + "\n", newline="\n")


def set_json(state, path, where, dotted, value, data):
    """Set data[a][b]... = value for dotted "a.b"; remember the old one. True when it changed."""
    keys = dotted.split(".")
    node = data
    for k in keys[:-1]:
        if not isinstance(node.get(k), dict):
            node[k] = {}
        node = node[k]
    last = keys[-1]
    if last in node and node[last] == value:
        return False
    remember(state, where, dotted, last in node, node.get(last))
    node[last] = value
    return True


def unset_json(data, dotted, old):
    keys = dotted.split(".")
    node = data
    for k in keys[:-1]:
        node = node.get(k)
        if not isinstance(node, dict):
            return
    if old["had"]:
        node[keys[-1]] = old["value"]
    else:
        node.pop(keys[-1], None)


# ------------------------------------------------------------------ INI (KeePassXC: QSettings)

def ini_set(path, group, key, value):
    """Set one key in a QSettings INI file line by line, every other line untouched (a KConfig
    or configparser round trip would rewrite QSettings' escapes). Returns the old value or None."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    head = "[%s]" % group
    old = None
    start = None
    for i, line in enumerate(lines):
        if line.strip() == head:
            start = i
            break
    if start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines += [head, "%s=%s" % (key, value)]
    else:
        end = len(lines)
        for j in range(start + 1, len(lines)):
            if lines[j].startswith("["):
                end = j
                break
        for j in range(start + 1, end):
            if lines[j].split("=", 1)[0].strip() == key:
                old = lines[j].split("=", 1)[1] if "=" in lines[j] else ""
                lines[j] = "%s=%s" % (key, value)
                break
        else:
            # after the group's last key, before its trailing blank lines
            at = end
            while at > start + 1 and not lines[at - 1].strip():
                at -= 1
            lines.insert(at, "%s=%s" % (key, value))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".my-kde.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)
    return old


def ini_get(path, group, key):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    inside = False
    for line in lines:
        if line.startswith("["):
            inside = line.strip() == "[%s]" % group
        elif inside and line.split("=", 1)[0].strip() == key:
            return line.split("=", 1)[1] if "=" in line else ""
    return None


def ini_unset(path, group, key):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return
    inside = False
    keep = []
    for line in lines:
        if line.startswith("["):
            inside = line.strip() == "[%s]" % group
        elif inside and line.split("=", 1)[0].strip() == key:
            continue
        keep.append(line)
    write_text(path, "\n".join(keep) + "\n", newline="\n")


# ------------------------------------------------------------------ apps

def freelens(state, src):
    if not (shutil.which("freelens") or os.path.isdir(FREELENS)):
        return
    put(src, os.path.join(FREELENS, "themes", THEME_ID + ".yaml"))
    store = os.path.join(FREELENS, "lens-user-store.json")
    data = load_json(store)
    if data is None:
        out("warn", "Freelens: %s is not plain JSON; choose My KDE in Preferences > Personalization > Theme" % store)
        return
    prefs = data.get("preferences") if isinstance(data.get("preferences"), dict) else {}
    if prefs.get("theme") == THEME_ID and prefs.get("themeVariant") == "system":
        return
    if running("freelens"):
        out("warn", "Freelens is running and would write its old choice back: quit it (tray > Quit) "
                    "and run this again, or choose My KDE in Preferences > Personalization > Theme")
        return
    changed = set_json(state, store, "freelens", "preferences.theme", THEME_ID, data)
    changed |= set_json(state, store, "freelens", "preferences.themeVariant", "system", data)
    if changed:
        save_json(store, data)
        out("set", "Freelens: theme My KDE, following Plasma's dark/light")


def own_tray_icon(icon, variant):
    """The user's own tray icon for this variant: NAME.ext on the dark bar, NAME-light.ext on the
    light one, when both files are there; None when there is no such pair."""
    if not isinstance(icon, str) or not icon:
        return None
    stem, ext = os.path.splitext(icon)
    dark = stem[:-len("-light")] + ext if stem.endswith("-light") else icon
    light = os.path.splitext(dark)[0] + "-light" + ext
    if not (os.path.isfile(dark) and os.path.isfile(light)):
        return None
    return light if variant == "light" else dark


def teams(state, src_css, src_json, variant):
    for base in TEAMS:
        flat = "/.var/app/" in base
        if flat and not flatpak_has("com.github.IsmaelMartinez.teams_for_linux"):
            continue
        if not flat and not (shutil.which("teams-for-linux") or os.path.isdir(base)):
            continue
        theme = os.path.join(base, "themes", THEME_ID)
        out("own", theme)
        wrote = put(src_css, os.path.join(theme, "theme.css"))
        wrote |= put(src_json, os.path.join(theme, "theme.json"))
        path = os.path.join(base, "config.json")
        data = load_json(path)
        if data is None:
            out("warn", "Teams: %s is not plain JSON; choose My KDE in Settings > Theme" % path)
            continue
        where = "teams:" + base
        changed = set_json(state, path, where, "appearance.cssName", "custom:" + THEME_ID, data)
        changed |= set_json(state, path, where, "appearance.followSystemTheme", True, data)
        changed |= set_json(state, path, where, "tray.iconType", "dark" if variant == "light" else "light", data)
        icon = own_tray_icon((data.get("tray") or {}).get("icon"), variant)
        if icon:
            changed |= set_json(state, path, where, "tray.icon", icon, data)
        if changed:
            save_json(path, data, indent=2)
            out("set", "Teams: theme My KDE, following Plasma's dark/light; a one-colour tray icon")
        if (changed or wrote) and running("teams-for-linux"):
            out("warn", "Teams is running: quit it (tray > Quit) and start it again to load the theme")


def keepassxc(state):
    found = [KEEPASSXC[0]] if (shutil.which("keepassxc") or os.path.exists(KEEPASSXC[0])) else []
    if flatpak_has("org.keepassxc.KeePassXC"):
        found.append(KEEPASSXC[1])
    for path in found:
        if ini_get(path, "GUI", "ApplicationTheme") == "classic":
            continue
        old = ini_set(path, "GUI", "ApplicationTheme", "classic")
        remember(state, "keepassxc:" + path, "GUI/ApplicationTheme", old is not None, old)
        out("set", "KeePassXC: the system's style and colours (%s)" % path.replace(HOME, "~"))
        if running("keepassxc"):
            out("warn", "KeePassXC is running: restart it to take the style")
    keepassxc_entry()


def keepassxc_entry():
    """The package's menu entry, copied with "-style breeze" on every Exec line."""
    for base in ("/usr/share/applications", "/usr/local/share/applications"):
        src = os.path.join(base, KEEPASSXC_ENTRY)
        if os.path.exists(src):
            break
    else:
        return
    dst = os.path.join(DATA, "applications", KEEPASSXC_ENTRY)
    try:
        with open(dst, encoding="utf-8") as f:
            have = f.read()
    except OSError:
        have = None
    if have is not None and KEEPASSXC_MARK not in have:
        out("warn", "KeePassXC: %s is your own entry, left as it is (Union's style stays)"
            % dst.replace(HOME, "~"))
        return
    with open(src, encoding="utf-8") as f:
        lines = f.read().splitlines()
    want = []
    for line in lines:
        if line.startswith("Exec=keepassxc") and "-style" not in line:
            line = "Exec=keepassxc -style breeze" + line[len("Exec=keepassxc"):]
        want.append(line)
        if line.strip() == "[Desktop Entry]":
            want.append(KEEPASSXC_MARK)
    text = "\n".join(want) + "\n"
    out("own", dst)
    if have == text:
        return
    write_text(dst, text, newline="\n")
    out("write", dst)
    subprocess.run(["kbuildsycoca6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if running("keepassxc"):
        out("warn", "KeePassXC is running: quit it (Database > Quit) and start it again for Breeze's style")


def chrome_profiles(folder):
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        prefs = os.path.join(folder, name, "Preferences")
        if (name == "Default" or name.startswith("Profile ")) and os.path.isfile(prefs):
            found.append(prefs)
    return found


def chromium(state):
    for folder, procs, shown in CHROMIUMS:
        todo = [p for p in chrome_profiles(folder) if "chrome:" + p not in load_backup(state)]
        if not todo:
            continue
        if any(running(n) for n in procs):
            out("warn", "%s is running and writes its settings back when it quits: for the theme's window "
                        "buttons choose Settings > Appearance > Theme > GTK, or quit it and run "
                        "./install.sh apps" % shown)
            continue
        for prefs in todo:
            data = load_json(prefs)
            profile = os.path.basename(os.path.dirname(prefs))
            if data is None:
                out("warn", "%s: %s is not plain JSON; choose Settings > Appearance > Theme > GTK" % (shown, prefs))
                continue
            theme = data.get("extensions", {}).get("theme", {}) if isinstance(data.get("extensions"), dict) else {}
            theme = theme if isinstance(theme, dict) else {}
            where = "chrome:" + prefs
            if theme.get("id"):
                # a theme from the Chrome Web Store: the user's, left alone (and remembered as seen)
                remember(state, where, "store-theme", True, theme.get("id"))
                continue
            # once: remembered even when it already was GTK, so a later choice of the user's stays
            remember(state, where, CHROME_KEY, "system_theme" in theme, theme.get("system_theme"))
            if set_json(state, prefs, where, CHROME_KEY, CHROME_GTK, data):
                save_json(prefs, data, indent=None)
                out("set", "%s (%s): its GTK theme, the theme's window buttons and colours" % (shown, profile))


def firefox_profiles():
    """Every profile folder named in a profiles.ini that has run once (it has prefs.js)."""
    found = []
    for root in FIREFOXES:
        ini = os.path.join(root, "profiles.ini")
        if not os.path.isfile(ini):
            continue
        section, rel, path = None, True, None
        entries = []
        with open(ini, encoding="utf-8", errors="replace") as f:
            for line in list(f) + ["[end]"]:
                line = line.strip()
                if line.startswith("["):
                    if section and section.startswith("Profile") and path:
                        entries.append(os.path.join(root, path) if rel else path)
                    section, rel, path = line[1:-1], True, None
                elif "=" in line:
                    k, v = line.split("=", 1)
                    if k == "Path":
                        path = v
                    elif k == "IsRelative":
                        rel = v.strip() != "0"
        for e in entries:
            e = os.path.realpath(e)
            if os.path.isfile(os.path.join(e, "prefs.js")) and e not in found:
                found.append(e)
    return found


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            return f.read()
    except FileNotFoundError:
        return None


def without_block(text, begin, end):
    """text with our marked block (and the newline after it) taken out; text if it has none."""
    i = text.find(begin)
    j = text.find(end, i + 1) if i >= 0 else -1
    if i < 0 or j < 0:
        return text
    j += len(end)
    if text[j:j + 1] == "\n":
        j += 1
    if i > 0 and text[i - 1:i] == "\n" and text[i - 2:i] == "\n\n":
        i -= 1     # the blank line put before the block
    return text[:i] + text[j:]


def with_block(text, begin, end, body):
    """text with our block (begin, body, end) at its end, replacing the one already there."""
    rest = without_block(text or "", begin, end)
    if rest and not rest.endswith("\n"):
        rest += "\n"
    return rest + ("\n" if rest else "") + begin + "\n" + body.rstrip("\n") + "\n" + end + "\n"


def put_block(state, path, begin, end, body):
    old = read_text(path)
    if old is None:
        remember(state, "firefox:" + path, "created", False, None)
        if not os.path.isdir(os.path.dirname(path)):
            remember(state, "firefox:" + os.path.dirname(path), "created", False, None)
    new = with_block(old, begin, end, body)
    if new == old:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_text(path, new, newline="\n")
    return True


def pref_line(prefs, name):
    """The user_pref line for name in a prefs.js text, or None."""
    for line in (prefs or "").splitlines():
        if line.startswith('user_pref("%s",' % name):
            return line
    return None


def firefox(state, css_src):
    try:
        with open(css_src, encoding="utf-8") as f:
            css = f.read()
    except OSError:
        return
    busy = any(running(n) for n in FIREFOX_PROCS)
    for prof in firefox_profiles():
        # what the user had before user.js set it, so restore can take it back out of prefs.js
        prefs = read_text(os.path.join(prof, "prefs.js"))
        if "firefox:" + prof not in load_backup(state):
            line = pref_line(prefs, FIREFOX_PREF)
            remember(state, "firefox:" + prof, FIREFOX_PREF, line is not None, line)
        js = 'user_pref("%s", true);' % FIREFOX_PREF
        changed = put_block(state, os.path.join(prof, "user.js"), JS_BEGIN, JS_END, js)
        changed |= put_block(state, os.path.join(prof, "chrome", "userChrome.css"), CSS_BEGIN, CSS_END, css)
        if changed:
            out("set", "Firefox (%s): the theme's window buttons%s" % (
                os.path.basename(prof), ", from its next start" if busy else ""))


def firefox_restore(state, data):
    busy = any(running(n) for n in FIREFOX_PROCS)
    created = {w[8:] for w, keys in data.items() if w.startswith("firefox:") and "created" in keys}
    for where, keys in data.items():
        if not where.startswith("firefox:") or FIREFOX_PREF not in keys:
            continue
        prof = where[8:]
        for path, begin, end in ((os.path.join(prof, "user.js"), JS_BEGIN, JS_END),
                                 (os.path.join(prof, "chrome", "userChrome.css"), CSS_BEGIN, CSS_END)):
            text = read_text(path)
            if text is None:
                continue
            rest = without_block(text, begin, end)
            if path in created and not rest.strip():
                os.remove(path)
            elif rest != text:
                write_text(path, rest, newline="\n")
        chrome = os.path.join(prof, "chrome")
        if chrome in created and os.path.isdir(chrome) and not os.listdir(chrome):
            os.rmdir(chrome)
        if keys[FIREFOX_PREF]["had"]:
            continue        # the user's own setting: theirs
        prefs_js = os.path.join(prof, "prefs.js")
        prefs = read_text(prefs_js)
        line = pref_line(prefs, FIREFOX_PREF)
        if line is None:
            continue
        if busy:
            out("warn", "Firefox is running: %s stays on in its prefs.js until about:config turns it off (%s)"
                % (FIREFOX_PREF, os.path.basename(prof)))
            continue
        write_text(prefs_js, "".join(l for l in prefs.splitlines(True) if not l.startswith(line)), newline="\n")


def apply(state, folder, pkg, variant="dark"):
    freelens(state, os.path.join(folder, "freelens", pkg + ".yaml"))
    teams(state, os.path.join(folder, "teams", pkg + ".css"), os.path.join(folder, "teams", "theme.json"),
          variant)
    keepassxc(state)
    chromium(state)
    firefox(state, os.path.join(folder, "firefox", "userChrome.css"))


def restore(state):
    data = load_backup(state)
    firefox_restore(state, data)
    for where, keys in data.items():
        if where == "freelens":
            path = os.path.join(FREELENS, "lens-user-store.json")
            if running("freelens"):
                out("warn", "Freelens is running: it keeps the theme until you choose another in Preferences")
            d = load_json(path)
            if d:
                for k, old in keys.items():
                    unset_json(d, k, old)
                save_json(path, d)
        elif where.startswith("teams:"):
            path = os.path.join(where[6:], "config.json")
            d = load_json(path)
            if d is not None:
                for k, old in keys.items():
                    unset_json(d, k, old)
                for group in ("appearance", "tray"):
                    if d.get(group) == {}:
                        d.pop(group)
                if d:
                    save_json(path, d)
                elif os.path.exists(path):
                    os.remove(path)
        elif where.startswith("chrome:"):
            path = where[7:]
            old = keys.get(CHROME_KEY)
            d = load_json(path)
            if old is None or not d:
                continue
            node = d.get("extensions", {}).get("theme", {}) if isinstance(d.get("extensions"), dict) else {}
            if not isinstance(node, dict) or node.get("system_theme") != CHROME_GTK:
                continue        # the user chose another since: theirs
            if any(running(n) for f, procs, _ in CHROMIUMS if path.startswith(f + os.sep) for n in procs):
                out("warn", "the browser is running: its theme stays GTK until you choose another in "
                            "Settings > Appearance > Theme (%s)" % path)
                continue
            unset_json(d, CHROME_KEY, old)
            save_json(path, d, indent=None)
        elif where.startswith("keepassxc:"):
            path = where[10:]
            old = keys.get("GUI/ApplicationTheme")
            if old and old["had"]:
                ini_set(path, "GUI", "ApplicationTheme", old["value"])
            else:
                ini_unset(path, "GUI", "ApplicationTheme")
    try:
        os.remove(backup_path(state))
    except OSError:
        pass


def main(argv):
    if len(argv) in (4, 5) and argv[0] == "apply" and (len(argv) == 4 or argv[4] in ("dark", "light")):
        apply(*argv[1:])
        return 0
    if len(argv) == 2 and argv[0] == "restore":
        restore(argv[1])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
