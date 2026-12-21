"""Ion symbolic kit: the shared silhouettes and geometry of the status families (registers no icon).

Every status glyph is drawn on the 16 grid at its final size: the long side runs 0..16 and the short side
is centred on 8, so fitting (core.sym_svg) leaves it where it is and the straight edges drawn on whole
units stay on whole pixels at 16 px (and at 32, 48). Two rules make that hold:

  - box(): two marks at 12 % in the frame's corners, a tenth of a unit each. They are below what the eye
    sees at any size (1/100 of a pixel at 16 px) but above the 8 % threshold of tools/ion.py measure, so
    the measured box is exactly the frame drawn, not the antialiased edge of a curve. A family draws the
    same frame in every member, so a speaker or a battery case does not change size or move between
    states when the level changes (volume-low has no outer wave, but the same frame as volume-high).
  - Strokes are 2 wide with their straight runs centred on whole units, so both edges are crisp (1.6 on
    the 16 grid always left one edge, or a symmetric glyph's axis, half covered); bodies and holes have
    their straight edges on whole units.

Holes are real (fill-rule evenodd) wherever the hole lies inside the body; outline() and cross() turn a
stroke into an outline so a check or an x can be a hole. Where a mark crosses a body's edge (a slash,
a badge) it is cut with core's cut, which knockout.py turns into a hole in what lies under it.
"""

import math

from core import BLACK, GTK_CLASSES, SYM_CLASSES, WHITE

W = 2            # the stroke (the approved batch drew 1.6 on a 13.6 box: 1.9 px once fitted)
# the x inside a small round button, a tab's close (2026-12-21): Ion draws it as my-kde-button-close;
# tools/build.py draws Konsole's and JetBrains' buttons with it and scales GTK's x to its span
BUTTON_CLOSE_X = "M5 5 11 11M11 5 5 11"
BUTTON_CLOSE_WIDTH = 1.5
H = W / 2


def f(v):
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pt(p):
    return "%s %s" % (f(p[0]), f(p[1]))


# --- painting -------------------------------------------------------------------------------------

def box(s, x0, y0, x1, y1):
    """the glyph's frame (see the module's docstring)"""
    for x, y in ((x0, y0), (x1 - .1, y1 - .1)):
        s.add('<rect x="%s" y="%s" width=".1" height=".1" class="ColorScheme-Text" fill="currentColor" fill-opacity=".12"/>' % (f(x), f(y)))


def ev(s, d, role="text", opacity=None):
    """a flat fill with real holes"""
    s.add('<path fill-rule="evenodd" class="%s" fill="currentColor"%s d="%s"/>'
          % (SYM_CLASSES[role], ' fill-opacity="%s"' % opacity if opacity is not None else "", d))


def body(s, d, role="text", opacity=None):
    """a body with the top light (core's sym_body), holes allowed"""
    ev(s, d, role, opacity)
    # GTK paints every part of a symbolic icon in the text colour unless its class names a status
    # (core.GTK_CLASSES): over a status body the light names the body's, or it covers the body
    gtk = GTK_CLASSES.get(SYM_CLASSES[role])
    s.add('<path fill-rule="evenodd"%s fill="%s" d="%s"/>' % (
        ' class="%s"' % gtk if gtk else "", s.lin([(0, WHITE, .28), (.45, WHITE, 0), (.7, BLACK, 0), (1, BLACK, .14)]), d))


def line(s, d, role="text", width=W, opacity=None):
    s.add('<path d="%s" class="%s" fill="none" stroke="currentColor" stroke-width="%s" stroke-linecap="round" '
          'stroke-linejoin="round"%s/>' % (d, SYM_CLASSES[role], f(width), ' stroke-opacity="%s"' % opacity if opacity is not None else ""))


def ghost(s, d, opacity=.3):
    """the absent part of a level (a wave not lit, a bar not reached)"""
    ev(s, d, "text", opacity)


def dot(s, cx, cy, r, role, ring=1.0):
    """a status badge: a dot in a ring cut out of what is under it (approved bell and updates)"""
    s.add('<circle cx="%s" cy="%s" r="%s" class="ColorScheme-Background" fill="currentColor"/>' % (f(cx), f(cy), f(r + ring)))
    s.add('<circle cx="%s" cy="%s" r="%s" class="%s" fill="currentColor"/>' % (f(cx), f(cy), f(r), SYM_CLASSES[role]))


def slash(s, x0=1.3, y0=1.3, x1=14.7, y1=14.7, role="text", gap=1.2):
    """the one 'off' mark: a stroke from top left to bottom right, cut free of what is under it"""
    d = "M%s L%s" % (pt((x0, y0)), pt((x1, y1)))
    line(s, d, "background", W + 2 * gap)
    line(s, d, role)


# --- geometry -------------------------------------------------------------------------------------

def rr(x, y, w, h, r):
    """a rounded rectangle (core.rr, kept here so the numbers print short)"""
    r = min(r, w / 2, h / 2)
    return ("M%s %sh%sa%s %s 0 0 1 %s %sv%sa%s %s 0 0 1 %s %sh%sa%s %s 0 0 1 %s %sv%sa%s %s 0 0 1 %s %sz" % tuple(
        f(v) for v in (x + r, y, w - 2 * r, r, r, r, r, h - 2 * r, r, r, -r, r, -(w - 2 * r), r, r, -r, -r, -(h - 2 * r), r, r, r, -r)))


def circle(cx, cy, r):
    return "M%s %sa%s %s 0 1 1 0 %sa%s %s 0 1 1 0 %sz" % (f(cx), f(cy - r), f(r), f(r), f(2 * r), f(r), f(r), f(-2 * r))


def polar(cx, cy, r, a):
    """a point on a circle, a in degrees clockwise from twelve o'clock"""
    t = math.radians(a)
    return (cx + r * math.sin(t), cy - r * math.cos(t))


def arc(cx, cy, r, a0, a1):
    """an open arc, clockwise from a0 to a1"""
    return "M%s A%s %s 0 %d 1 %s" % (pt(polar(cx, cy, r, a0)), f(r), f(r), 1 if a1 - a0 > 180 else 0, pt(polar(cx, cy, r, a1)))


def sector(cx, cy, r, a0, a1):
    """a pie slice with its point at the centre"""
    return "M%s L%s A%s %s 0 %d 1 %sz" % (pt((cx, cy)), pt(polar(cx, cy, r, a0)), f(r), f(r), 1 if a1 - a0 > 180 else 0, pt(polar(cx, cy, r, a1)))


def outline(pts, w=W):
    """the outline of a polyline stroked w wide with round caps and joins, as one closed path,
    so it can be a hole (a check, a chevron, an arrow) instead of a stroke"""
    h = w / 2

    def side(p):
        out = []
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            out.append((a, b, (dx / L, dy / L), (-dy / L, dx / L)))
        cmds = []
        for i, (a, b, d, n) in enumerate(out):
            s0 = (a[0] + h * n[0], a[1] + h * n[1])
            s1 = (b[0] + h * n[0], b[1] + h * n[1])
            if i == 0:
                cmds.append(("L", s0))
            if i < len(out) - 1:
                a2, b2, d2, n2 = out[i + 1]
                cr = d[0] * d2[1] - d[1] * d2[0]
                t0 = (b[0] + h * n2[0], b[1] + h * n2[1])
                if cr > 1e-9:     # turning toward this side: mitre
                    # intersection of s0+u*d and t0+v*d2
                    den = d[0] * d2[1] - d[1] * d2[0]
                    u = ((t0[0] - s0[0]) * d2[1] - (t0[1] - s0[1]) * d2[0]) / den
                    cmds.append(("L", (s0[0] + u * d[0], s0[1] + u * d[1])))
                else:              # the outer side: round
                    cmds.append(("L", s1))
                    cmds.append(("A", t0, 0))
            else:
                cmds.append(("L", s1))
        return cmds, out

    fw, segs = side(pts)
    bw, segs2 = side(list(reversed(pts)))

    def cap(end, d, n):
        # from end + h*n round the end (bulging along d) to end - h*n: two quarter turns
        m = (end[0] + h * d[0], end[1] + h * d[1])
        q = (end[0] - h * n[0], end[1] - h * n[1])
        return "A%s %s 0 0 0 %sA%s %s 0 0 0 %s" % (f(h), f(h), pt(m), f(h), f(h), pt(q))

    d = ""
    for i, (c, p, *rest) in enumerate(fw):
        d += ("M" if i == 0 else ("L" if c == "L" else "A%s %s 0 0 0 " % (f(h), f(h)))) + pt(p)
    a, b, dd, n = segs[-1]
    d += cap(b, dd, n)
    for i, (c, p, *rest) in enumerate(bw):
        d += ("L" if c == "L" else "A%s %s 0 0 0 " % (f(h), f(h))) + pt(p)
    a, b, dd, n = segs2[-1]
    d += cap(b, dd, n)
    return d + "z"


def cross(cx, cy, arm, w=W, rot=45):
    """an x (rot 45) or a plus (rot 0) with round ends as one outline, so it can be a hole"""
    h = w / 2
    us = [polar(0, 0, 1, rot + 90 * k) for k in range(4)]
    d = ""
    for k in range(4):
        u, prev, nxt = us[k], us[k - 1], us[(k + 1) % 4]
        c0 = (cx + h * (prev[0] + u[0]), cy + h * (prev[1] + u[1]))
        e = (cx + arm * u[0], cy + arm * u[1])
        a = (e[0] + h * prev[0], e[1] + h * prev[1])
        m = (e[0] + h * u[0], e[1] + h * u[1])
        b = (e[0] + h * nxt[0], e[1] + h * nxt[1])
        d += ("M" if k == 0 else "L") + pt(c0) + "L" + pt(a)
        d += "A%s %s 0 0 1 %sA%s %s 0 0 1 %s" % (f(h), f(h), pt(m), f(h), f(h), pt(b))
    return d + "z"


def hull(centres, r):
    """the convex hull of equal circles round the given centres (a rounded polygon whose corners are
    true arcs, so its extremes are exactly the centres +- r)"""
    n = len(centres)
    area = sum(centres[i][0] * centres[(i + 1) % n][1] - centres[(i + 1) % n][0] * centres[i][1] for i in range(n))
    if area < 0:
        centres = list(reversed(centres))
    norms = []
    for i in range(n):
        a, b = centres[i], centres[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        norms.append((dy / L, -dx / L))      # outward for a clockwise (screen) outline
    d = ""
    for i in range(n):
        a, b = centres[i], centres[(i + 1) % n]
        nx, ny = norms[i]
        p, q = (a[0] + r * nx, a[1] + r * ny), (b[0] + r * nx, b[1] + r * ny)
        d += ("M" if i == 0 else "L") + pt(p) + "L" + pt(q)
        mx, my = norms[(i + 1) % n]
        d += "A%s %s 0 0 1 %s" % (f(r), f(r), pt((b[0] + r * mx, b[1] + r * my)))
    return d + "z"


# the trash: handle, lid and a bin with two ribs (edit-delete, the places' trash)
TRASH = ("M6 0h4a1 1 0 0 1 1 1v1H5V1a1 1 0 0 1 1-1z" + rr(0, 2, 16, 2, 1) +
         "M1.6 5h12.8l-.9 9.2A2 2 0 0 1 11.5 16h-7a2 2 0 0 1-2-1.8z" + rr(5, 7, 2, 6, 1) + rr(9, 7, 2, 6, 1))
