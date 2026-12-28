--!strict
-- Audit lochy R01 "telegrafy" (owner 2026-12-15, WSPOLNE §4): the rim says what to do (Logic/TelegraphCue), the boss
-- bar counts to the enrage (Logic/BossClock), the windups leave a phone a step out, the client fills by the server's
-- clock.

local BossCast = require("../src/shared/Logic/BossCast")
local BossClock = require("../src/shared/Logic/BossClock")
local Bosses = require("../src/shared/Data/Bosses")
local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local Contrast = require("../src/shared/Logic/Contrast")
local HazardPatterns = require("../src/shared/Data/HazardPatterns")
local MonsterAbilities = require("../src/shared/Data/MonsterAbilities")
local T = require("./Test")
local TelegraphCue = require("../src/shared/Logic/TelegraphCue")
local fs = require("@lune/fs")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local CUE = Config.Telegraph.cue

-- Hue of a hex colour in degrees.
local function hue(hex: string): number
	local r, g, b = Contrast.rgb(hex)
	r, g, b = r / 255, g / 255, b / 255
	local hi, lo = math.max(r, g, b), math.min(r, g, b)
	local d = hi - lo
	if d == 0 then
		return 0
	end
	local h
	if hi == r then
		h = ((g - b) / d) % 6
	elseif hi == g then
		h = (b - r) / d + 2
	else
		h = (r - g) / d + 4
	end
	return h * 60
end

local function gap(a: number, b: number): number
	local d = math.abs(a - b) % 360
	return math.min(d, 360 - d)
end

T.describe("Telegraph cues: the rim says what to do (audit lochy R01)", function()
	T.it("each kind of cast gets its command", function()
		T.expect(TelegraphCue.of({ mechanic = "split" })).toBe("together")
		T.expect(TelegraphCue.of({ mechanic = "mark" })).toBe("spread")
		T.expect(TelegraphCue.of({ mechanic = "channel" })).toBe("interrupt")
		T.expect(TelegraphCue.of({ mechanic = "avoid", lethal = true })).toBe("lethal")
		T.expect(TelegraphCue.of({ mechanic = "avoid", shape = "ring" })).toBe("inside")
		T.expect(TelegraphCue.of({ still = true, mechanic = "avoid" })).toBe("still")
		T.expect(TelegraphCue.of({ tank = true, shape = "cone" })).toBe("tank")
		T.expect(TelegraphCue.of({ mechanic = "avoid", shape = "circle" })).toBe("run")
		T.expect(TelegraphCue.of({})).toBe("run")
		local kinds, low = TelegraphCue.kindsOf(HazardPatterns.get("hv_stompRing") :: any)
		T.expect(TelegraphCue.of({ kinds = kinds, low = low })).toBe("jump")
		kinds, low = TelegraphCue.kindsOf(HazardPatterns.get("gr_fissure") :: any)
		T.expect(TelegraphCue.of({ kinds = kinds, low = low, big = true })).toBe("line")
	end)

	T.it("gold only for together, orange for the rest, stripes for a lethal blow; never dark red", function()
		T.expect(TelegraphCue.rim("together")).toBe(CUE.together)
		T.expect(TelegraphCue.rim("lethal")).toBeNil()
		for _, cue in { "run", "tank", "line", "inside", "jump", "still", "spread", "interrupt" } do
			T.expect({ cue, TelegraphCue.rim(cue :: any) }).toEqual({ cue, CUE.run })
		end
		-- gold, orange and the safe blue far apart on the colour wheel (the old gold and the fissure were 5° apart)
		T.expect(gap(hue(CUE.together), hue(CUE.run)) >= 20).toBe(true)
		T.expect(gap(hue(CUE.safe), hue(CUE.run)) >= 120).toBe(true)
		-- the safe blue is not the ice element's inside and not green (poison)
		T.expect(gap(hue(CUE.safe), hue("#7ACB3A")) >= 90).toBe(true)
		-- no dark red: every cue colour and the lethal inside are light
		for _, hex in { CUE.run, CUE.together, CUE.safe, CUE.stripes[1], Config.Telegraph.lethalArea } do
			T.expect({ hex, Contrast.luminance(hex) >= 0.3 }).toEqual({ hex, true })
		end
		T.expect(Config.Telegraph.mechanicColors.split).toBe(CUE.together)
		-- the stripes contrast hard; their rim gradient fits 20 keypoints
		T.expect(Contrast.contrast(CUE.stripes[1], CUE.stripes[2]) >= 10).toBe(true)
		-- every band shows, and a sequence takes them: at most 20 keypoints, from 0 to 1, in order
		for _, count in { CUE.stripeCount, CUE.dashCount, 40 } do
			local bands = TelegraphCue.bands(count)
			T.expect(#bands * 2 <= 20).toBe(true)
			T.expect(#bands == count * 2 or count == 40).toBe(true)
			T.expect({ bands[1].from, bands[#bands].to }).toEqual({ 0, 1 })
			for i, band in bands do
				T.expect(band.to > band.from and (i == 1 or band.from >= bands[i - 1].to)).toBe(true)
			end
		end
	end)

	T.it("one symbol per cue", function()
		for _, cue in { "run", "tank", "line", "inside", "jump", "still", "together", "spread", "interrupt", "lethal" } do
			local icon = TelegraphCue.icon(cue :: any)
			T.expect({ cue, type(icon) == "string" and #icon > 0 }).toEqual({ cue, true })
		end
	end)

	T.it("the banner says what to do (P5)", function()
		T.expect(BossCast.banner({ mechanic = "avoid", shape = "ring" })).toBe("boss.cast.inside")
		T.expect(BossCast.banner({ still = true, mechanic = "avoid" })).toBe("boss.cast.still")
		T.expect(BossCast.banner({ tank = true })).toBeNil()
		for id, pattern in HazardPatterns.byId do
			if not pattern.regular then
				local kinds, low = TelegraphCue.kindsOf(pattern :: any)
				local key = BossCast.banner({ big = pattern.big, kinds = kinds, low = low })
				if low then
					T.expect({ id, key }).toEqual({ id, "boss.cast.jump" })
				elseif pattern.big and (table.find(kinds, "wave") or table.find(kinds, "sweep")) then
					T.expect({ id, key }).toEqual({ id, "boss.cast.line" })
				elseif pattern.big and table.find(kinds, "lob") then
					T.expect({ id, key }).toEqual({ id, "boss.cast.avoid" })
				end
			end
		end
		for _, key in { "boss.cast.inside", "boss.cast.line", "boss.cast.jump", "boss.cast.still" } do
			T.expect({ key, pl[key] ~= nil and en[key] ~= nil }).toEqual({ key, true })
		end
		-- the standing-still circle has a name on the cast bar
		T.expect(pl["ability.stillQuake.name"] ~= nil and en["ability.stillQuake.name"] ~= nil).toBe(true)
	end)

	T.it("the tank's blows are known from the boss data", function()
		T.expect(TelegraphCue.isTank(Bosses.get("grimrok"), "sweep")).toBe(true)
		T.expect(TelegraphCue.isTank(Bosses.get("grimrok"), "nothing")).toBe(false)
		T.expect(TelegraphCue.isTank(nil, "sweep")).toBe(false)
	end)
end)

T.describe("Warnings a phone can answer (audit lochy R01 P3, P4)", function()
	T.it(
		"the Elite's charge, cleave and leap, the wing buffet and the stand-still circle warn at least 1.3 s",
		function()
			for _, id in { "charge", "cleave" } do
				T.expect({ id, (MonsterAbilities.get(id) :: any).windup >= 1.3 }).toEqual({ id, true })
			end
			T.expect((MonsterAbilities.get("leap") :: any).windup >= 1.4).toBe(true)
			T.expect(Bosses.STILL.windup >= 1.4).toBe(true)
			local vaelgrath = assert(Bosses.get("vaelgrath"))
			for _, attack in vaelgrath.attacks do
				if attack.id == "wingBuffet" then
					T.expect(attack.windup >= 1.4).toBe(true)
				end
			end
		end
	)

	T.it(
		"the server sends its clock with a telegraph and spares a step out; the client starts that much later",
		function()
			T.expect(Combat.areaGrace > 0 and Combat.areaGrace <= 0.15).toBe(true)
			T.expect(Config.Telegraph.pingMax <= 0.3).toBe(true)
			local server = fs.readFile("src/server/Services/CombatService.luau")
			T.expect(string.find(server, "t0 = Workspace:GetServerTimeNow()", 1, true) ~= nil).toBe(true)
			T.expect(string.find(server, "stepsOut(player, ability, area, position)", 1, true) ~= nil).toBe(true)
			local client = fs.readFile("src/client/Controllers/CombatFxController.luau")
			T.expect(string.find(client, "lag = lag,", 1, true) ~= nil).toBe(true)
			local ground = fs.readFile("src/client/Vfx/GroundTelegraph.luau")
			T.expect(string.find(ground, "start = Clock.now() - lag,", 1, true) ~= nil).toBe(true)
		end
	)
end)

T.describe("Boss bar clock and phase marks (audit lochy R01 P6)", function()
	T.it("counts to the enrage, then the fury, then the limit", function()
		local boss = { endsAt = 1000, enrageAt = 580, furyAt = 640, enraged = false }
		local kind, left = BossClock.next(boss, 450)
		T.expect(kind).toBe("enrage")
		T.expect(left).toBe(130)
		boss.enraged = true
		kind, left = BossClock.next(boss, 600)
		T.expect(kind).toBe("fury")
		T.expect(left).toBe(40)
		kind, left = BossClock.next(boss, 700)
		T.expect(kind).toBe("limit")
		T.expect(left).toBe(300)
		-- the world boss sends no enrage: the limit
		kind = BossClock.next({ endsAt = 1000 }, 10)
		T.expect(kind).toBe("limit")
		for _, key in { "boss.enrageIn", "boss.furyIn" } do
			T.expect({ key, pl[key] ~= nil and en[key] ~= nil }).toEqual({ key, true })
		end
	end)

	T.it("a mark at every phase threshold of every dungeon boss", function()
		for _, boss in Bosses.list do
			local marks = BossClock.marks(boss.phases)
			T.expect({ boss.id, #marks }).toEqual({ boss.id, #boss.phases })
		end
		T.expect(#BossClock.marks({ 0, 1, 0.5 })).toBe(1)
	end)
end)
