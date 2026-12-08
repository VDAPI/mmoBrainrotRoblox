
exec(bpy.data.texts["vkshapes.py"].as_string())
RAGH=lambda u:0.1*abs(math.sin(u*math.pi*7))+0.05*abs(math.sin(u*math.pi*17))
def cz(u,v): return 0.74+0.05*math.sin(u*math.pi)+v*v*0.5+0.06*v*math.sin(u*math.pi*6.0+0.4)*(0.4+v)
bm=bmesh.new(); gg=[]
for j in range(19):
    v=j/18; y=lerp(1.3,-2.5,v); half=lerp(1.05,1.4,sm(v*1.2))
    gg.append([bm.verts.new(rb(lerp(-half,half,i/22),y-RAGH(i/22)*v**4,cz(i/22,v))) for i in range(23)])
for j in range(18):
    for i in range(22): bm.faces.new((gg[j][i],gg[j][i+1],gg[j+1][i+1],gg[j+1][i]))
F(new_obj("hr_cloak",bm,C),"cloth3","UpperTorso",thick=0.035,bevel=0,sub=1)
pts=[]
for i in range(45):
    u=i/44; v=0.985; y=lerp(1.3,-2.5,v); half=lerp(1.05,1.4,sm(v*1.2))
    pts.append((lerp(-half,half,u),y-RAGH(u)*v**4+0.04,cz(u,v)+0.04))
d_tube("hr_cloak_det",C,pts,0.022,"cloth","UpperTorso",cnt=5)
for k in range(9):
    u=lerp(0.1,0.9,k/8); v=0.9; y=lerp(1.3,-2.5,v); half=lerp(1.05,1.4,sm(v*1.2)); x=lerp(-half,half,u)
    vk_leaf("hr_cloak_det",(x,y-0.05,cz(u,v)+0.045),(0.25*(1 if k%2 else -1),1,0),(0,0,1),0.26,0.08,"cloth","UpperTorso",curl=0.0,rows=4)
F(tube("hr_cloak_collar",C,0,0.05,rng(1.24,1.4,3),lambda y:1.02,lambda y:0.62,n=2.6,cnt=28,a0=-0.25,a1=math.pi+0.25,closed=False),"cloth3","UpperTorso",thick=0.06,bevel=0,sub=1)
# deep hood lying on the back
bm=bmesh.new(); gg=[]
for j in range(11):
    v=j/10; y=lerp(1.62,0.35,v); w=lerp(0.78,0.1,sm(v)**0.8)
    gg.append([bm.verts.new(rb(x,y,0.92+0.26*math.sin(v*math.pi*0.85+0.25)*(1-(x/max(w,0.01))**2))) for x in rng(-w,w,9)])
for j in range(10):
    for i in range(8): bm.faces.new((gg[j][i],gg[j][i+1],gg[j+1][i+1],gg[j+1][i]))
F(new_obj("hr_hood",bm,C),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
# leaf clasp holding the cloak
for sx in (-1,1):
    vk_leaf("hr_clasp",(sx*0.62,1.12,-0.72),(sx*0.6,0.5,-0.1),(0,0,-1),0.32,0.12,"gold","UpperTorso",curl=0.1)
d_tube("hr_claspchain",C,[(-0.62,1.12,-0.76),(0,1.0,-0.82),(0.62,1.12,-0.76)],0.015,"gold","UpperTorso",cnt=5)
# hip quiver at the right side with arrows
QX,QZ=1.2,-0.3
d_disc("hr_hipquiver",C,(QX,-1.0,QZ),0.2,1.1,(0.15,1,0.2),"leather","LowerTorso",seg=16,r2=0.24)
for k in range(5):
    a=2*math.pi*k/5
    d_tube("hr_hiparrows",C,[(QX+0.08*math.cos(a)+0.08,-0.45,QZ+0.08*math.sin(a)+0.1),(QX+0.08*math.cos(a)+0.12,-0.1,QZ+0.08*math.sin(a)+0.15)],0.016,"wood","LowerTorso",cnt=5)
    vk_leaf("hr_hipfletch",(QX+0.08*math.cos(a)+0.12,-0.12,QZ+0.08*math.sin(a)+0.15),(0.1,1,0.1),(math.cos(a),0,math.sin(a)),0.22,0.05,"cloth","LowerTorso",curl=0.0,rows=3)
for y in (-0.62,-1.38):
    d_ring("hr_hipqband",C,QX+0.15*(-1.0-y)*-0.15,QZ,y,0.22,0.22,2.0,0.05,"gold","LowerTorso",cnt=16,thick=0.02)
# leaf motifs on the bracers
for k in range(3):
    vk_leaf("hr_bracerleaf",(2.03,-0.35-0.18*k,-0.15+0.1*k),(0,-0.4,1),(1,0,0),0.26,0.08,"gold","RightLowerArm","_R",curl=0.05,rows=4)
