"""Cuts as real holes, for symbolic icons.

Ion draws a cut (the room round a badge, the gap that frees a slash, the rune through Bluetooth's
capsule) as a shape in the colour scheme's Background colour over what it cuts. That holds only where
the icon stands on exactly that colour: on the glass bar or a view it was a patch, and GTK paints every
fill of a symbolic icon in one colour (outline.py says how), so there the cut vanished into the body.
Neither renderer has a knock-out both draw: KDE's ignores clip-path, GTK's ignores mask (both checked
2026-12-21). So the cut is taken out of the geometry itself: every painted shape before a cut loses
the cut's area, and the cut is not drawn at all. Shapes after it are untouched (a badge drawn in the
room the cut made).

How: every edge of the shape and of its cuts (curves flattened as in outline.py) is split where it
meets another; each piece is kept when the region "painted and not cut" lies on one side of it and not
the other, turned so the region lies on its left in SVG's y-down space, as outline.py's pieces; the
pieces are chained into closed rings. Under the nonzero rule the rings cover exactly that region,
whatever the shape's own fill rule was. Only the standard library."""

import functools
import math
import re
import xml.etree.ElementTree as ET

from outline import _disc, _f, subpaths

CUT = "ColorScheme-Background"
SNAP = 1e-7           # points closer than this are one vertex
_TF = re.compile(r"(matrix|translate|scale|rotate)\s*\(([^)]*)\)")
_NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
GEOMETRY = {"d", "x", "y", "width", "height", "cx", "cy", "r", "fill-rule"}


# ---------------------------------------------------------------- transforms

def _mul(m, n):
    """m after n"""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def matrix(transform):
    """an SVG transform list as (a, b, c, d, e, f)"""
    m = IDENTITY
    rest = _TF.sub("", transform or "").strip(" ,")
    if rest:
        raise ValueError("knockout: transform not understood: %r" % transform)
    for kind, args in _TF.findall(transform or ""):
        v = [float(x) for x in _NUM.findall(args)]
        if kind == "matrix":
            n = tuple(v)
        elif kind == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif kind == "scale":
            n = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        else:
            a = math.radians(v[0])
            n = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(v) == 3:
                n = _mul(_mul((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        m = _mul(m, n)
    return m


def _apply(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


def _inverse(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    return (d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det)


# ---------------------------------------------------------------- shapes

def rings(el):
    """an element's outline as closed polygons, in its own coordinates"""
    tag, a = el.tag, el.attrib
    if tag == "path":
        d = a["d"]
    elif tag == "rect":
        if "rx" in a or "ry" in a:
            raise ValueError("knockout: a rounded <rect> is not supported; draw it as a path")
        x, y, w, h = (float(a.get(k, 0)) for k in ("x", "y", "width", "height"))
        d = "M%r %rH%rV%rH%rZ" % (x, y, x + w, y + h, x)
    elif tag == "circle":
        d = _disc((float(a.get("cx", 0)), float(a.get("cy", 0))), float(a["r"]))
    else:
        raise ValueError("knockout: <%s> is not supported" % tag)
    out = []
    for pts, _closed in subpaths(d):
        ring = [pts[0]]
        for p in pts[1:]:
            if math.dist(p, ring[-1]) > 1e-12:
                ring.append(p)
        if len(ring) > 1 and math.dist(ring[0], ring[-1]) <= 1e-12:
            ring.pop()
        if len(ring) >= 3:
            out.append(ring)
    return out


class Region:
    """polygons with a fill rule, for point tests"""

    def __init__(self, polys, evenodd=False):
        self.polys = [(p, min(x for x, _ in p), max(x for x, _ in p), min(y for _, y in p), max(y for _, y in p))
                      for p in polys]
        self.evenodd = evenodd
        self.box = (min(b[1] for b in self.polys), min(b[3] for b in self.polys),
                    max(b[2] for b in self.polys), max(b[4] for b in self.polys)) if polys else None

    def winding(self, x, y):
        w = 0
        for ring, x0b, x1b, y0b, y1b in self.polys:
            if y < y0b or y > y1b or x > x1b:
                continue
            n = len(ring)
            for i in range(n):
                x0, y0 = ring[i]
                x1, y1 = ring[(i + 1) % n]
                if y0 <= y:
                    if y1 > y and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) > 0:
                        w += 1
                elif y1 <= y and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) < 0:
                    w -= 1
        return w

    def inside(self, x, y):
        w = self.winding(x, y)
        return w % 2 == 1 if self.evenodd else w != 0


def _overlap(a, b):
    return a and b and a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


# ---------------------------------------------------------------- the difference

class _Snap:
    """one vertex for points closer than SNAP"""

    def __init__(self):
        self.cells = {}

    def __call__(self, p):
        cx, cy = round(p[0] / SNAP), round(p[1] / SNAP)
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for q in self.cells.get((i, j), ()):
                    if abs(q[0] - p[0]) <= SNAP and abs(q[1] - p[1]) <= SNAP:
                        return q
        p = (p[0], p[1])
        self.cells.setdefault((cx, cy), []).append(p)
        return p


def _splits(edges):
    """for every edge, the points on it where another edge meets it (its ends included)"""
    pts = [[a, b] for a, b in edges]
    boxes = [(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])) for a, b in edges]
    order = sorted(range(len(edges)), key=lambda i: boxes[i][0])

    def on(p, a, b):
        """p lies on the segment a-b, strictly between its ends"""
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2
        if t <= 0 or t >= 1:
            return False
        qx, qy = a[0] + t * dx, a[1] + t * dy
        return math.hypot(p[0] - qx, p[1] - qy) <= SNAP and math.dist(p, a) > SNAP and math.dist(p, b) > SNAP

    for k, i in enumerate(order):
        a, b = edges[i]
        bi = boxes[i]
        for j in order[k + 1:]:
            bj = boxes[j]
            if bj[0] > bi[1] + SNAP:
                break
            if bj[2] > bi[3] + SNAP or bi[2] > bj[3] + SNAP:
                continue
            c, d = edges[j]
            # an end of one on the other (touching, and collinear overlap)
            for p, (s, e), lst in ((c, (a, b), pts[i]), (d, (a, b), pts[i]), (a, (c, d), pts[j]), (b, (c, d), pts[j])):
                if on(p, s, e):
                    lst.append(p)
            r = (b[0] - a[0], b[1] - a[1])
            s = (d[0] - c[0], d[1] - c[1])
            den = r[0] * s[1] - r[1] * s[0]
            if abs(den) <= 1e-15 * (abs(r[0]) + abs(r[1])) * (abs(s[0]) + abs(s[1])):
                continue
            q = (c[0] - a[0], c[1] - a[1])
            t = (q[0] * s[1] - q[1] * s[0]) / den
            u = (q[0] * r[1] - q[1] * r[0]) / den
            if 0 < t < 1 and 0 < u < 1:
                p = (a[0] + t * r[0], a[1] + t * r[1])
                pts[i].append(p)
                pts[j].append(p)
    return pts


def difference(painted, cuts):
    """the region of `painted` (a Region) outside every Region in `cuts`, as rings for the nonzero rule"""
    snap = _Snap()
    edges = []
    for reg in [painted] + cuts:
        for ring, *_ in reg.polys:
            for p, q in zip(ring, ring[1:] + ring[:1]):
                edges.append((snap(p), snap(q)))
    edges = [(a, b) for a, b in edges if a != b]

    def inside(x, y):
        return painted.inside(x, y) and not any(c.inside(x, y) for c in cuts)

    pieces = set()
    for (a, b), on in zip(edges, _splits(edges)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        ts = sorted({snap(p) for p in on}, key=lambda p: ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)
        for p, q in zip(ts, ts[1:]):
            if p != q:
                pieces.add((p, q) if p < q else (q, p))
    out = {}
    for p, q in sorted(pieces):
        dx, dy = q[0] - p[0], q[1] - p[1]
        l = math.hypot(dx, dy)
        eps = max(min(1e-5, l / 4), 1e-9)
        nx, ny = -dy / l * eps, dx / l * eps
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        left, right = inside(mx + nx, my + ny), inside(mx - nx, my - ny)
        if left != right:
            s, e = (p, q) if left else (q, p)
            out.setdefault(s, []).append(e)
    return _chain(out)


def _chain(out):
    """directed edges (start -> [ends]) as closed rings"""
    loops = []
    for start in sorted(out):
        while out.get(start):
            ring, v = [start], out[start].pop()
            while v != start:
                ring.append(v)
                nxt = out.get(v)
                if not nxt:
                    raise ValueError("knockout: an outline does not close at %r" % (v,))
                v = nxt.pop()
            loops.append(_straighten(ring))
    return [r for r in loops if len(r) >= 3]


def _straighten(ring):
    """drop the points a ring passes straight through"""
    changed = True
    while changed and len(ring) > 3:
        changed = False
        keep = []
        n = len(ring)
        for i in range(n):
            a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            dot = (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])
            if abs(cross) <= 1e-12 and dot > 0:
                changed = True
                continue
            keep.append(b)
        ring = keep
    return ring


# ---------------------------------------------------------------- the SVG fragment

@functools.lru_cache(maxsize=None)     # the same icon is written per accent, size and slot
def knock_out(svg):
    """an icon's body (Ion's symbolic SVG fragment, fills only) with every cut taken out of what it covers"""
    if CUT not in svg:
        return svg
    root = ET.fromstring("<r>%s</r>" % svg)
    items = []      # (element, parent, matrix) in document order

    def walk(node, m):
        for el in list(node):
            if el.tag == "g":
                extra = set(el.attrib) - {"transform"}
                if extra:
                    raise ValueError("knockout: a group with %s is not supported" % sorted(extra))
                walk(el, _mul(m, matrix(el.get("transform"))))
            else:
                items.append((el, node, _mul(m, matrix(el.get("transform")))))
    walk(root, IDENTITY)

    def region(el, m):
        return Region([[_apply(m, p) for p in ring] for ring in rings(el)], el.get("fill-rule") == "evenodd")

    regions = [region(el, m) for el, _, m in items]
    cut = [CUT in (el.get("class") or "").split() for el, _, _ in items]
    for k, (el, parent, m) in enumerate(items):
        if cut[k]:
            parent.remove(el)
            continue
        over = [regions[j] for j in range(k + 1, len(items)) if cut[j] and _overlap(regions[k].box, regions[j].box)]
        if not over:
            continue
        back = _inverse(m)
        d = "".join("M" + "L".join("%s %s" % (_f(x), _f(y)) for x, y in (_apply(back, p) for p in ring)) + "Z"
                    for ring in difference(regions[k], over))
        keep = {n: v for n, v in el.attrib.items() if n not in GEOMETRY}
        idx = list(parent).index(el)
        parent.remove(el)
        if d:
            new = ET.Element("path", {"d": d, **keep})
            parent.insert(idx, new)

    def prune(node):
        for el in list(node):
            if el.tag == "g":
                prune(el)
                if not len(el):
                    node.remove(el)
    prune(root)
    return "".join(ET.tostring(el, encoding="unicode", short_empty_elements=True) for el in root)
