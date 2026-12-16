--!strict
-- UI plan phase 4 (`wyglad/UI-PLAN.md` §5 "Nowy gracz"): the HUD grows with the tutorial (Logic/HudReveal). A new
-- character sees the ☰ and the story quests; owner 2026-11-10 (the window hubs are gone): the backpack and the skills
-- come with the tutorial's "backpack" step, the world map, the quests, the Dragon Shop and the tracker's other groups
-- at its end (or skip). Characters without a tutorial save see everything, the ☰ never waits and every key still opens
-- its window. UI plan package A (the plan's L9): the element each tutorial step points at shows at that step on PC
-- and on a touch screen.
local fs = require("@lune/fs")

local T = require("./Test")
local HudMenu = require("../src/shared/Logic/HudMenu")
local HudReveal = require("../src/shared/Logic/HudReveal")
local Tutorial = require("../src/shared/Logic/Tutorial")
local en = require("../src/shared/Data/Localization/en") :: any
local pl = require("../src/shared/Data/Localization/pl") :: any

local describe, it, expect = T.describe, T.it, T.expect

local function at(step: string, extra: { [string]: any }?): { [string]: any }
	local state: { [string]: any } = Tutorial.newState() :: any
	state.step = Tutorial.indexOf[step]
	for k, v in extra or {} do
		state[k] = v
	end
	return state
end

local function bar(stage: HudReveal.Stage): { string }
	local out: { string } = {}
	for _, id in HudMenu.BAR do
		if HudReveal.button(id, stage) then
			table.insert(out, id)
		end
	end
	return out
end

describe("HudReveal: the tutorial's stage", function()
	it("starts small, the backpack step in the middle, everything at the end", function()
		expect(HudReveal.stage(at("move"))).toBe("start")
		expect(HudReveal.stage(at("quest"))).toBe("start")
		expect(HudReveal.stage(at("backpack"))).toBe("backpack")
		expect(HudReveal.stage(at("skill"))).toBe("backpack")
		expect(HudReveal.stage(at("done", { done = true }))).toBe("full")
	end)

	-- start-R02: no "backpack" step any more; its stage begins with the fight (Logic/Tutorial.indexOf.backpack)
	it("the fight opens the backpack stage, a skip and an old character see everything", function()
		expect(HudReveal.stage(at("attack"))).toBe("backpack")
		expect(HudReveal.stage(at("move", { done = true, skipped = true }))).toBe("full")
		expect(HudReveal.stage(nil)).toBe("full")
		expect(HudReveal.stage("broken")).toBe("full")
	end)
end)

describe("HudReveal: the bar's buttons and the tracker", function()
	it("a new character has the ☰ only, the backpack step adds the backpack and the skills", function()
		expect(bar("start")).toEqual({ "menu" })
		expect(bar("backpack")).toEqual({ "inventory", "skills", "menu" })
		expect(bar("full")).toEqual(HudMenu.BAR)
		-- every stage named is a button of the bar
		for id in HudReveal.BUTTON_STAGE do
			expect({ id, HudMenu.onBar(id) }).toEqual({ id, true })
		end
		-- the tutorial's "backpack" step points at a button that is there by then
		expect(HudReveal.button("inventory", HudReveal.stage(at("backpack")))).toBe(true)
	end)

	it("only the story quests in the tracker during the tutorial", function()
		for _, id in { "contracts", "daily", "weekly", "ach", "e2" } do
			expect({ id, HudReveal.trackerGroup(id, "backpack") }).toEqual({ id, false })
			expect({ id, HudReveal.trackerGroup(id, "full") }).toEqual({ id, true })
		end
		expect(HudReveal.trackerGroup("quests", "start")).toBe(true)
	end)

	it("the HUD wires the reveal per button, the ☰ never waits", function()
		local screen = fs.readFile("src/client/Controllers/ScreenController.luau")
		expect(string.find(screen, "HudReveal.view(id, HudReveal.stage(", 1, true) ~= nil).toBe(true)
		local menuStart = assert(string.find(screen, "local MENU: { Hud.MenuEntry } = {", 1, true))
		local menuEnd = assert(string.find(screen, "\n}", menuStart, true))
		local menu = string.sub(screen, menuStart, menuEnd)
		for _, id in HudMenu.BAR do
			if id ~= "menu" then
				expect({ id, string.find(menu, 'revealed%a*%("' .. id .. '"%)') ~= nil }).toEqual({ id, true })
			end
		end
		local hamburger = assert(string.match(menu, '{ id = "menu",[^\n]*'))
		expect(string.find(hamburger, "visible", 1, true)).toBeNil()
		local tracker = fs.readFile("src/client/UI/Screens/Hud/QuestTracker.luau")
		expect(string.find(tracker, "HudReveal.trackerGroup(id, stage)", 1, true) ~= nil).toBe(true)
	end)

	it("the element a tutorial step points at shows at that step, on PC and on a touch screen", function()
		for _, s in Tutorial.STEPS do
			local anchor = s.anchor
			if not anchor or anchor == "joystick" then
				continue
			end
			local stage = HudReveal.stage(at(s.id))
			local names = Tutorial.ANCHOR_NAMES[anchor]
			for _, name in { names.pc, names.touch } do
				-- a button of the bar waits for its stage (the phone's drawer holds the same buttons); the tracker
				-- shows the story quests from the start; the potions, the attack button and the skills never wait
				if HudMenu.onBar(name) then
					expect({ s.id, name, HudReveal.button(name, stage) }).toEqual({ s.id, name, true })
				elseif name == "QuestTracker" then
					expect({ s.id, HudReveal.trackerGroup("quests", stage) }).toEqual({ s.id, true })
				end
			end
		end
	end)

	it("the unlock toasts of tiles name the ⋯ in both languages", function()
		-- owner 2026-12-09: the tile menu is gone, every tile is a view of the HUD bar's "⋯" dropdown
		for _, key in { "unlock.mounts", "unlock.arena" } do
			expect(string.find(pl[key], "⋯", 1, true) ~= nil).toBe(true)
			expect(string.find(en[key], "⋯", 1, true) ~= nil).toBe(true)
		end
	end)
end)

-- start-R02 (owner 2026-12-15, audit "start_systemy" P3/P6): after the tutorial the HUD grows with the level.
describe("HudReveal: the HUD that grows with the level (start-R02)", function()
	local Config = require("../src/shared/Config")
	local full = HudReveal.stage(nil)
	local peek = Config.Onboarding.hudPeek

	it("the map and the quests come with the tutorial's end, the shop and the party at 3", function()
		expect(HudReveal.view("map", full, { level = 1 })).toBe("shown")
		expect(HudReveal.view("quests", full, { level = 1 })).toBe("shown")
		expect(HudReveal.view("premium", full, { level = 2 })).toBe("hidden")
		expect(HudReveal.view("party", full, { level = 2 })).toBe("hidden")
		expect(HudReveal.view("premium", full, { level = 3 })).toBe("shown")
		expect(HudReveal.view("party", full, { level = 3 })).toBe("shown")
		-- the tutorial still hides what waits for its end, whatever the level
		expect(HudReveal.view("map", HudReveal.stage(at("move")), { level = 30 })).toBe("hidden")
	end)

	it("the guild at 10 or once in a guild", function()
		expect(HudReveal.view("guild", full, { level = 9 })).toBe("hidden")
		expect(HudReveal.view("guild", full, { level = 9, guild = true })).toBe("shown")
		expect(HudReveal.view("guild", full, { level = 10 })).toBe("shown")
	end)

	it("the arena, the mounts and VIP stay hidden, then grey with a padlock from the peek level", function()
		for _, id in { "arena", "mounts", "vip" } do
			local need = assert(HudReveal.levelOf(id))
			expect(need > peek).toBe(true)
			expect({ id, HudReveal.view(id, full, { level = peek - 1 }) }).toEqual({ id, "hidden" })
			expect({ id, HudReveal.view(id, full, { level = peek }) }).toEqual({ id, "locked" })
			expect({ id, HudReveal.view(id, full, { level = need }) }).toEqual({ id, "shown" })
		end
		-- a mount bought early shows the stable at once
		expect(HudReveal.view("mounts", full, { level = 5, owns = true })).toBe("shown")
	end)

	it("the HUD wires the locked views and the pulse of a new button", function()
		local screen = fs.readFile("src/client/Controllers/ScreenController.luau")
		expect(string.find(screen, "locked = lockedAt(tile.id)", 1, true) ~= nil).toBe(true)
		expect(string.find(screen, "HudIntro.queue(fresh)", 1, true) ~= nil).toBe(true)
		-- HUD R02: the belt's buttons moved to Hud/MenuBelt
		local hud = fs.readFile("src/client/UI/Screens/Hud/MenuBelt.luau")
		expect(string.find(hud, "HudIntro.attach(scope, button, entry.id)", 1, true) ~= nil).toBe(true)
		for _, id in { "map", "quests", "premium", "party", "guild" } do
			expect({ id, pl[`hud.intro.{id}`] ~= nil, en[`hud.intro.{id}`] ~= nil }).toEqual({ id, true, true })
		end
	end)
end)

return nil
