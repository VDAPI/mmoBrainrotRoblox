
exec(bpy.data.texts["vkshapes.py"].as_string())
import random as _r
R=_r.Random(21)
# leaf mantle: three rings of overlapping leaves around the neck and shoulders
for ring,(y,a,b,cnt,L,W,role) in enumerate(((1.0,1.22,0.86,26,0.5,0.17,"cloth"),(1.22,1.02,0.74,22,0.45,0.15,"cloth3"),(1.42,0.8,0.6,18,0.38,0.13,"cloth"))):
    for k in range(cnt):
        tt=2*math.pi*(k+0.5*ring)/cnt+R.uniform(-0.05,0.05); x,z=on_ring(0,0,a,b,3.0,tt)
        out=Vector((x,0,z)).normalized()
        vk_leaf("md_leaves" if role=="cloth" else "md_leaves2",(x*0.97,y+0.12,z*0.97),(out.x*0.55,-1,out.z*0.55),(out.x,0.35,out.z),L*R.uniform(0.9,1.1),W,role,"UpperTorso",curl=0.12,rows=5)
# vines spiralling around the forearms with small leaves
pts=[]
for k in range(31):
    v=k/30; ang=v*math.pi*2*1.3; y=lerp(-0.5,-1.02,v)
    pts.append((1.5+0.87*math.cos(ang),y,0.83*math.sin(ang)))
d_tube("md_vine",C,pts,0.035,"wood","RightLowerArm","_R",cnt=6)
for k in range(1,30,3):
    p=Vector(pts[k][:3]); o=Vector((p.x-1.5,0,p.z)).normalized()
    vk_leaf("md_vineleaves",tuple(p),(o.x,0.6,o.z),(o.x,0.2,o.z),0.22,0.08,"cloth","RightLowerArm","_R",curl=0.1,rows=4)
# wooden toggles and a twisted cord belt
for y in (0.9,0.55,0.2):
    d_disc("md_toggles",C,(0,y,-0.75),0.05,0.24,(1,0,0),"wood","UpperTorso",seg=8)
pts=[]
for k in range(97):
    tt=2*math.pi*k/96; x,z=on_ring(0,0,1.2,0.76,5.0,tt); pts.append((x,-0.5+0.03*math.sin(tt*24),z))
d_tube("md_cordbelt",C,pts,0.04,"wood","LowerTorso",cnt=6)
# acorn-like seed pods hanging from the belt
for k,x in enumerate((-0.75,-0.55,0.6)):
    d_tube("md_podcords",C,[(x,-0.52,-0.8),(x,-0.85-0.1*k,-0.84)],0.012,"darkleather","LowerTorso",cnt=5)
    d_stud("md_pods",C,(x,-0.95-0.1*k,-0.85),0.08,"cloth3","LowerTorso",squash=1.3,axis=(0,1,0))
    d_disc("md_podcaps",C,(x,-0.88-0.1*k,-0.85),0.08,0.05,(0,1,0),"wood","LowerTorso",seg=10)
