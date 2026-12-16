--!strict
-- Owner 2026-11-10 ("bardzo dużo napisów, niektóre rzeczy zasłaniają inne"): UI plan package E, layout rule L10 on
-- Logic/WorldLayout. The world and social windows at their registered sizes, on every screen of tests/uiframe.spec
-- (PC, tablets and Logic/PhoneHud's phones, Roblox's top bar 0, 36 and 58 px, the window's content from
-- Logic/WindowFrame): no negative size, the lists show at least 2-3 rows on a phone and 5 on PC, the footers and the
-- dialog's buttons stay pinned at the bottom, the tabs fit or scroll, "Graj" stays on the screen, the emote wheel and
-- the fishing panel keep clear of the top bar (and the panel of a phone's HUD), the NPC's line never runs into the
-- choices, and Party Finder's rows stay in their 290-px cells. The numbers WorldLayout copies from Components/Section
-- and Theme are read from those files. Every text field's placeholder in E's windows fits 20 characters.
-- UI package C's parts (same owner note): E's dialog-like windows pin their actions in the window's footer
-- (Components/Window `Footer`, Logic/WindowFrame.body above it) and show at least 2 rows over it on a phone and 5 on
-- PC; the quest dialog's page and reward choice share that body; the character card's "Usuń" and "Graj" stand in one
-- footer row on the screen; the quest journal's six tabs fit its strip whole. Review 2026-11-11: the area picker shows 2
-- areas under the portal's longest warning on a phone and 5 on PC (WorldLayout.areaPicker); the character creator keeps
-- the name field, "Wróć" and "Utwórz" in a footer pinned on the screen, the classes and the look scrolling over it.
-- Owner 2026-12-09 ("sama nazwa, a to w opcji rozwijanej"): the area picker's rows are names that fold out
-- (Components/FoldRow); under the longest warning a phone shows 3 names and PC 9, and the longest open area (its real
-- texts wrapped at the row's width) stands whole on every screen, with 5 more names under it on PC.

local fs = require("@lune/fs")

local Achievements = require("../src/shared/Logic/Achievements")
local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local Areas = require("../src/shared/Data/Areas")
local Classes = require("../src/shared/Data/Classes")
local Config = require("../src/shared/Config")
local CutsceneData = require("../src/shared/Data/Cutscenes")
local Cutscenes = require("../src/shared/Logic/Cutscenes")
local Folds = require("../src/shared/Data/Folds")
local Leaderboards = require("../src/shared/Data/Leaderboards")
local Monsters = require("../src/shared/Data/Monsters")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local Rarities = require("../src/shared/Data/Rarities")
local Seasons = require("../src/shared/Data/Seasons")
local SectionFold = require("../src/shared/Logic/SectionFold")
local StatsBook = require("../src/shared/Logic/StatsBook")
local T = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local TextScan = require("./TextScan")
local UiScale = require("../src/shared/Logic/UiScale")
local WindowFrame = require("../src/shared/Logic/WindowFrame")
local WorldLayout = require("../src/shared/Logic/WorldLayout")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

type Size = WorldLayout.Size
type Rect = WorldLayout.Rect
type Device = WorldLayout.Device

-- The screens of tests/uiframe.spec: the windows' layer in virtual pixels and Roblox's top bar in it.
local PC = {
	{ 1920, 1080 },
	{ 1366, 768 },
	{ 1280, 720 },
	{ 1920, 1200 },
	{ 2560, 1080 },
	{ 1280, 1024 },
	{ 1024, 768 },
	{ 1024, 600 },
	{ 1280, 600 },
}
local TABLET = { { 1280, 720 }, { 1280, 800 }, { 1024, 768 }, { 1024, 600 }, { 1366, 1024 } }
local BARS = { 0, 36, 58 }

type Screen = { name: string, device: Device, touch: boolean, compact: boolean, w: number, h: number, bar: number }

local function screens(): { Screen }
	local out: { Screen } = {}
	for _, set in { { touch = false, sizes = PC }, { touch = true, sizes = TABLET } } do
		for _, size in set.sizes do
			local k = UiScale.factor(size[1], size[2], set.touch)
			for _, bar in BARS do
				table.insert(out, {
					name = `{if set.touch then "tablet" else "PC"} {size[1]}x{size[2]} bar {bar}`,
					device = WorldLayout.device(set.touch, false),
					touch = set.touch,
					compact = false,
					w = size[1] / k,
					h = size[2] / k,
					bar = bar / k,
				})
			end
		end
	end
	for _, device in PhoneHud.DEVICES do
		local w, h = PhoneHud.area(device)
		for _, bar in BARS do
			table.insert(out, {
				name = `phone {device.name} bar {bar}`,
				device = "phone",
				touch = true,
				compact = true,
				w = w,
				h = h,
				bar = bar / PhoneHud.SCALE,
			})
		end
	end
	return out
end

-- The registered size of a window id (the first `id = "<id>",` followed by its `size = Vector2.new(W, H)` or
-- `size = NpcWindow.SIZE`).
local function windowSize(id: string): Size
	local function walk(dir: string): Size?
		local names = fs.readDir(dir)
		table.sort(names)
		for _, name in names do
			local path = `{dir}/{name}`
			if fs.isDir(path) then
				local found = walk(path)
				if found then
					return found
				end
			elseif string.sub(name, -5) == ".luau" then
				local current: string? = nil
				for line in string.gmatch(fs.readFile(path), "[^\n]+") do
					current = string.match(line, '^%s*id = "([%w_]+)",') or current
					local w, h = string.match(line, "^%s*size = Vector2%.new%((%d+), (%d+)%)")
					-- owner 2026-12-07: the NPC windows' one size (UI/NpcWindow = Logic/WindowFrame.NPC)
					if string.match(line, "^%s*size = NpcWindow%.SIZE,") then
						w, h = tostring(WindowFrame.NPC.w), tostring(WindowFrame.NPC.h)
					end
					-- HUD R02: a size class (WindowManager.Size = Logic/WindowFrame.SIZES)
					local class = string.match(line, '^%s*size = WindowManager%.Size%("(%u)"%),')
					if class then
						local size = WindowFrame.size(class)
						w, h = tostring(size.w), tostring(size.h)
					end
					if w and h then
						if current == id then
							return { w = assert(tonumber(w)), h = assert(tonumber(h)) }
						end
						current = nil
					end
				end
			end
		end
		return nil
	end
	return assert(walk("src/client/Controllers"), `no registered window {id}`)
end

-- The window's content on a screen (Logic/WindowFrame: a touch window under the top bar, compact on a phone).
local function contentOf(id: string, screen: Screen): Size
	local frame =
		WindowFrame.rect({ w = screen.w, h = screen.h }, windowSize(id), nil, screen.touch, screen.bar, screen.compact)
	local c = frame.content
	return { w = c.right - c.left, h = c.bottom - c.top }
end

-- The window's frame on a screen (Logic/WindowFrame.rect).
local function frameOf(id: string, screen: Screen): WindowFrame.Frame
	return WindowFrame.rect(
		{ w = screen.w, h = screen.h },
		windowSize(id),
		nil,
		screen.touch,
		screen.bar,
		screen.compact
	)
end

-- UI package C: the part of the content above the window's pinned footer (Logic/WindowFrame.body).
local function bodyOf(id: string, screen: Screen): Size
	local b = WindowFrame.body(frameOf(id, screen), true)
	return { w = b.right - b.left, h = b.bottom - b.top }
end

-- The fewest rows a list shows: a phone, a tablet, PC.
local function wanted(device: Device, phone: number, pc: number): number
	return if device == "pc" then pc else phone
end

local function inside(r: Rect, outer: Rect): boolean
	local e = 1e-6
	return r.left >= outer.left - e
		and r.top >= outer.top - e
		and r.right <= outer.right + e
		and r.bottom <= outer.bottom + e
end

local function overlaps(a: Rect, b: Rect): boolean
	return a.left < b.right and b.left < a.right and a.top < b.bottom and b.top < a.bottom
end

-- Every number of a layout table (nested tables too) is at least zero.
local function negatives(name: string, value: any, out: { string })
	if type(value) == "number" then
		if value < -1e-6 then
			table.insert(out, `{name} = {value}`)
		end
	elseif type(value) == "table" then
		for key, inner in value do
			negatives(`{name}.{key}`, inner, out)
		end
	end
end

local function constant(path: string, pattern: string): number
	local found = string.match(fs.readFile(path), pattern)
	return assert(tonumber(found), `{path}: {pattern}`)
end

-- Review 2026-11-10 (a notched phone: the fishing panel covered the menu button): a screen in the Windows layer lays
-- out in that layer's size, the safe area this spec's phones use (PhoneHud.area): the HUD's layer (Scale.HudSize) with
-- Roblox's top bar over it, never the whole screen (Scale.VirtualSize, wider on a notched phone).
local function readsWindowsLayer(path: string): boolean
	local src = fs.readFile(path)
	return string.find(src, "Scale.VirtualSize", 1, true) == nil
		and string.find(src, "use(Scale.HudSize)", 1, true) ~= nil
		and string.find(src, "use(Scale.TopBar)", 1, true) ~= nil
end

T.describe("WorldLayout (UI plan L10, package E)", function()
	T.it("copies Components/Section's and Theme's numbers", function()
		local S = WorldLayout.SECTION
		-- UI package C: Section's PC header is the Theme.Size.SectionHeader token
		local section = fs.readFile("src/client/UI/Components/Section.luau")
		T.expect(string.find(section, "local HEADER_PC = Theme.Size.SectionHeader\n", 1, true) ~= nil).toBe(true)
		T.expect(constant("src/client/UI/Theme.luau", "\n%s*SectionHeader = (%d+)")).toBe(S.header)
		T.expect(constant("src/client/UI/Components/Section.luau", "local SUMMARY_PC = (%d+)")).toBe(S.summary)
		T.expect(constant("src/client/UI/Theme.luau", "MinTouch = (%d+)")).toBe(S.headerTouch)
		T.expect(constant("src/client/UI/Theme.luau", "MinTouch = (%d+)")).toBe(S.summaryTouch)
		T.expect(constant("src/client/UI/Theme.luau", "Padding = {%s*Tiny = %d+,%s*Small = (%d+)")).toBe(S.gap)
		T.expect(constant("src/client/UI/Theme.luau", "\n%s*Body = (%d+)")).toBe(WorldLayout.BODY)
		-- UI package C: ListRow's one-line and two-line rows
		T.expect(constant("src/client/UI/Theme.luau", "\n%s*RowHeight = (%d+)")).toBe(WorldLayout.ROW)
		T.expect(constant("src/client/UI/Theme.luau", "\n%s*RowHeightTall = (%d+)")).toBe(WorldLayout.ROW_TALL)
	end)

	-- Review 2026-11-10: the rows counted under the podium as Data/Folds/World opens it on the device (open on PC and a
	-- tablet, folded on a phone) and under the weekly board's rewards line (PC and a tablet; a phone leaves it out).
	T.it("rankings: the rows show 2 on a phone, 3 on PC, under the podium as it opens by default", function()
		local problems: { string } = {}
		for _, screen in screens() do
			local content = contentOf("rankings", screen)
			for _, filter in { false, true } do
				for _, info in { false, true } do
					for _, week in { false, true } do
						local r = WorldLayout.rankings(content, screen.device, filter, info, week)
						negatives(`{screen.name} rankings`, r, problems)
						local open = SectionFold.default("rankPodium", screen.compact)
						local skip = WorldLayout.section(screen.device, open, r.podium) + r.list.gap
						if r.rewards > 0 then
							skip += r.rewards + r.list.gap
						end
						local rows = WorldLayout.rows(r.list, skip)
						-- HUD R02 (owner 2026-12-15: smaller windows, the list scrolls): 3 rows on PC under every block
						local want = wanted(screen.device, 2, 3)
						if rows < want then
							table.insert(
								problems,
								`{screen.name} filter {filter} info {info} week {week}: {rows} rows < {want}`
							)
						end
						if week and (r.rewards > 0) == (screen.device == "phone") then
							table.insert(problems, `{screen.name}: the rewards line {r.rewards} on {screen.device}`)
						end
						-- the footer pinned under the list
						local board = content.h - (if r.strip > 0 then r.strip + 8 else 0)
						if math.abs(r.list.top + r.list.height + 2 + r.footer - board) > 1e-6 then
							table.insert(problems, `{screen.name}: footer not at the bottom`)
						end
						-- the rewards line is one line on the board (its padding 8 each side, the rows' scroll bar 6)
						if r.rewards > 0 then
							local width = content.w - (if r.side > 0 then r.side + 12 else 0) - 16 - 6
							for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
								local title = t["title." .. Leaderboards.WEEK_REWARDS.title]
								local text = string.gsub(t["leaderboard.week.rewards.short"], "{title}", title)
								if TextCaps.width(text, WorldLayout.SMALL) > width then
									table.insert(problems, `{screen.name} {lang}: the rewards line is cut`)
								end
							end
						end
					end
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-10 (UI-ZASADY §1, state and time on top): a phone's footer keeps one line, so when the week or the
	-- arena season ends goes into the title row (it fits the board with the (i)), and a board of this server only says
	-- so first in that footer line; the (i) keeps the rule and the update time.
	T.it("rankings on a phone: the countdown in the title row, the server warning in the footer line", function()
		local src = fs.readFile("src/client/UI/Screens/RankingsWindow.luau")
		T.expect(string.find(src, "local left = if use(layout).footerLines < 2 then use(endsIn)", 1, true) ~= nil)
			.toBe(true)
		T.expect(string.find(src, '"leaderboard.local.short"', 1, true) ~= nil).toBe(true)
		-- UI package C: a phone's class filter is the window's title bar button, not a button over the tab strip
		T.expect(string.find(src, "return { Content = content, HeaderAction = filterAction }", 1, true) ~= nil)
			.toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			if screen.device == "phone" then
				local width = contentOf("rankings", screen).w - 30
				for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
					for _, board in { "exp_week", "arena", "arena3" } do
						local time = string.gsub(string.gsub(t["arena.time.dh"], "{d}", "88"), "{h}", "88")
						local left = string.gsub(t["leaderboard.endsIn"], "{time}", time)
						local title = `{t["leaderboard.board." .. board]} · {left}`
						if TextCaps.width(title, 24) > width then
							table.insert(problems, `{screen.name} {lang}: "{title}" wider than the board`)
						end
					end
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("season pass: at least 3 tier rows on a phone; PC shows its strip and 5 tiers", function()
		local src = fs.readFile("src/client/UI/Screens/SeasonPass.luau")
		T.expect(string.find(src, "local left = phoneWhen(use, use(view))", 1, true) ~= nil).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local content = contentOf("season", screen)
			local s = WorldLayout.season(content, screen.device)
			negatives(`{screen.name} season`, s, problems)
			if screen.device == "pc" then
				if content.h - (s.header + s.toolbar + s.gap) < WorldLayout.seasonStrip() then
					table.insert(problems, `{screen.name}: the strip is cut`)
				end
				if s.columns < 5 then
					table.insert(problems, `{screen.name}: {s.columns} tier columns`)
				end
			else
				local rows = WorldLayout.rows(s.list)
				local want = if screen.device == "phone" then 3 else 2
				if rows < want then
					table.insert(problems, `{screen.name}: {rows} tier rows < {want}`)
				end
			end
			-- review 2026-11-10: a phone's header line keeps when the season ends (or the claim date of its grace days)
			-- beside the season's name: it fits with the (i) left of the tier's 170
			if screen.device == "phone" then
				for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
					for _, def in Seasons.list do
						local ends = string.gsub(string.gsub(t["season.endsShort"], "{d}", "88"), "{h}", "88")
						local grace = string.gsub(t["season.graceShort"], "{date}", "88.88.8888")
						for _, left in { ends, grace } do
							local line = `{t[def.nameKey]} · {left}`
							if TextCaps.width(line, 24) + 44 > content.w - 170 then
								table.insert(problems, `{screen.name} {lang}: "{line}" wider than the header`)
							end
						end
					end
				end
			end
			-- the two tabs fit their strip
			for lang, texts in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local need = 0
				for _, key in { "season.tab.rewards", "season.tab.how" } do
					need += TextCaps.width(texts[key], 17) + 24
				end
				if need > s.tabsWidth then
					table.insert(problems, `{screen.name} {lang}: the tabs need {need} > {s.tabsWidth}`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Owner 2026-12-09: the achievements window is a book of statistics (Logic/StatsBook): the five tabs in a column on
	-- the left, the page in the middle, the bestiary's creature on the right (a phone: a sheet over the window).
	T.it("statistics book: the tabs fit their column, 3 tile columns (2 on a phone), the panel beside them", function()
		local init = fs.readFile("src/client/UI/Screens/AchievementsWindow/init.luau")
		T.expect(string.find(init, "WorldLayout.STATS_BOOK", 1, true) ~= nil).toBe(true)
		T.expect(string.find(init, "SideTabs(", 1, true) ~= nil).toBe(true)
		local B = WorldLayout.STATS_BOOK
		local st = Achievements.state(nil, nil)
		local problems: { string } = {}
		for _, screen in screens() do
			local content = contentOf("achievements", screen)
			local book = WorldLayout.statsBook(content, screen.device)
			negatives(`{screen.name} statistics book`, book, problems)
			local phone = screen.device == "phone"
			if book.columns < (if phone then 2 else 3) then
				table.insert(problems, `{screen.name}: {book.columns} tile columns`)
			end
			if book.cardColumns < 2 then
				table.insert(problems, `{screen.name}: {book.cardColumns} card columns`)
			end
			if (book.panel > 0) == phone then
				table.insert(problems, `{screen.name}: panel {book.panel} on a {screen.device}`)
			end
			-- the tab labels (the glyph, two spaces, the name) in one line beside SideTabs' padding
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				for _, id in { "combat", "bestiary", "explore", "craft", "social" } do
					local label = `⚔  {t[`stats.tab.{id}`]}`
					if TextCaps.width(label, WorldLayout.SMALL) + B.tabPad > book.side then
						table.insert(problems, `{screen.name} {lang}: "{label}" wider than the {book.side} column`)
					end
				end
			end
			-- a card's label in one line (Small; Stats.card)
			local size = WorldLayout.SMALL
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				for _, tab in StatsBook.TABS do
					for _, group in StatsBook.page(tab, st, nil).groups do
						for _, card in group.cards do
							local w = TextCaps.width(t[card.key], size) + 2 * B.cardPad
							if w > book.card.w then
								table.insert(problems, `{screen.name} {lang}: "{t[card.key]}" {w} > card {book.card.w}`)
							end
						end
					end
				end
			end
			-- the grid's cells fill the row and never pass it
			local columns, width = WorldLayout.gridCells(book.middle, book.tile.w)
			if columns * width + (columns - 1) * B.tileGap > book.middle - B.scroll + 1e-6 then
				table.insert(problems, `{screen.name}: {columns} cells of {width} overflow {book.middle}`)
			end
		end
		T.expect(problems).toEqual({})
		-- a row narrower than one cell gets one cell as wide as the row
		local one, narrow = WorldLayout.gridCells(60, 112)
		T.expect({ one, narrow }).toEqual({ 1, 60 - B.scroll })
	end)

	T.it("quest board: 2 cards under the hunting block (folded on a phone); the tabs and the set's line fit", function()
		-- Review 2026-11-10: folded, the block's title says what waits (the counts in the header row, not a summary
		-- line that would cost a phone its second card)
		local src = fs.readFile("src/client/UI/Screens/QuestBoard.luau")
		T.expect(string.find(src, "return if use2(open) then header else folded", 1, true) ~= nil).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local content = contentOf("questboard", screen)
			-- the folded title in its header row (Components/Section: the padding 4 each side, the arrow 18, two gaps
			-- 6, the (i) 44 on touch and 28 on PC)
			local room = content.w - 8 - 18 - 12 - (if screen.touch then 44 else 28)
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local ready = string.gsub(t["contract.board.ready"], "{n}", "99")
				local take = string.gsub(t["contract.board.take"], "{n}", "99")
				local folded = `{t["contract.board.title"]} · {ready} · {take}`
				if TextCaps.width(folded, WorldLayout.BODY) > room then
					table.insert(problems, `{screen.name} {lang}: "{folded}" wider than its header`)
				end
			end
			for _, hunt in { false, true } do
				local b = WorldLayout.questBoard(content, screen.device, hunt, screen.device ~= "phone")
				negatives(`{screen.name} questboard`, b, problems)
				local rows = WorldLayout.rows(b.list)
				if rows < 2 then
					table.insert(problems, `{screen.name} hunt {hunt}: {rows} cards < 2`)
				end
				if b.tabsWidth > 0 then
					for lang, texts in { pl = pl, en = en } :: { [string]: { [string]: string } } do
						local need = TextCaps.width(texts["quest.board.daily"], 17)
							+ TextCaps.width(texts["quest.board.weekly"], 17)
							+ 48
						if need > b.tabsWidth then
							table.insert(problems, `{screen.name} {lang}: tabs {need} > {b.tabsWidth}`)
						end
					end
					if content.w - b.tabsWidth - 8 < 300 then
						table.insert(problems, `{screen.name}: the set's line {content.w - b.tabsWidth - 8} < 300`)
					end
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("quest dialog: 3 lines of the page over the reward choice and the pinned buttons", function()
		-- UI package C: the buttons are the window's footer, so the page and the choice share the body above it
		local src = fs.readFile("src/client/UI/Screens/QuestDialog.luau")
		T.expect(string.find(src, "return { Content = content, Footer = footer }", 1, true) ~= nil).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local content = bodyOf("questnpc", screen)
			for _, choice in { false, true } do
				local d = WorldLayout.questDialog(content, screen.device, choice)
				negatives(`{screen.name} questnpc`, d, problems)
				if d.bodyLines < 3 then
					table.insert(problems, `{screen.name} choice {choice}: {d.bodyLines} lines < 3`)
				end
				-- the choice at the bottom of the body, right over the footer
				if math.abs(d.bodyTop + d.body + d.choice - content.h) > 1e-6 then
					table.insert(problems, `{screen.name}: the choice is not over the buttons`)
				end
				-- a phone's choice row: the label and four slots in one row
				if choice and d.choiceLabel > 0 and d.choiceLabel + 4 * (d.slot + 14) > content.w then
					table.insert(problems, `{screen.name}: the reward row does not fit`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("NPC talk band: low on the screen, the line fits, 4 answers and 4 matters show", function()
		-- HUD R02 modal (P1): the band over the action bar (PC) or on the bottom edge (touch), never over the middle,
		-- inside the layer with its medallion; the box holds the longest line, the answers start under it and show 4
		-- (one column on PC, 2 x 2 on a phone), the "Sprawy" column shows 4 rows under its caption.
		local problems: { string } = {}
		local sample = WorldLayout.longestLine()
		T.expect(TextCaps.chars(sample)).toBe(TextCaps.SURFACES.dialogPage.chars + 2)
		for _, screen in screens() do
			local layer = { w = screen.w, h = screen.h - screen.bar }
			local band = WorldLayout.npcBand(layer, screen.device)
			negatives(`{screen.name} band`, band.content, problems)
			local r = band.rect
			local middle = layer.h * (if screen.device == "phone" then 0.4 else 0.5)
			if r.top < middle - 1e-6 then
				table.insert(problems, `{screen.name}: the band's top {r.top} over the middle {middle}`)
			end
			if r.left + band.medalAt.x < 0 or r.right > layer.w or r.bottom > layer.h then
				table.insert(problems, `{screen.name}: the band leaves the layer`)
			end
			if r.top + band.medalAt.y < 0 then
				table.insert(problems, `{screen.name}: the medallion leaves the layer`)
			end
			if screen.device == "pc" and r.bottom > layer.h - WorldLayout.NPC_BAND_FLOOR + 1e-6 then
				table.insert(problems, `{screen.name}: the band covers the action bar`)
			end
			local d = WorldLayout.npcDialog(band.content, screen.device)
			negatives(`{screen.name} npc`, d, problems)
			local width = d.line.right - d.line.left
			local need = TextCaps.lines(sample, d.lineText, width) * d.lineText
			if d.line.bottom - d.line.top < need then
				table.insert(problems, `{screen.name}: the line box {d.line.bottom - d.line.top} < {need}`)
			end
			if d.lineText < WorldLayout.SMALL then
				table.insert(problems, `{screen.name}: the line's text {d.lineText} < Small`)
			end
			if d.line.bottom > d.choicesTop or d.portrait.h > d.choicesTop then
				table.insert(problems, `{screen.name}: the line runs into the answers`)
			end
			if d.line.right > d.side.left then
				table.insert(problems, `{screen.name}: the line runs into the matters column`)
			end
			local answers = WorldLayout.rows(d.choices) * d.columns
			if answers < 4 then
				table.insert(problems, `{screen.name}: {answers} answers < 4`)
			end
			-- a reply (TextCaps reply characters) fits its cell in at most 2 lines on a phone, 1 on PC
			local cell = (WorldLayout.npcMain(d) - (d.columns - 1) * d.choices.gap) / d.columns
				- WorldLayout.NPC_KEY
				- 20
			local reply = string.rep("xxxxxx ", math.floor(TextCaps.SURFACES.reply.chars / 7))
				.. string.rep("x", TextCaps.SURFACES.reply.chars % 7)
			local replyLines = TextCaps.lines(reply, d.answerText, cell)
			if replyLines > (if d.columns > 1 then 2 else 1) then
				table.insert(problems, `{screen.name}: a reply takes {replyLines} lines in {cell}`)
			end
			if WorldLayout.rows(d.sideList) < 3 then
				table.insert(problems, `{screen.name}: {WorldLayout.rows(d.sideList)} matters < 3`)
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("party and friends: 3 rows on a phone, 5 on PC (a full party)", function()
		local problems: { string } = {}
		for _, screen in screens() do
			local party = WorldLayout.party(contentOf("party", screen), screen.device)
			negatives(`{screen.name} party`, party, problems)
			local rows = WorldLayout.rows(party.list)
			local want = wanted(screen.device, 3, 5)
			if rows < want then
				table.insert(problems, `{screen.name}: {rows} party rows < {want}`)
			end
			local friends = WorldLayout.friends(contentOf("friends", screen), screen.device)
			negatives(`{screen.name} friends`, friends, problems)
			rows = WorldLayout.rows(friends.list)
			if rows < want then
				table.insert(problems, `{screen.name}: {rows} friend rows < {want}`)
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("Party Finder: the wanted classes and the steppers stay inside their 290-px cells", function()
		local classes = #Classes.order
		local label = WorldLayout.finderClassLabel(classes)
		T.expect(label >= WorldLayout.FINDER.minLabel).toBe(true)
		for _, texts in { pl, en } :: { { [string]: string } } do
			T.expect(TextCaps.width(texts["finder.want"], 17) <= label).toBe(true)
		end
		T.expect(WorldLayout.finderStepperText() >= 180).toBe(true)
		-- a fifth class shrinks the label, it never pushes a button out of the cell
		T.expect(WorldLayout.finderClassLabel(classes + 1) + (classes + 1) * 50).toBe(WorldLayout.FINDER.cell)
	end)

	T.it("character select: 'Graj' and 'Usuń' pinned on the card, inside the screen under the top bar", function()
		local problems: { string } = {}
		for _, screen in screens() do
			local c = WorldLayout.characterSelect({ w = screen.w, h = screen.h }, screen.compact, screen.bar)
			negatives(`{screen.name} select`, c, problems)
			local area = { left = 0, top = screen.bar, right = screen.w, bottom = screen.h }
			if not inside(c.play, area) or not inside(c.delete, area) then
				table.insert(problems, `{screen.name}: 'Graj' or 'Usuń' off the screen`)
			end
			if c.titleTop < screen.bar then
				table.insert(problems, `{screen.name}: the title under the top bar`)
			end
			-- UI package C: one footer row of WindowFrame.FOOTER, "Usuń" at its left and "Graj" in the rest
			local C = WorldLayout.CHAR_CARD
			if
				c.play.top ~= c.delete.top
				or c.play.bottom ~= c.delete.bottom
				or c.play.bottom - c.play.top ~= WindowFrame.FOOTER
				or c.delete.right + C.gap > c.play.left + 1e-6
			then
				table.insert(problems, `{screen.name}: 'Graj' and 'Usuń' are not one footer row`)
			end
			-- the labels fit their buttons in one line (Body, the button's padding 14 each side)
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local labels = {
					{ t["charSelect.play"], c.play.right - c.play.left },
					{ t["charSelect.delete"], c.delete.right - c.delete.left },
					{ t["charSelect.createButton"], c.play.right - c.delete.left },
					{ (string.gsub(t["charSelect.unlock"], "{price}", "9999")), c.play.right - c.delete.left },
				}
				for _, pair in labels do
					if TextCaps.width(pair[1], WorldLayout.BODY) + 28 > pair[2] then
						table.insert(problems, `{screen.name} {lang}: "{pair[1]}" wider than its {pair[2]} button`)
					end
				end
			end
			-- what stands over the buttons fits its part: the emblem, the name, class and map
			local text = WorldLayout.CHAR_CARD.room
				+ (if screen.compact then 32 + 24 + 20 + 3 * 4 else 40 + 26 + 22 + 3 * 8)
			if c.emblem + text > c.info + 1e-6 then
				table.insert(problems, `{screen.name}: the card's info {c.emblem + text} > {c.info}`)
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-11: the creator's name field and "Utwórz" waited at the end of one long list (4-5 swipes down on a
	-- phone, 300 px under the fold on PC). They stand in a footer pinned at the body's bottom, on the screen under the
	-- top bar, with the classes and the look scrolling over it in at least 150 px; the row's labels, the field's name
	-- and the longest status (an error with its real limits) fit their widths.
	T.it(
		"character creator: the name field, 'Wróć' and 'Utwórz' pinned on the screen, the classes scroll over them",
		function()
			T.expect(constant("src/client/UI/Theme.luau", "ButtonHeight = (%d+)")).toBe(WorldLayout.CREATOR.row)
			T.expect(constant("src/client/UI/Theme.luau", "InputHeight = (%d+)")).toBe(WorldLayout.CREATOR.row)
			T.expect(constant("src/client/UI/Theme.luau", "MinTouch = (%d+)")).toBe(WorldLayout.CREATOR.rowPhone)
			local creator = fs.readFile("src/client/UI/Screens/CharacterSelect/Creator.luau")
			local needles =
				{ "creator.scroll", "creator.footer", "creator.rowTop", "(c.input, c.row)", "(c.back, c.row)" }
			table.insert(needles, "(c.submit, c.row)")
			for _, needle in needles do
				T.expect(`{needle} {string.find(creator, needle, 1, true) ~= nil}`).toBe(`{needle} true`)
			end
			T.expect(string.find(creator, "ErrorLine = false", 1, true) ~= nil).toBe(true)
			local args = { min = Config.CharacterName.MinLength, max = Config.CharacterName.MaxLength }
			local function fill(text: string): string
				return (
					string.gsub(text, "{(%w+)}", function(arg: string): string?
						local value = (args :: { [string]: number })[arg]
						return if value then tostring(value) else nil
					end)
				)
			end
			local problems: { string } = {}
			for _, screen in screens() do
				local c = WorldLayout.characterSelect({ w = screen.w, h = screen.h }, screen.compact, screen.bar)
				local k = c.creator
				local left = (screen.w - k.width) / 2
				local footer =
					{ left = left, top = c.body.bottom - k.footer, right = left + k.width, bottom = c.body.bottom }
				local area = { left = 0, top = screen.bar, right = screen.w, bottom = screen.h }
				if not inside(footer, area) or footer.top < c.body.top then
					table.insert(problems, `{screen.name}: the creator's footer off the screen`)
				end
				if k.scroll < 150 or math.abs(k.scroll + k.footer - (c.body.bottom - c.body.top)) > 1e-6 then
					table.insert(problems, `{screen.name}: the classes scroll in {k.scroll} px`)
				end
				if k.rowTop < k.statusTop + k.status or k.rowTop + k.row > k.footer then
					table.insert(problems, `{screen.name}: the status line and the row overlap or leave the footer`)
				end
				if k.input + k.back + k.submit + 2 * k.gap > k.width + 1e-6 then
					table.insert(problems, `{screen.name}: the row is wider than {k.width}`)
				end
				for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
					-- the name typed in full and the placeholder fit the field (Large, its padding 14 each side)
					local typed = string.rep("x", Config.CharacterName.MaxLength)
					local placeholder = fill(t["charSelect.create.namePlaceholder"])
					for _, text in { typed, placeholder } do
						if TextCaps.width(text, 24) + 28 > k.input then
							table.insert(problems, `{screen.name} {lang}: "{text}" wider than the {k.input}-px field`)
						end
					end
					for _, pair in
						{ { t["charSelect.create.back"], k.back }, { t["charSelect.create.submit"], k.submit } }
					do
						if TextCaps.width(pair[1], WorldLayout.BODY) + 28 > pair[2] then
							table.insert(problems, `{screen.name} {lang}: "{pair[1]}" wider than its {pair[2]} button`)
						end
					end
					-- the field's name on the left and the longest status on the right share the line
					local longest = 0
					for key, text in t do
						if
							string.sub(key, 1, 11) == "error.name."
							or key == "charSelect.create.checking"
							or key == "charSelect.create.available"
							or key == "error.internal"
							or key == "error.rateLimited"
						then
							longest = math.max(longest, TextCaps.width(fill(text), WorldLayout.SMALL))
						end
					end
					local name = TextCaps.width(t["charSelect.create.name"], WorldLayout.SMALL)
					if name + 16 + longest > k.width then
						table.insert(
							problems,
							`{screen.name} {lang}: the status line {name + 16 + longest} > {k.width}`
						)
					end
				end
			end
			T.expect(problems).toEqual({})
		end
	)

	-- UI package C (owner 2026-11-10): E's dialog-like windows and forms pin their actions in the window's footer, on
	-- the screen under the top bar; the body above it (the window's scroll, or the area picker's list and the quest
	-- dialog's page) keeps at least 2 rows on a phone and 5 on PC.
	T.it("footer windows: the actions pinned on the screen, 2 rows over them on a phone, 5 on PC", function()
		-- the area picker counts its own rows under its header and warning (the next test)
		local windows = {
			{ id = "dungeon", file = "DungeonWindow.luau", scroll = true },
			{ id = "bloodmoon", file = "BloodMoonWindow.luau", scroll = true },
			{ id = "login", file = "LoginReward.luau", scroll = true },
			{ id = "whatsnew", file = "WhatsNew.luau", scroll = true },
			{ id = "areapicker", file = "AreaPicker.luau", scroll = false, ownRows = true },
			{ id = "questnpc", file = "QuestDialog.luau", scroll = false },
			{ id = "mailCompose", file = "MailCompose.luau", scroll = true },
			{ id = "guildfound", file = "GuildFound.luau", scroll = true },
		}
		local problems: { string } = {}
		for _, w in windows do
			local src = fs.readFile(`src/client/UI/Screens/{w.file}`)
			if not string.find(src, "): Window.Parts", 1, true) or not string.find(src, "Footer = ", 1, true) then
				table.insert(problems, `{w.file}: no footer in its Window.Parts`)
			end
			if w.scroll ~= (string.find(src, "Scroll = true", 1, true) ~= nil) then
				table.insert(problems, `{w.file}: the window's scroll should be {w.scroll}`)
			end
			for _, screen in screens() do
				local frame = frameOf(w.id, screen)
				local area = { left = 0, top = screen.bar, right = screen.w, bottom = screen.h }
				if not inside(frame.footer, area) or not inside(frame.footer, frame.window) then
					table.insert(problems, `{screen.name} {w.id}: the footer off the screen`)
				end
				local body = bodyOf(w.id, screen)
				local rows = math.floor(body.h / WorldLayout.ROW + 1e-6)
				local want = wanted(screen.device, 2, 5)
				if body.w < 0 or (not w.ownRows and rows < want) then
					table.insert(problems, `{screen.name} {w.id}: {rows} rows over the footer < {want}`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-11 (the footer test counted 48-px rows; the picker's were 66/88 under its header line and a
	-- warning, 1.7 of them on a phone): WorldLayout.areaPicker models the column, the spec counts the rows under the
	-- longest warning a portal passes (pl and en, wrapped at the body's width).
	-- Owner 2026-12-09 ("żeby była sama nazwa, a to w opcji rozwijanej, wtedy będzie czytelniej, np. po kliknięciu"): a
	-- row is the area's name (Components/FoldRow); the open one adds its levels, monsters and hunting ground, measured
	-- here on the longest area of the game (its real texts, pl and en, wrapped at the row's text width).
	T.it(
		"area picker: names under the portal's longest warning, the longest open area whole on every screen",
		function()
			local warnings: { string } = {}
			for _, strings in { pl, en } :: { { [string]: string } } do
				for _, key in { "portal.warnRed", "portal.warnLevel", "portal.warnBoth" } do
					table.insert(warnings, TextCaps.expand(strings[key]))
				end
			end
			-- AreaProfileText.mul: 1 -> "1", 0.6 -> "0,6" (pl)
			local function mul(strings: { [string]: string }, value: number): string
				local text = string.gsub(string.gsub(string.format("%.2f", value), "0+$", ""), "%.$", "")
				return (string.gsub(text, "%.", strings["format.decimal"]))
			end
			-- the open area's text width: the list's padding (A.pad left, 10 right), the row's (FoldRow.INDENT left, 12
			-- right); the hunting ground's line leaves room for its (i)
			local A = WorldLayout.AREA_PICKER
			local inset = A.pad + 10 + 20 + 12
			local infoRoom = 30
			local function openLines(width: number): number
				local most = 0
				for _, strings in { pl, en } :: { { [string]: string } } do
					for _, data in Areas.byMap do
						for _, area in data.areas do
							local names = {}
							for _, kind in area.kinds do
								local def = Monsters.get(kind)
								if def then
									table.insert(names, strings[def.nameKeys.normal])
								end
							end
							local monsters =
								string.gsub(strings["portal.choose.monsters"], "{list}", table.concat(names, " · "))
							local lines = 1 + TextCaps.lines(monsters, WorldLayout.SMALL, width)
							local profile = AreaProfiles.get(area.profile)
							if profile then
								local mults = string.gsub(strings["area.profile.mults"], "{(%w+)}", {
									exp = mul(strings, profile.expMul),
									drop = mul(strings, profile.itemChanceMul),
									gold = mul(strings, profile.goldMul),
								})
								local text = `{profile.icon} {strings[profile.nameKey]} · {mults}`
								if profile.topTierMul ~= 1 then
									text ..= " · " .. string.gsub(
										strings["area.profile.rare"],
										"{mul}",
										mul(strings, profile.topTierMul)
									)
								end
								lines += TextCaps.lines(text, WorldLayout.SMALL, width - infoRoom)
							end
							most = math.max(most, lines)
						end
					end
				end
				return most
			end
			local problems: { string } = {}
			for _, screen in screens() do
				local body = bodyOf("areapicker", screen)
				local lines = 0
				for _, text in warnings do
					lines = math.max(lines, TextCaps.lines(text, WorldLayout.SMALL, body.w))
				end
				local open = openLines(body.w - inset)
				local picker = WorldLayout.areaPicker(body, screen.device, lines, open)
				local folded = WorldLayout.rows(picker.list)
				local withOpen = WorldLayout.rows(picker.list, picker.open)
				-- HUD R02 (owner 2026-12-15: smaller windows, the list scrolls): 8 names on PC (was 9)
				if folded < wanted(screen.device, 3, 8) then
					table.insert(problems, `{screen.name}: {folded} names under {lines} warning lines`)
				end
				if withOpen < wanted(screen.device, 1, 6) then
					table.insert(problems, `{screen.name}: {withOpen} rows with an open area of {open} lines`)
				end
				if picker.compact ~= (screen.device == "phone") or picker.list.row < 44 then
					table.insert(problems, `{screen.name}: the rows {picker.list.row}`)
				end
			end
			T.expect(problems).toEqual({})
			-- the window reads the column and its rows, its open area is a FoldRow's, and a portal passes its two dangers
			-- as one line
			local src = fs.readFile("src/client/UI/Screens/AreaPicker.luau")
			T.expect(string.find(src, "local A = WorldLayout.AREA_PICKER", 1, true) ~= nil).toBe(true)
			T.expect(string.find(src, "ROW_HEIGHT", 1, true)).toBe(nil)
			for _, field in { "A.compactRow", "A.row", "A.header", "A.gap", "A.rowGap", "A.pad", "FoldRow.new(s, {" } do
				T.expect(`{field} {string.find(src, field, 1, true) ~= nil}`).toBe(`{field} true`)
			end
			local fold = fs.readFile("src/client/UI/Components/FoldRow.luau")
			for _, line in { `FoldRow.GAP = {A.openGap}`, `FoldRow.BOTTOM = {A.openBottom}`, "FoldRow.INDENT = 20" } do
				T.expect(`{line} {string.find(fold, line, 1, true) ~= nil}`).toBe(`{line} true`)
			end
			local controller = fs.readFile("src/client/Controllers/WorldController.luau")
			local merged = 'if both then { Text.now("portal.warnBoth", { level = target.minLevel }) } else warnings'
			T.expect(string.find(controller, merged, 1, true) ~= nil).toBe(true)
			-- the touch rows stay touch targets
			T.expect(WorldLayout.AREA_PICKER.compactRow >= 44).toBe(true)
		end
	)

	-- UI package C's tabs (owner 2026-11-10, "too much text, things covering each other"; the plan found the journal's
	-- "Tygodniowe" past the strip's end): the journal is wide enough that its six tabs fit their strip whole on every
	-- screen, 1280x720 too (WindowFrame.tabFit, the strip less the selected tab's frame at both ends), and its list
	-- starts under the strip.
	T.it("quest journal: the six tabs fit their strip whole on every screen", function()
		local src = fs.readFile("src/client/UI/Screens/QuestJournal.luau")
		T.expect(
			string.find(src, "local stripBottom = WindowFrame.tabStrip(true).height + WindowFrame.TAB_EDGE", 1, true)
				~= nil
		).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local room = contentOf("quests", screen).w - 2 * WindowFrame.TAB_EDGE
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local labels = {}
				for _, id in { "main", "daily", "side", "contract", "boss", "weekly" } do
					table.insert(labels, t[`quest.tab.{id}`])
				end
				local fit = WindowFrame.tabFit(labels, room)
				if fit.scroll then
					table.insert(problems, `{screen.name} {lang}: the tabs need {fit.width} > {room}`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("emote wheel: inside the screen under the top bar, no part over another", function()
		T.expect(readsWindowsLayer("src/client/UI/Screens/EmoteWheel.luau")).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local layer = { w = screen.w, h = screen.h }
			local wheel = WorldLayout.emoteWheel(layer, screen.bar)
			local area = { left = 0, top = screen.bar, right = screen.w, bottom = screen.h }
			for i, r in WorldLayout.emoteRects(layer, wheel, wheel.page) do
				if not inside(r, area) then
					table.insert(problems, `{screen.name}: part {i} of the wheel off the screen`)
				end
			end
			if wheel.radius < WorldLayout.EMOTE.minRadius then
				table.insert(problems, `{screen.name}: radius {wheel.radius}`)
			end
			-- a page of 1 to `page` emotes: the buttons, the centre disc, the arrows and the title never overlap
			for count = 1, wheel.page do
				local rects = WorldLayout.emoteRects(layer, wheel, count)
				for i = 1, #rects do
					for j = i + 1, #rects do
						if overlaps(rects[i], rects[j]) then
							table.insert(problems, `{screen.name}: {count} emotes, part {i} over part {j}`)
						end
					end
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("fishing: the panel under the top bar, clear of a phone's HUD columns and bottom buttons", function()
		T.expect(readsWindowsLayer("src/client/UI/Screens/FishingGame.luau")).toBe(true)
		local problems: { string } = {}
		for _, screen in screens() do
			local layer = { w = screen.w, h = screen.h }
			local f = WorldLayout.fishing(layer, screen.bar, screen.compact)
			local area = { left = 0, top = screen.bar, right = screen.w, bottom = screen.h }
			if not inside(f.panel, area) then
				table.insert(problems, `{screen.name}: the panel off the screen`)
			end
			if f.bar < 160 then
				table.insert(problems, `{screen.name}: the bar {f.bar} px`)
			end
			if screen.compact then
				for name, r in WorldLayout.phonePlaces(layer, screen.bar) do
					if not WorldLayout.FISHING_FREE[name] and overlaps(f.panel, r) then
						table.insert(problems, `{screen.name}: the panel covers {name}`)
					end
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-11 ("Od znajomych…", "Moje i otrzy…" on the settings' cycling buttons): every value is shown whole.
	-- HUD R02 kontrolki: the cycling buttons became Segmented (2-3 options) and Select (lists); each value stays within
	-- a button's characters in pl and en, and tests/uifit.spec F8 measures the controls' widths.
	T.it("settings: every segmented and listed value is shown whole", function()
		local src = fs.readFile("src/client/UI/Screens/GameMenu.luau")
		local problems: { string } = {}
		local keys: { string } = {}
		local lists = 0
		for list, prefix in string.gmatch(src, 'segmented%(scope, "%w+", "%w+", {([^}]*)}, "([%w%.]+)"%)') do
			lists += 1
			for value in string.gmatch(list, '"(%w+)"') do
				table.insert(keys, `{prefix}.{value}`)
			end
		end
		-- quality, decor, camera, who may join
		T.expect(lists).toBe(4)
		T.expect(string.find(src, "Width = selectWidth(keys),", 1, true) ~= nil).toBe(true)
		for _, key in { "menu.whispers.all", "menu.whispers.friends", "menu.off", "menu.all" } do
			table.insert(keys, key)
		end
		for _, id in { Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC } do
			table.insert(keys, Rarities.get(id).nameKey)
		end
		for _, key in keys do
			for lang, texts in { pl = pl, en = en } do
				local text = assert(texts[key], key)
				if utf8.len(text) > TextCaps.SURFACES.button.chars then
					table.insert(problems, `{lang} {key}: "{text}" over a button's characters`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-11 (known item 3): a phone's panel is bounded by the device's own HUD places (its minimap, its M
	-- zone, the guide bar only where it stands in the M zone), not by the reference phone's.
	T.it("fishing: a phone's panel keeps clear of the device's own places and is as large as they allow", function()
		local problems: { string } = {}
		for _, device in PhoneHud.DEVICES do
			local w, h = PhoneHud.area(device)
			for _, bar in BARS do
				local top = bar / PhoneHud.SCALE
				local hudH = h - top
				local f = WorldLayout.fishing({ w = w, h = h }, top, true)
				local name = `{device.name} bar {bar}`
				for id, place in PhoneHud.places(w, hudH) do
					local r = PhoneHud.rect(place, w, hudH)
					local placed = { left = r.left, top = r.top + top, right = r.right, bottom = r.bottom + top }
					if not WorldLayout.FISHING_FREE[id] and overlaps(f.panel, placed) then
						table.insert(problems, `{name}: the panel covers {id}`)
					end
				end
				-- with no guide bar in the M zone the panel keeps its whole height
				local tall = f.panel.bottom - f.panel.top
				if not PhoneHud.guideInM(w, hudH) and math.abs(tall - WorldLayout.FISHING.compactHeight) > 0.01 then
					table.insert(problems, `{name}: {tall} px tall without the guide bar`)
				end
			end
		end
		T.expect(problems).toEqual({})
	end)

	-- Review 2026-11-11 (a phone's 39-px bar held two lines of Body 20 in a 31-px label): every story line, with its
	-- speaker, fits the bottom bar's label on PC, a tablet and a phone (Small 17 on touch), in pl and en.
	T.it("cutscene: every line fits the bottom bar's label, a phone's in Small 17", function()
		local C = WorldLayout.CUTSCENE
		T.expect(C.minTouch)
			.toBe(
				2 * WorldLayout.SMALL
					+ 2 * constant("src/client/UI/Theme.luau", "\n%s*Medium = (%d+),\n%s*Large = 22")
					+ 8
			)
		T.expect(C.textTouch).toBe(WorldLayout.SMALL)
		local problems: { string } = {}
		for _, screen in screens() do
			if screen.bar ~= 0 then
				continue -- the Modals layer: the bars do not move with Roblox's top bar
			end
			local c = WorldLayout.cutscene({ w = screen.w, h = screen.h }, screen.touch)
			for _, scene in CutsceneData.list do
				for _, line in scene.lines do
					for lang, texts in { pl = pl, en = en } do
						local text = assert(texts[line.key], line.key)
						local speaker = Cutscenes.speakerKey(line)
						if speaker then
							text = `{assert(texts[speaker], speaker)}   {text}`
						end
						local need = TextCaps.lines(text, c.text, c.line.w) * c.text
						if need > c.line.h then
							table.insert(problems, `{screen.name} {lang} {line.key}: {need} of {c.line.h}`)
						end
					end
				end
			end
		end
		T.expect(problems).toEqual({})
		local src = fs.readFile("src/client/UI/Screens/Cutscene.luau")
		for _, needle in
			{
				"local C = WorldLayout.CUTSCENE",
				"Vector2.new(0, if use(touch) then C.minTouch else 0)",
				"TextSize = sized(Theme.TextSize.Large, Theme.TextSize.Small),",
				"return UDim2.new(1, -(if use(touch) then C.cutTouch else C.cut), 1, -C.inset)",
			}
		do
			T.expect({ needle, string.find(src, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
	end)

	-- Review 2026-11-11 (party "Lider" 40 and board "Zamień" 30 high in a phone's rows, guild actions 36-38): a Button in
	-- E's screens is at least Theme.Size.MinTouch (44) high, or its height picks the device (a touch branch, as
	-- SkillsWindow/PathTab's `if touch then MinTouch else ButtonHeightSmall`); 40 is PC's (UI-ZASADY §7). The height is
	-- the last argument of the Size's UDim2: a number, a Theme.Size token, or the nearest `local` above the button
	-- (one step of + or -); a height the spec cannot read (a parameter, WorldLayout's numbers) is not judged.
	T.it("E's buttons: no height under 44 on touch without a touch branch", function()
		local theme = fs.readFile("src/client/UI/Theme.luau")
		-- PC-only buttons (40, ButtonHeightSmall, is PC's own height): the file and the Size's text
		local PC_ONLY = {
			-- the hotkey section is hidden on touch (no keyboard)
			{
				file = "src/client/UI/Screens/GameMenu.luau",
				size = "UDim2.fromOffset(160, Theme.Size.ButtonHeightSmall)",
			},
		}
		local function split(args: string): { string }
			local out, depth, start = {}, 0, 1
			for i = 1, #args do
				local c = string.sub(args, i, i)
				if c == "(" or c == "{" then
					depth += 1
				elseif c == ")" or c == "}" then
					depth -= 1
				elseif c == "," and depth == 0 then
					table.insert(out, string.sub(args, start, i - 1))
					start = i + 1
				end
			end
			table.insert(out, string.sub(args, start))
			return out
		end
		local function trim(text: string): string
			return (string.gsub(text, "^%s*(.-)%s*$", "%1"))
		end
		-- the value of a height expression, nil when the spec cannot read it
		local function value(expr: string, lines: { string }, at: number, depth: number): number?
			expr = trim(expr)
			local n = tonumber(expr)
			if n then
				return n
			end
			local tokenName = string.match(expr, "^Theme%.Size%.([%w_]+)$")
			if tokenName then
				return tonumber(string.match(theme, `\n%s*{tokenName} = (%d+)`))
			end
			local a, op, b = string.match(expr, "^([%w_%.]+)%s*([%+%-])%s*(%d+)$")
			if a and op and b and depth < 3 then
				local base = value(a, lines, at, depth + 1)
				if base then
					return if op == "+" then base + tonumber(b) :: number else base - tonumber(b) :: number
				end
				return nil
			end
			if string.match(expr, "^[%a_][%w_]*$") and depth < 3 then
				for i = at, 1, -1 do
					local found = string.match(lines[i], `^%s*local {expr} = (.+)$`)
					if found then
						if string.find(string.lower(found), "touch", 1, true) then
							return 44
						end
						return value(found, lines, i - 1, depth + 1)
					end
				end
			end
			return nil
		end
		local problems: { string } = {}
		local checked = 0
		local function check(path: string)
			local lines = string.split(fs.readFile(path), "\n")
			for i, line in lines do
				if not string.find(line, "Button%(%s*[%w_]+%s*,%s*{%s*$") then
					continue
				end
				local indent = #(string.match(line, "^(\t*)") or "")
				-- the call's Size (its continuation lines are deeper than the Size line)
				for j = i + 1, math.min(#lines, i + 40) do
					local own = #(string.match(lines[j], "^(\t*)") or "")
					if own <= indent then
						break
					end
					local first = string.match(lines[j], "^%s*Size = (.+)$")
					if first and own == indent + 1 then
						local expr = first
						for k = j + 1, #lines do
							if #(string.match(lines[k], "^(\t*)") or "") <= own then
								break
							end
							expr ..= " " .. trim(lines[k])
						end
						checked += 1
						if string.find(string.lower(expr), "touch", 1, true) then
							break
						end
						local offset = string.match(expr, "UDim2%.fromOffset(%b())")
						local args = offset or string.match(expr, "UDim2%.new(%b())")
						if not args then
							break
						end
						local parts = split(string.sub(args, 2, -2))
						if not offset and tonumber(trim(parts[3] or "")) ~= 0 then
							break -- a height by the parent's scale: the parent's own height is judged where it is set
						end
						local height = value(parts[#parts], lines, j, 0)
						local allowed = false
						for _, pc in PC_ONLY do
							allowed = allowed or (pc.file == path and string.find(expr, pc.size, 1, true) ~= nil)
						end
						if height and height < 44 and not allowed then
							table.insert(problems, `{path}:{j}: {trim(expr)}`)
						end
						break
					end
				end
			end
		end
		local function walk(dir: string)
			local names = fs.readDir(dir)
			table.sort(names)
			for _, name in names do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					walk(path)
				elseif string.sub(name, -5) == ".luau" and TextScan.ownerOfFile(path) == "E" then
					check(path)
				end
			end
		end
		walk("src/client/UI/Screens")
		T.expect(problems).toEqual({})
		T.expect(checked > 80).toBe(true)
	end)

	T.it("the sections of E's windows have their defaults in Folds/World or Folds/Menu", function()
		local mine: { [string]: boolean } = {}
		for _, area in Folds do
			if area.name == "World" or area.name == "Menu" then
				for id in area.folds do
					mine[id] = true
				end
			end
		end
		local files = {
			"src/client/UI/Screens/RankingsWindow.luau",
			"src/client/UI/Screens/QuestBoard.luau",
			"src/client/UI/Screens/QuestJournal.luau",
			"src/client/UI/Screens/GameMenu.luau",
			"src/client/UI/Screens/AchievementsWindow/BestiaryTab.luau",
			"src/client/UI/Screens/WorldMap/Panels.luau",
			"src/client/UI/Screens/WorldMap/DetailCard.luau",
			"src/client/UI/Screens/GuildWindow/Overview.luau",
			"src/client/UI/Screens/GuildWindow/Settings.luau",
			"src/client/UI/Screens/GuildWindow/Goals.luau",
			"src/client/UI/Screens/BloodMoonWindow.luau",
		}
		local found = 0
		for _, path in files do
			local src = fs.readFile(path)
			for id in string.gmatch(src, 'Section%.new%(%s*[%w_]+%s*,%s*{%s*Id%s*=%s*"([%w_]+)"') do
				found += 1
				T.expect(`{path} {id} {mine[id] == true}`).toBe(`{path} {id} true`)
			end
			for id in string.gmatch(src, 'Section%.state%(%s*[%w_]+%s*,%s*"([%w_]+)"') do
				found += 1
				T.expect(`{path} {id} {mine[id] == true}`).toBe(`{path} {id} true`)
			end
		end
		T.expect(found >= 8).toBe(true)
	end)

	T.it("every text field's placeholder in E's windows fits the field's 20 characters", function()
		-- UI-ZASADY §2 (placeholder pola: 20): the character name's limits are filled with their real numbers (3-16),
		-- anything else with TextCaps' samples.
		local args = { min = Config.CharacterName.MinLength, max = Config.CharacterName.MaxLength }
		local cap = TextCaps.SURFACES.placeholder.chars
		local found, problems = 0, {}
		local function walk(dir: string)
			for _, name in fs.readDir(dir) do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					walk(path)
				elseif string.sub(name, -5) == ".luau" and TextScan.ownerOfFile(path) == "E" then
					local src = fs.readFile(path)
					for key in string.gmatch(src, 'Placeholder%a*%s*=%s*Text%.T%(%s*scope%s*,%s*"([%w_%.]+)"') do
						found += 1
						for lang, strings in { pl = pl, en = en } :: { [string]: { [string]: string } } do
							local filled = string.gsub(strings[key] or "", "{(%w+)}", function(arg: string): string?
								local value = (args :: { [string]: number })[arg]
								return if value then tostring(value) else nil
							end)
							local chars = TextCaps.chars(TextCaps.expand(filled))
							if chars > cap then
								table.insert(problems, `{lang} {key} ({chars}): {filled}`)
							end
						end
					end
				end
			end
		end
		walk("src/client/UI")
		T.expect(problems).toEqual({})
		T.expect(found >= 10).toBe(true)
	end)

	T.it("a portal to a red zone above the player's level names both dangers in the modal's one line", function()
		-- Review 2026-11-10: the level warning waited unseen under "Więcej ▸" behind the red zone's line. Both dangers
		-- make one line of at most 90 characters (portal.warnBoth), and "Więcej ▸" keeps the red zone's full sentence.
		local src = fs.readFile("src/client/Controllers/WorldController.luau")
		local message = 'Message = if both then Text.now("portal.warnBoth", { level = target.minLevel })'
		local details = 'Details = if both then Text.now("portal.warnRed") else nil'
		T.expect(string.find(src, message, 1, true) ~= nil).toBe(true)
		T.expect(string.find(src, details, 1, true) ~= nil).toBe(true)
		for lang, strings in { pl = pl, en = en } :: { [string]: { [string]: string } } do
			local text = strings["portal.warnBoth"] or ""
			local ok, why = TextCaps.check("modalBody", TextCaps.expand(text))
			T.expect(`{lang} {ok} {why} {string.find(text, "{level}", 1, true) ~= nil}`).toBe(`{lang} true nil true`)
		end
	end)
end)
