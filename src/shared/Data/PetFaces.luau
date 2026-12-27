--!strict
-- The head of every pet in its shop picture (the renders of the pets' own models, Logic/UiArt `kosmetyki/<id>`): a
-- square inside the 128-px cell, { x, y, side }, keyed by the picture. The HUD portrait shows it in the pet's medallion
-- (Hud/PetRing, owner 2026-12-27: "make it look like a pet"), where a whole animal would be a speck. A new pet picture
-- gets its square here (tests/petfaces.spec).

return table.freeze({
	["kosmetyki/pet_cat_b"] = { 0, 8, 68 },
	["kosmetyki/pet_dragon_b"] = { 72, 22, 56 },
	["kosmetyki/pet_fox_b"] = { 70, 12, 56 },
	["kosmetyki/pet_frog_b"] = { 46, 6, 74 },
	["kosmetyki/pet_hound_b"] = { 60, 10, 66 },
	["kosmetyki/pet_owl_b"] = { 32, 4, 64 },
	["kosmetyki/pet_s1_icewolf"] = { 4, 4, 60 },
	["kosmetyki/pet_s1_snowfox_b"] = { 64, 3, 62 },
	["kosmetyki/pet_s1_snowpup"] = { 10, 4, 66 },
	["kosmetyki/pet_s2_duskwolf"] = { 8, 6, 64 },
	["kosmetyki/pet_s2_nightowl"] = { 34, 2, 58 },
	["kosmetyki/pet_s2_wolfpup"] = { 4, 6, 64 },
	["kosmetyki/pet_wisp_b"] = { 42, 14, 58 },
}) :: { [string]: { number } }
