--!strict
-- The places of Logic/LookLayout for the preview uklad.html (renderuj.sh runs it): window.UKLAD = { pc, gra, tel }.
--   lune run docs/zespol/kreator/okno/uklad.luau OUT.js

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local BodyLooks = require("../../../../src/shared/Data/BodyLooks")
local ClassLooks = require("../../../../src/shared/Data/ClassLooks")
local StarterOutfits = require("../../../../src/shared/Data/StarterOutfits")
local LookLayout = require("../../../../src/shared/Logic/LookLayout")
local LookShots = require("../../../../src/shared/Logic/LookShots")
local TextCaps = require("../../../../src/shared/Logic/TextCaps")
local WindowFrame = require("../../../../src/shared/Logic/WindowFrame")
local pl = require("../../../../src/shared/Data/Localization/pl") :: { [string]: string }

local outfits: { [string]: any } = {}
for _, classId in StarterOutfits.ROWS do
	local list = {}
	for i, starter in StarterOutfits.of(classId) do
		list[i] = { cell = StarterOutfits.picture(starter.id), name = pl[`look.outfit.{starter.id}`] }
	end
	outfits[classId] = list
end

local COUNTS: { [string]: number } = {
	face = #ClassLooks.FACES,
	brows = #ClassLooks.BROWS,
	eyes = #ClassLooks.EYE_COLORS,
	skin = #ClassLooks.SKINS,
	hair = #ClassLooks.HAIRS,
	hairColor = #ClassLooks.HAIR_COLORS,
	beard = #ClassLooks.BEARDS,
	detail = #ClassLooks.DETAILS,
	paint = #ClassLooks.PAINTS,
	paintColor = #ClassLooks.PAINT_COLORS,
	body = #BodyLooks.presets,
	outfit = LookLayout.K.columnsOutfit,
}

local out: { [string]: any } = {}
for name, case in
	{
		pc = { w = 1400, h = 810, x = 260, y = 164, header = WindowFrame.HEADER, creator = true, phone = false },
		gra = { w = 1240, h = 720, x = 340, y = 180, header = WindowFrame.HEADER, creator = false, phone = false },
		-- the phone of the mock-up: 998 x 461 with Roblox's top bar over it
		tel = { w = 998, h = 418, x = 0, y = 43, header = WindowFrame.HEADER_COMPACT, creator = true, phone = true },
	} :: { [string]: any }
do
	local window = LookLayout.window(
		{ w = case.w, h = case.h - case.header },
		{ touch = case.phone, compact = case.phone, creator = case.creator }
	)
	local size = { w = window.picker.right - window.picker.left, h = window.picker.bottom - window.picker.top }
	local pages: { [string]: any } = {}
	for tab in LookLayout.PAGES do
		local options = { touch = case.phone, compact = case.phone, buy = tab == "beard", counts = COUNTS }
		local places = LookLayout.page(size, tab, options) :: any
		for _, s in places.sections do
			s.cells = {}
			for i = 1, s.count do
				s.cells[i] = LookLayout.cell(s, i)
			end
		end
		if places.pinned then
			places.pinned.cells = {}
			for i = 1, places.pinned.count do
				places.pinned.cells[i] = LookLayout.cell(places.pinned, i)
			end
		end
		pages[tab] = places
	end
	local words: { number } = {}
	local art: { boolean } = {}
	for i, tab in if case.creator then LookShots.CREATOR_TABS else LookShots.TABS do
		words[i] = TextCaps.width(pl[`look.tab.{tab}`], 17)
		art[i] = true
	end
	local widths, pad = LookLayout.tabWidths(window.tabs.right - window.tabs.left, words, art, case.phone)
	out[name] = {
		window = window,
		pages = pages,
		tabs = widths,
		pad = pad,
		frame = case,
		name = if case.creator
			then LookLayout.nameRow(window.row.right - window.row.left, window, TextCaps.width("Imię bohatera", 17))
			else nil,
	}
end
out.outfits = outfits
fs.writeFile(process.args[1], `window.UKLAD = {serde.encode("json", out)};\n`)
