--!nonstrict
-- The bosses' own effects (client/Vfx/BossFx, bossy.efekty): every piece Data/BossMotions names exists and is used, and
-- each one runs here for real (tools/vfx/bossfx/stage: the game's modules on Lune's instances and a virtual clock):
-- no errors, within BossFx.LIMITS on high and low quality, nothing left MAX_AFTER seconds after the blow, a break or a
-- blow that never came, and nothing over the telegraph or the safe centre before a blow that can be dodged.

local roblox = require("@lune/roblox")

local BossMotions = require("../src/shared/Data/BossMotions")
local BossTuning = require("../src/shared/Data/BossTuning")
local Bosses = require("../src/shared/Data/Bosses")
local Stage = require("../tools/vfx/bossfx/stage")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect
local V, C = roblox.Vector3, roblox.CFrame

local function attack(boss: string, id: string): any
	for _, a in (Bosses.get(boss) :: any).attacks do
		if a.id == id then
			return a
		end
	end
	error(id)
end

local function ring(boss: string, id: string): any
	local a = attack(boss, id)
	return { r = a.radius, ir = a.inner, windup = a.windup, rim = true }
end
local function channel(boss: string, id: string): any
	return { r = attack(boss, id).radius, windup = attack(boss, id).windup }
end

-- (the flight's numbers live in BossScripts/vaelgrath)
local EVENTS: { [string]: any } = {
	deathRing = ring("morvane", "deathRing"),
	inferno = ring("azgor", "inferno"),
	glacialRing = ring("vaelgrath", "glacialRing"),
	requiem = channel("morvane", "requiem"),
	absoluteZero = channel("vaelgrath", "absoluteZero"),
	endlessWinter = channel("hrimvald", "endlessWinter"),
	landing = { r = 14, windup = 2.5, rim = true },
	flightPass = { l = 80, w = 12, windup = 2.2 },
}
local function eventOf(name: string): any
	return EVENTS[name] or { r = BossTuning.arenaRadius.dungeon, windup = 0 }
end

local COUNTS = { "parts", "emitters", "surfaces", "lights", "particles" }

-- Plays `name` to `ending` ("blow", "break" at 60% of the wind, "lost": neither comes). Returns the peaks, what is left
-- at the end, and the stage; `watch` sees every frame before the ending.
local function play(name: string, quality: string, ending: string, watch: ((s: any) -> ())?): (any, any, any)
	local event = eventOf(name)
	local boss = Stage.figure("boss", V.zero, 8)
	local fighters = {}
	for i = 1, 5 do
		table.insert(fighters, { Character = Stage.figure("player", V.new(6 * i, 0, 12 - 4 * i), 3) })
	end
	local s = Stage.new({ quality = quality, fighters = fighters, seed = 11 })
	local Fx = s.load("client/Vfx/BossFx")
	local payload = { cf = C.new(0, 0, 0), r = event.r, ir = event.ir, l = event.l, w = event.w }
	if event.windup > 0 then
		Fx.wind(name, "k", Fx.ctx(payload, event.windup, boss, false))
	end
	local at = if ending == "blow"
		then event.windup
		elseif ending == "break" then event.windup * 0.6
		else event.windup + 0.7
	local peak: { [string]: number } = {}
	local fired = false
	local steps = math.ceil((at + Fx.MAX_AFTER) / Stage.DT)
	for _ = 1, steps do
		if not fired and s.now >= at then
			fired = true
			if ending == "blow" then
				Fx.blow(name, "k", Fx.ctx(payload, 0, boss, false))
			elseif ending == "break" then
				Fx.cancel("k")
			end
		end
		s.step()
		if watch and not fired then
			watch(s)
		end
		local live = s.live()
		for _, k in COUNTS do
			peak[k] = math.max(peak[k] or 0, live[k])
		end
	end
	return peak, s.live(), s
end

local function used(): { [string]: string }
	local names = {}
	for boss, motion in BossMotions.byBoss :: any do
		for id in motion.attacks or {} do
			local fx = BossMotions.fx(boss, id)
			if fx then
				names[fx] = boss .. "." .. id
			end
		end
		for id, e in motion.events or {} do
			names[e.fx] = boss .. "." .. id
		end
	end
	return names
end

local names = {}
do
	local s = Stage.new({})
	for name in s.load("client/Vfx/BossFx").pieces do
		table.insert(names, name)
	end
	table.sort(names)
end

describe("BossFx", function()
	it("BossMotions names every piece and no other", function()
		local wanted = used()
		for name, by in wanted do
			if not table.find(names, name) then
				error(`{by}: no piece "{name}"`)
			end
		end
		for _, name in names do
			if not wanted[name] then
				error(`{name}: no attack uses it`)
			end
		end
		expect(#names).toBe(12)
	end)

	for _, name in names do
		it(`{name}: budget, no errors, nothing left`, function()
			local s0 = Stage.new({})
			local limits = s0.load("client/Vfx/BossFx").LIMITS
			for _, quality in { "high", "low" } do
				for _, ending in if eventOf(name).windup > 0 then { "blow", "break", "lost" } else { "blow" } do
					local peak, left, s = play(name, quality, ending)
					local where = `{name} {quality} {ending}`
					if s.errors[1] then
						error(`{where}: {s.errors[1]}`)
					end
					for _, k in COUNTS do
						if peak[k] > limits[quality][k] then
							error(`{where}: {peak[k]} {k}, the limit is {limits[quality][k]}`)
						end
						if left[k] > 0 then
							error(`{where}: {left[k]} {k} left`)
						end
					end
					if ending == "blow" and peak.particles == 0 then
						error(`{where}: nothing to see`)
					end
				end
			end
		end)
	end

	-- Before the blow only the rim of the area is dressed: solid pieces stand within 2.5 studs of a radius, and nothing
	-- higher than a stud stands inside between them (melt seams lie on the floor).
	for name, event in EVENTS do
		if event.rim then
			it(`{name}: the telegraph and the safe centre stay clear until the blow`, function()
				play(name, "high", "blow", function(s)
					local seen = s.see()
					for _, p in seen.parts do
						local x, y, z = p.cf[1], p.cf[2], p.cf[3]
						local d = math.sqrt(x * x + z * z)
						local onRim = math.abs(d - event.r) < 2.5 or (event.ir and math.abs(d - event.ir) < 1)
						local flat = p.size[2] <= 0.15 and y < 0.6 and (not event.ir or d > event.ir)
						if not (onRim or flat or p.alpha < 0.02) then
							error(`a part {math.round(d * 10) / 10} studs from the centre`)
						end
					end
				end)
			end)
		end
	end
end)
