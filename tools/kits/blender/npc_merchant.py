
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="NpcMerchant"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
for k in ("Warrior","Mage","Cleric"):
    if k in bpy.data.collections: bpy.data.collections[k].hide_viewport=True; bpy.data.collections[k].hide_render=True
def lerp(a,b,t): return a+(b-a)*t
def sm(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def rng(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
MATS.update({"cloth2":((0.29,0.35,0.2),"Fabric",0.0,0.85),"cloth3":((0.24,0.29,0.17),"Fabric",0.0,0.85),"cloth":((0.31,0.64,0.35),"Fabric",0.0,0.7)})
for k in ("cloth","cloth2","cloth3"):
    m=bpy.data.materials.get(k)
    if m: bpy.data.materials.remove(m)
LIST=[]
def F(o,role,attach,**k):
    finish(o,role,attach,**k); LIST.append(o.name); return o
def strip(name,path,width,role,attach,thick=0.03,sub=1):
    bm=bmesh.new(); g=[]
    for (x,y,z) in path: g.append([bm.verts.new(rb(x+dx,y,z)) for dx in (-width/2,width/2)])
    for j in range(len(g)-1): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=sub)
def box(name,c,size,role,attach,bevel=0.04,rot=None,sub=1):
    bm=bmesh.new(); M=Matrix.Translation(rb(*c))
    if rot: M=M@rot
    bmesh.ops.create_cube(bm,size=1,matrix=M@Matrix.Diagonal((size[0],size[2],size[1],1)).to_4x4())
    return F(new_obj(name,bm,C),role,attach,thick=0,bevel=bevel,sub=sub)
def cyl(name,c,r,depth,role,attach,axis='X',seg=16,r2=None,rot=None):
    bm=bmesh.new(); R={'X':Matrix.Rotation(math.radians(90),4,'X'),'Y':Matrix.Rotation(math.radians(90),4,'Y'),'Z':Matrix.Identity(4)}[axis]
    M=Matrix.Translation(rb(*c))@(rot or Matrix.Identity(4))@R
    bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=depth,matrix=M)
    return F(new_obj(name,bm,C),role,attach,thick=0,bevel=0.01,sub=0)
# tunic (green) torso
ys=rng(-0.34,1.2,12)+[1.26,1.31,1.34]
A=lambda y: 1.08 if y<=1.2 else lerp(1.08,0.52,sm((y-1.2)/0.14))
B=lambda y: 0.6 if y<=1.2 else lerp(0.6,0.36,sm((y-1.2)/0.14))
F(tube("nm_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"cloth2","UpperTorso",thick=0.035,bevel=0,sub=1)
# leather jerkin over it, front laced, slightly shorter, with tails onto hips
ys=rng(-0.3,1.12,10)
F(tube("nm_jerkin",C,0,0,ys,lambda y:1.14,lambda y:0.66,n=5.0,cnt=48,a0=-math.pi/2+0.1,a1=3*math.pi/2-0.1,closed=False),"leather","UpperTorso",thick=0.05,bevel=0,sub=1)
# lacing on the jerkin front opening
for i,y in enumerate(rng(-0.15,0.95,6)):
    strip(f"nm_lace{i+1}",[(-0.13,y,-0.7),(0.13,y-0.08,-0.7)],0.04,"darkleather","UpperTorso",thick=0.03,sub=0)
# jerkin skirt panels on LowerTorso (front, back, sides) - split skirt
for nm,ang in (("f",0),("b",math.pi)):
    zs=-1 if nm=="f" else 1
    bm=bmesh.new(); g=[]
    for j in range(6):
        v=j/5; y=lerp(-0.3,-1.25,v); w=lerp(0.95,1.05,v)
        g.append([bm.verts.new(rb(x,y,zs*(0.7+0.12*v)*(1-0.15*(x/w)**4))) for x in rng(-w,w,9)])
    for j in range(5):
        for i in range(8):
            if nm=="f" and i==3 or i==4 and nm=="f": continue
            bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    F(new_obj("nm_skirt_"+nm,bm,C),"leather","LowerTorso",thick=0.045,bevel=0,sub=1)
# belt with buckle, pouches, knife
F(tube("nm_belt",C,0,0,rng(-0.62,-0.42,3),lambda y:1.17,lambda y:0.72,n=5.0,cnt=48),"darkleather","LowerTorso",thick=0.03,bevel=0,sub=1)
box("nm_buckle",(0,-0.52,-0.76),(0.26,0.24,0.06),"gold","LowerTorso",bevel=0.02)
box("nm_pouch1",(-0.7,-0.75,-0.78),(0.36,0.38,0.2),"leather","LowerTorso",bevel=0.06)
box("nm_pouch1_flap",(-0.7,-0.6,-0.89),(0.38,0.14,0.04),"darkleather","LowerTorso",bevel=0.02)
box("nm_pouch2",(-1.18,-0.75,-0.25),(0.2,0.34,0.32),"leather","LowerTorso",bevel=0.06)
box("nm_sheath",(1.18,-0.95,-0.1),(0.12,0.75,0.2),"darkleather","LowerTorso",bevel=0.04,rot=Matrix.Rotation(math.radians(-12),4,'Y'))
box("nm_knife",(1.18,-0.45,-0.1),(0.1,0.32,0.1),"wood","LowerTorso",bevel=0.03)
# hooded capelet: short cape over shoulders, hood down at back
F(tube("nm_capelet",C,0,0,rng(0.5,1.38,7),lambda y:lerp(1.24,0.64,sm((y-0.5)/0.88)**0.7),lambda y:lerp(0.8,0.44,sm((y-0.5)/0.88)**0.7),n=4.5,cnt=56,
   deform=lambda x,y,z,t,yy:(x,y-0.12*(0.5+0.5*math.cos(t*6))*sm((0.9-y)/0.35),z)),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(1.55,0.25,v); w=lerp(0.72,0.12,sm(v))
    g.append([bm.verts.new(rb(x,y,0.88+0.22*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(8):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nm_hood_back",bm,C),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
cyl("nm_cloak_pin",(-0.55,1.15,-0.78),0.11,0.05,"metal","UpperTorso",axis='X')
# quiver diagonal on back with arrows
rot=Matrix.Rotation(math.radians(-25),4,'Y')  # roblox z-axis tilt -> blender Y axis
Q=(0.15,0.35,0.95)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.24,radius2=0.27,depth=1.9,
    matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Identity(4))
F(new_obj("nm_quiver",bm,C),"leather","UpperTorso",thick=0,bevel=0.02,sub=1)
for k,dy in enumerate((-0.6,0.55)):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.28,radius2=0.28,depth=0.09,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((0,0,dy)))
    F(new_obj(f"nm_quiver_band{k+1}",bm,C),"darkleather","UpperTorso",thick=0,bevel=0.01,sub=0)
strip("nm_quiver_strap",[(-0.75,1.2,-0.66),(-0.2,0.7,-0.69),(0.45,0.0,-0.68),(0.85,-0.3,-0.6)],0.16,"darkleather","UpperTorso",thick=0.03)
for k,(ox,oz) in enumerate(((-0.08,-0.06),(0.06,0.05),(0.1,-0.08),(-0.06,0.08),(0.0,0.0))):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=0.025,radius2=0.025,depth=0.5,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.15)))
    F(new_obj(f"nm_arrow{k+1}",bm,C),"wood","UpperTorso",thick=0,bevel=0,sub=0)
    bm=bmesh.new()
    for a in (0,2.1,4.2):
        base=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.2))
        p1=base@Vector((0,0,0)); p2=base@Vector((0.11*math.cos(a),0.11*math.sin(a),0.05)); p3=base@Vector((0.09*math.cos(a),0.09*math.sin(a),0.28)); p4=base@Vector((0,0,0.32))
        bm.faces.new((bm.verts.new(p1),bm.verts.new(p2),bm.verts.new(p3),bm.verts.new(p4)))
    F(new_obj(f"nm_fletch{k+1}",bm,C),"cloth","UpperTorso",thick=0.01,bevel=0,sub=0)
# arms: sleeve on upper arm, leather bracer with straps on lower arm, shoulder guard on right only? both
F(tube("nm_upsleeve_R",C,1.5,0,rng(0.1,1.0,5),lambda y:0.59,lambda y:0.59,n=6.0,cnt=32),"cloth2","RightUpperArm",thick=0.03,bevel=0,sub=1)
F(tube("nm_sleeve_R",C,1.5,0,rng(-0.4,0.12,4),lambda y:0.585,lambda y:0.585,n=6.0,cnt=32),"cloth2","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("nm_bracer_R",C,1.5,0,rng(-0.98,-0.3,5),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),n=4.5,cnt=32),"leather","RightLowerArm",thick=0.05,bevel=0,sub=1)
for k,y in enumerate((-0.82,-0.5)):
    F(tube(f"nm_bstrap{k+1}_R",C,1.5,0,[y-0.05,y+0.05],lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,n=4.5,cnt=32),"darkleather","RightLowerArm",thick=0.02,bevel=0,sub=0)
yc=1.0; h=0.3
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("nm_spaul_R",C,1.55,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=3.5,cnt=32),"leather","RightUpperArm",thick=0.05,bevel=0,sub=1)
# legs: trouser fit tubes, tall boots with cuff, knee wraps
F(tube("nm_trouser_R",C,0.5,0,rng(-1.98,-0.72,6),lambda y:0.56,lambda y:0.56,n=6.0,cnt=28),"cloth3","RightUpperLeg",thick=0.03,bevel=0,sub=1)
F(tube("nm_boot_R",C,0.5,0,rng(-3.12,-2.0,6),lambda y:lerp(0.56,0.6,sm((y+3.12)/1.1)),lambda y:lerp(0.57,0.61,sm((y+3.12)/1.1)),n=4.0,cnt=32),"darkleather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("nm_bootcuff_R",C,0.5,0,rng(-2.18,-1.9,3),lambda y:0.66,lambda y:0.67,n=4.0,cnt=32,deform=lambda x,y,z,t,yy:(x,y+0.08*(z<0)*max(0,-math.sin(t)),z)),"leather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("nm_bootfoot_R",C,0.5,-0.1,rng(-3.47,-3.13,4),lambda y:0.56,lambda y:lerp(0.68,0.58,sm((y+3.47)/0.34)),n=3.0,cnt=28),"darkleather","RightFoot",thick=0.04,bevel=0,sub=1)
F(tube("nm_sole_R",C,0.5,-0.1,[-3.5,-3.44],lambda y:0.58,lambda y:0.7,n=3.0,cnt=28),"dark","RightFoot",thick=0.03,bevel=0,sub=0)
for k,y in enumerate((-2.7,)):
    F(tube(f"nm_wrap{k+1}_R",C,0.5,0,[y-0.05,y+0.05],lambda yy:0.635,lambda yy:0.645,n=4.0,cnt=32),"leather","RightLowerLeg",thick=0.02,bevel=0,sub=0)

# ---------------- details ----------------
# stitching on jerkin edges (small dashes) and studs on the shoulders of the jerkin
for k in range(14):
    y=lerp(-0.25,1.05,k/13)
    for sx in (-0.2,0.2):
        d_box("nm_stitch",C,(sx,y,-0.715),(0.018,0.05,0.012),"cloth","UpperTorso",bevel=0)
for k in range(9):
    tt=math.pi+math.pi*k/8; x,z=on_ring(0,0,1.15,0.67,5.0,tt)
    d_stud("nm_jstuds",C,(x,1.05,z),0.03,"metal","UpperTorso",squash=0.6,axis=(x,0,z))
# belt: more buckles, rings, a horn hanging at the hip
for k in range(12):
    tt=2*math.pi*k/12; x,z=on_ring(0,0,1.18,0.73,5.0,tt)
    d_stud("nm_beltstuds",C,(x,-0.52,z),0.028,"metal","LowerTorso",squash=0.6,axis=(x,0,z))
d_disc("nm_beltring",C,(0.75,-0.62,-0.77),0.07,0.03,(0,0,-1),"metal","LowerTorso",seg=12)
# hunting horn on cord
hp=[(0.95,-0.85,0.45,0.04),(0.98,-0.95,0.6,0.06),(1.0,-1.0,0.78,0.08),(0.98,-0.95,0.95,0.1),(0.93,-0.85,1.05,0.12)]
d_tube("nm_horn",C,hp,0.06,"fur","LowerTorso",cnt=10)
d_disc("nm_horncap",C,(0.92,-0.83,1.08),0.125,0.04,(-0.3,0.4,1),"metal","LowerTorso",seg=14)
d_disc("nm_horncap",C,(0.95,-0.85,0.44),0.045,0.04,(0,0.3,-1),"metal","LowerTorso",seg=10)
d_tube("nm_horncord",C,[(0.95,-0.85,0.45),(1.05,-0.6,0.5),(1.1,-0.5,0.7),(0.95,-0.85,1.0)],0.014,"darkleather","LowerTorso",cnt=5)
# pouch details: buckles + stitched flap edge
for x in (-0.7,):
    d_box("nm_pouchbuckle",C,(x,-0.66,-0.915),(0.08,0.07,0.015),"metal","LowerTorso",bevel=0)
d_box("nm_pouchbuckle",C,(-1.29,-0.68,-0.25),(0.015,0.07,0.08),"metal","LowerTorso",bevel=0)
# knife: crossguard + pommel
d_box("nm_knifeguard",C,(1.18,-0.62,-0.1),(0.18,0.03,0.05),"metal","LowerTorso",bevel=0.005)
d_stud("nm_knifeguard",C,(1.18,-0.27,-0.1),0.05,"metal","LowerTorso")
# quiver: tooled stripes and a buckle on the strap
import mathutils
Qv=mathutils.Vector((0.15,0.35,0.95)); ax=mathutils.Vector((math.sin(math.radians(25)),math.cos(math.radians(25)),0))
for k,dy in enumerate((-0.3,0.0,0.3)):
    p=Qv+ax*dy
    d_disc("nm_quiverstrip",C,(p.x,p.y,p.z),0.265,0.03,(ax.x,ax.y,ax.z),"cloth","UpperTorso",seg=20)
d_box("nm_strapbuckle",C,(-0.2,0.7,-0.71),(0.13,0.13,0.02),"metal","UpperTorso",bevel=0.0,rot=(0,0,-40))
# bracer lacing
for k in range(5):
    y=-0.9+0.13*k
    d_tube("nm_bracelace",C,[(1.38,y,-0.62),(1.5,y+0.05,-0.67),(1.62,y,-0.62)],0.012,"darkleather","RightLowerArm","_R",cnt=5)
# boot buckles + toe cap
for y in (-2.45,-2.85):
    d_box("nm_bootbuckle",C,(0.5,y,-0.66),(0.12,0.08,0.02),"metal","RightLowerLeg","_R",bevel=0)
d_stud("nm_toecap",C,(0.5,-3.3,-0.78),0.16,"darkleather","RightFoot","_R",squash=0.55,axis=(0,1,-0.3))
# feathers tucked into the hood back
for k,(dx,ang) in enumerate(((-0.12,10),(0.0,0),(0.12,-10))):
    base=(0.45+dx,1.3,0.95); tip=(0.62+dx*1.4,1.85,1.05)
    d_tube("nm_feathers",C,[base+(0.012,),tip+(0.006,)],0.01,"wood","UpperTorso",cnt=4)
    bm=bmesh.new(); vs=[]
    for j in range(7):
        v=j/6; px=lerp(base[0],tip[0],0.25+0.75*v); py=lerp(base[1],tip[1],0.25+0.75*v); pz=lerp(base[2],tip[2],0.25+0.75*v)
        w=0.06*math.sin(math.pi*min(1,v*1.1))
        vs.append((bm.verts.new(rb(px-w,py,pz)),bm.verts.new(rb(px+w,py,pz))))
    for j in range(6): bm.faces.new((vs[j][0],vs[j][1],vs[j+1][1],vs[j+1][0]))
    o=new_obj(_nm("nm_feathers"),bm,C); _put(o,"nm_feathers","cloth","UpperTorso","",thick=0.01)

# ---- merchant: long open coat with fur collar, sash, purses, ledger, wide hat with a feather ----
DROP=("nm_capelet","nm_hood_back","nm_cloak_pin","nm_feathers","nm_quiver","nm_arrow","nm_fletch","nm_strapbuckle","nm_horn","nm_knife","nm_sheath","nm_skirt_","nm_bstrap","nm_bracelace","nm_spaul")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
def strip2(name,path,width,role,attach,thick=0.03):
    bm=bmesh.new(); g=[]
    for (x,y,z) in path: g.append([bm.verts.new(rb(x+dx,y,z)) for dx in (-width/2,width/2)])
    for j in range(len(g)-1): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=1)
# coat body (open front) and long tails
F(tube("nm_coat",C,0,0,rng(-0.34,1.28,8),lambda y:1.22,lambda y:0.77,n=5.0,cnt=56,a0=-math.pi/2+0.26,a1=3*math.pi/2-0.26,closed=False),"cloth3","UpperTorso",thick=0.045,bevel=0,sub=1)
for nm,cx,zs in (("fR",0.58,-1),("fL",-0.58,-1),("b",0.0,1)):
    bm=bmesh.new(); g=[]
    W0,W1=(0.5,0.6) if nm!="b" else (1.1,1.25)
    for j in range(8):
        v=j/7; y=lerp(-0.34,-2.35,v); w=lerp(W0,W1,v)
        g.append([bm.verts.new(rb(cx+x,y,zs*(0.82+0.22*v)+0.04*math.sin(x*8)*v)) for x in rng(-w,w,9 if nm=="b" else 6)])
    cols=len(g[0])
    for j in range(7):
        for i in range(cols-1): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    F(new_obj("nm_tail_"+nm,bm,C),"cloth3","LowerTorso",thick=0.04,bevel=0,sub=1)
    d_tube("nm_tail_"+nm+"_det",C,[(cx+x,-2.35,zs*1.06+0.04*math.sin(x*8)) for x in rng(-W1,W1,7)],0.03,"cloth","LowerTorso",cnt=6)
# coat cuffs over the bracers, coat sleeves on upper arm
F(tube("nm_csleeve_R",C,1.5,0,rng(-0.05,1.05,6),lambda y:0.63,lambda y:0.63,n=5.0,cnt=32),"cloth3","RightUpperArm",thick=0.035,bevel=0,sub=1)
F(tube("nm_ccuff_R",C,1.5,0,rng(-1.0,-0.6,3),lambda y:0.7,lambda y:0.7,n=4.0,cnt=32),"cloth","RightLowerArm",thick=0.035,bevel=0,sub=1)
for k in range(3): d_stud("nm_cuffbuttons",C,(1.5+0.7,-0.68-0.12*k,0.0),0.035,"gold","RightLowerArm","_R",squash=0.6,axis=(1,0,0))
yc=1.0; h=0.36
F(tube("nm_cshoulder_R",C,1.52,0,[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)],lambda y:0.69*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.67*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=4.0,cnt=32),"cloth3","RightUpperArm",thick=0.04,bevel=0,sub=1)
d_ring("nm_shseam",C,1.52,0,1.0,0.7,0.68,4.0,0.03,"cloth","RightUpperArm","_R",cnt=32,thick=0.0)
# fur collar
F(tube("nm_fur",C,0,0,rng(1.05,1.46,5),lambda y:lerp(1.3,0.62,sm((y-1.05)/0.41)),lambda y:lerp(0.88,0.48,sm((y-1.05)/0.41)),n=3.0,cnt=64,
     a0=-math.pi/2+0.3,a1=3*math.pi/2-0.3,closed=False,deform=lambda x,y,z,t,yy:(x,y-0.05*abs(math.sin(t*12))*sm((1.2-y)/0.15),z)),"fur","UpperTorso",thick=0.07,bevel=0,sub=1)
# fur trim down the coat front edges
for sx in (-1,1):
    a=-math.pi/2+0.26 if sx>0 else 3*math.pi/2-0.26
    x,z=on_ring(0,0,1.23,0.78,5.0,a)
    d_tube("nm_furtrim",C,[(x,y,z-0.02) for y in rng(-0.3,1.1,5)],0.07,"fur","UpperTorso",cnt=8)
    d_tube("nm_tail_f"+("R" if sx>0 else "L")+"_det",C,[(sx*0.08+sx*0.0,y,-(0.82+0.22*((-0.34-y)/2.01))-0.02) for y in rng(-0.36,-2.33,6)] if False else [(sx*0.1,y,-(0.84+0.22*((-0.34-y)/2.01))) for y in rng(-0.36,-2.3,6)],0.06,"fur","LowerTorso",cnt=8)
# rich sash over the belt with hanging end
F(tube("nm_sash",C,0,0,rng(-0.75,-0.3,4),lambda y:1.24,lambda y:0.8,n=5.0,cnt=48),"cloth","LowerTorso",thick=0.04,bevel=0,sub=1)
strip2("nm_sash_end",[(-0.62,-0.6,-0.82),(-0.66,-1.0,-0.85),(-0.62,-1.45,-0.86)],0.22,"cloth","LowerTorso")
for k in range(4): d_tube("nm_sash_fringe",C,[(-0.71+0.06*k,-1.45,-0.87),(-0.71+0.06*k,-1.62,-0.87)],0.012,"gold","LowerTorso",cnt=4)
# coin purses with drawstrings and a ledger
for k,(x,z) in enumerate(((0.62,-1.02),(1.12,-0.62))):
    d_stud("nm_purse",C,(x,-0.95,z),0.17,"leather","LowerTorso",squash=0.85,axis=(0,1,0))
    d_tube("nm_purse_s",C,[(x-0.08,-0.8,z),(x,-0.72,z-0.02),(x+0.08,-0.8,z)],0.018,"gold","LowerTorso",cnt=4)
    d_tube("nm_purse_s",C,[(x,-0.72,z),(x,-0.6,z)],0.015,"darkleather","LowerTorso",cnt=4)
d_box("nm_ledger",C,(-1.25,-0.95,0.1),(0.16,0.58,0.46),"darkleather","LowerTorso",bevel=0.03)
d_box("nm_ledger_p",C,(-1.25,-0.95,0.1),(0.12,0.54,0.4),"fur","LowerTorso",bevel=0.0)
d_tube("nm_ledger_s",C,[(-1.34,-0.75,0.33),(-1.34,-0.75,-0.13)],0.02,"gold","LowerTorso",cnt=4)
# chain with a coin pendant
d_tube("nm_chain",C,[(-0.48,1.3,-0.62),(-0.3,0.9,-0.79),(0,0.68,-0.82),(0.3,0.9,-0.79),(0.48,1.3,-0.62)],0.018,"gold","UpperTorso",cnt=5)
d_disc("nm_coin",C,(0,0.55,-0.83),0.11,0.03,(0,0,-1),"gold","UpperTorso",seg=20)
d_star("nm_coin",C,(0,0.55,-0.855),0.06,(0,0,-1),"gold","UpperTorso",points=6,inner=0.5,depth=0.012)
# rings on the gloves? simple rings on the coat buttons
for y in (0.9,0.55,0.2):
    for sx in (-1,1): d_stud("nm_buttons",C,(sx*0.42,y,-0.8),0.04,"gold","UpperTorso",squash=0.6,axis=(0,0,-1))
# wide felt hat with a band and a feather (Head)
F(tube("nm_hat",C,0,0,rng(2.0,2.62,6),lambda y:lerp(0.72,0.6,sm((y-2.0)/0.62))*(1 if y<2.55 else math.sqrt(max(0.02,1-((y-2.55)/0.075)**2))),lambda y:lerp(0.72,0.6,sm((y-2.0)/0.62))*(1 if y<2.55 else math.sqrt(max(0.02,1-((y-2.55)/0.075)**2))),n=2.6,cnt=48),"cloth3","Head",thick=0.04,bevel=0,sub=1)
F(tube("nm_hatbrim",C,0,0,rng(1.97,2.06,3),lambda y:lerp(1.28,0.74,(y-1.97)/0.09),lambda y:lerp(1.2,0.74,(y-1.97)/0.09),n=2.2,cnt=64,
     deform=lambda x,y,z,t,yy:(x,y+0.12*max(0,math.sin(t))**2*(abs(x)/1.28),z)),"cloth3","Head",thick=0.04,bevel=0,sub=1)
F(tube("nm_hatband",C,0,0,rng(2.04,2.16,3),lambda y:0.735,lambda y:0.735,n=2.6,cnt=48),"cloth","Head",thick=0.03,bevel=0,sub=1)
d_box("nm_hatbuckle",C,(0,2.1,-0.75),(0.16,0.13,0.03),"gold","Head",bevel=0.0)
bm=bmesh.new(); vs=[]
for j in range(9):
    v=j/8; px=lerp(0.55,1.05,v); py=lerp(2.12,2.75,v)+0.15*math.sin(v*math.pi); pz=lerp(0.35,0.8,v); w=0.09*math.sin(math.pi*min(1,v*1.05))
    vs.append((bm.verts.new(rb(px,py-w,pz-w)),bm.verts.new(rb(px,py+w,pz+w))))
for j in range(8): bm.faces.new((vs[j][0],vs[j][1],vs[j+1][1],vs[j+1][0]))
_put(new_obj(_nm("nm_feather"),bm,C),"nm_feather","cloth","Head","",thick=0.01)
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
