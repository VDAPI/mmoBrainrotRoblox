"""Left arm of v1b after the hit: every key solved from the previous key's angles, so the hand leaves the shoulder outwards and
not through the face. Run after oslona.py, before kin.py build:  python3 art/zespol/animacje/emberShield/lewa.py"""
import os
import sys,re
D=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path[:0]=[D+'../../../../tools/anim/film',D,D+'../fireball']
import kin; from kin import *; from ramiona import clip
sp={'__file__':D+'v1b.spec.py'}; src=open(D+'v1b.spec.py').read(); exec(src,sp)
L=[list(a) for a in sp['ARMS']['W']['l']]
for a in L: a[4]=max(-20,min(25,a[4])); a[5]=max(-12,min(12,a[5]))
LIM=[(-100,200),(-170,170),(-170,170),(0,140),(-20,25),(-12,12)]
x=list(L[3]); x[5]=max(-12,min(12,x[5])); L[3]=x
def path(p,q,s='l'):
    c=0; pk=0
    for u in (.15,.35,.5,.65,.85):
        m={j:[a+(b-a)*u for a,b in zip(p[j],q[j])] for j in q}; c+=clip(m,s,None)
        ga,gb,g=(ap(worlds(z)['lWrist'],(-.96,-.16,-.01)) for z in(p,q,m)); c+=.5*d2(g,[a+(b-a)*u for a,b in zip(ga,gb)])
    return c
import contextlib,io
def body(i):
    r=sp['ROWS'][i]
    with contextlib.redirect_stdout(io.StringIO()): return kin.solve('x',{'pose':{'root':r[3],'waist':r[4]},'rAnk':r[8],'lAnk':r[9],'look':r[10]},'forward','r',False)
def full(i,p): 
    b=dict(body(i)); b.update(lShoulder=p[:3],lElbow=[p[3],0,0],lWrist=[p[4],0,p[5]]); return b
B={i:body(i) for i in range(len(L))}
prev=x
for i in range(4,len(L)):
    r=sp['ROWS'][i]; f=chain(B[i],['lShoulder','lElbow','lWrist']); fe=chain(B[i],['lShoulder']); P=dict(B[i-1]); P.update(lShoulder=prev[:3],lElbow=[prev[3],0,0],lWrist=[prev[4],0,prev[5]])
    def cost(p):
        q=dict(B[i]); q.update(lShoulder=p[:3],lElbow=[p[3],0,0],lWrist=[p[4],0,p[5]])
        c=4*d2(ap(f([p[:3],[p[3]],[p[4],0,p[5]]]),(-.96,-.16,-.01)),r[5])+3e-5*d2(p,prev)+3*clip(q,'l',None)+path(P,q)
        if r[6]: c+=.15*d2(ap(fe([p[:3]]),(-.96,.8,0)),r[6])
        return c
    y,c=min((descend(cost,s,LIM,(16,8,4,2,1)) for s in (prev,[prev[0]-30,prev[1]-20,prev[2]-20,prev[3]-20,0,0],L[i])),key=lambda t:t[1])
    print(r[0],[round(v) for v in y],round(c,3)); L[i]=[round(v,1) for v in y]; prev=y
a=sp['ARMS']; 
for w in 'WS': a[w]['l']=[tuple(v) for v in L]
open(D+'v1b.spec.py','w').write(re.sub(r"^ARMS = .*$",lambda m:f"ARMS = {a}",src,flags=re.M))
