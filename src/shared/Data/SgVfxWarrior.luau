--!strict
-- The Warrior's skill signatures (owner 2026-12-08, Data/SgVfxPieces): the `sgw` pieces of client/Vfx/SgWarrior, one
-- look of its own per active skill. Columns as Data/LmVfxPieces: layer (core / body / trail), phase (impact / cast /
-- release), cost at the peak (emitter / beam / light / ground-image holders, each 0..3), immediate (impact pieces that
-- play with the event even when the blow lands `d` later). Looks only.

local LmVfxPieces = require("./LmVfxPieces")

type Spec = LmVfxPieces.Spec
type Cost = LmVfxPieces.Cost

local function c(emitters: number, beams: number, lights: number, decals: number): Cost
	return { emitters = emitters, beams = beams, lights = lights, decals = decals }
end

local function spec(layer: LmVfxPieces.Layer, phase: LmVfxPieces.Phase, cost: Cost, immediate: boolean?): Spec
	return { layer = layer, phase = phase, cost = cost, immediate = immediate }
end

local _ = c
local _ = spec

local list: { [string]: Spec } = {}

return table.freeze(list)
