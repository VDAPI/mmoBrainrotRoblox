"""T.py film.json [t0 t1 dt]: angle of each arm (shoulder -> hand) over the horizon on screen, per view; T = both arms spread to
opposite sides within 25 deg of level."""
import sys,json,math
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import kin
Y={'gra':(150,.55),'przod':(-38,.22),'bok':(-90,.22)}
def cam(v):
    a,t=Y[v]; a=math.radians(a); d=[math.sin(a),-math.cos(a),t]; n=math.sqrt(sum(x*x for x in d)); d=[x/n for x in d]
    r=[math.cos(a),math.sin(a),0]; u=[d[1]*r[2]-d[2]*r[1],d[2]*r[0]-d[0]*r[2],d[0]*r[1]-d[1]*r[0]]
    return r,u
# blender = (-x, z?, y): the film flips; checked: gra screen x = .87x+.5z
def scr(p,v):
    r,u=cam(v); b=(-p[0],p[2],p[1]); return sum(a*c for a,c in zip(r,b)),sum(a*c for a,c in zip(u,b))
def main():
    ms=json.load(open(sys.argv[1])); t0,t1,dt=map(float,sys.argv[2:5]) if len(sys.argv)>4 else (.2,.9,.05)
    for m in ms:
        print('==',m['id'],m['weapon']); bad={}
        for i,f in enumerate(m['frames']):
            t=i/m['fps']; w=kin.worlds(f); out=[]
            for v in Y:
                an=[]
                for s in 'lr':
                    k=kin.side_x(s); a=scr(kin.ap(w['waist'],kin.P[s+'Shoulder']),v); g=scr(kin.grip(f,s),v)
                    dx,dy=g[0]-a[0],g[1]-a[1]; an.append((dx,dy,math.hypot(dx,dy),math.degrees(math.atan2(dy,abs(dx)))))
                L,R=an; T=L[0]*R[0]<0 and min(abs(L[0]),abs(R[0]))>.7 and abs(L[3])<25 and abs(R[3])<25
                if T: bad.setdefault(v,[]).append(round(t,3))
                out.append(f"{v} L{L[0]:5.2f} {L[3]:4.0f} R{R[0]:5.2f} {R[3]:4.0f}{' T' if T else '  '}")
            # flat T in the character's own frame: arms level and sideways
            fl=[]
            for s in 'lr':
                a=kin.ap(w['waist'],kin.P[s+'Shoulder']); g=kin.grip(f,s); d=[g[j]-a[j] for j in range(3)]
                fl.append((math.degrees(math.asin(d[1]/math.dist(g,a))),d))
            if t0-1e-6<=t<=t1+1e-6 and abs((t-t0)/dt-round((t-t0)/dt))<.5/m['fps']/dt-1e-6: print(f"{t:.3f}",' | '.join(out),' true el L%4.0f R%4.0f'%(fl[0][0],fl[1][0]))
        print('  T frames:',{k:(v[0],v[-1],len(v)) for k,v in bad.items()})
if __name__=='__main__': main()
