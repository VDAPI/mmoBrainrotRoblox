
exec(bpy.data.texts["vkshapes.py"].as_string())
# half cape hanging from the left shoulder down the back, diagonal ragged hem
bm=bmesh.new(); gg=[]
for j in range(15):
    v=j/14; y=lerp(1.4,-1.9,v)
    row=[]
    for i in range(13):
        u=i/12; x=lerp(-1.08-0.3*v,0.35+0.2*v,u)
        drop=lerp(0.0,1.1,u)*v      # the right side is shorter: diagonal hem
        z=0.76+0.06*math.sin(u*math.pi)+v*v*0.4+0.05*v*math.sin(u*8)
        yy=y+drop*0.9-0.14*abs(math.sin(u*math.pi*5))*v**4
        if j==0: yy=1.4-0.25*u
        row.append(bm.verts.new(rb(x,yy,z)))
    gg.append(row)
HEMP=[(v_.co.x,v_.co.z+0.03,-v_.co.y+0.02) for v_ in gg[-1]]
for j in range(14):
    for i in range(12): bm.faces.new((gg[j][i],gg[j][i+1],gg[j+1][i+1],gg[j+1][i]))
F(new_obj("hx_halfcape",bm,C),"cloth3","UpperTorso",thick=0.035,bevel=0,sub=1)
d_tube("hx_halfcape_det",C,HEMP,0.02,"cloth","UpperTorso",cnt=5)
# the fold over the left shoulder onto the chest
vk_panel("hx_capefold","cloth3","UpperTorso",1.42,0.85,0.32,0.2,lambda x,y,v:-0.62-0.12*v,nx=4,ny=5,thick=0.035)
for vv in bpy.data.objects["hx_capefold"].data.vertices: vv.co.x-=0.72
F(tube("hx_capeshoulder",C,-0.72,0.05,rng(1.3,1.46,3),lambda y:0.36,lambda y:0.8,n=2.2,cnt=24),"cloth3","UpperTorso",thick=0.04,bevel=0,sub=1)
d_disc("hx_capepin",C,(-0.72,1.0,-0.8),0.13,0.05,(0,0,-1),"metal","UpperTorso",seg=8)
d_star("hx_capepin_det",C,(-0.72,1.0,-0.84),0.09,(0,0,-1),"gold","UpperTorso",points=4,inner=0.4,depth=0.02)
# layered leather pauldron on the right shoulder
yc=1.0
for i in range(4):
    top=yc+0.34-0.16*i
    F(tube(f"hx_lpaul{i+1}_R",C,1.55,0,rng(top,top-0.2,3),lambda y,i=i:0.62+0.05*i,lambda y,i=i:0.6+0.05*i,n=2.4,cnt=28,
        deform=lambda x,y,z,t,yy,top=top:(x+0.05*(top-yy),yy,z),a0=-1.9,a1=1.9,closed=False),"leather" if i%2==0 else "darkleather","RightUpperArm",thick=0.04,bevel=0,sub=1)
for i in range(4):
    for k in range(5):
        tt=-1.5+3.0*k/4; x,z=on_ring(1.55,0,0.62+0.05*i,0.6+0.05*i,2.4,tt)
        d_stud("hx_lpaulrivets",C,(x+0.02,yc+0.24-0.16*i,z),0.025,"metal","RightUpperArm","_R",squash=0.6,axis=(x-1.55,0,z))
# chest guard plate on the left side
vk_panel("hx_chestguard","darkleather","UpperTorso",1.05,0.25,0.38,0.42,lambda x,y,v:-0.74-0.04*math.cos(x*3),nx=6,ny=6,thick=0.05)
for o in [bpy.data.objects["hx_chestguard"]]:
    for vv in o.data.vertices: vv.co.x-=0.42
for k in range(4):
    d_stud("hx_guardstuds",C,(-0.42+(-0.28 if k%2 else 0.28),0.95-0.55*(k//2),-0.8),0.03,"metal","UpperTorso",squash=0.6,axis=(0,0,-1))
