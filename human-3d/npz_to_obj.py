"""MakeHuman's packaged meshes are .npz; MPFB wants the .obj each .mhclo names. Convert them."""
import sys, pathlib, re, numpy as np
for clo in pathlib.Path(sys.argv[1]).rglob("*.mhclo"):
    m = re.search(r"^obj_file\s+(\S+)", clo.read_text(errors="ignore"), re.M)
    if not m: continue
    obj = clo.parent / m[1]; npz = obj.with_suffix(".npz")
    if obj.exists() or not npz.exists(): continue
    z = np.load(npz)
    with open(obj, "w") as f:
        for c in z["coord"]: f.write("v %.6f %.6f %.6f\n" % tuple(c))
        for t in z["texco"]: f.write("vt %.6f %.6f\n" % tuple(t))
        for v, t in zip(z["fvert"], z["fuvs"]):
            n = 3 if v[3] == v[0] else 4
            f.write("f " + " ".join(f"{a+1}/{b+1}" for a, b in list(zip(v, t))[:n]) + "\n")
