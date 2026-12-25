--!strict
-- Open world S1 prototype (docs/zespol/swiat/PLAN.md §4 "Światło, mgła, niebo, muzyka"): no snap of the light at a
-- pass. Pure (Lune): where a point stands on a walked way (Data/WorldWays: projection on the polyline, progress 0..1 and
-- distance), the weight of the far map from the way's `blend` range (smoothstep), the resolved look of a map at a clock
-- (Data/Maps `lighting` / `nightLighting` / `dayClock` with Data/MapLooks on top, as WorldController.environment) and
-- the blend of two resolved looks (numbers, colours as rgb tables, the clock on the 24 h circle) with a fog peak in the
-- middle of the way that hides the switch of the sky (a Sky object cannot be crossfaded). WorldController applies it.

local DayCycle = require("./DayCycle")
local MapLooks = require("../Data/MapLooks")
local Maps = require("../Data/Maps")
local WorldWays = require("../Data/WorldWays")

local LightBlend = {}

export type RGB = { r: number, g: number, b: number }

-- A map's resolved look at one moment (Lighting, Atmosphere, colour grading, post effects, clouds), unscaled by the
-- graphics level.
export type State = {
	clock: number,
	brightness: number,
	ambient: RGB,
	outdoorAmbient: RGB,
	fogColor: RGB,
	fogEnd: number,
	sun: RGB, -- Lighting.ColorShift_Top
	density: number,
	haze: number,
	glare: number,
	airColor: RGB,
	decay: RGB,
	tint: RGB,
	saturation: number,
	contrast: number,
	gradeBrightness: number,
	bloomIntensity: number,
	bloomSize: number,
	bloomThreshold: number,
	sunRays: number,
	farBlur: number,
	cloudCover: number, -- 0 = no clouds
	cloudDensity: number,
	cloudColor: RGB,
}

export type Way = {
	id: string,
	from: string,
	to: string,
	pts: { { number } },
	half: number,
	blend: { number },
	air: WorldWays.Air?,
}

export type Hit = {
	way: Way,
	progress: number, -- 0 at the first point .. 1 at the last, by length
	distance: number, -- from the polyline (studs)
	weight: number, -- 0 = all `from`, 1 = all `to`
}

-- The fog peak in the middle of a blend (weight 0.5, where the sky switches): Atmosphere density and haze added,
-- Lighting.FogEnd scaled down, all by 4 w (1 - w).
export type Dip = { density: number, haze: number, fog: number }
LightBlend.DIP = table.freeze({ density = 0.22, haze = 1.4, fog = 0.4 }) :: Dip

-- Studs beyond a way's walkable half-width that still count as on the way (the slopes and rims of the canyon).
LightBlend.MARGIN = 40

-- Studs over which a way's own air fades past its `reach`.
LightBlend.AIR_FADE = 30

-- Weight hysteresis round 0.5 for the things that cannot blend (the sky, painted materials).
LightBlend.SWITCH_BAND = 0.03

local function clamp01(t: number): number
	return if t < 0 then 0 elseif t > 1 then 1 else t
end

function LightBlend.smoothstep(t: number): number
	t = clamp01(t)
	return t * t * (3 - 2 * t)
end

-- Progress along a polyline of { x, z } points (0..1 by length) of the point nearest to (x, z), and the distance to it.
function LightBlend.project(pts: { { number } }, x: number, z: number): (number, number)
	local n = #pts
	if n == 0 then
		return 0, math.huge
	end
	if n == 1 then
		return 0, math.sqrt((x - pts[1][1]) ^ 2 + (z - pts[1][2]) ^ 2)
	end
	local total = 0
	local bestDist = math.huge
	local bestAlong = 0
	for i = 1, n - 1 do
		local ax, az = pts[i][1], pts[i][2]
		local bx, bz = pts[i + 1][1], pts[i + 1][2]
		local dx, dz = bx - ax, bz - az
		local len2 = dx * dx + dz * dz
		local len = math.sqrt(len2)
		local t = if len2 > 0 then clamp01(((x - ax) * dx + (z - az) * dz) / len2) else 0
		local px, pz = ax + dx * t, az + dz * t
		local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d < bestDist then
			bestDist = d
			bestAlong = total + len * t
		end
		total += len
	end
	if total <= 0 then
		return 0, bestDist
	end
	return bestAlong / total, bestDist
end

-- Weight of the `to` map at a progress: 0 before blend[1], 1 after blend[2], smoothstep between.
function LightBlend.weight(progress: number, blend: { number }): number
	local a, b = blend[1] or 0, blend[2] or 1
	if b <= a then
		return if progress >= a then 1 else 0
	end
	return LightBlend.smoothstep((progress - a) / (b - a))
end

-- How far (0..1) the way's own air (Data/WorldWays `air`) holds at a progress and a distance from its line.
function LightBlend.airWeight(air: WorldWays.Air?, progress: number, distance: number): number
	if not air or progress <= air.from or progress >= air.to then
		return 0
	end
	local rise = LightBlend.smoothstep((progress - air.from) / math.max(air.full[1] - air.from, 1e-6))
	local fall = LightBlend.smoothstep((air.to - progress) / math.max(air.to - air.full[2], 1e-6))
	return math.min(rise, fall)
		* LightBlend.smoothstep((air.reach + LightBlend.AIR_FADE - distance) / LightBlend.AIR_FADE)
end

-- The way the point stands on (nearest within its half-width + margin), nil when on none.
function LightBlend.locate(ways: { Way }, x: number, z: number, margin: number?): Hit?
	local extra = margin or LightBlend.MARGIN
	local best: Hit? = nil
	for _, way in ways do
		local progress, distance = LightBlend.project(way.pts, x, z)
		local air = way.air
		local on = distance <= way.half + extra or LightBlend.airWeight(air, progress, distance) > 0
		if on and (best == nil or distance < best.distance) then
			best = {
				way = way,
				progress = progress,
				distance = distance,
				weight = LightBlend.weight(progress, way.blend),
			}
		end
	end
	return best
end

-- Which side's sky and materials show: `to` once the weight passes 0.5 + band, back to `from` under 0.5 - band.
function LightBlend.side(weight: number, wasTo: boolean): boolean
	if wasTo then
		return weight > 0.5 - LightBlend.SWITCH_BAND
	end
	return weight >= 0.5 + LightBlend.SWITCH_BAND
end

-- Colours ----------------------------------------------------------------------------------------------------------

function LightBlend.rgb(hex: string): RGB
	local h = string.gsub(hex, "#", "")
	local function channel(at: number): number
		return (tonumber(string.sub(h, at, at + 1), 16) or 0) / 255
	end
	return { r = channel(1), g = channel(3), b = channel(5) }
end

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

local function mixRgb(a: RGB, b: RGB, t: number): RGB
	return { r = lerp(a.r, b.r, t), g = lerp(a.g, b.g, t), b = lerp(a.b, b.b, t) }
end
LightBlend.mixRgb = mixRgb

-- Clock on the 24 h circle: the shorter way round (22 -> 17 goes back through the evening, 3 -> 17 through midnight).
function LightBlend.mixClock(a: number, b: number, t: number): number
	local d = (b - a) % 24
	if d > 12 then
		d -= 24
	end
	return (a + d * t) % 24
end

-- Resolving ---------------------------------------------------------------------------------------------------------

-- A map's look at the shared cycle clock `cycle` (Logic/DayCycle.shown); the same numbers WorldController.environment
-- and applyPost write for the map (without the area mood, the event tint and the graphics level). nil = unknown map.
function LightBlend.resolve(mapId: string, cycle: number): State?
	local map = Maps.get(mapId)
	if not map then
		return nil
	end
	local day = map.lighting
	local look = MapLooks.of(mapId)
	local night = if map.dayNight and look.clock == nil then map.nightLighting else nil
	local clock, t = look.clock or day.clockTime, 0
	if night then
		clock = cycle
		t = DayCycle.nightness(clock)
		if map.dayClock then
			clock = DayCycle.duskClock(clock, t, map.dayClock[1], map.dayClock[2])
		end
	end
	local n = night or day
	local function mix(a: string, b: string): RGB
		return mixRgb(LightBlend.rgb(a), LightBlend.rgb(b), t)
	end
	local sunHex = if night then MapLooks.sunAt(clock) else look.sunColor
	local clouds = look.clouds
	local contrast, gradeBrightness = MapLooks.grade(look, t)
	return {
		clock = clock,
		brightness = lerp(day.brightness, n.brightness, t),
		ambient = mix(day.ambient, n.ambient),
		outdoorAmbient = mix(day.outdoorAmbient, n.outdoorAmbient),
		fogColor = mix(day.fogColor, n.fogColor),
		fogEnd = lerp(day.fogEnd, n.fogEnd, t),
		sun = mixRgb(LightBlend.rgb(sunHex), { r = 1, g = 1, b = 1 }, t),
		density = lerp(day.atmosphere.density, n.atmosphere.density, t),
		haze = lerp(day.atmosphere.haze, n.atmosphere.haze, t),
		glare = lerp(day.atmosphere.glare, n.atmosphere.glare, t),
		airColor = mix(day.atmosphere.color, n.atmosphere.color),
		decay = mix(day.atmosphere.decay, n.atmosphere.decay),
		tint = mix(day.tint, n.tint),
		saturation = lerp(day.saturation, n.saturation, t),
		contrast = contrast,
		gradeBrightness = gradeBrightness,
		bloomIntensity = look.bloom.intensity,
		bloomSize = look.bloom.size,
		bloomThreshold = look.bloom.threshold,
		sunRays = look.sunRays,
		farBlur = look.farBlur,
		cloudCover = if clouds then clouds.cover else 0,
		cloudDensity = if clouds then clouds.density else 0,
		cloudColor = LightBlend.rgb(if clouds then clouds.color else "#F4F4F4"),
	}
end

-- The clock a map shows for its painted sky at the cycle clock (nil = no cycle: the look's fixed sky).
function LightBlend.skyClock(mapId: string, cycle: number): number?
	local map = Maps.get(mapId)
	if not map or not map.dayNight or MapLooks.of(mapId).clock ~= nil or map.nightLighting == nil then
		return nil
	end
	return cycle
end

-- Whether a map shows night at the cycle clock (fixed-hour maps never do; as WorldController.HasDayNight + isNight).
function LightBlend.isNight(mapId: string, cycle: number): boolean
	return LightBlend.skyClock(mapId, cycle) ~= nil and DayCycle.isNight(cycle)
end

-- Blending ----------------------------------------------------------------------------------------------------------

-- The blend of two resolved looks at weight w (0 = a, 1 = b), with the fog peak `dip` (nil = none) at w = 0.5.
-- Clouds: a side without clouds keeps the other side's colour while its cover goes to 0.
function LightBlend.mix(a: State, b: State, w: number, dip: Dip?): State
	w = clamp01(w)
	local cloudA = if a.cloudCover > 0 then a.cloudColor else b.cloudColor
	local cloudB = if b.cloudCover > 0 then b.cloudColor else a.cloudColor
	local out: State = {
		clock = LightBlend.mixClock(a.clock, b.clock, w),
		brightness = lerp(a.brightness, b.brightness, w),
		ambient = mixRgb(a.ambient, b.ambient, w),
		outdoorAmbient = mixRgb(a.outdoorAmbient, b.outdoorAmbient, w),
		fogColor = mixRgb(a.fogColor, b.fogColor, w),
		fogEnd = lerp(a.fogEnd, b.fogEnd, w),
		sun = mixRgb(a.sun, b.sun, w),
		density = lerp(a.density, b.density, w),
		haze = lerp(a.haze, b.haze, w),
		glare = lerp(a.glare, b.glare, w),
		airColor = mixRgb(a.airColor, b.airColor, w),
		decay = mixRgb(a.decay, b.decay, w),
		tint = mixRgb(a.tint, b.tint, w),
		saturation = lerp(a.saturation, b.saturation, w),
		contrast = lerp(a.contrast, b.contrast, w),
		gradeBrightness = lerp(a.gradeBrightness, b.gradeBrightness, w),
		bloomIntensity = lerp(a.bloomIntensity, b.bloomIntensity, w),
		bloomSize = lerp(a.bloomSize, b.bloomSize, w),
		bloomThreshold = lerp(a.bloomThreshold, b.bloomThreshold, w),
		sunRays = lerp(a.sunRays, b.sunRays, w),
		farBlur = lerp(a.farBlur, b.farBlur, w),
		cloudCover = lerp(a.cloudCover, b.cloudCover, w),
		cloudDensity = lerp(a.cloudDensity, b.cloudDensity, w),
		cloudColor = mixRgb(cloudA, cloudB, w),
	}
	if dip then
		local d = 4 * w * (1 - w)
		out.density = math.min(1, out.density + dip.density * d)
		out.haze = math.min(10, out.haze + dip.haze * d)
		out.fogEnd *= 1 - dip.fog * d
	end
	return out
end

-- A state with the way's own air over it at weight `k` (LightBlend.airWeight).
function LightBlend.air(s: State, air: WorldWays.Air?, k: number): State
	if not air or k <= 0 then
		return s
	end
	local out: any = table.clone(s)
	for _, key in { "fogEnd", "density", "haze", "glare", "saturation" } do
		local want: number? = (air :: any)[key]
		if want then
			out[key] = lerp(out[key], want, k)
		end
	end
	local colors = { "ambient", "outdoorAmbient", "fogColor", "sun", "airColor", "decay", "tint", "cloudColor" }
	for _, key in colors do
		local want: string? = (air :: any)[key]
		if want then
			out[key] = mixRgb(out[key], LightBlend.rgb(want), k)
		end
	end
	return out
end

-- Terrain material colours (Data/MapLooks.terrainColorsOf) that differ between two maps, blended at w: material name
-- -> colour. Materials both maps colour the same are left out (nothing to write).
function LightBlend.terrainColors(fromMap: string, toMap: string, w: number): { [string]: RGB }
	local a = MapLooks.terrainColorsOf(fromMap)
	local b = MapLooks.terrainColorsOf(toMap)
	local out: { [string]: RGB } = {}
	for name, hexA in a do
		local hexB = b[name] or hexA
		if string.upper(hexB) ~= string.upper(hexA) then
			out[name] = mixRgb(LightBlend.rgb(hexA), LightBlend.rgb(hexB), clamp01(w))
		end
	end
	return out
end

return table.freeze(LightBlend)
