--!strict
-- AUD-postac2 (audyt R01 postac-okno P6, P7; owner 2026-12-15): the profile's "Compare with me" (Logic/ProfileCompare)
-- and how far a locked title is (Logic/Titles.progressOf).
local CharacterPower = require("../src/shared/Logic/CharacterPower")
local Config = require("../src/shared/Config")
local DevPreset = require("../src/shared/Logic/DevPreset")
local ItemBest = require("../src/shared/Logic/ItemBest")
local Rarities = require("../src/shared/Data/Rarities")
local ProfileCompare = require("../src/shared/Logic/ProfileCompare")
local Side = require("../src/shared/Data/Quests/Side")
local TitleData = require("../src/shared/Data/Titles")
local Titles = require("../src/shared/Logic/Titles")
local T = require("./Test")

local function title(id: string): any
	return TitleData.get(id) :: any
end

T.describe("Profile compare (P6)", function()
	T.it("arrows only past the tolerance", function()
		T.expect(ProfileCompare.arrow(100, 100)).toBeNil()
		T.expect(ProfileCompare.arrow(104, 100, 0.05)).toBeNil()
		T.expect(ProfileCompare.arrow(120, 100, 0.05)).toBe("up")
		T.expect(ProfileCompare.arrow(80, 100, 0.05)).toBe("down")
		T.expect(ProfileCompare.arrow(0, 0)).toBeNil()
		T.expect(ProfileCompare.arrow(5, 0)).toBe("up")
		T.expect(Config.Profile.compareTolerance > 0).toBe(true)
	end)

	T.it("carries the class's attack and makes three tiles", function()
		local values = { physAtk = 40, magAtk = 90, armor = 300, maxHp = 1200, critChance = 7 }
		local phys = ProfileCompare.vals(values, false)
		local magic = ProfileCompare.vals(values, true)
		T.expect(phys.atk).toBe(40)
		T.expect(magic.atk).toBe(90)
		T.expect(ProfileCompare.vals(nil, false).maxHp).toBe(0)
		local tiles = ProfileCompare.tiles(phys, 20)
		T.expect(#tiles).toBe(3)
		T.expect(tiles[1].id).toBe("damage")
		T.expect(tiles[2].id).toBe("armor")
		T.expect(tiles[2].value).toBe(CharacterPower.reduction("armor", 300, 20))
		T.expect(tiles[3].value).toBe(1200)
	end)

	T.it("an empty slot is below any item; items score for their own class", function()
		local piece = DevPreset.pick("Warrior", 40)[1]
		local best = ItemBest.roll(piece.id, 40, Rarities.MYTHIC, "b", "Warrior")
		local plain = ItemBest.roll(piece.id, 10, 1, "b", "Warrior")
		T.expect(ProfileCompare.slotArrow(nil, "Warrior", nil, "Mage")).toBeNil()
		T.expect(ProfileCompare.slotArrow(best, "Warrior", nil, "Mage")).toBe("up")
		T.expect(ProfileCompare.slotArrow(nil, "Warrior", best, "Mage")).toBe("down")
		T.expect(ProfileCompare.slotArrow(best, "Warrior", best, "Warrior")).toBeNil()
		T.expect(ProfileCompare.slotArrow(best, "Warrior", plain, "Warrior")).toBe("up")
		T.expect(ProfileCompare.slotArrow(plain, "Warrior", best, "Warrior")).toBe("down")
		-- a broken item never throws
		T.expect(ProfileCompare.slotArrow({ id = "bad" }, "Warrior", { id = "bad" }, "Warrior")).toBeNil()
	end)

	T.it("a saved state reads as the time today, with the day otherwise", function()
		local at = 1765894800 -- 2025-12-16 14:20 UTC
		local today = ProfileCompare.stamp(at, at + 3600, true)
		T.expect(today.today).toBe(true)
		T.expect(today.time).toBe("14:20")
		local older = ProfileCompare.stamp(at, at + 2 * 86400, true)
		T.expect(older.today).toBe(false)
		T.expect(older.day).toBe("16.12")
	end)
end)

T.describe("Titles to earn (P7)", function()
	T.it("level, story and PvP titles count, capped at the goal", function()
		local char = { level = 34, quests = { mainDone = 2 }, pvp = { kills = 3, duelsWon = 50 } }
		local have, need = Titles.progressOf(char, title("veteran"))
		T.expect(have).toBe(34)
		T.expect(need).toBe(50)
		local won, goal = Titles.progressOf(char, title("duelist"))
		T.expect(won).toBe(goal)
		local kills = Titles.progressOf(char, title("bloodied"))
		T.expect(kills).toBe(3)
	end)

	T.it("nothing to count for a direction, a bought or a timed title", function()
		for _, def in TitleData.list do
			local kind = (def.req :: any).kind
			if kind == "mainPath" or kind == "cosmetic" or kind == "timed" or kind == "vip" then
				local have = Titles.progressOf({ level = 1 }, def)
				T.expect(have).toBeNil()
			end
		end
	end)

	T.it("a side region counts its arcs, a deed needs the achievement state", function()
		for _, def in TitleData.list do
			local req: any = def.req
			if req.kind == "sideRegion" then
				local have, need = Titles.progressOf({ level = 1 }, def)
				T.expect(have).toBe(0)
				T.expect(need).toBe(#Side.REGIONS[req.region])
			elseif req.kind == "achievement" then
				T.expect((Titles.progressOf({ level = 1 }, def))).toBeNil()
			end
		end
	end)
end)
