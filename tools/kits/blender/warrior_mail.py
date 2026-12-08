
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="WarriorMail"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
def lerp(a,b,t): return a+(b-a)*t
def sm(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def rng(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
LIST=[]
def F(o,role,attach,**k):
    finish(o,role,attach,**k); LIST.append(o.name); return o
def strip(name,path,width,role,attach,thick=0.03,sub=1):
    bm=bmesh.new(); g=[]
    for (x,y,z) in path: g.append([bm.verts.new(rb(x+dx,y,z)) for dx in (-width/2,width/2)])
    for j in range(len(g)-1): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=sub)
def panel(name,zs,y0,y1,w0,w1,z0,dz,role,attach,thick=0.035,cols=7,rows=9,bulge=0.04):
    bm=bmesh.new(); g=[]
    for j in range(rows):
        v=j/(rows-1); y=lerp(y0,y1,v); w=lerp(w0,w1,v)
        g.append([bm.verts.new(rb(x,y,zs*(z0+dz*v)+zs*bulge*(1-(x/w)**2))) for x in rng(-w,w,cols)])
    for j in range(rows-1):
        for i in range(cols-1): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=1)
# gambeson (padded under-coat) torso: quilted - vertical ridges
ys=rng(-0.34,1.2,12)+[1.26,1.31,1.34]
A=lambda y: 1.08 if y<=1.2 else lerp(1.08,0.52,sm((y-1.2)/0.14))
B=lambda y: 0.6 if y<=1.2 else lerp(0.6,0.36,sm((y-1.2)/0.14))
F(tube("wm_gambeson",C,0,0,ys,A,B,n=6.0,cnt=48,deform=lambda x,y,z,t,yy:(x*(1+0.012*math.cos(t*24)),y,z*(1+0.012*math.cos(t*24)))),"cloth3","UpperTorso",thick=0.03,bevel=0,sub=1)
# hauberk (mail) over torso: tube + many thin ring rows
F(tube("wm_mail",C,0,0,rng(-0.36,1.16,10),lambda y:1.13,lambda y:0.66,n=5.0,cnt=48),"steel","UpperTorso",thick=0.025,bevel=0,sub=0)
for k in range(14):
    y=-0.3+0.105*k
    d_ring("wm_mailrows",C,0,0,y,1.165,0.695,5.0,0.035,"metal","UpperTorso",cnt=48,thick=0.0)
# mail skirt (LowerTorso), slit front/back -> two side panels per leg instead: on upper legs
for side,S in ((1,"_R"),):
    F(tube("wm_mailskirt"+S,C,0.5,0,rng(-1.45,-0.62,5),lambda y:0.6,lambda y:0.6,n=4.0,cnt=36,a0=0.25,a1=2*math.pi-0.25,closed=False,
           deform=lambda x,y,z,t,yy:(x+0.03*((-0.62-y)/0.83),y,z)),"steel","RightUpperLeg",thick=0.025,bevel=0,sub=0)
    for k in range(7):
        y=-1.4+0.11*k
        d_ring("wm_skirtrows",C,0.5,0,y,0.635+0.03*((-0.62-y)/0.83),0.635,4.0,0.03,"metal","RightUpperLeg",S,cnt=36,thick=0.0)
# mail sleeves on upper arms (short)
F(tube("wm_sleeve_R",C,1.5,0,rng(0.15,1.05,5),lambda y:0.58,lambda y:0.58,n=5.0,cnt=32),"steel","RightUpperArm",thick=0.025,bevel=0,sub=0)
for k in range(6):
    d_ring("wm_sleeverows",C,1.5,0,0.2+0.14*k,0.615,0.615,5.0,0.03,"metal","RightUpperArm","_R",cnt=32,thick=0.0)
# tabard front/back (LowerTorso + UpperTorso: chest part)
for zs,nm in ((-1,"f"),(1,"b")):
    panel("wm_tabard_up_"+nm,zs,1.22,-0.3,0.5,0.56,0.7,0.0,"cloth","UpperTorso",rows=8)
    panel("wm_tabard_"+nm,zs,-0.55,-2.15,0.56,0.62,0.74,0.06,"cloth","LowerTorso",rows=9)
    strip("wm_tabard_hem_"+nm,[(0,-2.08,zs*0.81),(0,-2.18,zs*0.815)],1.28,"gold","LowerTorso",thick=0.04)
# tabard heraldry: chevron + three studs (front and back)
for zs,g in ((-1,"wm_tabard_f_det"),(1,"wm_tabard_b_det")):
    d_tube(g,C,[(-0.4,-1.3,zs*0.79),(0,-0.85,zs*0.79),(0.4,-1.3,zs*0.79)],0.05,"gold","LowerTorso",cnt=6)
    for x,y in ((-0.25,-0.62),(0.25,-0.62),(0,-1.55)):
        d_star(g,C,(x,y,zs*0.8),0.1,(0,0,zs),"gold","LowerTorso",points=5,inner=0.45,depth=0.03)
for zs,g in ((-1,"wm_chest_det"),(1,"wm_back_det")):
    d_star(g,C,(0,0.55,zs*0.73),0.24,(0,0,zs),"gold","UpperTorso",points=8,inner=0.45,depth=0.03)
    d_tube(g,C,[(-0.48,1.15,zs*0.725),(-0.48,-0.25,zs*0.725)],0.02,"gold","UpperTorso",cnt=5)
    d_tube(g,C,[(0.48,1.15,zs*0.725),(0.48,-0.25,zs*0.725)],0.02,"gold","UpperTorso",cnt=5)
# fur collar: ring + tufts
F(tube("wm_furcollar",C,0,0,rng(1.18,1.42,4),lambda y:lerp(1.0,0.7,(y-1.18)/0.24),lambda y:lerp(0.66,0.5,(y-1.18)/0.24),n=3.0,cnt=48),"fur","UpperTorso",thick=0.06,bevel=0,sub=1)
import random
rnd=random.Random(3)
for k in range(40):
    t2=2*math.pi*k/40+rnd.uniform(-0.05,0.05); x,z=on_ring(0,0,0.95,0.63,3.0,t2)
    n=(x,0.6,z)
    tip=(x*1.18,1.32+rnd.uniform(-0.05,0.08),z*1.2)
    o=tube(_nm("wm_furtufts"),C,0,0,[0,1],lambda y:0.01,lambda y:0.01)  # placeholder removed below
    bpy.data.objects.remove(o,do_unlink=True)
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=5,radius1=0.07,radius2=0.0,depth=0.22)
    q=Vector((0,0,1)).rotation_difference(Vector(rb(tip[0]-x,tip[1]-1.3,tip[2]-z)).normalized())
    bmesh.ops.transform(bm,matrix=Matrix.Translation(rb((x+tip[0])/2,(1.3+tip[1])/2,(z+tip[2])/2))@q.to_matrix().to_4x4(),verts=bm.verts)
    _put(new_obj(_nm("wm_furtufts"),bm,C),"wm_furtufts","fur","UpperTorso","")
# broad leather belt, buckle, pouches, sword frog
F(tube("wm_belt",C,0,0,rng(-0.72,-0.44,3),lambda y:1.19,lambda y:0.74,n=5.0,cnt=48),"darkleather","LowerTorso",thick=0.03,bevel=0,sub=1)
d_box("wm_buckle",C,(0,-0.58,-0.79),(0.3,0.3,0.06),"gold","LowerTorso",bevel=0.02)
d_box("wm_buckle_in",C,(0,-0.58,-0.82),(0.18,0.18,0.03),"darkleather","LowerTorso",bevel=0.0)
for k in range(12):
    tt=2*math.pi*k/12; x,z=on_ring(0,0,1.2,0.75,5.0,tt)
    d_stud("wm_beltstuds",C,(x,-0.58,z),0.03,"gold","LowerTorso",squash=0.6,axis=(x,0,z))
d_box("wm_pouch",C,(0.75,-0.9,-0.8),(0.34,0.36,0.2),"leather","LowerTorso",bevel=0.06)
d_box("wm_pouch",C,(-1.22,-0.9,-0.2),(0.2,0.4,0.36),"leather","LowerTorso",bevel=0.06)
d_box("wm_pouchflap",C,(0.75,-0.76,-0.91),(0.36,0.14,0.04),"darkleather","LowerTorso",bevel=0.02)
d_box("wm_frog",C,(-1.22,-0.95,0.35),(0.14,0.5,0.2),"darkleather","LowerTorso",bevel=0.03)
# leather bracers with straps over gambeson sleeves (lower arm), gloves
F(tube("wm_lsleeve_R",C,1.5,0,rng(-0.4,0.12,3),lambda y:0.56,lambda y:0.56,n=6.0,cnt=32),"cloth3","RightLowerArm",thick=0.03,bevel=0,sub=1)
F(tube("wm_bracer_R",C,1.5,0,rng(-0.98,-0.25,5),lambda y:lerp(0.6,0.64,(y+0.98)/0.73),lambda y:lerp(0.6,0.64,(y+0.98)/0.73),n=4.5,cnt=32),"leather","RightLowerArm",thick=0.05,bevel=0,sub=1)
for y in (-0.85,-0.6,-0.38):
    d_ring("wm_bstraps",C,1.5,0,y,0.67,0.67,4.5,0.06,"darkleather","RightLowerArm","_R",cnt=32,thick=0.015)
    d_box("wm_bbuckles",C,(2.17,y,0),(0.03,0.08,0.1),"metal","RightLowerArm","_R",bevel=0)
d_box("wm_glove",C,(1.5,-1.12,0),(1.06,0.34,1.04),"darkleather","RightHand","_R",bevel=0.06)
# trousers + tall boots with folded cuff
F(tube("wm_trouser_R",C,0.5,0,rng(-1.98,-1.4,3),lambda y:0.56,lambda y:0.56,n=6.0,cnt=28),"cloth3","RightUpperLeg",thick=0.03,bevel=0,sub=1)
F(tube("wm_boot_R",C,0.5,0,rng(-3.12,-2.0,6),lambda y:lerp(0.56,0.6,sm((y+3.12)/1.1)),lambda y:lerp(0.57,0.61,sm((y+3.12)/1.1)),n=4.0,cnt=32),"darkleather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("wm_bootcuff_R",C,0.5,0,rng(-2.15,-1.92,3),lambda y:0.67,lambda y:0.68,n=4.0,cnt=32),"leather","RightLowerLeg",thick=0.04,bevel=0,sub=1)
F(tube("wm_bootfoot_R",C,0.5,-0.1,rng(-3.47,-3.13,4),lambda y:0.56,lambda y:lerp(0.68,0.58,sm((y+3.47)/0.34)),n=3.0,cnt=28),"darkleather","RightFoot",thick=0.04,bevel=0,sub=1)
F(tube("wm_sole_R",C,0.5,-0.1,[-3.5,-3.44],lambda y:0.58,lambda y:0.7,n=3.0,cnt=28),"dark","RightFoot",thick=0.03,bevel=0,sub=0)
d_box("wm_kneeguard",C,(0.5,-1.98,-0.62),(0.5,0.42,0.14),"metal","RightLowerLeg","_R",bevel=0.08)
d_stud("wm_kneeguard",C,(0.5,-1.98,-0.71),0.06,"gold","RightLowerLeg","_R")
for y in (-2.5,-2.85):
    d_ring("wm_bootstraps",C,0.5,0,y,0.64,0.65,4.0,0.06,"leather","RightLowerLeg","_R",cnt=32,thick=0.015)
# shoulder: leather spaulder with rivets over mail
yc=1.0; h=0.3
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("wm_spaul_R",C,1.55,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=3.5,cnt=32),"leather","RightUpperArm",thick=0.05,bevel=0,sub=1)
for k in range(9):
    tt=math.pi*k/8; d_stud("wm_spaulrivets",C,(1.55+0.66*math.cos(tt),1.02,0.64*math.sin(tt)*(-1 if k%2 else 1)*0+0.62*math.sin(tt)-0.31),0.03,"metal","RightUpperArm","_R")
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
