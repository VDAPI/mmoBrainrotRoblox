
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="NpcDress"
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
F(tube("nd_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"robe","UpperTorso",thick=0.04,bevel=0,sub=1)
# cowl: hood lying down on shoulders/back, soft roll around the neck
def cowl_r(y): return lerp(0.95,0.7,sm((y-1.05)/0.5))
F(tube("nd_cowl",C,0,0.05,rng(1.05,1.6,6),lambda y:lerp(1.12,0.72,sm((y-1.05)/0.55)),lambda y:lerp(0.7,0.55,sm((y-1.05)/0.55)),n=3.0,cnt=48,
       deform=lambda x,y,z,t,yy:(x,y-0.1*max(0,-math.sin(t))*0,z+0.05)),"robe","UpperTorso",thick=0.05,bevel=0,sub=1)
# hood fold hanging at back
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(1.55,0.15,v); w=lerp(0.78,0.2,sm(v))
    g.append([bm.verts.new(rb(x,y,0.7+0.22*math.sin(v*math.pi*0.8+0.3)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(8):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nd_hood_back",bm,C),"robe","UpperTorso",thick=0.05,bevel=0,sub=1)
# stole: two strips from shoulders over front down to knees (UpperTorso part + LowerTorso part)
for side,S in ((1,"R"),):
    up=[(side*lerp(0.42,0.38,t),lerp(1.4,-0.35,t),-0.69-0.02*math.sin(t*3)) for t in rng(0,1,9)]
    up=[(side*0.45,1.42,-0.1),(side*0.45,1.45,-0.45)]+up
    strip(f"nd_stole_up_{S}",up,0.36,"stole","UpperTorso")
    lo=[(side*0.38,y,-0.75-0.08*((-0.4-y)/1.9)) for y in rng(-0.4,-2.3,8)]
    strip(f"nd_stole_lo_{S}",lo,0.36,"stole","LowerTorso")
    strip(f"nd_stole_end_{S}",[(side*0.38,-2.26,-0.92),(side*0.38,-2.4,-0.935)],0.4,"gold","LowerTorso",thick=0.04)
    # sun emblem on stole end
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.12,radius2=0.12,depth=0.04,matrix=Matrix.Translation(rb(side*0.38,-2.0,-0.94))@Matrix.Rotation(math.radians(90),4,'X'))
    F(new_obj(f"nd_stole_sun_{S}",bm,C),"gold","LowerTorso",thick=0,bevel=0.01,sub=0)
    strip(f"nd_stole_back_{S}",[(side*0.5,1.42,0.1),(side*0.5,1.32,0.69),(side*0.5,0.4,0.72),(side*0.5,-0.3,0.72)],0.36,"stole","UpperTorso")
# sun medallion on chest: disc + 12 rays + gem
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=0.2,radius2=0.2,depth=0.05,matrix=Matrix.Translation(rb(0,0.75,-0.7))@Matrix.Rotation(math.radians(90),4,'X'))
F(new_obj("nd_sun",bm,C),"gold","UpperTorso",thick=0,bevel=0.015,sub=0)
bm=bmesh.new()
for i in range(12):
    a=i*math.pi/6; L=0.36 if i%2==0 else 0.29
    v1=bm.verts.new(rb(0.2*math.cos(a+0.12),0.75+0.2*math.sin(a+0.12),-0.69)); v2=bm.verts.new(rb(0.2*math.cos(a-0.12),0.75+0.2*math.sin(a-0.12),-0.69)); v3=bm.verts.new(rb(L*math.cos(a),0.75+L*math.sin(a),-0.69))
    bm.faces.new((v1,v2,v3))
F(new_obj("nd_sun_rays",bm,C),"gold","UpperTorso",thick=0.04,bevel=0,sub=0)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=0.1,matrix=Matrix.Translation(rb(0,0.75,-0.73)))
F(new_obj("nd_sun_gem",bm,C),"gem","UpperTorso",thick=0,bevel=0,sub=0)
# medallion chain
bm=bmesh.new(); pts=[]
for i in range(15):
    t=i/14; a=lerp(-1,1,t); pts.append(rb(0.5*a,1.3-0.5*(1-a*a)**0.8,-0.66-0.02*(1-a*a)))
curve=bpy.data.curves.new("nd_chain_c","CURVE"); curve.dimensions='3D'; sp=curve.splines.new('POLY'); sp.points.add(len(pts)-1)
for p,q in zip(sp.points,pts): p.co=(q[0],q[1],q[2],1)
curve.bevel_depth=0.025; curve.bevel_resolution=2
co=bpy.data.objects.new("nd_chain_tmp",curve); coll(C).objects.link(co)
bpy.context.view_layer.objects.active=co
me=bpy.data.meshes.new_from_object(co.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(co); bpy.data.curves.remove(curve)
o=bpy.data.objects.new("nd_chain",me); coll(C).objects.link(o)
F(o,"gold","UpperTorso",thick=0,bevel=0,sub=0)
# shoulders & sleeves (wide sleeves, gold cuff)
yc=1.0; h=0.34
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("nd_shoulder_R",C,1.52,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=4.0,cnt=32),"robe","RightUpperArm",thick=0.04,bevel=0,sub=1)
F(tube("nd_upsleeve_R",C,1.5,0,rng(-0.05,1.0,6),lambda y:0.6,lambda y:0.6,n=6.0,cnt=32),"robe","RightUpperArm",thick=0.03,bevel=0,sub=1)
F(tube("nd_sleeve_R",C,1.5,0,rng(-1.15,0.0,7),lambda y:lerp(0.86,0.62,sm((y+1.15)/1.0)),lambda y:lerp(0.84,0.62,sm((y+1.15)/1.0)),n=4.0,cnt=32,
       deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t))*sm((-0.6-y)/0.55),z)),"robe","RightLowerArm",thick=0.035,bevel=0,sub=1)
F(tube("nd_sleeve_cuff_R",C,1.5,0,[-1.18,-1.06],lambda y:0.87,lambda y:0.85,n=4.0,cnt=32,deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t)),z)),"trimc","RightLowerArm",thick=0.035,bevel=0,sub=1)
# skirt per leg (long to feet)
def flap(name, side, y0, y1, w0, w1, attach, role):
    return F(tube(name,C,0.5*side,0,rng(y0,y1,6),lambda y:lerp(w0,w1,(y0-y)/(y0-y1)),lambda y:lerp(w0,w1,(y0-y)/(y0-y1)),n=3.0,cnt=36,
        deform=lambda x,y,z,t,yy:(x+(0.06*side)*((y0-y)/(y0-y1)),y,z)),role,attach,thick=0.035,bevel=0,sub=1)
flap("nd_skirt_up_R",1,-0.6,-2.0,0.66,0.78,"RightUpperLeg","robe")
flap("nd_skirt_lo_R",1,-1.92,-3.45,0.78,0.94,"RightLowerLeg","robe")
flap("nd_skirt_hem_R",1,-3.3,-3.47,0.945,0.95,"RightLowerLeg","trimc")
# rope belt with knot + hanging cords
F(tube("nd_belt",C,0,0,rng(-0.74,-0.3,4),lambda y:1.15,lambda y:0.67,n=5.0,cnt=48),"trimc","LowerTorso",thick=0.03,bevel=0,sub=1)
for i,dx in enumerate((-0.05,0.12)):
    pts=[(0.62+dx,lerp(-0.6,-1.7-0.15*i,t),-0.72-0.04*t) for t in rng(0,1,6)]
    strip(f"nd_cord{i+1}",pts,0.07,"trimc","LowerTorso",thick=0.06)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=0.11,matrix=Matrix.Translation(rb(0.62,-0.6,-0.74)))
F(new_obj("nd_knot",bm,C),"trimc","LowerTorso",thick=0,bevel=0,sub=0)
# prayer book? no: small censer-free pouch on left hip
bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(rb(-1.2,-0.85,0.0))@Matrix.Diagonal((0.18,0.5,0.42,1)).to_4x4())
F(new_obj("nd_pouch",bm,C),"leather","LowerTorso",thick=0,bevel=0.06,sub=1)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.08,radius2=0.08,depth=0.04,matrix=Matrix.Translation(rb(-1.3,-0.8,0.0))@Matrix.Rotation(math.radians(90),4,'Y'))
F(new_obj("nd_pouch_clasp",bm,C),"gold","LowerTorso",thick=0,bevel=0.01,sub=0)

# ---------------- details ----------------
# embroidered gold hem: pipe + small suns
d_ring("nd_hempipe",C,0.56,0,-3.2,0.952,0.952,3.0,0.035,"gold","RightLowerLeg","_R",cnt=40,thick=0.0)
for k in range(10):
    tt=2*math.pi*k/10; x,z=on_ring(0.56,0,0.955,0.955,3.0,tt)
    d_star("nd_hemsuns",C,(x,-3.05,z),0.07,(x-0.56,0,z),"gold","RightLowerLeg","_R",points=6,inner=0.5,depth=0.02)
d_ring("nd_underskirt",C,0.56,0,-3.5,0.92,0.92,3.0,0.08,"stole","RightLowerLeg","_R",cnt=40,thick=0.03)
# sleeve embroidery
d_ring("nd_cuffpipe",C,1.5,0,-0.96,0.87,0.85,4.0,0.03,"gold","RightLowerArm","_R",cnt=32,thick=0.0,deform=lambda x,y,z,t,yy:(x,y-0.18*max(0,math.sin(t)),z))
for k in range(8):
    tt=2*math.pi*k/8; x,z=on_ring(1.5,0,0.875,0.855,4.0,tt)
    d_stud("nd_cuffstuds",C,(x,-1.02-0.18*max(0,math.sin(tt)),z),0.035,"gold","RightLowerArm","_R",squash=0.5,axis=(x-1.5,0,z))
# shoulder clasp
d_disc("nd_shclasp",C,(1.52,1.36,-0.25),0.11,0.04,(0,0.6,-1),"gold","RightUpperArm","_R",seg=18)
d_stud("nd_shclasp",C,(1.52,1.38,-0.29),0.05,"gem","RightUpperArm","_R")
# stole: gold edge pipes and small sun studs down the front (swing with stole_lo)
for side,S in ((1,"_R"),):
    for dx in (-0.17,0.17):
        d_tube("nd_stole_lo_det",C,[(side*0.38+dx,y,-0.76-0.08*((-0.4-y)/1.9)) for y in [-0.42,-0.9,-1.4,-1.9,-2.25]],0.018,"gold","LowerTorso",S,cnt=5)
    for y in (-0.8,-1.25,-1.65):
        d_star("nd_stole_lo_det",C,(side*0.38,y,-0.775-0.08*((-0.4-y)/1.9)),0.065,(0,0,-1),"gold","LowerTorso",S,points=6,inner=0.5,depth=0.02)
    for k in range(5):
        d_tube("nd_stole_lo_det",C,[(side*0.38-0.16+0.08*k,-2.4,-0.94),(side*0.38-0.16+0.08*k,-2.58,-0.95)],0.014,"gold","LowerTorso",S,cnt=5)
# chain medallions on cowl and belt studs
for k in range(9):
    a=lerp(-0.8,0.8,k/8)
    d_stud("nd_chainbeads",C,(0.5*a,1.3-0.5*(1-a*a)**0.8,-0.68-0.02*(1-a*a)),0.035,"gold","UpperTorso")
for k in range(14):
    tt=2*math.pi*k/14; x,z=on_ring(0,0,1.16,0.68,5.0,tt)
    d_stud("nd_beltstuds",C,(x,-0.52,z),0.03,"gold","LowerTorso",squash=0.6,axis=(x,0,z))
# prayer beads hanging from the belt (left hip)
for k in range(12):
    t2=k/11; x=-0.85+0.2*math.sin(t2*math.pi); y=-0.6-0.9*math.sin(t2*math.pi*0.5)-0.05*k*0.2
    d_stud("nd_beads",C,(x,y,-0.74),0.04,"wood","LowerTorso")
d_disc("nd_beads",C,(-0.68,-1.6,-0.75),0.07,0.03,(0,0,-1),"gold","LowerTorso",seg=12)
# small book of hymns on a chain at the pouch, and a censer-free candle holder? keep tasteful: a little bell
d_box("nd_hymnal",C,(-1.24,-1.05,0.45),(0.14,0.36,0.3),"darkleather","LowerTorso",bevel=0.03)
d_box("nd_hymnal_gold",C,(-1.32,-1.05,0.45),(0.02,0.2,0.2),"gold","LowerTorso",bevel=0.0)
d_tube("nd_hymnal_gold",C,[(-1.24,-0.86,0.45),(-1.2,-0.7,0.35),(-1.15,-0.6,0.2)],0.015,"gold","LowerTorso",cnt=5)
# sun rays on the back of the cowl
d_star("nd_hood_back_det",C,(0,0.85,0.98),0.2,(0,0.15,1),"gold","UpperTorso",points=12,inner=0.55,depth=0.03)
d_stud("nd_hood_back_det",C,(0,0.85,1.01),0.055,"gem","UpperTorso")

# ---- townswoman's dress: laced bodice, apron, shawl, linen coif ----
DROP=("nd_stole","nd_sun","nd_chain","nd_cowl","nd_hood_back","nd_hymnal","nd_beads","nd_cord","nd_knot","nd_hemsuns","nd_shclasp","nd_beltstuds","nd_belt","nd_hempipe","nd_cuffstuds","nd_cuffpipe")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
# laced bodice
F(tube("nd_bodice",C,0,0,rng(-0.36,0.95,7),lambda y:lerp(1.16,1.18,(y+0.36)/1.31),lambda y:lerp(0.68,0.72,(y+0.36)/1.31),n=5.0,cnt=56,
     deform=lambda x,y,z,t,yy:(x,y+0.12*max(0,-math.sin(t))*sm((y-0.6)/0.35)*0+0.0,z)),"stole","UpperTorso",thick=0.045,bevel=0,sub=1)
d_ring("nd_bodicetrim",C,0,0,0.95,1.19,0.73,5.0,0.035,"trimc","UpperTorso",cnt=56,thick=0.0)
for k in range(6):
    y=0.82-0.21*k
    d_tube("nd_lacing",C,[(-0.14,y,-0.74),(0.14,y-0.12,-0.745)],0.016,"darkleather","UpperTorso",cnt=4)
    d_tube("nd_lacing",C,[(0.14,y,-0.74),(-0.14,y-0.12,-0.745)],0.016,"darkleather","UpperTorso",cnt=4)
    for sx in (-1,1): d_disc("nd_eyelets",C,(sx*0.15,y,-0.735),0.025,0.02,(0,0,-1),"metal","UpperTorso",seg=8)
# apron (front, swings) with ties
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(-0.4,-2.9,v); w=lerp(0.62,0.78,v)
    g.append([bm.verts.new(rb(x,y,-(0.8+0.16*v)-0.03*(1-(x/w)**2)+0.02*math.sin(x*8)*v)) for x in rng(-w,w,9)])
for j in range(8):
    for i in range(8): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nd_apron",bm,C),"trimc","LowerTorso",thick=0.03,bevel=0,sub=1)
d_tube("nd_apron_det",C,[(x,-2.9,-(0.96+0.02)+0.02*math.sin(x*8)) for x in rng(-0.78,0.78,9)],0.02,"robe","LowerTorso",cnt=5)
d_box("nd_apron_det",C,(0.28,-1.35,-0.9),(0.3,0.28,0.02),"robe","LowerTorso",bevel=0.0)
F(tube("nd_apronband",C,0,0,rng(-0.5,-0.34,3),lambda y:1.18,lambda y:0.73,n=5.0,cnt=48),"trimc","LowerTorso",thick=0.03,bevel=0,sub=1)
for k,dx in enumerate((-0.08,0.08)):
    d_tube("nd_bow",C,[(dx,-0.45,0.76),(dx*3,-0.75-0.1*k,0.8)],0.035,"trimc","LowerTorso",cnt=5)
d_stud("nd_bow",C,(0,-0.43,0.77),0.07,"trimc","LowerTorso")
# shawl: triangle on the back, wrapped ends crossing at the chest
bm=bmesh.new(); g=[]
for j in range(7):
    v=j/6; y=lerp(1.42,0.0,v); w=lerp(1.15,0.08,v)
    g.append([bm.verts.new(rb(x,y,0.72+0.1*v+0.04*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,9)])
for j in range(6):
    for i in range(8): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nd_shawl",bm,C),"robe","UpperTorso",thick=0.035,bevel=0,sub=1)
for sx in (-1,1):
    d_tube("nd_shawlwrap",C,[(sx*1.0,1.42,0.3),(sx*0.9,1.42,-0.4),(sx*0.45,1.0,-0.8),(-sx*0.15,0.6,-0.83)],0.08,"robe","UpperTorso",cnt=8)
for k in range(9):
    x=lerp(-1.0,1.0,k/8); y=1.42-1.42*(abs(x)<0.1)*0
    d_tube("nd_fringe",C,[(x*(1-abs(k-4)/4*0.0),lerp(1.4,0.0,1-abs(x)),0.8),(x,lerp(1.4,0.0,1-abs(x))-0.12,0.81)],0.012,"trimc","UpperTorso",cnt=4)
# linen headscarf: a cap over the crown, a flap down the back of the head, knot at the nape
F(tube("nd_coifcap",C,0,0.02,rng(1.98,2.52,7),lambda y:0.7*math.sqrt(max(0.03,1-((y-1.98)/0.56)**2))+0.01,lambda y:0.7*math.sqrt(max(0.03,1-((y-1.98)/0.56)**2))+0.01,n=3.2,cnt=48),"trimc","Head",thick=0.035,bevel=0,sub=1)
d_ring("nd_coifedge",C,0,0.02,1.99,0.715,0.715,3.2,0.05,"robe","Head",cnt=48,thick=0.0)
bm=bmesh.new(); g=[]
for j in range(6):
    v=j/5; y=lerp(2.05,1.3,v); w=lerp(0.66,0.12,v)
    g.append([bm.verts.new(rb(x,y,0.7+0.06*v+0.03*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,7)])
for j in range(5):
    for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("nd_coifflap",bm,C),"trimc","Head",thick=0.03,bevel=0,sub=1)
d_stud("nd_coifknot",C,(0,1.62,0.8),0.08,"trimc","Head")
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
