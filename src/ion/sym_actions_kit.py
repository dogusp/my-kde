"""Ion symbolic kit for the action glyphs (registers no icon): the shared silhouettes of the toolbar and
menu families and their badges.

The rules are sym_status_kit's (16 grid, drawn at the final size, box() for the frame, strokes 2 on whole
units, real holes). Two things are added for actions:

  - ONE SILHOUETTE PER FAMILY: every document-* is the same page (12 x 16, the corner folded), every
    folder-* the same folder, every mail-* the same envelope, the window-*, tab-* and view-split-* the
    same frame. A badge never changes the silhouette's size.
  - THE BADGE: what is done to the thing (add, remove, close, edit, open, lock...) sits in the bottom
    right corner, in a 7 x 7 square (9..16). The silhouette gives it room with a true notch where it can
    (notched(): the outline turns round the badge, so the gap is a real hole on any ground, a selected
    row included); where the badge crosses a stroke or a busy body it is cut free with the ground's
    colour, as round-1's dot() and slash() do (cut_line()).
"""

import math

from sym_status_kit import W, box, circle, ev, f, hull, line, pt, rr

BX, BY, BR = 12.5, 12.5, 3.5     # the badge's square, 9..16, and its centre
GAP = 1.2                        # the room round a badge (as kit.slash)


def cut_line(s, d, gap=GAP, width=W):
    """a stroke cut free of what is under it (kit.slash's way; the cut is a hole, knockout.py)"""
    line(s, d, "background", width + 2 * gap)


def cut_fill(s, d, gap=GAP):
    """a filled mark cut free of what is under it"""
    s.add('<path d="%s" class="ColorScheme-Background" fill="currentColor" stroke="currentColor" stroke-width="%s" '
          'stroke-linejoin="round"/>' % (d, f(2 * gap)))


# --- notched outlines: a rounded rectangle whose bottom right corner turns round the badge -------------

def notch_corner(x1, y1, cx=BX, cy=BY, R=BR + GAP):
    """the two points where the notch circle (cx, cy, R) leaves the right edge x1 and the bottom edge y1,
    and the arc between them (counter-clockwise, round the badge's near side)"""
    dy = math.sqrt(max(R * R - (x1 - cx) ** 2, 0))
    dx = math.sqrt(max(R * R - (y1 - cy) ** 2, 0))
    top = (x1, cy - dy)
    left = (cx - dx, y1)
    a0 = math.atan2(top[1] - cy, top[0] - cx)
    a1 = math.atan2(left[1] - cy, left[0] - cx)
    sweep = (a0 - a1) % (2 * math.pi)        # counter-clockwise on the screen
    return top, left, "A%s %s 0 %d 0 %s" % (f(R), f(R), 1 if sweep > math.pi else 0, pt(left))


def notch_edge(x1, y1):
    """the right edge's run down to the notch and the arc round it: 'V..A..' to append after the
    outline reached (x1, something above the notch)"""
    top, left, a = notch_corner(x1, y1)
    return "V%s%s" % (f(top[1]), a)


def notched(x0, y0, x1, y1, r, badge=True, fold=None):
    """a rounded rectangle; badge: the bottom right corner notched round the badge; fold: the top right
    corner cut at 45 degrees from (x1 - fold, y0) to (x1, y0 + fold) (a page's dog-ear)"""
    d = "M%s %s" % (f(x0 + r), f(y0))
    if fold:
        d += "H%sL%s %s" % (f(x1 - fold), f(x1), f(y0 + fold))
    else:
        d += "H%sA%s %s 0 0 1 %s %s" % (f(x1 - r), f(r), f(r), f(x1), f(y0 + r))
    if badge:
        top, left, a = notch_corner(x1, y1)
        d += "V%s%s" % (f(top[1]), a)
    else:
        d += "V%sA%s %s 0 0 1 %s %s" % (f(y1 - r), f(r), f(r), f(x1 - r), f(y1))
    d += "H%sA%s %s 0 0 1 %s %sV%sA%s %s 0 0 1 %s %sz" % (f(x0 + r), f(r), f(r), f(x0), f(y1 - r), f(y0 + r), f(r), f(r), f(x0 + r), f(y0))
    return d


# --- the page: 12 x 16, corner 2, the dog-ear FOLD ---------------------------------------------------

PW, FOLD = 12, 6


def page(x0=2, badge=False):
    """the sheet with its top right corner taken out square (FOLD), and the ear: the triangle on that
    corner's diagonal, parted from the sheet by 1 px (two subpaths, so holes on the sheet stay evenodd)"""
    x1 = x0 + PW
    a = x1 - FOLD
    d = notched(x0, 0, x1, 16, 2, badge, fold=FOLD)
    # notched() cut the corner on the diagonal; square it off to the ear's legs instead
    d = d.replace("H%sL%s %s" % (f(a), f(x1), f(FOLD)), "H%sV%sH%s" % (f(a), f(FOLD), f(x1)), 1)
    return d + "M%s 0L%s %sH%sz" % (f(a + 1), f(x1), f(FOLD - 1), f(a + 1))


# --- badges: 7 x 7 in the corner (9..16) ------------------------------------------------------------

def b_plus(s, role="text"):
    line(s, "M12.5 10v5M10 12.5h5", role)


def b_minus(s, role="text"):
    line(s, "M10 12.5h5", role)


def b_x(s, role="text"):
    line(s, "M10.4 10.4l4.2 4.2M14.6 10.4l-4.2 4.2", role)


def b_check(s, role="text"):
    line(s, "M9.8 12.8l1.9 1.9 3.6-4", role)


def b_arrow(s, rot=0, role="text"):
    """an arrow pointing up (rot 0) turned rot degrees clockwise about the badge's centre"""
    s.add('<g transform="rotate(%d %s %s)">' % (rot, f(BX), f(BY)))
    line(s, "M12.5 15V10M10 12.5l2.5-2.5 2.5 2.5", role)
    s.add('</g>')


def b_clock(s, role="text"):
    ev(s, circle(BX, BY, BR) + "M12 10.4h1V12.3l1.4 1.1-.6.8-1.8-1.4z", role)


def b_dot(s, role="text"):
    ev(s, circle(BX, BY, BR), role)


def b_pencil(s, role="text"):
    ev(s, pencil(9, 9, 7, 1.4), role)


def b_lock(s, open_=False, role="text"):
    line(s, "M11 12.4V10.8a1.5 1.5 0 0 1 3 0" + ("" if open_ else "v1.6"), role, 1.4)
    ev(s, rr(9, 12, 7, 4, 1), role)


def b_lens(s, role="text"):
    line(s, circle(11.9, 11.9, 2) + "M13.5 13.5 15 15", role, 1.6)


# --- the pencil: along the diagonal, the tip at the bottom left -------------------------------------

def _uv(bx, by, sz):
    k = 1 / math.sqrt(2)
    return lambda u, v: (bx + (u + v) * k, by + sz - (u - v) * k)


def pencil(bx, by, sz, a=2.2, r=.6, cap=True):
    """a pencil in the square (bx, by, sz): half width a; the tip at (bx, by + sz); the eraser cap parted
    from the body by a 1 px gap. Both pieces are hulls of round corners, so the extremes are exact."""
    P = _uv(bx, by, sz)
    L = sz * math.sqrt(2) - a
    rt = .5
    tip = P(rt * math.sqrt(2), 0)
    c = a * 1.7                       # the cone's length
    end = L - (3.0 if cap else 0) - r  # the body's last centre
    d = _hull_mixed([tip, P(c, a - r), P(end, a - r), P(end, -(a - r)), P(c, -(a - r))], [rt, r, r, r, r])
    if cap:
        d += hull([P(end + 2 * r + 1, a - r), P(L - r, a - r), P(L - r, -(a - r)), P(end + 2 * r + 1, -(a - r))], r)
    return d


def _hull_mixed(centres, radii):
    """kit.hull with a radius per corner (the tip sharper than the shoulders)"""
    n = len(centres)
    area = sum(centres[i][0] * centres[(i + 1) % n][1] - centres[(i + 1) % n][0] * centres[i][1] for i in range(n))
    if area < 0:
        centres, radii = list(reversed(centres)), list(reversed(radii))
    segs = []
    for i in range(n):
        (ax, ay), (bx, by) = centres[i], centres[(i + 1) % n]
        ra, rb = radii[i], radii[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        # outer tangent of two circles: normal n with n.(b-a) = -(rb - ra)... solve rotated normal
        dr = (rb - ra) / L
        nx0, ny0 = uy, -ux          # outward for clockwise screen outline
        c = math.sqrt(max(1 - dr * dr, 0))
        nx, ny = nx0 * c - ux * dr, ny0 * c - uy * dr
        segs.append(((ax + ra * nx, ay + ra * ny), (bx + rb * nx, by + rb * ny), radii[(i + 1) % n]))
    d = ""
    for i, (p, q, rq) in enumerate(segs):
        d += ("M" if i == 0 else "L") + pt(p) + "L" + pt(q)
        nxt = segs[(i + 1) % n][0]
        d += "A%s %s 0 0 1 %s" % (f(rq), f(rq), pt(nxt))
    return d + "z"


# --- other shared silhouettes ------------------------------------------------------------------------

def frame(x0, y0, x1, y1, r=2.4, t=2, inner_r=.6):
    """a window-like frame: an outline t wide with a real hole"""
    return rr(x0, y0, x1 - x0, y1 - y0, r) + rr(x0 + t, y0 + t, x1 - x0 - 2 * t, y1 - y0 - 2 * t, inner_r)


def dashed_square(x0, y0, sz=16, t=2):
    """a selection frame: corners 4 long, middles 4 long, gaps 2 (16 = 4 2 4 2 4)"""
    x1, y1 = x0 + sz, y0 + sz
    d = ""
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        # an L: 4 along x and 4 along y from the corner, t thick
        xa, xb = sorted((cx, cx + 4 * sx))
        ya, yb = sorted((cy, cy + t * sy))
        d += "M%s %sH%sV%sH%sz" % (f(xa), f(ya), f(xb), f(yb), f(xa))
        xa, xb = sorted((cx, cx + t * sx))
        ya, yb = sorted((cy + t * sy, cy + 4 * sy))
        d += "M%s %sH%sV%sH%sz" % (f(xa), f(ya), f(xb), f(yb), f(xa))
    m0, m1 = x0 + 6, x0 + 10
    d += "M%s %sH%sV%sH%sz" % (f(m0), f(y0), f(m1), f(y0 + t), f(m0))
    d += "M%s %sH%sV%sH%sz" % (f(m0), f(y1 - t), f(m1), f(y1), f(m0))
    m0, m1 = y0 + 6, y0 + 10
    d += "M%s %sH%sV%sH%sz" % (f(x0), f(m0), f(x0 + t), f(m1), f(x0))
    d += "M%s %sH%sV%sH%sz" % (f(x1 - t), f(m0), f(x1), f(m1), f(x1 - t))
    return d


def badge_room(s, R=BR + GAP):
    """room for a badge on a silhouette that cannot be notched (a frame, a stroke): the notch circle as a
    cut (a hole, knockout.py), kept to the 16 box (it was painted in the ground's colour until
    2026-12-21, when a whole disc showed past the box's corner in the bar's 22 px slot)"""
    k = math.sqrt(R * R - (16 - BX) ** 2)
    d = ("M16 %sA%s %s 0 1 0 %s 16H%sA%s %s 0 0 0 16 %sz"
         % (f(BY - k), f(R), f(R), f(BX - k), f(BX + k), f(R), f(R), f(BY + k)))
    s.add('<path d="%s" class="ColorScheme-Background" fill="currentColor"/>' % d)


def strike(s, x0=1, y0=1, x1=15, y1=15, role="text"):
    """the 'off' stroke: drawn over the thing as a ghost, with no cut round it (the rule of the round-1
    off states since 2026-12-16: a ghost, a gap of ground and the stroke read busy at 16 px)"""
    line(s, "M%s L%s" % (pt((x0, y0)), pt((x1, y1))), role)


# --- the picture: a frame with a hill and a sun (view-preview, edit-image, insert-image); with a badge it
# sits one lower (2..16) so the 16 x 14 frame stays on whole pixels when fitted
def picture(dy=0):
    return (rr(0, 1 + dy, 16, 14, 2.4) + rr(2, 3 + dy, 12, 10, .6)
            + "M2 %s 6.2 %sc.4-.5 1.1-.5 1.5 0L10.4 %sl1.2-1.4c.4-.5 1.1-.5 1.5 0L14 %sV%sz" % (f(13 + dy), f(7.8 + dy), f(11 + dy), f(10.8 + dy), f(13 + dy))
            + circle(10.5, 6 + dy, 1.5))


PICTURE = picture()

# --- the eye: an almond with the iris as a ring hole round the pupil
EYE = "M0 8C2.2 4 4.8 2 8 2s5.8 2 8 6c-2.2 4-4.8 6-8 6S2.2 12 0 8z" + circle(8, 8, 3.6) + circle(8, 8, 2)

# --- the chain: two links and the bar between them, drawn level and turned 45 degrees
LINK = "M7 5H4.1a3 3 0 0 0 0 6H7M9 5h2.9a3 3 0 0 1 0 6H9M5.6 8h4.8"


def chain(s, role="text"):
    s.add('<g transform="rotate(-45 8 8)">')
    line(s, LINK, role)
    s.add('</g>')


# --- the folder: tab at the top left; open, the front flap tilts down
FOLDER = "M0 2.6A1.6 1.6 0 0 1 1.6 1H5.4c.4 0 .8.2 1.1.5L8 3h6.4A1.6 1.6 0 0 1 16 4.6v8.8a1.6 1.6 0 0 1-1.6 1.6H1.6A1.6 1.6 0 0 1 0 13.4z"


def folder(badge=False):
    """with a badge the folder sits one lower (2..16), so its 14 x 16 frame is whole pixels when fitted"""
    if not badge:
        return FOLDER
    return ("M0 3.6A1.6 1.6 0 0 1 1.6 2H5.4c.4 0 .8.2 1.1.5L8 4h6.4A1.6 1.6 0 0 1 16 5.6" + notch_edge(16, 16) + "H1.6A1.6 1.6 0 0 1 0 14.4z")
