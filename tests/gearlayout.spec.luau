--!strict
-- UI plan 2026-11-10, L10 (owner 2026-11-10: "niektóre rzeczy zasłaniają inne"): the item and character windows lay
-- out from their content rect (Logic/GearLayout), not the screen. At every registered PC size and on the three phones
-- (PhoneHud.DEVICES, the phone's compact title bar, Roblox's top bar of 0, 36 and 58 real px: a window takes it in
-- virtual px, bar / PhoneHud.SCALE, as tests/uiframe.spec does): no negative size, every rect inside its area and no two
-- overlapping, the buttons pinned to the bottom (the footer) and touch targets of 44 on a phone, at least 2 slot rows
-- on a phone and 5 on PC, at least 260 px of skill details on a phone. The windows read the same functions (source
-- checks at the end). Adoption stage (2026-11-10): the services (blacksmith, auction, alchemist, trade) put
-- their main buttons in Components/Window's Footer, so their views are measured in the body above it
-- (WindowFrame.body) and their buttons in the footer row; GearLayout's sizes are the window frame's and Theme's.
-- 2026-12-23 (mock-up R03): the wardrobe lays itself out under its title band: two full rows of four tiles on PC, one
-- and a part of the next on a phone, its sets always in view.
-- Review 2026-11-11: the NPC shop's Buy list takes the drop strip's room on touch while no backpack item is picked; the skills window's PC directions header
-- (the set switch, the points, the leading direction) fits for every direction, the capstone under the switch.

local fs = require("@lune/fs")

local BackpackPages = require("../src/shared/Logic/BackpackPages")
local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local Crafting = require("../src/shared/Data/Crafting")
local EffectReroll = require("../src/shared/Logic/EffectReroll")
local Format = require("../src/shared/Util/Format")
local GearLayout = require("../src/shared/Logic/GearLayout")
local ItemName = require("../src/shared/Logic/ItemName")
local Locale = require("../src/shared/Util/Locale")
local PathData = require("../src/shared/Data/Paths")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local Rarities = require("../src/shared/Data/Rarities")
local Recipes = require("../src/shared/Data/Recipes")
local Reroll = require("../src/shared/Logic/Reroll")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local WindowFrame = require("../src/shared/Logic/WindowFrame")

type Rect = GearLayout.Rect
type Size = GearLayout.Size

-- The registered sizes (the NPC windows: UI/NpcWindow = WindowFrame.NPC, owner 2026-12-07) (ScreenController, NpcController, MarketController, PremiumController, SocialController).
local WINDOWS: { [string]: Size } = {
	character = { w = 1240, h = 720 },
	inventory = { w = 560, h = 660 }, -- audit 2026-12-15: a whole page of 42 with the hint line on PC
	skills = { w = 920, h = 640 },
	blacksmith = WindowFrame.NPC,
	auction = WindowFrame.NPC,
	alchemy = WindowFrame.NPC,
	backpacks = WindowFrame.NPC,
	trade = WindowFrame.SIZES.M, -- SocialController
	shop = WindowFrame.NPC,
}

-- Each case: the window's content area as the view gets it (`tabs`: under the window's own tab strip).
type Case = { name: string, area: Size, touch: boolean }

-- Roblox's top bar on a phone in real px (none, the slim bar, the full one), as the plan and UI-ZASADY give it
local BARS = { 0, 36, 58 }

-- `under`: the window's own tab strip over the view; `footer`: the window has Components/Window's Footer
local function cases(window: string, under: number?, footer: boolean?): { Case }
	local out: { Case } = {}
	local size = WINDOWS[window]
	local pc = GearLayout.area({ w = 1920, h = 1080 }, size, false, nil, nil, footer)
	table.insert(out, { name = `{window} PC`, area = { w = pc.w, h = pc.h - (under or 0) }, touch = false })
	for _, device in PhoneHud.DEVICES do
		local w, h = PhoneHud.area(device)
		for _, bar in BARS do
			local area = GearLayout.area({ w = w, h = h }, size, true, bar / PhoneHud.SCALE, true, footer)
			table.insert(out, {
				name = `{window} {device.name} bar {bar}`,
				area = { w = area.w, h = area.h - (under or 0) },
				touch = true,
			})
		end
	end
	return out
end

local function sizeOk(r: Rect): boolean
	return r.right - r.left >= 0 and r.bottom - r.top >= 0
end

local function inside(r: Rect, area: Size): boolean
	return r.left >= -0.001 and r.top >= -0.001 and r.right <= area.w + 0.001 and r.bottom <= area.h + 0.001
end

local function overlaps(a: Rect, b: Rect): boolean
	return a.left < b.right - 0.001
		and b.left < a.right - 0.001
		and a.top < b.bottom - 0.001
		and b.top < a.bottom - 0.001
end

-- every rect has a size, lies in the area and meets no other one
local function check(case: Case, rects: { [string]: Rect })
	local names: { string } = {}
	for name in rects do
		table.insert(names, name)
	end
	table.sort(names)
	for i, name in names do
		local r = rects[name]
		T.expect({ case.name, name, sizeOk(r) }).toEqual({ case.name, name, true })
		T.expect({ case.name, name, inside(r, case.area) }).toEqual({ case.name, name, true })
		for j = i + 1, #names do
			local other = names[j]
			T.expect({ case.name, name, other, overlaps(r, rects[other]) }).toEqual({ case.name, name, other, false })
		end
	end
end

-- a view's own button row sits in its bottom strip: on the area's bottom edge, at most FOOTER high (`rows` rows of
-- buttons more): the companion backpack's action bar, the skills window's buttons and the phone sheet's bar
local function inFooter(case: Case, name: string, r: Rect, rows: number?)
	local high = GearLayout.FOOTER + ((rows or 1) - 1) * (GearLayout.BUTTON_SMALL + GearLayout.GAP)
	T.expect({ case.name, name, math.abs(r.bottom - case.area.h) < 0.001, r.bottom - r.top <= high })
		.toEqual({ case.name, name, true, true })
end

-- the window's Footer row of a view: every part inside the row (the view's width, FOOTER high), none overlapping,
-- the buttons as tall as the row (a touch target on a phone too)
local function footerRow(case: Case, parts: { [string]: Rect }, buttons: { string })
	local row: Case = { name = `{case.name} footer`, area = GearLayout.footerRow(case.area.w), touch = case.touch }
	check(row, parts)
	for _, name in buttons do
		local r = parts[name]
		T.expect({ case.name, name, r.bottom - r.top }).toEqual({ case.name, name, GearLayout.BUTTON })
	end
end

local function theme(block: string): { [string]: number }
	local source = fs.readFile("src/client/UI/Theme.luau")
	local start = assert(string.find(source, `{block} = \{`, 1, true), block)
	local stop = string.find(source, "\n}", start, true)
	local out: { [string]: number } = {}
	for name, value in string.gmatch(string.sub(source, start, stop), "(%w+) = (%d+)") do
		out[name] = assert(tonumber(value), name)
	end
	return out
end

T.describe("GearLayout (UI plan L10, owner 2026-11-10)", function()
	T.it("measures with the window frame's and Theme's sizes, not numbers of its own", function()
		local size = theme("Theme.Size")
		T.expect(GearLayout.FOOTER).toBe(WindowFrame.FOOTER)
		T.expect(GearLayout.FOOTER_GAP).toBe(WindowFrame.FOOTER_GAP)
		T.expect(GearLayout.BUTTON).toBe(size.ButtonHeight)
		T.expect(GearLayout.BUTTON).toBe(WindowFrame.FOOTER)
		T.expect(GearLayout.BUTTON_SMALL).toBe(size.ButtonHeightSmall)
		T.expect(GearLayout.TOUCH).toBe(size.MinTouch)
		T.expect(GearLayout.TOUCH).toBe(WindowFrame.CLOSE)
		T.expect(GearLayout.ROW_TALL).toBe(size.RowHeightTall)
		T.expect(GearLayout.BACKPACK.tabs).toBe(size.TabHeight)
		T.expect(GearLayout.BACKPACK.tabs).toBe(WindowFrame.TAB_HEIGHT)
		-- a view under its window's own tabs starts under the strip Components/Tabs draws, with or without its bar
		for _, scroll in { false, true } do
			T.expect(GearLayout.tabsTop(scroll)).toBe(WindowFrame.tabStrip(scroll).height + GearLayout.GAP)
		end
		-- a window with a Footer gives its view the body above it
		local frame = WindowFrame.rect({ w = 1920, h = 1080 }, WINDOWS.alchemy, nil, false)
		local body = WindowFrame.body(frame, true)
		local area = GearLayout.area({ w = 1920, h = 1080 }, WINDOWS.alchemy, false, nil, nil, true)
		T.expect(area.h).toBe(body.bottom - body.top)
		T.expect(area.h).toBe(
			frame.content.bottom
				- frame.content.top
				- WindowFrame.FOOTER
				- WindowFrame.FOOTER_GAP
				+ WindowFrame.FOOTER_DROP
		)
		-- the windows place their views with those functions, not with the numbers they replaced
		local smith = fs.readFile("src/client/UI/Screens/BlacksmithWindow/init.luau")
		T.expect(string.find(smith, "GearLayout.tabsTop(true)", 1, true) ~= nil).toBe(true)
		T.expect(string.find(smith, "Scroll = smith", 1, true) ~= nil).toBe(true) -- the smith's strip with its bar
		local auction = fs.readFile("src/client/UI/Screens/AuctionWindow/init.luau")
		T.expect(string.find(auction, "GearLayout.tabsTop()", 1, true) ~= nil).toBe(true)
		T.expect(string.find(auction, "Scroll = true", 1, true)).toBeNil()
		for _, path in
			{
				"src/client/UI/Screens/BlacksmithWindow/init.luau",
				"src/client/UI/Screens/AuctionWindow/init.luau",
				"src/client/UI/Screens/AlchemyWindow.luau",
				"src/client/UI/Screens/BlacksmithWindow/Craft.luau",
			}
		do
			local source = fs.readFile(path)
			T.expect({ path, string.find(source, "fromOffset(0, 52)", 1, true) == nil }).toEqual({ path, true })
			T.expect({ path, string.find(source, "fromOffset(0, 100)", 1, true) == nil }).toEqual({ path, true })
		end
	end)

	T.it("the services' main buttons stand in the window's Footer", function()
		for _, path in
			{
				"src/client/UI/Screens/BlacksmithWindow/init.luau",
				"src/client/UI/Screens/AuctionWindow/init.luau",
				"src/client/UI/Screens/AlchemyWindow.luau",
				"src/client/UI/Screens/TradeWindow.luau",
			}
		do
			local source = fs.readFile(path)
			T.expect({ path, string.find(source, "Footer = ", 1, true) ~= nil }).toEqual({ path, true })
			T.expect({ path, string.find(source, "Window.Parts", 1, true) ~= nil }).toEqual({ path, true })
		end
		-- every tab of a tabbed service gives its footer row, so the footer's static room is never an empty strip
		local views = {
			"BlacksmithWindow/Craft",
			"BlacksmithWindow/Upgrade",
			"BlacksmithWindow/Reroll",
			"BlacksmithWindow/Effect",
			"BlacksmithWindow/Dismantle",
			"AuctionWindow/Browse",
			"AuctionWindow/Sell",
			"AuctionWindow/Mine",
		}
		for _, view in views do
			local path = `src/client/UI/Screens/{view}.luau`
			local source = fs.readFile(path)
			T.expect({ path, string.find(source, "{ View: Instance, Footer: Fusion.Child", 1, true) ~= nil })
				.toEqual({ path, true })
			T.expect({ path, string.find(source, "\t\tFooter = ", 1, true) ~= nil }).toEqual({ path, true })
			-- the item list stays a column next to the anvil on a phone (no strip on top over a shrunk anvil)
			T.expect({ path, string.find(source, "use(touch) then UDim2.fromOffset(0, 136)", 1, true) == nil })
				.toEqual({ path, true })
		end
	end)

	T.it(
		"trade: the two sides and the warning under them fit the PC body above the footer, a phone scrolls them",
		function()
			local source = fs.readFile("src/client/UI/Screens/TradeWindow.luau")
			local column = assert(tonumber(string.match(source, "local COLUMN = (%d+)")), "COLUMN")
			local stroke = assert(tonumber(string.match(source, "local STROKE = (%d+)")), "STROKE")
			local slot = assert(tonumber(string.match(source, "local SLOT = (%d+)")), "SLOT")
			local perRow = assert(tonumber(string.match(source, "local PER_ROW = (%d+)")), "PER_ROW")
			T.expect(string.find(source, "Scroll = true", 1, true) ~= nil).toBe(true)
			-- review 2026-11-11: a side's frame line is drawn outside it and the window's Scroll clips at its edge, so
			-- the sides stand the line's width in from the scroll's top and left, in a holder that ends past the
			-- bottom line; the warning stands under that
			for _, needle in
				{
					"then STROKE else Theme.Stroke.Thin", -- thick once accepted or changed
					'Text.T(scope, "trade.you"), UDim2.fromOffset(STROKE, STROKE), true, now)',
					-- UI review 4 (2026-12-27): each side half of the body, the next step in one line over them
					"UDim2.new(0.5, SIDE_GAP / 2, 0, STROKE),",
					"Size = UDim2.new(0.5, -SIDE_GAP / 2 - STROKE, 0, rows.height),",
					"local PC: Rows = { slot = SLOT, height = COLUMN,",
					'Name = "Step"',
				}
			do
				T.expect({ needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
			T.expect(stroke >= 3).toBe(true)
			-- the step line (34), the sides and the warning (one 26-px line of Small 17) fit the PC body
			local pc = GearLayout.area({ w = 1920, h = 1080 }, WINDOWS.trade, false, nil, nil, true)
			T.expect(column + 2 * stroke + 34 + 26 <= pc.h).toBe(true)
			T.expect(2 * (perRow * (slot + 6) + 10) + 16 + 2 * stroke <= pc.w).toBe(true)
			-- on a phone the body above the footer is lower than one side, so the sides scroll (and never reach the footer)
			local device = PhoneHud.DEVICES[1]
			local w, h = PhoneHud.area(device)
			local phone = GearLayout.area({ w = w, h = h }, WINDOWS.trade, true, 58 / PhoneHud.SCALE, true, true)
			T.expect(phone.h < column).toBe(true)
			-- so on touch the warning stands in the footer left of the buttons (under the sides it was below the
			-- fold while they stood pinned), at most two lines of Small 17 in the row
			local at = assert(string.find(source, "\t\tFooter = {", 1, true))
			local footer = string.sub(source, at)
			-- UI review 2: with what the player gets and gives, a line of Caption 14 each
			for _, needle in { 'Name = "Deal"', "dealColor, got)", "dealColor, gave)", "use(warning)" } do
				T.expect({ needle, string.find(footer, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
			local accept, confirm = string.match(source, "local ACCEPT, CONFIRM = (%d+), (%d+)")
			local gap = assert(tonumber(string.match(source, "local QUICK_GAP = (%d+)")), "QUICK_GAP")
			-- review 7: the row ends on the sides' edges (the scroll's 4 + 8 px, its 6-px bar and the lines' 2 + 2)
			local buttons = assert(tonumber(accept)) + assert(tonumber(confirm)) + 2 * gap + 22
			for _, lang in { "pl", "en" } do
				local offer = `{Locale.T("trade.summary.items", { n = 12 }, lang)} + 123 456 789 ◉`
				local line = Locale.T("trade.summary.got", { got = offer }, lang)
				T.expect({ lang, TextCaps.width(line, 17) <= pc.w - buttons }).toEqual({ lang, true })
				local long = assert(tonumber(string.match(source, "local DEAL_LONG = (%d+)")), "DEAL_LONG")
				T.expect({ lang, long * 20 * 0.55 <= pc.w - buttons }).toEqual({ lang, true })
				for _, key in { "trade.acceptedMark", "trade.confirmedMark", "trade.status.changed" } do
					local room = assert(tonumber(string.match(source, "local STATE = (%d+)")), "STATE")
					T.expect({ key, TextCaps.width(Locale.T(key, nil, lang), 17) <= room }).toEqual({ key, true })
				end
			end
			for _, case in cases("trade", nil, true) do
				if case.touch then
					for _, lang in { "pl", "en" } do
						for _, key in { "trade.warnEmpty", "trade.warnValue" } do
							local text = Locale.T(key, nil, lang)
							T.expect({ case.name, lang, key, TextCaps.lines(text, 14, case.area.w - buttons) <= 1 })
								.toEqual({ case.name, lang, key, true })
						end
					end
				end
			end
		end
	)

	T.it("a phone's content keeps at least 280 px under a 58-px top bar (the area every phone case uses)", function()
		for _, device in PhoneHud.DEVICES do
			local w, h = PhoneHud.area(device)
			local bar = 58 / PhoneHud.SCALE -- 68.5 virtual px
			local area = GearLayout.area({ w = w, h = h }, WINDOWS.character, true, bar, true)
			T.expect({ device.name, area.h >= 280 }).toEqual({ device.name, true })
			local frame = WindowFrame.rect({ w = w, h = h }, WINDOWS.character, nil, true, bar, true)
			T.expect(area.w).toBe(frame.content.right - frame.content.left)
			T.expect(area.h).toBe(frame.content.bottom - frame.content.top)
		end
	end)

	T.it("the character window: columns from the content width, the backpack 500 wide on every phone", function()
		for _, case in cases("character") do
			local layout = GearLayout.character(case.area, case.touch)
			local rects: { [string]: Rect } = { left = layout.left, backpack = layout.backpack }
			if layout.right then
				rects.right = layout.right
			end
			check(case, rects)
			T.expect({ case.name, layout.backpack.right - layout.backpack.left }).toEqual({ case.name, 500 })
			if not case.touch then
				T.expect({ case.name, layout.wide }).toEqual({ case.name, true })
			end
		end
	end)

	T.it("the backpack: the grid between the filters and the actions, 2 slot rows on a phone, 5 on PC", function()
		-- both homes of BackpackPanel: the companion window ("inventory", next to a service) and the character
		-- window's backpack column; on touch both take 56-px slots (the panel's own default there)
		local function backpackCases(): { Case }
			local out = cases("inventory")
			for _, case in cases("character") do
				local column = GearLayout.character(case.area, case.touch).backpack
				table.insert(out, {
					name = `{case.name} backpack column`,
					area = { w = column.right - column.left, h = column.bottom - column.top },
					touch = case.touch,
				})
			end
			return out
		end
		for _, case in backpackCases() do
			local slot = if case.touch then GearLayout.BACKPACK.touchSlot else GearLayout.BACKPACK.slot
			for _, hinted in { false, true } do
				for _, paged in { false, true } do
					local b = GearLayout.backpack(case.area, slot, hinted, case.touch, paged)
					local rects: { [string]: Rect } =
						{ header = b.header, tabs = b.tabs, grid = b.grid, actions = b.actions }
					if b.hint then
						rects.hint = b.hint
					end
					if b.pages then
						rects.pages = b.pages
					end
					T.expect({ case.name, paged, b.pages ~= nil }).toEqual({ case.name, paged, paged })
					check(case, rects)
					inFooter(case, "actions", b.actions)
					T.expect({ case.name, hinted, b.rows >= (if case.touch then 2 else 5) })
						.toEqual({ case.name, hinted, true })
					-- audit 2026-12-15 (pages of 42): a page is 6 rows of 7, so the grid keeps 7 columns beside the page
					-- tabs, and on PC a whole page shows without scrolling
					T.expect({ case.name, paged, b.columns }).toEqual({ case.name, paged, BackpackPages.COLUMNS })
					if not case.touch then
						T.expect({ case.name, hinted, b.rows >= BackpackPages.PAGE / BackpackPages.COLUMNS })
							.toEqual({ case.name, hinted, true })
					end
					if b.pages then
						-- the page tabs are touch targets wide
						T.expect(b.pages.right - b.pages.left >= GearLayout.TOUCH).toBe(true)
					end
					-- the grid really holds those rows (its padding and the gaps between them)
					local B = GearLayout.BACKPACK
					T.expect({
						case.name,
						hinted,
						b.grid.bottom - b.grid.top >= 4 + b.rows * slot + (b.rows - 1) * B.gap,
					}).toEqual({ case.name, hinted, true })
					if case.touch then
						-- the sort button (the header's height) and the action buttons are touch targets
						T.expect({ case.name, b.header.bottom - b.header.top, b.actions.bottom - b.actions.top })
							.toEqual({ case.name, GearLayout.TOUCH, GearLayout.TOUCH })
					end
				end
			end
		end
	end)

	T.it(
		"skill details: at least 260 px on a phone (one bar), the PC panel's buttons pinned under the lines",
		function()
			for _, case in cases("skills") do
				if case.touch then
					-- the sheet covers the content and the window's bottom padding down to SHEET_EDGE
					local over = GearLayout.sheetOverhang(true)
					T.expect(over).toBe(WindowFrame.PADDING_COMPACT - GearLayout.SHEET_EDGE)
					local area = { w = case.area.w, h = case.area.h + over }
					local own: Case = { name = `{case.name} sheet`, area = area, touch = true }
					local sheet = GearLayout.skillSheet(area)
					check(own, { body = sheet.body, bar = sheet.bar })
					inFooter(own, "bar", sheet.bar)
					T.expect({ case.name, sheet.body.bottom - sheet.body.top >= GearLayout.MIN_DETAILS })
						.toEqual({ case.name, true })
					T.expect({ case.name, sheet.bar.bottom - sheet.bar.top >= GearLayout.TOUCH })
						.toEqual({ case.name, true })
				else
					-- the right panel inside its padding, under the header and the tabs, next to the tree
					local panel = GearLayout.skillPanelArea(case.area)
					local inner: Case = { name = case.name, area = panel, touch = false }
					for _, rows in { 1, 2 } do
						for _, preview in { false, true } do
							local p = GearLayout.skillPanel(panel, rows, preview)
							local rects: { [string]: Rect } =
								{ lines = p.lines, reason = p.reason, buttons = p.buttons }
							if p.preview then
								rects.preview = p.preview
							end
							check(inner, rects)
							inFooter(inner, "buttons", p.buttons, rows)
							-- the tightest case, the preview open over two rows of buttons, keeps 142 px of lines
							T.expect({ case.name, rows, preview, p.lines.bottom - p.lines.top >= 140 })
								.toEqual({ case.name, rows, preview, true })
						end
					end
				end
			end
		end
	)

	T.it("the PC directions header fits every direction, its points whole; the capstone under the switch", function()
		local header = fs.readFile("src/client/UI/Screens/SkillsWindow/Header.luau")
		local setW = assert(tonumber(string.match(header, "local SET_W = (%d+)")))
		local gap = assert(tonumber(string.match(header, "Padding = UDim.new%(0, if touch then %d+ else (%d+)%)")))
		local options = assert(tonumber(string.match(header, "local OPTIONS_W = (%d+)")))
		local infoTip =
			assert(tonumber(string.match(fs.readFile("src/client/UI/Components/InfoTip.luau"), "DEFAULT_SIZE = (%d+)")))
		-- Components/BuildSetSwitch: two buttons; "Opcje" at the row's end
		local switch = 2 * setW + theme("Theme.Padding").Small + gap + options
		local width = cases("skills")[1].area.w -- the PC content of the 920-px window
		for _, lang in { "pl", "en" } do
			local points = TextCaps.width(Locale.T("paths.points", { n = 88 }, lang), 17)
			-- "Prowadzi: brak" has its rule behind an (i)
			local worst = TextCaps.width(Locale.T("skills.tree.leadingNone", nil, lang), 17) + gap + infoTip
			local name = "none"
			for _, path in PathData.list do
				local text = Locale.T("skills.tree.leading", { name = Locale.T(path.nameKey, nil, lang) }, lang)
				if TextCaps.width(text, 17) > worst then
					worst, name = TextCaps.width(text, 17), path.id
				end
			end
			T.expect({ lang, name, switch + gap + points + gap + worst <= width }).toEqual({ lang, name, true })
		end
		-- the points label never shrinks (its number stays), the capstone stands under the switch (PathTab)
		T.expect(string.find(header, "if whole then nil else", 1, true) ~= nil).toBe(true)
		T.expect(string.find(header, "skills.tree.capstone", 1, true) == nil).toBe(true)
		local tab = fs.readFile("src/client/UI/Screens/SkillsWindow/PathTab.luau")
		-- after the end of the phone's own block (the leading direction under the switch)
		local touchAt =
			assert(string.find(tab, "if touch then\n\t\t\t-- owner 2026-11-10 (UI plan): the short", 1, true))
		local touchEnd = assert(string.find(tab, "\n\t\tend\n", touchAt, true))
		local capstoneAt = assert(string.find(tab, '"skills.tree.capstone"', 1, true))
		T.expect(capstoneAt > touchEnd).toBe(true)
	end)

	T.it("the folded 'Koszt i odnowienie' line fits the PC panel: cost and cooldown, no range", function()
		-- review 2026-11-10: with the range (and the cooldown's reduction) the line ran past the panel for every skill
		-- with a range. The summary row of a Section in the panel's lines: the panel, less the lines' scroll pad (8)
		-- and the row's paddings (4, the arrow 18 and 6 on the left; 4 on the right, 8 after the text), Small 17.
		local panel = GearLayout.skillPanelArea(GearLayout.area({ w = 1920, h = 1080 }, WINDOWS.skills, false))
		local room = panel.w - 8 - (4 + 18 + 6) - 4 - 8
		T.expect(room).toBe(278)
		local checked = 0
		for _, lang in { "pl", "en" } do
			for id, def in SkillData.byId do
				for rank = 1, math.max(1, def.maxLevel) do
					-- what SkillInfo.costSummary builds: the cost (a beam's drain per tick, else the resource rounded
					-- up, at the first and the last level) and the cooldown after 0, half and all of the reduction cap
					local costs: { string } = {}
					if def.type == "beam" then
						local drain = Skills.valueAt(def, "drain", rank)
						table.insert(
							costs,
							Locale.T("skills.cost.drain", { drain = math.floor(drain * 10 + 0.5) / 10 }, lang)
						)
					elseif def.resource then
						for _, level in { 1, Config.MaxLevel } do
							local cost = Skills.cost(def, rank, level, def.class)
							if cost > 0 then
								local text = { cost = math.ceil(cost - 1e-6) }
								table.insert(costs, Locale.T(`skills.cost.{def.resource}`, text, lang))
							end
						end
					end
					local cooldowns: { string } = {}
					for _, cdr in { 0, Combat.cdrCap / 2, Combat.cdrCap } do
						local shown = math.floor(Skills.cooldown(def, rank, cdr) * 10 + 0.5) / 10
						if shown > 0 then
							table.insert(cooldowns, Locale.T("skills.cooldown.short", { cooldown = shown }, lang))
						end
					end
					for _, cost in if #costs > 0 then costs else { "" } do
						for _, cooldown in if #cooldowns > 0 then cooldowns else { "" } do
							local text = if cost ~= "" and cooldown ~= ""
								then `{cost} · {cooldown}`
								else cost .. cooldown
							local ok, why = TextCaps.check("sectionSummary", text)
							T.expect({ lang, id, text, ok, why }).toEqual({ lang, id, text, true, nil })
							T.expect({ lang, id, text, TextCaps.width(text, 17) <= room })
								.toEqual({ lang, id, text, true })
							checked += 1
						end
					end
				end
			end
		end
		T.expect(checked > 1000).toBe(true)
		-- the window folds to that line; the range stays in the open section's cost line
		local info = fs.readFile("src/client/UI/SkillInfo.luau")
		local summary = assert(string.match(info, "function SkillInfo%.costSummary(.-)\nend\n"))
		T.expect(string.find(summary, "skills.range", 1, true)).toBeNil()
		T.expect(string.find(summary, "skills.cooldownReduced", 1, true)).toBeNil()
		T.expect(string.find(summary, '"skills.cooldown.short"', 1, true) ~= nil).toBe(true)
		local details = fs.readFile("src/client/UI/Screens/SkillsWindow/Details.luau")
		T.expect(
			string.find(details, "Summary = if hasCost then SkillInfo.costSummary(use, skill, shown)", 1, true) ~= nil
		)
			.toBe(true)
	end)

	T.it("the PC details panel's geometry is the skills window's own (tree, header, tabs, padding)", function()
		local function number(path: string, pattern: string): number?
			return tonumber(string.match(fs.readFile(path), pattern))
		end
		local dir = "src/client/UI/Screens/SkillsWindow/"
		local S = GearLayout.SKILL
		T.expect(number(`{dir}PathTab.luau`, "PathTab%.LIST_WIDTH = (%d+)")).toBe(S.tree)
		local header = number(`{dir}Header.luau`, "Header%.HEIGHT = (%d+)")
		local tabs = number(`{dir}TabBar.luau`, "TabBar%.HEIGHT = (%d+)")
		T.expect((header or 0) + 6 + (tabs or 0) + 6).toBe(S.top)
		local window = fs.readFile(`{dir}init.luau`)
		for _, needle in
			{ "GearLayout.skillPanelArea(", "GearLayout.SKILL.tree + GearLayout.SKILL.gutter", "GearLayout.SKILL.pad" }
		do
			T.expect({ needle, string.find(window, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
		T.expect(string.find(window, "Header.HEIGHT + 6 + TabBar.HEIGHT + 6", 1, true) ~= nil).toBe(true)
		-- and the phone sheet reaches over the window's padding by sheetOverhang
		local sheet = fs.readFile(`{dir}Sheet.luau`)
		T.expect(string.find(sheet, "GearLayout.sheetOverhang(", 1, true) ~= nil).toBe(true)
	end)

	T.it(
		"the blacksmith's upgrade: 'Ulepsz' in the footer, the middle scrolls between the item and the result",
		function()
			for _, case in cases("blacksmith", GearLayout.tabsTop(true), true) do
				local u = GearLayout.smithUpgrade(case.area)
				check(case, { list = u.list, slot = u.slot, middle = u.middle, result = u.result })
				check(case, { list = u.list, anvil = u.anvil })
				-- "Ulepsz" in the footer row, under the anvil
				footerRow(case, { button = u.button }, { "button" })
				T.expect({ case.name, u.button.left, u.button.right })
					.toEqual({ case.name, u.anvil.left, u.anvil.right })
				-- the item, the middle and the result inside the anvil's panel
				local inner: Case = {
					name = case.name,
					area = { w = u.anvil.right - u.anvil.left, h = u.anvil.bottom - u.anvil.top },
					touch = case.touch,
				}
				local function local_(r: Rect): Rect
					return {
						left = r.left - u.anvil.left,
						top = r.top - u.anvil.top,
						right = r.right - u.anvil.left,
						bottom = r.bottom - u.anvil.top,
					}
				end
				check(inner, { slot = local_(u.slot), middle = local_(u.middle), result = local_(u.result) })
				T.expect({ case.name, u.middle.bottom - u.middle.top >= GearLayout.SMITH.minMiddle })
					.toEqual({ case.name, true })
				if not case.touch then
					T.expect({ case.name, u.row }).toEqual({ case.name, false }) -- PC: the item above the middle
				end
			end
		end
	)

	T.it("the blacksmith's crafting: two recipe rows on a phone (compact when low), every text one line", function()
		-- review 2026-11-11: under Roblox's 58-px bar the 70-px rows left 1.8 recipes in sight on a phone, and the
		-- longest prices (gold and three materials) took two lines in a row on a 667-px phone
		local C = GearLayout.CRAFT
		-- a row's longest texts: a recipe's name (Body 20), its gold (Body 20) and its materials (Small 17) with
		-- counts in the hundreds
		local names: { string } = {}
		local materials: { number } = {}
		local dearest = 0
		for _, recipe in Crafting.list do
			dearest = math.max(dearest, recipe.gold)
			for _, lang in { "pl", "en" } do
				table.insert(names, ItemName.get(lang, recipe.item, nil, recipe.el))
				-- 2026-12-10: the materials are chips (a small slot and "have/need"); the row's width of them
				-- 2026-12-11: a chip as wide as its text (up to four chips, Legendary / Mythic)
				local w = 0
				for i, material in recipe.materials do
					local text = TextCaps.width(`999/{material.n}`, 17)
					T.expect(text <= C.chipText + 4).toBe(true)
					w += C.chipIcon + 3 + text + (if i > 1 then C.chipGap else 0)
				end
				table.insert(materials, w)
			end
		end
		-- UI review 4 (2026-12-27): the gold stands in the button, beside the word (Small 17: the coin 21 + 4)
		for _, word in { "Wykuj", "Forge" } do
			local need = TextCaps.width(word, 17) + TextCaps.width(Format.number(dearest), 17) + 21 + 4 + 4 * 6
			T.expect({ word, need <= C.forge }).toEqual({ word, true })
		end
		for _, case in cases("blacksmith", GearLayout.tabsTop(true), true) do
			local c = GearLayout.smithCraft(case.area)
			check(case, { list = c.list })
			T.expect({ case.name, c.list.top }).toEqual({ case.name, 0 })
			-- HUD R02 (owner 2026-12-15: smaller windows, the list scrolls): 4 rows on PC in the L window (was 5)
			T.expect({ case.name, c.rows >= (if case.touch then 2 else 4) }).toEqual({ case.name, true })
			local h = c.list.bottom - c.list.top
			T.expect({ case.name, c.rows * c.row + (c.rows - 1) * C.gap <= h }).toEqual({ case.name, true })
			-- the full rows wherever two of them fit
			T.expect({ case.name, c.compact }).toEqual({ case.name, h < 2 * C.row + C.gap })
			T.expect({ case.name, c.row, c.icon }).toEqual({
				case.name,
				if c.compact then C.compactRow else C.row,
				if c.compact then C.compactIcon else C.icon,
			})
			for _, name in names do
				T.expect({ case.name, name, TextCaps.width(name, 20) <= c.name }).toEqual({ case.name, name, true })
			end
			for _, w in materials do
				T.expect({ case.name, w <= c.text }).toEqual({ case.name, true })
			end
		end
		-- a row from its top (3 compact, else 6): the name 26 high, 2 px, the materials (one line of 17 is 20 high);
		-- the item and the touch-sized "Wykuj" of a compact row with the same 7-px edge as the full row's
		T.expect(C.compactRow - 2 * 3 - 28 >= 20).toBe(true)
		T.expect(C.row - 2 * 6 - 28 >= 20).toBe(true)
		T.expect(C.compactRow - C.compactIcon).toBe(C.row - C.icon)
		T.expect(C.compactRow >= GearLayout.TOUCH + 2 * 6).toBe(true)
		local source = fs.readFile("src/client/UI/Screens/BlacksmithWindow/Craft.luau")
		for _, needle in
			{
				"GearLayout.smithCraft(use(view.size) or AREA_PC)",
				"local pad = (L.row - L.icon) / 2",
				"local right = C.forge + 2 * C.edge",
				"local top = if L.compact then 3 else 6",
				"Size = UDim2.new(1, 0, 0, L.row),",
				"Size = L.icon,",
				"Position = UDim2.fromOffset(L.x, top),",
				"Position = UDim2.fromOffset(L.x, top + 28),",
				"Size = UDim2.new(1, -(L.x + right), 0, L.row - 2 * top - 28),",
				"Position = UDim2.new(1, -C.edge, 0.5, 0),",
				"Size = UDim2.fromOffset(C.forge, if L.compact then GearLayout.TOUCH else C.button),",
				-- the list under the slot tabs (smithCraft's list.top)
				"return UDim2.fromOffset(0, use(layout).list.top)",
				"Padding = UDim.new(0, GearLayout.CRAFT.gap),",
				"PaddingRight = UDim.new(0, GearLayout.CRAFT.inset)",
			}
		do
			T.expect({ needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
		-- the gold left the materials' line for the name's
		T.expect(string.find(source, "local parts = { `{Format.number(", 1, true)).toBe(nil)
	end)

	T.it("the anvil tabs: why the pinned button is greyed out, else its price, stands left of it", function()
		-- review 2026-11-11: the reason was the last line of the anvil's scroll and the price stood under the 150-px
		-- results, both below the fold on PC and on every phone while the button stood pinned in the footer.
		-- Picker.status puts either first in the footer row, Small 17 in at most two lines of the 52-px row.
		local gap = theme("Theme.Padding").Small -- the footer row's UIListLayout padding (Components/Window)
		local picker = fs.readFile("src/client/UI/Screens/BlacksmithWindow/Picker.luau")
		T.expect(string.find(picker, "function Picker.status(", 1, true) ~= nil).toBe(true)
		T.expect(string.find(picker, "UDim2.new(1, -use(props.Inset), 1, 0)", 1, true) ~= nil).toBe(true)
		T.expect(string.find(picker, "TextSize = Theme.TextSize.Small", 1, true) ~= nil).toBe(true)
		-- the price as Picker.price writes it: the gold, then each material with how many it takes
		T.expect(string.find(picker, "{Format.number(cost.gold)}", 1, true) ~= nil).toBe(true)
		T.expect(string.find(picker, "{ItemText.get(use, material.id)} ×{material.n}", 1, true) ~= nil).toBe(true)
		-- 2026-12-24: the coin before it is a picture (Components/LeadIcon), so the text has COIN less room
		local COIN = 17 + 4 + 4
		T.expect(string.find(picker, 'Currency = "gold"', 1, true) ~= nil).toBe(true)
		local function price(lang: string, cost: { gold: number, materials: { { id: string, n: number } } }): string
			local parts = { Format.number(cost.gold) }
			for _, material in cost.materials do
				table.insert(parts, `{ItemName.get(lang, material.id)} ×{material.n}`)
			end
			return table.concat(parts, "  ")
		end
		-- the text keys a block of source returns (a view's `refusal` and `blocker`, a Logic check)
		local function keys(source: string, pattern: string, into: { [string]: boolean })
			local block = assert(string.match(source, pattern), pattern)
			for key in string.gmatch(block, '"([%a]+%.[%w%.]+)"') do
				into[key] = true
			end
		end
		local function logic(name: string): string
			return fs.readFile(`src/shared/Logic/{name}.luau`)
		end
		-- the dearest attempt of each rarity: the last item level, the growth at its cap
		local function dearest(pay: (any) -> { gold: number, materials: { { id: string, n: number } } }): { any }
			local out = {}
			for rarity = Rarities.COMMON, Rarities.MAX do
				table.insert(
					out,
					pay({ id = "probe", ilvl = Config.MaxLevel, rarity = rarity, bonuses = {}, rr = { n = 99 } })
				)
			end
			return out
		end
		local tabs = {
			{
				view = "Reroll",
				buttons = 2,
				inset = "Inset = 2 * (FOOTER_BUTTON + Theme.Padding.Small),",
				logic = { { "Reroll", "function Reroll%.eligible(.-)\nend\n" } },
				costs = dearest(Reroll.payment),
			},
			{
				view = "Effect",
				buttons = 1,
				inset = "Inset = FOOTER_BUTTON + Theme.Padding.Small,",
				logic = { { "EffectReroll", "function EffectReroll%.eligible(.-)\nend\n" } },
				costs = dearest(EffectReroll.payment),
			},
		}
		local checked = 0
		for _, tab in tabs do
			local path = `src/client/UI/Screens/BlacksmithWindow/{tab.view}.luau`
			local source = fs.readFile(path)
			local at = assert(string.find(source, "\t\tFooter = {", 1, true), path)
			local anvil, footer = string.sub(source, 1, at), string.sub(source, at)
			-- the footer's line reads the same `blocker` the button greys out with; the anvil no longer shows it
			for _, needle in
				{ "Picker.status(scope, {", "Reason = blocker,", "Picker.price(use, use(cost))", tab.inset }
			do
				T.expect({ path, needle, string.find(footer, needle, 1, true) ~= nil }).toEqual({ path, needle, true })
			end
			T.expect({ path, string.find(anvil, "use(blocker)", 1, true) == nil }).toEqual({ path, true })
			-- the main button never hides, so the row is never an empty strip; an item it refuses greys it out
			local primary = assert(string.match(footer, 'Variant = "primary",(.-)OnClick'), path)
			T.expect({ path, string.find(primary, "Visible", 1, true) == nil }).toEqual({ path, true })
			T.expect({ path, string.find(primary, "use(blocker) ~= nil", 1, true) ~= nil }).toEqual({ path, true })
			local reasons: { [string]: boolean } = {}
			keys(source, "local refusal = scope:Computed(.-)\n\tend%)", reasons)
			keys(source, "local blocker = scope:Computed(.-)\n\tend%)", reasons)
			for _, entry in tab.logic do
				keys(logic(entry[1]), entry[2], reasons)
			end
			-- an item the tab refuses is a reason too (it left the button enabled with no cost)
			local blocker = assert(string.match(source, "local blocker = scope:Computed(.-)\n\tend%)"))
			T.expect({ path, string.find(blocker, "use(refusal)", 1, true) ~= nil }).toEqual({ path, true })
			local button = assert(tonumber(string.match(source, "local FOOTER_BUTTON = (%d+)")), path)
			for _, case in cases("blacksmith", GearLayout.tabsTop(true), true) do
				local room = case.area.w - tab.buttons * (button + gap)
				T.expect({ case.name, tab.view, room >= 200 }).toEqual({ case.name, tab.view, true })
				for _, lang in { "pl", "en" } do
					local texts: { string } = {}
					for key in reasons do
						local text = Locale.T(key, nil, lang)
						T.expect({ lang, key, text ~= key }).toEqual({ lang, key, true })
						table.insert(texts, text)
					end
					for _, cost in tab.costs do
						local text = price(lang, cost)
						T.expect({ case.name, lang, text, TextCaps.lines(text, 17, room - COIN) <= 2 })
							.toEqual({ case.name, lang, text, true })
						checked += 1
					end
					for _, text in texts do
						T.expect({ case.name, lang, text, TextCaps.lines(text, 17, room) <= 2 })
							.toEqual({ case.name, lang, text, true })
						checked += 1
					end
				end
			end
		end
		T.expect(checked > 300).toBe(true)
	end)

	T.it("the auction: 'Wystaw' and 'Szukaj' in the footer, the form and the filters scroll above them", function()
		for _, case in cases("auction", GearLayout.tabsTop(), true) do
			local sell = GearLayout.auctionSell(case.area)
			check(case, { items = sell.items, form = sell.form })
			footerRow(case, { button = sell.button }, { "button" })
			T.expect({ case.name, sell.button.left, sell.button.right })
				.toEqual({ case.name, sell.form.left, sell.form.right })
			local browse = GearLayout.auctionBrowse(case.area)
			check(case, { bar = browse.bar, search = browse.search, results = browse.results })
			-- Auction v2 (P4): the chip strip is a touch target high and the results take the view's whole width
			T.expect({ case.name, browse.bar.bottom - browse.bar.top >= GearLayout.TOUCH }).toEqual({ case.name, true })
			T.expect({ case.name, browse.results.right - browse.results.left }).toEqual({ case.name, case.area.w })
			-- the pager (two page buttons and the page line between them) in the footer row
			footerRow(case, { pager = browse.pager }, { "pager" })
			local line = browse.pager.right - browse.pager.left - 2 * (GearLayout.BROWSE.pageButton + 10)
			T.expect({ case.name, line >= 200 }).toEqual({ case.name, true })
			-- review 2026-11-11: the page line wraps between ◀ and ▶ (it ran under them on a 667x375 phone), two lines
			-- of Small 17 at most in the row
			for _, lang in { "pl", "en" } do
				local texts = {
					Locale.T("auction.hint", nil, lang),
					Locale.T("auction.loading", nil, lang),
					Locale.T("auction.page", { page = 999, pages = 999, total = Format.number(99999) }, lang),
					Locale.T("auction.page.more", { page = 999, pages = 999, total = Format.number(99999) }, lang),
				}
				for _, text in texts do
					T.expect({ case.name, lang, text, TextCaps.lines(text, 17, line) <= 2 })
						.toEqual({ case.name, lang, text, true })
				end
			end
			T.expect({ case.name, browse.results.bottom - browse.results.top >= 2 * GearLayout.TOUCH })
				.toEqual({ case.name, true })
		end
		-- the page line between the page buttons wraps
		local source = fs.readFile("src/client/UI/Screens/AuctionWindow/Browse.luau")
		local pager = assert(string.match(source, "%(GearLayout%.BROWSE%.pageButton %+ 10%), 1, 0%),(.-)Text = "))
		T.expect(string.find(pager, "TextWrapped = true,", 1, true) ~= nil).toBe(true)
	end)

	T.it(
		"the alchemist: the queue scrolls with 2 rows on a phone and 5 on PC, 'Odbierz wszystko' in the footer",
		function()
			for _, case in cases("alchemy", nil, true) do
				local a = GearLayout.alchemy(case.area)
				check(case, { recipes = a.recipes, title = a.title, queue = a.queue })
				footerRow(case, { collect = a.collect }, { "collect" })
				T.expect({ case.name, a.collect.left, a.collect.right })
					.toEqual({ case.name, a.queue.left, a.queue.right })
				-- the orders are ListRow `Tall` rows: whole rows in the queue, 2 on a phone and 5 on PC
				T.expect({ case.name, a.rows >= (if case.touch then 2 else 5) }).toEqual({ case.name, true })
				local queueH = a.queue.bottom - a.queue.top
				T.expect({ case.name, a.rows * GearLayout.ROW_TALL + (a.rows - 1) * GearLayout.ALCHEMY.gap <= queueH })
					.toEqual({ case.name, true })
			end
		end
	)

	T.it(
		"the alchemist's queue: the orders' names read apart, a wide one leaves the recipes their two lines",
		function()
			-- review 2026-11-11: at Body 20 in the 270-px queue every blessing read "Błogosławieństw…"
			local A = GearLayout.ALCHEMY
			local padding = theme("Theme.Padding")
			-- what a one-line label (TextTruncate.AtEnd) shows of `text`: the longest start that fits with "…"
			local function shown(text: string, size: number, width: number): string
				if TextCaps.width(text, size) <= width then
					return text
				end
				local out, used = "", TextCaps.width("…", size)
				for _, code in utf8.codes(text) do
					local ch = utf8.char(code)
					used += TextCaps.width(ch, size)
					if used > width then
						break
					end
					out ..= ch
				end
				return out .. "…"
			end
			-- ALCH-1 (audit P8): a recipe row's ingredient chips (the item's slot, `icon` wide, 3 px, "have/need" with have at most
			-- need, Small 17, chipGap apart) for the largest order the recipe takes
			local function chipsWidth(recipe: Recipes.Recipe, icon: number): number
				local C = GearLayout.ALCHEMY
				local n = Recipes.orderSize(recipe, Recipes.ORDER_SIZES[#Recipes.ORDER_SIZES])
				local width = 0
				for i, ingredient in recipe.ingredients do
					local need = Format.number(ingredient.n * n)
					width += icon + 3 + TextCaps.width(`{need}/{need}`, 17) + (if i > 1 then C.chipGap else 0)
				end
				return width
			end
			for _, case in cases("alchemy", nil, true) do
				local a = GearLayout.alchemy(case.area)
				local queue = a.queue.right - a.queue.left
				local wide = queue == A.wide
				T.expect({ case.name, wide or queue == A.queue }).toEqual({ case.name, true })
				if not case.touch then
					T.expect({ case.name, wide }).toEqual({ case.name, true })
				end
				-- an order's name: the queue's 8 px for its scroll bar, the row's inset (the 44-px icon and 4, ListRow's
				-- padding and bar) and ListRow's right padding
				local text = queue - 8 - (44 + 4 + padding.Small + 4) - padding.Small
				for _, lang in { "pl", "en" } do
					local seen: { [string]: string } = {}
					for _, recipe in Recipes.list do
						-- every order's name reads apart in every queue (final UI review 2026-11-11: the four resistance
						-- elixirs read "Eliksir Odporności …" in a phone's; their short queue name shows whole)
						local elixir = recipe.group == "elixir" or recipe.short == true
						local name = if elixir
							then Locale.T(`alchemy.queue.{recipe.id}`, nil, lang)
							else ItemName.get(lang, recipe.result.id)
						local v = shown(name, 17, text)
						T.expect({ case.name, lang, name, (seen[v] or name) == name })
							.toEqual({ case.name, lang, name, true })
						seen[v] = name
						if elixir then
							T.expect({ case.name, lang, name, v == name }).toEqual({ case.name, lang, name, true })
						end
					end
				end
				-- ALCH-1: every recipe's chips keep one line in its row (the list's width less its scroll bar's padding and
				-- the frame's room), at the largest order size, and the time beside the name stays whole
				local row =
					GearLayout.alchemyRow(a.recipes.right - a.recipes.left - A.inset - theme("Theme.Stroke").Room)
				T.expect({ case.name, row.name > 0 }).toEqual({ case.name, true })
				T.expect({ case.name, TextCaps.width("⌛ 6:00:00", 17) <= A.time }).toEqual({ case.name, true })
				for _, recipe in Recipes.list do
					T.expect(chipsWidth(recipe, A.chipIcon) <= A.chipRoom).toBe(true)
					T.expect({ case.name, recipe.id, chipsWidth(recipe, row.chip) <= row.chips })
						.toEqual({ case.name, recipe.id, true })
				end
				-- Ysolde's tiles, pills and row fit the recipes' height
				local bless = GearLayout.alchemyBless({ w = a.recipes.right - a.recipes.left, h = case.area.h })
				T.expect({ case.name, bless.row.bottom <= case.area.h }).toEqual({ case.name, true })
				T.expect(bless.pills.bottom - bless.pills.top >= 44).toBe(true)
				-- PC: the ingredients one in a line; a phone: three chips at the largest order in the row
				if not case.touch then
					T.expect(bless.tall).toBe(true)
				end
				T.expect(bless.chip >= A.chipIcon).toBe(true)
				if not bless.tall then
					local pad = A.tallPad
					for _, recipe in Recipes.list do
						if recipe.group == "blessing" then
							T.expect(#recipe.ingredients <= 3).toBe(true)
							local room = a.recipes.right - a.recipes.left - pad - A.icon - 12 - 4
							T.expect({ case.name, recipe.id, chipsWidth(recipe, bless.chip) <= room })
								.toEqual({ case.name, recipe.id, true })
						end
					end
				end
				-- "Zleć" with its price beside the order sizes
				T.expect({ case.name, a.sizes.right + GearLayout.GAP + A.orderPrice <= a.recipes.right })
					.toEqual({ case.name, true })
				-- the order sizes and "Tylko gotowe" stand left of "Odbierz wszystko" in the footer row
				footerRow(case, { sizes = a.sizes, filter = a.filter, collect = a.collect }, { "sizes", "filter" })
			end
			local source = fs.readFile("src/client/UI/Screens/AlchemyWindow.luau")
			local _, dense = string.gsub(source, "Tall = true,%s+Dense = true,", "")
			T.expect(dense).toBe(2)
			-- the queue names: every elixir recipe has one in both languages; the order's icon (its tooltip) keeps the
			-- item's full name
			local pl = require("../src/shared/Data/Localization/pl") :: any
			local en = require("../src/shared/Data/Localization/en") :: any
			local elixirs = 0
			for _, recipe in Recipes.list do
				if recipe.group == "elixir" then
					elixirs += 1
					local key = `alchemy.queue.{recipe.id}`
					T.expect({ key, type(pl[key]), type(en[key]) }).toEqual({ key, "string", "string" })
				end
			end
			T.expect(elixirs).toBe(4)
			for _, needle in
				{
					"then Text.get(use, `alchemy.queue.{recipe.id}`)",
					"else ItemText.get(use, recipe.result.id)",
					"Text = orderName(use, recipe),",
					"SlotId = `view:queue:{index}`,",
				}
			do
				T.expect({ needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
			for _, needle in
				{
					"local ICON = 44",
					"Inset = ICON + 4,",
					"local R = GearLayout.alchemyRow(ctx.width)",
					"width = recipes.right - recipes.left - GearLayout.ALCHEMY.inset - Theme.Stroke.Room,",
					"Size = UDim2.fromOffset(R.chips, height - 36 - pad),",
					'scope:New("UIPadding")({ PaddingRight = UDim.new(0, 8) }),',
					"PaddingRight = UDim.new(0, GearLayout.ALCHEMY.inset),",
				}
			do
				T.expect({ needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
			local row = fs.readFile("src/client/UI/Components/ListRow.luau")
			for _, needle in
				{
					"local BAR = 4",
					"local inset = (props.Inset or 0) + Theme.Padding.Small + BAR",
					"local rightInset = (props.RightInset or 0) + Theme.Padding.Small",
					"TextSize = if props.Dense then Theme.TextSize.Small else Theme.TextSize.Body,",
				}
			do
				T.expect({ needle, string.find(row, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
		end
	)

	T.it("the alchemist's group tabs and the backpack's filters fit their strip, pl and en, PC and phones", function()
		-- Components/Tabs takes less padding, then the smaller text (WindowFrame.tabFit) and past that scrolls sideways;
		-- these rows fit before that, "Błogosławieństwa" (a glossary term past the tab cap, TextCaps.TERMS) included
		local function fits(case: Case, keys: { string }, width: number)
			for _, lang in { "pl", "en" } do
				local labels = {}
				for _, key in keys do
					table.insert(labels, Locale.T(key, nil, lang))
				end
				local fit = WindowFrame.tabFit(labels, width - 2 * WindowFrame.TAB_EDGE)
				T.expect({ case.name, lang, fit.scroll }).toEqual({ case.name, lang, false })
			end
		end
		-- ALCH-1: every alchemist's own tabs (Data/Recipes.NPC_GROUPS)
		for _, groupIds in Recipes.NPC_GROUPS do
			local keys = {}
			for _, id in groupIds do
				table.insert(keys, `alchemy.group.{id}`)
			end
			for _, case in cases("alchemy", nil, true) do
				local recipes = GearLayout.alchemy(case.area).recipes
				fits(case, keys, recipes.right - recipes.left)
			end
		end
		local filters = {
			"inventory.filter.all",
			"inventory.filter.equipment",
			"inventory.filter.materials",
			"inventory.filter.consumables",
		}
		for _, case in cases("inventory") do
			fits(case, filters, case.area.w)
		end
		for _, case in cases("character") do
			local column = GearLayout.character(case.area, case.touch).backpack
			fits(case, filters, column.right - column.left)
		end
		-- the alchemist's strip is Components/Tabs right above its list
		local alchemy = fs.readFile("src/client/UI/Screens/AlchemyWindow.luau")
		T.expect(
			string.find(
				alchemy,
				"table.insert(tabs, { id = id :: string, label = Text.T(scope, `alchemy.group.{id}`) })",
				1,
				true
			) ~= nil
		).toBe(true)
	end)

	T.it("the wardrobe's set tile: up to 172 px, never under the shelf's tile, a taller one too", function()
		T.expect(GearLayout.wardrobeSetHeight(150, 130)).toBe(150)
		T.expect(GearLayout.wardrobeSetHeight(400, 130)).toBe(172)
		T.expect(GearLayout.wardrobeSetHeight(90, 130)).toBe(130)
		T.expect(GearLayout.wardrobeSetHeight(400, 199)).toBe(199) -- threw: a clamp from 199 to 172
		-- the real PC tile is such a one (the shelf of sets is built there too, hidden)
		local pc = GearLayout.wardrobe({ w = 1200, h = 700 }, false, false)
		T.expect(GearLayout.wardrobeSetHeight(pc.shelf.bottom - pc.shelf.top, pc.tile.h) >= pc.tile.h).toBe(true)
		T.expect(pc.tile.h > GearLayout.WARDROBE.setMax).toBe(true)
	end)

	T.it("the wardrobe: two full rows on PC, a row and a part of the next on a phone, the sets in view", function()
		local W = GearLayout.WARDROBE
		-- under the title band, the window's whole width (it lays out the wood round the board too)
		type Screen = { name: string, area: Size, touch: boolean, compact: boolean }
		local frame = WindowFrame.WARDROBE
		local screens: { Screen } = {
			{ name = "PC", area = { w = frame.w, h = frame.h - WindowFrame.HEADER }, touch = false, compact = false },
			{ name = "tablet", area = { w = 1210, h = 850 }, touch = true, compact = false }, -- 1024 x 768
		}
		for _, device in PhoneHud.DEVICES do
			local w, h = PhoneHud.area(device)
			for _, bar in BARS do
				table.insert(screens, {
					name = `{device.name} bar {bar}`,
					area = { w = w, h = h - bar / PhoneHud.SCALE - WindowFrame.HEADER_COMPACT },
					touch = true,
					compact = true,
				})
			end
		end
		for _, screen in screens do
			local l = GearLayout.wardrobe(screen.area, screen.touch, screen.compact)
			local case: Case = { name = `wardrobe {screen.name}`, area = screen.area, touch = screen.touch }
			local parts: { [string]: Rect } = {
				depts = l.depts,
				preview = l.preview,
				control = l.control,
				shelf = l.shelf,
				card = l.card,
			}
			if l.sets then
				parts.sets = l.sets
			end
			check(case, parts)
			local over: { [string]: Rect } = { turn = l.turn, swatches = l.swatches }
			if l.setsButton then
				over.setsButton = l.setsButton
			end
			check(case, over) -- they lie over the preview
			for name, r in over do
				T.expect({ case.name, name, inside(r, screen.area) and r.right <= l.preview.right + 0.001 })
					.toEqual({ case.name, name, true })
			end
			T.expect({ case.name, l.sets ~= nil, l.setsButton ~= nil })
				.toEqual({ case.name, not screen.compact, screen.compact })
			-- touch targets: 44 real pixels at the touch scale
			local hit = if screen.touch then W.touch else GearLayout.TOUCH
			T.expect({ case.name, l.hit, l.control.bottom - l.control.top, l.turn.right - l.turn.left })
				.toEqual({ case.name, hit, hit, hit })
			-- the tiles fill the shelf, their frames and the scroll bar inside it
			local shelfW, shelfH = l.shelf.right - l.shelf.left, l.shelf.bottom - l.shelf.top
			local used = 2 * W.room + W.bar + l.columns * l.tile.w + (l.columns - 1) * l.tile.gapX
			T.expect({ case.name, used <= shelfW, l.tile.w >= W.tileMin, l.tile.picture < l.tile.h })
				.toEqual({ case.name, true, true, true })
			if screen.compact then
				T.expect({ case.name, l.columns >= 3 }).toEqual({ case.name, true })
				-- a whole row, and the start of the next says that there is more
				T.expect({ case.name, shelfH >= W.room + l.tile.h + l.tile.gapY + 20 }).toEqual({ case.name, true })
				local five = GearLayout.wardrobeColumns(shelfW, 5, W.setMin, l.tile.gapX)
				T.expect({ case.name, five }).toEqual({ case.name, 5 })
				-- five departments and the sets button in reach
				T.expect({ case.name, l.depts.bottom - l.depts.top >= 5 * (GearLayout.TOUCH + 4) - 4 })
					.toEqual({ case.name, true })
			else
				T.expect({ case.name, l.columns }).toEqual({ case.name, 4 })
				local rows = math.floor((shelfH - W.room + l.tile.gapY) / (l.tile.h + l.tile.gapY))
				T.expect({ case.name, rows >= 2 }).toEqual({ case.name, true })
			end
		end
		local parts = {
			["init"] = { "GearLayout.wardrobe(", "WindowFrame.zoom(", "Sets.row(" },
			["Shelf"] = { "WardrobeShelf.place(", "WardrobeShelf.near(" },
			["Preview"] = { "PreviewOrbit.stand(", "l.swatches", "PreviewTurn(" },
			["Sets"] = { "m.saveSet(" },
		}
		for name, needles in parts do
			local source = fs.readFile(`src/client/UI/Screens/Wardrobe/{name}.luau`)
			for _, needle in needles do
				T.expect({ name, needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ name, needle, true })
			end
		end
	end)

	T.it("the NPC shop: no bar covers the list, and a phone's Buy list takes the drop strip's room", function()
		local S = GearLayout.NPC_SHOP
		-- with a mouse the strip always shows on Buy and Buy back: the numbers the window had
		T.expect({ GearLayout.npcShop("buy", true) }).toEqual({ 100 + S.buyBar + 6, 50 })
		T.expect({ GearLayout.npcShop("buyback", true) }).toEqual({ 100, 50 })
		T.expect({ GearLayout.npcShop("sell", true) }).toEqual({ 110, 0 })
		T.expect({ GearLayout.npcShop("sell", false) }).toEqual({ 110, 0 })
		for _, case in cases("shop") do
			for _, tab in { "buy", "sell", "buyback" } do
				for _, drop in { true, false } do
					local cut, lift = GearLayout.npcShop(tab, drop)
					local w, h = case.area.w, case.area.h
					local rects: { [string]: Rect } = {
						tabs = { left = 0, top = 0, right = w, bottom = S.tabs },
						list = { left = 0, top = S.tabs, right = w, bottom = h - cut + S.tabs },
					}
					if tab == "buy" then
						rects.buyBar = { left = 0, top = h - lift - S.buyBar, right = w, bottom = h - lift }
					elseif tab == "sell" then
						rects.sellBar = { left = 0, top = h - S.sellBar + 8, right = w, bottom = h }
					end
					if drop and tab ~= "sell" then
						rects.drop = { left = 0, top = h - S.drop, right = w, bottom = h }
					end
					check({ name = `{case.name} {tab} drop {drop}`, area = case.area, touch = case.touch }, rects)
				end
			end
			-- on touch with nothing picked (the strip hidden) the Buy list shows a class vendor's header line (30 + 6)
			-- and a group's header over a row of cards (Components/VendorShop, owner 2026-12-09: the price under each)
			if case.touch then
				local cut = GearLayout.npcShop("buy", false)
				local V = GearLayout.VENDOR
				T.expect({ case.name, case.area.h - cut >= 36 + V.header + 4 + V.card.h }).toEqual({ case.name, true })
			end
		end
		local source = fs.readFile("src/client/UI/Screens/ShopWindow.luau")
		for _, needle in
			{
				"GearLayout.npcShop(use(tab), use(dropShown))",
				'string.sub(picked, 1, 4) == "inv:"',
				"Visible = dropShown,",
				"if use(DragDrop.Dragging) ~= nil then", -- only while dragging, on every device (2026-12-27)
			}
		do
			T.expect({ needle, string.find(source, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
	end)

	T.it(
		"every vendor (Components/VendorShop): the bar's parts meet nowhere, its name keeps room, a row of cards shows",
		function()
			local V = GearLayout.VENDOR
			-- the buttons of each vendor's bar: one "Buy" (the shop, the Huntmaster, the wandering merchant, the arena)
			-- with the amount, the backpack merchant's "Buy and equip", the Portal Master's two prices with the amount
			local bars = {
				{
					name = "buy",
					buttons = { V.button },
					amount = true,
					labels = { "shop.buy", "huntshop.buy", "wanderer.buy", "arena.shop.buy" },
				},
				{
					name = "backpack",
					buttons = { 176 },
					amount = false,
					labels = { "backpacks.buy", "backpacks.current" },
				},
				{ name = "portal", buttons = { 170, 170 }, amount = true, labels = {} },
			}
			for _, case in cases("shop") do
				for _, bar in bars do
					local layout = GearLayout.vendorBar(case.area.w, bar.buttons, bar.amount)
					local rects: { [string]: Rect } = {
						name = { left = layout.name.left, top = 0, right = layout.name.right, bottom = V.bar },
					}
					local amount = layout.amount
					if amount then
						rects.amount = { left = amount.left, top = 0, right = amount.right, bottom = V.bar }
					end
					for i, span in layout.buttons do
						rects[`button{i}`] = { left = span.left, top = 0, right = span.right, bottom = V.bar }
					end
					check(
						{ name = `{case.name} {bar.name}`, area = { w = case.area.w, h = V.bar }, touch = case.touch },
						rects
					)
					T.expect({ case.name, bar.name, layout.name.right - layout.name.left >= V.name })
						.toEqual({ case.name, bar.name, true })
					-- a label never shrinks (UI-ZASADY §8): it fits its button in Body with the button's padding
					for _, lang in { "pl", "en" } do
						for _, key in bar.labels do
							local need = TextCaps.width(Locale.T(key, nil, lang), 20) + 2 * 14
							T.expect({ case.name, lang, key, need <= bar.buttons[1] })
								.toEqual({ case.name, lang, key, true })
						end
					end
				end
				-- a whole vendor window: the top row, a group's header over a row of cards, the bar under the shelf (the
				-- arena's shop tab has less under its tab strip: its page keeps this height and the window scrolls)
				T.expect({ case.name, case.area.h >= V.top + V.header + 4 + V.card.h + V.gap + V.bar })
					.toEqual({ case.name, true })
				-- at least 5 cards in a row on a phone
				T.expect({ case.name, math.floor((case.area.w - 14 + V.gap) / (V.card.w + V.gap)) >= 5 })
					.toEqual({ case.name, true })
			end
		end
	)

	T.it(
		"a vendor card's price plaque (R02 hud.sloty): the longest amount stays inside the card, under the icon",
		function()
			local V = GearLayout.VENDOR
			local source = fs.readFile("src/client/UI/Components/VendorShop.luau")
			local icon = tonumber(string.match(source, "local PRICE_ICON = (%d+)")) :: number
			local over = tonumber(string.match(source, "local PLAQUE_OVER = (%d+)")) :: number
			local h = tonumber(string.match(source, "local PLAQUE_H = (%d+)")) :: number
			T.expect({ icon ~= nil, over ~= nil, h ~= nil }).toEqual({ true, true, true })
			-- the shelf writes whole amounts up to 99 999, then short ("120,5k"): the widest of both, in Small (17), with
			-- the icon, a 3-px gap and the 2-px least padding a side, fits the card less 2 px a side
			for _, amount in { Format.number(99999), Format.short(999900, ","), Format.short(999900, ".") } do
				local need = icon + 3 + TextCaps.width(amount, 17) + 2 * 2
				T.expect({ amount, need <= V.card.w - 4 }).toEqual({ amount, true })
			end
			-- the plaque lies over the icon's lower edge and ends inside the card
			T.expect(6 + V.icon - over + h <= V.card.h).toBe(true)
			T.expect(string.find(source, "VendorShop.plaqueWidth(priceWidth)", 1, true) ~= nil).toBe(true)
		end
	)

	T.it("the windows read GearLayout", function()
		local readers = {
			"src/client/UI/Screens/CharacterWindow/init.luau",
			"src/client/UI/Screens/BackpackPanel.luau",
			"src/client/UI/Screens/SkillsWindow/init.luau",
			"src/client/UI/Screens/SkillsWindow/Sheet.luau",
			"src/client/UI/Screens/BlacksmithWindow/Upgrade.luau",
			"src/client/UI/Screens/BlacksmithWindow/Craft.luau",
			"src/client/UI/Screens/AuctionWindow/Sell.luau",
			"src/client/UI/Screens/AuctionWindow/Browse.luau",
			"src/client/UI/Screens/AlchemyWindow.luau",
			"src/client/UI/Components/VendorShop.luau",
			"src/client/UI/Screens/Wardrobe/init.luau",
		}
		for _, path in readers do
			local source = fs.readFile(path)
			T.expect({ path, string.find(source, "GearLayout.", 1, true) ~= nil }).toEqual({ path, true })
			-- the area comes from the view's own size, never the screen's
			T.expect({ path, string.find(source, "Scale.VirtualSize", 1, true) == nil }).toEqual({ path, true })
			-- measured with UI/ViewSize (review 2026-11-10): an AbsoluteSize over the UI scale alone still held the
			-- window's opening motion; BackpackPanel needs no size (its rows are anchored to its edges)
			if not string.find(path, "BackpackPanel", 1, true) then
				T.expect({ path, string.find(source, "ViewSize.new(scope)", 1, true) ~= nil }).toEqual({ path, true })
				T.expect({ path, string.find(source, "AbsoluteSize", 1, true) == nil }).toEqual({ path, true })
			end
		end
	end)
end)
