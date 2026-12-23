--!strict
-- Counterspell (E00 efekty-Mage): "Enough!": a hoop of arcane light flies face on from the open palm and shuts on the enemy
-- like an eyelid: a circle, a line, nothing; the line snaps in two and its halves drop. Pieces:
-- client/Vfx/SkillFx/counterspell.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#B07CFF",
		sound = "",
		projectile = "orb",
		flight = "counterspell_flight",
		launch = "l", -- the motion's open palm; the weapon only draws back
		size = 0.55,
		impact = { "counterspell_snap", "counterspell_lid", "counterspell_shards", "counterspell_mark" },
		shake = 0.1,
		extras = { counter = { "counterspell_broken" } },
		castFx = { "counterspell_open" },
		releaseFx = { "counterspell_enough" },
		sg = true,
	},
	pieces = {
		counterspell_open = spec("body", "cast", { 1, 2, 0, 0 }), -- an open arc closing round the left palm
		counterspell_enough = spec("body", "release", { 2, 0, 1, 0 }), -- the hoop leaves the palm: one short flash, a flat puff to the sides
		counterspell_flight = spec("body", "flight", { 1, 0, 0, 2 }), -- two hoops face on, one in the other, the space between them dim
		counterspell_snap = spec("core", "impact", { 1, 0, 1, 0 }), -- the flash of the shut line
		counterspell_lid = spec("body", "impact", { 1, 4, 0, 0 }), -- the lids slamming over a dark hollow; the line breaking into four uneven pieces
		counterspell_shards = spec("trail", "impact", { 2, 0, 0, 0 }), -- the broken spell: flat splinters dropping, what is left of its light sucked in
		counterspell_mark = spec("trail", "impact", { 0, 4, 0, 0 }), -- the sign of a shut eye over the enemy for 0.8 s
		counterspell_broken = spec("body", "impact", { 3, 4, 1, 1 }), -- a cast was really broken: a pane cracks and falls as glass, the shut eye stays longer
	},
}

return fx
