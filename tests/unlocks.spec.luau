--!strict
-- start-R02 (audit "start_systemy" P1/P4/P7, "start_wow" P5, "start_godzina" P6; owner 2026-12-15): the full unlock
-- list (Logic/Unlocks), its "next reward" line and the account's one-time maps (Logic/FirstTime).
local T = require("./Test")
local Arena = require("../src/shared/Data/Arena")
local Config = require("../src/shared/Config")
local FirstTime = require("../src/shared/Logic/FirstTime")
local Progression = require("../src/shared/Data/Progression")
local Unlocks = require("../src/shared/Logic/Unlocks")
local en = require("../src/shared/Data/Localization/en") :: any
local pl = require("../src/shared/Data/Localization/pl") :: any

local describe, it, expect = T.describe, T.it, T.expect

describe("Unlocks: the full list", function()
	it("holds every system the audit names, at the system's own level", function()
		local want: { [string]: number } = {
			paths = 10, -- 2026-12-28: the trees' chooseLevel, not the first point of level 2
			mail = Config.PlayerMail.minLevel,
			guild = Config.Onboarding.hud.guild,
			guildFound = 20,
			mounts = Config.Mount.minLevel,
			arena = Arena.MIN_LEVEL,
			refund = Progression.freeRespecLevel - 1,
			worldboss = 70,
		}
		for id, level in want do
			local e = Unlocks.get(id)
			expect({ id, e ~= nil and e.level }).toEqual({ id, level })
		end
		expect((Unlocks.get("dungeon") :: Unlocks.Entry).level > 0).toBe(true)
		expect((Unlocks.get("fishing") :: Unlocks.Entry).item).toBe("fishing_rod")
		expect((Unlocks.get("refund") :: Unlocks.Entry).warn).toBe(true)
	end)

	it("is sorted by level and every entry has its texts in both languages (≤ 40 chars on the card)", function()
		local last = -1
		for _, e in Unlocks.LIST do
			expect(e.level >= last).toBe(true)
			last = e.level
			for _, lang in { pl, en } do
				expect({ e.textKey, type(lang[e.textKey]) }).toEqual({ e.textKey, "string" })
				expect({ e.nameKey, type(lang[e.nameKey]) }).toEqual({ e.nameKey, "string" })
				local shown = string.gsub(lang[e.textKey], "{%a+}", "20")
				expect({ e.textKey, (utf8.len(shown) :: number) <= 40 }).toEqual({ e.textKey, true })
			end
		end
	end)

	it("the touch texts of the ⋯ menu say ≡ → ⋯ (audit P7)", function()
		for _, id in { "mounts", "arena" } do
			expect(string.find(pl[`unlock.{id}.touch`], "≡", 1, true) ~= nil).toBe(true)
			expect(string.find(en[`unlock.{id}.touch`], "≡", 1, true) ~= nil).toBe(true)
		end
	end)

	it("the dungeon card is honest: it recommends a higher level and a party", function()
		expect(Unlocks.dungeonAdvice() > (Unlocks.get("dungeon") :: Unlocks.Entry).level).toBe(true)
		expect(string.find(pl["unlock.dungeon"], "{advice}", 1, true) ~= nil).toBe(true)
	end)

	it("crossed() returns the entries between two levels, never fishing", function()
		local ids: { string } = {}
		for _, e in Unlocks.crossed(1, 10) do
			table.insert(ids, e.id)
		end
		expect(table.find(ids, "paths") ~= nil).toBe(true)
		expect(table.find(ids, "mail") ~= nil).toBe(true)
		expect(table.find(ids, "fishing")).toBeNil()
		expect(#Unlocks.crossed(5, 5)).toBe(0)
	end)

	it("the next reward is the nearest level with an unlock or a gift, warnings left out", function()
		local n = assert(Unlocks.nextReward(1, { 50 }))
		expect(n.level).toBe(assert(Unlocks.nextReward(1, {})).level)
		expect(n.gift).toBe(false)
		local g = assert(Unlocks.nextReward(1, { 2, 4 }))
		expect(g.level).toBe(2)
		expect(g.gift).toBe(true)
		g = assert(Unlocks.nextReward(2, { 4 }))
		expect(g.level).toBe(4)
		expect(g.gift).toBe(true)
		local w = assert(Unlocks.nextReward(18, {}))
		expect(w.level).toBe(20)
		expect(table.find(w.ids, "refund")).toBeNil()
		expect(Unlocks.nextReward(1000, {})).toBeNil()
	end)
end)

describe("FirstTime: the account's one-time maps", function()
	it("accepts known keys only, true values only", function()
		expect(FirstTime.validSeen({ ["win.map"] = true, loginAuto = true })).toBe(true)
		expect(FirstTime.validSeen({ ["win.nothing"] = true })).toBe(false)
		expect(FirstTime.validSeen({ ["win.map"] = false })).toBe(false)
		expect(FirstTime.validSeen("x")).toBe(false)
		expect(FirstTime.validFresh({ mail = true, guild = true })).toBe(true)
		expect(FirstTime.validFresh({ skills = true })).toBe(false)
	end)

	it("every window hint has its sentence in both languages", function()
		for _, id in FirstTime.WINDOWS do
			local key = `hint.{FirstTime.hintKey(id)}`
			expect({ key, type(pl[key]), type(en[key]) }).toEqual({ key, "string", "string" })
		end
	end)

	it("with() and same() leave the old map alone", function()
		local a = { ["win.map"] = true }
		local b = FirstTime.with(a, "loginAuto", true)
		expect(a.loginAuto).toBeNil()
		expect(b.loginAuto).toBe(true)
		expect(FirstTime.same(a, b)).toBe(false)
		expect(FirstTime.same(FirstTime.with(b, "loginAuto", false), a)).toBe(true)
	end)
end)

return nil
