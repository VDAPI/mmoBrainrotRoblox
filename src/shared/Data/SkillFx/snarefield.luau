--!strict
-- Snarefield (E00 efekty-Hunter): the compass. The Hunter draws a ring with his own body, five iron snares fly out on wires,
-- and for a moment the whole field is one giant trap closing over it; then it lies in the grass. Whoever steps in is bitten.
-- Pieces: client/Vfx/SkillFx/snarefield.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E0A232",
		sound = "",
		impact = { "snarefield_lay", "snarefield_wire", "snarefield_maw", "snarefield_dust" },
		trigger = { "snarefield_snap", "snarefield_bite", "snarefield_wrench" },
		size = 0.4,
		shake = 0.22,
		castFx = { "snarefield_compass", "snarefield_throw" },
		sg = true,
	},
	pieces = {
		snarefield_compass = spec("body", "cast", { 2, 1, 0, 0 }), -- the long leg scrapes the ring: an arc of dust and turf after the foot
		snarefield_throw = spec("body", "cast", { 0, 5, 0, 0 }), -- five open snares let go one after another, each on its wire
		snarefield_lay = spec("body", "impact", { 2, 0, 0, 0 }), -- each one bites into the turf and lies there open
		snarefield_wire = spec("body", "impact", { 1, 5, 0, 1 }), -- the wires drawn taut from snare to snare, light running round once
		snarefield_maw = spec("core", "impact", { 1, 2, 1, 0 }), -- the giant jaws swing up over the whole field, shut, and sink away
		snarefield_dust = spec("trail", "impact", { 3, 0, 0, 0 }), -- dust to the true edge, turf and leaves
		snarefield_snap = spec("core", "impact", { 2, 0, 1, 0 }), -- the clap of the jaws
		snarefield_bite = spec("body", "impact", { 0, 2, 0, 0 }), -- one snare grown over the prey, a jaw on each side of it, clods torn out
		snarefield_wrench = spec("trail", "impact", { 3, 4, 0, 1 }), -- dust, turf, the wires to the neighbours twanging, a pulse down each
	},
}

return fx
