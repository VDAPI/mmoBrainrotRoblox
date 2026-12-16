import json, sys, os
from PIL import Image, ImageDraw, ImageFont
spec = json.load(open('/home/user/scratch/full_spec.json'))
names = {}
for c in ['Warrior','Hunter','Mage','Cleric']:
    for n in json.load(open(f'/mnt/project-files/zespol/ikony-umiejetnosci/wejscie/{c}.json')): names[n['id']] = n['name']
for d in json.load(open('/mnt/project-files/zespol/ikony-umiejetnosci/wejscie/dirs.json')):
    names[f"dir_{d['class']}_{d['id']}"] = '» ' + (d['name'] or d['id'])
    if d.get('branchOf'): names[f"dir_{d['class']}_{d['branchOf']}_{d['id']}"] = '» ' + (d['name'] or d['id'])
for s in json.load(open('/mnt/project-files/zespol/ikony-umiejetnosci/wejscie/skills_missing.json')):
    names['skill_' + s['id']] = s['name']
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(sz):
    try: return ImageFont.truetype(FONT, sz)
    except: return ImageFont.load_default()
PL = {'Warrior':'Wojownik','Hunter':'Łowca','Mage':'Mag','Cleric':'Kapłan'}
def class_sheet(variant, cls, out):
    items = [s for s in spec if s['cls'] == cls]
    cols, cw, ch, ic = 10, 124, 132, 88
    rows = (len(items) + cols - 1) // cols
    W = Image.new('RGB', (cols * cw + 20, rows * ch + 70), (16, 16, 20)); d = ImageDraw.Draw(W)
    d.text((14, 14), f"{PL[cls]}: wariant {variant} ({len(items)} ikon, podpisy = nazwy w grze)", fill=(230, 200, 140), font=font(26))
    for i, it in enumerate(items):
        x, y = 10 + (i % cols) * cw, 60 + (i // cols) * ch
        im = Image.open(f"/home/user/scratch/out{variant}/{it['id']}.png").convert('RGB').resize((ic, ic), Image.LANCZOS)
        W.paste(im, (x + (cw - ic) // 2, y))
        if it['keystone']: d.rectangle([x + (cw - ic) // 2 - 2, y - 2, x + (cw + ic) // 2 + 1, y + ic + 1], outline=(230, 170, 60), width=2)
        nm = names.get(it['id'], it['id'])
        f = font(13)
        while d.textlength(nm, font=f) > cw - 6 and len(nm) > 4: nm = nm[:-2] + '…' if not nm.endswith('…') else nm[:-2] + '…'
        d.text((x + cw // 2, y + ic + 6), nm, fill=(200, 200, 205), font=f, anchor='ma')
    W.save(out)
if __name__ == '__main__':
    v = sys.argv[1]; od = sys.argv[2]; os.makedirs(od, exist_ok=True)
    for c in PL: class_sheet(v, c, f"{od}/{v}_{c}.png")
