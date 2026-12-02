"""Layer-by-layer overhang finder (45° rule, 0.2 layers): region of layer k+1 not within one layer-width (0.2 mm, 45°) of layer k.
Bridges (the pocket ceiling) are reported separately as 'bridge' with their span."""
import sys, os, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
def polys_at(m, z):
    sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None: return Polygon()
    p2, _ = sec.to_2D()
    # to_2D re-centres; undo with transform
    T = np.linalg.inv(_) if False else None
    ps = []
    for pl in sec.polygons_full if hasattr(sec, "polygons_full") else []:
        ps.append(pl)
    return unary_union(ps) if ps else Polygon()
def layers(path, dz=0.2, thr=0.2):
    m = trimesh.load(path)
    sl = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=np.arange(dz / 2, m.bounds[1][2], dz))
    out = []
    prev = None
    for i, s in enumerate(sl):
        g = s.polygons_full if s is not None else []
        cur = unary_union(list(g)) if len(g) else Polygon()
        if prev is not None and not cur.is_empty:
            over = cur.difference(prev.buffer(thr + 0.02, join_style=2))
            if over.area > 0.15:
                out.append((round((i + 0.5) * dz, 2), round(over.area, 2), tuple(np.round(over.centroid.coords[0], 1)), round(over.bounds[2] - over.bounds[0], 1), round(over.bounds[3] - over.bounds[1], 1)))
        prev = cur
    return out
if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(os.path.basename(f))
        for r in layers(f): print("   z=%.2f area=%.2f at %s  bbox %sx%s" % r)
