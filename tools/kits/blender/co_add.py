
exec(bpy.data.texts["vkshapes.py"].as_string())
# scalloped round capelet over the shoulders
def scal(x,y,z,t,yy):
    k=abs(math.sin(t*8)); lo=sm((0.95-yy)/0.3)
    return x,yy-0.14*k*lo,z
F(tube("co_capelet",C,0,0,rng(0.4,1.62,11),lambda y:lerp(1.42,0.68,sm((y-0.85)/0.77)),lambda y:lerp(0.98,0.52,sm((y-0.85)/0.77)),n=2.8,cnt=64,deform=scal),"cloth3","UpperTorso",thick=0.05,bevel=0,sub=1)
pts=[]
for i in range(129):
    t2=2*math.pi*i/128; x,z=on_ring(0,0,1.46,1.02,2.8,t2); k=abs(math.sin(t2*8))
    pts.append((x,0.41-0.14*k+0.03,z))
d_tube("co_capelet_trim",C,pts,0.03,"gold","UpperTorso",cnt=6)
for i in range(16):
    t2=2*math.pi*(i+0.5)/16; x,z=on_ring(0,0,1.42,1.0,2.8,t2)
    d_stud("co_capelet_det",C,(x*1.02,0.58,z*1.02),0.045,"gem","UpperTorso",squash=0.6,axis=(x,0,z))
# standing collar ring
F(tube("co_collar",C,0,0.04,rng(1.55,1.78,3),lambda y:0.72,lambda y:0.56,n=2.4,cnt=40,a0=-0.4,a1=math.pi+0.4,closed=False),"cloth3","UpperTorso",thick=0.04,bevel=0,sub=1)
d_tube("co_collar_trim",C,[(0.72*math.cos(a),1.79,0.04+0.56*math.sin(a)) for a in rng(-0.4,math.pi+0.4,24)],0.025,"gold","UpperTorso",cnt=6)
# seeing orb pendant on a chain
d_tube("co_orbchain",C,[(-0.45,1.5,-0.55),(-0.25,0.8,-1.08),(0,0.62,-1.1),(0.25,0.8,-1.08),(0.45,1.5,-0.55)],0.016,"gold","UpperTorso",cnt=5)
d_stud("co_orb",C,(0,0.36,-1.12),0.16,"gem","UpperTorso",seg=16)
for a in rng(0,2*math.pi,7)[:-1]:
    d_tube("co_orbcage",C,[(0,0.54,-1.12),(0.17*math.cos(a),0.36,-1.12+0.17*math.sin(a)),(0,0.18,-1.12)],0.012,"gold","UpperTorso",cnt=5)
# charms hanging from the belt
for k in range(8):
    x=lerp(-0.95,0.95,k/7)
    if abs(x)<0.4: continue; L=0.25+0.12*(k%2)
    d_tube("co_charmcords",C,[(x,-0.6,-0.8),(x,-0.6-L,-0.84)],0.012,"darkleather","LowerTorso",cnt=5)
    d_disc("co_charms",C,(x,-0.66-L,-0.85),0.07,0.025,(0,0,-1),"gold" if k%2 else "gem","LowerTorso",seg=6)

# embroidered front panel: static over the tunic, swinging below the belt
vk_panel("co_band_up","cloth","UpperTorso",0.45,-0.45,0.3,0.32,lambda x,y,v:-0.7-0.01*math.cos(x*4),nx=6,ny=6,thick=0.03)
ZP=lambda x,y,v:-0.86-0.34*v**1.3
vk_panel("co_panel_f","cloth","LowerTorso",-0.5,-2.62,0.32,0.42,ZP,nx=8,ny=14,thick=0.03,hem=lambda u:0.16*(1-abs(2*u-1)))
for sx in (-1,1):
    pts=[(sx*(lerp(0.32,0.42,v)-0.05),lerp(-0.55,-2.6,v)-0.16*(1-abs(sx*(lerp(0.32,0.42,v)-0.05)/lerp(0.32,0.42,v)))*v**3,ZP(0,0,v)-0.03) for v in rng(0,1,12)]
    d_tube("co_panel_f_det",C,pts,0.02,"gold","LowerTorso",cnt=6)
    d_tube("co_band_det",C,[(sx*0.26,0.45,-0.73),(sx*0.27,-0.45,-0.73)],0.018,"gold","UpperTorso",cnt=6)
for k,y in enumerate(rng(-0.95,-2.3,5)):
    v=(-0.5-y)/2.12; d_star("co_panel_f_det",C,(0,y,ZP(0,0,v)-0.035),0.1,(0,0.3*v,-1),"gold","LowerTorso",points=4,inner=0.5,depth=0.025)
for y in (0.15,-0.2):
    d_stud("co_band_det",C,(0,y,-0.74),0.05,"gold","UpperTorso",squash=0.6,axis=(0,0,-1))
