--!strict
-- Walks a body over a world model's own collision (Data/WorldModels geo, Blender points): the prepared models' specs
-- (tests/world_*.spec) check their ramps, ledges and caves with it.

local ModelWalk = {}

local STEP, HEAD, RADIUS = 1.5, 5, 0.9

-- The low and the high end of a collision piece over (x, y) grown by `grow`, nil when it does not reach there.
local function span(c: any, x: number, y: number, grow: number): (number?, number)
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

-- Walks from the first of `pts` ({ x, y } or { x, y, z }, Blender) to the last every half stud, on the ground (0) and
-- the pieces at most a step over the feet, its middle never lower than a step under the last footing. Returns the
-- height it ends at and nil, or what stopped it. A point with a height is reached at that height (within a stud).
function ModelWalk.walk(geo: any, pts: { { number } }): (number, string?)
	local feet = pts[1][3] or 0
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local n = math.max(1, math.ceil(len * 2))
		for k = 0, n do
			local x, y = a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n
			local floor = 0
			for _, c in geo.collide do
				local lo, hi = span(c, x, y, 0.05)
				if lo and hi <= feet + STEP then
					floor = math.max(floor, hi)
				end
			end
			if floor < feet - STEP then
				return feet, string.format("falls from %.1f to %.1f at (%.1f, %.1f)", feet, floor, x, y)
			end
			feet = floor
			for _, c in geo.collide do
				local lo, hi = span(c, x, y, RADIUS)
				if lo and hi > feet + STEP and lo < feet + HEAD then
					return feet,
						string.format("%s %.1f..%.1f in the way at (%.1f, %.1f, %.1f)", c.kind, lo, hi, x, y, feet)
				end
			end
		end
		local want = b[3]
		if want and math.abs(feet - want) > 1 then
			return feet, string.format("at %.1f, not %.1f at (%.1f, %.1f)", feet, want, b[1], b[2])
		end
	end
	return feet, nil
end

-- The highest top at (x, y) within `grow` of the pieces whose foot is under `under`.
function ModelWalk.top(geo: any, x: number, y: number, grow: number, under: number): number
	local top = 0
	for _, c in geo.collide do
		local lo, hi = span(c, x, y, grow)
		if lo and lo < under then
			top = math.max(top, hi)
		end
	end
	return top
end

return ModelWalk
