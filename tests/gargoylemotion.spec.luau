--!strict
-- The gargoyle (2026-12-25) on the dump of its bones (tools/anim/rigs/gargoyle.json): every bone of the map is there
-- and moved; every blow's strike ends exactly on the server's hit; its feet reach but do not cross the ground and no
-- joint goes under it; the statue stirs only its head; the wings open wide in the wide blow; it lies low when dead.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local BipedMotion = require("../src/shared/Logic/BipedMotion")
local BipedPose = require("../src/shared/Logic/BipedPose")
local BipedRigs = require("../src/shared/Data/BipedRigs")
local BipedStyles = require("../src/shared/Data/BipedStyles")
local T = require("./Test")

type Vec = { number }

local I = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
local STYLE = assert(BipedStyles.get("gargoyle"), "the gargoyle's style")

local list: { any } = serde.decode("json", fs.readFile("tools/anim/rigs/gargoyle.json")).bones
local names: { [string]: string } = {}
local rest: { [string]: BipedPose.Bone } = {}
for _, b in list do
	rest[b.name] = { rest = I, pos = b.head }
	names[BipedRigs.keyOf(b.name)] = b.name
end
local bones, keyed, options = BipedPose.collect(names, rest, BipedRigs.get("gargoyle"))
local skel = assert(BipedPose.skeleton(bones, options), "the gargoyle's skeleton")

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
	local inst = assert(BipedMotion.new(skel, "gargoyle", 0.31, nil))
	for i = 0, math.round(long * 60) do
		local all: any = { now = i / 60, dt = 1 / 60, speed = 0, yawRate = 0, combat = false, snap = i == 0 }
		for key, v in input do
			all[key] = v
		end
		sink(i / 60, BipedMotion.step(inst, all))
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

T.describe("Gargoyle (Data/MonsterStyles/Gargoyle)", function()
	T.it("the map finds all 22 bones", function()
		T.expect(#list).toBe(22)
		local used = {}
		for _, name in keyed do
			used[name] = true
		end
		for _, b in list do
			if not used[b.name] then
				error(`the bone {b.name} has no key`)
			end
		end
	end)

	T.it("every blow's strike ends exactly on the server's hit", function()
		for _, name in ACTIONS do
			for _, hit in { 0.55, 1.4, 1.8 } do
				local _, at, finish = BipedMotion.times(STYLE.actions[name], hit)
				T.expect(at).toBe(hit)
				local last
				for _, key in STYLE.actions[name].keys do
					if key.seg == "S" then
						last = key
					end
				end
				T.expect(last.u).toBe(1)
				if name ~= "deathFwd" then
					T.expect(finish > hit).toBe(true)
				end
				local c = BipedMotion.controlsAt(STYLE, name, hit, hit) :: any
				for k, v in last.pose do
					if string.sub(k, 1, 1) ~= "h" then -- (the head trails the body by the action's lag)
						T.expect(c[k]).toBeNear(v, 1e-9)
					end
				end
			end
		end
	end)

	T.it("no joint goes under the ground and nothing breaks, walking, running and in every action", function()
		local cases: { [string]: any } =
			{ walk = { speed = 4.2 }, run = { speed = 10, gait = "run" }, guard = { combat = true } }
		for _, name in ACTIONS do
			cases[name] = blow(name, if name == "deathFwd" then 0.16 else 1.4)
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

	T.it("at rest a statue: only the head and the glance's wings stir", function()
		local first: { [string]: Vec }? = nil
		local turned = 0
		play(40, {}, function(_, posed)
			local now = places(posed)
			local was = first or now
			first = was
			for _, foot in { "LeftFoot", "RightFoot", "Hips" } do
				for axis = 1, 3 do
					T.expect(now[foot][axis]).toBeNear(was[foot][axis], 0.02)
				end
			end
			local both = 0
			for _, key in { "Neck", "Head" } do
				local _, _, _, w = BipedPose.toQuat(posed[key].rot)
				both += 2 * math.acos(math.clamp(math.abs(w), 0, 1))
			end
			turned = math.max(turned, both)
		end)
		T.expect(turned > 0.6).toBe(true)
	end)

	T.it("the wide blow throws the wings open; killed, it lies low", function()
		local widest, folded = 0, 0
		play(1.2, blow("buffet", 0.55), function(_, posed)
			widest = math.max(widest, places(posed).WingTipR[1])
		end)
		play(0, {}, function(_, posed)
			folded = places(posed).WingTipR[1]
		end)
		T.expect(widest > folded + 0.6).toBe(true)
		play(4, blow("deathFwd", 0.16), function(t, posed)
			if t > 3.9 then
				local at = places(posed)
				T.expect(at.Head[2] < 1.4).toBe(true)
				T.expect(at.Hips[2] < 1.4).toBe(true)
			end
		end)
	end)
end)
