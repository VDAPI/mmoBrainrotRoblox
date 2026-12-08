
exec(bpy.data.texts["rbkit.py"].as_string())
exec(bpy.data.texts["detkit.py"].as_string())
C="MageScholar"
for o in list(coll(C).objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.data.collections["Warrior"].hide_viewport=True; bpy.data.collections["Warrior"].hide_render=True
def lerp(a,b,t): return a+(b-a)*t
def sm(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def rng(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
MATS.update({"robe":((0.35,0.08,0.08),"Fabric",0.0,0.85),"violet":((0.36,0.3,0.55),"Fabric",0.0,0.85),"blue":((0.29,0.56,0.9),"Fabric",0.0,0.6)})
LIST=[]
def F(o,role,attach,**k):
    finish(o,role,attach,**k); LIST.append(o.name); return o
# role mapping for export: robe->cloth2 (main), violet->cloth3 (second), blue->cloth (trim)
EXPORT_ROLE={"robe":"cloth2","violet":"cloth3","blue":"cloth"}
# --- tunic (UpperTorso) ---
ys=rng(-0.34,1.2,12)+[1.26,1.31,1.34]
A=lambda y: 1.1 if y<=1.2 else lerp(1.1,0.52,sm((y-1.2)/0.14))
B=lambda y: 0.62 if y<=1.2 else lerp(0.62,0.36,sm((y-1.2)/0.14))
F(tube("ms_tunic",C,0,0,ys,A,B,n=6.0,cnt=48),"robe","UpperTorso",thick=0.04,bevel=0,sub=1)
# front overlap panel with V edge (diagonal wrap) : a strip of trim going from left shoulder to right hip
bm=bmesh.new(); pts=[]
N=14
for i in range(N+1):
    t=i/N; y=lerp(1.28,-0.32,t); x=lerp(-0.42,0.38,sm(t))
    for w in (-0.09,0.09):
        pts.append(bm.verts.new(rb(x+w,y,-0.67-0.02*math.sin(t*math.pi))))
for i in range(N):
    a,b,c,d=pts[2*i],pts[2*i+1],pts[2*i+3],pts[2*i+2]; bm.faces.new((a,b,c,d))
F(new_obj("ms_wrap_trim",bm,C),"blue","UpperTorso",thick=0.03,bevel=0,sub=1)
# high collar: stand-up flared, open in front
F(tube("ms_collar",C,0,0.06,rng(1.28,1.85,6),lambda y:lerp(0.62,0.95,sm((y-1.28)/0.57)),lambda y:lerp(0.42,0.62,sm((y-1.28)/0.57)),n=2.4,cnt=32,
       a0=-0.35,a1=math.pi+0.35,closed=False,deform=lambda x,y,z,t,yy:(x,y,z+0.12*sm((y-1.28)/0.57))),"violet","UpperTorso",thick=0.04,bevel=0,sub=1)
F(tube("ms_collar_rim",C,0,0.06,[1.83,1.87],lambda y:0.96,lambda y:0.63,n=2.4,cnt=32,a0=-0.35,a1=math.pi+0.35,closed=False,
       deform=lambda x,y,z,t,yy:(x,y,z+0.12)),"gold","UpperTorso",thick=0.03,bevel=0,sub=1)
# mantle on shoulders (UpperTorso part, short cape-let front+back) 
F(tube("ms_mantle",C,0,0,rng(0.95,1.36,5),lambda y:lerp(1.2,0.66,sm((y-0.95)/0.41)),lambda y:lerp(0.7,0.46,sm((y-0.95)/0.41)),n=4.5,cnt=48,
       deform=lambda x,y,z,t,yy:(x,y-0.08*abs(math.sin(t*3)),z)),"violet","UpperTorso",thick=0.04,bevel=0,sub=1)
F(tube("ms_mantle_rim",C,0,0,[0.9,0.95],lambda y:1.21,lambda y:0.71,n=4.5,cnt=48,deform=lambda x,y,z,t,yy:(x,y-0.08*abs(math.sin(t*3)),z)),"gold","UpperTorso",thick=0.03,bevel=0,sub=1)
# shoulder caps (arms) violet with gold rim
yc=1.0; h=0.34
ys=[yc+h*math.sin(math.pi/2*i/7)*0.98 for i in range(8)]
F(tube("ms_shoulder_R",C,1.52,0,ys,lambda y:0.68*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),lambda y:0.66*math.sqrt(max(1e-4,1-((y-yc)/h)**2)),n=4.0,cnt=32),"violet","RightUpperArm",thick=0.04,bevel=0,sub=1)
F(tube("ms_shoulder_rim_R",C,1.52,0,[yc-0.03,yc+0.01],lambda y:0.695,lambda y:0.675,n=4.0,cnt=32),"gold","RightUpperArm",thick=0.03,bevel=0,sub=1)
# bell sleeve on lower arm
F(tube("ms_sleeve_R",C,1.5,0,rng(-1.05,0.0,7),lambda y:lerp(0.8,0.62,sm((y+1.05)/0.9)),lambda y:lerp(0.78,0.62,sm((y+1.05)/0.9)),n=4.0,cnt=32,
       deform=lambda x,y,z,t,yy:(x,y-0.12*max(0,math.sin(t))*sm((-0.6-y)/0.45),z)),"robe","RightLowerArm",thick=0.035,bevel=0,sub=1)
F(tube("ms_sleeve_cuff_R",C,1.5,0,[-1.08,-1.0],lambda y:0.8,lambda y:0.76,n=2.4,cnt=32,deform=lambda x,y,z,t,yy:(x,y-0.12*max(0,math.sin(t)),z)),"blue","RightLowerArm",thick=0.035,bevel=0,sub=1)
F(tube("ms_upsleeve_R",C,1.5,0,rng(-0.05,1.0,6),lambda y:0.6,lambda y:0.6,n=6.0,cnt=32),"robe","RightUpperArm",thick=0.03,bevel=0,sub=1)
# robe skirt flaps: thigh (UpperLeg) and shin (LowerLeg), front+back+outer per leg
def flap(name, side, y0, y1, w0, w1, attach, role, zf):
    # a curved panel around a leg: outer half ring from front through outside to back
    cx=0.5*side
    a0=(math.pi/2+0.05) if side>0 else (math.pi/2-0.05); a1=(2*math.pi-0.05+math.pi/2) if side>0 else (-math.pi+0.05-math.pi/2)
    return F(tube(name,C,cx,0,rng(y0,y1,6),lambda y:lerp(w0,w1,(y0-y)/(y0-y1)),lambda y:lerp(w0,w1,(y0-y)/(y0-y1))*zf,n=3.0,cnt=36,deform=lambda x,y,z,t,yy:(x+(0.05*side)*((y0-y)/(y0-y1)) ,y,z)),role,attach,thick=0.035,bevel=0,sub=1)
for side,S in ((1,"R"),):
    leg=("Right" if side>0 else "Left")
    flap(f"ms_skirt_up_{S}",side,-0.6,-2.0,0.66,0.76,leg+"UpperLeg","robe",1.0)
    flap(f"ms_skirt_lo_{S}",side,-1.92,-3.3,0.76,0.9,leg+"LowerLeg","robe",1.0)
    flap(f"ms_skirt_hem_{S}",side,-3.26,-3.33,0.905,0.91,leg+"LowerLeg","blue",1.0)
# belt sash + tail + book
F(tube("ms_sash",C,0,0,rng(-0.75,-0.45,3),lambda y:1.16,lambda y:0.68,n=5.0,cnt=40),"blue","LowerTorso",thick=0.04,bevel=0,sub=1)
bm=bmesh.new(); g=[]
for j in range(9):
    v=j/8; y=lerp(-0.6,-1.7,v); x=0.35+0.05*math.sin(v*3); 
    g.append([bm.verts.new(rb(x+dx,y,-0.74-0.06*v)) for dx in (-0.12,0.12)])
for j in range(8): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
F(new_obj("ms_sash_tail",bm,C),"blue","LowerTorso",thick=0.03,bevel=0,sub=1)
bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(rb(-1.2,-0.8,0.1))@Matrix.Diagonal((0.16,0.62,0.5,1)).to_4x4())
F(new_obj("ms_book",bm,C),"darkleather","LowerTorso",thick=0,bevel=0.03,sub=1)
bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(rb(-1.21,-0.8,0.1))@Matrix.Diagonal((0.12,0.58,0.46,1)).to_4x4())
F(new_obj("ms_book_pages",bm,C),"fur","LowerTorso",thick=0,bevel=0.01,sub=0)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=0.08,matrix=Matrix.Translation(rb(-1.29,-0.8,0.1)))
F(new_obj("ms_book_gem",bm,C),"gem","LowerTorso",thick=0,bevel=0,sub=0)
# brooch on wrap
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=0.15,radius2=0.12,depth=0.06,matrix=Matrix.Translation(rb(-0.38,1.05,-0.66))@Matrix.Rotation(math.radians(90),4,'X'))
F(new_obj("ms_brooch",bm,C),"gold","UpperTorso",thick=0,bevel=0.01,sub=1)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=0.08,matrix=Matrix.Translation(rb(-0.38,1.05,-0.71)))
F(new_obj("ms_brooch_gem",bm,C),"gem","UpperTorso",thick=0,bevel=0,sub=0)

# front and back tabard panels on LowerTorso
for nm,zs in (("ms_tabard_f",-1),("ms_tabard_b",1)):
    bm=bmesh.new(); g=[]
    for j in range(10):
        v=j/9; y=lerp(-0.55,-2.6,v); w=lerp(0.36,0.46,v)
        g.append([bm.verts.new(rb(x,y,zs*(0.86+0.05*v)+zs*0.05*(1-(x/w)**2))) for x in rng(-w,w,7)])
    for j in range(9):
        for i in range(6): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    F(new_obj(nm,bm,C),"violet","LowerTorso",thick=0.035,bevel=0,sub=1)
    bm=bmesh.new(); g=[]
    for j in range(2):
        y=-2.5-0.12*j
        g.append([bm.verts.new(rb(x,y,zs*0.94)) for x in rng(-0.47,0.47,7)])
    for i in range(6): bm.faces.new((g[0][i],g[0][i+1],g[1][i+1],g[1][i]))
    F(new_obj(nm+"_hem",bm,C),"gold","LowerTorso",thick=0.04,bevel=0,sub=1)
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=0.15,radius2=0.15,depth=0.05,matrix=Matrix.Translation(rb(0,-1.2,zs*0.95))@Matrix.Rotation(math.radians(90),4,'X'))
    F(new_obj(nm+"_gem",bm,C),"gem","LowerTorso",thick=0,bevel=0.01,sub=0)

# ---------------- details (owner 2026-12-07: more elements) ----------------
for k in range(16):
    tt=2*math.pi*k/16; x,z=on_ring(0.5+0.06,0,0.905,0.905,3.0,tt)
    d_stud("ms_hemrunes",C,(x,-3.17,z),0.045,"gold","RightLowerLeg","_R",squash=0.5,axis=(x-0.56,0,z))
d_ring("ms_hempipe",C,0.56,0,-3.08,0.912,0.912,3.0,0.035,"gold","RightLowerLeg","_R",cnt=40,thick=0.0)
d_ring("ms_underskirt",C,0.56,0,-3.38,0.88,0.88,3.0,0.09,"violet","RightLowerLeg","_R",cnt=40,thick=0.03)
for k in range(12):
    tt=2*math.pi*k/12; x,z=on_ring(1.5,0,0.81,0.79,4.0,tt)
    d_stud("ms_cuffrunes",C,(x,-0.93-0.1*max(0,math.sin(tt)),z),0.035,"gold","RightLowerArm","_R",squash=0.5,axis=(x-1.5,0,z))
d_ring("ms_cuffpipe",C,1.5,0,-0.86,0.79,0.77,4.0,0.03,"gold","RightLowerArm","_R",cnt=32,thick=0.0,deform=lambda x,y,z,t,yy:(x,y-0.1*max(0,math.sin(t)),z))
d_disc("ms_shmedal",C,(2.08,1.12,0),0.13,0.04,(1,0.35,0),"gold","RightUpperArm","_R",seg=20)
d_stud("ms_shmedal",C,(2.12,1.13,0),0.06,"gem","RightUpperArm","_R")
for k in range(7):
    d_stud("ms_shrivets",C,(1.52+0.62*math.cos(math.pi*k/6),1.03,0.6*math.sin(math.pi*k/6)-0.0),0.03,"gold","RightUpperArm","_R")
for k in range(11):
    a=-0.3+(math.pi+0.6)*k/10; x=0.97*math.cos(a); z=0.06+0.64*math.sin(a)
    d_stud("ms_collarstuds",C,(x,1.79,z+0.12),0.03,"gold","UpperTorso")
for side in ("_R",):
    d_tassel("ms_tassel",C,(0.62,0.86,-0.74),0.32,"gold","UpperTorso",side,r=0.05)
for k in range(7):
    t2=(k+0.5)/7; x=lerp(-0.42,0.38,sm(t2)); y=lerp(1.28,-0.32,t2)
    d_stud("ms_wrapstuds",C,(x,y,-0.7-0.02*math.sin(t2*math.pi)),0.028,"gold","UpperTorso")
# potion vials on the right hip
for k,(dx,dz,col) in enumerate(((0.0,-0.3,"gem"),(0.05,0.0,"gem"),(0.0,0.3,"gem"))):
    x=1.2+dx; zc=dz
    d_stud("ms_vials",C,(x,-1.02,zc),0.1,col,"LowerTorso",squash=1.0)
    d_disc("ms_vialnecks",C,(x,-0.88,zc),0.04,0.1,(0,1,0),"gem","LowerTorso",seg=10)
    d_disc("ms_vialcorks",C,(x,-0.81,zc),0.045,0.05,(0,1,0),"wood","LowerTorso",seg=10)
    d_tube("ms_vialstraps",C,[(x-0.02,-0.86,zc),(x-0.05,-0.7,zc),(x-0.06,-0.6,zc)],0.015,"darkleather","LowerTorso",cnt=5)
# scroll case across the back
d_disc("ms_scrollcase",C,(0.35,0.35,0.72),0.13,1.4,(0.55,1,0),"darkleather","UpperTorso",seg=16)
for e in (-0.7,0.7):
    import mathutils
    dirv=mathutils.Vector((0.55,1,0)).normalized()
    p=mathutils.Vector((0.35,0.35,0.72))+dirv*e
    d_disc("ms_scrollcaps",C,(p.x,p.y,p.z),0.145,0.08,(0.55,1,0),"gold","UpperTorso",seg=16)
d_tube("ms_scrollstrap",C,[(-0.6,1.25,0.62),(0.0,0.6,0.72),(0.7,-0.1,0.7),(0.95,-0.3,0.55)],0.03,"darkleather","UpperTorso",cnt=6)
# book: corner caps, strap, clasp
for yy in (-0.51,-1.09):
    for zz in (-0.15,0.35):
        d_box("ms_bookcaps",C,(-1.29,yy,zz),(0.03,0.07,0.07),"gold","LowerTorso")
d_box("ms_bookstrap",C,(-1.29,-0.8,0.1),(0.02,0.08,0.52),"darkleather","LowerTorso")
d_tube("ms_bookchain",C,[(-1.15,-0.5,0.1),(-1.1,-0.45,0.0),(-0.95,-0.5,-0.25),(-0.75,-0.6,-0.55)],0.018,"gold","LowerTorso",cnt=5)
# tabard embroidery (swings with the tabard)
for zs,g in ((-1,"ms_tabard_f_det"),(1,"ms_tabard_b_det")):
    for sx in (-1,1):
        pts=[]
        for j in range(10):
            v=j/9; y=lerp(-0.6,-2.45,v); w=lerp(0.36,0.46,(-0.55-y)/2.05)-0.05
            pts.append((sx*w,y,zs*(0.86+0.05*((-0.55-y)/2.05)+0.012)))
        d_tube(g,C,pts,0.022,"gold","LowerTorso",cnt=6)
    d_star(g,C,(0,-1.2,zs*0.965),0.17,(0,0,zs),"gold","LowerTorso",points=8,inner=0.42,depth=0.03)
    for y in (-1.62,-1.9,-2.18):
        d_stud(g,C,(0,y,zs*(0.86+0.05*((-0.55-y)/2.05)+0.03)),0.045,"gem","LowerTorso",squash=0.5,axis=(0,0,zs))
for n in ("ms_tabard_f_gem","ms_tabard_b_gem"):
    o=bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o,do_unlink=True)

# ---- scholar variant: open academic gown, stole with tassels, satchel of scrolls, quill, ink ----
DROP=("ms_collar","ms_mantle","ms_tabard")
for o in list(coll(C).objects):
    if o.name.startswith(DROP):
        if o.name in LIST: LIST.remove(o.name)
        bpy.data.objects.remove(o,do_unlink=True)
def strip(name,path,width,role,attach,thick=0.03):
    bm=bmesh.new(); g=[]
    for (x,y,z) in path: g.append([bm.verts.new(rb(x+dx,y,z)) for dx in (-width/2,width/2)])
    for j in range(len(g)-1): bm.faces.new((g[j][0],g[j][1],g[j+1][1],g[j+1][0]))
    return F(new_obj(name,bm,C),role,attach,thick=thick,bevel=0,sub=1)
F(tube("ms_gown",C,0,0,rng(-0.34,1.3,8),lambda y:1.2,lambda y:0.74,n=5.0,cnt=56,a0=-math.pi/2+0.3,a1=3*math.pi/2-0.3,closed=False),"violet","UpperTorso",thick=0.045,bevel=0,sub=1)
F(tube("ms_yoke",C,0,0,rng(1.18,1.42,4),lambda y:lerp(1.0,0.6,sm((y-1.18)/0.24)),lambda y:lerp(0.72,0.46,sm((y-1.18)/0.24)),n=3.0,cnt=48,a0=-math.pi/2+0.35,a1=3*math.pi/2-0.35,closed=False),"violet","UpperTorso",thick=0.05,bevel=0,sub=1)
bm=bmesh.new(); g=[]
for j in range(11):
    v=j/10; y=lerp(-0.35,-3.2,v); w=lerp(1.0,1.2,v)
    g.append([bm.verts.new(rb(x,y,(0.78+0.25*v)+0.06*math.sin(x*7)*(0.4+v))) for x in rng(-w,w,15)])
for j in range(10):
    for i in range(14): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
F(new_obj("ms_gown_b",bm,C),"violet","LowerTorso",thick=0.04,bevel=0,sub=1)
d_tube("ms_gown_b_det",C,[(x,-3.2,1.03+0.06*math.sin(x*7)*1.4+0.02) for x in rng(-1.2,1.2,15)],0.03,"gold","LowerTorso",cnt=6)
for sx,nm in ((1,"R"),(-1,"L")):
    bm=bmesh.new(); g=[]
    for j in range(9):
        v=j/8; y=lerp(-0.35,-3.1,v)
        g.append([bm.verts.new(rb(sx*x,y,-(0.78+0.2*v))) for x in rng(0.42,1.12,5)])
    for j in range(8):
        for i in range(4): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    F(new_obj("ms_gown_f"+nm,bm,C),"violet","LowerTorso",thick=0.04,bevel=0,sub=1)
    d_tube("ms_gown_f"+nm+"_det",C,[(sx*0.42,lerp(-0.35,-3.1,v),-(0.8+0.2*v)) for v in rng(0,1,8)],0.03,"gold","LowerTorso",cnt=6)
    d_tube("ms_gown_f"+nm+"_det",C,[(sx*x,-3.1,-1.0) for x in rng(0.42,1.12,5)],0.03,"gold","LowerTorso",cnt=6)
# gown front edges on the torso (gold piping)
for sx in (-1,1):
    a=-math.pi/2+0.3 if sx>0 else 3*math.pi/2-0.3
    x,z=on_ring(0,0,1.21,0.75,5.0,a)
    d_tube("ms_gownpipe",C,[(x,y,z) for y in rng(-0.34,1.3,5)],0.025,"gold","UpperTorso",cnt=6)
# academic stole over the shoulders with tassels
for sx,S in ((1,"R"),(-1,"L")):
    strip("ms_stole"+S,[(sx*0.5,1.36,0.62),(sx*0.52,1.47,0.0),(sx*0.5,1.36,-0.62),(sx*0.5,1.1,-0.8)]+[(sx*0.5,y,-0.81) for y in rng(0.9,-0.3,5)],0.26,"blue","UpperTorso")
    for k in range(4):
        x=sx*0.5-0.09+0.06*k
        d_tube("ms_tassel"+S,C,[(x,-0.3,-0.83),(x,-0.55,-0.84)],0.015,"gold","UpperTorso",cnt=4)
    d_star("ms_stolestar"+S,C,(sx*0.5,0.4,-0.83),0.09,(0,0,-1),"gold","UpperTorso",points=6,inner=0.5,depth=0.02)
# scroll satchel on the right hip with rolled scrolls sticking out
d_box("ms_satchel",C,(1.25,-0.95,0.15),(0.28,0.62,0.72),"leather","LowerTorso",bevel=0.06)
d_box("ms_satchel_flap",C,(1.4,-0.73,0.15),(0.05,0.3,0.74),"darkleather","LowerTorso",bevel=0.02)
for k,(dz,h) in enumerate(((-0.18,0.35),(0.0,0.45),(0.2,0.3))):
    d_tube("ms_scrolls",C,[(1.22,-0.62,0.15+dz),(1.22,-0.62+h,0.15+dz)],0.075,"fur","LowerTorso",cnt=10)
    d_disc("ms_scrollcaps",C,(1.22,-0.62+h,0.15+dz),0.08,0.03,(0,1,0),"wood","LowerTorso",seg=10)
d_tube("ms_satchelstrap",C,[(1.12,-0.6,-0.4),(0.9,0.0,-0.78),(0.3,0.7,-0.82),(-0.5,1.35,-0.62),(-0.7,1.48,0.0),(-0.5,1.35,0.62),(0.3,0.7,0.82),(0.9,0.0,0.78),(1.12,-0.6,0.4)],0.035,"darkleather","UpperTorso",cnt=6)
# quill in a breast pocket and an ink bottle on the belt
d_box("ms_pocket",C,(0.6,0.75,-0.77),(0.32,0.32,0.03),"violet","UpperTorso",bevel=0.0)
d_tube("ms_quill",C,[(0.62,0.7,-0.8),(0.7,1.1,-0.82),(0.78,1.45,-0.84)],0.012,"fur","UpperTorso",cnt=4)
bm=bmesh.new(); vs=[]
for j in range(7):
    v=j/6; px=lerp(0.66,0.8,v); py=lerp(0.95,1.55,v); w=0.07*math.sin(math.pi*min(1,v*1.1))
    vs.append((bm.verts.new(rb(px-w,py,-0.83)),bm.verts.new(rb(px+w,py,-0.83))))
for j in range(6): bm.faces.new((vs[j][0],vs[j][1],vs[j+1][1],vs[j+1][0]))
_put(new_obj(_nm("ms_quill"),bm,C),"ms_quill","fur","UpperTorso","",thick=0.01)
d_stud("ms_ink",C,(-0.55,-0.85,-0.78),0.12,"gem","LowerTorso",squash=0.9,axis=(0,1,0))
d_disc("ms_ink_cap",C,(-0.55,-0.7,-0.78),0.06,0.08,(0,1,0),"wood","LowerTorso",seg=10)
# reading lens on a chain
d_tube("ms_lenschain",C,[(-0.38,1.0,-0.79),(-0.5,0.6,-0.83),(-0.62,0.35,-0.84)],0.01,"gold","UpperTorso",cnt=4)
d_ring("ms_lens",C,-0.62,0,0.25,0.11,0.11,2.0,0.03,"gold","UpperTorso",cnt=20,thick=0.02) if False else d_disc("ms_lens",C,(-0.62,0.22,-0.85),0.11,0.025,(0,0,-1),"gold","UpperTorso",seg=20)
d_disc("ms_lensglass",C,(-0.62,0.22,-0.865),0.085,0.02,(0,0,-1),"gem","UpperTorso",seg=20)
for n in list(LIST):
    if n.endswith("_R"):
        c=mirror_x(bpy.data.objects[n], n[:-2]+"_L", bpy.data.objects[n]["attach"].replace("Right","Left")); LIST.append(c.name)
for o in coll(C).objects:
    o["role"]=EXPORT_ROLE.get(o["role"],o["role"])
mirror_details(C)
JOINED=join_groups(C)
dg=bpy.context.evaluated_depsgraph_get(); tot=0
for o in coll(C).objects:
    e=o.evaluated_get(dg); me=e.to_mesh(); tot+=sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
print(len(coll(C).objects),"tris",tot)
