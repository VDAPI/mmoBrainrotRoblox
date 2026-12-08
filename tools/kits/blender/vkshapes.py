
# shared shape helpers for the new variants (run inside the variant script namespace: C, F, _put, _nm, rb, lerp, sm, rng)
def vk_panel(name, role, attach, ytop, ybot, wtop, wbot, zf, nx=12, ny=14, thick=0.035, hem=None, grp=None, side=""):
    """grid panel x in [-w,w] (w lerps), y top->bottom, z=zf(x,y,v); hem(u)->extra drop at the bottom row"""
    bm=bmesh.new(); g=[]
    for j in range(ny+1):
        v=j/ny; y=lerp(ytop,ybot,v); w=lerp(wtop,wbot,v)
        row=[]
        for i in range(nx+1):
            u=i/nx; x=lerp(-w,w,u); yy=y-(hem(u)*v**3 if hem else 0)
            row.append(bm.verts.new(rb(x,yy,zf(x,yy,v))))
        g.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    o=new_obj(name if not grp else _nm(grp,side),bm,C)
    if grp: return _put(o,grp,role,attach,side,thick=thick,sub=1)
    return F(o,role,attach,thick=thick,bevel=0,sub=1)
def vk_leaf(grp, pos, d, n, L, W, role, attach, side="", curl=0.25, rows=6):
    """leaf blade from pos along d, its face normal ~n, curling toward n"""
    P=Vector(pos); D=Vector(d).normalized(); N=Vector(n); S=D.cross(N).normalized(); N=S.cross(D).normalized()
    bm=bmesh.new(); g=[]
    for j in range(rows+1):
        v=j/rows; w=W*math.sin(math.pi*min(1,v*1.05+0.04))**0.8
        c=P+D*L*v+N*(curl*L*v*v)
        g.append([bm.verts.new(rb(*(c+S*w*u-N*0.05*W*u*u))) for u in (-1,-0.5,0,0.5,1)])
    for j in range(rows):
        for i in range(4): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side,thick=0.012,sub=1)
def vk_horn(grp, base, d, bend, L, r, role, attach, side="", seg=10):
    """tapering curved horn: start at base, along d, bending toward bend"""
    P=Vector(base); D=Vector(d).normalized(); B=Vector(bend).normalized(); pts=[]
    for k in range(seg+1):
        v=k/seg; ang=v*1.3
        dirv=(D*math.cos(ang)+B*math.sin(ang)).normalized()
        P=P+dirv*(L/seg) if k else P
        pts.append((P.x,P.y,P.z,max(0.004,r*(1-v)**0.9)))
    return d_tube(grp,C,pts,r,role,attach,side,cnt=10)
def vk_spike(grp, pos, d, r, L, role, attach, side="", seg=6):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=0.0,depth=L,
        matrix=Matrix.Translation(rb(*(Vector(pos)+Vector(d).normalized()*L/2)))@Vector(rb(*d)).normalized().to_track_quat('Z','Y').to_matrix().to_4x4())
    return _put(new_obj(_nm(grp,side),bm,C),grp,role,attach,side,thick=0)
def vk_front(a,b,n,dz=0.0):
    """z of the front (negative z) of a superellipse body section at x"""
    def f(x,y,v):
        t=min(0.999,abs(x)/a); return -(b*(1-t**n)**(1/n))-dz
    return f
