
# varkit: build a variant kit from a base class script (prefix swap), drop pieces, add new ones.
MARK='for n in list(LIST):\n    if n.endswith("_R")'
def variant(base, C, old, new, drop=(), add="", kit=None, hide=()):
    s=bpy.data.texts[base].as_string()
    import re
    s=re.sub(r'^C="[A-Za-z]+"', f'C="{C}"', s, count=1, flags=re.M)
    s=s.replace('"'+old, '"'+new).replace("f'"+old,"f'"+new)
    assert MARK in s, "marker"
    dropcode="\nfor _o in list(coll(C).objects):\n    if any(_o.name.startswith(p) for p in %r):\n        if _o.name in LIST: LIST.remove(_o.name)\n        bpy.data.objects.remove(_o,do_unlink=True)\n" % (tuple(drop),)
    s=s.replace(MARK, dropcode+"\n"+add+"\n"+MARK,1)
    for c in bpy.data.collections:
        if c.name!=C and c.name in ("Warrior","Cleric","Hunter","Mage") or c.name.startswith(("Warrior","Cleric","Hunter","Mage","NPC","Npc","FX_","G_")):
            if c.name!=C: c.hide_viewport=True; c.hide_render=True
    g={"bpy":bpy,"__name__":"v"}
    exec(s,g)
    coll_=bpy.data.collections[C]; coll_.hide_viewport=False; coll_.hide_render=False
    out=None
    if kit: out=g["export"](C,kit)
    return g, out
