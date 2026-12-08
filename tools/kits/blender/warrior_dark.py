
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="WarriorDark"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
def lerp(a,b,t): return a+(b-a)*t
def sm(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def rng(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
LIST=[]
def F(o,role,attach,**k):
    finish(o,role,attach,**k); LIST.append(o.name); return o
def M(name,newname,attach):
    c=mirror_x(bpy.data.objects[name],newname,attach); LIST.append(c.name); return c
# cuirass
ys=rng(-0.32,1.2,14)+[1.25,1.29,1.32,1.335]
def A(y): return lerp(0.99,1.08,sm((y+0.3)/1.1)) if y<=1.2 else lerp(1.08,0.5,sm((y-1.2)/0.135))
def B(y): return lerp(0.56,0.6,sm((y+0.3)/1.0)) if y<=1.2 else lerp(0.6,0.36,sm((y-1.2)/0.135))
def D(x,y,z,t,yy):
    if z<0:
        z-= 0.10*math.exp(-((y-0.75)/0.45)**2)*(1-min(1,abs(x)/1.1)**2)
        z-= 0.04*math.exp(-x*x/0.03)*sm((y+0.2)/0.6)
    return x,y,z
F(tube("wd_cuirass",C,0,0,ys,A,B,n=3.2,cnt=40,deform=D),"metal","UpperTorso",thick=0.05,bevel=0,sub=1)
for i in range(3):
    y0=-0.18-0.15*i
    F(tube(f"wd_lame{i+1}",C,0,0,rng(y0,y0+0.16,3),lambda y,i=i:1.10+0.015*i,lambda y,i=i:0.63+0.015*i,n=3.2,cnt=40,
          deform=lambda x,y,z,t,yy,y0=y0:(x,y,z-0.015*math.sin((y-y0)/0.16*math.pi))),"metal","UpperTorso" if i==0 else "LowerTorso",thick=0.04,bevel=0,sub=1)
F(tube("wd_trim_waist",C,0,0,[-0.34,-0.30],lambda y:1.095,lambda y:0.615,n=3.2,cnt=40),"gold","UpperTorso",thick=0.03,bevel=0,sub=1)
F(tube("wd_gorget",C,0,0,rng(1.3,1.5,4),lambda y:lerp(0.56,0.48,(y-1.3)/0.2),lambda y:lerp(0.4,0.36,(y-1.3)/0.2),n=2.6,cnt=32),"steel","UpperTorso",thick=0.04,bevel=0,sub=1)
F(tube("wd_gorget_trim",C,0,0,[1.48,1.52],lambda y:0.5,lambda y:0.37,n=2.6,cnt=32),"gold","UpperTorso",thick=0.03,bevel=0,sub=1)
# emblem
bm=bmesh.new(); vs=[bm.verts.new(rb(x,y,-0.80)) for x,y in [(0,1.08),(0.24,0.8),(0,0.40),(-0.24,0.8)]]; bm.faces.new(vs)
F(new_obj("wd_emblem",bm,C),"gold","UpperTorso",thick=0.06,bevel=0.02,sub=0,smooth=False)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=0.08,matrix=Matrix.Translation(rb(0,0.78,-0.86)))
F(new_obj("wd_emblem_gem",bm,C),"gem","UpperTorso",thick=0,bevel=0,sub=0)
# pauldrons
yc=1.05; h=0.42
ys=[yc+h*math.sin(math.pi/2*i/8)*0.985 for i in range(9)]
RA=lambda y:0.7*math.sqrt(max(0.0001,1-((y-yc)/h)**2)); RB=lambda y:0.64*math.sqrt(max(0.0001,1-((y-yc)/h)**2))
Dd=lambda x,y,z,t,yy:(x,y-0.06*max(0,math.cos(t))*(1-(y-yc)/h),z)
F(tube("wd_pauldron_R",C,1.55,0,ys,RA,RB,n=2.3,cnt=36,deform=Dd),"metal","RightUpperArm",thick=0.045,bevel=0,sub=1)
F(tube("wd_pauldron_trim_R",C,1.55,0,[yc-0.06,yc-0.02],lambda y:0.74,lambda y:0.68,n=2.3,cnt=36,deform=Dd),"gold","RightUpperArm",thick=0.03,bevel=0,sub=1)
for i in range(3):
    top=yc-0.07-0.16*i
    F(tube(f"wd_plame{i+1}_R",C,1.55,0,rng(top,top-0.18,3),lambda y,i=i:0.72-0.04*i,lambda y,i=i:0.66-0.04*i,n=2.3,cnt=26,
          deform=lambda x,y,z,t,yy,top=top:(x+0.03*(top-y),y,z),a0=-1.9,a1=1.9,closed=False),"metal","RightUpperArm",thick=0.035,bevel=0,sub=1)
top=yc-0.07-0.32
F(tube("wd_plametrim_R",C,1.55,0,[top-0.19,top-0.16],lambda y:0.65,lambda y:0.59,n=2.3,cnt=26,deform=lambda x,y,z,t,yy:(x+0.03*(top-y),y,z),a0=-1.9,a1=1.9,closed=False),"gold","RightUpperArm",thick=0.03,bevel=0,sub=1)
bm=bmesh.new()
for k in range(5):
    t=-1.1+k*0.55; bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=5,radius=0.035,matrix=Matrix.Translation(rb(1.55+0.73*math.cos(t),yc+0.03,0.67*math.sin(t))))
F(new_obj("wd_rivets_R",bm,C),"gold","RightUpperArm",thick=0,bevel=0,sub=0)
F(tube("wd_rerebrace_R",C,1.5,0,rng(0.12,0.57,4),lambda y:0.54,lambda y:0.54,n=3.0,cnt=28),"steel","RightUpperArm",thick=0.035,bevel=0,sub=1)
# arms
F(tube("wd_vambrace_R",C,1.5,0,rng(-0.93,0.0,7),lambda y:lerp(0.53,0.57,sm((y+0.9)/0.9)),lambda y:lerp(0.53,0.57,sm((y+0.9)/0.9)),n=3.0,cnt=28,
   deform=lambda x,y,z,t,yy:(x+0.03*math.exp(-((y+0.4)/0.25)**2)*max(0,math.cos(t)),y,z)),"metal","RightLowerArm",thick=0.04,bevel=0,sub=1)
F(tube("wd_vtrim1_R",C,1.5,0,[0.0,0.05],lambda y:0.585,lambda y:0.585,n=3.0,cnt=28),"gold","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("wd_vtrim2_R",C,1.5,0,[-0.97,-0.92],lambda y:0.555,lambda y:0.555,n=3.0,cnt=28),"gold","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("wd_cuff_R",C,1.5,0,rng(-1.0,-1.2,3),lambda y:lerp(0.56,0.62,(-1.0-y)/0.2),lambda y:lerp(0.56,0.62,(-1.0-y)/0.2),n=3.0,cnt=28),"dark","RightHand",thick=0.035,bevel=0,sub=1)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=0.3,matrix=Matrix.Translation(rb(1.72,0.02,0.18))@Matrix.Diagonal((0.55,1,1,1)).to_4x4())
F(new_obj("wd_couter_R",bm,C),"steel","RightLowerArm",thick=0,bevel=0,sub=1)
# legs
Dg=lambda x,y,z,t,yy:(x,y,z-0.05*math.exp(-((x-0.5)/0.18)**2)*sm((y+3.1)/1.0) if z<0 else z)
F(tube("wd_greave_R",C,0.5,0,rng(-3.12,-1.97,8),lambda y:lerp(0.52,0.56,sm((y+3.1)/1.1)),lambda y:lerp(0.53,0.57,sm((y+3.1)/1.1)),n=3.0,cnt=28,deform=Dg),"metal","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("wd_gtrim_R",C,0.5,0,[-1.99,-1.94],lambda y:0.575,lambda y:0.585,n=3.0,cnt=28),"gold","RightLowerLeg",thick=0.03,bevel=0,sub=1)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=0.3,matrix=Matrix.Translation(rb(0.5,-1.92,-0.5))@Matrix.Diagonal((1,0.6,1.05,1)).to_4x4())
F(new_obj("wd_poleyn_R",bm,C),"steel","RightLowerLeg",thick=0,bevel=0,sub=1)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=6,radius=0.07,matrix=Matrix.Translation(rb(0.5,-1.92,-0.68)))
F(new_obj("wd_pstud_R",bm,C),"gold","RightLowerLeg",thick=0,bevel=0,sub=0)
F(tube("wd_sabaton_R",C,0.5,-0.08,rng(-3.45,-3.13,4),lambda y:0.55,lambda y:lerp(0.66,0.56,sm((y+3.45)/0.32)),n=2.6,cnt=28),"dark","RightFoot",thick=0.04,bevel=0,sub=1)
for side in (1,-1):
    S="R" if side>0 else "L"; leg=("Right" if side>0 else "Left")+"UpperLeg"
    a0=(math.pi/2+0.25) if side>0 else (math.pi/2-0.25); a1=(2*math.pi+0.5) if side>0 else (-math.pi-0.5)
    for i in range(3):
        top=-0.68-0.2*i
        F(tube(f"wd_tasset{i+1}_{S}",C,0.5*side,0,rng(top,top-0.24,3),lambda y,i=i:0.58+0.02*i,lambda y,i=i:0.6+0.02*i,n=2.8,cnt=24,a0=a0,a1=a1,closed=False,
               deform=lambda x,y,z,t,yy,top=top:(x,y,z-0.03*(top-y))),"metal",leg,thick=0.035,bevel=0,sub=1)
    F(tube(f"wd_ttrim_{S}",C,0.5*side,0,[-1.36,-1.32],lambda y:0.63,lambda y:0.65,n=2.8,cnt=24,a0=a0,a1=a1,closed=False,deform=lambda x,y,z,t,yy:(x,y,z-0.03*(-0.68-y))),"gold",leg,thick=0.03,bevel=0,sub=1)
# belt
F(tube("wd_belt",C,0,0,rng(-0.72,-0.48,3),lambda y:1.075,lambda y:0.585,n=3.2,cnt=40),"darkleather","LowerTorso",thick=0.04,bevel=0,sub=1)
bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(rb(0,-0.6,-0.64))@Matrix.Diagonal((0.36,0.06,0.3,1)).to_4x4())
F(new_obj("wd_buckle",bm,C),"gold","LowerTorso",thick=0,bevel=0.025,sub=1)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=7,radius=0.07,matrix=Matrix.Translation(rb(0,-0.6,-0.68)))
F(new_obj("wd_buckle_gem",bm,C),"gem","LowerTorso",thick=0,bevel=0,sub=0)
# cape
def capez(u,v): return 0.72+0.06*math.sin(u*math.pi)+v*v*0.55+0.07*v*math.sin(u*math.pi*5.0+0.4)*(0.4+v)
def cape(name,v0,v1,nx,ny,role,thick,off=0.0):
    bm=bmesh.new(); g=[]
    for j in range(ny+1):
        v=lerp(v0,v1,j/ny); y=lerp(1.28,-2.85,v); half=lerp(1.0,1.45,sm(v*1.2))
        g.append([bm.verts.new(rb(lerp(-half,half,i/nx),y,capez(i/nx,v)+off)) for i in range(nx+1)])
    for j in range(ny):
        for i in range(nx): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    return F(new_obj(name,bm,C),role,"UpperTorso",thick=thick,bevel=0,sub=1)
cape("wd_cape",0,1,20,18,"cloth",0.035)
cape("wd_cape_hem",0.975,1.0,40,1,"gold",0.045,-0.004)
for side in (1,-1):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.16,radius2=0.13,depth=0.06,matrix=Matrix.Translation(rb(0.72*side,1.12,-0.62))@Matrix.Rotation(math.radians(90),4,'X'))
    F(new_obj("wd_clasp_"+("R" if side>0 else "L"),bm,C),"gold","UpperTorso",thick=0,bevel=0.01,sub=1)
F(tube("wd_cape_collar",C,0,0.05,rng(1.26,1.36,3),lambda y:1.0,lambda y:0.6,n=2.6,cnt=28,a0=-0.25,a1=math.pi+0.25,closed=False),"cloth","UpperTorso",thick=0.06,bevel=0,sub=1)

# ---------------- details ----------------
for (y,a,b) in ((-0.1,1.11,0.645),(-0.25,1.13,0.665),(-0.4,1.14,0.685)):
    for k in range(18):
        tt=2*math.pi*k/18; x,z=on_ring(0,0,a,b,5.0,tt)
        d_stud("wd_lamerivets" if y>-0.2 else "wd_lamerivets_lo",C,(x,y,z),0.025,"gold","UpperTorso" if y>-0.2 else "LowerTorso",squash=0.6,axis=(x,0,z))
d_tube("wd_ridge",C,[(0,-0.3,-0.69),(0,0.0,-0.75),(0,0.38,-0.79)],0.035,"steel","UpperTorso",cnt=8)
for sx in (-1,1):
    d_tube("wd_fluting",C,[(sx*0.35,0.2,-0.72),(sx*0.55,0.6,-0.7),(sx*0.7,1.05,-0.64)],0.018,"gold","UpperTorso",cnt=6)
    d_tube("wd_fluting",C,[(sx*0.3,-0.1,-0.7),(sx*0.75,0.1,-0.67),(sx*0.95,0.35,-0.58)],0.016,"gold","UpperTorso",cnt=6)
# gauntlets: back plate, finger lames, knuckle studs
d_box("wd_gauntlet",C,(1.5,-1.12,0.0),(1.08,0.34,1.06),"metal","RightHand","_R",bevel=0.06)
for k in range(3):
    d_box("wd_glame",C,(1.5,-1.22-0.02*k,-0.45-0.07*k),(1.0-0.05*k,0.12,0.1),"steel","RightHand","_R",bevel=0.02)
for k in range(4):
    d_stud("wd_knuckles",C,(1.17+0.22*k,-1.02,-0.55),0.05,"gold","RightHand","_R")
# pauldron ridge and spikes
d_tube("wd_pridge",C,[(1.62,1.38,-0.55),(1.62,1.5,-0.25),(1.62,1.53,0.0),(1.62,1.5,0.25),(1.62,1.38,0.55)],0.04,"steel","RightUpperArm","_R",cnt=8)
# greave: rivet column, knee wing
for k in range(5):
    d_stud("wd_grivets",C,(0.5,-2.35-0.16*k,-0.6),0.03,"gold","RightLowerLeg","_R",squash=0.6,axis=(0,0,-1))
d_disc("wd_kneewing",C,(1.07,-1.95,-0.2),0.22,0.04,(1,0,-0.3),"steel","RightLowerLeg","_R",seg=16)
d_stud("wd_kneewing",C,(1.1,-1.95,-0.21),0.05,"gold","RightLowerLeg","_R")
# sabaton toe rivets and heel spur
for k in range(3):
    d_stud("wd_toerivets",C,(0.35+0.15*k,-3.18,-0.72),0.025,"gold","RightFoot","_R")
d_tube("wd_spur",C,[(0.5,-3.25,0.6),(0.5,-3.27,0.78)],0.025,"gold","RightFoot","_R",cnt=6)
d_star("wd_spur",C,(0.5,-3.27,0.84),0.07,(1,0,0),"gold","RightFoot","_R",points=6,inner=0.4,depth=0.02)
# dagger at the left hip
d_box("wd_dagger",C,(-1.17,-1.05,-0.05),(0.12,0.75,0.2),"darkleather","LowerTorso",rot=(0,0,8),bevel=0.04)
d_box("wd_dagger_m",C,(-1.15,-0.62,-0.05),(0.08,0.06,0.32),"gold","LowerTorso",bevel=0.01)
d_tube("wd_dagger_w",C,[(-1.15,-0.58,-0.05),(-1.15,-0.35,-0.05)],0.04,"wood","LowerTorso",cnt=8)
d_stud("wd_dagger_m",C,(-1.15,-0.31,-0.05),0.055,"gold","LowerTorso")
for y in (-0.85,-1.2):
    d_box("wd_dagger_m",C,(-1.17,y,-0.05),(0.14,0.04,0.22),"gold","LowerTorso",bevel=0)
# heraldic star on the cape (swings with the cape)
d_star("wd_cape_det",C,(0,0.1,0.98),0.38,(0,0.05,1),"gold","UpperTorso",points=8,inner=0.45,depth=0.035)
d_disc("wd_cape_det",C,(0,0.1,1.0),0.12,0.04,(0,0.05,1),"gold","UpperTorso",seg=16)

# ---- dark variant extras ----
for k,(x,y,z,dx,dy,dz,r) in enumerate(((1.55,1.45,-0.35,0.25,0.55,-0.1,0.09),(1.75,1.4,0.0,0.45,0.5,0.0,0.1),(1.55,1.45,0.35,0.25,0.55,0.1,0.09))):
    o=cone_obj=None
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=8,radius1=r,radius2=0.0,depth=math.sqrt(dx*dx+dy*dy+dz*dz))
    q=Vector((0,0,1)).rotation_difference(Vector(rb(dx,dy,dz)).normalized())
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb(x+dx/2,y+dy/2,z+dz/2))@q.to_matrix().to_4x4(),verts=bm.verts)
    _put(new_obj(_nm("wd_spikes","_R"),bm,C),"wd_spikes","steel","RightUpperArm","_R")
# extra layered plate on pauldrons
for k in range(2):
    d_ring("wd_player",C,1.55,0,0.82-0.16*k,0.72-0.02*k,0.7-0.02*k,3.0,0.12,"dark","RightUpperArm","_R",cnt=32,thick=0.03)
# gorget spikes
for k in range(5):
    t2=math.pi+math.pi*(k+0.5)/5; x,z=on_ring(0,0,0.75,0.5,3.0,t2)
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=0.06,radius2=0.0,depth=0.3)
    q=Vector((0,0,1)).rotation_difference(Vector(rb(x*0.5,1,z*0.5)).normalized())
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb(x,1.52,z))@q.to_matrix().to_4x4(),verts=bm.verts)
    _put(new_obj(_nm("wd_gspikes"),bm,C),"wd_gspikes","steel","UpperTorso","")
# glowing seams on cuirass and greaves (gem role = trim colour, glass)
for sx in (-1,1):
    d_tube("wd_seams",C,[(sx*0.15,-0.25,-0.71),(sx*0.3,0.3,-0.74),(sx*0.22,0.8,-0.76),(sx*0.45,1.2,-0.62)],0.022,"gem","UpperTorso",cnt=6)
    d_tube("wd_seams",C,[(sx*0.95,0.2,-0.55),(sx*0.75,0.6,-0.66),(sx*0.85,1.1,-0.55)],0.02,"gem","UpperTorso",cnt=6)
d_tube("wd_lseams",C,[(0.5,-2.25,-0.63),(0.42,-2.6,-0.62),(0.55,-2.95,-0.62)],0.02,"gem","RightLowerLeg","_R",cnt=6)
d_tube("wd_aseams",C,[(1.5,-0.15,-0.6),(1.42,-0.5,-0.6),(1.55,-0.85,-0.6)],0.018,"gem","RightLowerArm","_R",cnt=6)
# tattered cape hem
for k in range(9):
    x=-1.2+0.3*k; L=0.25+0.15*((k*7)%3)
    bm=bmesh.new()
    a=bm.verts.new(rb(x-0.13,-2.75,1.3)); b=bm.verts.new(rb(x+0.13,-2.75,1.3)); c=bm.verts.new(rb(x+0.02,-2.75-L,1.36))
    bm.faces.new((a,b,c))
    _put(new_obj(_nm("wd_cape_det"),bm,C),"wd_cape_det","cloth","UpperTorso","",thick=0.03)
# mirrors
for n in list(LIST):
    if n.endswith("_R") and not n.startswith("wd_tasset") and not n.startswith("wd_ttrim") and not n.startswith("wd_clasp"):
        a=bpy.data.objects[n]["attach"]; M(n,n[:-2]+"_L",a.replace("Right","Left"))
for o in coll(C).objects:
    for m in o.modifiers:
        if m.type=='SUBSURF':
            m.levels = 1 if o.name in ("wd_cuirass","wd_pauldron_R","wd_pauldron_L","wd_cape") else 0; m.render_levels=m.levels
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
