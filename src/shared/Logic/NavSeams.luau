--!strict
-- (bug 215, 2027-01-02) Breaks in the engine's navmesh on free, even ground: PathfindingService finds no way over them,
-- though a player walks there. Where no way is found, the walk's path is joined from two: up to one side of a break and
-- on from its other side, straight across in between. No Roblox API here (runs in Lune): the client gives `find`.

local NavPath = require("./NavPath")

local NavSeams = {}

type Point = NavPath.Point
export type Seam = { a: Point, b: Point }
export type Find = (from: Point, to: Point) -> { Point }?

-- Map-relative; `a` and `b` stand on the navmesh on either side of the break.
NavSeams.byMap = {
	ashen_lair = {
		{ a = { x = 192, y = -6, z = -162 }, b = { x = 192, y = -6.5, z = -144 } }, -- the Queen's hall
		{ a = { x = -114, y = -3.5, z = -172 }, b = { x = -114, y = -2, z = -140 } }, -- the larder
	},
} :: { [string]: { Seam } }

local function joined(from: Point, to: Point, near: Point, far: Point, find: Find): { Point }?
	local first = find(from, near)
	local second = if first then find(far, to) else nil
	if not first or not second then
		return nil
	end
	local out = table.clone(first)
	table.move(second, 1, #second, #out + 1, out)
	return out
end

-- A way over one of the map's breaks, or over two of them (from one closed hall to another); nil without one. All
-- points are map-relative.
function NavSeams.cross(mapId: string, from: Point, to: Point, find: Find): { Point }?
	local seams = NavSeams.byMap[mapId]
	if not seams then
		return nil
	end
	for _, seam in seams do
		local way = joined(from, to, seam.a, seam.b, find) or joined(from, to, seam.b, seam.a, find)
		if way then
			return way
		end
	end
	for i, out in seams do
		for j, into in seams do
			if i ~= j then
				local way = joined(from, to, out.a, out.b, function(a, b)
					return if b == to then joined(a, b, into.b, into.a, find) else find(a, b)
				end)
				if way then
					return way
				end
			end
		end
	end
	return nil
end

return NavSeams
