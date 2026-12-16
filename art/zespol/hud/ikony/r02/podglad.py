#!/usr/bin/env python3
"""HUD R02 ikony (fala 4): preview of the icons added in wave 4 on the HUD's dark iron, at 32/48/64 px and 256 px.
python3 r02/podglad.py -> r02/podglad.html (render: tools/icons/render_svg.sh r02/podglad.html r02/podglad.png 1400 H)"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
NEW = ['menu', 'md_boss', 'md_event', 'md_moon', 'md_tourney', 'md_arena', 'md_timers', 'md_quests', 'crest_animal',
       'crest_humanoid', 'crest_undead', 'crest_beast', 'crest_elemental', 'crest_dragon', 'hunt', 'auto_potion', 'walk',
       'guide', 'bloodmoon', 'achievements', 'wardrobe', 'emotes', 'vip', 'whatsnew', 'layout']
src = lambda n: f'../svg/A/{n}.svg'
rows = ''.join(f'<div class="c"><img src="{src(n)}" width=32><img src="{src(n)}" width=48><img src="{src(n)}" width=64>'
               f'<span>{n}</span></div>' for n in NEW)
big = ''.join(f'<div class="b"><img src="{src(n)}" width=256><span>{n}</span></div>' for n in NEW)
html = ('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#151a27;font:13px sans-serif;color:#d9ceb4}'
        '.g{display:flex;flex-wrap:wrap;gap:6px;padding:10px}.c{background:#1e2433;border:1px solid #3a4050;padding:6px;'
        'display:flex;align-items:end;gap:6px;width:250px}.b{position:relative;background:#1e2433;width:272px;height:280px;'
        'text-align:center}.b img{margin:6px}.c span,.b span{display:block}</style>'
        f'<div class="g">{rows}</div><div class="g">{big}</div>')
open(os.path.join(HERE, 'podglad.html'), 'w').write(html)
