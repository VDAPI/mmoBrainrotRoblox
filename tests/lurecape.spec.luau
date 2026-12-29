--!strict
local LureCape = require("../src/shared/Logic/LureCape")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local OutfitsK = require("../src/shared/Data/OutfitsK")
local T = require("./Test")

T.describe("lure cape", function()
	T.it("lies over an outfit with a free back only", function()
		for _, id in { "baza_mag", "baza_mag_wrozbita", "baza_wojownik_zbrojny", "baza_lowca_lucznik", "astrolog" } do
			T.expect(LureCape.fits(id)).toBe(true)
		end
		-- a cape of its own, wings, an ornament, no body B outfit
		for _, id in { "baza_wojownik", "baza_kaplan", "zelazny_lord", "straz_switu", "nag_bor_kaplan", "nobody" } do
			T.expect(LureCape.fits(id)).toBe(false)
		end
		T.expect(LureCape.fits(nil)).toBe(false)
	end)

	T.it("covers what hangs from the belt behind", function()
		T.expect(LureCape.covers("baza_mag_wrozbita", "lb_baza_mag_szarfakoniec__SashTail")).toBe(true)
		T.expect(LureCape.covers("baza_lowca_lucznik", "lb_baza_lowca_kolczan__LowerTorso")).toBe(false)
		T.expect(LureCape.covers("nobody", "x")).toBe(false)
	end)

	T.it("is a layer of an outfit with a woman's cut", function()
		T.expect(table.find(OutfitsB.outfits.zelazny_lord.layers, LureCape.LAYER) ~= nil).toBe(true)
		T.expect(OutfitsK.of("zelazny_lord") ~= nil).toBe(true)
	end)
end)
