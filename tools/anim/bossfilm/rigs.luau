--!strict
-- Boss films (bossy.film): the skeletons and the weapons of the mannequins. The four humanoid bosses come from their
-- rig dumps (tools/anim/rigs/<boss>.json, read as client/Anim/BipedRig reads the bones); Vaelgrath has no dump, so
-- his skeleton here is an ESTIMATE under the Tripo biped names his model has (Data/BipedRigs ALIASES).
-- Weapons are part of the meshes (Tripo) and nobody measured them: the directions and lengths below are estimates from
-- the dump's bounding box and the fist's knuckle line (index to little finger).

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local BipedPose = require("../../../src/shared/Logic/BipedPose")
local BipedRigs = require("../../../src/shared/Data/BipedRigs")
local Bosses = require("../../../src/shared/Data/Bosses")
local MonsterAssets = require("../../../src/shared/Data/MonsterAssets")

type Vec = { number }
type Mat = { number }

local Rigs = {}

-- (the points are dump units in the export's own axes: `dir` from the fist to the tip, `back` the shaft behind it)
export type Weapon = { hand: string, kind: string, dir: Vec, length: number, back: number }
Rigs.WEAPONS = {
	-- Grimrok's cleaver sits in the LEFT hand (owner 2026-11-01); the box ends at x -2.7, on the line of the knuckles
	grimrok = { hand = "LeftHand", kind = "cleaver", dir = { -0.53, 0.13, -0.84 }, length = 2.5, back = 0.55 },
	-- the box reaches ahead to z -2.8 (the fist at -1.6)
	morvane = { hand = "RightHand", kind = "sceptre", dir = { -0.26, 0.1, -0.96 }, length = 1.25, back = 0.7 },
	-- the greatsword widens the box to x 2.94, z 1.07 (the fist at 0.7, 0.4)
	azgor = { hand = "RightHand", kind = "greatsword", dir = { 0.93, 0.21, 0.28 }, length = 2.4, back = 0.5 },
} :: { [string]: Weapon }

-- Vaelgrath (estimate, dump units, height 4.70, front -Z): a dragon upright on its hind legs, the wings its arms.
local V = {
	Hip = { 0, 1.75, 0.15 },
	Waist = { 0, 2.05, 0.1 },
	Spine01 = { 0, 2.4, 0.02 },
	Spine02 = { 0, 2.8, -0.05 },
	NeckTwist01 = { 0, 3.2, -0.1 },
	Head = { 0, 3.95, -0.25 },
	HeadTop_End = { 0, 4.05, -1.05 },
	L_Clavicle = { -0.2, 3.0, 0.02 },
	L_Upperarm = { -0.5, 2.95, 0.08 },
	L_Forearm = { -1.05, 2.45, 0.3 },
	L_Hand = { -1.5, 1.75, 0.1 },
	LeftHandMiddle1 = { -1.75, 1.3, 0.05 },
	L_Thigh = { -0.4, 1.7, 0.15 },
	L_Calf = { -0.5, 0.98, -0.12 },
	L_Foot = { -0.5, 0.3, 0.2 },
	L_ToeBase = { -0.55, 0.1, -0.2 },
}

local function unit(v: Vec): Vec
	local l = math.sqrt(v[1] * v[1] + v[2] * v[2] + v[3] * v[3])
	return { v[1] / l, v[2] / l, v[3] / l }
end
local function cross(a: Vec, b: Vec): Vec
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end
local function apply(m: Mat, v: Vec): Vec
	return {
		m[1] * v[1] + m[2] * v[2] + m[3] * v[3],
		m[4] * v[1] + m[5] * v[2] + m[6] * v[3],
		m[7] * v[1] + m[8] * v[2] + m[9] * v[3],
	}
end
Rigs.apply = apply

export type Rig = {
	skel: BipedPose.Skeleton,
	scale: number, -- studs per dump unit in the game
	size: number, -- the boss's LookScale (Data/Bosses look.size)
	estimated: boolean,
	height: number, -- studs
	weapon: { hand: string, kind: string, dir: Vec, length: number, back: number, grip: Vec }?, -- studs, posed axes
}

function Rigs.load(id: string): Rig
	local size = Bosses.byId[id].look.size
	local asset = MonsterAssets[id]
	local scale = size * (asset.visual or 1)
	local rest: { [string]: BipedPose.Bone } = {}
	local names: { [string]: string } = {}
	local function add(name: string, look: Vec, upHint: Vec, pos: Vec)
		local back = unit({ -look[1], -look[2], -look[3] })
		local k = upHint[1] * back[1] + upHint[2] * back[2] + upHint[3] * back[3]
		local up = unit({ upHint[1] - back[1] * k, upHint[2] - back[2] * k, upHint[3] - back[3] * k })
		local right = cross(up, back)
		rest[name] = {
			rest = { right[1], up[1], back[1], right[2], up[2], back[2], right[3], up[3], back[3] },
			pos = { pos[1] * scale, pos[2] * scale, pos[3] * scale },
		}
		local key = BipedRigs.keyOf(name)
		if not names[key] then
			names[key] = name
		end
	end
	local path = `tools/anim/rigs/{id}.json`
	local estimated = not fs.isFile(path)
	if estimated then
		assert(id == "vaelgrath", `no rig dump of {id}`)
		for name, p in V do
			add(name, { 0, 0, -1 }, { 0, 1, 0 }, p)
			local twin = if string.sub(name, 1, 2) == "L_"
				then "R_" .. string.sub(name, 3)
				elseif string.sub(name, 1, 4) == "Left" then "Right" .. string.sub(name, 5)
				else nil
			if twin then
				add(twin, { 0, 0, -1 }, { 0, 1, 0 }, { -p[1], p[2], p[3] })
			end
		end
	else
		for _, b in serde.decode("json", fs.readFile(path)).bones do
			add(b.name, b.look, b.up, b.pos)
		end
	end
	local bones, _, options = BipedPose.collect(names, rest, BipedRigs.get(id))
	local skel = BipedPose.skeleton(bones, options) :: BipedPose.Skeleton
	assert(skel, id)
	local w = Rigs.WEAPONS[id]
	local weapon = nil
	if w then
		local dir = unit(w.dir)
		if skel.fix then
			dir = apply(skel.fix.turn, dir)
		end
		local side = string.sub(w.hand, 1, -5)
		local a, b = bones[w.hand].pos, bones[side .. "HandMiddle1"].pos
		weapon = {
			hand = w.hand,
			kind = w.kind,
			dir = dir,
			length = w.length * scale,
			back = w.back * scale,
			grip = { (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, (a[3] + b[3]) / 2 },
		}
	end
	return {
		skel = skel,
		scale = scale,
		size = size,
		estimated = estimated,
		height = asset.height * scale,
		weapon = weapon,
	}
end

return Rigs
