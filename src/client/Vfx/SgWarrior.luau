--!strict
-- The Warrior's skill signatures (owner 2026-12-08: "każda umiejętność inna, dużo particli, nie kwadraty"): the
-- `sgw` pieces named in Data/SkillVfx (castFx while the cast gathers, releaseFx when it is let go, impact lists
-- when the blow lands), described in Data/SgVfxWarrior, registered through Vfx/LmPieces. Built only from Vfx/SgKit:
-- textured particles, beams, trails on invisible carriers and glowing ground images.

local LmTypes = require(script.Parent.LmTypes)
local SgKit = require(script.Parent.SgKit)

type Ctx = LmTypes.Ctx
type Piece = LmTypes.Piece

local _ = SgKit

local pieces: { [string]: Piece } = {}

return {
	pieces = pieces,
}
