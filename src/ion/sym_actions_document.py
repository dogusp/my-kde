"""Ion symbolic icons: documents and folders as toolbar and menu actions (new, open, save, close, export...).

One page for every document-* (sym_actions_kit.page: 12 x 16, the dog-ear 6), one folder for every
folder-*, one disk for every save. Alone the page stands in the middle of its 12 x 16 frame; with a badge
it moves left so the badge's 7 x 7 square (9..16) closes the 16 box, and the page notches round it.
"""

from core import symbolic
from sym_actions_kit import (b_arrow, b_check, b_clock, b_lens, b_lock, b_minus, b_pencil, b_plus, b_x,
                             folder, notch_edge, notched, page, pencil)
from sym_status_kit import body, box, circle, ev, ghost, line, rr


def _page(s, marks="", badge=None, role="text"):
    """the page alone (marks: holes on it) or with a badge (then on x 0..12, notched)"""
    if badge is None:
        box(s, 2, 0, 14, 16)
        body(s, page(2) + marks, role)
        return
    box(s, 0, 0, 16, 16)
    body(s, page(0, badge=True) + marks, role)
    badge(s)


LINES = rr(4, 8, 6, 2, 1) + rr(4, 12, 6, 2, 1)           # text on the lone page (x 2..14)


@symbolic("document-new", ["document-new", "document-new-from-template"], group="document")
def doc_new(s):
    _page(s, badge=b_plus)


@symbolic("document-single", ["document-single", "documentinfo", "folder-documents-symbolic"], group="document")
def doc_plain(s):
    _page(s, LINES)


@symbolic("document-close", ["document-close"], group="document")
def doc_close(s):
    _page(s, badge=b_x)


@symbolic("document-edit", ["document-edit", "edit-entry", "entry-edit", "document-edit-sign", "document-sign", "edit"], group="document")
def doc_edit(s):
    _page(s, badge=b_pencil)


@symbolic("document-export", ["document-export", "document-export-table", "document-send", "export"], group="document")
def doc_export(s):
    _page(s, badge=lambda s: b_arrow(s, 90))


@symbolic("document-import", ["document-import"], group="document")
def doc_import(s):
    _page(s, badge=lambda s: b_arrow(s, 180))


@symbolic("document-open-recent", ["document-open-recent"], group="document")
def doc_recent(s):
    _page(s, badge=b_clock)


@symbolic("document-preview", ["document-preview", "document-print-preview", "document-preview-archive", "preview"], group="document")
def doc_preview(s):
    _page(s, badge=b_lens)


@symbolic("document-encrypt", ["document-encrypt", "document-encrypted", "document-edit-encrypt"], group="document")
def doc_encrypt(s):
    _page(s, badge=b_lock)


@symbolic("document-decrypt", ["document-decrypt", "document-edit-decrypt"], group="document")
def doc_decrypt(s):
    _page(s, badge=lambda s: b_lock(s, open_=True))


@symbolic("document-revert", ["document-revert", "document-cleanup"], group="document")
def doc_revert(s):
    def back(s):
        line(s, "M11.2 9.4 9.6 11l1.6 1.6M9.6 11h3.6a2 2 0 0 1 0 4H12", width=1.6)
    _page(s, badge=back)


@symbolic("document-properties", ["document-properties", "dialog-object-properties", "document-page-setup"], group="document")
def doc_properties(s):
    _page(s, rr(4, 8, 2, 2, 1) + rr(7, 8, 5, 2, 1) + rr(4, 12, 2, 2, 1) + rr(7, 12, 5, 2, 1))


@symbolic("document-multiple", ["document-multiple", "document-duplicate", "edit-clone"], group="document")
def doc_multiple(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 5v8.6A2.4 2.4 0 0 0 3.4 16H10")
    body(s, page(4))


@symbolic("document-scan", ["document-scan"], group="document")
def doc_scan(s):
    box(s, 0, 0, 16, 16)
    body(s, page(2))
    ev(s, "M2 7h12v4H2z", "background")
    ev(s, rr(0, 8, 16, 2, 1), "highlight")


@symbolic("document-share", ["document-share", "emblem-shared", "send-to"], group="document")
def doc_share(s):
    box(s, 0, 0, 16, 16)
    line(s, "M5 6.6 11 3.4M5 9.4 11 12.6")
    ev(s, circle(13, 3, 3) + circle(3, 8, 3) + circle(13, 13, 3))


# --- the disk: one body for every save; the shutter and the label are holes
DISK = ("M2 0H11.6L16 4.4V14a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2V2a2 2 0 0 1 2-2z"
        "M4 2h6v3.4a.6.6 0 0 1-.6.6H4.6a.6.6 0 0 1-.6-.6z" + rr(3, 9, 10, 5, .8))


def disk(x=0, y=0, badge=False):
    if not badge:
        return DISK
    return ("M2 0H11.6L16 4.4" + notch_edge(16, 16) + "H2a2 2 0 0 1-2-2V2a2 2 0 0 1 2-2z"
            "M4 2h6v3.4a.6.6 0 0 1-.6.6H4.6a.6.6 0 0 1-.6-.6z")


@symbolic("document-save", ["document-save", "document-save-symbolic"], group="document")
def save(s):
    box(s, 0, 0, 16, 16)
    body(s, DISK)


@symbolic("document-save-as", ["document-save-as", "document-save-as-template"], group="document")
def save_as(s):
    box(s, 0, 0, 16, 16)
    body(s, disk(badge=True))
    b_pencil(s)


@symbolic("document-save-all", ["document-save-all"], group="document")
def save_all(s):
    box(s, 0, 0, 16, 16)
    line(s, "M1 11V3a2 2 0 0 1 2-2h8")
    body(s, "M5.8 4H13L16 7V14.2a1.8 1.8 0 0 1-1.8 1.8H5.8A1.8 1.8 0 0 1 4 14.2V5.8A1.8 1.8 0 0 1 5.8 4z"
            "M7 6h4v2.4a.6.6 0 0 1-.6.6H7.6a.6.6 0 0 1-.6-.6z" + rr(6.4, 11, 7.2, 3, .6))


def _folder(s, badge=None):
    box(s, 0, 1 if badge is None else 2, 16, 15 if badge is None else 16)
    body(s, folder(badge is not None))
    if badge:
        badge(s)


@symbolic("folder-new", ["folder-new", "folder-add", "bookmark-add-folder"], group="document")
def folder_new(s):
    _folder(s, b_plus)


@symbolic("document-open", ["document-open", "document-open-folder", "folder-open-symbolic", "document-open-data"], group="document")
def open_(s):
    box(s, 0, 1, 16, 15)
    body(s, "M0 2.6A1.6 1.6 0 0 1 1.6 1H5.4c.4 0 .8.2 1.1.5L8 3h4.4A1.6 1.6 0 0 1 14 4.6V6H4.2c-.8 0-1.4.4-1.7 1.1L0 13.2z")
    body(s, "M4.7 7.4h10.5c.6 0 1 .6.8 1.1l-2.2 5.4c-.3.7-.9 1.1-1.6 1.1H1.6c-.6 0-1-.6-.8-1.1l2.3-5.4c.3-.7.9-1.1 1.6-1.1z")


@symbolic("folder-open-recent", ["folder-open-recent", "document-open-remote"], group="document")
def folder_recent(s):
    _folder(s, b_clock)
