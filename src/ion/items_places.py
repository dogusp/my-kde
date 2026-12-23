"""Ion places: the folder and every special folder, the folder colours, the network places.

One folder (items_parts.folder): a back sheet in the ion's deep tone, a paper peeking out, a front
flap lit in the ion with the one volume. A special folder is that folder with its glyph pressed into
the flap. It fills the canvas's width 0..128 and stands 16..112.
"""

from core import WHITE, item, mix, rr
from items_parts import FOLDER_BACK, FOLDER_FRONT, folder, press, tint


def _folder(key, names, sym=None, colour="accent", opened=False):
    @item(key, names, "places")
    def draw(d, small):
        folder(d, small, sym, colour, opened)
    return draw


_folder("folder", ["folder", "stock_folder", "folder-activities"])
_folder("folder-open", ["folder-open", "folder-drag-accept", "folder-visiting"], opened=True)

SPECIAL = [
    ("folder-documents", "doc", ["folder-documents", "folder-document", "folder-text", "folder-txt"]),
    ("folder-notes", "lines", ["folder-notes"]),
    ("folder-download", "download", ["folder-download", "folder-downloads"]),
    ("folder-upload", "upload", ["folder-upload"]),
    ("folder-music", "note", ["folder-music", "folder-sound", "library-music", "folder-audio"]),
    ("folder-podcast", "mic", ["folder-podcast"]),
    ("folder-pictures", "picture", ["folder-pictures", "folder-picture", "folder-image", "folder-images", "folder-photo",
                                    "folder-photos"]),
    ("folder-videos", "play", ["folder-videos", "folder-video", "folder-movies"]),
    ("folder-desktop", "monitor", ["folder-desktop", "user-desktop", "desktop"]),
    ("folder-publicshare", "share", ["folder-publicshare", "folder-public"]),
    ("folder-templates", "template", ["folder-templates", "folder-template"]),
    ("folder-development", "code", ["folder-development", "folder-script", "folder-java", "folder-build", "folder-html",
                                    "folder_html", "folder-projects", "folder-code"]),
    ("folder-git", "git", ["folder-git", "folder-github", "folder-gitlab"]),
    ("folder-cloud", "cloud", ["folder-cloud", "folder-dropbox", "folder-gdrive", "folder-onedrive", "folder-owncloud",
                               "folder-nextcloud", "folder-sync"]),
    ("folder-remote", "globe", ["folder-remote", "folder-network-remote", "folder-language"]),
    ("folder-network", "network", ["folder-network", "network-workgroup", "folder-remote-smb", "folder-samba"]),
    ("folder-recent", "clock", ["folder-recent", "document-open-recent-folder", "folder-history"]),
    ("folder-favorites", "star", ["folder-favorites", "favorites", "folder-star", "folder-favorite"]),
    ("folder-bookmark", "bookmark", ["folder-bookmark", "folder-bookmarks"]),
    ("folder-locked", "lock", ["folder-locked", "folder-encrypted", "folder-lock", "folder-private"]),
    ("folder-unlocked", "unlock", ["folder-unlocked", "folder-decrypted"]),
    ("folder-temp", "hourglass", ["folder-temp", "folder-tmp"]),
    ("folder-root", "hash", ["folder-root", "folder-system"]),
    ("folder-home", "home", ["user-home", "folder-home", "go-home-folder"]),
    ("folder-image-people", "person", ["folder-image-people", "folder-people", "folder-users", "folder-contacts"]),
    ("folder-games", "gamepad", ["folder-games", "folder-game"]),
    ("folder-books", "book", ["folder-books", "folder-book", "folder-library", "folder-comic"]),
    ("folder-mail", "mail", ["folder-mail", "folder-inbox", "mail-folder-inbox"]),
    ("folder-important", "important", ["folder-important"]),
    ("folder-log", "list", ["folder-log"]),
    ("folder-database", "database", ["folder-database"]),
    ("folder-print", "printer", ["folder-print"]),
    ("folder-chart", "bars", ["folder-chart", "folder-calculate"]),
    ("folder-table", "table", ["folder-table"]),
    ("folder-presentation", "slide", ["folder-presentation"]),
    ("folder-design", "pen", ["folder-design", "folder-drawing", "folder-paint", "folder-sign"]),
    ("folder-packages", "box", ["folder-tar", "folder-rpm", "folder-deb", "folder-flatpak", "folder-snap", "folder-appimage",
                                "folder-docker", "folder-packages"]),
    ("folder-extension", "puzzle", ["folder-extension", "folder-plugins"]),
    ("folder-android", "android", ["folder-android"]),
    ("folder-trash", "trash", ["folder-trash"]),
    ("folder-crash", "bolt", ["folder-crash"]),
]

for key, sym, names in SPECIAL:
    _folder(key, names, sym)

# Dolphin's "Assign folder colour": the plain folder in another colour
for c in ("blue", "brown", "cyan", "green", "grey", "magenta", "orange", "red", "violet", "yellow"):
    _folder("folder-" + c, ["folder-" + c], colour=c)


@item("folder-black", ["folder-black"], "places")
def folder_black(d, small):
    """the black folder: on the light ground it is the folder in near-black; on the dark ground its near-black
    sank into the ground (the back sheet and the tab vanished), so there it is lifted to charcoal, still the
    darkest folder, with the back a clear step above the ground and the flap's light a little stronger"""
    c = tint("black")
    if not d.porc:
        c = mix(c, WHITE, .14)
    back = d.two(d.deep(c, .12), d.deep(c, .3)) if not d.porc else d.two(d.deep(c, .3), d.deep(c, .5))
    d.path(FOLDER_BACK, back)
    d.sheet(rr(8, 33, 112, 30, 4))
    front = d.two(mix(c, WHITE, .26), d.deep(c, .06)) if not d.porc else d.lit(c)
    d.path(FOLDER_FRONT, front)
    d.vol(FOLDER_FRONT)


@item("network-server", ["network-server", "network-server-database", "server-database"], "places")
def server(d, small):
    """a rack server standing upright: three bays on a dark body, the lit one in green"""
    body = rr(20, 0, 88, 128, 12)
    d.path(body, d.key())
    d.vol(body)
    ys = (10, 50, 90) if not small else (12, 50, 88)
    for i, y in enumerate(ys):
        bay = rr(28, y, 72, 28, 6)
        d.well(bay)
        if not small:
            for k in range(4):
                d.path(rr(36 + k * 9, y + 9, 5, 10, 2), d.m["key_top"])
        led = rr(78, y + 10, 14, 8, 4) if not small else rr(72, y + 9, 20, 10, 5)
        if i == 0:
            d.halo(85, y + 14, 16, "green", .5)
            d.path(led, d.lit("green"))
        else:
            d.path(led, d.m["muted_ink"])


# --- drives and media (context devices): the same light and materials, filling the canvas on their long side

def _led(d, x, y, w, h, ion, halo=True):
    if halo:
        d.halo(x + w / 2, y + h / 2, max(w, h) * 1.1, ion, .55)
    d.path(rr(x, y, w, h, h / 2), d.lit(ion))


def _disk(d, small, y=32, h=64, ion="blue"):
    """a disk drive lying down: a silver body, a dark band across its foot, the lit activity light in it"""
    body = rr(0, y, 128, h, 12 if h > 50 else 10)
    d.path(body, d.metal())
    d.vol(body)
    band_h = h * (.34 if small else .28)
    band = rr(8, y + h - band_h - 8, 112, band_h, band_h / 2.4)
    d.well(band)
    lw, lh = (28, band_h - 8) if small else (20, band_h - 10)
    _led(d, 120 - 8 - lw, y + h - 8 - band_h / 2 - lh / 2, lw, lh, ion, not small)
    if not small:
        for k in range(3):
            d.path(rr(18 + k * 10, y + h - 8 - band_h / 2 - 3, 6, 6, 2), d.m["key_top"])


@item("drive-harddisk", ["drive-harddisk", "drive-harddisk-root", "drive-harddisk-system", "drive-harddisk-encrypted",
                         "drive-harddisk-usb", "drive-harddisk-ieee1394", "drive-partition", "drive-virtual",
                         "harddrive", "drive-harddisk-hdd", "drive"], "devices")
def harddisk(d, small):
    _disk(d, small)


@item("drive-multidisk", ["drive-multidisk", "drive-multipartition", "drive-harddisk-raid", "drive-raid"], "devices")
def multidisk(d, small):
    _disk(d, small, 16, 44, "blue")
    _disk(d, small, 68, 44, "green")


@item("drive-harddisk-solidstate", ["drive-harddisk-solidstate", "drive-harddisk-ssd", "drive-solidstate", "drive-ssd",
                                    "drive-harddisk-nvme", "drive-nvme"], "devices")
def solidstate(d, small):
    """a solid-state drive: a graphite slab with its paper label, the label's band lit"""
    body = rr(0, 32, 128, 64, 10)
    d.path(body, d.key())
    d.vol(body)
    label = rr(10, 42, 84, 44, 5)
    d.sheet(label)
    d.path("M15 42h17v44H15a5 5 0 0 1-5-5V47a5 5 0 0 1 5-5z", d.lit("blue"))
    if not small:
        for y, w in ((52, 44), (62, 32), (72, 38)):
            d.path(rr(42, y, w, 4.5, 2.25), d.m["text_line"])
        for y in (46, 58, 70):
            d.path(rr(104, y, 14, 8, 2), d.m["key_top"])
    else:
        d.path(rr(104, 50, 14, 28, 3), d.m["key_top"])


@item("drive-removable-media", ["drive-removable-media", "media-removable", "drive-removable-media-ieee1394",
                                "drive-harddisk-removable"], "devices")
def removable(d, small):
    """an external drive: a graphite body with the eject mark in silver and its light"""
    body = rr(0, 28, 128, 72, 16)
    d.path(body, d.key())
    d.vol(body)
    press(d, "eject", 52, 64, 56 if small else 44, d.m["silver_top"] if not d.porc else d.m["metal_top"], small, light=False)
    _led(d, 92, 58 if small else 60, 24 if small else 20, 12 if small else 8, "cyan", not small)


@item("drive-removable-media-usb", ["drive-removable-media-usb", "drive-removable-media-usb-pendrive", "media-flash-usb",
                                    "drive-usb", "usb-flash-drive"], "devices")
def usb(d, small):
    """a USB stick standing up: the silver plug on top, the body lit"""
    plug = rr(36, 0, 56, 40, 5)
    d.path(plug, d.silver())
    d.path(rr(46, 10, 12, 10, 2), d.m["ink"])
    d.path(rr(70, 10, 12, 10, 2), d.m["ink"])
    body = rr(24, 32, 80, 96, 18)
    d.path(body, d.lit("blue"))
    d.vol(body)
    if not small:
        d.path(rr(56, 104, 16, 10, 5), d.deep("blue", .45))
        d.path(rr(36, 44, 56, 4, 2), d.light("blue", .45), ' fill-opacity=".5"')


def _disc_paths(cx=64, cy=64, r=64, hole=10):
    from items_parts import cpath
    return cpath(cx, cy, r) + cpath(cx, cy, hole)


@item("media-optical", ["media-optical", "media-optical-audio", "media-optical-blu-ray", "media-optical-data",
                        "media-optical-dvd", "media-optical-recordable", "media-optical-video", "media-optical-cd",
                        "media-optical-cd-audio", "media-optical-dvd-video", "media-write-cd", "media-write-dvd",
                        "media-optical-mixed-cd", "media-optical-bd"], "devices")
def optical(d, small):
    """a disc: silver, with the faint colours its surface throws; the hub clear. In the light variant the
    silver is a mid grey (it is the metal of dark objects there), which turned the disc grey: there it is
    a bright pressed silver with stronger colours, and its rim takes the paper's edge so it holds on the
    light ground"""
    from items_parts import cpath
    disc = _disc_paths()
    base = d.two(d.m["paper_top"], d.m["metal_top"]) if d.porc else d.silver()
    d.path(disc, base, ' fill-rule="evenodd"')
    k = 1.35 if d.porc else 1
    t = .1 if d.porc else .2
    sheen = d.lin([(0, d.light("cyan", .3), .0), (.3, d.light("cyan", t), .55 * k), (.5, d.light("violet", t), .45 * k),
                   (.7, d.light("amber", t), .5 * k), (1, d.light("amber", .3), 0)], x2=1, y2=1)
    d.path(disc, sheen, ' fill-rule="evenodd"')
    d.path(cpath(64, 64, 24) + cpath(64, 64, 10), d.metal(), ' fill-rule="evenodd" fill-opacity="%s"' % (".4" if d.porc else ".55"))
    if not small:
        d.add('<circle cx="64" cy="64" r="24" fill="none" stroke="%s" stroke-opacity=".35" stroke-width="1"/>' % d.m["rib"])
        d.add('<circle cx="64" cy="64" r="10.5" fill="none" stroke="%s" stroke-opacity=".5" stroke-width="1"/>' % d.m["rib"])
    if d.porc:
        d.add('<circle cx="64" cy="64" r="%g" fill="none" stroke="%s" stroke-width="%g"/>'
              % (63 if small else 63.5, d.m["paper_edge"], 2 if small else 1))
    elif not small:
        d.add('<circle cx="64" cy="64" r="63.5" fill="none" stroke="%s" stroke-opacity=".4" stroke-width="1"/>' % d.m["rib"])
    d.vol(disc, top=False)


@item("drive-optical", ["drive-optical", "drive-cdrom", "drive-dvd", "drive-bluray", "media-tape", "drive-optical-recorder"],
      "devices")
def optical_drive(d, small):
    """an optical drive: a graphite body, its tray's slot, the eject button and the light"""
    body = rr(0, 32, 128, 64, 10)
    d.path(body, d.key())
    d.vol(body)
    d.well(rr(10, 46, 108, 10 if small else 8, 4))
    d.path(rr(92, 70, 26, 12 if small else 10, 5), d.silver())
    _led(d, 12, 72, 20 if small else 14, 8 if small else 6, "green", not small)


@item("media-flash", ["media-flash", "media-flash-sd-mmc", "media-flash-memory-stick", "media-flash-smart-media",
                      "media-flash-compact-flash", "media-flash-sd", "drive-removable-media-sd", "media-memory-sd"], "devices")
def flash(d, small):
    """a memory card standing up: graphite with its cut corner, gold contacts at the top, the label lit"""
    card = "M24 0h60l28 28v92a8 8 0 0 1-8 8H24a8 8 0 0 1-8-8V8a8 8 0 0 1 8-8z"
    d.path(card, d.key())
    d.vol(card)
    gold = d.two(d.light("amber", .25), d.deep("amber", .25))
    xs = (30, 50, 70) if small else (28, 40, 52, 64, 76)
    for x in xs:
        d.path(rr(x, 8, 12 if small else 8, 24, 3), gold)
    label = rr(28, 52, 72, 64, 8)
    d.path(label, d.lit("blue"))
    d.vol(label)
