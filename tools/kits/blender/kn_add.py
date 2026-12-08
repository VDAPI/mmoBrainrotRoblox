
exec(bpy.data.texts["vkshapes.py"].as_string())
def SUR(sgn,bb):
    def zf(x,y,v):
        t=min(0.995,abs(x)/1.17); bulge=0.07*math.exp(-((y-0.75)/0.5)**2)*(1-t*t)
        return sgn*((bb+bulge)*(1-t**3.2)**(1/3.2)+0.012*math.sin(x*10+0.5)*(0.3+v))
    return zf
for nm,sgn,bb in (("wk_surcoat_f",-1,0.76),("wk_surcoat_b",1,0.68)):
    zf=SUR(sgn,bb)
    vk_panel(nm,"cloth2","UpperTorso",1.24,-0.5,0.78,1.06,zf,nx=20,ny=14,thick=0.035)
    # gold hem along the bottom edge and edges at the arm holes
    d_tube("wk_surcoat_edge",C,[(x,-0.5,zf(x,-0.5,1)+sgn*0.05) for x in rng(-1.04,1.04,15)],0.03,"gold","UpperTorso",cnt=6)
    for sx in (-1,1):
        pts=[]
        for j in range(9):
            v=j/8; y=lerp(1.24,-0.5,v); w=lerp(0.78,1.06,v); pts.append((sx*w,y,zf(sx*w,y,v)+sgn*0.045))
        d_tube("wk_surcoat_edge",C,pts,0.026,"gold","UpperTorso",cnt=6)
for sx in (-1,1):
    d_box("wk_surcoat_det",C,(sx*0.26,0.72,-0.86),(0.62,0.13,0.04),"cloth","UpperTorso",rot=(0,0,sx*-36),bevel=0.015)
d_star("wk_surcoat_det",C,(0,0.22,-0.85),0.27,(0,0,-1),"cloth","UpperTorso",points=4,inner=0.55,depth=0.04)
d_star("wk_surcoat_gem",C,(0,0.22,-0.885),0.09,(0,0,-1),"gold","UpperTorso",points=4,inner=0.5,depth=0.03)
HEM=lambda u:0.32*(1-abs(2*u-1))
ZF=lambda x,y,v:-0.86-0.09*v-0.02*math.cos(x*2.2)+0.012*math.sin(x*11)*v
vk_panel("wk_tabard_f","cloth2","LowerTorso",-0.42,-2.35,0.6,0.68,ZF,nx=14,ny=16,thick=0.035,hem=HEM)
for sx in (-1,1):
    pts=[]
    for j in range(13):
        v=j/12; y=lerp(-0.5,-2.33,v); w=lerp(0.6,0.68,v)-0.07; u=0.5+sx*0.5*(w/lerp(0.6,0.68,v))
        pts.append((sx*w,y-HEM(u)*v**3,ZF(sx*w,y,v)-0.03))
    d_tube("wk_tabard_f_det",C,pts,0.024,"gold","LowerTorso",cnt=6)
for k in range(9):
    u=lerp(0.08,0.92,k/8); x=lerp(-0.68,0.68,u); y=-2.35-HEM(u)
    d_stud("wk_tabard_f_det",C,(x,y+0.08,ZF(x,y,1)-0.03),0.03,"gold","LowerTorso",squash=0.6,axis=(0,0,-1))
d_star("wk_tabard_f_det",C,(0,-1.3,-0.98),0.19,(0,0,-1),"gold","LowerTorso",points=4,inner=0.55,depth=0.03)
# sword belt over the surcoat
F(tube("wk_swordbelt",C,0,0,rng(-0.5,-0.36,3),lambda y:1.2,lambda y:0.8,n=3.6,cnt=48),"darkleather","UpperTorso",thick=0.03,bevel=0,sub=0)
d_box("wk_swordbelt_buckle",C,(0,-0.43,-0.84),(0.24,0.22,0.05),"gold","UpperTorso",bevel=0.02)
d_disc("wk_besagew",C,(1.05,0.92,-0.66),0.21,0.05,(0.35,0,-1),"metal","UpperTorso","_R",seg=20)
d_stud("wk_besagew_boss",C,(1.07,0.92,-0.71),0.06,"gold","UpperTorso","_R",squash=0.7,axis=(0.35,0,-1))
for k in range(5):
    vk_spike("wk_pcrest",(1.62,1.5,-0.32+0.16*k),(0.1,1,0),0.05,0.16+0.05*(k==2),"gold","RightUpperArm","_R",seg=5)
