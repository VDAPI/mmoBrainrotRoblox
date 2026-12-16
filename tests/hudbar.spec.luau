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
		-- owner 2026-12-09: the gear ("menu") opens the settings, so they are no view of their own
		expect(seen.settings).toBeNil()
		expect(seen.menu).toBe(true)
	end)

	it("a bar saved with the old settings view reads it as the gear", function()
		expect(HudBar.pinned({ "map", "settings" })).toEqual({ "map", "menu" })
		expect(HudBar.pinned({ "menu", "settings" })).toEqual({ "menu" })
		local old = table.clone(HudBar.VIEWS :: { string })
		table.insert(old, "settings")
		expect(#HudBar.pinned(old)).toBe(#HudBar.VIEWS)
	end)

	it("HUD R02 P6: the default bar holds the six most used windows, all of them views, without the gear", function()
		-- owner 2026-12-16 after testing R02: four by default, the rest under the ☰
		expect(HudBar.DEFAULT).toEqual({ "inventory", "skills", "quests", "map" })
		expect(#HudBar.DEFAULT <= 4).toBe(true)
		expect(table.find(HudBar.DEFAULT :: { string }, HudBar.GEAR)).toBe(nil)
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

	it(
		"owner 2026-12-16: the belt holds at most BELT_MAX pins; a pin past it is refused, unpinning still works",
		function()
			local six = { "inventory", "skills", "quests", "map", "party", "guild" }
			-- owner 2026-12-16 ("more than 6 slots"): twelve
			expect(HudBar.BELT_MAX).toBe(12)
			local twelve = table.clone(six)
			for _, id in { "friends", "mail", "arena", "rankings", "mounts", "wardrobe" } do
				table.insert(twelve, id)
			end
			expect(HudBar.full(six)).toBe(false)
			expect(HudBar.full(twelve)).toBe(true)
			expect(HudBar.full(HudBar.DEFAULT)).toBe(false)
			expect(HudBar.toggle(twelve, "emotes")).toEqual(twelve)
			expect(#HudBar.toggle(six, "friends")).toBe(7)
			-- a screen whose rows hold fewer caps the pins there
			expect(HudBar.full(six, 6)).toBe(true)
			expect(HudBar.toggle(six, "friends", 6)).toEqual(six)
			expect(HudBar.limit(40)).toBe(12)
			expect(HudBar.toggle(six, "guild")).toEqual({ "inventory", "skills", "quests", "map", "party" })
			-- the gear of an old saved bar takes no place
			local withGear = table.clone(six)
			table.remove(withGear)
			table.insert(withGear, "menu")
			expect(HudBar.full(withGear, 6)).toBe(false)
			-- the rows split the pins; what neither holds is listed under the ☰
			local r1, r2, rest = HudBar.split(twelve, 9, 2)
			expect(#r1).toBe(9)
			expect(r2).toEqual({ "rankings", "mounts" })
			expect(rest).toEqual({ "wardrobe" })
		end
	)
end)

describe("HudBar.read: the saved record and its one-time migration (owner 2026-12-16)", function()
	it("a bar saved before the record (any bare list, every view pinned too) reads as the default, unfolded", function()
		local all = table.clone(HudBar.VIEWS :: { string })
		for _, old in { nil, {}, all, { "map", "guild" }, { v = 1, pins = all }, "x" } :: { any } do
			local pins, folded = HudBar.read(old)
			expect(pins).toEqual(HudBar.DEFAULT)
			expect(folded).toBe(false)
		end
	end)

	it("the player's record stays as saved: the pins, their order and the fold", function()
		local saved = HudBar.record({ "guild", "map", "gone", "map" }, true)
		expect(saved).toEqual({ v = HudBar.VERSION, pins = { "guild", "map" }, folded = true })
		local pins, folded = HudBar.read(saved)
		expect(pins).toEqual({ "guild", "map" })
		expect(folded).toBe(true)
		-- read, changed and saved again: the migration does not run twice
		local again = HudBar.record(HudBar.toggle(pins, "skills"), folded)
		expect((HudBar.read(again))).toEqual({ "guild", "map", "skills" })
		expect(HudBar.sameSaved(saved, HudBar.record({ "guild", "map" }, true))).toBe(true)
		expect(HudBar.sameSaved(saved, HudBar.record({ "guild", "map" }, false))).toBe(false)
		expect(HudBar.sameSaved(nil, HudBar.record(HudBar.DEFAULT, false))).toBe(true)
	end)

	it("the server takes only a record of this version", function()
		expect(HudBar.validSaved(HudBar.record(HudBar.DEFAULT, false))).toBe(true)
		expect(HudBar.validSaved({ v = HudBar.VERSION, pins = { "map" } })).toBe(true)
		expect(HudBar.validSaved({ "map" })).toBe(false)
		expect(HudBar.validSaved({ v = 1, pins = { "map" } })).toBe(false)
		expect(HudBar.validSaved({ v = HudBar.VERSION, pins = { "map", "map" } })).toBe(false)
		expect(HudBar.validSaved({ v = HudBar.VERSION, pins = { "map" }, folded = "yes" })).toBe(false)
		expect(HudBar.validSaved({ v = HudBar.VERSION, pins = { "map" }, extra = 1 })).toBe(false)
	end)
end)

describe("HudZones.beltRows: twelve pins in two rows, never into the minimap (owner 2026-12-16)", function()
	it("a 1920x1080 PC holds all twelve; folded it holds none; a 1366x768 one the four defaults in one row", function()
		local w = HudZones.layer(1920, 1080, false, 58)
		local n1, n2 = HudZones.beltRows(w, false, nil, false)
		expect(n1 + n2).toBe(HudBar.BELT_MAX)
		expect(n2 > 0).toBe(true)
		local f1, f2 = HudZones.beltRows(w, false, nil, true)
		expect(f1 + f2).toBe(0)
		local w2 = HudZones.layer(1366, 768, false, 58)
		local d1, d2 = HudZones.beltRows(w2, false, #HudBar.DEFAULT, false)
		expect(d1).toBe(#HudBar.DEFAULT)
		expect(d2).toBe(0)
	end)

	it("the first row fits its room and the second wraps left of the minimap", function()
		for _, size in { { 1024, 768 }, { 1366, 768 }, { 1920, 1080 }, { 2560, 1440 }, { 3440, 1440 } } do
			local w, h = HudZones.layer(size[1], size[2], false, 58)
			local zones = HudZones.pc(w, h, { pins = HudBar.BELT_MAX, target = "player" })
			local n1, n2 = HudZones.beltRows(w, false, HudBar.BELT_MAX, false)
			expect(zones.menuBar.right - zones.menuBar.left).toBe(HudZones.beltWidth(n1))
			expect(zones.menuBar.right - zones.menuBar.left <= HudZones.menuSpace(w)).toBe(true)
			local second = zones.menuBar2
			if n2 > 0 and second then
				expect(second.right <= zones.minimap.left).toBe(true)
				expect(second.top >= zones.menuBar.bottom).toBe(true)
			else
				expect(n2).toBe(0)
			end
			local folded = HudZones.pc(w, h, { pins = HudBar.BELT_MAX, beltFolded = true })
			expect(folded.menuBar2).toBeNil()
			expect(folded.menuBar.right - folded.menuBar.left).toBe(HudZones.beltWidth(0))
		end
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

	it("owner 2026-12-09: pinned views past the first row wrap into the second, the rest go behind the ⋯", function()
		local three, two = HudBar.width(3, ICON, GAP), HudBar.width(2, ICON, GAP)
		-- the first row keeps its last cell for the ⋯ while anything waits in the dropdown
		local r1, r2, over, more = HudBar.rows({ "a", "b", "c", "d" }, three, two, ICON, GAP, 1)
		expect(r1).toEqual({ "a", "b" })
		expect(r2).toEqual({ "c", "d" })
		expect(over).toEqual({})
		expect(more).toBe(true)
		-- everything fits both rows and nothing else waits: no ⋯
		r1, r2, over, more = HudBar.rows({ "a", "b", "c", "d", "e" }, three, two, ICON, GAP, 0)
		expect(r1).toEqual({ "a", "b", "c" })
		expect(r2).toEqual({ "d", "e" })
		expect(over).toEqual({})
		expect(more).toBe(false)
		-- too many for both rows: the rest in order behind the ⋯
		r1, r2, over, more = HudBar.rows({ "a", "b", "c", "d", "e", "f" }, three, two, ICON, GAP, 0)
		expect(r1).toEqual({ "a", "b" })
		expect(r2).toEqual({ "c", "d" })
		expect(over).toEqual({ "e", "f" })
		expect(more).toBe(true)
		-- no second row: the same as HudBar.fit
		local v, o, m = HudBar.fit({ "a", "b", "c", "d" }, three, ICON, GAP, 0)
		r1, r2, over, more = HudBar.rows({ "a", "b", "c", "d" }, three, 0, ICON, GAP, 0)
		expect({ r1, r2, over, more }).toEqual({ v, {}, o, m })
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
				-- every view pinned: each row takes at most its room, the rest goes behind the ⋯
				local space, space2 = HudZones.menuSpace(w, s[3]), HudZones.menuSpace2(w, s[3])
				local row1, row2, _, more = HudBar.rows(HudBar.VIEWS :: { string }, space, space2, ICON, GAP, 0)
				local width = HudBar.width(#row1 + (if more then 1 else 0), ICON, GAP)
				expect({ label, width <= math.max(space, ICON) }).toEqual({ label, true })
				expect({ label, HudBar.width(#row2, ICON, GAP) <= space2 }).toEqual({ label, true })
				-- the second row (owner 2026-12-09) left of the minimap, clear of the band and of the minimap
				local right2 = zones.minimap.left - GAP
				local second = {
					left = right2 - HudBar.width(#row2, ICON, GAP),
					top = zones.minimap.top,
					right = right2,
					bottom = zones.minimap.top + ICON,
				}
				if #row2 > 0 then
					expect({ label, meets(second, band) }).toEqual({ label, false })
					expect({ label, meets(second, zones.minimap) }).toEqual({ label, false })
					expect({ label, meets(second, zones.menuBar) }).toEqual({ label, false })
					for _, name in { "bossBar", "target", "targetActions", "addFrame" } do
						local rect: HudStack.Rect? = (zones :: any)[name]
						if rect then
							expect({ label, name, meets(second, rect) }).toEqual({ label, name, false })
						end
					end
				end
			end
		end
	end)

	it("a 1920-wide PC layer holds 13 pinned views in two rows beside the ⋯ (it held 8)", function()
		local w = HudZones.layer(1920, 1080, false, 58)
		local row1, row2, _, more =
			HudBar.rows(HudBar.VIEWS :: { string }, HudZones.menuSpace(w), HudZones.menuSpace2(w), ICON, GAP, 0)
		expect(#row1 + #row2 >= 13).toBe(true)
		expect(more).toBe(true)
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
		local hud = fs.readFile("src/client/UI/Screens/Hud/MenuBelt.luau")
		expect(string.find(hud, "HudBar.split(", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, "HudZones.beltRows(", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, "HudBar.read(", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, "model.fold()", 1, true) ~= nil).toBe(true)
		expect(string.find(hud, 'Net.Send("SetSetting", "hudBar"', 1, true) ~= nil).toBe(true)
		local server = fs.readFile("src/server/Services/SettingsService.luau")
		expect(string.find(server, "HudBar.validSaved(value)", 1, true) ~= nil).toBe(true)
	end)
end)

describe("HudBar.belt: HUD R02 P6, six pins, the ☰ and the gear in fixed cells", function()
	it("keeps the fixed cells and the separator out of the pins' room", function()
		local room = HudBar.width(5, ICON, GAP) + GAP + 2 * (ICON + GAP) + 9
		local r1, r2, rest = HudBar.belt({ "a", "b", "c", "d", "e", "f", "g" }, room, 0, ICON, GAP, 2, 9)
		expect(r1).toEqual({ "a", "b", "c", "d", "e" })
		expect(r2).toEqual({})
		expect(rest).toEqual({ "f", "g" })
		-- a second row takes what passes the first; no room at all lists everything under the ☰
		r1, r2, rest =
			HudBar.belt({ "a", "b", "c", "d", "e", "f", "g" }, room, HudBar.width(1, ICON, GAP), ICON, GAP, 2, 9)
		expect(r2).toEqual({ "f" })
		expect(rest).toEqual({ "g" })
		r1, r2, rest = HudBar.belt({ "a" }, 10, 0, ICON, GAP, 2, 9)
		expect(r1).toEqual({})
		expect(rest).toEqual({ "a" })
	end)

	it("skips the gear of an old saved bar", function()
		expect(HudBar.beltPins({ "map", "menu", "guild" })).toEqual({ "map", "guild" })
	end)

	it("a 1920-wide PC layer shows the six default pins, the ☰ and the gear in one row", function()
		local w = HudZones.layer(1920, 1080, false, 58)
		local r1, r2, rest = HudBar.belt(HudBar.DEFAULT :: { string }, HudZones.menuSpace(w), 0, 44, 4, 2, 9)
		expect(r1).toEqual(HudBar.DEFAULT)
		expect(#r2 + #rest).toBe(0)
	end)

	it("every view but the gear has a group of the ☰ list", function()
		for _, id in HudBar.VIEWS do
			if id ~= HudBar.GEAR then
				local group = HudBar.GROUP_OF[id]
				expect({ id, group ~= nil and table.find(HudBar.GROUPS :: { string }, group) ~= nil }).toEqual({
					id,
					true,
				})
			end
		end
	end)
end)

return nil
