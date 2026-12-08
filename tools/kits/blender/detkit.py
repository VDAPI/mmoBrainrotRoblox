from mathutils import Euler, Vector, Matrix
import mathutils

# detail helpers on top of rbkit (roblox coords via rb). Every detail object carries o["grp"]; join_groups() merges a group
# (per side) into one mesh named <grp> (+_R/_L) so a kit keeps its part count low while showing many small elements.
DCOUNT={"n":0}
def _nm(grp, side=""):
    DCOUNT["n"]+=1; return f"{grp}__d{DCOUNT['n']}{side}"
def _put(o, grp, role, attach, side, bevel=0.0, sub=0, thick=0):
    F(o, role, attach, thick=thick, bevel=bevel, sub=sub)
    if o.name in LIST: LIST.remove(o.name)
    o["grp"]=grp; o["side"]=side
    return o
def d_stud(grp, C, pos, r, role, attach, side="", seg=10, squash=1.0, axis=None):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=max(4,seg//2),radius=r)
    M=Matrix.Translation(rb(*pos))
    if axis: M=M@Vector((0,0,1)).rotation_difference(Vector(rb(*axis)).normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm,matrix=M@Matrix.Diagonal((1,1,squash,1)),verts=bm.verts)
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side)
def d_disc(grp, C, pos, r, depth, normal, role, attach, side="", seg=16, r2=None):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=depth)
    q=Vector((0,0,1)).rotation_difference(Vector(rb(*normal)).normalized())
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb(*pos))@q.to_matrix().to_4x4(),verts=bm.verts)
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side,bevel=0.005)
def d_star(grp, C, pos, r, normal, role, attach, side="", points=8, inner=0.45, depth=0.03):
    bm=bmesh.new(); top=[]; bot=[]
    for k in range(points*2):
        a=math.pi*k/points; rr=r if k%2==0 else r*inner
        top.append(Vector((rr*math.cos(a),rr*math.sin(a),depth/2))); 
    vt=[bm.verts.new(p) for p in top]; vb=[bm.verts.new((p.x,p.y,-depth/2)) for p in top]
    ct=bm.verts.new((0,0,depth)); cb=bm.verts.new((0,0,-depth/2))
    n=len(vt)
    for k in range(n):
        j=(k+1)%n; bm.faces.new((vt[k],vt[j],ct)); bm.faces.new((vb[j],vb[k],cb)); bm.faces.new((vt[j],vt[k],vb[k],vb[j]))
    q=Vector((0,0,1)).rotation_difference(Vector(rb(*normal)).normalized())
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb(*pos))@q.to_matrix().to_4x4(),verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side)
def d_tube(grp, C, pts, r, role, attach, side="", cnt=8):
    """rope/cord along roblox points pts, radius r (or per-point 4th value)"""
    bm=bmesh.new(); rings=[]
    P=[Vector(p[:3]) for p in pts]
    for i,p in enumerate(pts):
        a=P[max(0,i-1)]; b=P[min(len(P)-1,i+1)]; t=(b-a).normalized()
        up=Vector((0,1,0)) if abs(t.y)<0.9 else Vector((1,0,0))
        u=t.cross(up).normalized(); v=t.cross(u).normalized(); rr=p[3] if len(p)>3 else r
        rings.append([bm.verts.new(rb(*(P[i]+u*math.cos(2*math.pi*k/cnt)*rr+v*math.sin(2*math.pi*k/cnt)*rr))) for k in range(cnt)])
    for q in range(len(rings)-1):
        for k in range(cnt):
            j=(k+1)%cnt; bm.faces.new((rings[q][k],rings[q][j],rings[q+1][j],rings[q+1][k]))
    for ring,end in ((rings[0],P[0]),(rings[-1],P[-1])):
        c=bm.verts.new(rb(*end))
        for k in range(cnt): bm.faces.new((ring[k],ring[(k+1)%cnt],c))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side)
def d_box(grp, C, pos, size, role, attach, side="", rot=(0,0,0), bevel=0.01):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    R=Euler((math.radians(rot[0]),math.radians(-rot[2]),math.radians(rot[1]))).to_matrix().to_4x4()
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb(*pos))@R@Matrix.Diagonal((size[0],size[2],size[1],1)),verts=bm.verts)
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side,bevel=bevel)
def d_ring(grp, C, cx, cz, y, a, b, n, h, role, attach, side="", cnt=48, thick=0.02, deform=None):
    o=tube(_nm(grp,side),C,cx,cz,[y-h/2,y+h/2],lambda yy:a,lambda yy:b,n=n,cnt=cnt,deform=deform)
    return _put(o,grp,role,attach,side,thick=thick)
def d_tassel(grp, C, top, length, role, attach, side="", r=0.05):
    x,y,z=top
    d_stud(grp,C,(x,y,z),r*1.2,role,attach,side)
    for k in range(7):
        a=2*math.pi*k/7
        d_tube(grp,C,[(x+r*0.6*math.cos(a),y-0.02,z+r*0.6*math.sin(a),0.012),(x+r*0.9*math.cos(a),y-length,z+r*0.9*math.sin(a),0.01)],0.01,role,attach,side,cnt=5)
def on_ring(cx,cz,a,b,n,t):
    c,s=math.cos(t),math.sin(t)
    return cx+a*math.copysign(abs(c)**(2/n),c), cz+b*math.copysign(abs(s)**(2/n),s)
def mirror_details(C):
    for o in list(coll(C).objects):
        if o.get("grp") and o.get("side")=="_R":
            c=o.copy(); c.data=o.data.copy()
            for v in c.data.vertices: v.co.x=-v.co.x
            c.data.flip_normals(); coll(C).objects.link(c)
            c.name=o.name[:-2]+"_L"; c["side"]="_L"; c["attach"]=o["attach"].replace("Right","Left")
def join_groups(C):
    groups={}
    for o in coll(C).objects:
        g=o.get("grp")
        if g: groups.setdefault((g,o.get("side",""),o["attach"],o["role"]),[]).append(o)
    out=[]
    for (g,side,att,role),objs in groups.items():
        for o in objs:
            for m in list(o.modifiers):
                bpy.context.view_layer.objects.active=o
                try: bpy.ops.object.modifier_apply({"object":o},modifier=m.name)
                except Exception:
                    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active=objs[0]
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
            bpy.ops.object.join()
        j=objs[0]; roles=len({k[3] for k in groups if k[0]==g and k[1]==side})
        name=f"{g}{side}" if roles==1 else f"{g}_{role}{side}"
        j.name=name; j["attach"]=att; j["role"]=role
        for k in ("grp","side"):
            if k in j.keys(): del j[k]
        out.append(j.name)
    return out
