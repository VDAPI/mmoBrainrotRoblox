--!strict
-- Procedural looks of gathering nodes (owner 2026-12-07, Data/GatherLooks). Pure: `build(kindId, seed)` returns the
-- parts of one node relative to its ground point; GatherService turns them into Parts. Same seed, same node.
--   ore: a main rock (primary, solid) with a wedge cap, smaller rocks around it (grounded: the server drops each onto
--        the terrain under it), the ore's nuggets or crystals growing out of the main rock's faces, flat bands on its
--        faces and neon sparks on crystal tips for rare ores.
--   herb: a leaf rosette, a main stem (primary) with leaf pairs, side stems ending in buds and a radial flower on top.
-- Rotations are YXZ Euler angles {rx, ry, rz} (CFrame.fromEulerAnglesYXZ: Z first, then X, then Y). Blocks, wedges and
-- balls run along their local Y; cylinders along their local X.

local GatherLooks = require("../Data/GatherLooks")
local Rng = require("./Rng")

export type Vec = { number }

export type PartSpec = {
	name: string,
	shape: "Block" | "Ball" | "Cylinder" | "Wedge",
	size: Vec,
	pos: Vec,
	rot: Vec,
	color: string,
	material: string,
	transparency: number,
	solid: boolean,
	grounded: boolean, -- the server drops it onto the terrain under it
	primary: boolean,
	light: GatherLooks.Light?,
}

local GatherLayout = {}

local TAU = 2 * math.pi

-- A local vector turned by YXZ Euler angles (matches CFrame.fromEulerAnglesYXZ(rx, ry, rz) * v).
function GatherLayout.rotate(rot: Vec, v: Vec): Vec
	local x, y, z = v[1], v[2], v[3]
	local cz, sz = math.cos(rot[3]), math.sin(rot[3])
	x, y = x * cz - y * sz, x * sz + y * cz
	local cx, sx = math.cos(rot[1]), math.sin(rot[1])
	y, z = y * cx - z * sx, y * sx + z * cx
	local cy, sy = math.cos(rot[2]), math.sin(rot[2])
	x, z = x * cy + z * sy, -x * sy + z * cy
	return { x, y, z }
end

local function add(a: Vec, b: Vec, k: number?): Vec
	local f = k or 1
	return { a[1] + b[1] * f, a[2] + b[2] * f, a[3] + b[3] * f }
end

-- A hex colour scaled by f (shading variation per node).
function GatherLayout.shade(hex: string, f: number): string
	local r, g, b = tonumber(hex:sub(2, 3), 16) or 0, tonumber(hex:sub(4, 5), 16) or 0, tonumber(hex:sub(6, 7), 16) or 0
	local function c(v: number): number
		return math.clamp(math.floor(v * f + 0.5), 0, 255)
	end
	return string.format("#%02X%02X%02X", c(r), c(g), c(b))
end

local function spec(name: string, shape: any, size: Vec, pos: Vec, rot: Vec, color: string, material: string): PartSpec
	return {
		name = name,
		shape = shape,
		size = size,
		pos = pos,
		rot = rot,
		color = color,
		material = material,
		transparency = 0,
		solid = false,
		grounded = false,
		primary = false,
	}
end

-- Ores -----------------------------------------------------------------------------------------------

-- Faces of a box a vein may grow from: outward normal in the box's frame (no bottom face).
local FACES: { Vec } = { { 1, 0, 0 }, { -1, 0, 0 }, { 0, 0, 1 }, { 0, 0, -1 }, { 0, 1, 0 } }

-- A point on a face of a box of `size` (kept off the edges and the buried lower part).
local function facePoint(rng: Rng.Rng, size: Vec, normal: Vec): Vec
	local p = {}
	for i = 1, 3 do
		if normal[i] ~= 0 then
			p[i] = normal[i] * size[i] / 2
		elseif i == 2 then
			p[i] = size[2] * rng:float(-0.05, 0.35)
		else
			p[i] = size[i] * rng:float(-0.3, 0.3)
		end
	end
	return p
end

local function ore(look: GatherLooks.OreLook, rng: Rng.Rng): { PartSpec }
	local out: { PartSpec } = {}
	local rock = look.rock
	local function jit(v: number): number
		return v * rng:float(0.88, 1.12)
	end
	local function rockColor(): string
		return GatherLayout.shade(rock.color, rng:float(0.88, 1.1))
	end

	-- main rock
	local main = { jit(rock.size[1]), jit(rock.size[2]), jit(rock.size[3]) }
	local mainRot = { rng:float(-0.16, 0.16), rng:float(0, TAU), rng:float(-0.16, 0.16) }
	local mainPos = { 0, main[2] / 2 - rock.sink, 0 }
	local base = spec("Rock", "Block", main, mainPos, mainRot, rockColor(), rock.material)
	base.solid, base.primary = true, true
	table.insert(out, base)

	-- wedge cap: a sloped top so the silhouette is not a box
	local capSize = { main[1] * rng:float(0.7, 0.9), main[2] * rng:float(0.35, 0.5), main[3] * rng:float(0.6, 0.8) }
	local capRot = { mainRot[1], mainRot[2] + (if rng:next() < 0.5 then 0 else math.pi), mainRot[3] }
	local capPos = add(
		mainPos,
		GatherLayout.rotate(capRot, { main[1] * rng:float(-0.1, 0.1), main[2] / 2 + capSize[2] / 2 - 0.15, 0 })
	)
	table.insert(out, spec("Cap", "Wedge", capSize, capPos, capRot, rockColor(), rock.capMaterial or rock.material))

	-- smaller rocks around it
	local start = rng:float(0, TAU)
	for i = 1, rock.sides do
		local angle = start + (i - 1) * TAU / rock.sides + rng:float(-0.4, 0.4)
		local radius = rng:float(rock.spread[1], rock.spread[2])
		local f = rng:float(0.32, 0.55)
		local roll = rng:next()
		local shape = if roll < 0.34 then "Ball" elseif roll < 0.67 then "Wedge" else "Block"
		local size = if shape == "Ball"
			then { main[2] * f * 1.3, main[2] * f * 1.3, main[2] * f * 1.3 }
			else { main[1] * f, main[2] * f * rng:float(0.8, 1.2), main[3] * f }
		local rot = { rng:float(-0.25, 0.25), rng:float(0, TAU), rng:float(-0.25, 0.25) }
		-- a quarter of it in the ground
		local pos = { math.cos(angle) * radius, size[2] * 0.25, math.sin(angle) * radius }
		local side = spec("Stone", shape, size, pos, rot, rockColor(), rock.material)
		side.grounded = true
		table.insert(out, side)
	end

	-- veins / crystals on the main rock
	local vein = look.vein
	local tips: { Vec } = {}
	local firstVein = #out + 1
	for i = 1, vein.count do
		local normal = FACES[(i - 1) % #FACES + 1]
		local point = facePoint(rng, main, normal)
		if normal[2] == 1 then
			point[2] += capSize[2] * 0.5 -- the cap covers the top face
		end
		local at = add(mainPos, GatherLayout.rotate(mainRot, point))
		local n = GatherLayout.rotate(mainRot, normal)
		local color = GatherLayout.shade(vein.color, rng:float(0.9, 1.1))
		if vein.style == "nugget" then
			local d = rng:float(vein.size[1], vein.size[2])
			local part = spec("Ore", "Ball", { d, d, d }, add(at, n, d * 0.12), { 0, 0, 0 }, color, vein.material)
			part.transparency = vein.transparency or 0
			table.insert(out, part)
			table.insert(tips, add(at, n, d * 0.55))
		else
			local w = rng:float(vein.size[1], vein.size[2])
			local lengths = vein.length or { 1, 1.5 }
			local len = rng:float(lengths[1], lengths[2])
			-- lean the crystal out of its face (top face: almost upright, random way)
			local yaw = if normal[2] == 1 then rng:float(0, TAU) else math.atan2(n[1], n[3])
			local lean = if normal[2] == 1 then rng:float(0, 0.45) else rng:float(0.45, 0.95)
			local rot = { lean, yaw + rng:float(-0.25, 0.25), 0 }
			local axis = GatherLayout.rotate(rot, { 0, 1, 0 })
			local part =
				spec("Ore", "Block", { w, len, w }, add(at, axis, len / 2 - w * 0.35), rot, color, vein.material)
			part.transparency = vein.transparency or 0
			table.insert(out, part)
			table.insert(tips, add(at, axis, len - w * 0.35))
		end
	end
	if look.light then
		out[firstVein].light = look.light
	end

	-- flat bands on the main rock's side faces (same frame as the rock, thin along the face's normal)
	local streak = look.streak
	if streak then
		for i = 1, streak.count do
			local normal = FACES[(i + 1) % 4 + 1]
			local size = {}
			local local_ = {}
			for k = 1, 3 do
				if normal[k] ~= 0 then
					size[k] = 0.14
					local_[k] = normal[k] * (main[k] / 2 + 0.03)
				elseif k == 2 then
					size[k] = main[2] * rng:float(0.5, 0.8)
					local_[k] = main[2] * rng:float(-0.1, 0.1)
				else
					size[k] = main[k] * rng:float(0.12, 0.22)
					local_[k] = main[k] * rng:float(-0.25, 0.25)
				end
			end
			local band = spec(
				"Streak",
				"Block",
				size,
				add(mainPos, GatherLayout.rotate(mainRot, local_)),
				mainRot,
				GatherLayout.shade(streak.color, rng:float(0.9, 1.1)),
				streak.material
			)
			table.insert(out, band)
		end
	end

	-- neon sparks on the tips of the first veins
	local glint = look.glint
	if glint then
		for i = 1, math.min(glint.count, #tips) do
			local s = glint.size
			table.insert(out, spec("Glint", "Ball", { s, s, s }, tips[i], { 0, 0, 0 }, glint.color, "Neon"))
		end
	end
	return out
end

-- Herbs ----------------------------------------------------------------------------------------------

-- A thin cylinder from `from` along the direction of `rot` (lean, yaw); returns the part and its top.
local function stem(name: string, from: Vec, length: number, width: number, lean: number, yaw: number, color: string)
	local rot = { lean, yaw, math.pi / 2 }
	local axis = GatherLayout.rotate(rot, { 1, 0, 0 })
	local part = spec(name, "Cylinder", { length, width, width }, add(from, axis, length / 2), rot, color, "Grass")
	return part, add(from, axis, length)
end

-- A leaf blade from `from`, leaning `lean` from vertical towards `yaw`.
local function leaf(look: GatherLooks.HerbLook, rng: Rng.Rng, from: Vec, lean: number, yaw: number, f: number): PartSpec
	local l = look.leaf
	local len, w = l.length * f * rng:float(0.85, 1.15), l.width * f * rng:float(0.9, 1.1)
	local rot = { lean, yaw, 0 }
	local axis = GatherLayout.rotate(rot, { 0, 1, 0 })
	return spec(
		"Leaf",
		"Block",
		{ w, len, 0.06 },
		add(from, axis, len / 2),
		rot,
		GatherLayout.shade(l.color, rng:float(0.88, 1.12)),
		l.material
	)
end

local function herb(look: GatherLooks.HerbLook, rng: Rng.Rng): { PartSpec }
	local out: { PartSpec } = {}
	local fl = look.flower
	local h = look.height * rng:float(0.88, 1.12)
	local turn = rng:float(0, TAU)

	-- main stem (primary: the prompt hangs on it)
	local main, top = stem("Stem", { 0, -0.15, 0 }, h + 0.15, look.stemWidth, rng:float(0, 0.12), turn, look.stemColor)
	main.primary = true
	table.insert(out, main)

	-- rosette at the ground
	for i = 1, look.leaf.count do
		local yaw = turn + (i - 0.5) * TAU / look.leaf.count + rng:float(-0.3, 0.3)
		table.insert(out, leaf(look, rng, { 0, 0, 0 }, look.leaf.lean + rng:float(-0.15, 0.15), yaw, 1))
	end
	-- leaf pair(s) on the main stem
	for i = 1, look.leaf.onStem do
		local from = add({ 0, -0.15, 0 }, { top[1], top[2] + 0.15, top[3] }, 0.35 + 0.12 * i)
		local yaw = turn + i * math.pi + rng:float(-0.3, 0.3)
		table.insert(out, leaf(look, rng, from, 0.95 + rng:float(-0.1, 0.1), yaw, 0.6))
	end

	-- side stems with buds
	for i = 2, look.stems do
		local yaw = turn + (i - 1) * TAU / look.stems + rng:float(-0.4, 0.4)
		local part, tip = stem(
			"Stem",
			{ 0, -0.1, 0 },
			h * rng:float(0.55, 0.75),
			look.stemWidth * 0.8,
			rng:float(0.25, 0.45),
			yaw,
			look.stemColor
		)
		table.insert(out, part)
		local d = fl.centreSize * rng:float(1.1, 1.5)
		table.insert(
			out,
			spec(
				"Bud",
				"Ball",
				{ d, d, d },
				tip,
				{ 0, 0, 0 },
				GatherLayout.shade(fl.bud, rng:float(0.92, 1.08)),
				fl.material
			)
		)
	end

	-- the flower: petals around the stem's top, centre over them
	local petalColor = GatherLayout.shade(fl.color, rng:float(0.94, 1.06))
	local start = rng:float(0, TAU)
	for i = 1, fl.petals do
		local yaw = start + (i - 1) * TAU / fl.petals
		local open = fl.open + rng:float(-0.08, 0.08)
		local dir = GatherLayout.rotate({ open, yaw, 0 }, { 0, 1, 0 })
		local petal: PartSpec
		if fl.style == "round" then
			-- a disc lying in the petal's plane: its axis (local X) is the plane's normal
			local d = fl.size * rng:float(0.92, 1.08)
			petal = spec(
				"Petal",
				"Cylinder",
				{ 0.05, d, d },
				add(top, dir, d * 0.42),
				{ math.pi / 2 - open, yaw, math.pi / 2 },
				petalColor,
				fl.material
			)
		else
			local len = fl.size * rng:float(0.92, 1.08)
			petal = spec(
				"Petal",
				"Block",
				{ fl.width or 0.25, len, 0.05 },
				add(top, dir, len / 2),
				{ open, yaw, 0 },
				petalColor,
				fl.material
			)
		end
		petal.transparency = fl.transparency or 0
		table.insert(out, petal)
	end
	local c = fl.centreSize
	local centre = spec(
		"Centre",
		"Ball",
		{ c, c, c },
		add(top, { 0, c * 0.2, 0 }),
		{ 0, 0, 0 },
		fl.centre,
		fl.centreMaterial
	)
	centre.light = look.light
	table.insert(out, centre)
	return out
end

-- The parts of a node of kind `kindId` (nil: no procedural look, e.g. fishing spots).
function GatherLayout.build(kindId: string, seed: number): { PartSpec }?
	local look = GatherLooks.get(kindId)
	if not look then
		return nil
	end
	local rng = Rng.new(seed)
	if look.kind == "ore" then
		return ore(look.ore, rng)
	end
	return herb(look.herb, rng)
end

return GatherLayout
