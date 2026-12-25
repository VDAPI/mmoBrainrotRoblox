"""Painters of the weapon forge: what a material looks like before it is baked into the theme's atlas.

A theme (motywy/mNNN.py) names its materials in MATS, e.g. {"stal": metal("#9fb0c8", engrave=0.5), "rog": bone(...)}.
Every maker takes hex colours; `lo` = the colour of hollows and dark grain, `wear` = of rubbed edges.
"""


def metal(c, lo=None, wear=None, edge=None, engrave=0.0, hammer=0.35, rough=0.34, metallic=0.75, rust=None, rust_amount=0.0,
          pattern="vines", scale=1.0):
    """Steel, iron, gold, silver. engrave 0..1 = depth of a chased pattern ("vines", "runes", "scales", "feathers", "waves"), scale = its
    size; edge = colour of the ground cutting edge; rust = colour of stains (patina, soot, verdigris)."""
    return dict(kind="metal", c=c, lo=lo, wear=wear, edge=edge, engrave=engrave, hammer=hammer, rough=rough, metallic=metallic,
                rust=rust, rust_amount=rust_amount, pattern=pattern, scale=scale)


def wood(c, lo=None, wear=None, bark=0.0, moss=None, moss_amount=0.0, rough=0.75, scale=1.0):
    """Hafts, stocks, roots (bark 0..1 = cracked and knotty)."""
    return dict(kind="wood", c=c, lo=lo, wear=wear, bark=bark, moss=moss, moss_amount=moss_amount, rough=rough, metallic=0.0, scale=scale)


def leather(c, lo=None, wear=None, wrap=0.0, cross=False, rough=0.7, grain=0.5):
    """wrap = pitch in studs of a strap wound round a grip (0 = plain hide), cross = wound both ways; grain = wrinkles."""
    return dict(kind="leather", c=c, lo=lo, wear=wear, wrap=wrap, cross=cross, rough=rough, metallic=0.0, grain=grain)


def bone(c, lo=None, wear=None, cracks=0.4, rings=0.0, rough=0.55, tip=None):
    """Bone, ivory, horn, claw. rings 0..1 = growth rings across; tip = colour towards the point (corner value e -> 0)."""
    return dict(kind="bone", c=c, lo=lo, wear=wear, cracks=cracks, rings=rings, rough=rough, metallic=0.0, tip=tip)


def gem(c, lo=None, core=None, veins=0.7, rough=0.12, scale=1.0, metallic=0.0):
    """Crystals, orbs, embers, magic: from lo in the depth to c to core in its bright veins."""
    return dict(kind="gem", c=c, lo=lo, core=core, veins=veins, rough=rough, metallic=metallic, scale=scale)


def cloth(c, lo=None, wear=None, weave=0.5, trim=None, rough=0.9):
    return dict(kind="cloth", c=c, lo=lo, wear=wear, weave=weave, trim=trim, rough=rough, metallic=0.0)


def fur(c, lo=None, wear=None, rough=0.95):
    return dict(kind="fur", c=c, lo=lo, wear=wear, rough=rough, metallic=0.0)


def feather(c, lo=None, tip=None, rough=0.8):
    """A vane: barbs slant from the shaft (the middle of the chart), tip = colour of its rim (corner value e -> 0)."""
    return dict(kind="feather", c=c, lo=lo, tip=tip, rough=rough, metallic=0.0)


def scales(c, lo=None, wear=None, size=0.14, rough=0.45, metallic=0.2):
    """Reptile or dragon hide."""
    return dict(kind="scales", c=c, lo=lo, wear=wear, size=size, rough=rough, metallic=metallic)


def paper(c="#d8c9a0", lo="#8a7448", rough=0.9):
    """The block of a book's pages (lines run along the chart's Y)."""
    return dict(kind="paper", c=c, lo=lo, rough=rough, metallic=0.0)


def stone(c, lo=None, wear=None, cracks=0.5, glow=None, rough=0.85):
    """Rock, obsidian, slag; glow = colour of the light in its cracks."""
    return dict(kind="stone", c=c, lo=lo, wear=wear, cracks=cracks, glow=glow, rough=rough, metallic=0.0)


def srgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def lin(h):
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in srgb(h))


def mixhex(a, b, t):
    p, q = srgb(a), srgb(b)
    return "#" + "".join(f"{int(round((x + (y - x) * t) * 255)):02x}" for x, y in zip(p, q))


class G:
    """Short words for shader nodes."""

    def __init__(self, tree):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links

    def put(self, sock, v):
        if v is None:
            return
        if hasattr(v, "is_output"):
            self.l.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = (*lin(v), 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=0.0):
        n = self.n.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)

    def step(self, x, a, b, y0=0.0, y1=1.0):
        n = self.n.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        if a > b:
            a, b, y0, y1 = b, a, y1, y0
        for i, v in enumerate((x, a, b, y0, y1)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.n.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = mode
        n.clamp_factor = True
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def xyz(self, x, y, z=0.0):
        n = self.n.new("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.put(s, v)
        return n.outputs[0]

    def noise(self, vec, scale, detail=3.0, rough=0.55, dist=0.0):
        n = self.n.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs[0]

    def voronoi(self, vec, scale, feature="F1", rnd=1.0):
        n = self.n.new("ShaderNodeTexVoronoi")
        n.feature = feature
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rnd
        return n.outputs["Distance"]


def build(name, s, ao_dist=0.35):
    """The Blender material of a spec: nodes "colour", "data" (metal / rough as an emission) and "real" (a Principled
    shader with the bump) wait for build.py to connect one to the output."""
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    g = G(m.node_tree)
    g.n.clear()
    src = g.n.new("ShaderNodeUVMap")
    src.uv_map = "src"
    sp = g.n.new("ShaderNodeSeparateXYZ")
    g.l.new(src.outputs[0], sp.inputs[0])
    u, v = sp.outputs[0], sp.outputs[1]
    uv = src.outputs[0]
    at = g.n.new("ShaderNodeAttribute")
    at.attribute_name = "e"
    e = at.outputs["Fac"]
    # an object drawn smaller on the board says so (its property "k"), so rubbed edges look there as they will be baked
    ob = g.n.new("ShaderNodeAttribute")
    ob.attribute_type = "OBJECT"
    ob.attribute_name = "k"
    k_ = ob.outputs["Fac"]
    ao = g.n.new("ShaderNodeAmbientOcclusion")
    g.put(ao.inputs["Distance"], g.mul(k_, ao_dist))
    ao.samples = 5
    ao = ao.outputs["AO"]
    geo = g.n.new("ShaderNodeNewGeometry")
    bev = g.n.new("ShaderNodeBevel")
    bev.samples = 4
    # none on ground edges: a wedge thinner than the radius would average its two faces into a normal that looks at neither
    dull = g.step(e, 0.3, 1.0)
    g.put(bev.inputs["Radius"], g.mul(g.mul(k_, 0.022), dull))
    dot = g.n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    g.l.new(bev.outputs[0], dot.inputs[0])
    g.l.new(geo.outputs["Normal"], dot.inputs[1])
    corner = g.mul(g.step(dot.outputs["Value"], 0.93, 0.72), g.step(ao, 0.35, 0.8))

    k = s["kind"]
    c = s["c"]
    lo = s.get("lo") or mixhex(c, "#0a0a10", 0.62)
    wear = s.get("wear") or mixhex(c, "#ffffff", 0.45)
    big = g.noise(uv, 2.3, 4, 0.6)
    fine = g.noise(uv, 14, 4, 0.65)
    h = g.mul(fine, 0.25)
    rough = s["rough"]
    metal_ = s["metallic"]
    glow = None

    if k == "metal":
        col = g.mix(g.step(g.add(g.mul(big, 0.7), g.mul(fine, 0.3)), 0.32, 0.66), mixhex(lo, c, 0.35), c)
        # light lying on steel in long slanting bands, as the icons are drawn
        sheen = g.math("SINE", g.add(g.mul(v, 3.1), g.add(g.mul(u, 4.0), g.mul(big, 5.0))))
        col = g.mix(g.mul(g.step(sheen, 0.45, 1.0), 0.38), col, wear)
        col = g.mix(g.mul(g.step(sheen, -0.35, -1.0), 0.42), col, lo)
        ham = g.voronoi(uv, 9, "SMOOTH_F1")
        h = g.add(g.mul(ham, 0.5 * s["hammer"]), g.mul(fine, 0.12))
        if s["engrave"] > 0:
            q = s["scale"]
            if s["pattern"] == "runes":
                a = g.math("FRACT", g.mul(v, 5.5 / q))
                b = g.math("ABSOLUTE", g.sub(g.math("FRACT", g.add(g.mul(u, 6.5 / q), g.mul(g.math("PINGPONG", g.mul(v, 5.5 / q), 1.0), 0.6))), 0.5))
                line = g.math("MAXIMUM", g.step(b, 0.10, 0.04), g.mul(g.step(a, 0.16, 0.08), g.step(g.noise(uv, 9 / q, 0), 0.5, 0.52)))
            elif s["pattern"] == "scales":
                line = g.step(_scales(g, u, v, 0.16 * q), 0.72, 0.98)
            elif s["pattern"] == "feathers":
                a = g.math("FRACT", g.sub(g.mul(v, 9 / q), g.mul(g.math("ABSOLUTE", g.sub(g.math("FRACT", g.mul(u, 2.6 / q)), 0.5)), 5)))
                line = g.step(a, 0.22, 0.05)
            elif s["pattern"] == "waves":
                a = g.math("SINE", g.add(g.mul(v, 30 / q), g.mul(g.math("SINE", g.mul(u, 24 / q)), 1.6)))
                line = g.step(a, 0.62, 0.95)
            else:  # vines: warped rings, as chased scrolls
                w = g.noise(uv, 3.2 / q, 1.5, 0.5, 1.2)
                a = g.math("ABSOLUTE", g.sub(g.math("FRACT", g.mul(w, 9)), 0.5))
                line = g.step(a, 0.13, 0.05)
            line = g.mul(line, s["engrave"])
            col = g.mix(g.mul(line, 0.85), col, lo)
            h = g.sub(h, g.mul(line, 0.9))
        if s.get("rust") and s["rust_amount"] > 0:
            r = g.step(g.add(g.noise(uv, 5, 5, 0.7), g.mul(g.sub(0.75, ao), 0.35)), 0.72 - 0.35 * s["rust_amount"], 0.82 - 0.3 * s["rust_amount"])
            col = g.mix(g.mul(r, 0.85), col, s["rust"])
            rough = g.add(rough, g.mul(r, 0.35))
        # the ground edge: a bright line, then a grey polish
        ed = s.get("edge") or mixhex(wear, "#ffffff", 0.35)
        col = g.mix(g.step(e, 0.32, 0.0, 0.0, 0.85), col, ed)
        corner = g.mul(g.mul(corner, 0.8), g.step(e, 0.5, 1.0))
    elif k == "wood":
        q = s["scale"]
        warp = g.noise(uv, 2.5, 2)
        p = g.xyz(g.add(g.mul(u, 11 / q), g.mul(warp, 1.6)), g.mul(v, 1.1 / q))
        grain = g.noise(p, 2.2, 5, 0.6, 0.4)
        col = g.mix(g.step(grain, 0.36, 0.62), lo, c)
        h = g.mul(grain, 0.8)
        if s["bark"] > 0:
            cr = g.voronoi(g.xyz(g.add(g.mul(u, 2.3), g.mul(warp, 0.5)), g.mul(v, 0.75)), 4.2 / q, "DISTANCE_TO_EDGE")
            crack = g.step(cr, 0.16, 0.02)
            col = g.mix(g.mul(crack, 0.85 * s["bark"]), col, mixhex(lo, "#050505", 0.5))
            h = g.sub(h, g.mul(crack, 1.2 * s["bark"]))
        if s.get("moss") and s["moss_amount"] > 0:
            f = g.step(g.add(g.noise(uv, 4, 4, 0.7), g.mul(g.sub(0.8, ao), 0.3)), 0.68 - 0.3 * s["moss_amount"], 0.76 - 0.28 * s["moss_amount"])
            col = g.mix(f, col, g.mix(g.step(fine, 0.35, 0.65), mixhex(s["moss"], "#0a0f05", 0.5), s["moss"]))
            h = g.add(h, g.mul(f, 0.8))
        corner = g.mul(corner, 0.7)
    elif k == "leather":
        w = g.voronoi(uv, 16, "DISTANCE_TO_EDGE")
        crease = g.mul(g.step(w, 0.07, 0.0), s["grain"])
        col = g.mix(g.step(big, 0.3, 0.7), mixhex(lo, c, 0.45), c)
        col = g.mix(g.mul(crease, 0.6), col, lo)
        h = g.sub(g.mul(fine, 0.2), g.mul(crease, 0.35))
        if s["wrap"] > 0:
            ps = [(1, 0.55)] + ([(-1, 0.55)] if s["cross"] else [])
            hh = None
            for sg, sl in ps:
                f = g.math("FRACT", g.add(g.mul(v, 1 / s["wrap"]), g.mul(u, sg * sl / s["wrap"])))
                r = g.math("SQRT", g.math("MAXIMUM", g.sub(1.0, g.math("POWER", g.mul(g.sub(f, 0.5), 2.0), 2.0)), 0.0))
                hh = r if hh is None else g.math("MINIMUM", hh, r)
            col = g.mix(g.step(hh, 0.75, 0.15), col, mixhex(lo, "#000000", 0.45))
            col = g.mix(g.mul(g.step(hh, 0.9, 1.0), 0.35), col, wear)
            h = g.add(g.mul(h, 0.5), g.mul(hh, 1.6))
        corner = g.mul(corner, 0.55)
    elif k == "bone":
        col = g.mix(g.step(big, 0.3, 0.68), mixhex(lo, c, 0.4), c)
        cr = g.voronoi(g.xyz(g.mul(u, 1.8), g.mul(v, 0.45)), 6, "DISTANCE_TO_EDGE")
        crack = g.mul(g.step(cr, 0.045, 0.0), s["cracks"])
        col = g.mix(crack, col, lo)
        h = g.sub(g.mul(fine, 0.25), g.mul(crack, 0.8))
        if s["rings"] > 0:
            r = g.math("SINE", g.add(g.mul(v, 70), g.mul(big, 7)))
            col = g.mix(g.mul(g.step(r, 0.1, 1.0), 0.6 * s["rings"]), col, lo)
            h = g.add(h, g.mul(r, 0.35 * s["rings"]))
        if s.get("tip"):
            col = g.mix(g.step(e, 0.95, 0.5), col, s["tip"])
    elif k == "gem":
        core = s.get("core") or mixhex(c, "#ffffff", 0.7)
        q = s["scale"]
        n1 = g.noise(uv, 3.0 / q, 3, 0.6, 1.5)
        ridge = g.math("ABSOLUTE", g.sub(g.noise(uv, 3.6 / q, 4, 0.6, 0.8), 0.5))
        col = g.mix(g.step(n1, 0.3, 0.62), lo, c)
        col = g.mix(g.mul(g.step(ridge, 0.055, 0.0), s["veins"]), col, core)
        col = g.mix(g.mul(g.step(n1, 0.58, 0.78), 0.7), col, core)
        h = g.mul(fine, 0.03)
        wear = core
        corner = g.mul(corner, 0.8)
        glow = True
    elif k == "cloth":
        a = g.math("SINE", g.mul(u, 170))
        b = g.math("SINE", g.mul(v, 170))
        wv = g.mul(g.add(a, b), 0.25)
        col = g.mix(g.step(big, 0.28, 0.7), lo, c)
        fold = g.math("SINE", g.add(g.mul(u, 22), g.mul(big, 6)))
        col = g.mix(g.mul(g.step(fold, 0.2, -0.9), 0.45), col, lo)
        h = g.add(g.mul(wv, 0.35 * s["weave"]), g.mul(fold, 0.5))
        if s.get("trim"):
            col = g.mix(g.step(e, 0.5, 0.3), col, s["trim"])
    elif k == "fur":
        p = g.xyz(g.mul(u, 30), g.add(g.mul(v, 3.0), g.mul(big, 1.5)))
        a = g.noise(p, 1.3, 4, 0.65)
        col = g.mix(g.step(a, 0.35, 0.66), lo, c)
        col = g.mix(g.mul(g.step(a, 0.62, 0.8), 0.6), col, wear)
        h = g.mul(a, 1.6)
        corner = g.mul(corner, 0.2)
    elif k == "feather":
        # barbs run up and out from the shaft: the chart's X = 0 is the shaft for leaf(), any X works as slanting barbs
        a = g.noise(g.xyz(g.add(g.mul(u, 9), 0), g.sub(g.mul(v, 26), g.mul(g.math("ABSOLUTE", u), 30))), 1.0, 3, 0.6)
        col = g.mix(g.step(a, 0.36, 0.62), lo, c)
        if s.get("tip"):
            col = g.mix(g.step(e, 0.75, 0.1), col, s["tip"])
        h = g.mul(a, 1.1)
        corner = g.mul(corner, 0.3)
    elif k == "scales":
        d = _scales(g, u, v, s["size"])
        col = g.mix(g.step(d, 0.35, 0.95), c, lo)
        col = g.mix(g.mul(g.step(d, 0.3, 0.0), 0.5), col, wear)
        col = g.mix(g.mul(g.step(big, 0.55, 0.3), 0.5), col, lo)
        h = g.mul(g.sub(1.0, d), 1.8)
    elif k == "paper":
        a = g.noise(g.xyz(g.mul(u, 60), g.mul(v, 1.2)), 1.0, 2, 0.6)
        col = g.mix(g.step(a, 0.38, 0.6), lo, c)
        h = g.mul(a, 0.8)
        wear = c
    else:  # stone
        col = g.mix(g.step(g.add(g.mul(big, 0.6), g.mul(fine, 0.4)), 0.32, 0.66), lo, c)
        cr = g.voronoi(g.add_vec(uv, big) if hasattr(g, "add_vec") else uv, 4.5, "DISTANCE_TO_EDGE")
        crack = g.mul(g.step(cr, 0.07, 0.0), s["cracks"])
        col = g.mix(crack, col, s.get("glow") or lo)
        if s.get("glow"):
            col = g.mix(g.mul(g.step(cr, 0.2, 0.05), 0.35), col, s["glow"])
        h = g.sub(g.mul(fine, 0.6), g.mul(crack, 1.3))

    dirt = g.step(ao, 0.12, 0.86)
    if k == "gem":
        col = g.mix(g.step(ao, 0.0, 0.5, 0.45, 0.0), col, lo)
    else:
        col = g.mix(dirt, g.mix(0.72, col, mixhex(lo, "#020204", 0.55)), col)
    col = g.mix(corner, col, wear)

    em = g.n.new("ShaderNodeEmission")
    em.name = "colour"
    g.put(em.inputs[0], col)
    d = g.n.new("ShaderNodeCombineColor")
    g.put(d.inputs[0], 1.0)
    g.put(d.inputs[1], rough)
    g.put(d.inputs[2], metal_)
    em2 = g.n.new("ShaderNodeEmission")
    em2.name = "data"
    g.l.new(d.outputs[0], em2.inputs[0])
    bump = g.n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    g.put(bump.inputs["Distance"], g.mul(k_, 0.02))
    g.put(bump.inputs["Height"], h)
    b2 = g.n.new("ShaderNodeBevel")
    b2.samples = 4
    g.put(b2.inputs["Radius"], g.mul(g.mul(k_, 0.014), dull))
    g.l.new(b2.outputs[0], bump.inputs["Normal"])
    p = g.n.new("ShaderNodeBsdfPrincipled")
    p.name = "real"
    g.put(p.inputs["Base Color"], col)
    g.put(p.inputs["Roughness"], rough)
    g.put(p.inputs["Metallic"], metal_)
    g.l.new(bump.outputs[0], p.inputs["Normal"])
    if glow:
        g.put(p.inputs["Emission Color"], col)
        p.inputs["Emission Strength"].default_value = 0.35
    o = g.n.new("ShaderNodeOutputMaterial")
    o.name = "out"
    g.l.new(p.outputs[0], o.inputs[0])
    return m


def _scales(g, u, v, size):
    """0 in the middle of a scale to 1 on its rim: rows of round scales, every other row moved half a step."""
    a = g.mul(u, 1 / size)
    b = g.mul(v, 1 / (size * 0.75))
    row = g.math("FLOOR", b)
    x = g.sub(g.math("FRACT", g.add(a, g.mul(g.math("MODULO", row, 2.0), 0.5))), 0.5)
    y = g.sub(b, row)
    return g.math("SQRT", g.add(g.mul(g.mul(x, x), 2.6), g.mul(g.mul(y, y), 0.75)))


def use(m, which):
    """Connects "colour", "data" or "real" to the output."""
    t = m.node_tree
    t.links.new(t.nodes[which].outputs[0], t.nodes["out"].inputs[0])
