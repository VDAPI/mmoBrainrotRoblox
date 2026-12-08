
exec(bpy.data.texts["vkshapes.py"].as_string())
# curved horns sweeping back from the shoulder plates
for dz,L,r in ((-0.12,1.45,0.15),(0.25,1.0,0.11)):
    vk_horn("mw_horns",(1.7,1.28,dz),(0.5,1,0.15+dz),(0.5,-0.3,0.9),L,r,"dark","RightUpperArm","_R",seg=12)
# ridge of small spikes on each shoulder plate
for k in range(5):
    vk_spike("mw_spaulspikes",(1.55+0.08*k,1.36-0.02*k,-0.45+0.02*k),(0.4,1,-0.6),0.04,0.18,"gold","RightUpperArm","_R",seg=5)
# long tattered strips hanging from the sash
import random as _r
R=_r.Random(11)
for k in range(10):
    tt=2*math.pi*k/10+0.31
    x,z=on_ring(0,0,1.2,0.74,5.0,tt)
    L=R.uniform(0.7,1.25); w=0.09
    o_=vk_panel("mw_tatters",("cloth3" if k%2 else "cloth2"),"LowerTorso",-0.66,-0.66-L,w,w*0.6,lambda xx,y,v,z=z:z*(1.28+0.12*v),nx=2,ny=5,thick=0.02,hem=lambda u:0.08*abs(math.sin(u*7)),grp="mw_tatters")
    for vv in o_.data.vertices: vv.co.x+=x*1.22
# chains looping across the front
for (x0,x1,sag) in ((-0.9,0.5,0.35),(-0.4,0.95,0.25)):
    pts=[]
    for k in range(11):
        u=k/10; x=lerp(x0,x1,u); y=-0.6-sag*math.sin(u*math.pi)
        pts.append((x,y,-0.86-0.05*math.sin(u*math.pi)))
    d_tube("mw_chains",C,pts,0.022,"dark","LowerTorso",cnt=6)
    for k in range(1,10,2):
        u=k/10; d_ring("mw_chainlinks",C,lerp(x0,x1,u),-0.88-0.05*math.sin(u*math.pi),-0.6-sag*math.sin(u*math.pi),0.045,0.045,2.0,0.03,"dark","LowerTorso",cnt=10,thick=0.015)

# ragged cape down the back
RG=lambda u:0.25*abs(math.sin(u*math.pi*6))+0.1*abs(math.sin(u*math.pi*15))
bm=bmesh.new(); gg=[]
for j in range(19):
    v=j/18; y=lerp(1.32,-2.75,v); half=lerp(0.95,1.35,sm(v*1.2))
    gg.append([bm.verts.new(rb(lerp(-half,half,i/24),y-RG(i/24)*v**4,0.8+0.05*math.sin(i/24*math.pi)+v*v*0.5+0.06*v*math.sin(i/24*math.pi*7)*(0.4+v))) for i in range(25)])
for j in range(18):
    for i in range(24): bm.faces.new((gg[j][i],gg[j][i+1],gg[j+1][i+1],gg[j+1][i]))
F(new_obj("mw_cape",bm,C),"cloth3","UpperTorso",thick=0.035,bevel=0,sub=1)
for sx in (-1,1):
    d_disc("mw_capeclasp",C,(sx*0.78,1.2,-0.66),0.12,0.05,(0,0,-1),"dark","UpperTorso",seg=6)
    vk_spike("mw_capeclasp",(sx*0.78,1.2,-0.69),(0,0,-1),0.05,0.14,"gold","UpperTorso",seg=6)
