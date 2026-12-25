--!strict
-- Fallen boulders at the foot of a region's free edge (2026-12-08, Logic/MapRim): clusters of rock on the foothills a
-- few studs in front of the cliffs, never on roads, streams, water, steep ground or the calm spots (portal canyons,
-- cave mouths). The Meadows have their own (MeadowsGen/Nature); the shaped regions call this from their generators.

local Kit = require("./Kit")
local Rng = require("../Rng")
local Steps = require("../Steps")

local RimScree = {}

-- Ground queries RimScree needs (Logic/RegionTerrain's API).
export type Ground = {
	rim: any?, -- Logic/MapRim Rim (nil: a square map, nothing to do)
	HALF: number,
	isWater: (x: number, z: number) -> boolean,
	roadDistance: (x: number, z: number) -> number,
	streamDistance: (x: number, z: number) -> number,
	slope: (x: number, z: number, step: number?) -> number,
	themeAt: (x: number, z: number) -> string,
}

export type Options = {
	seed: number,
	count: number,
	-- stone look by the theme at the boulder
	swatch: (theme: string) -> Kit.Swatch,
	-- false where nothing may stand (the generator's clearings); `placed` marks the boulder's own clearing
	clear: (x: number, z: number, r: number) -> boolean,
	placed: (x: number, z: number, r: number) -> (),
	size: { number }?, -- min, max boulder size (default 4.5..9)
}

function RimScree.place(ctx: Kit.Ctx, g: Ground, opts: Options): { Kit.Build }
	local out: { Kit.Build } = {}
	local rim = g.rim
	if not rim then
		return out
	end
	local calm: { { number } } = rim.calm
	local rng = Rng.new(opts.seed)
	local big = g.HALF
	local lo, hi = 4.5, 9
	if opts.size then
		lo, hi = opts.size[1], opts.size[2]
	end
	local fallen: { { number } } = {}
	local tries = 0
	while #fallen < opts.count and tries < opts.count * 300 do
		tries += 1
		Steps.pause()
		local x, z = rng:float(-big, big), rng:float(-big, big)
		local s = rim.signed(x, z)
		if s <= -16 or s >= -3 then
			continue
		end
		local ok = true
		for _, c in calm do
			if (c[1] - x) ^ 2 + (c[2] - z) ^ 2 < c[3] * c[3] then
				ok = false
				break
			end
		end
		ok = ok
			and opts.clear(x, z, 6)
			and not g.isWater(x, z)
			and g.roadDistance(x, z) > 10
			and g.streamDistance(x, z) > 4
			and g.slope(x, z, 3) < 0.9
		if ok then
			for _, f in fallen do
				if (f[1] - x) ^ 2 + (f[2] - z) ^ 2 < 40 * 40 then
					ok = false
					break
				end
			end
		end
		if not ok then
			continue
		end
		table.insert(fallen, { x, z })
		local b = Kit.build(ctx, `Rocks_edge_{#fallen}`, "rocks", x, z, rng:float(0, 360))
		local sw = opts.swatch(g.themeAt(x, z))
		local size = rng:float(lo, hi)
		Kit.rock(b.bp, 0, -0.8, 0, size, sw, "shell")
		for _ = 1, rng:int(2, 4) do
			local a = rng:float(0, math.pi * 2)
			local d = size * rng:float(0.7, 1.5)
			local lx, lz = math.cos(a) * d, math.sin(a) * d
			Kit.rock(b.bp, lx, Kit.gy(ctx, b, lx, lz) - 0.3, lz, size * rng:float(0.25, 0.5), sw, "detail")
		end
		opts.placed(x, z, size)
		table.insert(out, b)
	end
	return out
end

return RimScree
