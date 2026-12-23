--!strict
-- Reusable building parts for TownGen (S21): timber-framed floors, windows, doors, roofs, chimneys.
-- Every function draws into a Blueprint in its current frame (front = -Z). Pure.

local Blueprint = require("./Blueprint")
local Palette = require("./Palette")
local Rng = require("../Rng")

type BP = Blueprint.Blueprint
type Swatch = Palette.Swatch

local Parts = {}

export type Look = {
	timber: Swatch,
	plaster: Swatch,
	planks: Swatch,
	shutter: Swatch,
	door: Swatch,
	stone: Swatch,
	roof: Swatch,
}

local function o(s: Swatch, lod: Blueprint.Lod?, extra: { [string]: any }?): Blueprint.Options
	local opts: any = { c = s.c, m = s.m, lod = lod or "detail" }
	if extra then
		for k, v in extra do
			opts[k] = v
		end
	end
	return opts
end
Parts.o = o

-- Window on a wall plane facing -Z at z = zf (the wall surface), centred at (x, y). `ww` x `wh` glass.
function Parts.window(
	bp: BP,
	look: Look,
	x: number,
	y: number,
	zf: number,
	ww: number,
	wh: number,
	flowers: boolean,
	plain: boolean?
)
	local rng = bp.rng
	bp:box(ww, wh, 0.2, x, y, zf - 0.04, o(Palette.glass, "detail", { tag = "window", jitter = 0 }))
	-- leaded cross
	bp:box(0.16, wh, 0.12, x, y, zf - 0.16, o(look.timber, "fine"))
	bp:box(ww, 0.16, 0.12, x, y + wh * 0.12, zf - 0.16, o(look.timber, "fine"))
	-- sill and lintel
	bp:box(ww + 0.7, 0.25, 0.55, x, y - wh / 2 - 0.12, zf - 0.22, o(look.timber))
	bp:box(ww + 0.5, 0.3, 0.3, x, y + wh / 2 + 0.15, zf - 0.1, o(look.timber))
	-- open shutters (hinged at the window edges, swung 60 degrees out)
	if not plain and rng:chance(0.75) then
		local sw = ww / 2
		for _, side in { -1, 1 } do
			local hx = x + side * (ww / 2 + 0.05)
			local a = math.rad(60)
			local cx = hx + side * math.cos(a) * sw / 2
			local cz = zf - 0.1 - math.sin(a) * sw / 2
			bp:rbox(sw, wh + 0.1, 0.14, cx, y, cz, 0, side * -60, 0, o(look.shutter))
		end
	end
	if flowers then
		bp:box(ww + 0.2, 0.5, 0.6, x, y - wh / 2 - 0.55, zf - 0.4, o(look.planks, "fine"))
		local colours = { "#B03A3A", "#D8B03A", "#8A4AA0", "#E0D8C0", "#C8603A" }
		for i = 1, 3 do
			local c = colours[rng:int(1, #colours)]
			bp:add(
				"ball",
				0.7,
				0.6,
				0.7,
				x + (i - 2) * ww / 3,
				y - wh / 2 - 0.15,
				zf - 0.45,
				0,
				0,
				0,
				{ c = c, m = "Grass", lod = "fine", jitter = 0.08 }
			)
		end
	end
end

-- Arched plank door in a wall facing -Z at z = zf; bottom at y = 0 of the current frame.
function Parts.door(bp: BP, look: Look, x: number, zf: number, dw: number, dh: number, stone: Swatch?)
	local frame = stone or look.timber
	bp:box(dw, dh - dw / 2, 0.3, x, (dh - dw / 2) / 2, zf - 0.08, o(look.door))
	-- round top of the leaf and the arch around it (cylinders with the axis along Z)
	bp:add("cyl", 0.3, dw, dw, x, dh - dw / 2, zf - 0.08, 0, 90, 0, o(look.door))
	bp:add("cyl", 0.36, dw + 1.2, dw + 1.2, x, dh - dw / 2, zf - 0.02, 0, 90, 0, o(frame))
	for _, side in { -1, 1 } do
		bp:box(0.6, dh - dw / 2, 0.42, x + side * (dw / 2 + 0.3), (dh - dw / 2) / 2, zf - 0.05, o(frame))
	end
	-- iron studs and ring
	bp:add("ball", 0.35, 0.35, 0.35, x + dw * 0.28, dh * 0.45, zf - 0.3, 0, 0, 0, o(Palette.metal[1], "fine"))
	bp:box(dw * 0.9, 0.2, 0.08, x, dh * 0.25, zf - 0.26, o(Palette.metal[1], "fine"))
	bp:box(dw * 0.9, 0.2, 0.08, x, dh * 0.62, zf - 0.26, o(Palette.metal[1], "fine"))
end

-- Stone steps in front of a door when the street is lower than the floor (drop in studs, positive).
function Parts.steps(bp: BP, look: Look, x: number, zf: number, width: number, drop: number)
	local n = math.min(4, math.ceil(drop / 0.6))
	if drop < 0.3 then
		return
	end
	local rise = drop / n
	for i = 1, n do
		local h = drop - (i - 1) * rise
		bp:box(width, h, 1, x, -drop + h / 2, zf - (i - 0.5), o(look.stone, "shell", { q = true }))
	end
end

-- Timber frame of one storey on a wall plane facing -Z at z = zf, spanning x in [-w/2, w/2] and y in [y0, y0+h].
-- `windows` = how likely each panel gets a window. Returns nothing; draws posts, rails, braces and windows.
function Parts.timberWall(
	bp: BP,
	look: Look,
	w: number,
	y0: number,
	h: number,
	zf: number,
	windows: number,
	flowers: number,
	plain: boolean?
)
	local rng = bp.rng
	local panels = math.max(1, math.floor(w / 3.4 + 0.5))
	local pw = w / panels
	local t = 0.55
	-- sill and head rails
	bp:box(w + 0.3, 0.6, 0.38, 0, y0 + 0.3, zf - 0.1, o(look.timber))
	bp:box(w + 0.3, 0.5, 0.38, 0, y0 + h - 0.25, zf - 0.1, o(look.timber))
	-- posts (corner posts are a little thicker), slightly out of plumb
	for i = 0, panels do
		local x = -w / 2 + i * pw
		local corner = i == 0 or i == panels
		local px = if i == 0 then x + 0.3 elseif i == panels then x - 0.3 else x
		bp:rbox(
			if corner then 0.75 else t,
			h - 0.9,
			0.34,
			px,
			y0 + h / 2 + 0.05,
			zf - 0.1,
			0,
			0,
			rng:float(-0.8, 0.8),
			o(look.timber)
		)
	end
	-- panels
	local wantWindow = windows
	for i = 1, panels do
		local x0 = -w / 2 + (i - 1) * pw
		local cx = x0 + pw / 2
		local inner = pw - t
		if rng:chance(wantWindow) and inner >= 1.8 then
			local ww = math.clamp(inner - 1.3, 1.4, 2.4)
			local wh = math.min(2.8, h - 3)
			Parts.window(bp, look, cx, y0 + h * 0.5, zf, ww, wh, rng:chance(flowers), plain)
			-- breast rail under the window
			bp:box(inner, 0.4, 0.3, cx, y0 + h * 0.5 - wh / 2 - 0.55, zf - 0.08, o(look.timber))
		else
			local a, b = x0 + t / 2, x0 + pw - t / 2
			local lo, hi = y0 + 0.6, y0 + h - 0.5
			local pattern = rng:int(1, 4)
			if pattern == 1 then -- St Andrew's cross
				bp:beam(a, lo, zf - 0.1, b, hi, zf - 0.1, 0.42, o(look.timber))
				bp:beam(a, hi, zf - 0.1, b, lo, zf - 0.1, 0.42, o(look.timber))
			elseif pattern == 2 then -- single brace towards the nearer corner post
				if cx < 0 then
					bp:beam(a, hi, zf - 0.1, b, lo, zf - 0.1, 0.45, o(look.timber))
				else
					bp:beam(a, lo, zf - 0.1, b, hi, zf - 0.1, 0.45, o(look.timber))
				end
			elseif pattern == 3 then -- mid rail with two short braces ("man" figure)
				local mid = (lo + hi) / 2
				bp:box(pw - t, 0.4, 0.3, cx, mid, zf - 0.08, o(look.timber))
				bp:beam(cx, mid, zf - 0.1, a, hi, zf - 0.1, 0.4, o(look.timber))
				bp:beam(cx, mid, zf - 0.1, b, hi, zf - 0.1, 0.4, o(look.timber))
			else -- plain panel with a mid rail
				bp:box(pw - t, 0.4, 0.3, cx, (lo + hi) / 2, zf - 0.08, o(look.timber))
			end
		end
	end
end

-- Projecting joist ends under a jetty: the floor above sticks out by `jetty` studs at height y.
function Parts.joists(bp: BP, look: Look, w: number, y: number, zf: number, jetty: number)
	local n = math.max(2, math.floor(w / 2.4))
	for i = 0, n do
		local x = -w / 2 + 0.4 + i * (w - 0.8) / n
		bp:box(0.5, 0.55, jetty + 0.5, x, y - 0.3, zf - (jetty + 0.5) / 2 + 0.25, o(look.timber, "fine"))
	end
	bp:box(w + 0.4, 0.5, 0.4, 0, y - 0.25, zf - jetty + 0.05, o(look.timber))
end

export type RoofSpec = {
	w: number, -- wall width under the roof (x)
	d: number, -- wall depth under the roof (z), centred at z = zc
	zc: number,
	y: number, -- wall top
	pitch: number, -- degrees
	ridgeAlongZ: boolean, -- true: gables face front and back; false: eaves face front and back
	eave: number, -- overhang at the eaves
	verge: number, -- overhang at the gables
	thick: number,
	roof: Swatch,
	gable: Swatch, -- gable triangle fill
	timber: Swatch?, -- timber on the gables (nil = plain)
}

-- Gable roof. Returns the ridge height (absolute y in the frame).
function Parts.roof(bp: BP, look: Look, spec: RoofSpec): number
	local rng = bp.rng
	local p = math.rad(spec.pitch)
	local tanp = math.tan(p)
	local span = if spec.ridgeAlongZ then spec.w else spec.d
	local length = if spec.ridgeAlongZ then spec.d else spec.w
	local rise = span / 2 * tanp
	local yR = spec.y + rise
	local hs = span / 2 + spec.eave
	local th = spec.thick
	-- The underside of each plate runs from the ridge (0, yR) through the wall top edge down to the eave.
	local plateLen = hs / math.cos(p)
	local off = hs / 2 + th / 2 * math.sin(p)
	local cy = yR - hs / 2 * tanp + th / 2 * math.cos(p)
	for _, s in { -1, 1 } do
		local sag = rng:float(-0.6, 0.6)
		if spec.ridgeAlongZ then
			bp:rbox(
				plateLen,
				th,
				length + 2 * spec.verge,
				s * off,
				cy,
				spec.zc,
				0,
				0,
				-s * spec.pitch + sag,
				o(spec.roof, "shell", { q = true })
			)
		else
			bp:rbox(
				spec.w + 2 * spec.verge,
				th,
				plateLen,
				0,
				cy,
				spec.zc + s * off,
				s * spec.pitch + sag,
				0,
				0,
				o(spec.roof, "shell", { q = true })
			)
		end
	end
	-- ridge cap: a square beam turned 45 degrees, resting in the notch where the two plates meet
	local cap = math.max(0.9, th * 1.3)
	local capY = yR + th * math.cos(p) + cap * 0.2
	if spec.ridgeAlongZ then
		bp:rbox(cap, cap, length + 2 * spec.verge, 0, capY, spec.zc, 0, 0, 45, o(spec.roof))
	else
		bp:rbox(spec.w + 2 * spec.verge, cap, cap, 0, capY, spec.zc, 45, 0, 0, o(spec.roof))
	end
	-- gable triangles (two wedges each) and their timber
	local half = span / 2
	for _, e in { -1, 1 } do
		if spec.ridgeAlongZ then
			local z = spec.zc + e * (length / 2 - 0.2)
			bp:add("wedge", 0.4, rise, half, -half / 2, spec.y + rise / 2, z, 0, 90, 0, o(spec.gable, "shell"))
			bp:add("wedge", 0.4, rise, half, half / 2, spec.y + rise / 2, z, 0, -90, 0, o(spec.gable, "shell"))
		else
			local x = e * (spec.w / 2 - 0.2)
			bp:add("wedge", 0.4, rise, half, x, spec.y + rise / 2, spec.zc - half / 2, 0, 0, 0, o(spec.gable, "shell"))
			bp:add(
				"wedge",
				0.4,
				rise,
				half,
				x,
				spec.y + rise / 2,
				spec.zc + half / 2,
				0,
				180,
				0,
				o(spec.gable, "shell")
			)
		end
	end
	if spec.timber then
		local tb = spec.timber :: Swatch
		for _, e in { -1, 1 } do
			-- work in a frame on the gable plane, facing outwards (-Z of the sub frame)
			if spec.ridgeAlongZ then
				bp:push(0, 0, spec.zc + e * (length / 2), 0, if e < 0 then 0 else 180, 0)
			else
				bp:push(e * (spec.w / 2), 0, spec.zc, 0, if e < 0 then 90 else -90, 0)
			end
			local zf = -0.1
			-- king post, collar beam, two braces, barge boards
			bp:box(0.5, rise - 0.8, 0.3, 0, spec.y + (rise - 0.8) / 2, zf - 0.1, o(tb))
			local cy2 = spec.y + rise * 0.42
			local cw = span * (1 - 0.42) - 0.6
			bp:box(cw, 0.42, 0.3, 0, cy2, zf - 0.1, o(tb))
			bp:beam(-cw / 2 + 0.2, spec.y + 0.2, zf - 0.12, -0.3, cy2, zf - 0.12, 0.38, o(tb))
			bp:beam(cw / 2 - 0.2, spec.y + 0.2, zf - 0.12, 0.3, cy2, zf - 0.12, 0.38, o(tb))
			for _, s in { -1, 1 } do
				bp:beam(
					s * (half + spec.eave * 0.9),
					spec.y - spec.eave * 0.9 * tanp - 0.2,
					zf - spec.verge + 0.1,
					0,
					yR - 0.1,
					zf - spec.verge + 0.1,
					0.5,
					o(look.planks)
				)
			end
			bp:pop()
		end
	end
	return yR
end

-- Brick chimney rising through the roof at (x, z); `from` = bottom y, `top` = top y.
function Parts.chimney(bp: BP, x: number, z: number, from: number, top: number, smoke: boolean)
	local brick = Palette.pick(bp.rng, Palette.brick)
	bp:box(2, top - from, 2, x, (from + top) / 2, z, o(brick, "shell"))
	bp:box(2.6, 0.45, 2.6, x, top + 0.2, z, o(Palette.slate[1]))
	bp:box(1.2, 0.2, 1.2, x, top + 0.45, z, o(Palette.soot, "detail", { tag = if smoke then "smoke" else nil }))
end

-- Patches of moss on a roof plate: called inside a frame aligned with the plate (top surface at y = 0).
function Parts.moss(bp: BP, count: number, length: number, width: number)
	local rng = bp.rng
	for _ = 1, count do
		local m = Palette.pick(rng, Palette.moss)
		bp:box(
			rng:float(1.5, 3.5),
			0.18,
			rng:float(1.2, 2.6),
			rng:float(-length / 2 + 2, length / 2 - 2),
			0.05,
			rng:float(-width / 2 + 1, width / 2 - 1),
			o(m, "fine")
		)
	end
end

export type TreeKind = "apple" | "oak" | "pine" | "yew" | "birch" | "willow"

local CROWN: { [string]: { string } } = {
	apple = { "#4F6B35", "#5B7340", "#567036" },
	oak = { "#3F5F2C", "#46662F", "#3A5528" },
	pine = { "#2F4A2A", "#34502C", "#2A4426" },
	yew = { "#24382A", "#2A3F2E" },
	birch = { "#7E9A45", "#8AA650" },
	willow = { "#5F7D3A", "#6A8642" },
}

-- Tree standing at (x, y, z) of the current frame; `lod` lets orchards go "detail" and far forests "shell".
function Parts.tree(bp: BP, x: number, y: number, z: number, kind: TreeKind, scale: number, lod: Blueprint.Lod?)
	local rng = bp.rng
	local s = scale * rng:float(0.85, 1.15)
	local l: Blueprint.Lod = lod or "detail"
	bp:beginKit(`tree:{kind}`, x, y, z, s, l) -- W12: asset kit slot (Data/Kit, biome "city")
	local crown = CROWN[kind]
	local leaf = { c = crown[rng:int(1, #crown)], m = "LeafyGrass" }
	local bark = { c = if kind == "birch" then "#CFC8B8" else "#4A3A2C", m = "Wood" }
	local trunkH = (if kind == "pine" or kind == "yew" then 4 elseif kind == "apple" then 3.2 else 5.5) * s
	bp:add("cyl", trunkH, 1 * s, 1 * s, x, y + trunkH / 2, z, 0, 0, 90, o(bark, l, { col = l == "shell", q = false }))
	if kind == "pine" then
		for i = 0, 2 do
			local w = (7 - i * 2) * s
			bp:add(
				"ball",
				w,
				w * 0.9,
				w,
				x,
				y + trunkH + i * 2.6 * s,
				z,
				0,
				0,
				0,
				o(leaf, l, { col = false, q = false })
			)
		end
	elseif kind == "yew" then
		bp:add(
			"ball",
			3.6 * s,
			10 * s,
			3.6 * s,
			x,
			y + trunkH + 3 * s,
			z,
			0,
			0,
			0,
			o(leaf, l, { col = false, q = false })
		)
	else
		local w = (if kind == "apple" then 6 elseif kind == "willow" then 8 else 8.5) * s
		bp:add("ball", w, w * 0.8, w, x, y + trunkH + w * 0.3, z, 0, 0, 0, o(leaf, l, { col = false, q = false }))
		bp:add(
			"ball",
			w * 0.7,
			w * 0.6,
			w * 0.7,
			x + rng:float(-1.2, 1.2) * s,
			y + trunkH + w * 0.55,
			z + rng:float(-1.2, 1.2) * s,
			0,
			0,
			0,
			o(leaf, l, { col = false, q = false })
		)
		if kind == "apple" then
			for _ = 1, 4 do
				local a = rng:float(0, math.pi * 2)
				bp:add(
					"ball",
					0.45,
					0.45,
					0.45,
					x + math.cos(a) * w * 0.45,
					y + trunkH + w * rng:float(0.15, 0.45),
					z + math.sin(a) * w * 0.45,
					0,
					0,
					0,
					{ c = if rng:chance(0.7) then "#A8322A" else "#C8A83A", m = "SmoothPlastic", lod = "fine" }
				)
			end
		end
	end
	bp:endKit()
end

-- Fence from (ax, az) to (bx, bz) at ground heights ya / yb (current frame). kind: "rail", "wattle", "picket".
-- 2026-12-08: every span between two posts is its own kit slot (`prop:fence<Kind>`, Data/Kit), turned along the
-- fence and stretched to the span, its foot a stud under the span's mean ground (the model's posts go that deep, so a
-- slope does not lift them off the ground); the last post is `prop:fencePost`. miasto R23 (2026-12-23): the slots take
-- `prop:fence<Kind>` and `prop:fence<Kind>B` in turn (two looks of the same fence in the city).
local FENCE_KEYS: { [string]: string } =
	{ rail = "prop:fenceRail", wattle = "prop:fenceWattle", picket = "prop:fencePicket" }

-- `gy` (R15 audit, the city's gardens): each post's height from the ground under it (the sections between two posts
-- at their mean), not on the straight line from `ya` to `yb` (long sides over a bump hung or sank 2-3.5 studs).
-- 2026-12-22 (R15 audit): on real ground (`gy`) no span over a rise of more than FENCE_RISE between its posts, and its foot
-- at most FENCE_DIP over the ground at its middle
Parts.FENCE_RISE = 4.2
Parts.FENCE_DIP = 0.3
-- miasto R23 (Parts.fences): the model's span is 5.4 studs; a side on even ground is cut into spans of at most FENCE_SPAN,
-- even = no span rises more than FENCE_EVEN and its middle is no further than FENCE_BEND off the line between its posts
Parts.FENCE_SPAN = 8
Parts.FENCE_BEND = 0.5
Parts.FENCE_EVEN = 2

type FenceSpan = { x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, foot: number, len: number }
type FencePost = { x: number, y: number, z: number }
type FencePiece = { span: FenceSpan?, post: FencePost? }

-- The spans and the posts of a side cut into `n`, in order: a span carries the post at its start; a post alone stands
-- before a break (a bank, a span whose middle or far end stands in one of the circles `clear`) and at the side's end.
local function fenceRun(
	ax: number,
	az: number,
	bx: number,
	bz: number,
	n: number,
	height: (x: number, z: number, t: number) -> number,
	gy: ((x: number, z: number) -> number)?,
	clear: { { number } }?
): { FencePiece }
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local out: { FencePiece } = {}
	local joined = false -- the span before post i stands (its far end needs a post)
	for i = 0, n do
		local t0, t1 = i / n, (i + 1) / n
		local x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
		local y0 = height(x0, z0, t0)
		if i == n then
			table.insert(out, { post = { x = x0, y = y0, z = z0 } })
			break
		end
		local x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
		local y1 = height(x1, z1, t1)
		local mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
		local kept = false
		for _, c in (clear or {}) :: { { number } } do
			local r = c[3] * c[3]
			if (mx - c[1]) ^ 2 + (mz - c[2]) ^ 2 < r or (x1 - c[1]) ^ 2 + (z1 - c[2]) ^ 2 < r then
				kept = true
				break
			end
		end
		if kept or gy and math.abs(y1 - y0) > Parts.FENCE_RISE then
			-- a bank: the level span would hang on one side and sink on the other; the fence stops at a post
			if joined then
				table.insert(out, { post = { x = x0, y = y0, z = z0 } })
			end
			joined = false
			continue
		end
		joined = true
		local foot = (y0 + y1) / 2
		if gy then
			-- over a dip between the posts the span goes down to it
			foot = math.min(foot, gy(mx, mz) + Parts.FENCE_DIP)
		end
		table.insert(out, {
			span = { x0 = x0, y0 = y0, z0 = z0, x1 = x1, y1 = y1, z1 = z1, foot = foot, len = len / n },
		})
	end
	return out
end

-- Draws a side's pieces; `count` spans stand before it (the two looks take turns), returns the count after it.
local function drawFence(bp: BP, run: { FencePiece }, yaw: number, kind: string, wood: any, count: number): number
	local key = FENCE_KEYS[kind] or FENCE_KEYS.rail
	for _, piece in run do
		local post, s = piece.post, piece.span
		if post then
			bp:push(post.x, 0, post.z, 0, yaw, 0)
			bp:beginProp("prop:fencePost", 0, post.y - 1, 0, 1, "detail")
			bp:pop()
			bp:box(0.4, 3, 0.4, post.x, post.y + 1.2, post.z, o(wood))
			bp:endKit()
		elseif s then
			bp:push((s.x0 + s.x1) / 2, 0, (s.z0 + s.z1) / 2, 0, yaw, 0)
			bp:beginProp(if count % 2 == 0 then key else key .. "B", 0, s.foot - 1, 0, 1, "detail", s.len)
			bp:pop()
			count += 1
			bp:box(0.4, 3, 0.4, s.x0, s.y0 + 1.2, s.z0, o(wood))
			if kind == "wattle" then
				bp:beam(s.x0, s.y0 + 1.1, s.z0, s.x1, s.y1 + 1.1, s.z1, 0.4, o(wood), 1.8)
			elseif kind == "picket" then
				bp:beam(s.x0, s.y0 + 1, s.z0, s.x1, s.y1 + 1, s.z1, 0.25, o(wood))
				bp:beam(s.x0, s.y0 + 2, s.z0, s.x1, s.y1 + 2, s.z1, 0.25, o(wood))
			else
				bp:beam(s.x0, s.y0 + 1.1, s.z0, s.x1, s.y1 + 1.1, s.z1, 0.3, o(wood))
				bp:beam(s.x0, s.y0 + 2.3, s.z0, s.x1, s.y1 + 2.3, s.z1, 0.3, o(wood))
			end
			bp:endKit()
		end
	end
	return count
end

local function fenceWood(bp: BP, kind: string): any
	return Palette.pick(bp.rng, if kind == "wattle" then Palette.planks else Palette.greyPlanks)
end

local function fenceYaw(ax: number, az: number, bx: number, bz: number): number
	return math.deg(math.atan2(-(bz - az), bx - ax))
end

function Parts.fence(
	bp: BP,
	ax: number,
	ya: number,
	az: number,
	bx: number,
	yb: number,
	bz: number,
	kind: string,
	gy: ((x: number, z: number) -> number)?
)
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	if len < 1 then
		return
	end
	local wood = fenceWood(bp, kind)
	local run = fenceRun(ax, az, bx, bz, math.max(1, math.floor(len / 4)), function(x, z, t)
		return if gy then gy(x, z) else ya + (yb - ya) * t
	end, gy)
	drawFence(bp, run, fenceYaw(ax, az, bx, bz), kind, wood, 0)
end

-- miasto R23 (2026-12-23): the sides { ax, az, bx, bz } of one fence on real ground (a garden, a yard): no post of its own
-- at an end where another side begins (that side's first span brings it), and longer spans on even ground, so the
-- models with grass at their feet cost no more than the plain ones did. The later random draws of `bp` stay what
-- they were with a Parts.fence per side: the gardens keep their layout. `clear`: circles { x, z, r } without a fence.
function Parts.fences(
	bp: BP,
	kind: string,
	gy: (x: number, z: number) -> number,
	sides: { { number } },
	clear: { { number } }?
)
	local runs: { { run: { FencePiece }, yaw: number, side: { number } } } = {}
	local draws = 0
	for _, side in sides do
		local ax, az, bx, bz = side[1], side[2], side[3], side[4]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if len < 1 then
			continue
		end
		local plain = math.max(1, math.floor(len / 4))
		local run = fenceRun(ax, az, bx, bz, plain, gy, gy)
		-- a wood, then two draws a piece's colour (Blueprint.jitter)
		draws += 1
		for _, piece in run do
			draws += if piece.post then 2 elseif kind == "wattle" then 4 else 6
		end
		if clear and #clear > 0 then
			run = fenceRun(ax, az, bx, bz, plain, gy, gy, clear)
		end
		local few = math.ceil(len / Parts.FENCE_SPAN)
		if few < plain then
			local longer = fenceRun(ax, az, bx, bz, few, gy, gy, clear)
			local spans, even = 0, true
			for _, piece in longer do
				local s = piece.span
				if s then
					spans += 1
					local mean = (s.y0 + s.y1) / 2
					local mid = gy((s.x0 + s.x1) / 2, (s.z0 + s.z1) / 2)
					even = even
						and math.abs(s.y1 - s.y0) <= Parts.FENCE_EVEN
						and math.abs(mid - mean) <= Parts.FENCE_BEND
				end
			end
			-- (a side with a break keeps its short spans)
			if even and spans == few then
				run = longer
			end
		end
		table.insert(runs, { run = run, yaw = fenceYaw(ax, az, bx, bz), side = side })
	end
	-- the ends where another side's first span brings the post
	for _, r in runs do
		for _, other in runs do
			local head = other.run[1]
			local first = head and head.span
			if
				first
				and other ~= r
				and (first.x0 - other.side[1]) ^ 2 + (first.z0 - other.side[2]) ^ 2 < 0.01
				and (first.x0 - r.side[3]) ^ 2 + (first.z0 - r.side[4]) ^ 2 < 0.01
			then
				table.remove(r.run)
				break
			end
		end
	end
	local rng = bp.rng
	bp.rng = Rng.new(math.floor(math.abs(sides[1][1] * 31 + sides[1][2] * 17) * 8) + 1)
	local count = 0
	for _, r in runs do
		count = drawFence(bp, r.run, r.yaw, kind, fenceWood(bp, kind), count)
	end
	bp.rng = rng
	for _ = 1, draws do
		rng:next()
	end
end

-- Small props shared by special buildings, gardens, the market and the farms. All stand on y in the current frame.

function Parts.barrel(bp: BP, x: number, y: number, z: number)
	bp:beginProp("prop:barrel", x, y, z, 1, "detail") -- 2026-12-08: Blender barrel (Data/Kit)
	bp:add("cyl", 2.2, 1.8, 1.8, x, y + 1.1, z, 0, 0, 90, o(Palette.pick(bp.rng, Palette.planks)))
	bp:add("cyl", 0.25, 1.9, 1.9, x, y + 0.5, z, 0, 0, 90, o(Palette.metal[1], "fine"))
	bp:add("cyl", 0.25, 1.9, 1.9, x, y + 1.7, z, 0, 0, 90, o(Palette.metal[1], "fine"))
	bp:endKit()
end

function Parts.crate(bp: BP, x: number, y: number, z: number, s: number)
	bp:beginProp("prop:crate", x, y, z, s, "detail") -- 2026-12-08: Blender crate (Data/Kit)
	bp:rbox(s, s, s, x, y + s / 2, z, 0, bp.rng:float(-15, 15), 0, o(Palette.pick(bp.rng, Palette.planks)))
	bp:endKit()
end

-- Plank bench along local X, turned by `ry` degrees.
function Parts.bench(bp: BP, x: number, y: number, z: number, ry: number, len: number)
	local wood = Palette.pick(bp.rng, Palette.planks)
	bp:push(x, y, z, 0, ry, 0)
	bp:beginProp("prop:bench", 0, 0, 0, 1, "detail", len) -- 2026-12-08: Blender bench (Data/Kit), stretched to `len`
	bp:box(len, 0.35, 1.3, 0, 1.6, 0, o(wood))
	bp:box(0.4, 1.45, 1.1, -len / 2 + 0.6, 0.72, 0, o(wood))
	bp:box(0.4, 1.45, 1.1, len / 2 - 0.6, 0.72, 0, o(wood))
	bp:endKit()
	bp:pop()
end

-- Round haystack of radius r.
function Parts.haystack(bp: BP, x: number, y: number, z: number, r: number, lod: Blueprint.Lod?)
	local hay = { c = bp:jitter("#B89A55", 0.08), m = "Grass" }
	bp:beginProp("prop:haystack", x, y, z, r, lod or "detail") -- 2026-12-08: Blender haystack (Data/Kit)
	bp:add("cyl", r, 2 * r, 2 * r, x, y + r / 2, z, 0, 0, 90, o(hay, lod or "detail", { col = false, q = false }))
	bp:add("ball", 2 * r, 1.7 * r, 2 * r, x, y + r, z, 0, 0, 0, o(hay, lod or "detail", { col = false, q = false }))
	bp:endKit()
end

-- Two-wheeled hand cart, shafts toward local -Z, turned by `ry`.
function Parts.cart(bp: BP, x: number, y: number, z: number, ry: number)
	local wood = Palette.pick(bp.rng, Palette.planks)
	bp:push(x, y, z, 0, ry, 0)
	-- 2026-12-08: Blender cart (Data/Kit); its bounding box's middle is 1.05 toward the shafts
	bp:beginProp("prop:cart", 0, 0, -1.05, 1, "detail")
	bp:box(3.2, 0.4, 5, 0, 1.7, 0.4, o(wood))
	bp:box(0.3, 1.1, 5, -1.45, 2.4, 0.4, o(wood))
	bp:box(0.3, 1.1, 5, 1.45, 2.4, 0.4, o(wood))
	bp:box(3.2, 1.1, 0.3, 0, 2.4, 2.75, o(wood))
	for _, s in { -1, 1 } do
		bp:add("cyl", 0.35, 2.8, 2.8, s * 1.85, 1.4, 0.6, 0, 0, 0, o(Palette.timber[1]))
		bp:beam(s * 1, 1.7, -2, s * 0.8, 0.6, -5, 0.3, o(Palette.timber[1]))
	end
	bp:endKit()
	bp:pop()
end

-- Stack of split logs against a wall, along local X.
function Parts.woodpile(bp: BP, x: number, y: number, z: number, ry: number, len: number)
	local bark = { c = "#5A4634", m = "Wood" }
	bp:push(x, y, z, 0, ry, 0)
	-- 2026-12-08: Blender woodpile (Data/Kit), 2.9 deep around z 0.6, stretched to `len`
	bp:beginProp("prop:woodpile", 0, 0, 0.6, 1, "detail", len)
	for row = 0, 2 do
		bp:add("cyl", len - row * 0.6, 1.2, 1.2, 0, 0.6 + row * 1, (row % 2) * 0.5 - 0.25, 0, 0, 0, o(bark))
		bp:add("cyl", len - row * 0.6, 1.2, 1.2, 0, 0.6 + row * 1, (row % 2) * 0.5 + 0.95, 0, 0, 0, o(bark))
	end
	bp:endKit()
	bp:pop()
end

return Parts
