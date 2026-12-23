--!strict
-- The scarecrow of the generators (2026-12-22: the old ones, a post with a cross bar, read as a cross from afar):
-- a stuffed figure leaning on its post, one arm hanging, the other bent at the elbow with its hand on the belly, a straw
-- skirt under the coat and a crooked hat. Nothing in it lies level across the post but the hat's brim over the head
-- (tests/scarecrow.spec). One shape for the fields (Logic/FarmBuild, Logic/LandGen, MeadowsGen/Landmarks), the gardens
-- (TownGen/Gardens) and the goblins' training dummy (CaveDress/Moss). Pure; draws no random numbers.

local Blueprint = require("./TownGen/Blueprint")

type BP = Blueprint.Blueprint
type Options = Blueprint.Options

export type Look = {
	yaw: number?, -- degrees; the front faces -Z of the current frame at 0
	s: number?, -- scale: 1 = ~6.3 studs to the hat's top
	mirror: boolean?, -- leans to the other side, the other arm bent
	simple: boolean?, -- 7 pieces instead of 9: the second arm held out in one piece, a flat cap for the hat
	coat: string?, -- hex
	post: Options?, -- the post's (the only piece a shell may need); default: detail, no collision
}

local Scarecrow = {}

local WOOD = "#5A4632"
local COAT = "#6A5A44"
local HAT = "#3A3026"
local STRAW = "#C9A85C"
local SACK = "#B8A070"
local LEAN = 7 -- degrees to the side

Scarecrow.TOP = 6 -- studs from the ground to the hat's top at scale 1 (a bird's perch)

local function part(c: string, m: string): Options
	-- no colour jitter: the generators' random numbers after a scarecrow do not depend on its pieces
	return { c = c, m = m, lod = "detail", col = false, q = false, jitter = 0 }
end

-- A scarecrow with its post's foot at (x, y, z) of the current frame.
function Scarecrow.draw(bp: BP, x: number, y: number, z: number, look: Look?)
	local l: Look = look or {}
	local s = l.s or 1
	local m = if l.mirror then -1 else 1
	local coat = part(l.coat or COAT, "Fabric")
	local straw = part(STRAW, "Grass")
	local hat = part(HAT, "Fabric")
	bp:push(x, y, z, 0, l.yaw or 0, 0)
	bp:push(0, 0, 0, 0, 0, -LEAN * m)
	local function arm(ax: number, ay: number, az: number, bx: number, by: number, bz: number)
		bp:beam(ax * m * s, ay * s, az * s, bx * m * s, by * s, bz * s, 0.62 * s, coat)
	end
	bp:box(0.36 * s, 4.5 * s, 0.36 * s, 0, 1.75 * s, 0, l.post or part(WOOD, "Wood"))
	bp:add("cyl", 1 * s, 2.3 * s, 2.3 * s, 0, 1.95 * s, 0, 0, 0, 90, straw) -- the skirt
	bp:box(1.9 * s, 2.2 * s, 1.2 * s, 0, 3.3 * s, 0, coat)
	arm(1, 4.2, 0, 1.45, 2.2, -0.1) -- hanging
	if l.simple then
		arm(-1, 4.15, 0, -1.8, 2.75, -0.35) -- held a little out, its hand higher than the other
	else
		arm(-1, 4.15, 0, -1.6, 3.05, -0.05) -- to the elbow
		arm(-1.6, 3.05, -0.05, -0.85, 2.5, -0.85) -- the forearm, the hand on the belly
	end
	bp:add("ball", 1.35 * s, 1.35 * s, 1.35 * s, 0.1 * m * s, 4.95 * s, -0.05 * s, 0, 0, 0, part(SACK, "Fabric"))
	-- the hat, pulled down over the lower side
	bp:push(0.15 * m * s, 5.45 * s, 0, 6, 0, -10 * m)
	if l.simple then
		bp:add("cyl", 0.55 * s, 1.75 * s, 1.75 * s, 0, 0.22 * s, 0, 0, 0, 90, hat) -- a flat cap over the head's top
	else
		bp:add("cyl", 0.22 * s, 2.1 * s, 2.1 * s, 0, 0, 0, 0, 0, 90, hat)
		bp:add("cyl", 0.8 * s, 1.2 * s, 1.2 * s, 0, 0.4 * s, 0, 0, 0, 90, hat)
	end
	bp:pop()
	bp:pop()
	bp:pop()
end

-- miasto R24 (2026-12-23, art/zespol/miasto/pola-granice v3): the same in a kit slot of the city: the Blender scarecrow, or its
-- mirror image, on the same foot, turned and leaning the same way (Data/Kit "field:scarecrow", "field:scarecrowB").
function Scarecrow.place(bp: BP, x: number, y: number, z: number, look: Look)
	bp:push(x, y, z, 0, look.yaw or 0, 0)
	bp:beginProp(if look.mirror then "field:scarecrow" else "field:scarecrowB", 0, 0, 0, look.s or 1, "detail")
	bp:pop()
	Scarecrow.draw(bp, x, y, z, look)
	bp:endKit()
end

return table.freeze(Scarecrow)
