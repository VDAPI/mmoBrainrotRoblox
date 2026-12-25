--!strict
local KitColors = require("../src/shared/Data/KitColors")
local KitPaint = require("../src/shared/Logic/KitPaint")
local T = require("./Test")

T.describe("Logic/KitPaint", function()
	T.it("finds the colour of a part named after its mesh", function()
		local planter = KitColors.city_planter_b_03 :: any
		T.expect(KitPaint.color(planter, "ryn_donicab_lisc")).toBe(planter.ryn_donicab_lisc)
		T.expect(KitPaint.color(planter, "ryn_lisc")).toBe(planter.ryn_donicab_lisc)
		T.expect(KitPaint.color(planter, "ryn_lisc_ciemny")).toBe(planter.ryn_donicab_lisc_ciemny)
		T.expect(KitPaint.color(planter, "ryn_x")).toBeNil()
		T.expect(KitPaint.color(planter, "kamien")).toBeNil()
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
		T.expect({ KitPaint.tone(0.63, 0.3, 1, "Neon") }).toEqual({ 0.63, 0.3, 1 })
		T.expect({ KitPaint.tone(1, 0.7, 0.36, "Metal") }).toEqual({ 1, 0.7, 0.36 })
	end)
	T.it("tells window glass from lights", function()
		for _, name in { "t3f_okna", "dach_okna", "okna_przygaszone" } do
			T.expect(KitPaint.pane(name)).toBe(true)
		end
		for _, name in { "szklo", "ogien", "witraz", "bread_latarnia" } do
			T.expect(KitPaint.pane(name)).toBe(false)
		end
	end)
end)
