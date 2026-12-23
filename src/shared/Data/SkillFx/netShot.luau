--!strict
-- Net Shot (E00 efekty-Hunter): a bale of rope bursts over the enemies and a whole net comes down on them like a tent, its
-- weights thudding round the true edge. Pieces: client/Vfx/SkillFx/netShot.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#D9B273",
		sound = "",
		impact = { "netShot_burst", "netShot_net", "netShot_thud" },
		telegraph = "circle",
		shake = 0.1,
		castFx = { "netShot_wind" },
		releaseFx = { "netShot_tump" },
		sg = true,
	},
	pieces = {
		netShot_wind = spec("body", "cast", { 3, 2, 0, 0 }), -- a stamp of dust under each foot, a coil of rope winding up on the nose
		netShot_tump = spec("body", "release", { 4, 1, 1, 1 }), -- a blunt thump: dust squeezed out all round, fibres, the bale thrown high
		netShot_burst = spec("core", "impact", { 3, 0, 1, 0 }), -- the bale cracks open over them
		netShot_net = spec("body", "impact", { 0, 2, 0, 0 }), -- the net itself (rope of plain parts), a glint round its edge as it falls
		netShot_thud = spec("trail", "impact", { 4, 0, 0, 0 }), -- weights land one after another, dust and torn grass at the edge, fibres floating
	},
}

return fx
