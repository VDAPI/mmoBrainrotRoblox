
import bpy, bmesh, math
from mathutils import Vector, Matrix
PARTS={
"Head":((1.2,1.2,1.2),(0,1.85,0)),"UpperTorso":((2,1.6,1),(0,0.45,0)),"LowerTorso":((2,0.4,1),(0,-0.55,0)),
"LeftUpperArm":((1,1.17,1),(-1.5,0.66,0)),"RightUpperArm":((1,1.17,1),(1.5,0.66,0)),
"LeftLowerArm":((1,1.05,1),(-1.5,-0.45,0)),"RightLowerArm":((1,1.05,1),(1.5,-0.45,0)),
"LeftHand":((1,0.3,1),(-1.5,-1.12,0)),"RightHand":((1,0.3,1),(1.5,-1.12,0)),
"LeftUpperLeg":((1,1.2,1),(-0.5,-1.35,0)),"RightUpperLeg":((1,1.2,1),(0.5,-1.35,0)),
"LeftLowerLeg":((1,1.2,1),(-0.5,-2.55,0)),"RightLowerLeg":((1,1.2,1),(0.5,-2.55,0)),
"LeftFoot":((1,0.3,1),(-0.5,-3.3,0)),"RightFoot":((1,0.3,1),(0.5,-3.3,0))}
def rb(x,y,z): return Vector((x,-z,y))   # roblox (x right,y up,z back) -> blender
MATS={
 "cloth":((0.64,0.23,0.16),"Fabric",0.0,0.8),"cloth2":((0.36,0.38,0.42),"Fabric",0.0,0.85),"cloth3":((0.23,0.25,0.28),"Fabric",0.0,0.85),  # role -> preview colour, roblox material
 "metal":((0.62,0.66,0.71),"Metal",0.9,0.35),"steel":((0.75,0.78,0.82),"Metal",0.95,0.25),
 "dark":((0.22,0.23,0.26),"Metal",0.85,0.4),"gold":((0.85,0.65,0.25),"Metal",1.0,0.3),
 "leather":((0.36,0.22,0.12),"Leather",0.0,0.7),"darkleather":((0.2,0.13,0.08),"Leather",0.0,0.7),
 "cloth":((0.55,0.1,0.08),"Fabric",0.0,0.9),"cloth2":((0.2,0.2,0.3),"Fabric",0.0,0.9),
 "fur":((0.45,0.38,0.3),"Fabric",0.0,1.0),"wood":((0.4,0.26,0.14),"Wood",0.0,0.8),"gem":((0.3,0.55,1.0),"Glass",0.0,0.1)}
def mat(role):
    n="R_"+role; m=bpy.data.materials.get(n)
    if not m:
        c,_,me,ro=MATS[role]; m=bpy.data.materials.new(n); m.use_nodes=True
        b=m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value=(*c,1)
        b.inputs["Metallic"].default_value=me; b.inputs["Roughness"].default_value=ro
        m.diffuse_color=(*c,1)
    return m
def coll(name):
    c=bpy.data.collections.get(name)
    if not c:
        c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def new_obj(name, bm, collname):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name, me); coll(collname).objects.link(o); return o
def finish(o, role, attach, thick=0.05, bevel=0.02, sub=1, smooth=True, solid_offset=1.0):
    o.data.materials.clear(); o.data.materials.append(mat(role))
    o["attach"]=attach; o["role"]=role; o["rbmat"]=MATS[role][1]
    if thick:
        m=o.modifiers.new("solid","SOLIDIFY"); m.thickness=thick; m.offset=solid_offset; m.use_even_offset=True
    if bevel:
        m=o.modifiers.new("bev","BEVEL"); m.width=bevel; m.segments=2; m.limit_method='ANGLE'
    if sub:
        m=o.modifiers.new("sub","SUBSURF"); m.levels=sub; m.render_levels=sub
    if smooth:
        for p in o.data.polygons: p.use_smooth=True
    return o
def superring(a,b,n,cnt,a0=0.0,a1=2*math.pi,closed=True):
    pts=[]
    for i in range(cnt):
        t=a0+(a1-a0)*i/(cnt if closed else cnt-1)
        c,s=math.cos(t),math.sin(t)
        x=a*math.copysign(abs(c)**(2/n),c); z=b*math.copysign(abs(s)**(2/n),s)
        pts.append((x,z,t))
    return pts
def tube(name, coll_, cx, cz, ys, a_of, b_of, n=4.0, cnt=48, deform=None, a0=0.0, a1=2*math.pi, closed=True, cap=False):
    """rings at roblox heights ys; a_of(y), b_of(y) half sizes; deform(x,y,z,t)->(x,y,z) in roblox space"""
    bm=bmesh.new(); rings=[]
    for y in ys:
        ring=[]
        for (x,z,t) in superring(a_of(y),b_of(y),n,cnt,a0,a1,closed):
            X,Y,Z=cx+x,y,cz+z
            if deform: X,Y,Z=deform(X,Y,Z,t,y)
            ring.append(bm.verts.new(rb(X,Y,Z)))
        rings.append(ring)
    m=len(rings[0])
    for r in range(len(rings)-1):
        for i in range(m if closed else m-1):
            j=(i+1)%m
            bm.faces.new((rings[r][i],rings[r][j],rings[r+1][j],rings[r+1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name,bm,coll_)
def mirror_x(o, newname, attach):
    c=o.copy(); c.data=o.data.copy(); c.name=newname
    for v in c.data.vertices: v.co.x=-v.co.x
    c.data.flip_normals()
    for cl in o.users_collection: cl.objects.link(c)
    c["attach"]=attach
    return c

def export(C, kit):
    import os, json
    for n in ("__ref","__up","__fwd"):
        o=bpy.data.objects.get(f"{C}{n}")
        if o: bpy.data.objects.remove(o,do_unlink=True)
    for n,pos,sz in (("__ref",(0,0,0),1.0),("__up",(0,2,0),0.25),("__fwd",(0,0,-2),0.25)):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=sz,matrix=Matrix.Translation(rb(*pos)))
        o=new_obj(f"{C}{n}",bm,C); o.data.materials.append(mat("dark"))
    for o in coll(C).objects:
        if o.data.users==1: o.data.name=o.name
        else:
            o.data=o.data.copy(); o.data.name=o.name
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll(C).objects: o.select_set(True)
    d=r"D:\Users\vdapi\Downloads\do_wgrania\stroje"; os.makedirs(d,exist_ok=True)
    p=os.path.join(d,kit+".glb")
    import io, contextlib, logging
    logging.disable(logging.CRITICAL)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
      bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_materials='EXPORT')
    logging.disable(logging.NOTSET)
    pieces={o.name:{"attach":o["attach"],"role":o["role"]} for o in coll(C).objects if "attach" in o}
    return p, os.path.getsize(p), pieces

_export_raw=export
def export(C,kit):
    import os,json
    r=_export_raw(C,kit)
    d=r"D:\Dev\mmoBrainrotRoblox\.git\kitjson"; os.makedirs(d,exist_ok=True)
    open(os.path.join(d,kit+".json"),"w").write(json.dumps(r[2],separators=(",",":")))
    return r
