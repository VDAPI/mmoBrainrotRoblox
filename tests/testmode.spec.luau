--!strict
-- /testmode (Logic/TestMode, src/server/TestMode.luau): only in Studio, on until Play stops, and the profile that is
-- saved no longer moves with the game.

local fs = require("@lune/fs")

local AdminCommands = require("../src/shared/Data/AdminCommands")
local Luck = require("../src/shared/Logic/Luck")
local PartyBonus = require("../src/shared/Logic/PartyBonus")
local PartyLoot = require("../src/shared/Logic/PartyLoot")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")
local TestMode = require("../src/shared/Logic/TestMode")

local describe, it, expect = T.describe, T.it, T.expect

describe("The test mode", function()
	it("is refused in a published game", function()
		local mode = TestMode.new(function()
			return false
		end)
		local ran = 0
		mode.onEnabled(function()
			ran += 1
		end)
		local ok, err = mode.enable()
		expect(ok).toBe(false)
		expect(err).toBe("admin.testmode.studio")
		expect(mode.active()).toBe(false)
		expect(ran).toBe(0)
		expect(assert(AdminCommands.get("testmode")).studioOnly).toBe(true)
	end)

	it("goes on once in Studio and tells everyone, also those who ask later", function()
		local mode = TestMode.new(function()
			return true
		end)
		local ran = 0
		local function count()
			ran += 1
		end
		mode.onEnabled(count)
		expect(mode.active()).toBe(false)
		expect((mode.enable())).toBe(true)
		expect((mode.enable())).toBe(true)
		expect(mode.active()).toBe(true)
		expect(ran).toBe(1)
		mode.onEnabled(count)
		expect(ran).toBe(2)
	end)

	it("saves the profile as it was when the mode went on", function()
		local data = { characters = { ["1"] = { exp = 5, bossRuns = {} :: { [string]: number } } } }
		local profile = { Data = data }
		local live = TestMode.detach(profile)
		expect(live == data).toBe(true) -- the services keep the table they hold
		live.characters["1"].exp = 900
		live.characters["1"].bossRuns.grimrok = 1
		expect(profile.Data.characters["1"].exp).toBe(5)
		expect(profile.Data.characters["1"].bossRuns.grimrok).toBeNil()
	end)

	it("works a kill out with nobody credited", function()
		-- CombatService.onMonsterDied goes through these with empty lists; its rewards loop over the credited players
		PartyLoot.expShares(100, {}, 10)
		PartyLoot.goldShares(100, {}, 10, Rng.new(1))
		expect(PartyBonus.expMul({})).toBe(1)
		expect(Luck.monster({}) ~= nil).toBe(true)
	end)

	it("is asked everywhere a session leaves a trace", function()
		for path, needle in
			{
				["src/server/Services/DataService.luau"] = '== "Access" and not TestMode.active()',
				["src/server/Services/LevelService.luau"] = "TestMode.active()",
				["src/server/Services/CombatService.luau"] = "TestMode).active()",
				["src/server/Services/DungeonService.luau"] = "TestMode.active()",
				["src/server/Services/WorldBossService.luau"] = "TestMode.active()",
				["src/server/Services/MonetizationService.luau"] = "TestMode.active()",
				["src/server/Market/Index.luau"] = "TestMode.active()",
				["src/server/Analytics.luau"] = "TestMode.active()",
				["src/server/TestMode.luau"] = "RunService:IsStudio()",
			} :: { [string]: string }
		do
			if not string.find(fs.readFile(path), needle, 1, true) then
				error(`{path}: {needle}`)
			end
		end
	end)
end)
