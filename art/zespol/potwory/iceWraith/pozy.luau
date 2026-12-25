--!strict
-- The ice wraith posed by the game's own motion (Data/MonsterStyles/IceWraith, Logic/SpiritMotion over the dump of its
-- bones), for render.py: `lune run art/zespol/potwory/iceWraith/pozy.luau OUT.json [film]` from the repository's root.
-- Each state: the body's motor `m` (the Hips' offset) and every bone's turn { axis x, y, z, angle } from the bone it hangs
-- on, in the model's axes. `film`: every moment of each state, 15 a second, for the ground check and moving pictures.
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local BipedPose = require("../../../../src/shared/Logic/BipedPose")
local BipedRigs = require("../../../../src/shared/Data/BipedRigs")
local BipedStyles = require("../../../../src/shared/Data/BipedStyles")
local SpiritMotion = require("../../../../src/shared/Logic/SpiritMotion")

local DT = 1 / 60
local I = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }

local names: { [string]: string } = {}
local rest: { [string]: BipedPose.Bone } = {}
for _, b in serde.decode("json", fs.readFile("tools/anim/rigs/iceWraith.json")).bones do
	rest[b.name] = { rest = I, pos = b.head }
	names[BipedRigs.keyOf(b.name)] = b.name
end
local bones, keyed, options = BipedPose.collect(names, rest, BipedRigs.get("iceWraith"))
local skel = assert(BipedPose.skeleton(bones, options), "the wraith's skeleton")
local style = assert(BipedStyles.get("iceWraith"), "the wraith's style")

local function capture(posed: BipedPose.Posed, views: { string }): any
	local out: { [string]: any } = {}
	for key, entry in posed do
		local name = keyed[key]
		if name then
			local x, y, z, w = BipedPose.toQuat(entry.rot)
			local s = math.sqrt(x * x + y * y + z * z)
			out[name] = if s < 1e-7 then {} else { { x / s, y / s, z / s, 2 * math.atan2(s, w) } }
		end
	end
	local o = (posed.Hips.offset or { 0, 0, 0 }) :: { number }
	return { m = { 1, 0, 0, 0, 1, 0, 0, 0, 1, o[1], o[2], o[3] }, bones = out, views = views }
end

local film = process.args[2] == "film"
local out: { [string]: any } = {}

-- One state played from its start; `at` seconds: the moment kept (all of them on film, to `long`).
local function play(name: string, at: number, long: number, views: { string }, input: { [string]: any })
	local inst = assert(SpiritMotion.new(skel, "iceWraith", 0.31, nil))
	local frames = {}
	local steps = math.round((if film then long else at) / DT)
	for i = 0, steps do
		local all: any = { now = i * DT, dt = DT, speed = 0, yawRate = 0, combat = false, snap = i == 0 }
		for key, v in input do
			all[key] = v
		end
		local posed = SpiritMotion.step(inst, all)
		if film and i % 4 == 0 then
			table.insert(frames, capture(posed, {}))
		elseif i == steps and not film then
			out[name] = capture(posed, views)
		end
	end
	if film then
		out[name] = frames
	end
end

play("idle1", 1.0, 20, { "q" }, {})
play("idle2", 5.6, 0.1, { "f" }, {})
play("guard", 1, 2, { "q" }, { combat = true })
play("walk", 2, 3, { "s" }, { speed = 5, gait = "walk" })
play("run", 2, 3, { "s", "q" }, { speed = 13, gait = "run" })
play("hunt", 2, 3, { "s" }, { speed = 13, gait = "run", combat = true })
play("turn", 2, 3, { "f" }, { speed = 13, gait = "run", combat = true, yawRate = 1.2 })
local HITS: { [string]: number } =
	{ heavy = 1.8, call = 1.2, swoop = 1.4, hurl = 0.74, aggro = 0.5, spawn = 0.7, deathFall = 0.16 }
for _, case in
	{
		{ "clawR", 0.41, "coil", { "q" } },
		{ "clawR", 0.55, "hit", { "q", "s" } },
		{ "clawR", 0.68, "after", { "q" } },
		{ "clawL", 0.55, "hit", { "f" } },
		{ "sweep", 0.41, "coil", { "q" } },
		{ "sweep", 0.55, "hit", { "q" } },
		{ "heavy", 1.6, "coil", { "q" } },
		{ "heavy", 1.8, "hit", { "s" } },
		{ "call", 0.9, "coil", { "q", "f" } },
		{ "call", 1.2, "hit", { "q" } },
		{ "swoop", 1.2, "air", { "s" } },
		{ "hurl", 0.58, "coil", { "q" } },
		{ "hurl", 0.74, "hit", { "s" } },
		{ "aggro", 0.95, "howl", { "f" } },
		{ "spawn", 0.62, "start", { "q" } },
		{ "spawn", 1.05, "rise", { "q" } },
		{ "deathFall", 0.45, "hang", { "q" } },
		{ "deathFall", 1.0, "heap", { "q" } },
		{ "deathFall", 2.3, "end", { "q", "s", "b" } },
	} :: { { any } }
do
	local hit = HITS[case[1]] or 0.55
	local length = SpiritMotion.length(style.actions[case[1]], hit)
	local run = { name = case[1], start = 0, hit = hit, reach = { 0, 0, -5 } }
	play(
		if film then case[1] else `{case[1]}_{case[3]}`,
		case[2],
		length + 0.3,
		case[4],
		{ combat = true, action = run }
	)
end

fs.writeFile(process.args[1], serde.encode("json", out))
