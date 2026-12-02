"""Small geometry kit for tr-d. Everything is exact planar B-rep (hulls of points) so the STLs are exact."""
import math
import numpy as np
import Part
from FreeCAD import Vector as V
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon, box as sbox, Point
from shapely.affinity import rotate as srot, translate as strans
from shapely.ops import unary_union


def hull(pts):
    """Convex hull of 3D points → exact planar-faced solid."""
    P = np.asarray(pts, float)
    h = ConvexHull(P)
    c = P.mean(0)
    faces = []
    for s, eq in zip(h.simplices, h.equations):
        a, b, d = P[s]
        if np.dot(np.cross(b - a, d - a), eq[:3]) < 0:
            b, d = d, b
        faces.append(Part.Face(Part.makePolygon([V(*a), V(*b), V(*d), V(*a)])))
    sol = Part.Solid(Part.Shell(faces))
    sol = sol.removeSplitter()
    if sol.Volume < 0:
        sol.reverse()
    return sol


def ngon(n, R, z=0.0, sx=1.0, sy=1.0, dx=0.0, dy=0.0, rot=0.0, jitter=None):
    """Vertices of an n-gon with a FLAT EDGE facing +Y (the piece's front)."""
    out = []
    for k in range(n):
        a = math.radians(90 - 180.0 / n + k * 360.0 / n + rot)
        r = R * (jitter[k] if jitter else 1.0)
        out.append((dx + sx * r * math.cos(a), dy + sy * r * math.sin(a), z))
    return out


def fuse(shapes):
    shapes = [s for s in shapes if s is not None]
    r = shapes[0].multiFuse(shapes[1:]) if len(shapes) > 1 else shapes[0]
    return r.removeSplitter()


def cut(a, *bs):
    r = a
    for b in bs:
        r = r.cut(b)
    return r.removeSplitter()


def prism2d(poly, z0, z1):
    """Extrude a shapely polygon (with holes) between z0 and z1."""
    solids = []
    geoms = poly.geoms if hasattr(poly, "geoms") else [poly]
    for g in geoms:
        if g.is_empty or g.area < 1e-6:
            continue
        outer = Part.Face(Part.makePolygon([V(x, y, z0) for x, y in list(g.exterior.coords)]))
        for hole in g.interiors:
            hf = Part.Face(Part.makePolygon([V(x, y, z0) for x, y in list(hole.coords)]))
            outer = outer.cut(hf)
        solids.append(outer.extrude(V(0, 0, z1 - z0)))
    return fuse(solids)


def hull2d(poly_lo, z0, poly_hi, z1):
    """Hull between two convex shapely polygons at two heights (chamfers, frusta)."""
    lo = list(poly_lo.exterior.coords)[:-1]
    hi = list(poly_hi.exterior.coords)[:-1]
    return hull([(x, y, z0) for x, y in lo] + [(x, y, z1) for x, y in hi])


def cone_cut(origin, direction, r0, depth, r1=0.3):
    """A 45°-ish conical pocket (printable roof). origin = outside the surface."""
    d = V(*direction)
    d.normalize()
    return Part.makeCone(r0, r1, depth, V(*origin), d)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def place(shape, x, y, z=0.0, heading_deg=0.0):
    """Rotate about Z (local +Y front → world direction heading), then move."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), heading_deg - 90.0)
    s.translate(V(x, y, z))
    return s


def key_polygon(n, R, jitter=None, lug_w=3.6, lug_out=0.9):
    """The seat key: an n-gon whose flat edge faces +Y plus a lug on that edge (unique orientation)."""
    pts = [(x, y) for x, y, _ in ngon(n, R, jitter=jitter)]
    pg = Polygon(pts)
    ap = min(abs(y) for x, y in pts if y > 0) if jitter else R * math.cos(math.pi / n)
    top = max(y for x, y in pts)
    lug = sbox(-lug_w / 2, top - 1.0, lug_w / 2, top + lug_out)
    return unary_union([pg, lug]).buffer(0)


def round_poly(r, n=28):
    return Polygon([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)])
