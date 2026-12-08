
exec(bpy.data.texts["vkshapes.py"].as_string())
# feathered pauldron fans: layered metal feathers sweeping back and up
for row,(y0,L,W,n_) in enumerate(((1.36,1.35,0.2,6),(1.24,1.1,0.18,6),(1.12,0.85,0.15,5))):
    for k in range(n_):
        f=k/(n_-1); z=lerp(-0.35,0.5,f)
        vk_leaf("cw_feathers"+("_s" if row==1 else ""),(1.72+0.05*row,y0,z),(0.75,0.9-0.25*row,0.5+0.9*f),(0.2,-0.3,-0.9),L,W,"steel" if row!=1 else "gold","RightUpperArm","_R",curl=-0.12,rows=6)
# lantern hanging at the left hip
LX,LY,LZ=-0.78,-1.02,-0.92
d_tube("cw_lanternchain",C,[(-0.72,-0.58,-0.82),(-0.76,-0.7,-0.88),(LX,-0.82,LZ)],0.016,"dark","LowerTorso",cnt=5)
d_disc("cw_lantern",C,(LX,-0.86,LZ),0.13,0.06,(0,1,0),"dark","LowerTorso",seg=8,r2=0.07)
d_disc("cw_lantern",C,(LX,-1.2,LZ),0.13,0.05,(0,1,0),"dark","LowerTorso",seg=8)
for k in range(6):
    a=2*math.pi*k/6
    d_tube("cw_lantern",C,[(LX+0.12*math.cos(a),-0.89,LZ+0.12*math.sin(a)),(LX+0.12*math.cos(a),-1.18,LZ+0.12*math.sin(a))],0.012,"dark","LowerTorso",cnt=4)
d_stud("cw_lanterncore",C,(LX,-1.03,LZ),0.085,"gem","LowerTorso",seg=12,squash=1.3,axis=(0,1,0))
d_ring("cw_lanternring",C,LX,LZ,-0.8,0.05,0.05,2.0,0.03,"gold","LowerTorso",cnt=12,thick=0.02)
