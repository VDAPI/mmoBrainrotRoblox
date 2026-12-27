--!strict
-- Owner 2026-12-12 ("some are the same, every one must be distinctive and different"; trails "only while running";
-- weapon effects "the weapon itself must glow, variety!"): every aura, trail and weapon effect has its own look in
-- Data/CosmeticStyles, no two of a kind look alike (layers or colour), trails only run, weapons glow, and no colour of
-- them reads as blood (dark red: Roblox moderated the account once).

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local VfxTextures = require("../src/shared/Data/VfxTextures")

local describe, it, expect = Test.describe, Test.it, Test.expect

local KINDS = { aura = true, trail = true, weapon = true }
local PLACES =
	{ shell = true, core = true, back = true, head = true, feet = true, above = true, heels = true, blade = true }
local DIRS = { up = true, down = true, back = true, right = true, out = true, any = true }
local MATERIALS = { Neon = true, ForceField = true, Glass = true, Ice = true }
local PULSES = { steady = true, breathe = true, flicker = true, beat = true, shift = true }
local MIN_COLOR = 40 -- RGB distance (0-441) between the main colours of two cosmetics of a kind

local function rgb(hex: string): (number, number, number)
	local h = string.gsub(hex, "#", "")
	return tonumber(string.sub(h, 1, 2), 16) :: number,
		tonumber(string.sub(h, 3, 4), 16) :: number,
		tonumber(string.sub(h, 5, 6), 16) :: number
end

local function effects(): { any }
	local out = {}
	for _, def in Cosmetics.list do
		if KINDS[def.kind] then
			table.insert(out, def)
		end
	end
	table.sort(out, function(a, b)
		return a.id < b.id
	end)
	return out
end

-- What a style looks like, without its numbers: the textures and places of its layers and its glow.
local function signature(style: CosmeticStyles.Style): string
	local parts = {}
	for _, l in style.layers do
		table.insert(parts, `{l.texture}@{l.at}{if l.flat then "_flat" else ""}`)
	end
	table.sort(parts)
	local glow = style.glow
	if glow then
		table.insert(parts, `glow:{glow.material}:{glow.pulse}`)
	end
	return table.concat(parts, ",")
end

describe("CosmeticStyles", function()
	it("every aura, trail and weapon effect has its own style", function()
		local missing = {}
		for _, def in effects() do
			if not CosmeticStyles.has(def.id) then
				table.insert(missing, def.id)
			end
		end
		expect(missing).toEqual({})
		for id in CosmeticStyles.list do
			local def = Cosmetics.get(id)
			expect({ id, def ~= nil and KINDS[def.kind] == true }).toEqual({ id, true })
		end
	end)

	it("its layers use known places, directions and textures with sane numbers", function()
		local bad = {}
		for id, style in CosmeticStyles.list do
			expect(#style.layers >= 2).toBe(true)
			for i, l in style.layers do
				local where = `{id}[{i}]`
				if not PLACES[l.at] or not DIRS[l.dir] or not VfxTextures.get(l.texture) then
					table.insert(bad, `{where}: {l.at} {l.dir} {l.texture}`)
				end
				local still = CosmeticStyles.STILL[l.texture]
				if VfxTextures.get(l.texture).grid and not (still and VfxTextures.get(still)) then
					table.insert(bad, `{where}: flipbook {l.texture} without a still image`)
				end
				if
					l.rate <= 0
					or l.life[1] > l.life[2]
					or l.life[1] <= 0
					or l.size[1] < 0
					or l.size[2] < 0
					or l.alpha[1] < 0
					or l.alpha[2] > 1
					or l.light < 0
					or l.light > 1
					or (l.color ~= 1 and l.color ~= 2 and l.color ~= 3)
				then
					table.insert(bad, `{where}: numbers`)
				end
				if (l.at == "shell" and not (l.ring and l.span)) or (l.edge and not l.ring) then
					table.insert(bad, `{where}: shell / edge without its ring`)
				end
			end
		end
		expect(bad).toEqual({})
	end)

	it("no two cosmetics of a kind look alike: other layers and colours apart", function()
		local seen: { [string]: string } = {}
		local byKind: { [string]: { any } } = {}
		for _, def in effects() do
			local style = CosmeticStyles.get(def.id, def.kind) :: CosmeticStyles.Style
			local key = `{def.kind}:{signature(style)}`
			expect({ def.id, seen[key] }).toEqual({ def.id, nil })
			seen[key] = def.id
			byKind[def.kind] = byKind[def.kind] or {}
			table.insert(byKind[def.kind], def)
		end
		local close = {}
		for _, list in byKind do
			for i = 1, #list do
				for j = i + 1, #list do
					local r1, g1, b1 = rgb(list[i].color)
					local r2, g2, b2 = rgb(list[j].color)
					local d = math.sqrt((r1 - r2) ^ 2 + (g1 - g2) ^ 2 + (b1 - b2) ^ 2)
					if d < MIN_COLOR then
						table.insert(close, `{list[i].id} ~ {list[j].id} ({math.floor(d)})`)
					end
				end
			end
		end
		expect(close).toEqual({})
	end)

	it("trails show only while running, weapon effects make the weapon itself glow", function()
		for _, def in effects() do
			local style = CosmeticStyles.get(def.id, def.kind) :: CosmeticStyles.Style
			expect({ def.id, style.run == true }).toEqual({ def.id, def.kind == "trail" })
			if def.kind == "trail" then
				for _, l in style.layers do
					expect({ def.id, l.at }).toEqual({ def.id, "heels" })
				end
			end
			local glow = style.glow
			expect({ def.id, glow ~= nil }).toEqual({ def.id, def.kind == "weapon" })
			if glow then
				expect(MATERIALS[glow.material] == true and PULSES[glow.pulse] == true).toBe(true)
				expect(glow.grow).toBeBetween(1, 1.15)
				expect(glow.alpha).toBeBetween(0, 0.5) -- clearly glowing
				expect(glow.dim >= glow.alpha).toBe(true)
				for _, l in style.layers do
					expect({ def.id, l.at }).toEqual({ def.id, "blade" })
				end
			end
		end
	end)

	it("no colour of an effect reads as blood (dark red)", function()
		local red = {}
		for _, def in effects() do
			for _, hex in { def.color, def.color2 } do
				if hex then
					local r, g, b = rgb(hex)
					if r > 1.6 * g and r > 1.6 * b and math.max(r, g, b) < 204 then
						table.insert(red, `{def.id} {hex}`)
					end
				end
			end
		end
		expect(red).toEqual({})
	end)

	it("a turning scrap flashes once a half-turn, within the 20 moments a ColorSequence takes", function()
		for id, style in CosmeticStyles.list do
			for _, l in style.layers do
				if l.turns then
					local moments = CosmeticStyles.glints(l.turns)
					expect(#moments <= 20).toBe(true)
					expect({ id, moments[1][1], moments[#moments][1] }).toEqual({ id, 0, 1 })
					local peaks, last = 0, -1
					for _, m in moments do
						expect(m[1] > last).toBe(true)
						expect(m[2]).toBeBetween(0, 1)
						peaks += if m[2] > 0.3 then 1 else 0
						last = m[1]
					end
					expect(peaks).toBe(l.turns)
				end
				expect((l.vary or 0) <= math.min(l.size[1], l.size[2])).toBe(true)
			end
		end
	end)

	it("the Golden Aura's scraps stay behind the chest and wide of it, no aura's ground mark blinks", function()
		local foil = (CosmeticStyles.list.aura_gold :: any).layers[1]
		expect(foil.shift[3] - 1.05 * foil.deep >= 0).toBe(true) -- 1.05: Vfx/PreviewFx spreads the ring a little
		expect(foil.ring >= 2.1).toBe(true)
		-- 2026-12-27: a mark on the ground holds until the next one is there (low graphics leave its rate)
		for id, style in CosmeticStyles.list :: any do
			for _, l in style.layers do
				if string.sub(id, 1, 5) == "aura_" and l.flat and l.keep and not l.ring then
					expect({ id, l.rate * l.life[1] * (l.hold or 0) > 0.99 }).toEqual({ id, true })
				end
			end
		end
	end)

	it("a glow's pulse stays between its dimmest and brightest", function()
		for kind in PULSES do
			for t = 0, 5, 0.037 do
				local f, mix = CosmeticStyles.pulse(kind, t)
				expect(f).toBeBetween(0, 1)
				expect(mix).toBeBetween(0, 1)
			end
		end
	end)
end)
