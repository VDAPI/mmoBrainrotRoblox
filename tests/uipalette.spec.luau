--!strict
-- S135 "Parchment and iron": every colour pair of the interface palette (Data/UiPalette.PAIRS) meets its WCAG minimum
-- (Logic/Contrast), the rarity colours have readable parchment / night variants, the class and element colours can be
-- made readable on both surfaces, Logic/Contrast gives the numbers the wiki used before (S44), and Logic/TextCase
-- upper-cases Polish letters.

local Classes = require("../src/shared/Data/Classes")
local Contrast = require("../src/shared/Logic/Contrast")
local Elements = require("../src/shared/Data/Elements")
local LevelBand = require("../src/shared/Logic/LevelBand")
local Rarities = require("../src/shared/Data/Rarities")
local T = require("./Test")
local TextCase = require("../src/shared/Logic/TextCase")
local TokensCss = require("../tools/WikiData/TokensCss")
local UiPalette = require("../src/shared/Data/UiPalette")

local describe, it, expect = T.describe, T.it, T.expect

local function isHex(hex: any): boolean
	return type(hex) == "string" and string.match(hex, "^#%x%x%x%x%x%x$") ~= nil
end

describe("UiPalette (S135)", function()
	it("has the same roles, all hex, on both surfaces", function()
		for _, name in UiPalette.SURFACES do
			local s = (UiPalette :: any)[name]
			for role, hex in UiPalette.paper :: any do
				expect(isHex(s[role])).toBe(true)
				expect(isHex(hex)).toBe(true)
			end
		end
		for _, group in { UiPalette.brass, UiPalette.resource, UiPalette.zone, UiPalette.currency, UiPalette.pvp } do
			for _, hex in group :: any do
				expect(isHex(hex)).toBe(true)
			end
		end
	end)

	it(
		"keeps family A (R02 F0a): the navy board, the navy iron, the amber button and the parchment for the wiki",
		function()
			expect(UiPalette.paper.surface).toBe("#1E2230")
			expect(UiPalette.paper.raised).toBe("#262B3C")
			expect(UiPalette.paper.sunken).toBe("#151925")
			expect(UiPalette.paper.accent).toBe(UiPalette.accent.base)
			expect(UiPalette.iron.surface).toBe("#1B2230")
			expect(UiPalette.iron.raised).toBe("#2A3344")
			expect(UiPalette.iron.border).toBe(UiPalette.brass.frame)
			expect(UiPalette.parchment.surface).toBe("#EFE3C6")
			expect(UiPalette.wood.base).toBe("#3E2C1F")
			expect(UiPalette.brass.light).toBe("#F3D9A0")
			expect(UiPalette.brass.dark).toBe("#4E3416")
			-- the board is dark: light text on it (AAA) and on the oak around it, the stone tabs, the plaque
			expect(Contrast.contrast(UiPalette.paper.text, UiPalette.paper.surface) >= 7).toBe(true)
			expect(Contrast.contrast(UiPalette.paper.text, UiPalette.paper.raised) >= 7).toBe(true)
			expect(Contrast.contrast(UiPalette.paper.textMuted, UiPalette.paper.sunken) >= UiPalette.MIN_TEXT).toBe(
				true
			)
			expect(Contrast.contrast(UiPalette.paper.text, UiPalette.wood.base) >= UiPalette.MIN_TEXT).toBe(true)
			expect(Contrast.contrast(UiPalette.stone.text, UiPalette.stone.selected) >= UiPalette.MIN_TEXT).toBe(true)
			-- amber: dark text on every tone of the primary button, the amber itself an edge on the board
			for _, tone in { "base", "top", "hot" } do
				local bg = (UiPalette.accent :: any)[tone]
				expect(Contrast.contrast(UiPalette.accent.text, bg) >= UiPalette.MIN_TEXT).toBe(true)
			end
			expect(Contrast.contrast(UiPalette.accent.base, UiPalette.paper.surface) >= UiPalette.MIN_EDGE).toBe(true)
			expect(Contrast.contrast(UiPalette.accent.base, UiPalette.paper.sunken) >= UiPalette.MIN_EDGE).toBe(true)
			for _, group in
				{
					UiPalette.wood,
					UiPalette.stone,
					UiPalette.parchment,
					UiPalette.accent,
					UiPalette.upgrade,
					UiPalette.badge,
					UiPalette.glow,
					UiPalette.slot,
					UiPalette.itemTip.delta,
				}
			do
				for _, hex in group :: any do
					expect(isHex(hex)).toBe(true)
				end
			end
		end
	)

	it("covers the R02 marks: +N plaques, ▲, badges, the slot ring and the comparison colours", function()
		local seen: { [string]: boolean } = {}
		for _, pair in UiPalette.PAIRS do
			seen[pair.what] = true
		end
		for _, key in { "better", "worse", "same" } do
			expect(seen[`itemTip.delta.{key} on itemTip.surface`]).toBe(true)
		end
		for _, key in { "hover", "selected", "ok", "bad" } do
			expect(seen[`slot.{key} on paper.surface`]).toBe(true)
		end
		expect(seen["upgrade.flameText on upgrade.flameDeep"]).toBe(true)
		expect(seen["badge.urgentText on badge.urgent"]).toBe(true)
		expect(seen["accent.text on accent.base"]).toBe(true)
		-- the "same" comparison colour is quieter than the text it stands next to
		local tip = UiPalette.itemTip
		expect(Contrast.contrast(tip.delta.same, tip.surface) < Contrast.contrast(tip.text, tip.surface)).toBe(true)
	end)

	it("every pair meets its minimum (text 4.5:1, edges 3:1)", function()
		expect(#UiPalette.PAIRS > 90).toBe(true)
		local failed = {}
		for _, pair in UiPalette.PAIRS do
			local ratio = Contrast.contrast(pair.fg, pair.bg)
			if ratio < pair.min then
				table.insert(failed, `{pair.what}: {string.format("%.2f", ratio)} < {pair.min}`)
			end
		end
		expect(table.concat(failed, "; ")).toBe("")
	end)

	it("covers every text role on every background of both surfaces", function()
		local seen: { [string]: boolean } = {}
		for _, pair in UiPalette.PAIRS do
			seen[pair.what] = true
		end
		for _, name in UiPalette.SURFACES do
			for _, bg in UiPalette.BACKGROUNDS do
				for _, fg in UiPalette.TEXT_ROLES do
					expect(seen[`{name}.{fg} on {name}.{bg}`]).toBe(true)
				end
			end
			expect(seen[`{name}.accentText on {name}.accent`]).toBe(true)
			expect(seen[`{name}.border on {name}.raised`]).toBe(true)
		end
	end)
end)

describe("S136 pairs: HUD tiles, plates, medals, chat", function()
	local function seen(): { [string]: boolean }
		local out = {}
		for _, pair in UiPalette.PAIRS do
			out[pair.what] = true
		end
		return out
	end

	it("covers the HUD tile, plates, marks, groups, medals, chat and glyphs", function()
		local s = seen()
		for _, role in UiPalette.TEXT_ROLES do
			expect(s[`iron.{role} on the HUD tile`]).toBe(true)
		end
		for _, key in { "normal", "elite", "elite2", "boss" } do
			expect(s[`plate.{key} on the HUD tile`]).toBe(true)
		end
		for key in UiPalette.mark :: { [string]: string } do
			expect(s[`mark.{key} on the HUD tile`]).toBe(true)
		end
		for i in UiPalette.group do
			expect(s[`group[{i}] on the plate badge`]).toBe(true)
		end
		for key in UiPalette.medal :: { [string]: string } do
			expect(s[`medal.{key} on iron.raised`]).toBe(true)
		end
		for _, key in { "trade", "party", "guild", "whisper" } do
			expect(s[`chat.{key} on chat.window`]).toBe(true)
		end
		for key in UiPalette.glyph :: { [string]: string } do
			expect(s[`glyph.{key} on iron.surface`]).toBe(true)
			expect(s[`glyph.{key} on the HUD tile`]).toBe(true)
		end
		for _, key in { "hp", "mana", "energy", "exp" } do
			expect(s[`resource.{key} on resource.track`]).toBe(true)
		end
	end)

	it("mixes the HUD tile with the brightest world", function()
		local hud = Contrast.mix(UiPalette.iron.surface, UiPalette.WORLD_BRIGHT, UiPalette.HUD_ALPHA)
		expect(hud ~= UiPalette.iron.surface).toBe(true)
		expect(Contrast.contrast(UiPalette.iron.text, hud) >= UiPalette.MIN_TEXT).toBe(true)
		expect(UiPalette.HUD_ALPHA > 0 and UiPalette.HUD_ALPHA <= 0.2).toBe(true)
		expect(UiPalette.HUD_TILES[1]).toBe(hud)
	end)

	it("makes data colours readable on the HUD tiles (Theme.readable 'hud')", function()
		-- Theme.readableHex(hex, "hud") = readableOn over the iron backgrounds plus HUD_TILES
		local list = {}
		for _, role in UiPalette.BACKGROUNDS do
			table.insert(list, (UiPalette.iron :: any)[role])
		end
		for _, tile in UiPalette.HUD_TILES do
			table.insert(list, tile)
		end
		for _, hex in { UiPalette.glyph.enemy, UiPalette.map.event, "#E0564A", "#D84A3E" } do
			local out = Contrast.readableOn(hex, list, UiPalette.MIN_TEXT)
			for _, tile in UiPalette.HUD_TILES do
				expect(Contrast.contrast(out, tile) >= UiPalette.MIN_TEXT).toBe(true)
			end
		end
	end)

	it("keeps gold out of parchment text: the medals pass on iron (and on the dark board), not on parchment", function()
		expect(Contrast.contrast(UiPalette.medal.gold, UiPalette.parchment.surface) < UiPalette.MIN_TEXT).toBe(true)
		expect(Contrast.contrast(UiPalette.medal.gold, UiPalette.iron.raised) >= UiPalette.MIN_TEXT).toBe(true)
		expect(Contrast.contrast(UiPalette.medal.gold, UiPalette.paper.raised) >= UiPalette.MIN_TEXT).toBe(true)
	end)

	it("keeps gold for quests on the map (owner 2026-12-15, minimap audit P3)", function()
		-- hue (degrees) and saturation of a hex colour
		local function hueSat(hex: string): (number, number)
			local r, g, b = Contrast.rgb(hex)
			local hi, lo = math.max(r, g, b), math.min(r, g, b)
			if hi == lo then
				return 0, 0
			end
			local d = hi - lo
			local h = if hi == r then ((g - b) / d) % 6 elseif hi == g then (b - r) / d + 2 else (r - g) / d + 4
			return h * 60, d / hi
		end
		local questHue = hueSat(UiPalette.map.quest)
		local map = UiPalette.map :: any
		for _, key in { "vein", "node", "flag", "guide", "famAnimal" } do
			local hue, sat = hueSat(map[key])
			local apart = math.abs(hue - questHue)
			apart = math.min(apart, 360 - apart)
			expect(map[key] ~= map.quest).toBe(true)
			expect(apart >= 15 or sat < 0.3).toBe(true)
		end
		-- the four threat colours of the dots differ from each other
		local seen: { [string]: boolean } = {}
		for _, key in { "threatEasy", "threatEven", "threatHard", "threatDeadly" } do
			expect(seen[map[key]]).toBe(nil)
			seen[map[key]] = true
		end
	end)
end)

describe("Rarity colours on parchment and iron (S135)", function()
	it("names on parchment >= 4.5:1 on the page and the slot, on iron >= 4.5:1, frames on the slot >= 3:1", function()
		for _, r in Rarities.list do
			expect(Contrast.contrast(r.textHex, UiPalette.parchment.surface) >= 4.5).toBe(true)
			expect(Contrast.contrast(r.textHex, UiPalette.parchment.raised) >= 4.5).toBe(true)
			expect(Contrast.contrast(r.nightHex, UiPalette.iron.surface) >= 4.5).toBe(true)
			expect(Contrast.contrast(r.paperHex, UiPalette.parchment.raised) >= 3).toBe(true)
		end
	end)

	it("on the dark board (2026-12-09) the night colours made readable reach 4.5:1 as names, 3:1 as frames", function()
		local backgrounds: { string } = {}
		for _, role in UiPalette.BACKGROUNDS do
			table.insert(backgrounds, (UiPalette.paper :: any)[role])
		end
		for _, r in Rarities.list do
			local name = Contrast.readableOn(r.nightHex, backgrounds, UiPalette.MIN_TEXT)
			local frame = Contrast.readableOn(r.nightHex, backgrounds, UiPalette.MIN_EDGE)
			for _, bg in backgrounds do
				expect(Contrast.contrast(name, bg) >= UiPalette.MIN_TEXT).toBe(true)
				expect(Contrast.contrast(frame, bg) >= UiPalette.MIN_EDGE).toBe(true)
			end
		end
	end)

	it("keeps the S30 ladder as the identity colours", function()
		local hexes = {}
		for _, r in Rarities.list do
			table.insert(hexes, r.hex)
		end
		expect(table.concat(hexes, " ")).toBe("#9DA3AB #F7E36A #4C95FF #FF7F1F #E5302A") -- audyt-plecak2 (P2)
	end)

	-- audyt-plecak2 (P3): one name / frame colour per rarity (nightHex) on the dark board and on iron: >= 4.5:1 as a
	-- name on surface / raised / sunken, >= 3:1 on hover / selected rows and as a frame everywhere. Mythic stays red.
	it("one colour per rarity reads on the board and on iron", function()
		for _, surface in { UiPalette.paper, UiPalette.iron } :: { any } do
			for _, r in Rarities.list do
				for _, role in { "surface", "raised", "sunken" } do
					expect({ r.key, role, Contrast.contrast(r.nightHex, surface[role]) >= UiPalette.MIN_TEXT }).toEqual({
						r.key,
						role,
						true,
					})
				end
				for _, role in UiPalette.BACKGROUNDS do
					expect({ r.key, role, Contrast.contrast(r.nightHex, surface[role]) >= UiPalette.MIN_EDGE }).toEqual({
						r.key,
						role,
						true,
					})
				end
			end
		end
		expect(Rarities.get(Rarities.MYTHIC).nightHex).toBe("#FF6A5E")
	end)

	-- audyt-plecak2 (P2): Unique and Legendary stay apart for the commonest colour blindness (deuteranopia, Machado
	-- 2009 at full severity): the simulated colours differ by more than the old pair did (9.5 in the audit's scale)
	it("keeps Unique and Legendary apart for deuteranopia", function()
		local M = {
			{ 0.367322, 0.860646, -0.227968 },
			{ 0.280085, 0.672501, 0.047413 },
			{ -0.011820, 0.042940, 0.968881 },
		}
		local function lin(c: number): number
			local s = c / 255
			return if s <= 0.04045 then s / 12.92 else ((s + 0.055) / 1.055) ^ 2.4
		end
		local function simulate(hex: string): { number }
			local r, g, b = Contrast.rgb(hex)
			local v = { lin(r), lin(g), lin(b) }
			local out = {}
			for i = 1, 3 do
				out[i] = math.clamp(M[i][1] * v[1] + M[i][2] * v[2] + M[i][3] * v[3], 0, 1)
			end
			return out
		end
		local function distance(a: string, b: string): number
			local x, y = simulate(a), simulate(b)
			return math.sqrt((x[1] - y[1]) ^ 2 + (x[2] - y[2]) ^ 2 + (x[3] - y[3]) ^ 2)
		end
		local unique, legendary = Rarities.get(Rarities.UNIQUE).hex, Rarities.get(Rarities.LEGENDARY).hex
		expect(distance(unique, legendary) > distance("#F2D33A", "#FF9F1C") * 1.5).toBe(true)
	end)
end)

describe("Game-data colours made readable (S135)", function()
	it(
		"class, element and level-band colours reach 4.5:1 on every background role after Contrast.readableOn",
		function()
			local colours: { string } = {}
			for _, id in Classes.order do
				table.insert(colours, (Classes.get(id) :: any).color)
			end
			for _, hex in Elements.COLORS do
				table.insert(colours, hex)
			end
			for _, hex in LevelBand.COLORS do
				table.insert(colours, hex)
			end
			for _, hex in colours do
				for _, name in UiPalette.SURFACES do
					local s = (UiPalette :: any)[name]
					local backgrounds: { string } = {}
					for _, role in UiPalette.BACKGROUNDS do
						table.insert(backgrounds, s[role])
					end
					local fixed = Contrast.readableOn(hex, backgrounds, UiPalette.MIN_TEXT)
					for _, bg in backgrounds do
						expect(Contrast.contrast(fixed, bg) >= UiPalette.MIN_TEXT).toBe(true)
					end
				end
			end
		end
	)
end)

describe("Logic/Contrast (S135, moved from the wiki S44)", function()
	it("gives the WCAG numbers", function()
		expect(Contrast.contrast("#FFFFFF", "#000000")).toBeNear(21, 0.001)
		expect(Contrast.contrast("#B8423A", "#EFE3C6")).toBeNear(4.25, 0.01)
		expect(Contrast.contrast("#2A2016", "#EFE3C6")).toBeNear(12.51, 0.01)
		expect(Contrast.contrast("#C9A45C", "#EFE3C6") < 2).toBe(true)
	end)

	it("matches the wiki's readable colours (tokens.data.css before S135)", function()
		expect(TokensCss.readable("#F2D33A", TokensCss.PANEL_LIGHT, "#000000")).toBe("#72631B")
		expect(TokensCss.readable("#FF9F1C", TokensCss.PANEL_LIGHT, "#000000")).toBe("#8C570F")
		expect(TokensCss.readable("#F2D33A", TokensCss.PANEL_DARK, "#FFFFFF")).toBe("#F2D33A")
		expect(Contrast.readable("#F2D33A", TokensCss.PANEL_LIGHT, TokensCss.MIN_CONTRAST)).toBe("#72631B")
	end)

	it("mixes channels", function()
		expect(Contrast.mix("#000000", "#FFFFFF", 0.5)).toBe("#808080")
		expect(Contrast.mix("#102030", "#102030", 0.3)).toBe("#102030")
	end)
end)

describe("Logic/TextCase (S135)", function()
	it("upper-cases Polish letters and ASCII", function()
		expect(TextCase.upper("łąki, źródło, żółć")).toBe("ŁĄKI, ŹRÓDŁO, ŻÓŁĆ")
		expect(TextCase.upper("Ranga 6/10 · ęń ś")).toBe("RANGA 6/10 · ĘŃ Ś")
		expect(TextCase.upper("abc XYZ 123")).toBe("ABC XYZ 123")
	end)
end)
