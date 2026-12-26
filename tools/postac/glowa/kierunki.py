"""directions of softer faces: every face keeps its character, only the bones go"""
from dataclasses import replace
def make(shape,look,d):
    s=shape;l=dict(look);w=s.neck>0;B=d=='B'
    k=dict(plump=0.12 if w else 0.01, oval=0.0 if w else s.oval, taper=s.taper*0.9 if w else 0.0, socket=0.68,
      jaw=s.jaw*0.75-(0.016 if w else -0.022), cheek=min(s.cheek,0.004)*0.6-0.022, cheek_full=max(s.cheek_full*0.4,0)+(0.012 if w else 0.0),
      chin_w=s.chin_w*0.6+(0.014 if w else 0.032), chin_z=s.chin_z*0.45-0.014, chin_y=-0.012 if w else 0.018, chin_soft=0.06,
      mound=s.mound+(0.004 if w else -0.006), nose_y=s.nose_y+0.004,
      ridge_k=s.ridge_k*0.84, brow=s.brow*0.6-0.003, nose_bridge=s.nose_bridge*0.5, nose_len=s.nose_len*0.6)
    if B:
        e=0.62 if w else 0.34   # how much bigger the eyes get
        k.update(eye_w=min(s.eye_w*(1+.17*e),0.272), eye_top=s.eye_top*(1+.34*e), eye_bot=s.eye_bot*(1+.22*e), iris=s.iris*(1+.32*e),
          eye_dz=-0.006*e, eye_dx=0.006*e, look_z=s.look_z+0.004,
          nose_k=s.nose_k*(0.90 if w else 0.94), nose_len=s.nose_len*0.5-(0.012 if w else 0.004),
          mouth_w=s.mouth_w+0.014, lips=s.lips+0.004)
    l.update(form_k=0.6 if not B else 0.55, folds=l.get('folds',0)*0.8, bags=l.get('bags',0)*0.65, fold_line=0.15, forehead=l.get('forehead',0)*0.4,
      contour=0, crow=l.get('crow',0)*0.5, blush=l.get('blush',0.16)*1.0+0.01, smile=l.get('smile',0.004)+(0.004 if B else 0.002))
    l['nose_ink']=l.get('nose_ink',1.0)*(0.85 if not B else 0.7)
    return replace(s,**k),l
