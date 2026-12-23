--!strict
-- W30: the registry of the extra skill pieces kept in their own modules (prefix per author: `lm` = Hunter and Mage,
-- client/Vfx/LmHunterMage). VfxController asks it for a piece the old chain (Vfx/Library) does not know, for the
-- cast / release pieces of SkillVfx (castFx, releaseFx) and for a projectile's own flight (SkillVfx flight). A piece
-- module returns { pieces = { [name]: Piece }, flights = { [name]: Flight } }; names must not repeat.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local LmTypes = require(script.Parent.LmTypes)
local SkillFxIndex = require(ReplicatedStorage.Shared.Data.SkillFxIndex)

export type Ctx = LmTypes.Ctx
export type Piece = LmTypes.Piece
export type Flight = LmTypes.Flight

local pieces: { [string]: Piece } = {}
local flights: { [string]: Flight } = {}

local function add(module: { pieces: { [string]: Piece }?, flights: { [string]: Flight }? })
	local list: { [string]: Piece } = module.pieces or {}
	for name, fn in list do
		assert(pieces[name] == nil, `LmPieces: duplicate piece {name}`)
		pieces[name] = fn
	end
	local own: { [string]: Flight } = module.flights or {}
	for name, fn in own do
		assert(flights[name] == nil, `LmPieces: duplicate flight {name}`)
		flights[name] = fn
	end
end

add(require(script.Parent.LmHunterMage) :: any)
-- owner 2026-12-08: the skill signatures of every class (Vfx/SgKit, Data/SgVfxPieces)
add(require(script.Parent.SgWarrior) :: any)
add(require(script.Parent.SgCleric) :: any)
add(require(script.Parent.SgHunter) :: any)
add(require(script.Parent.SgMage) :: any)
-- 2026-12-23: a reworked skill's pieces are in a module of its own, Vfx/SkillFx/<id> (described in Data/SkillFx/<id>). One
-- that fails to load takes only its own look with it.
local folder = script.Parent:WaitForChild("SkillFx")
for id in SkillFxIndex do
	local ok, err = pcall(function()
		local module = folder:WaitForChild(id, 5)
		add((require :: any)(module))
	end)
	if not ok then
		warn(`[Vfx.LmPieces] SkillFx/{id}: {tostring(err)}`)
	end
end

return {
	pieces = pieces,
	flights = flights,
}
