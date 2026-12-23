--!strict
-- Hunter's Snare (E00 efekty-Hunter): a lasso lays its loop on the ground; whoever steps in is roped as a bent sapling whips
-- upright and tears the noose tight. Pieces: client/Vfx/SkillFx/huntersSnare.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E0A232",
		sound = "",
		impact = { "huntersSnare_lay" },
		trigger = { "huntersSnare_snap", "huntersSnare_noose", "huntersSnare_sapling", "huntersSnare_fray" },
		size = 0.5,
		shake = 0.05,
		castFx = { "huntersSnare_lasso" },
		sg = true,
	},
	pieces = {
		huntersSnare_lasso = spec("body", "cast", { 2, 3, 0, 0 }), -- the noose swung over the shoulder, thrown, laid and drawn tight on its rope
		huntersSnare_lay = spec("body", "impact", { 3, 0, 1, 1 }), -- it slaps down: dust, four pegs, the loop left lying with an amber glint
		huntersSnare_snap = spec("core", "impact", { 2, 0, 1, 0 }), -- the knot shuts
		huntersSnare_noose = spec("body", "impact", { 0, 5, 0, 0 }), -- two loops up off the ground and tight round legs and body, a line to a peg
		huntersSnare_sapling = spec("body", "impact", { 1, 2, 0, 0 }), -- the bent sapling whipping upright with the rope
		huntersSnare_fray = spec("trail", "impact", { 4, 0, 0, 0 }), -- dust, torn earth, fibres, leaves coming down
	},
}

return fx
