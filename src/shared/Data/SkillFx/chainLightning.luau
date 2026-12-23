--!strict
-- Chain Lightning (E00 efekty-Mage): a whip of lightning. The lash hangs behind the weapon, cracks in one thin bent
-- stroke at the first target, loops round it and leaps on, bending left and right in turn and heavier with every leap; it
-- bursts on the last. Pieces: client/Vfx/SkillFx/chainLightning (the impact pieces play once per link, 0.06 s apart; the link's
-- start is ctx.caster).

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "chainLightning_crack", "chainLightning_lash", "chainLightning_coil" },
		shake = 0.1,
		castFx = { "chainLightning_draw" },
		sg = true,
	},
	pieces = {
		chainLightning_draw = spec("body", "cast", { 2, 2, 0, 0 }), -- the lash trailing slack behind the weapon, sparks drawn to its head
		chainLightning_crack = spec("core", "impact", { 2, 0, 1, 0 }), -- a burst in the body, larger with every leap
		chainLightning_lash = spec("body", "impact", { 0, 5, 0, 0 }), -- the link, one bow with hard kinks in a violet haze, thin off the weapon, heavier with every leap, struck anew; the last two fork; in the end the whole chain burns
		chainLightning_coil = spec("trail", "impact", { 3, 0, 0, 2 }), -- a loop drawn tight round the body; on the last one a burst and burnt twigs; sparks, smoke, a late crackle
	},
}

return fx
