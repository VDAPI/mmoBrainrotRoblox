"""Pictures of the /film scenes without Studio: the place with its Blender models, boxes for figures and monsters.
  lune run tools/maps/filmcams.luau <dir>/cams.json
  python tools/maps/filmview.py <dir> <dir with <model>.glb> 6:1:4 7:1:0     (scene:take:eighth of the take)
Needs bpy (Blender as a module) and lune on the PATH; writes <dir>/r<scene>_<take>_<eighth>.jpg, upright 9:16.
"""
import json,math,os,subprocess,sys
W,GLB=sys.argv[1:3]
C={s['n']:s for s in json.load(open(f'{W}/cams.json'))}
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for spec in sys.argv[3:]:
    n,t,k=map(int,spec.split(':')); s=C[n]; a=s['takes'][t-1][k]
    pj=f'{W}/p{n}.json'
    if not os.path.exists(pj):
        x,z=a[5],a[6]; subprocess.run(['lune','run','tools/maps/placeview.luau',s['map'],pj,*map(str,(int(x)-240,int(z)-240,int(x)+240,int(z)+240))],cwd=REPO,check=True,capture_output=True)
    d=json.load(open(pj)); I=[1,0,0,0,1,0,0,0,1]
    def g(x,z):
        j=round((z-d['z1'])/d['step']);i=round((x-d['x1'])/d['step']); return d['heights'][j][i]
    d['pieces']=d['pieces']+[dict(s='box',size=[2.4,5.6,1.6],p=[x,g(x,z)+2.8,z],r=I,c='#D02020' if h else '#E08A20',m='') for x,z,h in s['figs'][:20]]
    for x,z,r in s['packs']:
        for q in range(5): d['pieces'].append(dict(s='box',size=[2,2.6,4],p=[x+r*math.cos(q*1.26),g(x,z)+1.3,z+r*math.sin(q*1.26)],r=I,c='#303040',m=''))
    qj=f'{W}/q{n}_{t}_{k}.json'; json.dump(d,open(qj,'w'))
    f=a[10]
    o=subprocess.run([sys.executable,f'{REPO}/tools/maps/placeview.py',qj,GLB,f'{W}/r{n}_{t}_{k}.jpg','--eye',*map(str,(a[0],a[8],a[2])),'--look',*map(str,(a[3],a[9],a[4])),'--fov',str(f),'--size','450x800','--samples','10'],capture_output=True,text=True)
    print(spec,[l for l in o.stdout.splitlines() if 'MODEL' in l], o.stderr[-200:])
