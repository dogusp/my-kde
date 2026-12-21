#!/usr/bin/env python3
"""Put the my-kde theme plugin into every JetBrains IDE on this machine and select it.

    jetbrains.py list                               the IDEs found, one config dir per line
    jetbrains.py apply STATE JAR DARK_ID LIGHT_ID VARIANT SCHEME
    jetbrains.py restore STATE

An IDE is found by its settings folder (it exists once the IDE has run): ~/.config/JetBrains/<Name>
for a tarball or Toolbox install, ~/.var/app/<app id>/config/JetBrains/<Name> for a Flatpak. Its
plugins live in the matching .../share/JetBrains/<Name> or .../data/JetBrains/<Name>.

apply copies the plugin jar there when it differs (prints "write" or "same" and the path, for install.sh's manifest) and touches only
the theme choice: options/laf.xml (the theme, and "sync with OS" with our two variants, so the IDE
follows a dark/light switch while it runs) and options/colors.scheme.xml (the editor scheme), plus
our own plugin's line in options/pluginUpdateSources.xml: since 2026.3 an IDE asks at every start
where a plugin it did not bundle came from ("Cannot update plugin"), and a jar from disk has no
answer. The line names JetBrains Marketplace, which has no plugin of that id, so nothing ever
updates it. These files are saved once under STATE/jetbrains/ first; restore puts them back. Nothing else of the IDE
is changed. An IDE that is running rewrites these files when it quits: it takes the theme after a
restart, or through its own Settings > Appearance.
"""
import glob
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

# atomic writes (src/common/safe_write.py: copied next to this file by build.py)
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "common")]
from safe_write import write_text, copy_file  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
DATA = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
NAME = re.compile(r"^[A-Za-z]+\d{4}\.\d+$")   # PyCharm2026.3, RustRover2026.3, IntelliJIdea2026.3...
JAR = "my-kde-theme.jar"
FILES = ("laf.xml", "colors.scheme.xml", "pluginUpdateSources.xml")
MARKETPLACE = "https://plugins.jetbrains.com/pluginManager"


def plugin_id(jar):
    with zipfile.ZipFile(jar) as z:
        return ET.fromstring(z.read("META-INF/plugin.xml")).findtext("id")


def ides():
    """(config dir, plugins dir) for every IDE that has run at least once."""
    found = []
    for conf in sorted(glob.glob(os.path.join(CONF, "JetBrains", "*"))):
        name = os.path.basename(conf)
        if NAME.match(name) and os.path.isdir(conf):
            found.append((conf, os.path.join(DATA, "JetBrains", name)))
    for conf in sorted(glob.glob(os.path.join(HOME, ".var", "app", "*", "config", "JetBrains", "*"))):
        name = os.path.basename(conf)
        app = conf.split(os.sep + "config" + os.sep)[0]
        if NAME.match(name) and os.path.isdir(conf):
            found.append((conf, os.path.join(app, "data", "JetBrains", name)))
    return found


def backup_dir(state, conf):
    # one folder per IDE, named after its settings path so two installs of one version stay apart
    key = os.path.relpath(conf, HOME).replace(os.sep, "_")
    return os.path.join(state, "jetbrains", key)


def save_once(state, conf):
    """Each file once, before we first write it: per file, so a file added to FILES in a later
    release (pluginUpdateSources.xml) is still saved for an install made before it."""
    bdir = backup_dir(state, conf)
    os.makedirs(bdir, exist_ok=True)
    if not os.path.exists(os.path.join(bdir, "path")):
        with open(os.path.join(bdir, "path"), "w", encoding="utf-8") as f:
            f.write(conf + "\n")
    for name in FILES:
        if os.path.exists(os.path.join(bdir, name)) or os.path.exists(os.path.join(bdir, name + ".absent")):
            continue
        src = os.path.join(conf, "options", name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(bdir, name))
        else:
            open(os.path.join(bdir, name + ".absent"), "w").close()


def component(path, name):
    """The <component name=...> of an IDE settings file, created when missing."""
    root = ET.parse(path).getroot() if os.path.exists(path) else ET.Element("application")
    comp = root.find("component[@name='%s']" % name)
    if comp is None:
        comp = ET.SubElement(root, "component", {"name": name})
    return root, comp


def save(root, path):
    ET.indent(root, "  ")
    write_text(path, ET.tostring(root, encoding="unicode") + "\n")


def set_child(comp, tag, **attrs):
    el = comp.find(tag)
    if el is None:
        el = ET.SubElement(comp, tag)
    el.attrib.clear()
    el.attrib.update(attrs)


def apply(state, jar, dark_id, light_id, variant, scheme):
    current = light_id if variant == "light" else dark_id
    pid = plugin_id(jar)
    for conf, plugins in ides():
        save_once(state, conf)
        os.makedirs(plugins, exist_ok=True)
        dst = os.path.join(plugins, JAR)
        # copied only when it differs, so a second install run writes nothing
        with open(jar, "rb") as f:
            data = f.read()
        try:
            with open(dst, "rb") as f:
                same = f.read() == data
        except OSError:
            same = False
        if not same:
            # a new file, not the old one cut and rewritten: the IDE may be running with it mapped
            copy_file(jar, dst)
        print("%s\t%s" % ("same" if same else "write", dst))
        laf = os.path.join(conf, "options", "laf.xml")
        root, comp = component(laf, "LafManager")
        comp.set("autodetect", "true")
        set_child(comp, "laf", themeId=current)
        set_child(comp, "preferred-light-laf", themeId=light_id)
        set_child(comp, "preferred-dark-laf", themeId=dark_id)
        save(root, laf)
        colors = os.path.join(conf, "options", "colors.scheme.xml")
        root, comp = component(colors, "EditorColorsManagerImpl")
        set_child(comp, "global_color_scheme", name=scheme)
        save(root, colors)
        sources = os.path.join(conf, "options", "pluginUpdateSources.xml")
        root, comp = component(sources, "PluginUpdateSources")
        box = comp.find("sources")
        if box is None:
            box = ET.SubElement(comp, "sources")
        if box.find("entry[@pluginId='%s']" % pid) is None:
            entry = ET.SubElement(box, "entry", {"pluginId": pid})
            ET.SubElement(entry, "updateSource", {"host": MARKETPLACE})
            save(root, sources)


def restore(state):
    # listdir, not glob: the folders are named after ".config/JetBrains/<IDE>" and start with a dot,
    # which glob("*") skips (before 2026-12-14 uninstall restored nothing)
    top = os.path.join(state, "jetbrains")
    for bdir in sorted(os.path.join(top, n) for n in (os.listdir(top) if os.path.isdir(top) else [])):
        try:
            with open(os.path.join(bdir, "path"), encoding="utf-8") as f:
                conf = f.read().strip()
        except OSError:
            continue
        for name in FILES:
            dst = os.path.join(conf, "options", name)
            if os.path.exists(os.path.join(bdir, name)):
                copy_file(os.path.join(bdir, name), dst)
            elif os.path.exists(os.path.join(bdir, name + ".absent")) and os.path.exists(dst):
                os.remove(dst)
        shutil.rmtree(bdir)


def main(argv):
    if argv[:1] == ["list"]:
        for conf, _ in ides():
            print(conf)
    elif argv[:1] == ["apply"] and len(argv) == 7:
        apply(*argv[1:])
    elif argv[:1] == ["restore"] and len(argv) == 2:
        restore(argv[1])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
