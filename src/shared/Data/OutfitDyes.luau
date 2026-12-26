--!strict
-- Dyes on the body B outfits (postac R11, 2026-12-23). Such an outfit is painted (one atlas), so a dye needs its dye
-- map: the atlas with the main cloth bleached and its alpha = where that cloth is (tools/postac/barwniki.py maps). In
-- the place it is the SurfaceAppearance ReplicatedStorage.Assets.BodyB.dye_<outfit> with AlphaMode.TintMask, made by
-- tools/studio/import_dyes.luau; Roblox then multiplies only the cloth by `Color` (Logic/OutfitDye.tint), skin, metal,
-- leather and embroidery keep their texels. While an outfit is in the place without its map it
-- takes no dye (Util/BodyB.takesDye).
-- `cloth`: the mean colour of the main cloth as painted (printed by the tool), for OutfitDye.same.

local RewardOutfits = require("./RewardOutfits")
local StarterOutfits = require("./StarterOutfits")

local OutfitDyes = {}

-- the prefix of the maps in Assets.BodyB
OutfitDyes.PREFIX = "dye_"
-- The numbers of tools/postac/barwniki.py (the board shows what the game draws).
OutfitDyes.LEVEL = 0.5 -- the bleached cloth's mean (linear light)
OutfitDyes.DEPTH = 1.5 -- how far a dye is lifted over it (1 / LEVEL would be its swatch in full)
OutfitDyes.SOFT = 0.12 -- how much of its purity the cloth takes away
-- A dye nearer than this (Logic/HairTint.distance) to the cloth hardly changes the outfit.
OutfitDyes.SAME = 9
-- No two dyes may be nearer than this on a body B outfit (the same distance, tests/outfitdyes.spec).
OutfitDyes.APART = 12

local cloth: { [string]: string } = {
	straznik_bramy = "#354248",
	astrolog = "#202C48",
	kaplan_switu = "#B8B1A2",
	straznik_lasu = "#222D28",
	rycerz_zmierzchu = "#192337",
	mag_szronu = "#342846",
	zakon_lampy = "#706C57",
	lowca_nocy = "#1E2638",
	najemnik_polnocy = "#5A251A",
	popielny_arcymag = "#3B342F",
	wyrocznia = "#1A4648",
	wydmowy_biegacz = "#956C37",
	zelazny_lord = "#3D1218",
	uczen_akademii = "#4E1E28",
	tropiciel = "#3D3C24",
	pielgrzym = "#544433",
	mieszczanin = "#2E3F42",
	szlachcic = "#224C3C",
	wedrowiec = "#455352",
	zimowe_swieto = "#AB9D82",
	baza_wojownik = "#6E2F29",
	baza_mag = "#4B1F21",
	baza_kaplan = "#9C9079",
	baza_lowca = "#3A442A",
	pan_choragwi = "#282B45",
	pogromca = "#652425",
	straz_switu = "#847967",
	wilcza_skora = "#6E6C67",
	czarnoksieznik = "#3C2F3F",
	gwiezdny_mag = "#242B49",
	druid_jesieni = "#5B3A2D",
	cien = "#4A3D55",
	hrabia = "#482626",
	wladca_nocy = "#363132",
	wedrowiec_zmierzchu = "#2F3544",
	gwiezdna_suknia = "#25274A",
	zelazna_pani = "#48151F",
	tarczowniczka = "#464544",
	wiedzma_ksiezyca = "#545A4D",
	strazniczka_plomienia = "#8F4A2A",
	lowczyni_jelenia = "#594731",
	mieszczka = "#223B42",
	dama_dworu = "#22493A",
	pani_nocy = "#312F36",
}
-- The cuts (Data/StarterOutfits, Data/RewardOutfits) have no painted cloth: their own colour is a tint of their dye map,
-- worn until the player picks a dye (Logic/CharacterLook.resolve).
local own: { [string]: string } = {}
for _, classId in StarterOutfits.ROWS do
	for _, starter in StarterOutfits.of(classId) do
		own[starter.id] = starter.cloth :: any
	end
end
for _, reward in RewardOutfits.list do
	own[reward.id] = reward.cloth
end
for id, color in own do
	cloth[id] = color
end
OutfitDyes.own = table.freeze(own)
OutfitDyes.cloth = table.freeze(cloth)
-- The outfits whose dyed cloth hangs on the back (a wrap, a short cape): the wardrobe shows a tried dye from behind.
OutfitDyes.back = table.freeze({
	zimowe_swieto = true,
	baza_wojownik = true,
	zelazna_pani = true,
	strazniczka_plomienia = true,
} :: { [string]: boolean })

return OutfitDyes
