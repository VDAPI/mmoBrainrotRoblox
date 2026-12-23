--!strict
-- W30, 2026-12-23: the registry of the skills' own pieces (Vfx/SkillFx/<id>). VfxController asks it for the pieces of a
-- SkillVfx entry and for a projectile's own flight. A piece module returns { pieces = { [name]: Piece }, flights =
-- { [name]: Flight } }; names must not repeat.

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

-- A skill's pieces are in a module of its own, Vfx/SkillFx/<id> (described in Data/SkillFx/<id>). One that fails to load
-- takes only its own look with it.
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
