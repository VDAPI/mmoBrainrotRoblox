--!strict
-- Helpers the lands' generators share (Logic/LandGen: Mill Vale, Owcze Pastwiska, Podgórze; owner 2026-12-17): one
-- kit per land over its ground (Logic/LandTerrain) holding the Builds, the points the trees keep off and the name
-- signs; a name sign by a road, a thatched cottage of the city's generator, a kit prop with its stand-in pieces, a
-- fence of posts and two rails. Land-relative studs. Pure and deterministic.

local Houses = require("./TownGen/Houses")
local LandTerrain = require("./LandTerrain")
local Palette = require("./TownGen/Palette")
local WorldKit = require("./WorldGen/Kit")

local o = WorldKit.o

local LandKit = {}

export type Build = WorldKit.Build
export type Sign = { x: number, z: number, rot: number, nameKey: string }
export type Clear = { number } -- land-relative x, z, radius

export type Kit = {
	L: LandTerrain.Land,
	ctx: WorldKit.Ctx,
	out: { Build },
	clear: { Clear },
	signs: { Sign },
	sign: (x: number, z: number, nameKey: string) -> (),
	keep: (x: number, z: number, r: number) -> (),
	cottage: (name: string, x: number, z: number, rot: number, w: number, d: number, style: string?) -> Build,
	prop: (b: Build, key: string, lx: number, lz: number, s: number, fallback: (bp: any, y: number) -> ()) -> (),
	fence: (b: Build, ax: number, az: number, bx: number, bz: number) -> (),
}

-- The front (-sin rot, -cos rot) of a frame turned `rot` degrees faces the direction (dx, dz).
function LandKit.facing(dx: number, dz: number): number
	return math.deg(math.atan2(-dx, -dz))
end

function LandKit.new(L: LandTerrain.Land, map: string): Kit
	local T = L.T
	local ground = L.height
	local ctx = WorldKit.new(map, ground)
	local out: { Build } = {}
	local clear: { Clear } = {}
	local signs: { Sign } = {}
	local facing = LandKit.facing

	-- A name sign by the road near (x, z): the nearest dry, gentle point 3 to 6 studs off the road's edge.
	local function sign(x: number, z: number, nameKey: string)
		local bx, bz, best = x, z, math.huge
		for dx = -30, 30, 2 do
			for dz = -30, 30, 2 do
				local px, pz = x + dx, z + dz
				local rd = T.roadDistance(px, pz)
				local d = dx * dx + dz * dz
				if
					d < best
					and rd >= 3
					and rd <= 6
					and T.streamDistance(px, pz) > 8
					and not L.isWater(px, pz)
					and L.slope(px, pz) < 0.15
				then
					bx, bz, best = px, pz, d
				end
			end
		end
		-- the board faces the road
		local e = 2
		local gx = T.roadDistance(bx + e, bz) - T.roadDistance(bx - e, bz)
		local gz = T.roadDistance(bx, bz + e) - T.roadDistance(bx, bz - e)
		table.insert(signs, { x = bx, z = bz, rot = facing(-gx, -gz), nameKey = nameKey })
	end

	local function keep(x: number, z: number, r: number)
		table.insert(clear, { x, z, r })
	end

	-- A thatched cottage (or a barn: style "craft") of the city generator, front facing `rot`.
	local function cottage(name: string, x: number, z: number, rot: number, w: number, d: number, style: string?): Build
		local bp, at = Houses.build({
			id = name,
			kind = style or "cottage",
			style = style or "cottage",
			x = x,
			z = z,
			w = w,
			d = d,
			rot = rot,
			floors = 1,
			seed = WorldKit.seed(name, x, z),
		}, ground)
		keep(x, z, math.max(w, d) * 0.75 + 4)
		local b: Build = { name = name, bp = bp, at = at, tag = "home" }
		table.insert(out, b)
		return b
	end

	-- A kit prop at a local point of a Build (its model if the kit has one, else the fallback pieces).
	local function prop(b: Build, key: string, lx: number, lz: number, s: number, fallback: (bp: any, y: number) -> ())
		local y = WorldKit.gy(ctx, b, lx, lz)
		b.bp:beginProp(key, lx, y, lz, s, "shell")
		fallback(b.bp, y)
		b.bp:endKit()
	end

	-- A fence from local a to b of a Build: posts every ~4 studs on the ground, two rails.
	local function fence(b: Build, ax: number, az: number, bx: number, bz: number)
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local n = math.max(1, math.floor(len / 4 + 0.5))
		local prev: { number }? = nil
		for k = 0, n do
			local t = k / n
			local x, z = ax + (bx - ax) * t, az + (bz - az) * t
			local y = WorldKit.gy(ctx, b, x, z)
			b.bp:box(0.4, 3.2, 0.4, x, y + 1.4, z, o(Palette.timber[1], "detail", { col = false }))
			if prev then
				for _, h in { 1.1, 2.3 } do
					b.bp:beam(
						prev[1],
						prev[2] + h,
						prev[3],
						x,
						y + h,
						z,
						0.25,
						o(Palette.timber[2], "detail", { col = false })
					)
				end
			end
			prev = { x, y, z }
		end
	end

	return {
		L = L,
		ctx = ctx,
		out = out,
		clear = clear,
		signs = signs,
		sign = sign,
		keep = keep,
		cottage = cottage,
		prop = prop,
		fence = fence,
	}
end

return LandKit
