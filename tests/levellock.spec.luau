--!strict
-- Owner 2026-10-20: out-levelled elites and bosses are locked; ordinary monsters and the world boss never.
local T = require("./Test")
local Config = require("../src/shared/Config")
local LevelLock = require("../src/shared/Logic/LevelLock")

T.describe("LevelLock", function()
	T.it("locks elites, Elite II and dungeon bosses from the gap on", function()
		for _, variant in { "elite", "elite2", "boss" } do
			local gap = LevelLock.gapOf(variant)
			T.expect({ variant, LevelLock.blocked(30 + gap - 1, 30, variant) }).toEqual({ variant, false })
			T.expect({ variant, LevelLock.blocked(30 + gap, 30, variant) }).toEqual({ variant, true })
		end
	end)

	T.it("never locks ordinary monsters nor the world boss", function()
		T.expect(LevelLock.blocked(100, 1, "normal")).toBe(false)
		T.expect(LevelLock.blocked(100, 1, "boss", true)).toBe(false)
		T.expect(LevelLock.blocked(100, 1, nil)).toBe(false)
	end)
end)

T.describe("S157 LevelLock on the monster (capLevel)", function()
	local gap = Config.LevelLock.gap

	T.it("the gap is 10 and the highest allowed level is one below it", function()
		T.expect(gap).toBe(10)
		T.expect(LevelLock.maxLevel(40)).toBe(40 + gap - 1)
	end)

	T.it("an Elite II locks only from 25 levels above (owner 2026-12-11), dungeon bosses keep 10", function()
		T.expect(LevelLock.gapOf("elite2")).toBe(25)
		T.expect(LevelLock.gapOf("elite")).toBe(gap)
		T.expect(LevelLock.blocked(54, 30, "elite2")).toBe(false)
		T.expect(LevelLock.blocked(55, 30, "elite2")).toBe(true)
		T.expect(LevelLock.capOf({ variant = "elite2" }, 30)).toBe(54)
		T.expect(LevelLock.capOf({ variant = "elite2", dungeonBoss = true }, 30)).toBe(30 + gap - 1)
		T.expect(LevelLock.capOf({ variant = "boss", dungeonBoss = true }, 30)).toBe(30 + gap - 1)
	end)

	T.it("covers Elites, Elites II, dungeon bosses and their helpers only", function()
		T.expect(LevelLock.applies({ variant = "elite" })).toBe(true)
		T.expect(LevelLock.applies({ variant = "elite2" })).toBe(true)
		T.expect(LevelLock.applies({ variant = "boss", dungeonBoss = true })).toBe(true)
		T.expect(LevelLock.applies({ variant = "normal", dungeonBoss = true })).toBe(true) -- a boss helper
		T.expect(LevelLock.applies({ variant = "normal" })).toBe(false)
		T.expect(LevelLock.applies({ variant = "boss" })).toBe(false) -- the world boss (no dungeon flag)
		T.expect(LevelLock.applies({ variant = "boss", worldBoss = true, dungeonBoss = true })).toBe(false)
		T.expect(LevelLock.applies({ variant = "elite2", worldEvent = true })).toBe(false)
		T.expect(LevelLock.capOf({ variant = "elite" }, 30)).toBe(30 + gap - 1)
		T.expect(LevelLock.capOf({ variant = "normal" }, 30)).toBeNil()
	end)

	T.it("+gap-1 is allowed, +gap is locked (the same edge as LevelLock.blocked)", function()
		local cap = LevelLock.maxLevel(50)
		T.expect(LevelLock.over(50 + gap - 1, cap)).toBe(false)
		T.expect(LevelLock.over(50 + gap, cap)).toBe(true)
		T.expect(LevelLock.over(1, cap)).toBe(false)
		T.expect(LevelLock.over(100, nil)).toBe(false)
		for level = 45, 70 do
			T.expect(LevelLock.over(level, cap)).toBe(LevelLock.blocked(level, 50, "elite"))
		end
	end)

	T.it("an area attack keeps only the targets the character may hit", function()
		type Target = { id: string, cap: number? }
		local targets: { Target } = {
			{ id = "wolf", cap = nil }, -- normal monster
			{ id = "elite30", cap = LevelLock.maxLevel(30) },
			{ id = "elite40", cap = LevelLock.maxLevel(40) },
			{ id = "e2_50", cap = LevelLock.maxLevel(50) },
		}
		local function capOf(t: Target): number?
			return t.cap
		end
		local ids = {}
		for _, t in LevelLock.filter(targets, 30 + gap, capOf) do
			table.insert(ids, t.id)
		end
		T.expect(ids).toEqual({ "wolf", "elite40", "e2_50" })
		T.expect(#LevelLock.filter(targets, 30 + gap - 1, capOf)).toBe(4)
	end)

	T.it("no support from above: a locked healer may not help an ally fighting that monster", function()
		local elite40 = LevelLock.maxLevel(40)
		local elite60 = LevelLock.maxLevel(60)
		T.expect(LevelLock.supportLocked(40 + gap - 1, { elite40 })).toBe(false)
		T.expect(LevelLock.supportLocked(40 + gap, { elite40 })).toBe(true)
		T.expect(LevelLock.supportLocked(40 + gap, { elite60 })).toBe(false)
		T.expect(LevelLock.supportLocked(40 + gap, { elite60, elite40 })).toBe(true) -- any locked fight is enough
		T.expect(LevelLock.supportLocked(100, {})).toBe(false) -- out of combat or only free monsters
	end)

	T.it("the dungeon gate refuses a member gap or more levels above the boss", function()
		T.expect(LevelLock.bossEntry(60 + gap - 1, 60)).toBeNil()
		T.expect(LevelLock.bossEntry(60 + gap, 60)).toBe("dungeon.reason.overLevel")
		T.expect(LevelLock.bossEntry(55, 60)).toBeNil()
	end)

	-- Owner 2026-12-24: rabbit_glade_elite (level 6) stood at full HP under /killall of a high-level developer
	T.it("the Rabbits' Glade Elite (level 6) can be hurt by every character up to level 15", function()
		local cap = LevelLock.capOf({ variant = "elite" }, 6)
		for level = 1, 15 do
			T.expect(LevelLock.over(level, cap)).toBe(false)
		end
		T.expect(LevelLock.over(16, cap)).toBe(true)
	end)
end)

return nil
