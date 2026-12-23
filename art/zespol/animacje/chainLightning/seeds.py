"""Picks, for each key's weapon arm, the solution whose joint path between the keys is cleanest; writes SEEDS into the spec."""
import sys,re,math,random,io,contextlib
sys.path.insert(0,'/home/user/mmobrainrotroblox/tools/anim/film')
import kin
from kin import *
def inv(m,p):
    q=[p[i]-m[i][3] for i in range(3)]; return [sum(m[i][k]*q[i] for i in range(3)) for k in range(3)]
def norm(v):
    n=math.sqrt(sum(x*x for x in v)) or 1; return [x/n for x in v]
def clip(p,mode,rng):
    w=worlds(p); d=ap(w['rWrist'],AXIS[mode],0); g=ap(w['rWrist'],(.96,-.16,-.01)); pen=0
    pts=[[g[i]+d[i]*(rng[0]+(rng[1]-rng[0])*k/10) for i in range(3)] for k in range(11)]
    arm=[ap(w['rWrist'],(.96,0,0)),ap(w['rElbow'],(.96,.8,0)),ap(w['rElbow'],(.96,.45,0))]
    for q,m in [(x,.12) for x in pts]+[(x,.05) for x in arm]:
        h=inv(w['neck'],q); pen+=max(0,.68+m-math.dist(h,(0,2.45,0)))
        t=inv(w['waist'],q); pen+=max(0,min(.72+m-abs(t[0]),.38+m-abs(t[2]),.75-abs(t[1]-1.05)))
        for s in 'rl':
            for j,lo,hi in(('Hip',-1.02,0),('Knee',-1.95,-1.02)):
                l=inv(w[s+j],q)
                if lo<l[1]<hi: pen+=max(0,.26+m/2-math.hypot(l[0]-side_x(s)*.34,l[2]))
        pen+=max(0,-2.15-q[1])
    return pen
def run(keys,mode,rng):
    random.seed(4); cands=[]
    for t,n,e,sp in keys:
        base={k:v for k,v in sp.items()}; a=sp['arm']; base.pop('arm')
        with contextlib.redirect_stdout(io.StringIO()): pose=kin.solve('x',base,mode,'r',False)
        want=direction(a[1],a[2]); f=chain(pose,['rShoulder','rElbow','rWrist'])
        def cost(p):
            m=f([p[:3],[p[3]],[p[4],0,p[5]]])
            return d2(ap(m,(.96,-.16,-.01)),a[0])+2*d2(ap(m,AXIS[mode],0),want)
        lim=[(-90,180),(-90,90),(-120,120),(0,140),(-60,60),(-60,60)]; L=[]
        for _ in range(26):
            x0=[random.uniform(-60,175),random.uniform(-80,80),random.uniform(-90,90),random.uniform(5,110),random.uniform(-60,30),random.uniform(-40,40)]
            x,c=descend(cost,x0,lim,(16,8,4,2,1))
            p=dict(pose,rShoulder=x[:3],rElbow=[x[3],0,0],rWrist=[x[4],0,x[5]])
            L.append((c*6+clip(p,mode,rng)*3,p,x))
        L.sort(key=lambda r:r[0]); cands.append(L[:14])
    def trans(p,q):
        w0,w1=worlds(p),worlds(q); s=0
        ga,gb=(ap(w['rWrist'],(.96,-.16,-.01)) for w in(w0,w1)); da,db=(ap(w['rWrist'],AXIS[mode],0) for w in(w0,w1))
        for u in(.2,.4,.6,.8):
            m={j:[x+(y-x)*u for x,y in zip(p[j],q[j])] for j in q}
            w=worlds(m); g=ap(w['rWrist'],(.96,-.16,-.01)); d=ap(w['rWrist'],AXIS[mode],0)
            s+=d2(g,[x+(y-x)*u for x,y in zip(ga,gb)])*.35+d2(d,norm([x+(y-x)*u for x,y in zip(da,db)]))*.5+clip(m,mode,rng)*1.5
        return s
    rest={j:[0]*len(v) for j,v in cands[0][0][1].items()}
    best=[(c+.3*trans(rest,p),[i]) for i,(c,p,x) in enumerate(cands[0])]
    for k in range(1,len(cands)):
        new=[]
        for i,(c,p,x) in enumerate(cands[k]):
            new.append(min((b+c+trans(cands[k-1][path[-1]][1],p),path+[i]) for b,path in best))
        best=new
    tot,path=min((b+.4*trans(cands[-1][pt[-1]][1],{j:[0]*len(v) for j,v in rest.items()}),pt) for b,pt in best)
    print(f'total {tot:.2f}', [round(cands[k][i][0],2) for k,i in enumerate(path)],'steps',[round(trans(cands[k][path[k]][1],cands[k+1][path[k+1]][1]),2) for k in range(len(path)-1)])
    return [tuple(round(v,1) for v in cands[k][i][2]) for k,i in enumerate(path)]
for path in sys.argv[1:]:
    src=open(path).read(); src2=re.sub(r'^SEEDS = .*$','SEEDS = {}',src,flags=re.M)
    sp={}; exec(src2,sp)
    s={'W':run(sp['KEYS'],'forward',(.15,1.3)),'S':run(sp['VARIANTS'][0]['keys'],'upright',(-2.0,2.2))}
    line='SEEDS = {'+', '.join(f'"{k}": {v}' for k,v in s.items())+'}'
    open(path,'w').write(re.sub(r'^SEEDS = .*$',lambda m:line,src,flags=re.M))
