#!/usr/bin/env bash
# my-kde: put widgets in the order a bar script asked for (src/bar/menu-bar.js, src/retired/dock-remove.js).
# A script can add a widget only at a panel's end, and Plasma writes the panel's AppletOrder itself
# whenever its widgets change, so the scripts leave the order they want in myKdeOrder; here, with the
# shell stopped (it saves on quit), that becomes the AppletOrder, and the shell starts again.
# Nothing to do (and no restart) when no panel asks.
set -euo pipefail
rc="${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc"
grep -q '^myKdeOrder=' "$rc" 2>/dev/null || exit 0
sleep 2
systemctl --user stop plasma-plasmashell.service
python3 - "$rc" <<'PY'
import sys
path = sys.argv[1]
lines = open(path, encoding="utf-8").read().split("\n")
sections, cur = {}, None
for i, line in enumerate(lines):
    if line.startswith("["):
        cur = line
    elif cur and line.startswith("myKdeOrder="):
        sections[cur] = (i, line.split("=", 1)[1])
drop = set()
for head, (i, order) in sections.items():
    drop.add(i)
    j = lines.index(head) + 1
    done = False
    while j < len(lines) and not lines[j].startswith("["):
        if lines[j].startswith("AppletOrder="):
            lines[j] = "AppletOrder=" + order
            done = True
        j += 1
    if not done:
        lines.insert(lines.index(head) + 1, "AppletOrder=" + order)
        drop = {d + 1 if d > lines.index(head) else d for d in drop}
open(path, "w", encoding="utf-8").write("\n".join(l for k, l in enumerate(lines) if k not in drop))
PY
systemctl --user start plasma-plasmashell.service
