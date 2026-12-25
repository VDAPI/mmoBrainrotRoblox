--!strict
-- The ice wraith (2026-12-25) on the dump of its bones (tools/anim/rigs/iceWraith.json), moved by Logic/SpiritMotion:
-- every bone of the map is there and moved; every blow's strike ends exactly on the server's hit; it hangs over the
-- ground and no joint goes under it; its robe comes after it, drift and lunge; at rest it looks round and closes its
-- claws; killed, it lies low on its spread robe; and it is not in the game yet.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local BipedPose = require("../src/shared/Logic/BipedPose")
local BipedRigs = require("../src/shared/Data/BipedRigs")
local BipedStyles = require("../src/shared/Data/BipedStyles")
local MonsterAssets = require("../src/shared/Data/MonsterAssets")
local Monsters = require("../src/shared/Data/Monsters")
local SpiritMotion = require("../src/shared/Logic/SpiritMotion")
local T = require("./Test")

type Vec = { number }

local I = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
local STYLE = assert(BipedStyles.get("iceWraith"), "the wraith's style")

local list: { any } = serde.decode("json", fs.readFile("tools/anim/rigs/iceWraith.json")).bones
local names: { [string]: string } = {}
local rest: { [string]: BipedPose.Bone } = {}
for _, b in list do
	rest[b.name] = { rest = I, pos = b.head }
	names[BipedRigs.keyOf(b.name)] = b.name
end
local bones, keyed, options = BipedPose.collect(names, rest, BipedRigs.get("iceWraith"))
local skel = assert(BipedPose.skeleton(bones, options), "the wraith's skeleton")

local function mul(a: Vec, b: Vec): Vec
	local o = table.create(9, 0)
	for r = 0, 2 do
		for c = 1, 3 do
			o[r * 3 + c] = a[r * 3 + 1] * b[c] + a[r * 3 + 2] * b[3 + c] + a[r * 3 + 3] * b[6 + c]
		end
	end
	return o
end

local function apply(m: Vec, v: Vec): Vec
	return {
		m[1] * v[1] + m[2] * v[2] + m[3] * v[3],
		m[4] * v[1] + m[5] * v[2] + m[6] * v[3],
		m[7] * v[1] + m[8] * v[2] + m[9] * v[3],
	}
end

-- Every joint's place in the pose.
local function places(posed: BipedPose.Posed): { [string]: Vec }
	local turn: { [string]: Vec } = {}
	for key, entry in posed do
		if keyed[key] then
			turn[keyed[key]] = entry.rot
		end
	end
	local at: { [string]: { rot: Vec, pos: Vec } } = {}
	local out: { [string]: Vec } = {}
	for _, b in list do
		local own = turn[b.name] or I
		local up = if b.parent then at[b.parent] else nil
		if up then
			local p = rest[b.parent].pos
			local d = apply(up.rot, { b.head[1] - p[1], b.head[2] - p[2], b.head[3] - p[3] })
			at[b.name] = { rot = mul(up.rot, own), pos = { up.pos[1] + d[1], up.pos[2] + d[2], up.pos[3] + d[3] } }
		else
			local o = (posed.Hips.offset or { 0, 0, 0 }) :: Vec
			at[b.name] = { rot = own, pos = { b.head[1] + o[1], b.head[2] + o[2], b.head[3] + o[3] } }
		end
		out[b.name] = at[b.name].pos
	end
	return out
end

local function play(long: number, input: { [string]: any }, sink: (number, BipedPose.Posed) -> ())
	local inst = assert(SpiritMotion.new(skel, "iceWraith", 0.31, nil), "the wraith's motion")
	for i = 0, math.round(long * 60) do
		local all: any = { now = i / 60, dt = 1 / 60, speed = 0, yawRate = 0, combat = false, snap = i == 0 }
		for key, v in input do
			all[key] = v
		end
		sink(i / 60, SpiritMotion.step(inst, all))
	end
end

local function blow(name: string, hit: number): { [string]: any }
	return { combat = true, action = { name = name, start = 0, hit = hit, reach = { 0, 0, -5 } } }
end

local ACTIONS: { string } = {}
for name in STYLE.actions :: { [string]: any } do
	table.insert(ACTIONS, name)
end
table.sort(ACTIONS)

T.describe("Ice wraith (Data/MonsterStyles/IceWraith)", function()
	T.it("the map finds all 29 bones and the motion moves every one", function()
		T.expect(#list).toBe(29)
		local used = {}
		play(0, {}, function(_, posed)
			for key in posed do
				if keyed[key] then
					used[keyed[key]] = true
				end
			end
		end)
		for _, b in list do
			if not used[b.name] then
				error(`nothing moves the bone {b.name}`)
			end
		end
	end)

	T.it("every blow's strike ends exactly on the server's hit", function()
		for _, name in ACTIONS do
			for _, hit in { 0.55, 1.4, 1.8 } do
				local _, at, finish = SpiritMotion.times(STYLE.actions[name], hit)
				T.expect(at).toBe(hit)
				local last
				for _, key in STYLE.actions[name].keys do
					if key.seg == "S" then
						last = key
					end
				end
				T.expect(last.u).toBe(1)
				T.expect(finish > hit).toBe(true)
				local c = SpiritMotion.controlsAt(STYLE, name, hit, hit) :: any
				for k, v in last.pose do
					if string.sub(k, 1, 1) ~= "h" then -- (the head trails the body by the action's lag)
						T.expect(c[k]).toBeNear(v, 1e-9)
					end
				end
			end
		end
	end)

	T.it("the claws come down from over the hood in front of it, soonest on the hit", function()
		local top, atHit, before = 0, nil :: Vec?, nil :: Vec?
		play(1, blow("clawR", 0.55), function(t, posed)
			local hand = places(posed).ClawsR
			if t < 0.45 then
				top = math.max(top, hand[2])
			end
			if math.abs(t - 0.45) < 1e-6 then
				before = hand
			elseif math.abs(t - 0.55) < 1e-6 then
				atHit = hand
			end
		end)
		local a, b = assert(before, "the moment before the hit"), assert(atHit, "the moment of the hit")
		T.expect(top > 5.9).toBe(true)
		T.expect(b[2] < 5.0).toBe(true)
		T.expect(b[3] < a[3] - 1.5).toBe(true)
	end)

	T.it("no joint goes under the ground and nothing breaks, drifting, hunting and in every action", function()
		local cases: { [string]: any } = {
			idle = {},
			walk = { speed = 5, gait = "walk" },
			hunt = { speed = 13, gait = "run", combat = true, yawRate = 1.5 },
		}
		for _, name in ACTIONS do
			cases[name] = blow(name, if name == "deathFall" then 0.16 else 1.4)
		end
		for name, input in cases do
			play(4, input, function(t, posed)
				for bone, at in places(posed) do
					if at[2] ~= at[2] or at[2] < 0 then
						error(`{name} at {t}: {bone} at {at[2]}`)
					end
				end
			end)
		end
	end)

	T.it("nothing jumps from frame to frame", function()
		local cases: { [string]: any } = { idle = {}, hunt = { speed = 13, gait = "run", combat = true } }
		for _, name in ACTIONS do
			cases[name] = blow(name, if name == "deathFall" then 0.16 else 0.8)
		end
		for name, input in cases do
			local was: { [string]: Vec }? = nil
			play(4, input, function(t, posed)
				local now = places(posed)
				local last = was
				if last then
					for bone, at in now do
						local p = last[bone]
						local d = math.sqrt((at[1] - p[1]) ^ 2 + (at[2] - p[2]) ^ 2 + (at[3] - p[3]) ^ 2)
						if d > 2.8 then
							error(`{name} at {t}: {bone} jumps {d}`)
						end
					end
				end
				was = now
			end)
		end
	end)

	T.it("the robe hangs behind the drift and the lower bones come later", function()
		local still, moving = 0, 0
		play(0, {}, function(_, posed)
			still = places(posed).RobeB3[3]
		end)
		play(3, { speed = 13, gait = "run" }, function(_, posed)
			local at = places(posed)
			moving = at.RobeB3[3] - at.Hips[3]
		end)
		T.expect(moving > still + 0.4).toBe(true)
		-- let go from rest: the first bone of the chain is swept back before the last
		local inst = assert(SpiritMotion.new(skel, "iceWraith", 0.31, nil), "the wraith's motion")
		local first, last
		for i = 0, 240 do
			SpiritMotion.step(
				inst,
				{
					now = i / 60,
					dt = 1 / 60,
					speed = if i > 60 then 13 else 0,
					yawRate = 0,
					combat = false,
					snap = i == 0,
				} :: any
			)
			local rows = assert(inst.robe, "the robe")
			if not first and rows[1].pitch.x > 0.3 then
				first = i
			end
			if not last and rows[3].pitch.x > 0.3 then
				last = i
			end
		end
		T.expect(first ~= nil and last ~= nil and last > first + 6).toBe(true)
	end)

	T.it("at rest it turns its head both ways and closes its claws", function()
		local least, most, closed = 9, -9, 0
		play(40, {}, function(_, posed)
			local yaw = 0
			for _, key in { "Neck", "Head" } do
				local _, y, _, w = BipedPose.toQuat(posed[key].rot)
				yaw += 2 * math.atan2(y, w)
			end
			least, most = math.min(least, yaw), math.max(most, yaw)
			local x, _, _, w = BipedPose.toQuat(posed.RightToeBase.rot)
			closed = math.min(closed, 2 * math.atan2(x, w))
		end)
		T.expect(least < -0.3 and most > 0.3).toBe(true)
		T.expect(closed < -0.25).toBe(true)
	end)

	T.it("killed, it comes down and lies on its robe, and does not fade", function()
		local inst = assert(SpiritMotion.new(skel, "iceWraith", 0.31, nil), "the wraith's motion")
		local at: { [string]: Vec } = {}
		for i = 0, 240 do
			local input: any = blow("deathFall", 0.16)
			input.now, input.dt, input.speed, input.yawRate, input.snap = i / 60, 1 / 60, 0, 0, i == 0
			at = places(SpiritMotion.step(inst, input))
		end
		for bone, p in at do
			if p[2] > 1.7 then
				error(`{bone} stays up at {p[2]}`)
			end
		end
		T.expect(SpiritMotion.fade(inst)).toBe(0)
	end)

	T.it("the kind is not in the game yet (art/zespol/potwory/iceWraith/WPISY.md)", function()
		T.expect(Monsters.get("iceWraith")).toBeNil()
		T.expect(MonsterAssets.iceWraith).toBeNil()
	end)
end)
