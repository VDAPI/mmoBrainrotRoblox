--!strict
-- 2026-12-13 (owner: "wejścia do bossa bardziej wow"): the boss gates' themes (Data/BossGates) and the curves of their
-- show (Logic/GateDread): every dungeon boss has a themed gate with valid colours, materials, textures and sounds, no
-- glow reads as blood, the dread grows smoothly towards the door, the arrival scene's plan and camera behave, and the
-- server builds and the client plays them.

local fs = require("@lune/fs")

local BossGates = require("../src/shared/Data/BossGates")
local Bosses = require("../src/shared/Data/Bosses")
local GateDread = require("../src/shared/Logic/GateDread")
local Portals = require("../src/shared/Data/Portals")
local Test = require("./Test")
local VfxTextures = require("../src/shared/Data/VfxTextures")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

local MATERIALS = {
	Slate = true,
	Wood = true,
	CorrodedMetal = true,
	Marble = true,
	DiamondPlate = true,
	Basalt = true,
	Ice = true,
	Metal = true,
	Fabric = true,
	SmoothPlastic = true,
}

local function rgb(hex: string): (number, number, number)
	local r, g, b = string.match(hex, "^#(%x%x)(%x%x)(%x%x)$")
	assert(r and g and b, `not a colour: {hex}`)
	return tonumber(r, 16) :: number / 255, tonumber(g, 16) :: number / 255, tonumber(b, 16) :: number / 255
end

-- docs: a dark, saturated red glow reads as blood (memory vaelthorn-vfx-fakty, sgvfx.spec)
local function bloody(hex: string): boolean
	local r, g, b = rgb(hex)
	return r > 1.6 * g and r > 1.6 * b and math.max(r, g, b) < 0.8
end

local function read(path: string): string
	return fs.readFile(path)
end

describe("Data/BossGates", function()
	it("dresses the gate of every dungeon boss in its own theme", function()
		local themes = {}
		for _, boss in Bosses.list do
			local gate = BossGates.get(boss.region)
			assert(gate, `{boss.id}: no gate for {boss.region}`)
			expect(gate.boss).toBe(boss.id)
			expect(BossGates.ofBoss(boss.id)).toBe(gate)
			expect(themes[gate.theme]).toBe(nil)
			themes[gate.theme] = true
			-- every gate of Data/Portals of kind dungeon has its theme
			expect(Portals.get(`dungeon_{boss.region}`) ~= nil).toBe(true)
		end
	end)

	it("uses valid colours, materials, textures and sounds, and no glow reads as blood", function()
		for region, gate in BossGates.byRegion do
			for _, look in { gate.stone, gate.trim, gate.metal } do
				rgb(look.color)
				if not MATERIALS[look.material] then
					error(`{region}: unknown material {look.material}`)
				end
			end
			for _, hex in
				{ gate.veil.color, gate.core.color, gate.swirl, gate.sparkle, gate.rune, gate.light, gate.fire }
			do
				rgb(hex)
			end
			for _, hex in
				{ gate.veil.color, gate.core.color, gate.swirl, gate.sparkle, gate.rune, gate.light, gate.fire }
			do
				if bloody(hex) then
					error(`{region}: {hex} reads as blood`)
				end
			end
			expect(#gate.emitters >= 3).toBe(true)
			local pulled = false
			for _, e in gate.emitters do
				expect(VfxTextures.get(e.key) ~= nil).toBe(true)
				expect(VfxTextures.get(e.key).kind).toBe("particle")
				rgb(e.color)
				if e.color2 then
					rgb(e.color2)
				end
				if (e.emission or 1) > 0.5 and bloody(e.color) then
					error(`{region}: emitter {e.key} {e.color} reads as blood`)
				end
				expect(e.rate[1] <= e.rate[2]).toBe(true)
				expect(e.life[1] <= e.life[2] and e.speed[1] <= e.speed[2]).toBe(true)
				expect(#e.area == 3 and #e.at == 3).toBe(true)
				-- nothing spawns in the door's own field (the "in" motes start before it)
				expect(e.at[3] - e.area[3] / 2 < -Portals.GATE.door.d).toBe(true)
				pulled = pulled or e.dir == "in"
			end
			expect(pulled).toBe(true)
			expect(#gate.loops >= 1).toBe(true)
			for _, s in gate.loops do
				expect(string.match(s.id, "^rbxassetid://%d+$") ~= nil).toBe(true)
				expect(s.volume > 0 and s.volume <= 1).toBe(true)
			end
			expect(pl[gate.tagKey] ~= nil and en[gate.tagKey] ~= nil).toBe(true)
			local palette = assert(BossGates.palette(region))
			expect(palette.core.color).toBe(gate.core.color)
		end
		for _, key in { "magicCircle", "ring", "glow", "fire", "spark" } do
			expect(VfxTextures.get(key) ~= nil).toBe(true)
		end
		-- lochy R01 (P8): no lime runes on the goblins' gate; the fallback gate colour is no crimson (P10)
		expect(BossGates.get("meadows").rune ~= "#9BE04A").toBe(true)
		expect(bloody(Portals.LOOK.gate.veil.color)).toBe(false)
		expect(string.match(BossGates.DRONE.id, "^rbxassetid://%d+$") ~= nil).toBe(true)
		expect(string.match(BossGates.HEARTBEAT.id, "^rbxassetid://%d+$") ~= nil).toBe(true)
	end)

	it("keeps the obelisks clear of the horns and the rune circle in front of the door", function()
		local G, O, C = Portals.GATE, BossGates.GATE.obelisk, BossGates.GATE.circle
		expect(O.x - O.base / 2 > G.hornX + G.horn / 2 + 0.5).toBe(true)
		expect(C.z + C.radius < G.sill.z - G.sill.d / 2 + 0.5).toBe(true)
		expect(BossGates.GATE.reveal.within < BossGates.GATE.dread.far).toBe(true)
		expect(BossGates.GATE.dread.near < BossGates.GATE.dread.far).toBe(true)
	end)
end)

describe("Logic/GateDread", function()
	it("grows the dread smoothly from nothing far away to all of it at the door", function()
		local near, far = 9, 70
		expect(GateDread.level(far, near, far)).toBe(0)
		expect(GateDread.level(200, near, far)).toBe(0)
		expect(GateDread.level(near, near, far)).toBe(1)
		expect(GateDread.level(0, near, far)).toBe(1)
		local last = -1
		for d = far, near, -1 do
			local v = GateDread.level(d, near, far)
			expect(v >= last).toBe(true)
			last = v
		end
		expect(GateDread.mix(2, 4, 0.5)).toBe(3)
		expect(GateDread.mix(2, 4, 3)).toBe(4)
		for t = 0, 5, 0.25 do
			local p = GateDread.pulse(t, 2, 0.5)
			expect(p >= 0 and p <= 1).toBe(true)
		end
	end)

	it("roars sooner when the dread is high", function()
		local every = { 16, 32 }
		expect(GateDread.nextRoar(every, 0, 0)).toBe(16)
		expect(GateDread.nextRoar(every, 0, 1)).toBe(32)
		expect(GateDread.nextRoar(every, 1, 0.5) < GateDread.nextRoar(every, 0, 0.5)).toBe(true)
	end)

	it("plans the arrival scene by the time left and flies the camera from far to near", function()
		expect(GateDread.plan(4.5, 1.6, true)).toBe("full")
		expect(GateDread.plan(4.5, 1.6, false)).toBe("short")
		expect(GateDread.plan(1, 1.6, true)).toBe("short")
		expect(GateDread.plan(0.1, 1.6, true)).toBe("late")
		local C = BossGates.INTRO.camera
		local a = GateDread.shot(0, C.from, C.to, C.turn)
		local b = GateDread.shot(1, C.from, C.to, C.turn)
		expect(a.height).toBe(C.from[1])
		expect(a.distance).toBe(C.from[2])
		expect(a.turn).toBe(0)
		expect(b.height).toBe(C.to[1])
		expect(math.abs(b.turn - C.turn) < 1e-9).toBe(true)
		-- the arena keeps nothing collidable closer than 50 studs: the camera stays inside its radius 74
		expect(C.from[2] < 74 and C.to[2] < 50).toBe(true)
		expect(GateDread.ease(0)).toBe(0)
		expect(GateDread.ease(1)).toBe(1)
	end)

	it("knows today's attempts: ready, quiet after a win, asleep with none left (lochy R01)", function()
		expect(GateDread.mood(0, 0, 3)).toBe("ready")
		expect(GateDread.mood(1, 0, 3)).toBe("ready")
		expect(GateDread.mood(1, 1, 3)).toBe("beaten")
		expect(GateDread.mood(3, 1, 3)).toBe("spent")
		expect(GateDread.mood(3, 0, 3)).toBe("spent")
		local key, args = GateDread.plate("ready", 1, 0, 3, 20, true)
		expect(key).toBe("bossGate.plate.ready")
		expect(args.n).toBe(1)
		expect(args.limit).toBe(3)
		expect(args.level).toBe(20)
		expect((GateDread.plate("ready", 0, 0, 3, 20, false))).toBe("bossGate.plate.level")
		expect((GateDread.plate("beaten", 1, 1, 3, 20, true))).toBe("bossGate.plate.beaten")
		expect((GateDread.plate("spent", 3, 1, 3, 20, true))).toBe("bossGate.plate.spentBeaten")
		expect((GateDread.plate("spent", 3, 0, 3, 20, true))).toBe("bossGate.plate.spent")
		for _, k in
			{
				"bossGate.plate.ready",
				"bossGate.plate.level",
				"bossGate.plate.beaten",
				"bossGate.plate.spentBeaten",
				"bossGate.plate.spent",
				"bossIntro.skip",
				"bossIntro.skipButton",
			}
		do
			expect(`{k} {pl[k] ~= nil and en[k] ~= nil}`).toBe(`{k} true`)
			for _, arg in { "{n}", "{limit}" } do
				if string.find(k, "plate", 1, true) then
					expect(`{k} {string.find(pl[k], arg, 1, true) ~= nil}`).toBe(`{k} true`)
					expect(`{k} {string.find(en[k], arg, 1, true) ~= nil}`).toBe(`{k} true`)
				end
			end
		end
		-- the shared wording (WSPOLNE 3): never "once a day"
		for _, lang in { pl, en } do
			for k, v in lang do
				if string.sub(k, 1, 15) == "bossGate.plate." then
					expect(string.find(string.lower(v), "raz dziennie", 1, true)).toBe(nil)
				end
			end
		end
	end)

	it("keeps the arrival off the fight: flight, bars and big card only the first time (lochy R01)", function()
		local first, later = GateDread.arrival(true), GateDread.arrival(false)
		expect(first.flight and first.bars and first.big).toBe(true)
		expect(later.flight or later.bars or later.big).toBe(false)
		local I = BossGates.INTRO
		-- the boss's first attack comes 4 s after it rises: every card is gone a second before
		expect(I.small.seconds + 1 <= 4).toBe(true)
		expect(I.title + 1 <= 4).toBe(true)
		-- the small card sits under the boss's bar (the top 12 %) and above the middle
		expect(I.small.y > 0.12 and I.small.y < 0.35).toBe(true)
		-- the gate is calmer: rare roars, the heartbeat only at the door, the sleeping gate dimmer
		local G = BossGates.GATE
		expect(G.roar.every[1] >= 30).toBe(true)
		expect(G.sound.heartbeatWithin <= 5).toBe(true)
		expect(G.sleep.light < 1 and G.sleep.beatenDread < 1).toBe(true)
	end)

	it("splits a boss's full name into the name and the epithet", function()
		local name, epithet = GateDread.splitName("Grimrok, Wódz Goblinów")
		expect(name).toBe("Grimrok")
		expect(epithet).toBe("Wódz Goblinów")
		local only, none = GateDread.splitName("Hrimvald")
		expect(only).toBe("Hrimvald")
		expect(none).toBe(nil)
		for _, boss in Bosses.list do
			local n, e = GateDread.splitName(pl[boss.nameKey])
			expect(#n > 0 and e ~= nil).toBe(true)
			local n2, e2 = GateDread.splitName(en[boss.nameKey])
			expect(#n2 > 0 and e2 ~= nil).toBe(true)
		end
	end)
end)

describe("Boss chambers' light (lochy R01, cool dusk)", function()
	it("gives every chamber a cool base and no rusty fog", function()
		local Maps = require("../src/shared/Data/Maps")
		for _, boss in Bosses.list do
			local map = Maps.byId[`dungeon_{boss.region}`]
			if map then
				local l = map.lighting
				local r, _, b = rgb(l.ambient)
				expect(`{boss.region} ambient {b >= r}`).toBe(`{boss.region} ambient true`)
				local fr, fg, fb = rgb(l.fogColor)
				expect(`{boss.region} fog {fr <= 1.25 * math.max(fg, fb)}`).toBe(`{boss.region} fog true`)
				expect(`{boss.region} {bloody(l.atmosphere.color)}`).toBe(`{boss.region} false`)
			end
		end
	end)
end)

describe("Boss gates in the code", function()
	it("builds the themed gate on the server and plays it on the client", function()
		local prefabs = read("src/server/World/Prefabs.luau")
		for _, needle in
			{ "BossGates.get(region)", "gateObelisk(", "gateCrest(", '"GateFire"', 'SetAttribute("GateTheme"' }
		do
			if not string.find(prefabs, needle, 1, true) then
				error(`Prefabs.luau: missing {needle}`)
			end
		end
		local service = read("src/server/Services/DungeonService.luau")
		expect(string.find(service, 'Net.Fire(member, "BossIntro"', 1, true) ~= nil).toBe(true)
		-- lochy R01: the server tells the client whether it is the character's first fight with the boss
		expect(string.find(service, 'Net.Fire(member, "BossIntro", region, centre, spawnAt, first)', 1, true) ~= nil).toBe(
			true
		)
		expect(string.find(service, '{ "character", "bossSeen", def.id }', 1, true) ~= nil).toBe(true)
		local intro = read("src/client/Controllers/BossIntroController.luau")
		expect(string.find(intro, 'Net.On("BossIntro"', 1, true) ~= nil).toBe(true)
		-- moving the character never skips the scene (P9)
		expect(string.find(intro, "Enum.UserInputType.Keyboard", 1, true)).toBe(nil)
		expect(string.find(intro, "Enum.KeyCode.Space", 1, true) ~= nil).toBe(true)
		expect(string.find(intro, "CameraController.Release(LEASE)", 1, true) ~= nil).toBe(true)
		local gate = read("src/client/Controllers/BossGateController.luau")
		expect(string.find(gate, '"DungeonEntrance"', 1, true) ~= nil).toBe(true)
		expect(string.find(gate, 'SetAttribute("OwnRate", true)', 1, true) ~= nil).toBe(true)
	end)
end)
