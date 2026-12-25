--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1, the orange ball with a white cube on the ground): the shapes of a loot pouch and a
-- loot chest (Logic/LootLook picks which) as plain primitives in the drop's ground frame (+Y up, the front towards -Z,
-- the ground at y = 0). Vfx/LootModel builds them from Parts until the owner's Blender models are imported
-- (ReplicatedStorage.Assets.Loot, tools/loot/build_loot.py, same sizes); tools/loot/dump_shapes.luau writes the list as
-- JSON for tools/loot/preview_parts.py, which renders the Part version in Blender to check how it looks. Pure.
--   shape: block (a Part), wedge (a WedgePart: bottom, a back face at +Z and the slope from the front bottom edge to the
--     back top edge), blob (an ellipsoid: a sphere mesh fitted to `size`), ball (a sphere, size[1] across), cyl (a
--     cylinder along its own X, Roblox's way: size = { length, diameter, diameter })
--   right / up: the primitive's X and Y axes (its frame is CFrame.fromMatrix(pos, right, up))
--   color: a PALETTE key, or "accent" (the drop's rarity colour)
--   detail: left out on low graphics quality; glow: Neon (a gem glowing in the chest's gold); lid: turns with the
--   chest's lid (already turned in the list); light / brightness: a point light of the accent colour

local LootShapes = {}

export type Vec = { number }

export type Shape = "block" | "wedge" | "blob" | "ball" | "cyl"

export type Prim = {
	name: string,
	shape: Shape,
	size: Vec,
	pos: Vec,
	right: Vec,
	up: Vec,
	color: string,
	mat: string,
	detail: boolean?,
	shadow: boolean?,
	glow: boolean?,
	lid: boolean?,
	light: number?, -- a point light of the accent colour this many studs wide
	brightness: number?,
	transparency: number?,
}

LootShapes.PALETTE = table.freeze({
	leather = "#7A5130",
	leatherDark = "#5A3A22",
	leatherLight = "#946640",
	patch = "#A27C50",
	cord = "#D6BC85",
	thread = "#EADFC0",
	gold = "#E3B341",
	iron = "#3F3C3A",
	brass = "#B98E4E",
	wood = "#7A5232",
	woodLid = "#845937",
	woodDark = "#553821",
	keyhole = "#171310",
	ribbon = "#B23A52",
	horn = "#A8977C",
} :: { [string]: string })

-- Material of a colour key on a Blender model's MeshPart (its pieces are coloured by name: `<piece>-<key>`). Plain
-- materials: the shape carries the detail, and a material's texture would follow the mesh's UVs.
LootShapes.MESH_MATERIAL = table.freeze({
	gold = "Metal",
	iron = "Metal",
	brass = "Metal",
	keyhole = "SmoothPlastic",
	wood = "Wood",
	woodLid = "Wood",
	woodDark = "Wood",
	accent = "Glass",
} :: { [string]: string })

-- The pieces in the rarity's colour (key "accent"): their material and light, the same on Parts and on a Blender
-- model's MeshParts (the "lid…" ones turn with the lid).
export type Accent = { mat: string, light: number?, brightness: number? }
LootShapes.ACCENT = table.freeze({
	bead = { mat = "Glass" },
	heapGem = { mat = "Neon", light = 8, brightness = 2 }, -- the glowing core of the heap
	heapJewel = { mat = "Glass" },
	lidGem = { mat = "Glass", light = 5, brightness = 1 },
} :: { [string]: Accent })

-- Height of the built pouch and of the closed chest (a Blender model is scaled to it).
LootShapes.POUCH_HEIGHT = 2
LootShapes.CHEST_HEIGHT = 1.55

-- The chest: body top, the lid's axis and radius, its hinge (the back top edge) and the planks of its dome.
local CHEST = {
	width = 1.9,
	depth = 1.25,
	top = 0.92,
	radius = 0.625,
	planks = 5,
	plank = 0.08,
	cap = 0.06,
	wall = 0.1,
}
LootShapes.HINGE = table.freeze({ 0, CHEST.top, CHEST.radius }) :: Vec

-- Vectors and 3x3 rotations (rows) ------------------------------------------------------------------------------------

type Mat = { { number } }

local function vadd(a: Vec, b: Vec): Vec
	return { a[1] + b[1], a[2] + b[2], a[3] + b[3] }
end

local function vsub(a: Vec, b: Vec): Vec
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end

local function vscale(a: Vec, s: number): Vec
	return { a[1] * s, a[2] * s, a[3] * s }
end

local function cross(a: Vec, b: Vec): Vec
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

local function length(a: Vec): number
	return math.sqrt(a[1] * a[1] + a[2] * a[2] + a[3] * a[3])
end

local function unit(a: Vec): Vec
	local l = length(a)
	return if l > 1e-9 then vscale(a, 1 / l) else { 0, 1, 0 }
end

local function mul(a: Mat, b: Mat): Mat
	local out: Mat = { { 0, 0, 0 }, { 0, 0, 0 }, { 0, 0, 0 } }
	for i = 1, 3 do
		for j = 1, 3 do
			out[i][j] = a[i][1] * b[1][j] + a[i][2] * b[2][j] + a[i][3] * b[3][j]
		end
	end
	return out
end

local function apply(m: Mat, v: Vec): Vec
	return {
		m[1][1] * v[1] + m[1][2] * v[2] + m[1][3] * v[3],
		m[2][1] * v[1] + m[2][2] * v[2] + m[2][3] * v[3],
		m[3][1] * v[1] + m[3][2] * v[2] + m[3][3] * v[3],
	}
end

-- The rotation whose X and Y axes are `x` and `y` (Z = X x Y).
local function columns(x: Vec, y: Vec): Mat
	local z = cross(x, y)
	return { { x[1], y[1], z[1] }, { x[2], y[2], z[2] }, { x[3], y[3], z[3] } }
end

local I: Mat = { { 1, 0, 0 }, { 0, 1, 0 }, { 0, 0, 1 } }

-- Roblox's CFrame.Angles(a, 0, 0), (0, a, 0), (0, 0, a).
local function rx(a: number): Mat
	local c, s = math.cos(a), math.sin(a)
	return { { 1, 0, 0 }, { 0, c, -s }, { 0, s, c } }
end
local function ry(a: number): Mat
	local c, s = math.cos(a), math.sin(a)
	return { { c, 0, s }, { 0, 1, 0 }, { -s, 0, c } }
end
local function rz(a: number): Mat
	local c, s = math.cos(a), math.sin(a)
	return { { c, -s, 0 }, { s, c, 0 }, { 0, 0, 1 } }
end

-- A rotation whose X axis runs along `dir` (a rod, a coin's face).
local function along(dir: Vec): Mat
	local x = unit(dir)
	local hint: Vec = if math.abs(x[2]) > 0.95 then { 1, 0, 0 } else { 0, 1, 0 }
	local z = unit(cross(x, hint))
	local y = cross(z, x)
	return { { x[1], y[1], z[1] }, { x[2], y[2], z[2] }, { x[3], y[3], z[3] } }
end

-- CFrame.lookAt(at, at + forward) (-Z towards `forward`, Y up as far as it goes).
local function facing(forward: Vec): Mat
	local f = unit(forward)
	local right = unit(cross(f, { 0, 1, 0 }))
	local up = cross(right, f)
	local back = vscale(f, -1)
	return { { right[1], up[1], back[1] }, { right[2], up[2], back[2] }, { right[3], up[3], back[3] } }
end

local UPRIGHT = rz(math.pi / 2) -- a cylinder standing on its end
local TURNED = ry(math.pi) -- a wedge facing back

-- Builder ---------------------------------------------------------------------------------------------------------------

type Opts = {
	detail: boolean?,
	shadow: boolean?,
	glow: boolean?,
	lid: boolean?,
	light: number?,
	brightness: number?,
	transparency: number?,
}

local function prim(
	list: { Prim },
	name: string,
	shape: Shape,
	size: Vec,
	pos: Vec,
	rot: Mat?,
	color: string,
	mat: string,
	opts: Opts?
)
	local m = rot or I
	local o: Opts = opts or {}
	table.insert(list, {
		name = name,
		shape = shape,
		size = size,
		pos = pos,
		right = { m[1][1], m[2][1], m[3][1] },
		up = { m[1][2], m[2][2], m[3][2] },
		color = color,
		mat = mat,
		detail = o.detail,
		shadow = o.shadow,
		glow = o.glow,
		lid = o.lid,
		light = o.light,
		brightness = o.brightness,
		transparency = o.transparency,
	})
end

-- A piece in the rarity's colour, with its material and light from LootShapes.ACCENT.
local function accentOpts(name: string, opts: Opts?): (string, Opts)
	local spec = LootShapes.ACCENT[name]
	local o: Opts = opts or {}
	o.light = spec.light
	o.brightness = spec.brightness
	o.glow = spec.mat == "Neon" or nil
	return spec.mat, o
end

local function rod(list: { Prim }, name: string, a: Vec, b: Vec, d: number, color: string, mat: string, opts: Opts?)
	local mid = vscale(vadd(a, b), 0.5)
	prim(list, name, "cyl", { length(vsub(b, a)), d, d }, mid, along(vsub(b, a)), color, mat, opts)
end

local function coin(list: { Prim }, pos: Vec, normal: Vec?)
	local rot = if normal then along(normal) else UPRIGHT
	prim(list, "coin", "cyl", { 0.05, 0.3, 0.3 }, pos, rot, "gold", "Metal", { detail = true })
end

-- Pouch -------------------------------------------------------------------------------------------------------------------

function LootShapes.pouch(): { Prim }
	local list: { Prim } = {}
	-- the full belly with lumps of what is inside and the tall shoulder narrowing to the neck (one leather, no seam
	-- between them)
	prim(list, "belly", "blob", { 1.66, 1.3, 1.56 }, { 0, 0.65, 0 }, nil, "leather", "Leather", { shadow = true })
	prim(list, "lump", "blob", { 0.9, 0.8, 0.7 }, { -0.3, 0.52, -0.36 }, nil, "leather", "Leather")
	prim(list, "lump", "blob", { 0.8, 0.7, 0.8 }, { 0.36, 0.48, 0.3 }, nil, "leather", "Leather")
	prim(list, "lump", "blob", { 0.7, 0.6, 0.6 }, { -0.22, 0.72, 0.42 }, nil, "leather", "Leather", { detail = true })
	prim(list, "shoulder", "blob", { 1.0, 1.1, 0.95 }, { 0, 1.0, 0 }, nil, "leather", "Leather", { shadow = true })
	-- the neck and the ruffled mouth, dark inside, two coins peeking out
	prim(list, "neck", "cyl", { 0.3, 0.52, 0.52 }, { 0, 1.5, 0 }, UPRIGHT, "leatherDark", "Leather")
	for i = 0, 7 do
		local a = math.rad(i * 45 + 22)
		local tall = i % 2 == 0
		local pos = { math.cos(a) * 0.25, if tall then 1.74 else 1.71, math.sin(a) * 0.25 }
		local size = if tall then { 0.11, 0.44, 0.3 } else { 0.11, 0.36, 0.27 }
		prim(
			list,
			"ruffle",
			"blob",
			size,
			pos,
			mul(ry(-a), rz(if tall then -0.5 else -0.68)),
			"leatherLight",
			"Leather"
		)
	end
	prim(list, "mouth", "blob", { 0.42, 0.1, 0.42 }, { 0, 1.79, 0 }, nil, "leatherDark", "Leather")
	prim(list, "coin", "cyl", { 0.05, 0.3, 0.3 }, { 0.06, 1.86, -0.03 }, along({ 0.25, 0.3, -0.92 }), "gold", "Metal", {
		detail = true,
	})
	prim(list, "coin", "cyl", { 0.05, 0.3, 0.3 }, { -0.09, 1.84, 0.07 }, along({ -0.7, 0.45, 0.4 }), "gold", "Metal", {
		detail = true,
	})
	-- a stitched patch on the front, square to the belly
	local patchAt = { 0.22, 0.58, -0.765 }
	local patch = mul(facing({ 0.245, -0.085, -0.966 }), rz(0.12))
	prim(list, "patch", "block", { 0.42, 0.36, 0.05 }, patchAt, patch, "patch", "Fabric")
	local stitches: { { any } } = {
		{ -0.13, 0.16, true },
		{ 0, 0.16, true },
		{ 0.13, 0.16, true },
		{ -0.13, -0.16, true },
		{ 0, -0.16, true },
		{ 0.13, -0.16, true },
		{ -0.19, 0.07, false },
		{ -0.19, -0.07, false },
		{ 0.19, 0.07, false },
		{ 0.19, -0.07, false },
	}
	for _, s in stitches do
		local size = if s[3] then { 0.07, 0.022, 0.02 } else { 0.022, 0.07, 0.02 }
		local pos = vadd(patchAt, apply(patch, { s[1], s[2], -0.03 }))
		prim(list, "stitch", "block", size, pos, patch, "thread", "Fabric", { detail = true })
	end
	-- the cord tied round the neck, its knot and two ends with beads in the rarity's colour
	for i = 0, 11 do
		local a = math.rad(i * 30)
		local pos = { math.cos(a) * 0.29, 1.5, math.sin(a) * 0.29 }
		prim(list, "cord", "cyl", { 0.165, 0.075, 0.075 }, pos, ry(-(a + math.pi / 2)), "cord", "Fabric", {
			detail = true,
		})
	end
	prim(list, "knot", "ball", { 0.18, 0.18, 0.18 }, { 0, 1.5, -0.32 }, nil, "cord", "Fabric")
	local from = { 0, 1.48, -0.33 }
	local endA, endB = { -0.2, 1.0, -0.66 }, { 0.17, 1.05, -0.64 }
	rod(list, "tie", from, endA, 0.06, "cord", "Fabric")
	rod(list, "tie", from, endB, 0.06, "cord", "Fabric")
	local beadMat = accentOpts("bead")
	prim(list, "bead", "ball", { 0.15, 0.15, 0.15 }, endA, nil, "accent", beadMat)
	prim(list, "bead", "ball", { 0.15, 0.15, 0.15 }, endB, nil, "accent", beadMat)
	coin(list, { 0.84, 0.025, -0.56 })
	coin(list, { 1.02, 0.045, -0.18 }, { 0.12, 1, 0.05 })
	coin(list, { 0.7, 0.19, -0.72 }, { 0.5, 0.6, -0.6 })
	return list
end

-- Chest -------------------------------------------------------------------------------------------------------------------

-- The dome of the lid round its axis (the body's top edge line, z = 0): `planks` flat planks, each over an equal
-- angle from the front (phi = 0, z = -radius) over the top to the back, their outer faces on the chords.
local function facet(k: number): (Vec, number, number)
	local step = math.pi / CHEST.planks
	local phi = (k + 0.5) * step
	local normal = { 0, math.sin(phi), -math.cos(phi) }
	local apothem = CHEST.radius * math.cos(step / 2)
	local chord = 2 * CHEST.radius * math.sin(step / 2)
	return normal, apothem, chord
end

-- The flat end of the dome (its outline the half polygon of the planks' chords) from blocks and wedges, strip by strip
-- between the heights of the polygon's corners.
local function lidEnd(lid: (string, Shape, Vec, Vec, Mat?, string, string, Opts?) -> (), x: number)
	local r, step = CHEST.radius, math.pi / CHEST.planks
	local corners: { Vec } = {}
	for k = 0, math.floor(CHEST.planks / 2) do
		local phi = k * step
		table.insert(corners, { r * math.cos(phi), r * math.sin(phi) }) -- half width, height
	end
	for i = 1, #corners - 1 do
		local low, high = corners[i], corners[i + 1]
		local h = high[2] - low[2]
		if h < 1e-3 then
			continue
		end
		local y = CHEST.top + (low[2] + high[2]) / 2
		lid("lidEnd", "block", { CHEST.cap, h, 2 * high[1] }, { x, y, 0 }, nil, "woodLid", "Wood", nil)
		local base = low[1] - high[1]
		local mid = (low[1] + high[1]) / 2
		lid("lidEnd", "wedge", { CHEST.cap, h, base }, { x, y, -mid }, nil, "woodLid", "Wood", nil)
		lid("lidEnd", "wedge", { CHEST.cap, h, base }, { x, y, mid }, TURNED, "woodLid", "Wood", nil)
	end
end

-- `open`: the lid's turn on its back top edge (radians, Logic/LootLook: Heroic and better open wider).
function LootShapes.chest(open: number): { Prim }
	local list: { Prim } = {}
	local top = CHEST.top
	local wall = CHEST.wall
	local innerW, innerD = CHEST.width - 2 * wall, CHEST.depth - 2 * wall
	-- feet, the box (four walls and a floor: it is hollow, the lid opens on what is inside)
	for _, f in { { -0.8, -0.5 }, { 0.8, -0.5 }, { -0.8, 0.5 }, { 0.8, 0.5 } } do
		prim(list, "foot", "block", { 0.24, 0.1, 0.24 }, { f[1], 0.05, f[2] }, nil, "woodDark", "Wood")
	end
	local wallH, wallY = top - 0.1, (top + 0.1) / 2
	for _, z in { -1, 1 } do
		prim(
			list,
			"wall",
			"block",
			{ CHEST.width, wallH, wall },
			{ 0, wallY, z * (CHEST.depth - wall) / 2 },
			nil,
			"wood",
			"WoodPlanks",
			{
				shadow = true,
			}
		)
	end
	for _, x in { -1, 1 } do
		prim(
			list,
			"wall",
			"block",
			{ wall, wallH, innerD },
			{ x * (CHEST.width - wall) / 2, wallY, 0 },
			nil,
			"wood",
			"WoodPlanks",
			{
				shadow = true,
			}
		)
	end
	prim(list, "floor", "block", { innerW, 0.1, innerD }, { 0, 0.15, 0 }, nil, "woodDark", "Wood")
	-- inside: a heap of gold up to the rim, gems of the rarity's colour glowing in it (the light under the lid)
	prim(list, "heap", "blob", { innerW - 0.1, 0.5, innerD - 0.1 }, { 0, 0.66, 0 }, nil, "gold", "Metal")
	local gemMat, gemOpts = accentOpts("heapGem")
	prim(list, "heapGem", "ball", { 0.2, 0.2, 0.2 }, { -0.42, 0.9, 0.1 }, nil, "accent", gemMat, gemOpts)
	local jewelMat = accentOpts("heapJewel")
	for _, g in { { 0.15, 0.38, 0.89, -0.16 }, { 0.12, 0.05, 0.92, 0.25 } } do
		prim(list, "heapJewel", "ball", { g[1], g[1], g[1] }, { g[2], g[3], g[4] }, nil, "accent", jewelMat, {
			detail = true,
		})
	end
	for _, c in
		{
			{ -0.1, 0.93, -0.12, 0.2, 1, -0.3 },
			{ 0.22, 0.93, 0.18, -0.3, 1, 0.1 },
			{ -0.62, 0.86, -0.2, 0.5, 1, 0.2 },
			{ 0.64, 0.85, 0.2, -0.1, 1, 0.5 },
			{ 0.05, 0.95, 0.3, 0.1, 0.4, -1 },
			{ -0.3, 0.9, 0.3, -0.4, 0.8, -0.3 },
		}
	do
		prim(
			list,
			"heapCoin",
			"cyl",
			{ 0.05, 0.3, 0.3 },
			{ c[1], c[2], c[3] },
			along({ c[4], c[5], c[6] }),
			"gold",
			"Metal",
			{
				detail = true,
			}
		)
	end
	-- iron trims round the bottom and the rim (strips: the rim stays open), straps
	prim(
		list,
		"trimLow",
		"block",
		{ CHEST.width + 0.06, 0.1, CHEST.depth + 0.06 },
		{ 0, 0.15, 0 },
		nil,
		"iron",
		"Metal"
	)
	local rimY = top - 0.04
	for _, z in { -1, 1 } do
		prim(
			list,
			"trimTop",
			"block",
			{ CHEST.width + 0.06, 0.08, 0.06 },
			{ 0, rimY, z * (CHEST.depth / 2 + 0.0) },
			nil,
			"iron",
			"Metal"
		)
	end
	for _, x in { -1, 1 } do
		prim(
			list,
			"trimTop",
			"block",
			{ 0.06, 0.08, CHEST.depth + 0.06 },
			{ x * (CHEST.width / 2 + 0.0), rimY, 0 },
			nil,
			"iron",
			"Metal"
		)
	end
	for _, x in { -0.62, 0.62 } do
		prim(list, "strap", "block", { 0.13, 0.82, 0.03 }, { x, 0.51, -0.64 }, nil, "iron", "Metal")
		prim(list, "strap", "block", { 0.13, 0.82, 0.03 }, { x, 0.51, 0.64 }, nil, "iron", "Metal")
	end
	for _, x in { -0.965, 0.965 } do
		prim(list, "strapSide", "block", { 0.03, 0.82, 0.13 }, { x, 0.51, 0 }, nil, "iron", "Metal")
	end
	-- brass corner caps and the side handles
	for _, x in { -0.95, 0.95 } do
		for _, y in { 0.18, 0.86 } do
			for _, z in { -0.625, 0.625 } do
				prim(
					list,
					"corner",
					"block",
					{ 0.16, 0.16, 0.16 },
					{ x, y, z },
					nil,
					"brass",
					"Metal",
					{ detail = true }
				)
			end
		end
	end
	for _, side in { -1, 1 } do
		local x = side * 1.02
		rod(list, "handle", { x, 0.66, -0.2 }, { x, 0.66, 0.2 }, 0.07, "iron", "Metal", { detail = true })
		for _, z in { -0.18, 0.18 } do
			prim(list, "handlePost", "block", { 0.08, 0.08, 0.08 }, { side * 0.985, 0.66, z }, nil, "iron", "Metal", {
				detail = true,
			})
		end
	end
	-- the lock plate and its keyhole
	prim(list, "lock", "block", { 0.36, 0.34, 0.05 }, { 0, 0.68, -0.65 }, nil, "brass", "Metal")
	prim(list, "keyhole", "block", { 0.05, 0.12, 0.02 }, { 0, 0.64, -0.678 }, nil, "keyhole", "SmoothPlastic")
	prim(list, "keyhole", "ball", { 0.08, 0.08, 0.08 }, { 0, 0.7, -0.678 }, nil, "keyhole", "SmoothPlastic")
	-- the domed lid of planks with flat ends, iron bands and end rims on it, the hasp and its gem, all turned on the
	-- hinge
	local hinge = LootShapes.HINGE
	local turn = rx(open)
	local function lid(
		name: string,
		shape: Shape,
		size: Vec,
		pos: Vec,
		rot: Mat?,
		color: string,
		mat: string,
		opts: Opts?
	)
		local moved = vadd(hinge, apply(turn, vsub(pos, hinge)))
		local o: Opts = opts or {}
		o.lid = true
		prim(list, name, shape, size, moved, mul(turn, rot or I), color, mat, o)
	end
	local half = CHEST.width / 2
	for k = 0, CHEST.planks - 1 do
		local normal, apothem, chord = facet(k)
		local frame = columns({ 1, 0, 0 }, normal)
		local function at(distance: number, x: number?): Vec
			return { x or 0, top + normal[2] * distance, normal[3] * distance }
		end
		local plankColor = if k % 2 == 0 then "woodLid" else "wood"
		lid(
			"lidPlank",
			"block",
			{ CHEST.width, CHEST.plank, chord - 0.012 },
			at(apothem - CHEST.plank / 2),
			frame,
			plankColor,
			"WoodPlanks",
			{
				shadow = true,
			}
		)
		for _, x in { -0.62, 0.62 } do
			lid("lidBand", "block", { 0.13, 0.035, chord + 0.03 }, at(apothem + 0.0175, x), frame, "iron", "Metal")
		end
		for _, x in { -(half - 0.035), half - 0.035 } do
			lid("lidRim", "block", { 0.07, 0.03, chord + 0.03 }, at(apothem + 0.015, x), frame, "iron", "Metal", {
				detail = true,
			})
		end
	end
	for _, x in { -(half - CHEST.cap / 2), half - CHEST.cap / 2 } do
		lidEnd(lid, x)
	end
	local front = facet(0)
	local hasp = columns({ 1, 0, 0 }, { 0, -front[3], front[2] }) -- along the front plank, hanging down
	lid("hasp", "block", { 0.18, 0.36, 0.05 }, { 0, top - 0.02, -CHEST.radius - 0.03 }, nil, "brass", "Metal")
	lid("haspTop", "block", { 0.18, 0.2, 0.04 }, { 0, top + 0.09, -CHEST.radius + 0.02 }, hasp, "brass", "Metal")
	local lidGemMat, lidGemOpts = accentOpts("lidGem")
	lid(
		"lidGem",
		"ball",
		{ 0.17, 0.17, 0.17 },
		{ 0, top - 0.04, -CHEST.radius - 0.07 },
		nil,
		"accent",
		lidGemMat,
		lidGemOpts
	)
	coin(list, { 0.5, 0.025, -0.86 })
	coin(list, { 0.72, 0.06, -0.98 }, { -0.1, 1, 0.15 })
	coin(list, { -0.6, 0.025, -0.9 })
	return list
end

-- What stands on the lid of a Dragon Shop chest (Data/Chests `trim`), over the closed lid of either body.
function LootShapes.trim(kind: string): { Prim }
	local list: { Prim } = {}
	local top = CHEST.top
	if kind == "horns" then
		-- a horn of tapering pieces on each end of the lid, sweeping out and up
		local path = {
			{ 0.93, 1.2, -0.05 },
			{ 1.12, 1.24, -0.12 },
			{ 1.27, 1.38, -0.18 },
			{ 1.32, 1.56, -0.2 },
			{ 1.27, 1.74, -0.17 },
		}
		local thick = { 0.24, 0.19, 0.13, 0.07 }
		for _, side in { -1, 1 } do
			for i, d in thick do
				local a, b = path[i], path[i + 1]
				rod(
					list,
					"lidHorn",
					{ side * a[1], a[2], a[3] },
					{ side * b[1], b[2], b[3] },
					d,
					"horn",
					"SmoothPlastic",
					{ lid = true }
				)
				prim(
					list,
					"lidHorn",
					"ball",
					{ d, d, d },
					{ side * b[1], b[2], b[3] },
					nil,
					"horn",
					"SmoothPlastic",
					{ lid = true }
				)
			end
			prim(
				list,
				"lidHornRing",
				"ball",
				{ 0.32, 0.32, 0.32 },
				{ side * 0.96, 1.2, -0.05 },
				nil,
				"brass",
				"Metal",
				{ lid = true }
			)
		end
	elseif kind == "bow" then
		-- a ribbon over the lid and a bow on its top
		for k = 0, CHEST.planks - 1 do
			local normal, apothem, chord = facet(k)
			prim(
				list,
				"lidRibbon",
				"block",
				{ 0.2, 0.03, chord + 0.03 },
				{ 0, top + normal[2] * (apothem + 0.015), normal[3] * (apothem + 0.015) },
				columns({ 1, 0, 0 }, normal),
				"ribbon",
				"Fabric",
				{ lid = true }
			)
		end
		local y = top + CHEST.radius + 0.1
		for _, side in { -1, 1 } do
			local loop = unit({ side, 0.45, 0 })
			prim(
				list,
				"lidBow",
				"blob",
				{ 0.5, 0.26, 0.2 },
				{ side * 0.27, y + 0.11, -0.1 },
				columns(vscale(loop, side), unit({ -0.45 * side, 1, 0 })),
				"ribbon",
				"Fabric",
				{ lid = true }
			)
			local tail = unit({ side * 0.75, -0.2, -0.6 })
			prim(
				list,
				"lidBow",
				"block",
				{ 0.46, 0.03, 0.14 },
				{ side * 0.2, y - 0.06, -0.26 },
				columns(tail, unit({ side * 0.1, 1, -0.2 })),
				"ribbon",
				"Fabric",
				{ lid = true }
			)
		end
		prim(list, "lidBow", "ball", { 0.2, 0.2, 0.2 }, { 0, y + 0.03, -0.12 }, nil, "ribbon", "Fabric", { lid = true })
	end
	return list
end

return LootShapes
