
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="ClericPilgrim"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
for k in ("Warrior","Mage"):
    if k in bpy.data.collections: bpy.data.collections[k].hide_viewport=True; bpy.data.collections[k].hide_render=True
def lerp(a,b,t): return a+(b-a)*t
def sm(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def rng(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
MATS.update({"robe":((0.85,0.82,0.74),"Fabric",0.0,0.85),"stole":((0.6,0.45,0.2),"Fabric",0.0,0.7),"trimc":((0.85,0.7,0.3),"Fabric",0.0,0.6)})
EXPORT_ROLE={"robe":"cloth2","stole":"cloth3","trimc":"cloth"}
LIST=[]
def F(o,role,attach,**k):
    finish(o,role,attach,**k); LIST.append(o.name); return o
def strip(name,path,width,role,attach,thick=0.03):
    # path: list of (x,y,z) roblox; width along x
    bm=bmesh.new(); g=[]
    for (x,y,z) in path: g.append([bm.verts.new(rb(x+dx,y,z)) for dx in (-width/2,width/2)])
    for j in range(len(g)-1): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=1)
# tunic
ys=rng(-0.34,1.2,12)+[1.26,1.31,1.34]
A=lambda y: 1.1 if y<=1.2 else lerp(1.1,0.52,sm((y-1.2)/0.14))
B=lambda y: 0.62 if y<=1.2 else lerp(0.62,0.36,sm((y-1.2)/0.14))
F(tube("cp_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"robe","UpperTorso",thick=0.04,bevel=0,sub=1)
# cowl: hood lying down on shoulders/back, soft roll around the neck
def cowl_r(y): return lerp(0.95,0.7,sm((y-1.05)/0.5))
F(tube("cp_cowl",C,0,0.05,rng(1.05,1.6,6),lambda y:lerp(1.12,0.72,sm((y-1.05)/0.55)),lambda y:lerp(0.7,0.55,sm((y-1.05)/0.55)),n=3.0,cnt=48,
       deform=lambda x,y,z,t,yy:(x,y-0.1*max(0,-math.sin(t))*0,z+0.05)),"robe","UpperTorso",thick=0.05,bevel=0,sub=1)
# hood fold hanging at back
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(1.55,0.15,v); w=lerp(0.78,0.2,sm(v))
    g.append([bm.verts.new(rb(x,y,0.7+0.22*math.sin(v*math.pi*0.8+0.3)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(8):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("cp_hood_back",bm,C),"robe","UpperTorso",thick=0.05,bevel=0,sub=1)
# stole: two strips from shoulders over front down to knees (UpperTorso part + LowerTorso part)
for side,S in ((1,"R"),):
    up=[(side*lerp(0.42,0.38,t),lerp(1.4,-0.35,t),-0.69-0.02*math.sin(t*3)) for t in rng(0,1,9)]
    up=[(side*0.45,1.42,-0.1),(side*0.45,1.45,-0.45)]+up
    strip(f"cp_stole_up_{S}",up,0.36,"stole","UpperTorso")
    lo=[(side*0.38,y,-0.75-0.08*((-0.4-y)/1.9)) for y in rng(-0.4,-2.3,8)]
    strip(f"cp_stole_lo_{S}",lo,0.36,"stole","LowerTorso")
    strip(f"cp_stole_end_{S}",[(side*0.38,-2.26,-0.92),(side*0.38,-2.4,-0.935)],0.4,"gold","LowerTorso",thick=0.04)
    # sun emblem on stole end
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.12,radius2=0.12,depth=0.04,matrix=Matrix.Translation(rb(side*0.38,-2.0,-0.94))@Matrix.Rotation(math.radians(90),4,'X'))
    F(new_obj(f"cp_stole_sun_{S}",bm,C),"gold","LowerTorso",thick=0,bevel=0.01,sub=0)
    strip(f"cp_stole_back_{S}",[(side*0.5,1.42,0.1),(side*0.5,1.32,0.69),(side*0.5,0.4,0.72),(side*0.5,-0.3,0.72)],0.36,"stole","UpperTorso")
# sun medallion on chest: disc + 12 rays + gem
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=0.2,radius2=0.2,depth=0.05,matrix=Matrix.Translation(rb(0,0.75,-0.7))@Matrix.Rotation(math.radians(90),4,'X'))
F(new_obj("cp_sun",bm,C),"gold","UpperTorso",thick=0,bevel=0.015,sub=0)
bm=bmesh.new()
for i in range(12):
    a=i*math.pi/6; L=0.36 if i%2==0 else 0.29
    v1=bm.verts.new(rb(0.2*math.cos(a+0.12),0.75+0.2*math.sin(a+0.12),-0.69)); v2=bm.verts.new(rb(0.2*math.cos(a-0.12),0.75+0.2*math.sin(a-0.12),-0.69)); v3=bm.verts.new(rb(L*math.cos(a),0.75+L*math.sin(a),-0.69))
    bm.faces.new((v1,v2,v3))
F(new_obj("cp_sun_rays",bm,C),"gold","UpperTorso",thick=0.04,bevel=0,sub=0)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=0.1,matrix=Matrix.Translation(rb(0,0.75,-0.73)))
F(new_obj("cp_sun_gem",bm,C),"gem","UpperTorso",thick=0,bevel=0,sub=0)
# medallion chain
bm=bmesh.new(); pts=[]
for i in range(15):
    t=i/14; a=lerp(-1,1,t); pts.append(rb(0.5*a,1.3-0.5*(1-a*a)**0.8,-0.66-0.02*(1-a*a)))
curve=bpy.data.curves.new("cp_chain_c","CURVE"); curve.dimensions='3D'; sp=curve.splines.new('POLY'); sp.points.add(len(pts)-1)
for p,q in zip(sp.points,pts): p.co=(q[0],q[1],q[2],1)
curve.bevel_depth=0.025; curve.bevel_resolution=2
co=bpy.data.objects.new("cp_chain_tmp",curve); coll(C).objects.link(co)
bpy.context.view_layer.objects.active=co
me=bpy.data.meshes.new_from_object(co.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(co); bpy.data.curves.remove(curve)
o=bpy.data.objects.new("cp_chain",me); coll(C).objects.link(o)
F(o,"gold","UpperTorso",thick=0,bevel=0,sub=0)
# shoulders & sleeves (wide sleeves, gold cuff)
yc=1.0; h=0.34
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("cp_shoulder_R",C,1.52,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=4.0,cnt=32),"robe","RightUpperArm",thick=0.04,bevel=0,sub=1)
F(tube("cp_upsleeve_R",C,1.5,0,rng(-0.05,1.0,6),lambda y:0.6,lambda y:0.6,n=6.0,cnt=32),"robe","RightUpperArm",thick=0.03,bevel=0,sub=1)
F(tube("cp_sleeve_R",C,1.5,0,rng(-1.15,0.0,7),lambda y:lerp(0.86,0.62,sm((y+1.15)/1.0)),lambda y:lerp(0.84,0.62,sm((y+1.15)/1.0)),n=4.0,cnt=32,
       deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t))*sm((-0.6-y)/0.55),z)),"robe","RightLowerArm",thick=0.035,bevel=0,sub=1)
F(tube("cp_sleeve_cuff_R",C,1.5,0,[-1.18,-1.06],lambda y:0.87,lambda y:0.85,n=4.0,cnt=32,deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t)),z)),"trimc","RightLowerArm",thick=0.035,bevel=0,sub=1)
# skirt per leg (long to feet)
def flap(name, side, y0, y1, w0, w1, attach, role):
    return F(tube(name,C,0.5*side,0,rng(y0,y1,6),lambda y:lerp(w0,w1,(y0-y)/(y0-y1)),lambda y:lerp(w0,w1,(y0-y)/(y0-y1)),n=3.0,cnt=36,
        deform=lambda x,y,z,t,yy:(x+(0.06*side)*((y0-y)/(y0-y1)),y,z)),role,attach,thick=0.035,bevel=0,sub=1)
flap("cp_skirt_up_R",1,-0.6,-2.0,0.66,0.78,"RightUpperLeg","robe")
flap("cp_skirt_lo_R",1,-1.92,-3.45,0.78,0.94,"RightLowerLeg","robe")
flap("cp_skirt_hem_R",1,-3.3,-3.47,0.945,0.95,"RightLowerLeg","trimc")
# rope belt with knot + hanging cords
F(tube("cp_belt",C,0,0,rng(-0.74,-0.3,4),lambda y:1.15,lambda y:0.67,n=5.0,cnt=48),"trimc","LowerTorso",thick=0.03,bevel=0,sub=1)
for i,dx in enumerate((-0.05,0.12)):
    pts=[(0.62+dx,lerp(-0.6,-1.7-0.15*i,t),-0.72-0.04*t) for t in rng(0,1,6)]
    strip(f"cp_cord{i+1}",pts,0.07,"trimc","LowerTorso",thick=0.06)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=0.11,matrix=Matrix.Translation(rb(0.62,-0.6,-0.74)))
F(new_obj("cp_knot",bm,C),"trimc","LowerTorso",thick=0,bevel=0,sub=0)
# prayer book? no: small censer-free pouch on left hip
bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(rb(-1.2,-0.85,0.0))@Matrix.Diagonal((0.18,0.5,0.42,1)).to_4x4())
F(new_obj("cp_pouch",bm,C),"leather","LowerTorso",thick=0,bevel=0.06,sub=1)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.08,radius2=0.08,depth=0.04,matrix=Matrix.Translation(rb(-1.3,-0.8,0.0))@Matrix.Rotation(math.radians(90),4,'Y'))
F(new_obj("cp_pouch_clasp",bm,C),"gold","LowerTorso",thick=0,bevel=0.01,sub=0)

# ---------------- details ----------------
# embroidered gold hem: pipe + small suns
d_ring("cp_hempipe",C,0.56,0,-3.2,0.952,0.952,3.0,0.035,"gold","RightLowerLeg","_R",cnt=40,thick=0.0)
for k in range(10):
    tt=2*math.pi*k/10; x,z=on_ring(0.56,0,0.955,0.955,3.0,tt)
    d_star("cp_hemsuns",C,(x,-3.05,z),0.07,(x-0.56,0,z),"gold","RightLowerLeg","_R",points=6,inner=0.5,depth=0.02)
d_ring("cp_underskirt",C,0.56,0,-3.5,0.92,0.92,3.0,0.08,"stole","RightLowerLeg","_R",cnt=40,thick=0.03)
# sleeve embroidery
d_ring("cp_cuffpipe",C,1.5,0,-0.96,0.87,0.85,4.0,0.03,"gold","RightLowerArm","_R",cnt=32,thick=0.0,deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t)),z))
for k in range(8):
    tt=2*math.pi*k/8; x,z=on_ring(1.5,0,0.875,0.855,4.0,tt)
    d_stud("cp_cuffstuds",C,(x,-1.02-0.18*max(0,math.sin(tt)),z),0.035,"gold","RightLowerArm","_R",squash=0.5,axis=(x-1.5,0,z))
# shoulder clasp
d_disc("cp_shclasp",C,(1.52,1.36,-0.25),0.11,0.04,(0,0.6,-1),"gold","RightUpperArm","_R",seg=18)
d_stud("cp_shclasp",C,(1.52,1.38,-0.29),0.05,"gem","RightUpperArm","_R")
# stole: gold edge pipes and small sun studs down the front (swing with stole_lo)
for side,S in ((1,"_R"),):
    for dx in (-0.17,0.17):
        d_tube("cp_stole_lo_det",C,[(side*0.38+dx,y,-0.76-0.08*((-0.4-y)/1.9)) for y in [-0.42,-0.9,-1.4,-1.9,-2.25]],0.018,"gold","LowerTorso",S,cnt=5)
    for y in (-0.8,-1.25,-1.65):
        d_star("cp_stole_lo_det",C,(side*0.38,y,-0.775-0.08*((-0.4-y)/1.9)),0.065,(0,0,-1),"gold","LowerTorso",S,points=6,inner=0.5,depth=0.02)
    for k in range(5):
        d_tube("cp_stole_lo_det",C,[(side*0.38-0.16+0.08*k,-2.4,-0.94),(side*0.38-0.16+0.08*k,-2.58,-0.95)],0.014,"gold","LowerTorso",S,cnt=5)
# chain medallions on cowl and belt studs
for k in range(9):
    a=lerp(-0.8,0.8,k/8)
    d_stud("cp_chainbeads",C,(0.5*a,1.3-0.5*(1-a*a)**0.8,-0.68-0.02*(1-a*a)),0.035,"gold","UpperTorso")
for k in range(14):
    tt=2*math.pi*k/14; x,z=on_ring(0,0,1.16,0.68,5.0,tt)
    d_stud("cp_beltstuds",C,(x,-0.52,z),0.03,"gold","LowerTorso",squash=0.6,axis=(x,0,z))
# prayer beads hanging from the belt (left hip)
for k in range(12):
    t2=k/11; x=-0.85+0.2*math.sin(t2*math.pi); y=-0.6-0.9*math.sin(t2*math.pi*0.5)-0.05*k*0.2
    d_stud("cp_beads",C,(x,y,-0.74),0.04,"wood","LowerTorso")
d_disc("cp_beads",C,(-0.68,-1.6,-0.75),0.07,0.03,(0,0,-1),"gold","LowerTorso",seg=12)
# small book of hymns on a chain at the pouch, and a censer-free candle holder? keep tasteful: a little bell
d_box("cp_hymnal",C,(-1.24,-1.05,0.45),(0.14,0.36,0.3),"darkleather","LowerTorso",bevel=0.03)
d_box("cp_hymnal_gold",C,(-1.32,-1.05,0.45),(0.02,0.2,0.2),"gold","LowerTorso",bevel=0.0)
d_tube("cp_hymnal_gold",C,[(-1.24,-0.86,0.45),(-1.2,-0.7,0.35),(-1.15,-0.6,0.2)],0.015,"gold","LowerTorso",cnt=5)
# sun rays on the back of the cowl
d_star("cp_hood_back_det",C,(0,0.85,0.98),0.2,(0,0.15,1),"gold","UpperTorso",points=12,inner=0.55,depth=0.03)
d_stud("cp_hood_back_det",C,(0,0.85,1.01),0.055,"gem","UpperTorso")

# ---- pilgrim variant: drop stole/sun/chain/cowl, add travel mantle, hood, satchel, gourd, bedroll ----
DROP=("cp_stole","cp_sun","cp_chain","cp_cowl","cp_hood_back","cp_hymnal")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
# travel mantle (capelet over shoulders) with scalloped hem
ys=rng(0.82,1.3,5)+rng(1.36,1.62,6)
MA=lambda y: 2.22 if y<=1.3 else lerp(2.22,0.56,math.sin(math.pi/2*min(1,(y-1.3)/0.32))**1.6)
MB=lambda y: 0.98 if y<=1.3 else lerp(0.98,0.46,math.sin(math.pi/2*min(1,(y-1.3)/0.32))**1.6)
F(tube("cp_mantle",C,0,0,ys,MA,MB,n=2.6,cnt=64,deform=lambda x,y,z,t,yy:(x,y+0.05*math.cos(t*8)*max(0,(1.0-y)/0.18),z)),"stole","UpperTorso",thick=0.045,bevel=0,sub=1)
d_ring("cp_mantle_trim",C,0,0,0.8,2.23,0.99,2.6,0.05,"trimc","UpperTorso",cnt=64,thick=0.02)
for k in range(16):
    tt=2*math.pi*k/16; x,z=on_ring(0,0,2.24,1.0,2.6,tt)
    d_stud("cp_mantle_studs",C,(x,0.86,z),0.035,"gold","UpperTorso",squash=0.6,axis=(x,0,z))
# mantle clasp: two discs + chain
for sx in (-1,1): d_disc("cp_mclasp",C,(sx*0.22,1.42,-0.5),0.09,0.04,(0,0.2,-1),"gold","UpperTorso",seg=16)
d_tube("cp_mclasp",C,[(-0.2,1.4,-0.53),(0,1.34,-0.56),(0.2,1.4,-0.53)],0.018,"gold","UpperTorso",cnt=5)
# deep hood resting on the back over the mantle
bm=bmesh.new(); g=[]
for j in range(10):
    v=j/9; y=lerp(1.62,0.35,v); w=lerp(0.74,0.16,sm(v))
    g.append([bm.verts.new(rb(x,y,1.0+0.24*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,9)])
for j in range(9):
    for i in range(8): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("cp_hood",bm,C),"robe","UpperTorso",thick=0.05,bevel=0,sub=1)
d_tube("cp_hood_det",C,[(lerp(-0.74,-0.16,sm(v)),lerp(1.62,0.35,v),1.01) for v in rng(0,1,8)],0.025,"trimc","UpperTorso",cnt=6)
d_tube("cp_hood_det",C,[(lerp(0.74,0.16,sm(v)),lerp(1.62,0.35,v),1.01) for v in rng(0,1,8)],0.025,"trimc","UpperTorso",cnt=6)
d_tassel("cp_hood_det",C,(0,0.33,1.0),0.22,"trimc","UpperTorso") if "d_tassel" in globals() else None
# satchel strap across the chest, satchel on right hip
d_tube("cp_strap",C,[(-0.62,1.42,-0.6),(-0.2,0.95,-0.73),(0.35,0.3,-0.73),(0.85,-0.3,-0.7),(1.12,-0.55,-0.4)],0.045,"leather","UpperTorso",cnt=8)
d_tube("cp_strap",C,[(-0.62,1.42,-0.6),(-0.7,1.55,0.0),(-0.62,1.42,0.6),(-0.2,0.95,0.71),(0.35,0.3,0.71),(0.85,-0.3,0.68),(1.12,-0.55,0.4)],0.045,"leather","UpperTorso",cnt=8)
for p in ((-0.2,0.95,-0.76),(0.35,0.3,-0.76)): d_disc("cp_strapbuckle",C,p,0.07,0.03,(0,0,-1),"gold","UpperTorso",seg=4)
d_box("cp_satchel",C,(1.24,-0.95,0.0),(0.26,0.6,0.7),"leather","LowerTorso",bevel=0.06)
d_box("cp_satchel_flap",C,(1.39,-0.75,0.0),(0.05,0.34,0.72),"darkleather","LowerTorso",bevel=0.02)
d_disc("cp_satchel_m",C,(1.43,-0.88,0.0),0.06,0.03,(1,0,0),"gold","LowerTorso",seg=12)
for dz in (-0.25,0.25): d_tube("cp_satchel_m",C,[(1.38,-0.6,dz),(1.42,-0.85,dz)],0.014,"gold","LowerTorso",cnt=5)
# water gourd on left hip
d_stud("cp_gourd",C,(-1.25,-1.15,0.25),0.2,"wood","LowerTorso")
d_stud("cp_gourd",C,(-1.25,-0.85,0.25),0.13,"wood","LowerTorso")
d_disc("cp_gourd_c",C,(-1.25,-0.7,0.25),0.05,0.08,(0,1,0),"darkleather","LowerTorso",seg=10)
d_tube("cp_gourd_c",C,[(-1.18,-0.72,0.25),(-1.12,-0.6,0.2),(-1.1,-0.5,0.1)],0.014,"leather","LowerTorso",cnt=5)
# bedroll across the lower back, two straps
d_tube("cp_bedroll",C,[(-0.85,0.05,0.86),(0,0.05,0.9),(0.85,0.05,0.86)],0.19,"cloth3","UpperTorso",cnt=14)
for sx in (-0.5,0.5): d_ring("cp_bedroll_s",C,sx,0.88,0.05,0.2,0.2,2.0,0.06,"leather","UpperTorso",cnt=16,thick=0.02) if False else d_tube("cp_bedroll_s",C,[(sx,0.26,0.88),(sx,0.05,1.1),(sx,-0.16,0.88)],0.03,"leather","UpperTorso",cnt=6)
# carved wooden pendant on a cord
d_tube("cp_pendant",C,[(-0.42,1.34,-0.5),(-0.25,1.05,-0.66),(0,0.82,-0.7),(0.25,1.05,-0.66),(0.42,1.34,-0.5)],0.014,"darkleather","UpperTorso",cnt=5)
d_disc("cp_pendant_w",C,(0,0.68,-0.71),0.12,0.04,(0,0,-1),"wood","UpperTorso",seg=20)
d_star("cp_pendant_g",C,(0,0.68,-0.74),0.08,(0,0,-1),"gold","UpperTorso",points=8,inner=0.45,depth=0.015)
# robe patches with stitches
for (x,y,z,w,h) in ((-0.55,0.1,-0.635,0.3,0.28),(0.6,-0.1,0.635,0.28,0.32)):
    d_box("cp_patch",C,(x,y,z),(w,h,0.02),"cloth3","UpperTorso",bevel=0.0)
    for k in range(6):
        d_box("cp_stitch",C,(x-w/2+w*(k+0.5)/6,y+h/2,z+(-0.012 if z<0 else 0.012)),(0.02,0.06,0.01),"trimc","UpperTorso",bevel=0.0)
d_box("cp_patch_lo",C,(0.62,-2.6,-0.92),(0.3,0.3,0.02),"cloth3","RightLowerLeg","_R",bevel=0.0) if True else None
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
for o in coll(C).objects:
    o["role"]=EXPORT_ROLE.get(o["role"],o["role"])
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
