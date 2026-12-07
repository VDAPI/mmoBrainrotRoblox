--!strict
-- Owner 2026-12-07: Logic/HudBar, the pinned views of the HUD bar, the "⋯" dropdown and the bar's room, which keeps it
-- off the target band (the boss bar, the target frame) on PC and tablet screens.

local fs = require("@lune/fs")

local HudBar = require("../src/shared/Logic/HudBar")
local HudMenu = require("../src/shared/Logic/HudMenu")
local HudStack = require("../src/shared/Logic/HudStack")
local HudZones = require("../src/shared/Logic/HudZones")
local T = require("./Test")

local describe, it, expect = T.describe, T.it, T.expect

local ICON, GAP = HudStack.ICON, HudStack.GAP

describe("HudBar: the pinned views", function()
	it("every core button and every tile of the game menu can be pinned, each once", function()
		local seen: { [string]: boolean } = {}
		for _, id in HudBar.VIEWS do
			expect(seen[id]).toBeNil()
			seen[id] = true
		end
		for _, list in { HudMenu.BAR, HudMenu.TILES } do
			for _, id in list do
				expect({ id, seen[id] == true }).toEqual({ id, true })
			end
		end
		expect(seen.settings).toBe(true)
	end)

	it("the default bar holds the most used windows and the ☰, all of them views", function()
		expect(HudBar.DEFAULT).toEqual({ "inventory", "skills", "quests", "map", "party", "guild", "premium", "menu" })
		expect(HudBar.valid(HudBar.DEFAULT)).toBe(true)
		expect(HudBar.pinned(nil)).toEqual(HudBar.DEFAULT)
		expect(HudBar.pinned({})).toEqual(HudBar.DEFAULT)
		expect(HudBar.pinned("x")).toEqual(HudBar.DEFAULT)
	end)

	it("validates the setting: a list of distinct known ids, at most MAX", function()
		expect(HudBar.valid({})).toBe(true)
		expect(HudBar.valid({ "skills", "map" })).toBe(true)
		expect(HudBar.valid(HudBar.VIEWS)).toBe(true)
		expect(HudBar.valid({ "skills", "skills" })).toBe(false)
		expect(HudBar.valid({ "skills", "nope" })).toBe(false)
		expect(HudBar.valid({ skills = true })).toBe(false)
		expect(HudBar.valid({ [1] = "skills", [3] = "map" })).toBe(false)
		expect(HudBar.valid({ 1, 2 })).toBe(false)
		expect(HudBar.valid("skills")).toBe(false)
		local long = table.clone(HudBar.VIEWS :: { string })
		table.insert(long, "skills")
		expect(HudBar.valid(long)).toBe(false)
	end)

	it("reads a saved bar without unknown or repeated ids", function()
		expect(HudBar.pinned({ "map", "gone", "map", "skills" })).toEqual({ "map", "skills" })
		expect(HudBar.isPinned({ "map" }, "map")).toBe(true)
		expect(HudBar.isPinned({ "map" }, "skills")).toBe(false)
	end)

	it("toggles a pin: unpinned goes to the end, the last pin stays", function()
		expect(HudBar.toggle({ "map", "skills" }, "guild")).toEqual({ "map", "skills", "guild" })
		expect(HudBar.toggle({ "map", "skills" }, "map")).toEqual({ "skills" })
		expect(HudBar.toggle({ "skills" }, "skills")).toEqual({ "skills" })
		expect(HudBar.toggle({ "skills" }, "nope")).toEqual({ "skills" })
		local fromDefault = HudBar.toggle(nil, "achievements")
		expect(fromDefault[#fromDefault]).toBe("achievements")
		expect(HudBar.valid(fromDefault)).toBe(true)
		expect(HudBar.same({ "map", "skills" }, { "map", "skills" })).toBe(true)
		expect(HudBar.same({ "map", "skills" }, { "skills", "map" })).toBe(false)
		expect(HudBar.same(nil, HudBar.DEFAULT)).toBe(true)
	end)
end)

describe("HudBar.fit: the bar adjusts to its room", function()
	it("counts the icons that fit", function()
		expect(HudBar.slots(0, ICON, GAP)).toBe(0)
		expect(HudBar.slots(ICON - 1, ICON, GAP)).toBe(0)
		expect(HudBar.slots(ICON, ICON, GAP)).toBe(1)
		expect(HudBar.slots(2 * ICON + GAP, ICON, GAP)).toBe(2)
		expect(HudBar.slots(2 * ICON + GAP - 1, ICON, GAP)).toBe(1)
		expect(HudBar.width(3, ICON, GAP)).toBe(3 * ICON + 2 * GAP)
		expect(HudBar.width(0, ICON, GAP)).toBe(0)
	end)

	it("everything fits: no ⋯ without unpinned views", function()
		local visible, overflow, more = HudBar.fit({ "a", "b" }, HudBar.width(3, ICON, GAP), ICON, GAP, 0)
		expect(visible).toEqual({ "a", "b" })
		expect(overflow).toEqual({})
		expect(more).toBe(false)
	end)

	it("the ⋯ takes its cell when unpinned views wait", function()
		local visible, overflow, more = HudBar.fit({ "a", "b", "c" }, HudBar.width(3, ICON, GAP), ICON, GAP, 2)
		expect(visible).toEqual({ "a", "b" })
		expect(overflow).toEqual({ "c" })
		expect(more).toBe(true)
	end)

	it("pinned views without room move into the dropdown, in order", function()
		local visible, overflow, more = HudBar.fit({ "a", "b", "c", "d" }, HudBar.width(3, ICON, GAP), ICON, GAP, 0)
		expect(visible).toEqual({ "a", "b" })
		expect(overflow).toEqual({ "c", "d" })
		expect(more).toBe(true)
		-- no room at all: the ⋯ alone
		local v2, o2, m2 = HudBar.fit({ "a" }, 10, ICON, GAP, 0)
		expect(v2).toEqual({})
		expect(o2).toEqual({ "a" })
		expect(m2).toBe(true)
	end)

	it("the dropdown lists the pinned views without room, then the shown unpinned ones", function()
		local rows = HudBar.dropdown({ "guild" }, { "skills", "guild" }, function(id: string): boolean
			return id ~= "mounts"
		end)
		expect(rows[1]).toBe("guild")
		expect(table.find(rows, "skills")).toBeNil()
		expect(table.find(rows, "mounts")).toBeNil()
		expect(table.find(rows, "map") ~= nil).toBe(true)
		expect(#rows).toBe(#HudBar.VIEWS - 2)
	end)
end)

describe("HudBar: the bar never meets the target band", function()
	-- PC and tablet screens (real pixels; tablets are touch screens that are not phones)
	local SCREENS = {
		{ 1920, 1080, false },
		{ 2560, 1440, false },
		{ 1366, 768, false },
		{ 1280, 1024, false },
		{ 1024, 768, false },
		{ 3440, 1440, false },
		{ 1024, 768, true },
		{ 1280, 800, true },
		{ 2048, 1536, true },
		{ 2732, 2048, true },
	}
	local function meets(a: HudStack.Rect, b: HudStack.Rect): boolean
		return a.left < b.right and b.left < a.right and a.top < b.bottom and b.top < a.bottom
	end

	it("on every screen, with the default bar and with every view pinned", function()
		for _, s in SCREENS do
			local w, h = HudZones.layer(s[1], s[2], s[3], 58)
			for _, state in { { bossBar = true, add = true, target = "player" }, { target = "player" } } do
				(state :: any).touch = s[3]
				local zones = HudZones.pc(w, h, state :: any)
				local band = HudZones.targetBand(w, state :: any)
				local label = `{s[1]}x{s[2]}{if s[3] then " touch" else ""}`
				expect({ label, meets(zones.menuBar, band) }).toEqual({ label, false })
				for _, name in { "bossBar", "target", "targetActions", "addFrame" } do
					local rect: HudStack.Rect? = (zones :: any)[name]
					if rect then
						expect({ label, name, meets(zones.menuBar, rect) }).toEqual({ label, name, false })
					end
				end
				expect(zones.menuBar.right).toBe(w - HudStack.MARGIN)
				-- every view pinned: the bar takes at most its room, the rest goes behind the ⋯
				local space = HudZones.menuSpace(w)
				local visible, _, more = HudBar.fit(HudBar.VIEWS :: { string }, space, ICON, GAP, 0)
				local width = HudBar.width(#visible + (if more then 1 else 0), ICON, GAP)
				expect({ label, width <= math.max(space, ICON) }).toEqual({ label, true })
			end
		end
	end)

	it("a 1920-wide PC layer shows the whole default bar beside the ⋯", function()
		local w = HudZones.layer(1920, 1080, false, 58)
		local visible, overflow, more =
			HudBar.fit(HudBar.DEFAULT, HudZones.menuSpace(w), ICON, GAP, #HudBar.VIEWS - #HudBar.DEFAULT)
		expect(visible).toEqual(HudBar.DEFAULT)
		expect(overflow).toEqual({})
		expect(more).toBe(true)
	end)

	it("the HUD wires the fit, the setting and the server's validator", function()
		local hud = fs.readFile("src/client/UI/Screens/Hud/init.luau")
		expect(string.find(hud, "HudBar.fit(", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, "HudZones.menuSpace(", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, 'Net.Send("SetSetting", "hudBar"', 1, true) ~= nil).toBe(true)
		local server = fs.readFile("src/server/Services/SettingsService.luau")
		expect(string.find(server, "HudBar.valid(value)", 1, true) ~= nil).toBe(true)
	end)
end)

return nil
