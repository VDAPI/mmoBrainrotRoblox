--!strict
local Kit = require("../src/shared/Data/Kit")
local KitColors = require("../src/shared/Data/KitColors")
local KitPaint = require("../src/shared/Logic/KitPaint")
local KitPick = require("../src/shared/Logic/KitPick")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")

T.describe("Logic/KitPaint", function()
	T.it("finds the colour of a part named after its mesh", function()
		local planter = KitColors.city_planter_b_03 :: any
		T.expect(KitPaint.color(planter, "ryn_donicab_lisc")).toBe(planter.ryn_donicab_lisc)
		T.expect(KitPaint.color(planter, "ryn_lisc")).toBe(planter.ryn_donicab_lisc)
		T.expect(KitPaint.color(planter, "ryn_lisc_ciemny")).toBe(planter.ryn_donicab_lisc_ciemny)
		T.expect(KitPaint.color(planter, "ryn_x")).toBeNil()
		T.expect(KitPaint.color(planter, "kamien")).toBeNil()
	end)
	T.it("keeps a joined mesh white: its colours are in its vertices, in every material", function()
		T.expect(KitPaint.color({}, "dach_zlacz_cien")).toBe("#FFFFFF")
		for _, material in { "Wood", "WoodPlanks", "Fabric", "Slate", "Limestone", "Grass", "SmoothPlastic", "Metal" } do
			local r, g, b = KitPaint.tone(1, 1, 1, material)
			T.expect(math.min(r, g, b) > 0.999).toBe(true)
		end
	end)
	T.it("lifts dark wood, calms cloth, leaves the rest", function()
		local r, g, b = KitPaint.tone(0.23, 0.16, 0.12, "Wood")
		T.expect(r > 0.32 and r < 0.35 and math.abs(r / b - 0.23 / 0.12) < 1e-6 and g > 0.16).toBe(true)
		T.expect({ KitPaint.tone(0.5, 0.4, 0.3, "WoodPlanks") }).toEqual({ 0.5, 0.4, 0.3 })
		local cr, _, cb = KitPaint.tone(0.8, 0.2, 0.2, "Fabric")
		T.expect(cr < 0.8 and cb > 0.2).toBe(true)
		T.expect({ KitPaint.tone(0.1, 0.1, 0.1, "Slate") }).toEqual({ 0.1, 0.1, 0.1 })
	end)
	T.it("takes the blue out of grey stone, not out of roofs", function()
		local r, _, b = KitPaint.tone(0.42, 0.44, 0.46, "Marble") -- the Well of Mist's robe
		T.expect(b - r < 0.02 and b > r).toBe(true)
		T.expect({ KitPaint.tone(0.2, 0.23, 0.28, "Slate") }).toEqual({ 0.2, 0.23, 0.28 })
		T.expect({ KitPaint.tone(0.5, 0.48, 0.45, "Slate") }).toEqual({ 0.5, 0.48, 0.45 })
	end)
	T.it("keeps warm Neon lights from burning lemon, leaves the other lights", function()
		local r, g, b = KitPaint.tone(1, 0.7, 0.36, "Neon")
		T.expect(r == 1 and b == 0.36 and g > 0.4 and g < 0.5).toBe(true)
		local _, glass = KitPaint.tone(0.7, 0.49, 0.25, "Neon") -- the Cathedral's gold glass
		T.expect(glass < 0.35).toBe(true)
		local _, ember = KitPaint.tone(1, 0.48, 0.19, "Neon")
		T.expect(ember > 0.4 and ember < 0.48).toBe(true)
		T.expect({ KitPaint.tone(1, 0.35, 0.09, "Neon") }).toEqual({ 1, 0.35, 0.09 })
		T.expect({ KitPaint.tone(0.63, 0.3, 1, "Neon") }).toEqual({ 0.63, 0.3, 1 })
		T.expect({ KitPaint.tone(1, 0.7, 0.36, "Metal") }).toEqual({ 1, 0.7, 0.36 })
	end)
	T.it("calms leaves, not copper or other plastic (R41)", function()
		local r, g, b = KitPaint.tone(0.4, 0.5, 0.28, "SmoothPlastic")
		T.expect(g > r and r > b and g < 0.45 and (g - b) / g < 0.4).toBe(true)
		T.expect({ KitPaint.tone(0.37, 0.56, 0.5, "SmoothPlastic") }).toEqual({ 0.37, 0.56, 0.5 })
		T.expect({ KitPaint.tone(0.6, 0.45, 0.5, "SmoothPlastic") }).toEqual({ 0.6, 0.45, 0.5 })
	end)
	T.it("tells window glass from lights", function()
		for _, name in { "t3f_okna", "dach_okna", "okna_przygaszone" } do
			T.expect(KitPaint.pane(name)).toBe(true)
		end
		for _, name in { "szklo", "ogien", "witraz", "bread_latarnia" } do
			T.expect(KitPaint.pane(name)).toBe(false)
		end
	end)
	T.it("tells the Cathedral's stained glass from its flames", function()
		T.expect(KitPaint.stained("swiatynia_szklo_zloto")).toBe(true)
		T.expect(KitPaint.stained("swiatynia_szklo_blekit")).toBe(true)
		T.expect(KitPaint.stained("swiatynia_plomien")).toBe(false)
		T.expect(KitPaint.pane("swiatynia_szklo_zloto")).toBe(false)
	end)
	T.it("paints neighbouring houses of the city differently (miasto R45)", function()
		local variant = (Kit.slots["house:burgher:3"] :: any).city[1]
		local lots = (Town.city :: any).lots
		local alike, pairs_ = 0, 0
		for i, a in lots do
			for j = i + 1, #lots do
				local b = lots[j]
				if (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2 < 24 ^ 2 then
					pairs_ += 1
					if KitPick.paint(variant, a.x, a.z) == KitPick.paint(variant, b.x, b.z) then
						alike += 1
					end
				end
			end
		end
		T.expect(pairs_ > 50).toBe(true)
		T.expect(alike <= pairs_ * 0.06).toBe(true)
	end)
end)
