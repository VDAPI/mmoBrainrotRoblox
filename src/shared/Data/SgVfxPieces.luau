--!strict
-- Skill signatures (owner 2026-12-08: "w umiejętnościach zrobione są na jedno kopyto, wszystko podobne, mało
-- particlow ... nie kwadraty pobugowane"): the `sg` pieces of every class, one look of its own per active skill,
-- built from textured particles, beams, trails and ground images only (client/Vfx/SgKit), described here so the tests
-- can check them without Roblox. One file per class (Data/SgVfx<Class>, client/Vfx/Sg<Class>), the names start with
-- the class's prefix: sgw (Warrior), sgc (Cleric), sgh (Hunter), sgm (Mage). Same columns as Data/LmVfxPieces
-- (layer, phase, cost at the peak, immediate). Looks only.
-- 2026-12-23: the pieces of a reworked skill are described in its own file (Data/SkillFx/<id>) and named <id>_<name>.

local LmVfxPieces = require("./LmVfxPieces")
local SkillFxIndex = require("./SkillFxIndex")

export type Spec = LmVfxPieces.Spec

local SgVfxPieces: { [string]: Spec } = {}

-- The class files and the prefix of their names.
local CLASSES = {
	{ prefix = "sgw", list = require("./SgVfxWarrior") },
	{ prefix = "sgc", list = require("./SgVfxCleric") },
	{ prefix = "sgh", list = require("./SgVfxHunter") },
	{ prefix = "sgm", list = require("./SgVfxMage") },
}

for _, class in CLASSES do
	for name, spec in class.list :: { [string]: Spec } do
		assert(string.sub(name, 1, 3) == class.prefix, `SgVfxPieces: {name} lacks the prefix {class.prefix}`)
		assert(SgVfxPieces[name] == nil, `SgVfxPieces: duplicate {name}`)
		SgVfxPieces[name] = spec
	end
end

for id, fx in SkillFxIndex do
	for name, spec in fx.pieces do
		assert(string.sub(name, 1, #id + 1) == id .. "_", `SkillFx/{id}: the piece {name} must be named {id}_...`)
		SgVfxPieces[name] = spec
	end
end

return table.freeze(SgVfxPieces)
