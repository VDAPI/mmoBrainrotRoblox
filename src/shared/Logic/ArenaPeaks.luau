--!strict
-- 2026-12-15 arena_bryla (audit arena_wyglad P9): the land round the arena server's map (Data/Maps arena_pit) in style
-- C (docs/wyglad/STYL.md): a ring of sharp snowy peaks closing the horizon and rolling foothills before them, instead of
-- twelve equal mounds. Pure: World/Layouts/arena_pit writes the balls of terrain these return. Everything stands off
-- the layout (its half side + a clear margin), so no peak or hill reaches a field or the lobby. Fixed tables, no
-- random numbers: every server draws the same land.

export type Ball = { x: number, y: number, z: number, r: number, material: string }
export type Peak = { x: number, z: number, height: number, foot: number, lean: number }
export type Hill = { x: number, z: number, radius: number, height: number, material: string }

local ArenaPeaks = {}

ArenaPeaks.SNOW_FROM = 235 -- STYL.md: snow from about 235 studs
ArenaPeaks.CLEAR = 30 -- the least gap between the layout's edge and the foot of a peak or a hill
ArenaPeaks.LAYERS = 6 -- balls of terrain a peak

-- { turn in degrees, distance past the layout's edge, height, lean (the top's shift, studs, along the turn's side) }
local PEAKS: { { number } } = {
	{ 8, 250, 330, 24 },
	{ 40, 300, 260, -18 },
	{ 74, 230, 300, 12 },
	{ 112, 280, 360, -26 },
	{ 146, 240, 250, 16 },
	{ 182, 310, 340, -10 },
	{ 218, 235, 280, 20 },
	{ 252, 290, 310, -22 },
	{ 290, 245, 240, 14 },
	{ 326, 285, 350, -16 },
}

-- { turn in degrees, distance past the layout's edge, radius, height, rock (1) or grass (0) }
local HILLS: { { number } } = {
	{ 0, 70, 46, 22, 0 },
	{ 27, 95, 60, 34, 1 },
	{ 55, 62, 38, 16, 0 },
	{ 88, 100, 58, 38, 1 },
	{ 118, 66, 42, 20, 0 },
	{ 150, 92, 54, 30, 1 },
	{ 178, 64, 40, 18, 0 },
	{ 206, 104, 62, 40, 1 },
	{ 236, 70, 44, 22, 0 },
	{ 266, 96, 56, 32, 1 },
	{ 298, 62, 38, 16, 0 },
	{ 330, 100, 60, 36, 1 },
}

-- Half the cone's width at the ground for a peak of `height` (steep: a foot of half the height).
local function footOf(height: number): number
	return height * 0.5
end

-- The peaks round a layout of side `size` (Data/ArenaPit.layout(mode).size), centred on the map's centre.
function ArenaPeaks.peaks(size: number): { Peak }
	local half = size / 2
	local out: { Peak } = {}
	for _, p in PEAKS do
		local ang = math.rad(p[1])
		-- the foot never reaches the layout: the distance counts from the edge of the layout's square, along the
		-- diagonal the corner is sqrt(2) times as far
		local dist = half * math.sqrt(2) + p[2]
		table.insert(out, {
			x = math.cos(ang) * dist,
			z = math.sin(ang) * dist,
			height = p[3],
			foot = footOf(p[3]),
			lean = p[4],
		})
	end
	return out
end

-- The foothills between the layout and the peaks.
function ArenaPeaks.hills(size: number): { Hill }
	local half = size / 2
	local out: { Hill } = {}
	for _, h in HILLS do
		local ang = math.rad(h[1])
		local dist = half * math.sqrt(2) + h[2]
		table.insert(out, {
			x = math.cos(ang) * dist,
			z = math.sin(ang) * dist,
			radius = h[3],
			height = h[4],
			material = if h[5] == 1 then "Rock" else "Grass",
		})
	end
	return out
end

-- The balls of terrain that draw a peak: a stack of balls inscribed in its cone, from below the ground to near the
-- top, the top leaning by `lean`; rock below, slate higher up, snow on the balls over SNOW_FROM.
function ArenaPeaks.balls(peak: Peak): { Ball }
	local H, foot = peak.height, peak.foot
	local sin = foot / math.sqrt(H * H + foot * foot)
	local n = ArenaPeaks.LAYERS
	local len = math.sqrt(peak.x * peak.x + peak.z * peak.z)
	-- the lean goes sideways (across the line to the centre), so the silhouette is not a row of equal cones
	local sx, sz = -peak.z / len, peak.x / len
	local out: { Ball } = {}
	for k = 0, n - 1 do
		local f = k / (n - 1)
		local c = -0.15 * H + f * 0.95 * H
		local r = math.max((H - c) * sin, 4)
		local bottom = c - r
		local material = if bottom > ArenaPeaks.SNOW_FROM - 40 or c > ArenaPeaks.SNOW_FROM
			then "Snow"
			elseif f >= 0.5 then "Slate"
			else "Rock"
		table.insert(out, {
			x = peak.x + sx * peak.lean * f,
			y = c,
			z = peak.z + sz * peak.lean * f,
			r = r,
			material = material,
		})
	end
	return out
end

return ArenaPeaks
