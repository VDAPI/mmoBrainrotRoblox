--!strict
-- The city's side of the walked ways (open world S1 prototype, Data/WorldLayout + Data/WorldWays). A way that leaves
-- the city through an open gate and has a seam height (`seamY`) gets a cutting from the gate to the city square's
-- edge: over the drawbridge (the moat stays as it is), then a floor `half` studs each side of the way, rising or
-- falling smoothly from the ground there to the seam height at the edge, with banks blending back into the outer
-- hills over BANK studs (steep enough to read as a cliff, painted Rock by TownTerrain.materialAt). At the edge the
-- floor is exactly `seamY`, where the next map's canyon floor waits (Data/Terrain/meadows `variant`).
--
-- Pure (TownTerrain, TownGen/Outside, the tests). No cut when the prototype is off: `TownWays.active` is empty, so
-- the city's ground is unchanged. Do not require Data/Maps here (Maps requires TownTerrain).

local TerrainLayers = require("./TerrainLayers")
local TownGeom = require("./TownGeom")
local Town = require("../Data/Town")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local TownWays = {}

TownWays.BANK = 12 -- studs over which the cutting's sides blend back into the hills
TownWays.FADE_FROM = 22 -- studs along the way (from the gate) where the cut starts to take the ground (past the moat)
TownWays.FADE_TO = 50 -- ... and where it owns it fully; the floor's rise starts here
TownWays.RUN = 24 -- the polyline runs on this far past the square's edge (the floor there is the seam height)
TownWays.ROAD_W = 12 -- the road painted along the floor (as Data/Town's gate roads)

local smoothstep = TerrainLayers.smoothstep

export type Cut = {
	id: string,
	gate: string,
	pts: { { number } }, -- city-relative polyline from the gate past the edge
	cum: { number }, -- arc length at every point
	half: number, -- floor half-width
	road: number, -- the painted road's width
	bank: number,
	top: number, -- the floor at the edge (the way's seamY)
	sEdge: number, -- arc length where the polyline crosses the square's edge
	s0: number,
	s1: number,
	y0: number, -- the ground at s1 before the cut (TownTerrain sets it; the profile rises from it)
	box: { number }, -- x1, z1, x2, z2 grown by half + bank
}

-- The cuts of the layout (`on` = prototype; nil = the live flag). `ways` defaults to Data/WorldWays.
function TownWays.cuts(on: boolean?, ways: { WorldWays.Way }?): { Cut }
	local layout = if on == nil then true else on
	local out: { Cut } = {}
	if not layout then
		return out
	end
	local half = Town.city.size / 2
	local at = WorldLayout.offset("city") or { x = 0, z = 0 }
	for _, way in ways or WorldWays do
		local gate = nil :: string?
		for _, w in WorldLayout.PROTO_WAYS do
			if w.id == way.id then
				gate = w.gate
			end
		end
		if way.from ~= "city" or way.seamY == nil or gate == nil or not WorldLayout.gateOpen(gate) then
			continue
		end
		local pts: { { number } } = {}
		local cum: { number } = {}
		local s = 0
		local sEdge: number? = nil
		local function push(x: number, z: number)
			local last = pts[#pts]
			if last then
				s += math.sqrt((x - last[1]) ^ 2 + (z - last[2]) ^ 2)
			end
			table.insert(pts, { x, z })
			table.insert(cum, s)
		end
		for i, p in way.pts do
			local x, z = p[1] - at.x, p[2] - at.z
			if i == 1 then
				push(x, z)
				continue
			end
			local last = pts[#pts]
			local outside = math.max(math.abs(x), math.abs(z)) > half
			if not outside then
				push(x, z)
				continue
			end
			-- the crossing of the edge on this segment, then RUN studs on in its direction
			local lx, lz = last[1], last[2]
			local lo, hi = 0, 1
			for _ = 1, 40 do
				local mid = (lo + hi) / 2
				local mx, mz = lx + (x - lx) * mid, lz + (z - lz) * mid
				if math.max(math.abs(mx), math.abs(mz)) > half then
					hi = mid
				else
					lo = mid
				end
			end
			local cx, cz = lx + (x - lx) * lo, lz + (z - lz) * lo
			if math.sqrt((cx - lx) ^ 2 + (cz - lz) ^ 2) > 0.01 then
				push(cx, cz)
			end
			sEdge = s
			local len = math.sqrt((x - lx) ^ 2 + (z - lz) ^ 2)
			push(cx + (x - lx) / len * TownWays.RUN, cz + (z - lz) / len * TownWays.RUN)
			break
		end
		-- a way that ends on the edge point exactly (its next point lies outside the square)
		if sEdge == nil then
			local last = pts[#pts]
			if #pts >= 2 and math.abs(math.max(math.abs(last[1]), math.abs(last[2])) - half) < 0.01 then
				sEdge = s
				local prev = pts[#pts - 1]
				local len = math.sqrt((last[1] - prev[1]) ^ 2 + (last[2] - prev[2]) ^ 2)
				push(
					last[1] + (last[1] - prev[1]) / len * TownWays.RUN,
					last[2] + (last[2] - prev[2]) / len * TownWays.RUN
				)
			end
		end
		if sEdge == nil then
			continue -- the way never leaves the square
		end
		local reach = way.half + TownWays.BANK
		local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
		for _, p in pts do
			x1, z1 = math.min(x1, p[1] - reach), math.min(z1, p[2] - reach)
			x2, z2 = math.max(x2, p[1] + reach), math.max(z2, p[2] + reach)
		end
		local top = way.seamY :: number
		table.insert(out, {
			id = way.id,
			gate = gate :: string,
			pts = pts,
			cum = cum,
			half = way.half,
			road = way.road or TownWays.ROAD_W,
			bank = TownWays.BANK,
			top = top,
			sEdge = sEdge :: number,
			s0 = TownWays.FADE_FROM,
			s1 = TownWays.FADE_TO,
			y0 = top,
			box = { x1, z1, x2, z2 },
		})
	end
	return out
end

-- Distance from (x, z) to the cut's polyline and the arc length of the nearest point.
function TownWays.nearest(cut: Cut, x: number, z: number): (number, number)
	local best, bestS = math.huge, 0
	local pts = cut.pts
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local d, t = TownGeom.segDist(a[1], a[2], b[1], b[2], x, z)
		if d < best then
			best, bestS = d, cut.cum[i] + (cut.cum[i + 1] - cut.cum[i]) * t
		end
	end
	return best, bestS
end

-- The point at arc length s.
function TownWays.pointAt(cut: Cut, s: number): (number, number)
	local pts, cum = cut.pts, cut.cum
	for i = 1, #pts - 1 do
		if s <= cum[i + 1] or i == #pts - 1 then
			local span = cum[i + 1] - cum[i]
			local t = if span > 0 then math.clamp((s - cum[i]) / span, 0, 1) else 0
			return pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t, pts[i][2] + (pts[i + 1][2] - pts[i][2]) * t
		end
	end
	return pts[1][1], pts[1][2]
end

-- The floor's height at arc length s: y0 up to s1, eased to `top` at the edge, `top` past it.
function TownWays.profile(cut: Cut, s: number): number
	if s <= cut.s1 then
		return cut.y0
	elseif s >= cut.sEdge then
		return cut.top
	end
	return cut.y0 + (cut.top - cut.y0) * smoothstep((s - cut.s1) / (cut.sEdge - cut.s1))
end

-- The ground `h` at (x, z) with the cut: (new height, weight 0..1 of the cut there). `dWall` is the distance to the
-- city wall and `clear` the distance from it where the moat ends: nothing changes nearer the wall (the drawbridge
-- crosses the moat as before).
function TownWays.apply(cut: Cut, x: number, z: number, h: number, dWall: number, clear: number): (number, number)
	local b = cut.box
	if x < b[1] or x > b[3] or z < b[2] or z > b[4] or dWall <= clear then
		return h, 0
	end
	local d, s = TownWays.nearest(cut, x, z)
	if d >= cut.half + cut.bank or s <= cut.s0 then
		return h, 0
	end
	local across = if d <= cut.half then 1 else 1 - smoothstep((d - cut.half) / cut.bank)
	local along = smoothstep((s - cut.s0) / (cut.s1 - cut.s0))
	local wall = smoothstep((dWall - clear) / 8)
	local w = across * along * wall
	if w <= 0 then
		return h, 0
	end
	return h + (TownWays.profile(cut, s) - h) * w, w
end

-- The roads painted along the cuts ({ gate, w, pts } as Data/Town's outside roads).
export type Road = { gate: string, w: number, pts: { { number } } }
function TownWays.roads(cuts: { Cut }): { Road }
	local out: { Road } = {}
	for _, cut in cuts do
		table.insert(out, { gate = cut.gate, w = cut.road, pts = cut.pts })
	end
	return out
end

-- The cuts of the live layout (empty when the prototype is off). TownTerrain fills in their y0.
TownWays.active = TownWays.cuts()

return TownWays
