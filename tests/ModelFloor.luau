--!strict
-- What a player stands on in a world model (Data/WorldModels), in the model's own frame (Blender studs over its base):
-- its collision and the ground drawn along its grass (Geo.relief). For the specs of the single models: walks a line of
-- points and says where it breaks.

local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local ModelFloor = {}

ModelFloor.STEP = 2.2 -- a walked step up
ModelFloor.BODY = 4.8 -- free over the feet

export type Entry = { placement: any, place: any, geo: any }

-- The placement `id` as it stands in the open world.
function ModelFloor.entry(id: string): Entry
	for _, e in WorldModels.active(true) do
		if e.placement.id == id then
			return e
		end
	end
	error(`{id} stands nowhere`)
end

-- 2026-12-23: points read off the art ({ x, y } or { x, y, z }, a disc { x, y, r }) of a placed model in the studs of
-- `entry.geo` (an enlarged one: Data/WorldModels `scale`); a height alone: times `entry.place.scale or 1`.
function ModelFloor.art(entry: Entry, points: { { number } }): { { number } }
	local out = {}
	for i, p in points do
		local q = {}
		for k, v in p do
			q[k] = v * (entry.place.scale or 1)
		end
		out[i] = q
	end
	return out
end

-- Its placement's data (Data/WorldModels).
function ModelFloor.placement(id: string): any
	for _, p in WorldModelsData.placements do
		if p.id == id then
			return p
		end
	end
	error(`no placement {id}`)
end

-- The low and the high end of a collision piece over (x, y) grown by `grow`, nil when it does not reach there (nor for a ladder).
function ModelFloor.span(c: any, x: number, y: number, grow: number): (number?, number)
	if c.kind == "truss" then
		return nil, 0
	end
	if c.kind == "cyl" then
		if (x - c.c[1]) ^ 2 + (y - c.c[2]) ^ 2 > (c.r + grow) ^ 2 then
			return nil, 0
		end
		return c.z[1], c.z[2]
	end
	local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
	local yaw = math.rad(c.yaw or 0)
	local dx, dy = x - cx, y - cy
	local u, v = dx * math.cos(yaw) + dy * math.sin(yaw), dy * math.cos(yaw) - dx * math.sin(yaw)
	local hx, hy = math.abs(c.x[2] - c.x[1]) / 2, math.abs(c.y[2] - c.y[1]) / 2
	if math.abs(u) > hx + grow or math.abs(v) > hy + grow then
		return nil, 0
	end
	if c.kind == "ramp" then
		local t = math.clamp((v + hy) / (2 * hy), 0, 1)
		if c.y[2] < c.y[1] then
			t = 1 - t
		end
		return c.base, c.z[1] + (c.z[2] - c.z[1]) * t
	end
	return c.z[1], c.z[2]
end

-- The ground at (x, y): along the model's grass, else its base (or `ground`, the placement's own level there).
function ModelFloor.ground(geo: any, x: number, y: number, ground: number?): number
	return (if geo.relief then WorldModels.reliefHeight(geo.relief, x, y) else nil) or ground or 0
end

-- Where feet at height `from` come to stand at (x, y): the highest top a step reaches; nil when something is in the way.
function ModelFloor.step(geo: any, x: number, y: number, from: number, ground: number?): number?
	local feet = ModelFloor.ground(geo, x, y, ground)
	if feet > from + ModelFloor.STEP then
		return nil
	end
	for _, c in geo.collide do
		if c.kind ~= "truss" then
			local lo, hi = ModelFloor.span(c, x, y, 0)
			if lo and hi > feet and hi <= from + ModelFloor.STEP then
				feet = hi
			end
		end
	end
	for _, c in geo.collide do
		if c.kind ~= "truss" then
			local lo, hi = ModelFloor.span(c, x, y, 0)
			if lo and hi > feet + 0.05 and lo < feet + ModelFloor.BODY then
				return nil
			end
		end
	end
	return feet
end

-- Walks from point to point ({ x, y }) every half stud, from the height `from`, never falling over `drop` (4): the
-- height reached, or nil and the place it broke at.
function ModelFloor.walk(geo: any, points: { { number } }, from: number, drop: number?): (number?, string)
	local feet = from
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local n = math.max(1, math.ceil(math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2) / 0.5))
		for k = 0, n do
			local x, y = a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n
			local now = ModelFloor.step(geo, x, y, feet)
			if not now then
				return nil, string.format("a wall at %.1f, %.1f from %.1f", x, y, feet)
			end
			if now < feet - (drop or 4) then
				return nil, string.format("a fall at %.1f, %.1f from %.1f to %.1f", x, y, feet, now)
			end
			feet = now
		end
	end
	return feet, "walked"
end

-- Every point of the disc { x, y, r } free of the model over the ground, ground within `slope` of its middle's.
function ModelFloor.open(geo: any, disc: { number }, slope: number?): boolean
	local middle = ModelFloor.ground(geo, disc[1], disc[2])
	for dx = -disc[3], disc[3], 1 do
		for dy = -disc[3], disc[3], 1 do
			if dx * dx + dy * dy <= disc[3] * disc[3] then
				local x, y = disc[1] + dx, disc[2] + dy
				local ground = ModelFloor.ground(geo, x, y)
				if math.abs(ground - middle) > (slope or 1.5) then
					return false
				end
				local feet = ModelFloor.step(geo, x, y, ground)
				if not feet or feet > ground + ModelFloor.STEP then
					return false
				end
			end
		end
	end
	return true
end

return ModelFloor
