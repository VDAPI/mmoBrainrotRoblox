--!strict
-- miasto R22 (2026-12-23, art/zespol/miasto/gospodarstwo v3): the shape of the city's cauldron model for World/Cauldron,
-- in its own frame: y 0 the ground, the middle of the liquid over (0, 0), the two stirring steps toward -X, the low wall
-- with the vials behind (+Z). Pure: the test measures the spot of Data/Experiments.CAULDRON with it.

export type Solid = {
	x: number,
	y: number, -- its foot
	z: number,
	h: number,
	r: number?, -- an upright cylinder, else a box w (local X) x d (local Z) turned by `rot`
	w: number?,
	d: number?,
	rot: number,
}

local CauldronShape = {}

CauldronShape.MODEL = "city_alchemy_cauldron_01"
CauldronShape.LIQUID = "gos_kociol_ciecz" -- the liquid's mesh, named "Liquid" when built
CauldronShape.HEIGHT = 7.81 -- of the model's box
CauldronShape.PIVOT = table.freeze({ -0.5265, -0.6, -0.073 }) -- the bottom middle of that box
CauldronShape.FIRE_DROP = 5.2 -- the embers under the liquid, on the podium

-- a box between two radii at the art's angle `a` (degrees from the art's +X, which is local -X)
local function spoke(a: number, r0: number, r1: number, d: number, h: number): Solid
	local rad = math.rad(a)
	local dx, dz = -math.cos(rad), math.sin(rad)
	local r = (r0 + r1) / 2
	return { x = dx * r, y = 0, z = dz * r, h = h, w = r1 - r0, d = d, rot = math.deg(math.atan2(-dz, dx)) }
end

local solids: { Solid } = {
	{ x = 0, y = 0, z = 0, h = 0.5, r = 5.2, rot = 0 }, -- the podium
	{ x = 0, y = 1.5, z = 0, h = 5, r = 2.9, rot = 0 }, -- the pot
	spoke(-22, 4.95, 6.3, 3.1, 1), -- the steps
	spoke(-22, 4.22, 4.95, 2.95, 1.8),
}
for _, a in { 48.7, 90, 131.3 } do
	table.insert(solids, spoke(a, 4.05, 4.85, 3.2, 3.35)) -- the wall
end
CauldronShape.SOLIDS = table.freeze(solids)

return CauldronShape
