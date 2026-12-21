"""Ion symbolic icons: the places, as Dolphin's places panel and the file dialogs list them.

GNOME's Files draws its sidebar in plain glyphs in the text colour, and so does ours (2026-12-21, the
user: a sidebar like GNOME's with Home, the folders and the disks; one-colour glyphs, option A). The
places bookmarks name these (src/dolphin/dolphin.py writes the names into user-places.xbel), always with
-symbolic, since the plain names are the coloured folders of the file views. Where a glyph of the same
meaning exists it carries the place's name too (go-home, display, document-single, download, edit-delete,
globe); this file draws the ones that had none.
"""

from core import symbolic
from sym_actions_kit import PICTURE, folder
from sym_status_kit import TRASH, body, box, circle, ev, line, rr


@symbolic("place-folder", ["folder-symbolic"], group="places")
def place_folder(s):
    box(s, 0, 1, 16, 15)
    body(s, folder())


@symbolic("place-pictures", ["folder-pictures-symbolic", "folder-images-symbolic"], group="places")
def place_pictures(s):
    box(s, 0, 1, 16, 15)
    ev(s, PICTURE)


# two beamed notes, the heads on the left of their stems
@symbolic("place-music", ["folder-music-symbolic", "folder-sound-symbolic", "audio-x-generic-symbolic"], group="places")
def place_music(s):
    box(s, 1, 1, 15, 15)
    line(s, "M6 12.4V4.2L14 2v8.4")
    body(s, circle(3.6, 12.4, 2.4) + circle(11.6, 10.4, 2.4))


# a film camera seen from the side: the body and the lens's cone
@symbolic("place-videos", ["folder-videos-symbolic", "folder-video-symbolic", "video-x-generic-symbolic"], group="places")
def place_videos(s):
    box(s, 0, 3, 16, 13)
    body(s, rr(0, 3, 11, 10, 2) + "M12 6.4 15.2 4.3A.5.5 0 0 1 16 4.7v6.6a.5.5 0 0 1-.8.4L12 9.6z")


# the trash with something in it: the bin without its lid and two sheets standing out of it, apart
# from the rim. KIO names a full trash by adding -full to the bookmark's icon, so
# user-trash-symbolic-full is the name it asks for (kfileplacesitem.cpp, iconNameForBookmark).
# Dolphin asks user-trash-full whatever the bookmark names: in the 22 px slot it is this glyph
@symbolic("place-trash-full", ["user-trash-symbolic-full", "user-trash-full"], group="places")
def place_trash_full(s):
    box(s, 0, 0, 16, 16)
    body(s, "M1.6 5h" + TRASH.split("M1.6 5h", 1)[1])
    s.add('<g transform="rotate(-14 5 3)">')
    body(s, rr(2.6, 0.6, 5, 4.4, .8))
    s.add('</g><g transform="rotate(12 11 2.6)">')
    body(s, rr(8.6, 0.2, 5, 4.4, .8))
    s.add('</g>')
