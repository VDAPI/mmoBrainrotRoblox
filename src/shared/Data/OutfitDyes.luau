--!strict
-- Dyes on the body B outfits (postac R11, 2026-12-23). Such an outfit is painted (one atlas), so a dye needs its dye
-- map: the atlas with the main cloth bleached and its alpha = where that cloth is (tools/postac/barwniki.py maps). In
-- the place it is the SurfaceAppearance ReplicatedStorage.Assets.BodyB.dye_<outfit> with AlphaMode.TintMask, made by
-- tools/studio/import_dyes.luau; Roblox then multiplies only the cloth by `Color` (Logic/OutfitDye.tint), skin, metal,
-- leather and embroidery keep their texels. An outfit without its map takes no dye (Util/BodyB.takesDye).
-- `cloth`: the mean colour of the main cloth as painted (printed by the tool), for OutfitDye.same.

local OutfitDyes = {}

-- the prefix of the maps in Assets.BodyB
OutfitDyes.PREFIX = "dye_"
-- The numbers of tools/postac/barwniki.py (the board shows what the game draws).
OutfitDyes.LEVEL = 0.6 -- the bleached cloth's mean (linear light)
OutfitDyes.DEPTH = 1.25 -- how far a dye is lifted over it (1 / LEVEL would be its swatch in full)
OutfitDyes.SOFT = 0.12 -- how much of its purity the cloth takes away
-- A dye nearer than this (Logic/HairTint.distance) to the cloth hardly changes the outfit.
OutfitDyes.SAME = 8

OutfitDyes.cloth = table.freeze({
	straznik_bramy = "#354348",
	astrolog = "#1F2C48",
	kaplan_switu = "#BBB4A2",
	straznik_lasu = "#2B3326",
	rycerz_zmierzchu = "#171F33",
	mag_szronu = "#342846",
	zakon_lampy = "#65614E",
	lowca_nocy = "#1F2738",
	najemnik_polnocy = "#59251A",
	popielny_arcymag = "#443D38",
	wyrocznia = "#1A4648",
	wydmowy_biegacz = "#956C37",
	zelazny_lord = "#501620",
	uczen_akademii = "#4D1E28",
	tropiciel = "#41422A",
	pielgrzym = "#594938",
	mieszczanin = "#2E3F42",
	szlachcic = "#20483A",
	wedrowiec = "#455352",
	zimowe_swieto = "#AB9D82",
} :: { [string]: string })

return OutfitDyes
