--!strict
-- Room plan of a generated cave (S19): a chain of 3–5 rooms from the entrance (west) to the east, plus 1–2
-- side rooms, joined by corridors, and (audit 2026-12-15) one corridor closing a loop where the rooms allow it. Deterministic from the seed, pure (Lune): the server carves it
-- (World/Layouts/CaveTemplate) and Logic/AreaSpawns places the monster groups in the same rooms.

local Rng = require("./Rng")

export type Room = { x: number, z: number, r: number, h: number }
export type Corridor = { ax: number, az: number, bx: number, bz: number, w: number }
export type Plan = { rooms: { Room }, corridors: { Corridor } }

local CaveGen = {}

CaveGen.SIZE = 480 -- map size (studs) of a generated cave
CaveGen.ENTRANCE = { x = -185, z = 0, r = 36, h = 22 }

local EDGE = 26 -- rooms keep this far from the map edge
local GAP = 14 -- minimum rock between two rooms

local function fits(rooms: { Room }, candidate: Room): boolean
	local half = CaveGen.SIZE / 2 - EDGE
	if math.abs(candidate.x) + candidate.r > half or math.abs(candidate.z) + candidate.r > half then
		return false
	end
	for _, room in rooms do
		local dx, dz = room.x - candidate.x, room.z - candidate.z
		if math.sqrt(dx * dx + dz * dz) < room.r + candidate.r + GAP then
			return false
		end
	end
	return true
end

function CaveGen.generate(seed: number): Plan
	local rng = Rng.new(seed)
	local entrance = CaveGen.ENTRANCE
	local rooms: { Room } = { { x = entrance.x, z = entrance.z, r = entrance.r, h = entrance.h } }
	local corridors: { Corridor } = {}

	local function link(a: Room, b: Room)
		table.insert(corridors, { ax = a.x, az = a.z, bx = b.x, bz = b.z, w = rng:int(14, 18) })
	end

	-- Main chain eastwards.
	local chain = rng:int(3, 5)
	local step = (CaveGen.SIZE / 2 - EDGE - 50 - (entrance.x + entrance.r)) / chain
	local previous = rooms[1]
	for i = 1, chain do
		local placed: Room? = nil
		for _ = 1, 30 do
			local r = rng:int(40, 56)
			local candidate = {
				x = entrance.x + entrance.r + step * i - step * 0.4 + rng:float(-12, 12),
				z = rng:float(-80, 80),
				r = r,
				h = rng:int(22, 30),
			}
			if fits(rooms, candidate) then
				placed = candidate
				break
			end
		end
		if placed then
			table.insert(rooms, placed)
			link(previous, placed)
			previous = placed
		end
	end

	-- Side rooms off the chain (north or south).
	local sides = rng:int(1, 2)
	for _ = 1, sides do
		for _ = 1, 30 do
			local parent = rooms[rng:int(2, #rooms)]
			local direction = if rng:chance(0.5) then 1 else -1
			local r = rng:int(36, 48)
			local candidate = {
				x = parent.x + rng:float(-30, 30),
				z = parent.z + direction * (parent.r + r + rng:float(GAP + 6, GAP + 30)),
				r = r,
				h = rng:int(20, 26),
			}
			if fits(rooms, candidate) then
				table.insert(rooms, candidate)
				link(parent, candidate)
				break
			end
		end
	end
	CaveGen.closeLoop(rooms, corridors)
	return { rooms = rooms, corridors = corridors }
end

-- Audit "Jaskinie" P4 (2026-12-15): one corridor that closes a loop, so the way back from a side room is not the way
-- in. The shortest pair of rooms not joined yet (never the entrance), when the corridor between them stays clear of
-- every other room (LOOP_CLEAR studs off its wall) and is at most LOOP_MAX studs of rock long. No roll of the seed:
-- the rooms and the other corridors stay exactly as they were. Nothing when no pair fits.
CaveGen.LOOP_MAX = 150
local LOOP_CLEAR = 10
local LOOP_WIDTH = 14

local function segmentDistance(px: number, pz: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local len2 = dx * dx + dz * dz
	local t = if len2 > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / len2, 0, 1) else 0
	local cx, cz = ax + dx * t, az + dz * t
	return math.sqrt((px - cx) ^ 2 + (pz - cz) ^ 2)
end

function CaveGen.closeLoop(rooms: { Room }, corridors: { Corridor })
	local function joined(a: Room, b: Room): boolean
		for _, c in corridors do
			if
				(c.ax == a.x and c.az == a.z and c.bx == b.x and c.bz == b.z)
				or (c.ax == b.x and c.az == b.z and c.bx == a.x and c.bz == a.z)
			then
				return true
			end
		end
		return false
	end
	local best: { a: Room, b: Room }? = nil
	local bestRock = math.huge
	for i = 2, #rooms do
		for j = i + 1, #rooms do
			local a, b = rooms[i], rooms[j]
			local rock = math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) - a.r - b.r
			if rock < bestRock and rock <= CaveGen.LOOP_MAX and not joined(a, b) then
				local clear = true
				for k, other in rooms do
					if k ~= i and k ~= j then
						local d = segmentDistance(other.x, other.z, a.x, a.z, b.x, b.z)
						if d < other.r + LOOP_CLEAR + LOOP_WIDTH / 2 then
							clear = false
							break
						end
					end
				end
				if clear then
					best, bestRock = { a = a, b = b }, rock
				end
			end
		end
	end
	if best then
		table.insert(corridors, { ax = best.a.x, az = best.a.z, bx = best.b.x, bz = best.b.z, w = LOOP_WIDTH })
	end
end

return CaveGen
