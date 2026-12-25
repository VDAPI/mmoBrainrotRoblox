--!strict
-- The tomb scarab (2026-12-25, art/zespol/potwory/tombScarab) on the dump of its bones under the `scarab` recipe: every
-- bone mapped once, two tripods that never slide, the horn from below and the shut mandibles exactly on the server's
-- hit, the wing covers flung open by the slam, both deaths low on the ground.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Monsters = require("../src/shared/Data/Monsters")
local OctoPose = require("../src/shared/Logic/OctoPose")
local OctoRigs = require("../src/shared/Data/OctoRigs")
local OctoSim = require("./OctoSim")
local RigidMotion = require("../src/shared/Logic/RigidMotion")
local RigidStyles = require("../src/shared/Data/RigidStyles")
local T = require("./Test")

local DT = 1 / 60
local W = 0.55 -- a plain blow's wind-up

local dump = OctoSim.load("tombScarab", 1)
local raw = serde.decode("json", fs.readFile("tools/anim/rigs/tombScarab.json"))
local STYLE = assert(RigidStyles.get("scarab"), "the scarab's style")

local function scarab(): OctoSim.Sim
	return OctoSim.of(dump, "tombScarab", "scarab")
end

local function drive(sim: OctoSim.Sim, frames: number, input: { [string]: any }, each: ((number) -> ())?)
	for k = 1, frames do
		OctoSim.step(sim, DT, input, true)
		if each then
			each(k)
		end
	end
end

local function toGround(sim: OctoSim.Sim, x: number, y: number, z: number): (number, number, number)
	local m = (sim.posed :: RigidMotion.Posed).m
	return m[1] * x + m[2] * y + m[3] * z + m[10],
		m[4] * x + m[5] * y + m[6] * z + m[11],
		m[7] * x + m[8] * y + m[9] * z + m[12]
end

-- The face plate's front edge (the head is the scarab's one arm), in the ground frame.
local function muzzle(sim: OctoSim.Sim): (number, number)
	local arm, f = sim.skel.arms[1], sim.octo.arms[1]
	local _, y, z = toGround(sim, OctoPose.foot(arm, f.psi, f.c))
	return y, z
end

-- `v` turned by `angle` about the unit axis `a`.
local function turned(a: { number }, angle: number, v: { number }): { number }
	local c, s = math.cos(angle), math.sin(angle)
	local d = (a[1] * v[1] + a[2] * v[2] + a[3] * v[3]) * (1 - c)
	return {
		v[1] * c + (a[2] * v[3] - a[3] * v[2]) * s + a[1] * d,
		v[2] * c + (a[3] * v[1] - a[1] * v[3]) * s + a[2] * d,
		v[3] * c + (a[1] * v[2] - a[2] * v[1]) * s + a[3] * d,
	}
end

T.describe("Tomb scarab", function()
	T.it("is not in the game yet", function()
		T.expect(Monsters.get("tombScarab") == nil).toBe(true)
	end)

	T.it("maps every bone of the model once: six legs in two tripods, each ending at its foot", function()
		local skel = scarab().skel
		local rig = skel.rig
		local used: { [string]: number } = { [rig.body] = 1 }
		local chains: { { string } } = { rig.abdomen or {} }
		for _, leg in rig.legs do
			table.insert(chains, leg.bones)
		end
		for _, chain in rig.fangs or {} do
			table.insert(chains, chain.bones)
		end
		for _, chain in rig.arms or {} do
			table.insert(chains, chain.bones)
		end
		for _, names in chains do
			for _, name in names do
				used[name] = (used[name] or 0) + 1
			end
		end
		T.expect(#dump.names <= 30).toBe(true)
		local tails: { [string]: { number } } = {}
		for _, b in raw.bones do
			T.expect({ b.name, used[b.name] }).toEqual({ b.name, 1 })
			tails[b.name] = b.tail
		end
		T.expect(#skel.legs).toBe(6)
		local tripod = {}
		for _, leg in skel.legs do
			if leg.group == 0 then
				table.insert(tripod, leg.name)
			end
			local tip = tails[leg.bones[leg.n]]
			local off = math.abs(tip[1] - leg.foot[1]) + math.abs(tip[2] - leg.foot[2]) + math.abs(tip[3] - leg.foot[3])
			if off > 0.01 then
				error(`{leg.name}: its foot is found {off} from the claw's tip`)
			end
		end
		table.sort(tripod)
		T.expect(tripod).toEqual({ "L1", "L3", "R2" })
		T.expect(OctoRigs.find("shoreCrab", function(name: string): boolean
			return dump.bones[name] ~= nil
		end) == nil).toBe(true)
	end)

	T.it("opens the covers up and out and the mandibles apart, alike on both sides", function()
		local skel = scarab().skel
		local covers = assert(skel.abdomen, "the covers")
		local up: { number } = {}
		for i, name in covers.bones do
			local side = if name == "CoverL" then -1 else 1
			local v = turned(covers.axis[i], math.rad(25) * covers.share[i], { side * 0.5, 0, 2.2 })
			up[i] = v[2]
			if v[2] < 0.5 or v[1] * side < 0.6 then
				error(`{name}: opened, its end goes to {v[1]}, {v[2]}, {v[3]}`)
			end
		end
		T.expect(math.abs(up[1] - up[2]) < 1e-6).toBe(true)
		for _, jaw in skel.fangs do
			local v = turned(jaw.axis[1], math.rad(20) * jaw.share[1], { 0, 0, -1 })
			T.expect(v[1] * jaw.side > 0.3).toBe(true)
		end
	end)

	T.it(
		"trudges and charges on planted feet, a tripod or more of them down at a walk, two at the least when it hurries",
		function()
			for _, case in
				{ { "walk", 3.6, 0 }, { "trot", 6.3, 0 }, { "run", 9, 0 }, { "walk", 3.6, 1 }, { "run", 9, 1 } } :: { { any } }
			do
				local sim = scarab()
				local last: { [number]: { number } } = {}
				local few, slide, miss, lifts, least = 0, 0, 0, 0, 6
				drive(sim, 300, { speed = case[2], gait = case[1], yawRate = case[3] }, function(k)
					local down = 0
					for i, f in sim.octo.feet do
						local wx, wz = OctoSim.world(sim, f.px, f.pz)
						local was = last[i]
						if f.down then
							down += 1
							if was and was[3] == 1 then
								slide = math.max(slide, math.abs(wx - was[1]) + math.abs(wz - was[2]))
							end
							if k > 30 then
								local x, y, z = OctoSim.foot(sim, i)
								miss = math.max(miss, math.sqrt((x - f.px) ^ 2 + (y - f.py) ^ 2 + (z - f.pz) ^ 2))
							end
						elseif was and was[3] == 1 then
							lifts += 1
						end
						last[i] = { wx, wz, if f.down then 1 else 0 }
					end
					if k > 60 then
						least = math.min(least, down)
						few += if down < 3 then 1 else 0
					end
				end)
				if
					slide > 1e-6
					or miss > 0.08
					or least < 2
					or few > (if case[1] == "walk" then 10 else 90)
					or lifts < 15
				then
					error(
						`{case[1]} turning {case[3]}: slide {slide}, miss {miss}, {least} down at the least, under three {few} frames, lifts {lifts}`
					)
				end
			end
		end
	)

	T.it("heaves the horn up from below and shuts the mandibles exactly on the hit", function()
		for _, name in { "horn", "jaws" } do
			local action = STYLE.actions[name]
			local _, hit = RigidMotion.times(action, W)
			T.expect(math.abs(hit - W) < 1e-9).toBe(true)
			local sim = scarab()
			drive(sim, 18, { combat = true, look = { 0, 0, -1 } })
			local restY, restZ = muzzle(sim)
			local start = sim.now
			local low, open = math.huge, 0
			local hitY, hitZ, shut = 0, 0, 1
			local run = { name = name, start = start, hit = W, reach = { 0, 0, -4.5 } }
			drive(sim, 70, { combat = true, look = { 0, 0, -1 }, action = run }, function()
				local t = sim.now - start
				local y, z = muzzle(sim)
				if t < W - 0.05 then
					low, open = math.min(low, y), math.max(open, sim.octo.fang)
				end
				if math.abs(t - W) <= DT / 2 + 1e-9 then
					hitY, hitZ, shut = y, z, sim.octo.fang
				end
			end)
			if restZ - hitZ < 0.3 then
				error(`{name}: the head reaches {restZ - hitZ} ahead on the hit`)
			end
			if name == "horn" and (low > restY - 0.12 or hitY < low + 0.8) then
				error(`the horn: at rest {restY}, gathered {low}, on the hit {hitY}`)
			end
			if name == "jaws" and (open < math.rad(35) or shut > math.rad(2)) then
				error(`the mandibles open {math.deg(open)} degrees, on the hit {math.deg(shut)}`)
			end
		end
	end)

	T.it("drops its shell on the hit of a slam and flings the covers open", function()
		for _, case in { { "slam", 1.4, 27 }, { "crush", 2.2, 34 } } :: { { any } } do
			local sim = scarab()
			drive(sim, 18, { combat = true })
			local start = sim.now
			local high, low, wide = -math.huge, math.huge, 0
			local run = { name = case[1], start = start, hit = case[2], reach = { 0, 0, -4.5 } }
			drive(sim, 200, { combat = true, action = run }, function()
				local t = sim.now - start
				local _, y = toGround(sim, 0, 0.62, -0.7) -- the breast's underside
				if t < case[2] then
					high = math.max(high, y)
				elseif t < case[2] + 0.05 then
					low = math.min(low, y)
				elseif t < case[2] + 0.4 then
					wide = math.max(wide, sim.octo.pump)
				end
			end)
			if high < 1.1 or low > 0.3 or low < -0.02 or wide < math.rad(case[3]) then
				error(`{case[1]}: the breast up at {high}, on the hit {low}, the covers {math.deg(wide)} degrees open`)
			end
		end
	end)

	T.it("stays finite and out of the ground in every action and lies low when dead", function()
		for name, action in STYLE.actions do
			local sim = scarab()
			local low = math.huge
			local hit = if action.hold then action.strike else W
			drive(sim, 200, { combat = true, fold = 1, action = { name = name, start = 0, hit = hit } }, function()
				for i, f in sim.octo.feet do
					for j = 1, #f.c do
						if f.c[j] ~= f.c[j] or math.abs(f.c[j]) > 20 then
							error(`{name}: not finite`)
						end
					end
					if name ~= "spawn" and name ~= "summon" then -- (they climb out of the ground)
						local _, y = OctoSim.foot(sim, i)
						low = math.min(low, y)
					end
				end
			end)
			if low < (if action.hold then -0.2 else -0.05) then
				error(`{name}: a foot {low} under the ground`)
			end
			if action.hold then
				-- the shell's crown (rest 2.88) and its belly (0.62): one of them on the ground
				local _, crown = toGround(sim, 0, 2.88, 0.8)
				local _, belly = toGround(sim, 0, 0.62, 0.8)
				if math.abs(math.min(crown, belly)) > 0.25 then
					error(`{name}: the crown lies at {crown}, the belly at {belly}`)
				end
			end
		end
	end)
end)
