--!strict
-- Q-cele (docs/zespol/questy/R01/cele.md): Logic/TrackerPlan, the plan of the HUD tracker "Cele": every quest under way,
-- the steps of an unfolded entry, the paced flash of a finished step, the metres; and the
-- tracker's source keeps the one "Prowadź" button and the "Now" line.

local fs = require("@lune/fs")

local T = require("./Test")
local TrackerFold = require("../src/shared/Logic/TrackerFold")
local TrackerPlan = require("../src/shared/Logic/TrackerPlan")

T.describe("TrackerPlan.bodyMax", function()
	T.it("the list grows to the Now line and eight entries, then it scrolls", function()
		T.expect(TrackerPlan.ROWS_MAX).toBe(8)
		T.expect(TrackerPlan.bodyMax(46, 24, 3)).toBe(46 + 8 * 27)
	end)
end)

T.describe("TrackerPlan.steps", function()
	local rows = {
		{ index = 1, done = true },
		{ index = 2, done = true },
		{ index = 3, done = false },
		{ index = 4, done = false },
	}
	T.it("the finished steps are one count, the first open one is now, the rest next", function()
		T.expect(TrackerPlan.steps(rows)).toEqual({
			done = 2,
			rows = { { index = 3, state = "now" }, { index = 4, state = "next" } },
		})
	end)

	T.it("the step the player leads with first is now while it is open", function()
		T.expect(TrackerPlan.steps(rows, 4).rows)
			.toEqual({ { index = 3, state = "next" }, { index = 4, state = "now" } })
		-- a finished focus step: back to the first open one
		T.expect(TrackerPlan.steps(rows, 1).rows[1]).toEqual({ index = 3, state = "now" })
	end)

	T.it("all done: no open step", function()
		T.expect(TrackerPlan.steps({ { index = 1, done = true } })).toEqual({ done = 1, rows = {} })
	end)
end)

T.describe("TrackerPlan.flashAt", function()
	T.it("a finished step flashes its entry once; another one right after stays quiet", function()
		local f = TrackerPlan.flashes()
		T.expect(TrackerPlan.flashAt(f, "side:a", 10)).toBe(10)
		T.expect(TrackerPlan.flashAt(f, "side:a", 11)).toBeNil()
		T.expect(TrackerPlan.flashAt(f, "side:a", 10 + TrackerPlan.COOLDOWN)).toBe(10 + TrackerPlan.COOLDOWN)
	end)

	T.it("entries finishing together flash one after another", function()
		local f = TrackerPlan.flashes()
		T.expect(TrackerPlan.flashAt(f, "main", 5)).toBe(5)
		T.expect(TrackerPlan.flashAt(f, "side:a", 5)).toBe(5 + TrackerPlan.STAGGER)
		T.expect(TrackerPlan.flashAt(f, "side:b", 5)).toBe(5 + 2 * TrackerPlan.STAGGER)
	end)

	T.it("the phase runs 0..1 over FLASH_TIME and ends", function()
		T.expect(TrackerPlan.FLASH_TIME >= 0.6 and TrackerPlan.FLASH_TIME <= 1).toBe(true)
		T.expect(TrackerPlan.flashPhase(nil, 1)).toBeNil()
		T.expect(TrackerPlan.flashPhase(2, 1)).toBe(0)
		T.expect(math.abs((TrackerPlan.flashPhase(1, 1 + TrackerPlan.FLASH_TIME / 2) :: number) - 0.5) < 1e-9)
			.toBe(true)
		T.expect(TrackerPlan.flashPhase(1, 1 + TrackerPlan.FLASH_TIME)).toBeNil()
	end)
end)

T.describe("TrackerPlan.metres and the extras", function()
	T.it("the folding line stays folded until the player opens it", function()
		T.expect(TrackerFold.isFolded(nil, "extras")).toBe(true)
		T.expect(TrackerFold.valid({ extras = false })).toBe(true)
	end)

	T.it("the distance: none at the target, whole metres near, steps of 5 further", function()
		T.expect(TrackerPlan.metres(nil)).toBeNil()
		T.expect(TrackerPlan.metres(3)).toBeNil()
		T.expect(TrackerPlan.metres(23.7)).toBe(23)
		T.expect(TrackerPlan.metres(84)).toBe(85)
		T.expect(TrackerPlan.metres(301)).toBe(300)
	end)
end)

T.describe("Hud/QuestTracker (Q-cele)", function()
	local src = fs.readFile("src/client/UI/Screens/Hud/QuestTracker.luau")
	local function has(text: string): boolean
		return string.find(src, text, 1, true) ~= nil
	end

	T.it("lists UI/QuestTrack.Shown under the Now line of QuestText.goalLine", function()
		T.expect(has("use(QuestTrack.Shown)")).toBe(true)
		T.expect(has("QuestText.goalLine(")).toBe(true)
		T.expect(has("TrackerPlan.bodyMax(")).toBe(true)
		-- 2026-12-27: no quest is left out behind a "+N" line
		T.expect(has("tracker.contracts.more")).toBe(false)
		-- the list does not follow the whole quest branch (every kill moves the daily set)
		T.expect(has("local q = use(quests)\n\t\tlocal list")).toBe(false)
		-- the step's count carries " · in the area N" (the living targets, QuestSpawns.liveKey)
		T.expect(has('"quest.obj.live"')).toBe(true)
		T.expect(has("QuestSpawns.liveKey(")).toBe(true)
	end)

	T.it("owner 2026-12-31: the led quest is one framed card, not a second line in the list", function()
		T.expect(has("if focused and cards then")).toBe(true)
		T.expect(has("Color = Theme.Mark.Story,")).toBe(true)
		T.expect(has("if focused or e.color == Theme.Mark.Ready then e.color else Theme.Iron.TextMuted")).toBe(true)
	end)

	T.it("one Prowadź in the header; a click on a name leads; the triangle only unfolds", function()
		T.expect(has('"tracker.lead"')).toBe(true)
		T.expect(has('"nav.goTo"')).toBe(false)
		T.expect(has('Name = "Pick"')).toBe(false)
		T.expect(has('Name = "GuideTurnIn"')).toBe(false)
		T.expect(has("props.Track(e.focus)")).toBe(true)
		-- the triangle is a touch target of its own (UI-ZASADY §5)
		T.expect(has("Theme.Size.MinTouch")).toBe(true)
		T.expect(has("ROW_PC, ROW_TOUCH = 24, 44")).toBe(true)
	end)
end)

return nil
