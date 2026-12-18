--!strict
-- miasto R10 (2026-12-18, owner: "Tylko żeby były w sensownych miejscach"): the little scenes of the gardens, yards
-- and outskirts (Data/Town city `fillers`, placed by docs/miasto/tools/extras.py FILLERS): one Build per filler, its
-- whole scene one kit slot "prop:fill<Kind>" (Data/Kit, the Blender models of art/zespol/miasto/zapelniacze v3) on the
-- client's detail level. The generator's pieces are only the solid bodies (a well's stones, a woodpile, a cart's bed,
-- a henhouse, a dovecote's post): shell boxes that collide unseen under the model (Data/Kit.KEEP_PIECES "prop:fill")
-- and show while the model is not imported. The patch stands on the drawn ground (Logic/KitSeat.seat; the city's
-- terrain levels a spot under an uneven base, Logic/TownTerrain.propBases). Pure.

local Blueprint = require("./Blueprint")
local KitSeat = require("../KitSeat")
local Parts = require("./Parts")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Fillers = {}

local PATCH = { c = "#5E6B3A", m = "Grass" }

-- The kinds (Data/Kit.fillerModel) and their solid bodies: { w, h, d, x, z } in the scene's frame (front -Z), from
-- the models' meshes (art/zespol/miasto/zapelniacze v3: Blender x -> -x, y -> z after the half turn), with colours
-- for the stand-in.
type Body = { size: { number }, x: number, z: number, c: string, m: string }
local function body(w: number, h: number, d: number, x: number, z: number, c: string, m: string): Body
	return { size = { w, h, d }, x = x, z = z, c = c, m = m }
end
Fillers.BODIES = table.freeze({
	well = { body(4.1, 2.4, 3.9, 0, 0, "#8A8378", "Cobblestone") },
	woodpile = { body(9.2, 4.6, 3.5, 0, 1.8, "#6B4A2E", "Wood") },
	hayCart = { body(6.8, 3.4, 4.8, -0.2, 0.2, "#7A5A3A", "WoodPlanks") },
	henhouse = { body(4.7, 5.4, 4.6, 0.7, 1.05, "#6E5038", "WoodPlanks") },
	dovecote = { body(1.2, 9, 1.2, 0, 0, "#5A4335", "Wood") },
	washing = {},
	garden = {},
	workshop = {},
}) :: { [string]: { Body } }

-- "hayCart" -> "prop:fillHayCart"
function Fillers.key(kind: string): string
	return "prop:fill" .. string.upper(string.sub(kind, 1, 1)) .. string.sub(kind, 2)
end

function Fillers.build(f: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(11000 + i)
	local y0 = KitSeat.seat(ground, f.x, f.z, KitSeat.FILL)
	bp:beginProp(Fillers.key(f.kind), 0, 0, 0, 1, "detail")
	-- the patch's stand-in (under the model's own patch; seen only without the model)
	bp:box(10, 0.1, 10, 0, 0.02, 0, o(PATCH, "detail", { col = false }))
	local bodies: { Body } = Fillers.BODIES[f.kind] or {}
	for _, b in bodies do
		local size = b.size
		bp:box(size[1], size[2], size[3], b.x, size[2] / 2, b.z, o({ c = b.c, m = b.m }, "shell", { q = true }))
	end
	bp:endKit()
	return { name = `Filler_{f.id}`, bp = bp, at = { x = f.x, y = y0, z = f.z, rot = f.rot }, tag = "filler" }
end

function Fillers.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, f in city.fillers or {} do
		table.insert(out, Fillers.build(f, i, ground))
	end
	return out
end

return Fillers
