--!strict
-- Where the members of one monster group stand (owner 2026-12-24: the wolves of a camp stood inside one another). Pure
-- (Lune); MonsterService checks the ground, Entities/Monster idles and comes home to the place it was given.
--   * `body`: the studs a kind needs round its middle's axis: the drawn model's length, from its hitbox,
--   * `spacing`: the least distance between two members' places: the larger body and room for both to stroll WANDER,
--   * `offsets`: the places of a group of n: a ring for up to RING members, more fill a triangular grid from its middle,
--   * `pick`: the first of the group's places (turned by `turn`, then the wider grid) that is free and stands well.

local Combat = require("../Data/Combat")
local MonsterLooks = require("../Data/MonsterLooks")
local Monsters = require("../Data/Monsters")

local GroupSpots = {}

-- A drawn body's length over its hitbox's longer side (the hitbox leaves out the head, the tail and the wings):
-- measured on the wolf, 6.5 studs long with a hitbox of 2.9 drawn x1.3.
GroupSpots.LENGTH = 1.72
-- An upright or winged body is at least this part of its drawn height wide (arms, weapon, wings).
GroupSpots.WIDTH = 0.7
GroupSpots.MIN_BODY = 3
GroupSpots.WANDER = Combat.placeWander
GroupSpots.RING = 4
GroupSpots.GRID = 19 -- places of the grid `pick` may fall back to (the middle and two rings)

export type Taken = { x: number, z: number, body: number }

local bodies: { [string]: number } = {}

-- Studs a monster of `kind` and `variant` takes up on the ground (its length, or its width when that is more).
function GroupSpots.body(kind: string, variant: string?): number
	local key = `{kind}|{variant or "normal"}`
	local cached = bodies[key]
	if cached then
		return cached
	end
	local def = Monsters.get(kind)
	local look = if def then MonsterLooks.get(kind, if def.region > 0 then def.region else nil) else nil
	local asset = look and look.asset
	local out = GroupSpots.MIN_BODY
	if def and asset then
		local rules = (Combat.variants :: any)[variant or "normal"]
		local scale = Monsters.sizeOf(def, variant)
			* (asset.scale or 1)
			* (asset.visual or 1)
			* (if rules then rules.scale else 1)
		out = math.max(
			out,
			math.max(asset.rootSize[1], asset.rootSize[3]) * scale * GroupSpots.LENGTH,
			asset.height * scale * GroupSpots.WIDTH
		)
	end
	bodies[key] = out
	return out
end

-- The largest body among `kinds` (and the `leader` Elite's).
function GroupSpots.largest(kinds: { string }, variant: string?, leader: string?): number
	local most = if leader then GroupSpots.body(leader, "elite") else GroupSpots.MIN_BODY
	for _, kind in kinds do
		most = math.max(most, GroupSpots.body(kind, variant))
	end
	return most
end

-- Studs between two members' places when the largest body is `body`: both may stroll WANDER studs and never touch.
function GroupSpots.spacing(body: number): number
	return body + 2 * GroupSpots.WANDER
end

local grid: { { number } } = {}
for q = -3, 3 do
	for r = -3, 3 do
		table.insert(grid, { q + r / 2, r * math.sqrt(3) / 2 })
	end
end
table.sort(grid, function(a, b)
	local da, db = a[1] ^ 2 + a[2] ^ 2, b[1] ^ 2 + b[2] ^ 2
	if math.abs(da - db) > 1e-6 then
		return da < db
	end
	return math.atan2(a[2], a[1]) < math.atan2(b[2], b[1])
end)

-- Offset (x, z) of place `i` of the triangular grid, `spacing` studs apart (the first in its middle).
function GroupSpots.gridAt(i: number, spacing: number): (number, number)
	local p = grid[math.clamp(i, 1, #grid)]
	return p[1] * spacing, p[2] * spacing
end

-- Studs from a group's middle to its farthest place.
function GroupSpots.radius(n: number, spacing: number): number
	if n <= 1 then
		return 0
	elseif n <= GroupSpots.RING then
		return spacing / (2 * math.sin(math.pi / n))
	end
	local x, z = GroupSpots.gridAt(n, spacing)
	return math.sqrt(x * x + z * z)
end

-- Offsets { x, z } of the places of a group of `n`, `spacing` studs apart at least, turned by `turn` radians.
function GroupSpots.offsets(n: number, spacing: number, turn: number): { { number } }
	local out: { { number } } = {}
	local cos, sin = math.cos(turn), math.sin(turn)
	local ring = GroupSpots.radius(n, spacing)
	for i = 1, n do
		if n <= GroupSpots.RING then
			local a = turn + (i - 1) * 2 * math.pi / n
			table.insert(out, { math.cos(a) * ring, math.sin(a) * ring })
		else
			local x, z = GroupSpots.gridAt(i, spacing)
			table.insert(out, { x * cos - z * sin, x * sin + z * cos })
		end
	end
	return out
end

-- Whether a body of `body` studs at (x, z) keeps `room` studs to spare to every taken one.
function GroupSpots.free(x: number, z: number, body: number, room: number, taken: { Taken }): boolean
	for _, t in taken do
		local need = (body + t.body) / 2 + room
		if (x - t.x) ^ 2 + (z - t.z) ^ 2 < need * need - 1e-6 then
			return false
		end
	end
	return true
end

-- A place for one member of `body` studs in a group of `n` round (cx, cz): `ok(x, z)` = something may stand there (what
-- it returns is handed back). Returns the place and the studs the member may stroll round it; first with room for
-- everybody's stroll, then body beside body (no stroll). nil when nothing round the middle fits.
function GroupSpots.pick<T>(
	cx: number,
	cz: number,
	n: number,
	largest: number,
	body: number,
	turn: number,
	taken: { Taken },
	ok: (x: number, z: number) -> T?
): (T?, number)
	for _, stroll in { GroupSpots.WANDER, 0 } do
		local spacing = largest + 2 * stroll
		for pass = 1, 2 do
			for _, o in GroupSpots.offsets(if pass == 1 then n else GroupSpots.GRID, spacing, turn) do
				local x, z = cx + o[1], cz + o[2]
				if GroupSpots.free(x, z, body, 2 * stroll, taken) then
					local spot = ok(x, z)
					if spot ~= nil then
						return spot, stroll
					end
				end
			end
		end
	end
	return nil, 0
end

return GroupSpots
