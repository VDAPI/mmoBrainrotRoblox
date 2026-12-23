--!strict
-- The specs of every skill piece (layer, phase, cost at the peak, immediate: Data/SkillFxTypes) by the piece's name, from
-- the skills' own files (Data/SkillFx/<id>; every piece is named <id>_<name>), so the rules and the tests can look one up
-- without Roblox. Looks only. (Owner 2026-12-08, 2026-12-23: every active skill draws a look of its own.)

local SkillFxIndex = require("./SkillFxIndex")
local SkillFxTypes = require("./SkillFxTypes")

export type Spec = SkillFxTypes.Spec

local SgVfxPieces: { [string]: Spec } = {}

for id, fx in SkillFxIndex do
	for name, spec in fx.pieces do
		assert(string.sub(name, 1, #id + 1) == id .. "_", `SkillFx/{id}: the piece {name} must be named {id}_...`)
		SgVfxPieces[name] = spec
	end
end

return table.freeze(SgVfxPieces)
