
exec(bpy.data.texts["vkshapes.py"].as_string())
import random as _r
R=_r.Random(7)
# fur mantle over the shoulders with a ragged lower edge
def furdef(x,y,z,t,yy):
    k=0.5+0.5*math.sin(t*13+1.3)*math.sin(t*7)
    lo=sm((1.05-yy)/0.5)
    return x*(1+0.06*k*lo), yy-0.22*k*lo, z*(1+0.06*k*lo)
F(tube("wb_fur",C,0,0,rng(0.5,1.66,11),lambda y:lerp(1.3,0.7,sm((y-1.05)/0.6)),lambda y:lerp(0.9,0.56,sm((y-1.05)/0.6)),n=3.0,cnt=64,deform=furdef),"fur","UpperTorso",thick=0.1,bevel=0,sub=1)
# fur shoulder pads riding the arms, ragged edge
yc=1.0
def paddef(x,y,z,t,yy):
    k=0.5+0.5*math.sin(t*11)*math.sin(t*5+0.7); lo=sm((yc+0.05-yy)/0.3)
    return x,yy-0.2*k*lo,z
F(tube("wb_furpad_R",C,1.55,0,[yc-0.25+0.0]+[yc+0.42*math.sin(math.pi/2*i/7) for i in range(8)],lambda y:0.8*math.sqrt(max(1e-4,1-((max(y,yc)-yc)/0.43)**2)),lambda y:0.76*math.sqrt(max(1e-4,1-((max(y,yc)-yc)/0.43)**2)),n=2.4,cnt=40,deform=paddef),"fur","RightUpperArm",thick=0.08,bevel=0,sub=1)
for k in range(12):
    t2=2*math.pi*k/12; x,z=on_ring(1.55,0,0.78,0.74,2.4,t2)
    vk_spike("wb_padtufts",(x,0.82,z),((x-1.55)*0.4,-1,z*0.4),0.07,0.24,"fur","RightUpperArm","_R",seg=5)
for k in range(26):
    t2=2*math.pi*k/26+R.uniform(-0.08,0.08); x,z=on_ring(0,0,1.4,0.96,3.0,t2)
    vk_spike("wb_furtufts",(x*0.98,0.72+R.uniform(-0.05,0.08),z*0.98),(x*0.25,-1,z*0.25),R.uniform(0.07,0.11),R.uniform(0.22,0.36),"fur","UpperTorso",seg=5)
for k in range(18):
    t2=2*math.pi*k/18; x,z=on_ring(0,0,0.86,0.62,3.0,t2)
    vk_spike("wb_furtufts",(x,1.38,z),(x*0.6,0.7,z*0.6),0.07,0.2,"fur","UpperTorso",seg=5)
# bone-free clasp: a big iron ring and a toggle at the chest
d_ring("wb_clasp",C,0,-0.95,1.12,0.17,0.17,2.0,0.05,"dark","UpperTorso",cnt=24,thick=0.04,deform=lambda x,y,z,t,yy:(x,1.12+(z+0.95),-0.95-(yy-1.12)))
d_box("wb_clasp",C,(0,0.92,-0.98),(0.34,0.07,0.07),"darkleather","UpperTorso",bevel=0.02)
# crossed chest harness with studs and a round boss
FZ=lambda x,a=1.18,b=0.76:-(b*(1-min(0.995,abs(x)/a)**3.0)**(1/3.0))
for sx in (-1,1):
    pts=[(sx*(0.85-1.6*v),lerp(1.15,-0.35,v),FZ(sx*(0.85-1.6*v))-0.02) for v in rng(0,1,11)]
    d_tube("wb_harness",C,pts,0.06,"darkleather","UpperTorso",cnt=6)
    for v in rng(0.08,0.92,7):
        x=sx*(0.85-1.6*v); d_stud("wb_harnessstuds",C,(x,lerp(1.15,-0.35,v),FZ(x)-0.075),0.032,"metal","UpperTorso",squash=0.6,axis=(0,0,-1))
d_disc("wb_boss",C,(0,0.4,-0.84),0.2,0.07,(0,0,-1),"metal","UpperTorso",seg=20)
d_star("wb_bossdet",C,(0,0.4,-0.885),0.14,(0,0,-1),"gold","UpperTorso",points=6,inner=0.5,depth=0.03)
# loincloth panels with a ragged hem
RAG=lambda u:0.12*abs(math.sin(u*math.pi*5))+0.06*abs(math.sin(u*math.pi*11))
for nm,sg in (("wb_loin_f",-1),("wb_loin_b",1)):
    vk_panel(nm,"leather","LowerTorso",-0.5,-2.0,0.48,0.56,lambda x,y,v,sg=sg:sg*(0.78+0.07*v)+sg*0.01*math.sin(x*9),nx=10,ny=12,thick=0.04,hem=RAG)
    for k in range(6):
        x=lerp(-0.4,0.4,k/5); d_stud(nm+"_det",C,(x,-0.62,sg*0.82),0.035,"metal","LowerTorso",squash=0.6,axis=(0,0,sg))
# leather wraps spiralling around the forearms
pts=[]
for k in range(41):
    v=k/40; a=v*math.pi*2*4.5; y=lerp(-0.05,-0.95,v)
    pts.append((1.5+0.55*math.cos(a),y,0.55*math.sin(a)))
d_tube("wb_wrap",C,pts,0.04,"leather","RightLowerArm","_R",cnt=6)
# curved horns rising from the right pauldron (beast trophies)
for dz,L in ((-0.18,0.9),(0.18,0.75)):
    vk_horn("wb_horns",(1.72,1.36,dz),(0.6,1,dz*1.5),(1,-0.2,0),L,0.1,"wood","RightUpperArm","_R")
