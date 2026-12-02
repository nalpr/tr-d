import sys, glob, os, numpy as np, trimesh
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
thr = float(sys.argv[1]) if len(sys.argv) > 1 else 0.7071
for f in sorted(glob.glob(f"{ROOT}/out/stl/*.stl")):
    m = trimesh.load(f)
    n = m.face_normals
    c = m.triangles_center
    sel = (n[:, 2] < -thr - 1e-3) & (c[:, 2] > 0.05)
    a = m.area_faces[sel].sum()
    if a > 0.05:
        pts = c[sel]
        print(f"{os.path.basename(f):34s} overhang area {a:7.2f} mm2  z {pts[:,2].min():.1f}-{pts[:,2].max():.1f}  at xy {pts[:,:2].mean(0).round(1).tolist()}")
