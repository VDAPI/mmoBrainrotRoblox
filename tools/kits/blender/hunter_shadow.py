
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="HunterShadow"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
for k in ("Warrior","Mage","Cleric","Hunter","HunterFur"):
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
F(tube("hs_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"cloth2","UpperTorso",thick=0.035,bevel=0,sub=1)
# leather jerkin over it, front laced, slightly shorter, with tails onto hips
ys=rng(-0.3,1.12,10)
F(tube("hs_jerkin",C,0,0,ys,lambda y:1.14,lambda y:0.66,n=5.0,cnt=48,a0=-math.pi/2+0.1,a1=3*math.pi/2-0.1,closed=False),"leather","UpperTorso",thick=0.05,bevel=0,sub=1)
# lacing on the jerkin front opening
for i,y in enumerate(rng(-0.15,0.95,6)):
    strip(f"hs_lace{i+1}",[(-0.13,y,-0.7),(0.13,y-0.08,-0.7)],0.04,"darkleather","UpperTorso",thick=0.03,sub=0)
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
    F(new_obj("hs_skirt_"+nm,bm,C),"leather","LowerTorso",thick=0.045,bevel=0,sub=1)
# belt with buckle, pouches, knife
F(tube("hs_belt",C,0,0,rng(-0.62,-0.42,3),lambda y:1.17,lambda y:0.72,n=5.0,cnt=48),"darkleather","LowerTorso",thick=0.03,bevel=0,sub=1)
box("hs_buckle",(0,-0.52,-0.76),(0.26,0.24,0.06),"gold","LowerTorso",bevel=0.02)
box("hs_pouch1",(-0.7,-0.75,-0.78),(0.36,0.38,0.2),"leather","LowerTorso",bevel=0.06)
box("hs_pouch1_flap",(-0.7,-0.6,-0.89),(0.38,0.14,0.04),"darkleather","LowerTorso",bevel=0.02)
box("hs_pouch2",(-1.18,-0.75,-0.25),(0.2,0.34,0.32),"leather","LowerTorso",bevel=0.06)
box("hs_sheath",(1.18,-0.95,-0.1),(0.12,0.75,0.2),"darkleather","LowerTorso",bevel=0.04,rot=Matrix.Rotation(math.radians(-12),4,'Y'))
box("hs_knife",(1.18,-0.45,-0.1),(0.1,0.32,0.1),"wood","LowerTorso",bevel=0.03)
# hooded capelet: short cape over shoulders, hood down at back
F(tube("hs_capelet",C,0,0,rng(0.5,1.38,7),lambda y:lerp(1.24,0.64,sm((y-0.5)/0.88)**0.7),lambda y:lerp(0.8,0.44,sm((y-0.5)/0.88)**0.7),n=4.5,cnt=56,
   deform=lambda x,y,z,t,yy:(x,y-0.12*(0.5+0.5*math.cos(t*6))*sm((0.9-y)/0.35),z)),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(1.55,0.25,v); w=lerp(0.72,0.12,sm(v))
    g.append([bm.verts.new(rb(x,y,0.88+0.22*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(8):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("hs_hood_back",bm,C),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
cyl("hs_cloak_pin",(-0.55,1.15,-0.78),0.11,0.05,"metal","UpperTorso",axis='X')
# quiver diagonal on back with arrows
rot=Matrix.Rotation(math.radians(-25),4,'Y')  # roblox z-axis tilt -> blender Y axis
Q=(0.15,0.35,0.95)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.24,radius2=0.27,depth=1.9,
    matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Identity(4))
F(new_obj("hs_quiver",bm,C),"leather","UpperTorso",thick=0,bevel=0.02,sub=1)
for k,dy in enumerate((-0.6,0.55)):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.28,radius2=0.28,depth=0.09,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((0,0,dy)))
    F(new_obj(f"hs_quiver_band{k+1}",bm,C),"darkleather","UpperTorso",thick=0,bevel=0.01,sub=0)
strip("hs_quiver_strap",[(-0.75,1.2,-0.66),(-0.2,0.7,-0.69),(0.45,0.0,-0.68),(0.85,-0.3,-0.6)],0.16,"darkleather","UpperTorso",thick=0.03)
for k,(ox,oz) in enumerate(((-0.08,-0.06),(0.06,0.05),(0.1,-0.08),(-0.06,0.08),(0.0,0.0))):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=0.025,radius2=0.025,depth=0.5,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.15)))
    F(new_obj(f"hs_arrow{k+1}",bm,C),"wood","UpperTorso",thick=0,bevel=0,sub=0)
    bm=bmesh.new()
    for a in (0,2.1,4.2):
        base=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.2))
        p1=base@Vector((0,0,0)); p2=base@Vector((0.11*math.cos(a),0.11*math.sin(a),0.05)); p3=base@Vector((0.09*math.cos(a),0.09*math.sin(a),0.28)); p4=base@Vector((0,0,0.32))
        bm.faces.new((bm.verts.new(p1),bm.verts.new(p2),bm.verts.new(p3),bm.verts.new(p4)))
    F(new_obj(f"hs_fletch{k+1}",bm,C),"cloth","UpperTorso",thick=0.01,bevel=0,sub=0)
# arms: sleeve on upper arm, leather bracer with straps on lower arm, shoulder guard on right only? both
F(tube("hs_upsleeve_R",C,1.5,0,rng(0.1,1.0,5),lambda y:0.59,lambda y:0.59,n=6.0,cnt=32),"cloth2","RightUpperArm",thick=0.03,bevel=0,sub=1)
F(tube("hs_sleeve_R",C,1.5,0,rng(-0.4,0.12,4),lambda y:0.585,lambda y:0.585,n=6.0,cnt=32),"cloth2","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("hs_bracer_R",C,1.5,0,rng(-0.98,-0.3,5),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),n=4.5,cnt=32),"leather","RightLowerArm",thick=0.05,bevel=0,sub=1)
for k,y in enumerate((-0.82,-0.5)):
    F(tube(f"hs_bstrap{k+1}_R",C,1.5,0,[y-0.05,y+0.05],lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,n=4.5,cnt=32),"darkleather","RightLowerArm",thick=0.02,bevel=0,sub=0)
yc=1.0; h=0.3
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("hs_spaul_R",C,1.55,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=3.5,cnt=32),"leather","RightUpperArm",thick=0.05,bevel=0,sub=1)
# legs: trouser fit tubes, tall boots with cuff, knee wraps
F(tube("hs_trouser_R",C,0.5,0,rng(-1.98,-0.72,6),lambda y:0.56,lambda y:0.56,n=6.0,cnt=28),"cloth3","RightUpperLeg",thick=0.03,bevel=0,sub=1)
F(tube("hs_boot_R",C,0.5,0,rng(-3.12,-2.0,6),lambda y:lerp(0.56,0.6,sm((y+3.12)/1.1)),lambda y:lerp(0.57,0.61,sm((y+3.12)/1.1)),n=4.0,cnt=32),"darkleather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("hs_bootcuff_R",C,0.5,0,rng(-2.18,-1.9,3),lambda y:0.66,lambda y:0.67,n=4.0,cnt=32,deform=lambda x,y,z,t,yy:(x,y+0.08*(z<0)*max(0,-math.sin(t)),z)),"leather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("hs_bootfoot_R",C,0.5,-0.1,rng(-3.47,-3.13,4),lambda y:0.56,lambda y:lerp(0.68,0.58,sm((y+3.47)/0.34)),n=3.0,cnt=28),"darkleather","RightFoot",thick=0.04,bevel=0,sub=1)
F(tube("hs_sole_R",C,0.5,-0.1,[-3.5,-3.44],lambda y:0.58,lambda y:0.7,n=3.0,cnt=28),"dark","RightFoot",thick=0.03,bevel=0,sub=0)
for k,y in enumerate((-2.7,)):
    F(tube(f"hs_wrap{k+1}_R",C,0.5,0,[y-0.05,y+0.05],lambda yy:0.635,lambda yy:0.645,n=4.0,cnt=32),"leather","RightLowerLeg",thick=0.02,bevel=0,sub=0)

# ---------------- details ----------------
# stitching on jerkin edges (small dashes) and studs on the shoulders of the jerkin
for k in range(14):
    y=lerp(-0.25,1.05,k/13)
    for sx in (-0.2,0.2):
        d_box("hs_stitch",C,(sx,y,-0.715),(0.018,0.05,0.012),"cloth","UpperTorso",bevel=0)
for k in range(9):
    tt=math.pi+math.pi*k/8; x,z=on_ring(0,0,1.15,0.67,5.0,tt)
    d_stud("hs_jstuds",C,(x,1.05,z),0.03,"metal","UpperTorso",squash=0.6,axis=(x,0,z))
# belt: more buckles, rings, a horn hanging at the hip
for k in range(12):
    tt=2*math.pi*k/12; x,z=on_ring(0,0,1.18,0.73,5.0,tt)
    d_stud("hs_beltstuds",C,(x,-0.52,z),0.028,"metal","LowerTorso",squash=0.6,axis=(x,0,z))
d_disc("hs_beltring",C,(0.75,-0.62,-0.77),0.07,0.03,(0,0,-1),"metal","LowerTorso",seg=12)
# hunting horn on cord
hp=[(0.95,-0.85,0.45,0.04),(0.98,-0.95,0.6,0.06),(1.0,-1.0,0.78,0.08),(0.98,-0.95,0.95,0.1),(0.93,-0.85,1.05,0.12)]
d_tube("hs_horn",C,hp,0.06,"fur","LowerTorso",cnt=10)
d_disc("hs_horncap",C,(0.92,-0.83,1.08),0.125,0.04,(-0.3,0.4,1),"metal","LowerTorso",seg=14)
d_disc("hs_horncap",C,(0.95,-0.85,0.44),0.045,0.04,(0,0.3,-1),"metal","LowerTorso",seg=10)
d_tube("hs_horncord",C,[(0.95,-0.85,0.45),(1.05,-0.6,0.5),(1.1,-0.5,0.7),(0.95,-0.85,1.0)],0.014,"darkleather","LowerTorso",cnt=5)
# pouch details: buckles + stitched flap edge
for x in (-0.7,):
    d_box("hs_pouchbuckle",C,(x,-0.66,-0.915),(0.08,0.07,0.015),"metal","LowerTorso",bevel=0)
d_box("hs_pouchbuckle",C,(-1.29,-0.68,-0.25),(0.015,0.07,0.08),"metal","LowerTorso",bevel=0)
# knife: crossguard + pommel
d_box("hs_knifeguard",C,(1.18,-0.62,-0.1),(0.18,0.03,0.05),"metal","LowerTorso",bevel=0.005)
d_stud("hs_knifeguard",C,(1.18,-0.27,-0.1),0.05,"metal","LowerTorso")
# quiver: tooled stripes and a buckle on the strap
import mathutils
Qv=mathutils.Vector((0.15,0.35,0.95)); ax=mathutils.Vector((math.sin(math.radians(25)),math.cos(math.radians(25)),0))
for k,dy in enumerate((-0.3,0.0,0.3)):
    p=Qv+ax*dy
    d_disc("hs_quiverstrip",C,(p.x,p.y,p.z),0.265,0.03,(ax.x,ax.y,ax.z),"cloth","UpperTorso",seg=20)
d_box("hs_strapbuckle",C,(-0.2,0.7,-0.71),(0.13,0.13,0.02),"metal","UpperTorso",bevel=0.0,rot=(0,0,-40))
# bracer lacing
for k in range(5):
    y=-0.9+0.13*k
    d_tube("hs_bracelace",C,[(1.38,y,-0.62),(1.5,y+0.05,-0.67),(1.62,y,-0.62)],0.012,"darkleather","RightLowerArm","_R",cnt=5)
# boot buckles + toe cap
for y in (-2.45,-2.85):
    d_box("hs_bootbuckle",C,(0.5,y,-0.66),(0.12,0.08,0.02),"metal","RightLowerLeg","_R",bevel=0)
d_stud("hs_toecap",C,(0.5,-3.3,-0.78),0.16,"darkleather","RightFoot","_R",squash=0.55,axis=(0,1,-0.3))
# feathers tucked into the hood back
for k,(dx,ang) in enumerate(((-0.12,10),(0.0,0),(0.12,-10))):
    base=(0.45+dx,1.3,0.95); tip=(0.62+dx*1.4,1.85,1.05)
    d_tube("hs_feathers",C,[base+(0.012,),tip+(0.006,)],0.01,"wood","UpperTorso",cnt=4)
    bm=bmesh.new(); vs=[]
    for j in range(7):
        v=j/6; px=lerp(base[0],tip[0],0.25+0.75*v); py=lerp(base[1],tip[1],0.25+0.75*v); pz=lerp(base[2],tip[2],0.25+0.75*v)
        w=0.06*math.sin(math.pi*min(1,v*1.1))
        vs.append((bm.verts.new(rb(px-w,py,pz)),bm.verts.new(rb(px+w,py,pz))))
    for j in range(6): bm.faces.new((vs[j][0],vs[j][1],vs[j+1][1],vs[j+1][0]))
    o=new_obj(_nm("hs_feathers"),bm,C); _put(o,"hs_feathers","cloth","UpperTorso","",thick=0.01)

# ---- shadow variant: long split coat, high collar + scarf, deep hood, knife bandolier ----
DROP=("hs_capelet","hs_hood_back","hs_cloak_pin","hs_feathers","hs_skirt_","hs_stitch","hs_lace")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
# coat body (open front), worn over jerkin
F(tube("hs_coat",C,0,0,rng(-0.34,1.3,8),lambda y:1.2,lambda y:0.75,n=5.0,cnt=56,a0=-math.pi/2+0.22,a1=3*math.pi/2-0.22,closed=False),"cloth3","UpperTorso",thick=0.045,bevel=0,sub=1)
# lapels
for sx in (-1,1):
    strip(f"hs_lapel{'R' if sx>0 else 'L'}",[(sx*lerp(0.32,0.2,t),lerp(1.25,0.1,t),-0.79) for t in rng(0,1,6)],0.22,"cloth2","UpperTorso",thick=0.03)
# coat tails: four panels from belt to knees
for nm,cx,zs in (("fR",0.55,-1),("fL",-0.55,-1),("bR",0.55,1),("bL",-0.55,1)):
    bm=bmesh.new(); g=[]
    for j in range(8):
        v=j/7; y=lerp(-0.35,-2.6,v); w=lerp(0.5,0.62,v)
        g.append([bm.verts.new(rb(cx+x,y,zs*(0.8+0.25*v)*(1-0.12*((x)/w)**2)+(0.03*math.sin(x*9)*v))) for x in rng(-w,w,7)])
    for j in range(7):
        for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    F(new_obj("hs_tail_"+nm,bm,C),"cloth3","LowerTorso",thick=0.04,bevel=0,sub=1)
    d_tube("hs_tail_"+nm+"_det",C,[(cx+x,-2.6,zs*(1.05)*(1-0.12*(x/0.62)**2)+0.03*math.sin(x*9)+zs*0.02) for x in rng(-0.62,0.62,7)],0.025,"darkleather","LowerTorso",cnt=6)
# high collar
F(tube("hs_collar",C,0,0,rng(1.24,1.78,5),lambda y:lerp(0.78,0.74,(y-1.24)/0.54),lambda y:lerp(0.6,0.62,(y-1.24)/0.54),n=3.0,cnt=48,a0=-math.pi/2+0.5,a1=3*math.pi/2-0.5,closed=False),"cloth2","UpperTorso",thick=0.04,bevel=0,sub=1)
# scarf wrapped at the neck (under collar) + hanging end at back
F(tube("hs_scarf",C,0,0,rng(1.22,1.52,4),lambda y:0.66+0.04*math.sin((y-1.22)*20),lambda y:0.54+0.04*math.sin((y-1.22)*20),n=3.0,cnt=40),"cloth","UpperTorso",thick=0.03,bevel=0,sub=1)
strip("hs_scarf_tail",[(0.35,1.35,0.7),(0.4,0.9,0.83),(0.45,0.3,0.86),(0.48,-0.2,0.87)],0.26,"cloth","UpperTorso",thick=0.03)
d_tube("hs_scarf_tail_det",C,[(0.35+dx,-0.2,0.89) for dx in (-0.13,0.13)],0.0,"cloth","UpperTorso",cnt=4) if False else None
for k in range(5):
    x=0.48-0.1+0.05*k
    d_tube("hs_scarf_fringe",C,[(x,-0.2,0.88),(x,-0.38,0.88)],0.012,"cloth","UpperTorso",cnt=4)
# deep hood resting on the back
bm=bmesh.new(); g=[]
for j in range(10):
    v=j/9; y=lerp(1.72,0.45,v); w=lerp(0.76,0.14,sm(v))
    g.append([bm.verts.new(rb(x,y,0.84+0.26*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,9)])
for j in range(9):
    for i in range(8): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("hs_hood",bm,C),"cloth2","UpperTorso",thick=0.05,bevel=0,sub=1)
# buckled straps across the coat front
for y in (0.95,0.55,0.15):
    d_tube("hs_fstrap",C,[(-0.42,y,-0.8),(0,y-0.03,-0.82),(0.42,y,-0.8)],0.035,"darkleather","UpperTorso",cnt=6)
    d_box("hs_fbuckle",C,(0.16,y-0.02,-0.85),(0.1,0.1,0.02),"metal","UpperTorso",bevel=0.0)
# bandolier with throwing knives (left shoulder to right hip)
path=[(-0.7,1.32,-0.62),(-0.4,0.9,-0.86),(0.1,0.35,-0.88),(0.6,-0.15,-0.86),(0.95,-0.4,-0.6)]
d_tube("hs_bandolier",C,path,0.05,"darkleather","UpperTorso",cnt=8)
d_tube("hs_bandolier",C,[(-0.7,1.32,-0.62),(-0.75,1.45,0.0),(-0.6,1.25,0.8),(0.2,0.4,0.9),(0.95,-0.4,0.6)],0.05,"darkleather","UpperTorso",cnt=8)
for k in range(5):
    t2=0.15+0.15*k; i=int(t2*4); f=t2*4-i
    a=Vector(path[i]); b=Vector(path[i+1]); p=a.lerp(b,f)
    d_box("hs_knives",C,(p.x,p.y+0.18,p.z-0.06),(0.05,0.3,0.02),"steel","UpperTorso",bevel=0.0,rot=(0,0,-40))
    d_box("hs_knifegrip",C,(p.x,p.y-0.05,p.z-0.06),(0.06,0.14,0.04),"dark","UpperTorso",bevel=0.0,rot=(0,0,-40))
# coat buttons along the open edges
for y in (1.0,0.6,0.2,-0.2):
    for sx in (-1,1): d_stud("hs_buttons",C,(sx*0.36,y,-0.8),0.035,"metal","UpperTorso",squash=0.6,axis=(0,0,-1))
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
