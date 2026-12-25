--!strict
--!native
--!optimize 2
-- The rock over a walk-in cave (Logic/CaveTunnel, owner 2026-12-08): the free edge's cliff behind a cave mouth is
-- often lower than the passage and the hall need, so a map's height function (Logic/RegionTerrain,
-- Logic/MeadowsTerrain) raises its ground over every tunnel to at least ROOF studs over the passage's roof and the
-- hall's dome, falling away FALL studs per stud beside them (a steep rocky knoll the cave runs into). Nothing changes
-- before the tunnel's `front` studs into the mouth's frame (the threshold and the mouth's own frame of parts).
-- World/Build.tunnel carves the passage and the hall out of that ground. Pure.

local CaveTunnel = require("./CaveTunnel")

local TunnelCover = {}

TunnelCover.ROOF = 8 -- studs of rock over the passage's roof and the hall's dome (less the noise)
TunnelCover.NOISE = 2.5 -- the cover's top varies this much up and down
TunnelCover.FALL = 1.6 -- studs down per stud beside the passage and round the hall
-- (where the cover starts: each tunnel's `front`, Data/CaveTunnels, default Logic/CaveTunnel.FRONT; the threshold
-- before it stays the map's own)
TunnelCover.SIDE = 5 -- the full height reaches this far past the passage's walls and the hall's edge

export type Cover = {
	-- the ground `h` at (x, z) with the cover over the tunnels
	apply: (x: number, z: number, h: number) -> number,
	-- the highest top of the cover over a square block (x0, z0, side), or -inf when it misses every tunnel
	top: (x0: number, z0: number, side: number) -> number,
	-- the mouth's floor of each tunnel (the map's ground at its mouth, read once when the cover is made)
	floors: { [string]: number },
	-- whether (x, z) lies in the reach of any tunnel's cover (its box, slopes included)
	near: (x: number, z: number) -> boolean,
}

type Item = { t: CaveTunnel.Tunnel, y0: number, box: { number }, peak: number }

-- Cover of `map`'s tunnels over the ground function `ground` (the map's ground before roads and water, the same at
-- every mouth as its final height: tests/cavetunnel.spec); `noise` (x, z) -> -1..1 roughens its top.
function TunnelCover.new(
	map: string,
	ground: (x: number, z: number) -> number,
	noise: ((x: number, z: number) -> number)?
): Cover
	local items: { Item } = {}
	local floors: { [string]: number } = {}
	for _, t in CaveTunnel.onMap(map) do
		local y0 = ground(t.mouth.x, t.mouth.z)
		floors[t.id] = y0
		local peak = math.max(t.h + TunnelCover.ROOF, t.hall.y + t.hall.h + TunnelCover.ROOF)
		-- the reach of the slopes past the passage and the hall
		local reach = peak / TunnelCover.FALL + TunnelCover.SIDE + 4
		local x1, z1, x2, z2 = math.huge, math.huge, -math.huge, -math.huge
		for _, p in t.path do
			x1, z1 = math.min(x1, p.x - t.w / 2 - reach), math.min(z1, p.z - t.w / 2 - reach)
			x2, z2 = math.max(x2, p.x + t.w / 2 + reach), math.max(z2, p.z + t.w / 2 + reach)
		end
		local hall = t.hall
		x1, z1 = math.min(x1, hall.x - hall.r - reach), math.min(z1, hall.z - hall.r - reach)
		x2, z2 = math.max(x2, hall.x + hall.r + reach), math.max(z2, hall.z + hall.r + reach)
		table.insert(items, { t = t, y0 = y0, box = { x1, z1, x2, z2 }, peak = y0 + peak + TunnelCover.NOISE })
	end

	local function need(item: Item, x: number, z: number): number
		local t = item.t
		local m = t.mouth
		local r = math.rad(m.rot)
		-- depth into the mouth's frame (local z)
		local lz = math.sin(r) * (x - m.x) + math.cos(r) * (z - m.z)
		if lz < t.front then
			return -math.huge
		end
		local hall = t.hall
		local e = math.sqrt((x - hall.x) ^ 2 + (z - hall.z) ^ 2)
		local best = hall.y + hall.h + TunnelCover.ROOF - math.max(0, e - hall.r - TunnelCover.SIDE) * TunnelCover.FALL
		local d, s = CaveTunnel.distance(t, x, z)
		local roof = CaveTunnel.floorAt(t, s) + t.h + TunnelCover.ROOF
		best = math.max(best, roof - math.max(0, d - t.w / 2 - TunnelCover.SIDE) * TunnelCover.FALL)
		return item.y0 + best
	end

	local function apply(x: number, z: number, h: number): number
		for _, item in items do
			local b = item.box
			if x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] and h < item.peak then
				local n = need(item, x, z)
				if n > -math.huge then
					n += if noise then noise(x, z) * TunnelCover.NOISE else 0
					if n > h then
						h = n
					end
				end
			end
		end
		return h
	end

	local function top(x0: number, z0: number, side: number): number
		local best = -math.huge
		for _, item in items do
			local b = item.box
			if x0 <= b[3] and x0 + side >= b[1] and z0 <= b[4] and z0 + side >= b[2] then
				best = math.max(best, item.peak)
			end
		end
		return best
	end

	local function near(x: number, z: number): boolean
		for _, item in items do
			local b = item.box
			if x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] then
				return true
			end
		end
		return false
	end

	return { apply = apply, top = top, floors = floors, near = near }
end

return TunnelCover
