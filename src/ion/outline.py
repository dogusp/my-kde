"""Strokes as filled shapes, for symbolic icons.

GTK paints a symbolic icon by forcing its own colour onto the fill of every path (gtkicontheme's
symbolic loader) and leaves strokes out: a stroked glyph comes out blank (a close x measured 0 pixels
on 2026-12-21) or, where the open path encloses an area, as a filled wedge (a chevron became a
triangle). KDE draws strokes. So a symbolic icon is written with fills only: every stroked path is
replaced by the shape its stroke covers, drawn as a fill, which both toolkits paint alike.

The shape is exact up to the flattening of curves: a round-capped, round-joined stroke of width w
along a polyline is the union of one capsule per segment (a rectangle of width w with a disc of
diameter w at each end). A butt-capped stroke (the "cut" helpers) has no discs at its two open ends.
All pieces are written with the same winding, so under SVG's nonzero rule they add up and never
cancel where they overlap. Curves and arcs are flattened finely enough (a chord deviates less than
TOLERANCE units from the curve, on a 16-unit glyph) that the difference is far below a pixel.

Only the standard library."""

import math
import re

TOLERANCE = 0.01      # units on the 16 grid: the most a chord may deviate from its curve
_NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_CMD = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]")


def _tokens(d):
    """the path's commands and numbers, in order; arc flags may be glued to what follows ("0 01")"""
    out, i = [], 0
    while i < len(d):
        c = d[i]
        if c in " ,\t\n\r":
            i += 1
        elif _CMD.match(c):
            out.append(c)
            i += 1
        else:
            m = _NUM.match(d, i)
            if not m:
                raise ValueError("path: cannot read %r at %d" % (d[i:i + 12], i))
            out.append(m.group(0))
            i = m.end()
    return out


def _arc_points(p0, rx, ry, phi, large, sweep, p1):
    """the points of an SVG arc after p0, up to p1 (SVG 1.1 F.6.5: endpoint to centre)"""
    if rx == 0 or ry == 0 or p0 == p1:
        return [p1]
    rx, ry = abs(rx), abs(ry)
    cphi, sphi = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = cphi * dx + sphi * dy, -sphi * dx + cphi * dy
    lam = (x1 / rx) ** 2 + (y1 / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    k = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        k = -k
    cx1, cy1 = k * rx * y1 / ry, -k * ry * x1 / rx
    cx = cphi * cx1 - sphi * cy1 + (p0[0] + p1[0]) / 2
    cy = sphi * cx1 + cphi * cy1 + (p0[1] + p1[1]) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1 - cx1) / rx, (y1 - cy1) / ry)
    dt = ang((x1 - cx1) / rx, (y1 - cy1) / ry, (-x1 - cx1) / rx, (-y1 - cy1) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    r = max(rx, ry)
    step = 2 * math.acos(max(-1.0, 1 - TOLERANCE / r)) if r > TOLERANCE else math.pi / 2
    n = max(2, int(math.ceil(abs(dt) / max(step, 1e-3))))
    pts = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cphi * ex - sphi * ey + cx, sphi * ex + cphi * ey + cy))
    pts[-1] = p1
    return pts


def _bezier_points(ctrl):
    """the points of a quadratic or cubic Bezier after its start, flattened to TOLERANCE"""
    span = sum(math.dist(ctrl[i], ctrl[i + 1]) for i in range(len(ctrl) - 1))
    n = max(2, int(math.ceil(math.sqrt(span / TOLERANCE) / 2)))
    pts = []
    for i in range(1, n + 1):
        t = i / n
        q = list(ctrl)
        while len(q) > 1:
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        pts.append(q[0])
    pts[-1] = ctrl[-1]
    return pts


def subpaths(d):
    """[(points, closed)] of a path, curves and arcs flattened"""
    toks, i = _tokens(d), 0
    out, pts, closed = [], [], False
    cur = start = (0.0, 0.0)
    last_ctrl, last_cmd, cmd = None, None, None

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    def flag():
        # an arc flag is one digit, possibly glued to the next number
        nonlocal i
        t = toks[i]
        if len(t) > 1 and t[0] in "01" and t[1] not in ".eE":
            toks[i] = t[1:]
            return int(t[0])
        i += 1
        return int(float(t))

    def finish():
        nonlocal pts, closed
        if pts:
            out.append((pts, closed))
        pts, closed = [], False

    while i < len(toks):
        if _CMD.fullmatch(toks[i]):
            cmd = toks[i]
            i += 1
        elif cmd is None:
            raise ValueError("path: a number before any command")
        elif cmd in "Mm":
            cmd = "L" if cmd == "M" else "l"   # numbers after a move are lines
        rel = cmd.islower()
        c = cmd.upper()
        base = cur if rel else (0.0, 0.0)
        if c == "Z":
            if pts:
                closed = True
                finish()
            cur = start
            last_ctrl, last_cmd = None, "Z"
            continue
        if c != "M" and not pts:
            pts = [cur]     # drawing on after a close starts where the closed one began
        if c == "M":
            finish()
            cur = (base[0] + num(), base[1] + num())
            start = cur
            pts = [cur]
        elif c == "L":
            cur = (base[0] + num(), base[1] + num())
            pts.append(cur)
        elif c == "H":
            cur = ((cur[0] if rel else 0.0) + num(), cur[1])
            pts.append(cur)
        elif c == "V":
            cur = (cur[0], (cur[1] if rel else 0.0) + num())
            pts.append(cur)
        elif c in "CS":
            if c == "C":
                c1 = (base[0] + num(), base[1] + num())
            else:
                c1 = (2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1]) if last_cmd in "CS" and last_ctrl else cur
            c2 = (base[0] + num(), base[1] + num())
            end = (base[0] + num(), base[1] + num())
            pts += _bezier_points([cur, c1, c2, end])
            last_ctrl, cur = c2, end
            last_cmd = c
            continue
        elif c in "QT":
            if c == "Q":
                q1 = (base[0] + num(), base[1] + num())
            else:
                q1 = (2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1]) if last_cmd in "QT" and last_ctrl else cur
            end = (base[0] + num(), base[1] + num())
            pts += _bezier_points([cur, q1, end])
            last_ctrl, cur = q1, end
            last_cmd = c
            continue
        elif c == "A":
            rx, ry, phi = num(), num(), num()
            large, sweep = flag(), flag()
            end = (base[0] + num(), base[1] + num())
            pts += _arc_points(cur, rx, ry, phi, large, sweep, end)
            cur = end
        last_ctrl, last_cmd = None, c
    finish()
    return out


def _f(v):
    s = "%.3f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def _disc(c, r):
    # drawn with sweep 1: in SVG's y-down space its shoelace area is positive, as every piece here
    return "M%s %sA%s %s 0 1 1 %s %sA%s %s 0 1 1 %s %sZ" % (
        _f(c[0] + r), _f(c[1]), _f(r), _f(r), _f(c[0] - r), _f(c[1]), _f(r), _f(r), _f(c[0] + r), _f(c[1]))


def stroke_to_fill(d, width, cap="round"):
    """the area a stroke of this width covers, as a path to fill with the nonzero rule"""
    h = width / 2
    parts = []
    for pts, closed in subpaths(d):
        # repeated points add nothing
        clean = [pts[0]]
        for p in pts[1:]:
            if math.dist(p, clean[-1]) > 1e-9:
                clean.append(p)
        if closed and len(clean) > 1 and math.dist(clean[0], clean[-1]) < 1e-9:
            clean.pop()
        if len(clean) == 1:
            if cap == "round":
                parts.append(_disc(clean[0], h))
            continue
        segs = list(zip(clean, clean[1:]))
        if closed:
            segs.append((clean[-1], clean[0]))
        for a, b in segs:
            l = math.dist(a, b)
            nx, ny = -(b[1] - a[1]) / l * h, (b[0] - a[0]) / l * h
            quad = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
            if _area(quad) < 0:
                quad.reverse()
            parts.append("M" + "L".join("%s %s" % (_f(x), _f(y)) for x, y in quad) + "Z")
        # joins (and round ends): a disc at every vertex a stroke turns at or ends at
        ends = clean if closed or cap == "round" else clean[1:-1]
        parts += [_disc(p, h) for p in ends]
    return "".join(parts)


_PATH = re.compile(r"<path\b([^>]*?)/>")
_ATTR = re.compile(r'\s([\w:-]+)="([^"]*)"')


def fill_strokes(svg):
    """every stroked <path> of an SVG fragment as a filled one; anything else untouched"""
    def one(m):
        attrs = dict(_ATTR.findall(m.group(1)))
        stroke = attrs.get("stroke")
        if not stroke or stroke == "none":
            return m.group(0)
        keep = {k: v for k, v in attrs.items()
                if not k.startswith("stroke") and k not in ("d", "fill", "fill-opacity", "fill-rule")}
        shape = stroke_to_fill(attrs["d"], float(attrs.get("stroke-width", "1")),
                               attrs.get("stroke-linecap", "butt"))
        extra = "".join(' %s="%s"' % kv for kv in keep.items())
        opacity = attrs.get("stroke-opacity")
        outline = '<path d="%s"%s fill="%s"%s/>' % (shape, extra, stroke,
                                                    ' fill-opacity="%s"' % opacity if opacity else "")
        fill = attrs.get("fill")
        if fill and fill != "none":
            # a filled and stroked path: the fill as it was, the stroke's shape over it
            body = {k: v for k, v in attrs.items() if not k.startswith("stroke")}
            return '<path%s/>' % "".join(' %s="%s"' % kv for kv in body.items()) + outline
        return outline
    return _PATH.sub(one, svg)
