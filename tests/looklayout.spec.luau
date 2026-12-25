--!strict
-- Logic/LookLayout: the creator and the appearance window (docs/zespol/kreator/okno/OKNO.md) on PC, tablets and the
-- phones of Logic/PhoneHud under Roblox's top bar of 0, 36 and 58 px: every part inside its board, none over another
-- but what is meant to stand over the figure, touch targets of 44 real px, a phone's shelf with a part of the next row
-- in view, the tiles as large as the mock-up's on PC and the name, its status and the errors inside the footer row.

local BodyLooks = require("../src/shared/Data/BodyLooks")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local Config = require("../src/shared/Config")
local Format = require("../src/shared/Util/Format")
local StarterOutfits = require("../src/shared/Data/StarterOutfits")
local LookLayout = require("../src/shared/Logic/LookLayout")
local LookShots = require("../src/shared/Logic/LookShots")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local UiScale = require("../src/shared/Logic/UiScale")
local WindowFrame = require("../src/shared/Logic/WindowFrame")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

type Rect = LookLayout.Rect
type Case = { name: string, area: LookLayout.Size, opts: LookLayout.Options }

-- how many choices each field has, for a man and for a woman (owner 2026-12-25: fewer tiles, no beards)
local function countsOf(sex: string?): { [string]: number }
	local out: { [string]: number } = { body = #BodyLooks.presets, outfit = LookLayout.K.columnsOutfit }
	for _, field in CharacterLook.FIELDS do
		out[field.key] = #CharacterLook.choices(field.key, sex)
	end
	return out
end
local COUNTS = countsOf(nil)
local COUNTS_F = countsOf("f")

local function cases(): { Case }
	local out: { Case } = {}
	for _, creator in { true, false } do
		local kind = if creator then "creator" else "game"
		local pc = if creator then LookLayout.CREATOR else LookLayout.GAME
		table.insert(out, {
			name = `{kind} PC`,
			area = { w = pc.w, h = pc.h - WindowFrame.HEADER },
			opts = { touch = false, compact = false, creator = creator },
		})
		for _, bar in { 0, 36, 58 } do
			for _, size in { { 1024, 768 }, { 1180, 820 }, { 1366, 1024 } } do
				local k = UiScale.factor(size[1], size[2], true)
				table.insert(out, {
					name = `{kind} tablet {size[1]}x{size[2]} bar {bar}`,
					area = { w = size[1] / k, h = (size[2] - bar) / k - WindowFrame.HEADER },
					opts = { touch = true, compact = false, creator = creator },
				})
			end
			for _, device in PhoneHud.DEVICES do
				local w, h = PhoneHud.area(device, bar)
				table.insert(out, {
					name = `{kind} phone {device.name} bar {bar}`,
					area = { w = w, h = h - WindowFrame.HEADER_COMPACT },
					opts = { touch = true, compact = true, creator = creator },
				})
			end
		end
	end
	return out
end

local function inside(a: Rect, b: Rect): boolean
	return a.left >= b.left - 0.01
		and a.top >= b.top - 0.01
		and a.right <= b.right + 0.01
		and a.bottom <= b.bottom + 0.01
end

local function overlaps(a: Rect, b: Rect): boolean
	return a.left < b.right - 0.01 and b.left < a.right - 0.01 and a.top < b.bottom - 0.01 and b.top < a.bottom - 0.01
end

local function show(r: Rect): string
	return string.format("%.0f,%.0f..%.0f,%.0f", r.left, r.top, r.right, r.bottom)
end

T.describe("LookLayout", function()
	T.it(
		"the boards, the tabs and the row stand on the wood without touching; the left board holds the figure",
		function()
			local bad: { string } = {}
			for _, case in cases() do
				local l = LookLayout.window(case.area, case.opts)
				local whole: Rect = { left = 0, top = 0, right = case.area.w, bottom = case.area.h }
				local parts = { left = l.left, right = l.right, tabs = l.tabs, row = l.row }
				for name, r in parts do
					if not inside(r, whole) then
						table.insert(bad, `{case.name}: {name} {show(r)} out of the window`)
					end
					for other, o in parts do
						if name < other and overlaps(r, o) then
							table.insert(bad, `{case.name}: {name} over {other}`)
						end
					end
				end
				local onLeft: { [string]: Rect } = { preview = l.preview }
				for i, r in l.classes do
					onLeft[`class {i}`] = r
					if r.right - r.left < l.hit then
						table.insert(bad, `{case.name}: a class only {r.right - r.left} wide`)
					end
				end
				if l.info then
					onLeft.info = l.info
				end
				if l.switch and not case.opts.compact then
					onLeft.switch = l.switch
				end
				for name, r in onLeft do
					if not inside(r, l.left) then
						table.insert(bad, `{case.name}: {name} {show(r)} off its board`)
					end
					for other, o in onLeft do
						if name < other and overlaps(r, o) then
							table.insert(bad, `{case.name}: {name} over {other}`)
						end
					end
				end
				if #l.classes ~= (if case.opts.creator then 4 else 0) then
					table.insert(bad, `{case.name}: {#l.classes} classes`)
				end
				-- over the figure: the tools at its bottom, on a phone the switch at its top, the head between them
				if not inside(l.tools, l.preview) or not inside(l.picker, l.right) then
					table.insert(bad, `{case.name}: the tools or the picker out of place`)
				end
				local free = l.tools.top - (if l.switch then l.switch.bottom else l.preview.top)
				if free < 90 then
					table.insert(bad, `{case.name}: only {free} px of the figure free`)
				end
				if l.tabs.bottom - l.tabs.top < l.hit or l.tools.bottom - l.tools.top < l.hit then
					table.insert(bad, `{case.name}: a tab or a tool lower than {l.hit}`)
				end
				if case.opts.touch and l.hit * PhoneHud.SCALE < 44 then
					table.insert(bad, `{case.name}: a target of {l.hit} px`)
				end
			end
			T.expect(bad).toEqual({})
		end
	)

	T.it("every page: its cells inside the shelf, none over another, the swatches a touch target", function()
		local bad: { string } = {}
		for _, case in cases() do
			local l = LookLayout.window(case.area, case.opts)
			local size = { w = l.picker.right - l.picker.left, h = l.picker.bottom - l.picker.top }
			for _, tab in if case.opts.creator then LookShots.CREATOR_TABS else LookShots.TABS do
				for i = 1, 4 do
					local buy, woman = i % 2 == 0, i > 2
					local name = `{case.name} {tab}{if buy then " (paid)" else ""}{if woman then " (a woman)" else ""}`
					local p = LookLayout.page(size, tab, {
						touch = case.opts.touch,
						compact = case.opts.compact,
						buy = buy,
						counts = if woman then COUNTS_F else COUNTS,
					})
					local shelfH = p.shelf.bottom - p.shelf.top
					if p.name.bottom > p.shelf.top or p.shelf.bottom > size.h + 0.01 then
						table.insert(bad, `{name}: the name, the shelf and the page overlap`)
					end
					local canvas: Rect = { left = 0, top = 0, right = p.canvas.w, bottom = p.canvas.h }
					local cells: { Rect } = {}
					for _, s in p.sections do
						if s.label then
							table.insert(cells, s.label)
						end
						for i = 1, s.count do
							table.insert(cells, LookLayout.cell(s, i))
						end
						if s.kind ~= "tiles" and s.h < 44 then
							table.insert(bad, `{name}: {s.field} {s.h} high`)
						end
						if case.opts.touch and (s.w < 52 or s.h < 52) and s.kind ~= "strip" then
							table.insert(bad, `{name}: {s.field} {s.w}x{s.h}`)
						end
					end
					for i, a in cells do
						if not inside(a, canvas) then
							table.insert(bad, `{name}: cell {show(a)} out of {show(canvas)}`)
						end
						for j = i + 1, #cells do
							if overlaps(a, cells[j]) then
								table.insert(bad, `{name}: cell {show(a)} over {show(cells[j])}`)
							end
						end
					end
					if p.pinned then
						local s = p.pinned
						local row: Rect = { left = s.left, top = s.top, right = size.w, bottom = s.top + s.h }
						if overlaps(row, p.shelf) or overlaps(row, p.name) or row.bottom > size.h + 0.01 then
							table.insert(bad, `{name}: the colours over the shelf or the name, or under the board`)
						end
						local shown = (row.right - row.left) / s.w
						if shown < (if case.opts.compact then 4 else s.count) - 0.01 then
							table.insert(bad, `{name}: only {string.format("%.1f", shown)} colours in view`)
						end
					end
					for i, r in p.sliders do
						if r.bottom > size.h + 0.01 or r.bottom - r.top < 44 or overlaps(r, p.shelf) then
							table.insert(bad, `{name}: slider {i} {show(r)}`)
						end
					end
					-- a shelf that scrolls shows more than one row, and never a whole number of them on a phone
					local first = p.sections[1]
					if case.opts.compact and first.h < 72 then
						table.insert(bad, `{name}: tiles only {first.h} high`)
					end
					if case.opts.compact and tab ~= "body" and p.canvas.h > shelfH + 1 then
						local rows = (shelfH - first.top) / (first.h + first.gap)
						if rows < 1.2 or rows % 1 < 0.15 or rows % 1 > 0.9 then
							table.insert(bad, `{name}: {string.format("%.2f", rows)} rows in view`)
						end
					end
				end
			end
		end
		T.expect(bad).toEqual({})
	end)

	T.it(
		"PC: the hair, the beards, the faces and the silhouettes without a scroll, as large as in the mock-up",
		function()
			local want =
				{ creator = { hair = 140, face = 160, body = 300 }, game = { hair = 118, face = 118, body = 225 } }
			for _, creator in { true, false } do
				local kind = if creator then "creator" else "game"
				local pc = if creator then LookLayout.CREATOR else LookLayout.GAME
				local l = LookLayout.window(
					{ w = pc.w, h = pc.h - WindowFrame.HEADER },
					{ touch = false, compact = false, creator = creator }
				)
				local size = { w = l.picker.right - l.picker.left, h = l.picker.bottom - l.picker.top }
				for tab, least in (want :: any)[kind] do
					for _, counts in { COUNTS, COUNTS_F } do
						local p =
							LookLayout.page(size, tab, { touch = false, compact = false, buy = false, counts = counts })
						T.expect({ kind, tab, p.canvas.h <= p.shelf.bottom - p.shelf.top }).toEqual({ kind, tab, true })
						T.expect({ kind, tab, p.sections[1].h >= least }).toEqual({ kind, tab, true })
						T.expect(p.sections[1].columns).toBe(if tab == "face" then 4 else 6)
					end
				end
			end
		end
	)

	T.it("the five outfits stand in one row without a scroll, their heads and names in view", function()
		for _, case in cases() do
			if case.opts.creator then
				local l = LookLayout.window(case.area, case.opts)
				local p = LookLayout.page(
					{ w = l.picker.right - l.picker.left, h = l.picker.bottom - l.picker.top },
					"outfit",
					{ touch = case.opts.touch, compact = case.opts.compact, buy = false, counts = COUNTS }
				)
				local s = p.sections[1]
				T.expect({ case.name, s.columns, p.canvas.h <= p.shelf.bottom - p.shelf.top + 0.01 })
					.toEqual({ case.name, 5, true })
				-- the head and the shoulders over the 30 px of the name
				T.expect({ case.name, s.h - 30 >= 0.62 * s.w }).toEqual({ case.name, true })
				for _, t in { pl, en } :: { { [string]: string } } do
					for _, classId in StarterOutfits.ROWS do
						for _, starter in StarterOutfits.of(classId) do
							local width = TextCaps.width(t[`look.outfit.{starter.id}`], 13)
							T.expect({ case.name, starter.id, width <= s.w - 8 })
								.toEqual({ case.name, starter.id, true })
						end
					end
				end
			end
		end
	end)

	T.it("the switch and the buttons leave the figure most of its frame, a PC's all but the dais", function()
		for _, case in cases() do
			local window = LookLayout.window(case.area, case.opts)
			local cover = LookLayout.cover(window)
			T.expect({ case.name, cover.top + cover.bottom < 0.55 }).toEqual({ case.name, true })
			if not case.opts.compact then
				T.expect({ case.name, cover.top }).toEqual({ case.name, 0 })
			end
		end
	end)

	T.it("every field of the look has its tab", function()
		for _, field in CharacterLook.FIELDS do
			local tab = LookLayout.tabOf(field.key)
			T.expect({ field.key, table.find(LookShots.TABS, tab) ~= nil }).toEqual({ field.key, true })
		end
		T.expect(LookLayout.tabOf("skin")).toBe("face")
		T.expect(LookLayout.tabOf("hairColor")).toBe("hair")
		T.expect(LookLayout.tabOf("paintColor")).toBe("extras")
		T.expect(LookLayout.tabOf("body")).toBe("body")
	end)

	T.it("a shelf opens on the picked tile", function()
		T.expect(LookLayout.scrollTo(4, 90, 150, 400)).toBe(0)
		T.expect(LookLayout.scrollTo(200, 290, 150, 400)).toBe(170)
		T.expect(LookLayout.scrollTo(310, 396, 150, 400)).toBe(250)
	end)

	T.it("the row under the boards: the name, its dice and the button; the price and the reason", function()
		local bad: { string } = {}
		local function fill(text: string): string
			local args: { [string]: number } =
				{ min = Config.CharacterName.MinLength, max = Config.CharacterName.MaxLength }
			return (
				string.gsub(text, "{(%w+)}", function(arg: string): string?
					return if args[arg] then tostring(args[arg]) else nil
				end)
			)
		end
		for _, case in cases() do
			local l = LookLayout.window(case.area, case.opts)
			local width = l.row.right - l.row.left
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				if case.opts.creator then
					local f = LookLayout.nameRow(width, l, TextCaps.width(t["charSelect.create.name"], 17))
					local typed = TextCaps.width(string.rep("x", Config.CharacterName.MaxLength), 20)
					if
						f.field.right - f.field.left < 300
						or f.dice.right > f.button.left
						or f.field.right > f.dice.left
					then
						table.insert(bad, `{case.name} {lang}: the name row {show(f.field)} {show(f.dice)}`)
					end
					if
						TextCaps.width(fill(t["charSelect.create.namePlaceholder"]), 20) + 28
						> f.field.right - f.field.left
					then
						table.insert(bad, `{case.name} {lang}: the placeholder is wider than its field`)
					end
					-- the status shares the field with the typed name: one line, or two small ones
					local room = f.status
					if typed + 14 + room + 14 > f.field.right - f.field.left + 0.01 then
						table.insert(bad, `{case.name}: the status over the typed name`)
					end
					for key, text in t do
						if
							string.sub(key, 1, 11) == "error.name."
							or key == "charSelect.create.checking"
							or key == "charSelect.create.available"
							or key == "error.internal"
							or key == "error.rateLimited"
						then
							if TextCaps.lines(fill(text), 15, room) > 2 then
								table.insert(bad, `{case.name} {lang}: {key} over two lines in {room} px`)
							end
						end
					end
					if TextCaps.width(t["charSelect.create.submit"], 20) + 28 > l.button then
						table.insert(bad, `{case.name} {lang}: "Create and play" wider than its button`)
					end
				else
					local room = width - l.button - 16 - 30
					local dearest = CharacterLook.changeCost({ level = Config.MaxLevel })
					local price = string.gsub(t["look.cost.gold"], "{gold}", Format.number(dearest))
					for _, text in { price, t["look.cost.free"], t["look.cost.barber"] } do
						if TextCaps.lines(text, 20, room) > 1 then
							table.insert(bad, `{case.name} {lang}: "{text}" over one line`)
						end
					end
					for _, key in
						{
							"look.error.bad",
							"look.error.same",
							"look.error.barber",
							"look.error.gold",
							"look.error.locked",
						}
					do
						if TextCaps.lines(t[key], 17, room) > 1 then
							table.insert(bad, `{case.name} {lang}: {key} over one line`)
						end
					end
					if TextCaps.width(t["look.apply"], 20) + 28 > l.button then
						table.insert(bad, `{case.name} {lang}: "Change appearance" wider than its button`)
					end
				end
			end
		end
		T.expect(bad).toEqual({})
	end)

	T.it('"Man | Woman" stands in the title band between the title and the end (or the ×)', function()
		local bad: { string } = {}
		-- Theme.Padding.Small, UI/Wood PLAQUE_PAD and PLAQUE_MIN, Theme.TextSize (Body on a phone, Large)
		local gap, plaquePad, plaqueMin = 8, 30, 140
		for _, case in cases() do
			local compact = case.opts.compact
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local word = math.max(TextCaps.width(t["look.sex.m"], 17), TextCaps.width(t["look.sex.f"], 17))
				local switch = 2
					* (math.ceil(word) + (if compact then LookLayout.SEX.padCompact else LookLayout.SEX.pad))
				local title = if case.opts.creator then t["charSelect.create.heading"] else t["window.look.title"]
				local plaque = math.max(plaqueMin, TextCaps.width(title, if compact then 20 else 26) + 2 * plaquePad)
				local close = if case.opts.creator
					then 0
					else (if compact then WindowFrame.CLOSE_WIDE else WindowFrame.CLOSE) + gap
				local from = case.area.w - WindowFrame.CLOSE_INSET - close - switch
				if from < case.area.w / 2 + plaque / 2 + 4 then
					table.insert(
						bad,
						`{case.name} {lang}: the switch from {from}, the title to {case.area.w / 2 + plaque / 2}`
					)
				end
			end
		end
		T.expect(LookLayout.SEX.height <= WindowFrame.HEADER_COMPACT).toBe(true)
		T.expect(bad).toEqual({})
	end)

	T.it("the tabs fit over the right board with their pictures", function()
		local bad: { string } = {}
		for _, case in cases() do
			local l = LookLayout.window(case.area, case.opts)
			for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
				local words: { number } = {}
				local art: { boolean } = {}
				for i, tab in if case.opts.creator then LookShots.CREATOR_TABS else LookShots.TABS do
					words[i] = TextCaps.width(t[`look.tab.{tab}`], 17)
					art[i] = true
				end
				local widths, pad = LookLayout.tabWidths(l.tabs.right - l.tabs.left, words, art, case.opts.compact)
				local total = (#widths - 1) * LookLayout.TAB.gap
				for _, w in widths do
					total += w
				end
				if pad < 4 or total > l.tabs.right - l.tabs.left + 0.01 then
					table.insert(bad, `{case.name} {lang}: tabs {total} in {l.tabs.right - l.tabs.left}, padding {pad}`)
				end
			end
		end
		T.expect(bad).toEqual({})
	end)
end)
