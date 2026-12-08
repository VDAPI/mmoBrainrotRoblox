
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="NpcSmith"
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
F(tube("nsm_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"cloth2","UpperTorso",thick=0.035,bevel=0,sub=1)
# leather jerkin over it, front laced, slightly shorter, with tails onto hips
ys=rng(-0.3,1.12,10)
F(tube("nsm_jerkin",C,0,0,ys,lambda y:1.14,lambda y:0.66,n=5.0,cnt=48,a0=-math.pi/2+0.1,a1=3*math.pi/2-0.1,closed=False),"leather","UpperTorso",thick=0.05,bevel=0,sub=1)
# lacing on the jerkin front opening
for i,y in enumerate(rng(-0.15,0.95,6)):
    strip(f"nsm_lace{i+1}",[(-0.13,y,-0.7),(0.13,y-0.08,-0.7)],0.04,"darkleather","UpperTorso",thick=0.03,sub=0)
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
    F(new_obj("nsm_skirt_"+nm,bm,C),"leather","LowerTorso",thick=0.045,bevel=0,sub=1)
# belt with buckle, pouches, knife
F(tube("nsm_belt",C,0,0,rng(-0.62,-0.42,3),lambda y:1.17,lambda y:0.72,n=5.0,cnt=48),"darkleather","LowerTorso",thick=0.03,bevel=0,sub=1)
box("nsm_buckle",(0,-0.52,-0.76),(0.26,0.24,0.06),"gold","LowerTorso",bevel=0.02)
box("nsm_pouch1",(-0.7,-0.75,-0.78),(0.36,0.38,0.2),"leather","LowerTorso",bevel=0.06)
box("nsm_pouch1_flap",(-0.7,-0.6,-0.89),(0.38,0.14,0.04),"darkleather","LowerTorso",bevel=0.02)
box("nsm_pouch2",(-1.18,-0.75,-0.25),(0.2,0.34,0.32),"leather","LowerTorso",bevel=0.06)
box("nsm_sheath",(1.18,-0.95,-0.1),(0.12,0.75,0.2),"darkleather","LowerTorso",bevel=0.04,rot=Matrix.Rotation(math.radians(-12),4,'Y'))
box("nsm_knife",(1.18,-0.45,-0.1),(0.1,0.32,0.1),"wood","LowerTorso",bevel=0.03)
# hooded capelet: short cape over shoulders, hood down at back
F(tube("nsm_capelet",C,0,0,rng(0.5,1.38,7),lambda y:lerp(1.24,0.64,sm((y-0.5)/0.88)**0.7),lambda y:lerp(0.8,0.44,sm((y-0.5)/0.88)**0.7),n=4.5,cnt=56,
   deform=lambda x,y,z,t,yy:(x,y-0.12*(0.5+0.5*math.cos(t*6))*sm((0.9-y)/0.35),z)),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(1.55,0.25,v); w=lerp(0.72,0.12,sm(v))
    g.append([bm.verts.new(rb(x,y,0.88+0.22*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(8):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nsm_hood_back",bm,C),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
cyl("nsm_cloak_pin",(-0.55,1.15,-0.78),0.11,0.05,"metal","UpperTorso",axis='X')
# quiver diagonal on back with arrows
rot=Matrix.Rotation(math.radians(-25),4,'Y')  # roblox z-axis tilt -> blender Y axis
Q=(0.15,0.35,0.95)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.24,radius2=0.27,depth=1.9,
    matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Identity(4))
F(new_obj("nsm_quiver",bm,C),"leather","UpperTorso",thick=0,bevel=0.02,sub=1)
for k,dy in enumerate((-0.6,0.55)):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=0.28,radius2=0.28,depth=0.09,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((0,0,dy)))
    F(new_obj(f"nsm_quiver_band{k+1}",bm,C),"darkleather","UpperTorso",thick=0,bevel=0.01,sub=0)
strip("nsm_quiver_strap",[(-0.75,1.2,-0.66),(-0.2,0.7,-0.69),(0.45,0.0,-0.68),(0.85,-0.3,-0.6)],0.16,"darkleather","UpperTorso",thick=0.03)
for k,(ox,oz) in enumerate(((-0.08,-0.06),(0.06,0.05),(0.1,-0.08),(-0.06,0.08),(0.0,0.0))):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=0.025,radius2=0.025,depth=0.5,
        matrix=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.15)))
    F(new_obj(f"nsm_arrow{k+1}",bm,C),"wood","UpperTorso",thick=0,bevel=0,sub=0)
    bm=bmesh.new()
    for a in (0,2.1,4.2):
        base=Matrix.Translation(rb(*Q))@rot@Matrix.Translation((ox,-oz,1.2))
        p1=base@Vector((0,0,0)); p2=base@Vector((0.11*math.cos(a),0.11*math.sin(a),0.05)); p3=base@Vector((0.09*math.cos(a),0.09*math.sin(a),0.28)); p4=base@Vector((0,0,0.32))
        bm.faces.new((bm.verts.new(p1),bm.verts.new(p2),bm.verts.new(p3),bm.verts.new(p4)))
    F(new_obj(f"nsm_fletch{k+1}",bm,C),"cloth","UpperTorso",thick=0.01,bevel=0,sub=0)
# arms: sleeve on upper arm, leather bracer with straps on lower arm, shoulder guard on right only? both
F(tube("nsm_upsleeve_R",C,1.5,0,rng(0.1,1.0,5),lambda y:0.59,lambda y:0.59,n=6.0,cnt=32),"cloth2","RightUpperArm",thick=0.03,bevel=0,sub=1)
F(tube("nsm_sleeve_R",C,1.5,0,rng(-0.4,0.12,4),lambda y:0.585,lambda y:0.585,n=6.0,cnt=32),"cloth2","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("nsm_bracer_R",C,1.5,0,rng(-0.98,-0.3,5),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),lambda y:lerp(0.6,0.64,sm((y+0.98)/0.68)),n=4.5,cnt=32),"leather","RightLowerArm",thick=0.05,bevel=0,sub=1)
for k,y in enumerate((-0.82,-0.5)):
    F(tube(f"nsm_bstrap{k+1}_R",C,1.5,0,[y-0.05,y+0.05],lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,lambda yy,y=y:lerp(0.61,0.65,sm((y+0.98)/0.68))+0.03,n=4.5,cnt=32),"darkleather","RightLowerArm",thick=0.02,bevel=0,sub=0)
yc=1.0; h=0.3
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("nsm_spaul_R",C,1.55,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=3.5,cnt=32),"leather","RightUpperArm",thick=0.05,bevel=0,sub=1)
# legs: trouser fit tubes, tall boots with cuff, knee wraps
F(tube("nsm_trouser_R",C,0.5,0,rng(-1.98,-0.72,6),lambda y:0.56,lambda y:0.56,n=6.0,cnt=28),"cloth3","RightUpperLeg",thick=0.03,bevel=0,sub=1)
F(tube("nsm_boot_R",C,0.5,0,rng(-3.12,-2.0,6),lambda y:lerp(0.56,0.6,sm((y+3.12)/1.1)),lambda y:lerp(0.57,0.61,sm((y+3.12)/1.1)),n=4.0,cnt=32),"darkleather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("nsm_bootcuff_R",C,0.5,0,rng(-2.18,-1.9,3),lambda y:0.66,lambda y:0.67,n=4.0,cnt=32,deform=lambda x,y,z,t,yy:(x,y+0.08*(z<0)*max(0,-math.sin(t)),z)),"leather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("nsm_bootfoot_R",C,0.5,-0.1,rng(-3.47,-3.13,4),lambda y:0.56,lambda y:lerp(0.68,0.58,sm((y+3.47)/0.34)),n=3.0,cnt=28),"darkleather","RightFoot",thick=0.04,bevel=0,sub=1)
F(tube("nsm_sole_R",C,0.5,-0.1,[-3.5,-3.44],lambda y:0.58,lambda y:0.7,n=3.0,cnt=28),"dark","RightFoot",thick=0.03,bevel=0,sub=0)
for k,y in enumerate((-2.7,)):
    F(tube(f"nsm_wrap{k+1}_R",C,0.5,0,[y-0.05,y+0.05],lambda yy:0.635,lambda yy:0.645,n=4.0,cnt=32),"leather","RightLowerLeg",thick=0.02,bevel=0,sub=0)

# ---------------- details ----------------
# stitching on jerkin edges (small dashes) and studs on the shoulders of the jerkin
for k in range(14):
    y=lerp(-0.25,1.05,k/13)
    for sx in (-0.2,0.2):
        d_box("nsm_stitch",C,(sx,y,-0.715),(0.018,0.05,0.012),"cloth","UpperTorso",bevel=0)
for k in range(9):
    tt=math.pi+math.pi*k/8; x,z=on_ring(0,0,1.15,0.67,5.0,tt)
    d_stud("nsm_jstuds",C,(x,1.05,z),0.03,"metal","UpperTorso",squash=0.6,axis=(x,0,z))
# belt: more buckles, rings, a horn hanging at the hip
for k in range(12):
    tt=2*math.pi*k/12; x,z=on_ring(0,0,1.18,0.73,5.0,tt)
    d_stud("nsm_beltstuds",C,(x,-0.52,z),0.028,"metal","LowerTorso",squash=0.6,axis=(x,0,z))
d_disc("nsm_beltring",C,(0.75,-0.62,-0.77),0.07,0.03,(0,0,-1),"metal","LowerTorso",seg=12)
# hunting horn on cord
hp=[(0.95,-0.85,0.45,0.04),(0.98,-0.95,0.6,0.06),(1.0,-1.0,0.78,0.08),(0.98,-0.95,0.95,0.1),(0.93,-0.85,1.05,0.12)]
d_tube("nsm_horn",C,hp,0.06,"fur","LowerTorso",cnt=10)
d_disc("nsm_horncap",C,(0.92,-0.83,1.08),0.125,0.04,(-0.3,0.4,1),"metal","LowerTorso",seg=14)
d_disc("nsm_horncap",C,(0.95,-0.85,0.44),0.045,0.04,(0,0.3,-1),"metal","LowerTorso",seg=10)
d_tube("nsm_horncord",C,[(0.95,-0.85,0.45),(1.05,-0.6,0.5),(1.1,-0.5,0.7),(0.95,-0.85,1.0)],0.014,"darkleather","LowerTorso",cnt=5)
# pouch details: buckles + stitched flap edge
for x in (-0.7,):
    d_box("nsm_pouchbuckle",C,(x,-0.66,-0.915),(0.08,0.07,0.015),"metal","LowerTorso",bevel=0)
d_box("nsm_pouchbuckle",C,(-1.29,-0.68,-0.25),(0.015,0.07,0.08),"metal","LowerTorso",bevel=0)
# knife: crossguard + pommel
d_box("nsm_knifeguard",C,(1.18,-0.62,-0.1),(0.18,0.03,0.05),"metal","LowerTorso",bevel=0.005)
d_stud("nsm_knifeguard",C,(1.18,-0.27,-0.1),0.05,"metal","LowerTorso")
# quiver: tooled stripes and a buckle on the strap
import mathutils
Qv=mathutils.Vector((0.15,0.35,0.95)); ax=mathutils.Vector((math.sin(math.radians(25)),math.cos(math.radians(25)),0))
for k,dy in enumerate((-0.3,0.0,0.3)):
    p=Qv+ax*dy
    d_disc("nsm_quiverstrip",C,(p.x,p.y,p.z),0.265,0.03,(ax.x,ax.y,ax.z),"cloth","UpperTorso",seg=20)
d_box("nsm_strapbuckle",C,(-0.2,0.7,-0.71),(0.13,0.13,0.02),"metal","UpperTorso",bevel=0.0,rot=(0,0,-40))
# bracer lacing
for k in range(5):
    y=-0.9+0.13*k
    d_tube("nsm_bracelace",C,[(1.38,y,-0.62),(1.5,y+0.05,-0.67),(1.62,y,-0.62)],0.012,"darkleather","RightLowerArm","_R",cnt=5)
# boot buckles + toe cap
for y in (-2.45,-2.85):
    d_box("nsm_bootbuckle",C,(0.5,y,-0.66),(0.12,0.08,0.02),"metal","RightLowerLeg","_R",bevel=0)
d_stud("nsm_toecap",C,(0.5,-3.3,-0.78),0.16,"darkleather","RightFoot","_R",squash=0.55,axis=(0,1,-0.3))
# feathers tucked into the hood back
for k,(dx,ang) in enumerate(((-0.12,10),(0.0,0),(0.12,-10))):
    base=(0.45+dx,1.3,0.95); tip=(0.62+dx*1.4,1.85,1.05)
    d_tube("nsm_feathers",C,[base+(0.012,),tip+(0.006,)],0.01,"wood","UpperTorso",cnt=4)
    bm=bmesh.new(); vs=[]
    for j in range(7):
        v=j/6; px=lerp(base[0],tip[0],0.25+0.75*v); py=lerp(base[1],tip[1],0.25+0.75*v); pz=lerp(base[2],tip[2],0.25+0.75*v)
        w=0.06*math.sin(math.pi*min(1,v*1.1))
        vs.append((bm.verts.new(rb(px-w,py,pz)),bm.verts.new(rb(px+w,py,pz))))
    for j in range(6): bm.faces.new((vs[j][0],vs[j][1],vs[j+1][1],vs[j+1][0]))
    o=new_obj(_nm("nsm_feathers"),bm,C); _put(o,"nsm_feathers","cloth","UpperTorso","",thick=0.01)

# ---- smith: heavy leather apron, rolled sleeves, thick gloves, tool belt with hammer and tongs, head scarf ----
DROP=("nsm_capelet","nsm_hood_back","nsm_cloak_pin","nsm_feathers","nsm_quiver","nsm_arrow","nsm_fletch","nsm_strapbuckle","nsm_horn","nsm_knife","nsm_sheath","nsm_skirt_","nsm_bstrap","nsm_bracelace","nsm_spaul","nsm_jerkin","nsm_lace","nsm_stitch","nsm_jstuds","nsm_bracer","nsm_sleeve","nsm_pouch")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
# rolled sleeve at the elbow
F(tube("nsm_roll_R",C,1.5,0,rng(-0.05,0.22,4),lambda y:0.66+0.04*math.sin((y+0.05)/0.27*math.pi),lambda y:0.66+0.04*math.sin((y+0.05)/0.27*math.pi),n=4.0,cnt=32),"cloth2","RightUpperArm",thick=0.04,bevel=0,sub=1)
# apron bib on the chest, skirt hanging to the shins (swings), straps over the shoulders and round the waist
def panel(name,zs,y0,y1,w0,w1,z0,dz,role,attach,rows=8,cols=9,bulge=0.04,thick=0.05):
    bm=bmesh.new(); g=[]
    for j in range(rows):
        v=j/(rows-1); y=lerp(y0,y1,v); w=lerp(w0,w1,v)
        g.append([bm.verts.new(rb(x,y,zs*(z0+dz*v)+zs*bulge*(1-(x/w)**2))) for x in rng(-w,w,cols)])
    for j in range(rows-1):
        for i in range(cols-1): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=1)
panel("nsm_bib",-1,1.15,-0.32,0.62,0.85,0.7,0.02,"darkleather","UpperTorso")
panel("nsm_apron",-1,-0.4,-2.75,0.95,1.05,0.74,0.12,"darkleather","LowerTorso",rows=10)
d_tube("nsm_apron_det",C,[(x,-2.75,-0.9-0.04*(1-(x/1.05)**2)) for x in rng(-1.05,1.05,9)],0.03,"leather","LowerTorso",cnt=6)
for sx in (-1,1):
    d_tube("nsm_apron_det",C,[(sx*1.0,y,-(0.74+0.12*((-0.4-y)/2.35))-0.03) for y in rng(-0.42,-2.73,5)],0.022,"leather","LowerTorso",cnt=5)
    d_tube("nsm_straps",C,[(sx*0.55,1.12,-0.74),(sx*0.6,1.4,-0.4),(sx*0.62,1.45,0.2),(sx*0.3,0.6,0.72),(sx*0.0,-0.2,0.72)],0.05,"darkleather","UpperTorso",cnt=6)
    d_stud("nsm_rivets",C,(sx*0.55,1.08,-0.77),0.045,"metal","UpperTorso",squash=0.6,axis=(0,0,-1))
# scorch patches and a pocket with chalk on the bib
d_box("nsm_pocket",C,(0.3,0.25,-0.78),(0.4,0.35,0.03),"leather","UpperTorso",bevel=0.0)
d_tube("nsm_pocket",C,[(0.12,0.42,-0.8),(0.48,0.42,-0.8)],0.015,"metal","UpperTorso",cnt=4)
d_box("nsm_chalk",C,(0.22,0.48,-0.8),(0.05,0.14,0.05),"fur","UpperTorso",bevel=0.0)
# heavy gloves (cuffs flare)
F(tube("nsm_glove_R",C,1.5,0,rng(-1.3,-0.95,4),lambda y:0.56,lambda y:0.56,n=4.0,cnt=32),"leather","RightHand",thick=0.04,bevel=0,sub=1)
F(tube("nsm_gcuff_R",C,1.5,0,rng(-0.98,-0.55,4),lambda y:lerp(0.58,0.7,sm((y+0.98)/0.43)),lambda y:lerp(0.58,0.7,sm((y+0.98)/0.43)),n=4.0,cnt=32),"leather","RightLowerArm",thick=0.04,bevel=0,sub=1)
d_ring("nsm_glovetrim",C,1.5,0,-0.56,0.71,0.71,4.0,0.04,"darkleather","RightLowerArm","_R",cnt=32,thick=0.02)
yc=1.0; h=0.3
F(tube("nsm_shoulder_R",C,1.52,0,[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)],lambda y:0.64*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.62*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=4.5,cnt=32),"cloth2","RightUpperArm",thick=0.035,bevel=0,sub=1)
# tool belt: hammer and tongs hanging on the right hip, a file on the left
F(tube("nsm_toolbelt",C,0,0,rng(-0.98,-0.8,3),lambda y:1.24,lambda y:0.82,n=5.0,cnt=48),"darkleather","LowerTorso",thick=0.03,bevel=0,sub=1)
d_box("nsm_hammer",C,(1.3,-1.45,-0.1),(0.1,0.8,0.1),"wood","LowerTorso",bevel=0.02)
d_box("nsm_hammerhead",C,(1.3,-1.9,-0.1),(0.2,0.2,0.48),"dark","LowerTorso",bevel=0.03)
d_ring("nsm_hammerloop",C,1.3,-0.1,-1.0,0.14,0.14,2.0,0.06,"leather","LowerTorso",cnt=12,thick=0.02)
for dz in (-0.04,0.04):
    d_tube("nsm_tongs",C,[(1.27,-0.95,0.45+dz),(1.3,-1.6,0.45+dz*2),(1.32,-1.95,0.45+dz*3)],0.03,"dark","LowerTorso",cnt=5)
d_box("nsm_file",C,(-1.28,-1.35,0.0),(0.06,0.7,0.12),"dark","LowerTorso",bevel=0.0)
d_box("nsm_fileh",C,(-1.28,-0.92,0.0),(0.09,0.22,0.15),"wood","LowerTorso",bevel=0.02)
# head scarf tied at the back
F(tube("nsm_scarf",C,0,0,rng(2.05,2.48,6),lambda y:0.66*math.sqrt(max(0.05,1-((y-2.05)/0.45)**2))+0.01,lambda y:0.66*math.sqrt(max(0.05,1-((y-2.05)/0.45)**2))+0.01,n=3.2,cnt=40),"cloth","Head",thick=0.04,bevel=0,sub=1)
F(tube("nsm_scarfband",C,0,0,rng(1.98,2.12,3),lambda y:0.67,lambda y:0.67,n=4.0,cnt=40),"cloth","Head",thick=0.04,bevel=0,sub=1)
d_stud("nsm_knot",C,(0.0,2.05,0.72),0.1,"cloth","Head")
for sx in (-1,1):
    bm=bmesh.new(); g=[]
    for j in range(5):
        v=j/4; y=lerp(2.05,1.6,v); x=sx*lerp(0.05,0.22,v)
        g.append([bm.verts.new(rb(x+dx,y,0.74+0.05*v)) for dx in (-0.07,0.07)])
    for j in range(4): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    _put(new_obj(_nm("nsm_knottails"),bm,C),"nsm_knottails","cloth","Head","",thick=0.02)
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
