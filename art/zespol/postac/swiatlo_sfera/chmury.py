"""Every outfit as a cloud of points on its surface (game frame), at rest and in the run poses of the lantern's views.py:
python -I chmury.py RENDER.py VIEWS.py OUT_DIR OUTFIT.glb ...   (for odstepy.py)"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

T, V, OUT = sys.argv[1:4]
R={"__file__":T,"__name__":"r"}
s=open(T).read()
exec(compile(s[:s.rindex("\ndef main()")],T,"exec"),R)
vs=open(V).read()
a=vs.index("RUN_POSES = {")
b=vs.index("def hangs(")
G=dict(math=math,bpy=bpy,Matrix=Matrix)
exec(vs[a:b],G)
P=G["RUN_POSES"]
for p in sys.argv[4:]:
    n=os.path.basename(p)[:-4]
    R["fb"].clear(); R["character"](p, not any(k in n for k in ("lord",)))
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
    out={}
    for i,(name,pose) in enumerate(P.items()):
        for st in ((0,) if not pose else (0,30)):
            G["set_pose"](arm,pose,st)
            dg=bpy.context.evaluated_depsgraph_get(); pts=[]
            for o in bpy.data.objects:
                if o.type!="MESH" or o.hide_render: continue
                me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
                v=np.array([x.co[:] for x in me.vertices]).reshape(-1,3); M=np.array(o.matrix_world)
                v=v@M[:3,:3].T+M[:3,3]
                t=np.array([x.vertices[:] for x in me.loop_triangles]).reshape(-1,3)
                pts.append(v)
                if len(t):
                    A,B,C=v[t[:,0]],v[t[:,1]],v[t[:,2]]
                    L=np.maximum(np.linalg.norm(A-B,axis=1),np.maximum(np.linalg.norm(A-C,axis=1),np.linalg.norm(B-C,axis=1)))
                    for lo,k in ((.06,3),(.15,6),(.4,14)):
                        hi={.06:.15,.15:.4,.4:99}[lo]; m=(L>lo)&(L<=hi)
                        for x in range(k+1):
                            for y in range(k+1-x):
                                pts.append((A[m]*x+B[m]*y+C[m]*(k-x-y))/k)
            q=np.concatenate(pts); q=q[q[:,2]>.6]
            q=np.unique(np.round(q/.02).astype(np.int32),axis=0)*.02
            # Blender -> game
            out[f"{i}_{st}"]=np.stack([-q[:,0],q[:,2]-1,q[:,1]],1).astype(np.float32)
    np.savez(f"{OUT}/{n}.npz",**out); print(n,{k:len(v) for k,v in out.items()},flush=True)
