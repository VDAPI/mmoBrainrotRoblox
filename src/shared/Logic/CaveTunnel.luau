--!strict
-- Walk-in caves (owner 2026-12-08, Data/CaveTunnels): the passage from a cave mouth of a region map into the rock of
-- the free edge and the hall at its end with the cave's portal. The passage runs straight from the mouth, then bends
-- by `turn` degrees on an even curve; its floor keeps the mouth's level, goes down `down` studs over the ramp and is
-- level again into the hall. Everything is given on the map (x, z) with heights relative to the mouth's floor (the
-- ground at the mouth, Data/Areas), so the same tunnel serves the server's carving (World/Build.tunnel), the
-- dressing (Logic/WorldGen/Tunnel), the portal (Data/Portals `hall`) and the tests without a height function. The
-- mouth's frame is the Logic/WorldGen/Kit convention: x across, z into the rock, -z the face the player comes from.
-- Pure.

local Areas = require("../Data/Areas")
local CaveTunnels = require("../Data/CaveTunnels")

local CaveTunnel = {}

-- Distance between two points of the path (studs).
CaveTunnel.STEP = 2
-- Defaults of Data/CaveTunnels.
CaveTunnel.W = 18
CaveTunnel.H = 19
CaveTunnel.HALL = 22
CaveTunnel.HALL_H = 28
-- The lining of rock (World/Build.tunnel) starts this far into the passage: before it the mouth's own frame (the
-- generators' parts) is the roof, and a ball of lining would bulge out over the threshold.
CaveTunnel.SHELL_FROM = 14
CaveTunnel.SHELL = 4 -- studs of lining round the passage
CaveTunnel.HALL_SHELL = 5
-- Default of Data/CaveTunnels `front`: the rock over the passage starts this far into the mouth's frame.
CaveTunnel.FRONT = 4
-- How far into the hall (along the passage's last direction, past the hall's centre) the portal stands.
CaveTunnel.PORTAL_IN = 0.2
-- The floor (World/Build.tunnel) reaches this far past the passage's walls and the hall's edge: under all its air.
CaveTunnel.FLOOR_PAD = 3

export type Point = {
	x: number, -- on the map
	z: number,
	y: number, -- the floor, relative to the mouth's floor
	s: number, -- arc length from the mouth
	dx: number, -- the passage's direction on the map (unit)
	dz: number,
	heading: number, -- degrees, relative to the mouth's rotation
}

export type Ball = { x: number, y: number, z: number, r: number }

export type Tunnel = {
	id: string, -- the cave portal (Data/Portals)
	map: string,
	cave: string,
	style: string,
	spec: CaveTunnels.Spec,
	mouth: { x: number, z: number, rot: number },
	w: number,
	h: number,
	len: number,
	down: number,
	ramp: { number }, -- arc lengths where the floor starts and stops going down
	stairs: boolean,
	front: number, -- where the rock over the passage starts (Logic/TunnelCover), studs into the mouth's frame
	path: { Point }, -- every STEP studs, s = 0 at the mouth to s = len at the hall's edge
	hall: { x: number, z: number, y: number, r: number, h: number, rot: number },
	portal: { x: number, z: number, y: number, rot: number },
}

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

-- Map point of a point in the frame at (x, z) rotated by rot degrees (Logic/WorldGen/Kit.toWorld).
local function toWorld(x: number, z: number, rot: number, lx: number, lz: number): (number, number)
	local r = math.rad(rot)
	local c, s = math.cos(r), math.sin(r)
	return x + c * lx + s * lz, z - s * lx + c * lz
end
CaveTunnel.toWorld = toWorld

-- The floor at arc length s (relative to the mouth's floor): level, an even ramp down (eased at both ends), level.
function CaveTunnel.floorAt(t: Tunnel, s: number): number
	local a, b = t.ramp[1], t.ramp[2]
	if s <= a then
		return 0
	elseif s >= b then
		return -t.down
	end
	local k = (s - a) / (b - a)
	-- mostly even (stairs need an even pitch), eased over the first and last tenth
	local eased = 0.8 * k + 0.2 * smooth(k)
	return -t.down * eased
end

local function build(id: string, spec: CaveTunnels.Spec, map: string, entrance: Areas.CaveEntrance): Tunnel
	local len = spec.len
	local turn = spec.turn or 0
	local straight = len * (spec.split or 0.45)
	local ramp = spec.ramp or { 0.32, 0.86 }
	local t: Tunnel = {
		id = id,
		map = map,
		cave = entrance.cave,
		style = spec.style,
		spec = spec,
		mouth = { x = entrance.x, z = entrance.z, rot = entrance.rot },
		w = spec.w or CaveTunnel.W,
		h = spec.h or CaveTunnel.H,
		len = len,
		down = spec.down or 0,
		ramp = { ramp[1] * len, ramp[2] * len },
		stairs = spec.stairs == true,
		front = spec.front or CaveTunnel.FRONT,
		path = {},
		hall = { x = 0, z = 0, y = 0, r = 0, h = 0, rot = 0 },
		portal = { x = 0, z = 0, y = 0, rot = 0 },
	}
	-- walk the passage in the mouth's frame: straight, then an even bend
	local lx, lz = 0, 0
	local s = 0
	local heading = 0
	while true do
		local wx, wz = toWorld(entrance.x, entrance.z, entrance.rot, lx, lz)
		local r = math.rad(entrance.rot + heading)
		table.insert(t.path, {
			x = wx,
			z = wz,
			y = CaveTunnel.floorAt(t, s),
			s = s,
			dx = math.sin(r),
			dz = math.cos(r),
			heading = heading,
		})
		if s >= len - 1e-6 then
			break
		end
		local ds = math.min(CaveTunnel.STEP, len - s)
		-- heading at the middle of the step
		local mid = s + ds / 2
		local hm = if mid <= straight then 0 else turn * (mid - straight) / math.max(len - straight, 1)
		local hr = math.rad(hm)
		lx += math.sin(hr) * ds
		lz += math.cos(hr) * ds
		s += ds
		heading = if s <= straight then 0 else turn * (s - straight) / math.max(len - straight, 1)
	end
	local last = t.path[#t.path]
	local R = spec.hall or CaveTunnel.HALL
	local hx, hz = last.x + last.dx * R * 0.75, last.z + last.dz * R * 0.75
	local rot = (entrance.rot + turn) % 360
	t.hall = { x = hx, z = hz, y = -t.down, r = R, h = spec.hallH or CaveTunnel.HALL_H, rot = rot }
	t.portal = {
		x = hx + last.dx * R * CaveTunnel.PORTAL_IN,
		z = hz + last.dz * R * CaveTunnel.PORTAL_IN,
		y = -t.down,
		rot = rot,
	}
	return t
end

local BY_ID: { [string]: Tunnel } = {}
local BY_MAP: { [string]: { Tunnel } } = {}
for map, data in Areas.byMap do
	for _, entrance in data.caves do
		local id = `{map}_{entrance.cave}`
		local spec = CaveTunnels[id]
		if spec then
			local t = build(id, spec, map, entrance)
			BY_ID[id] = t
			BY_MAP[map] = BY_MAP[map] or {}
			table.insert(BY_MAP[map], t)
		end
	end
end
for _, list in BY_MAP do
	table.sort(list, function(a: Tunnel, b: Tunnel): boolean
		return a.id < b.id
	end)
end

-- The tunnel behind the cave portal `id` (Data/Portals), nil when its mouth has no passage.
function CaveTunnel.get(id: string): Tunnel?
	return BY_ID[id]
end

-- The tunnel behind the mouth of `cave` on `map`.
function CaveTunnel.ofCave(map: string, cave: string): Tunnel?
	return BY_ID[`{map}_{cave}`]
end

-- Every tunnel of a map, by id.
function CaveTunnel.onMap(map: string): { Tunnel }
	return BY_MAP[map] or {}
end

-- Point of the passage at arc length s (between the path's points).
function CaveTunnel.at(t: Tunnel, s: number): Point
	local path = t.path
	local i = math.clamp(math.floor(s / CaveTunnel.STEP) + 1, 1, #path - 1)
	local a, b = path[i], path[i + 1]
	local k = math.clamp((s - a.s) / math.max(b.s - a.s, 1e-6), 0, 1)
	local dx, dz = a.dx + (b.dx - a.dx) * k, a.dz + (b.dz - a.dz) * k
	local n = math.sqrt(dx * dx + dz * dz)
	return {
		x = a.x + (b.x - a.x) * k,
		z = a.z + (b.z - a.z) * k,
		y = CaveTunnel.floorAt(t, s),
		s = s,
		dx = dx / n,
		dz = dz / n,
		heading = a.heading + (b.heading - a.heading) * k,
	}
end

-- Map point `side` studs across the passage at arc length s (+ to the right of the way in: the mouth's local +x).
function CaveTunnel.beside(t: Tunnel, s: number, side: number): (number, number)
	local p = CaveTunnel.at(t, s)
	-- right of the direction (dx, dz) in the Build convention: local +x = (cos, -sin) of the heading
	return p.x + p.dz * side, p.z - p.dx * side
end

-- Distance from a map point to the passage's axis (and the arc length there), the hall ignored.
function CaveTunnel.distance(t: Tunnel, x: number, z: number): (number, number)
	local best, at = math.huge, 0
	local path = t.path
	for i = 1, #path - 1 do
		local a, b = path[i], path[i + 1]
		local vx, vz = b.x - a.x, b.z - a.z
		local l2 = vx * vx + vz * vz
		local k = if l2 > 0 then math.clamp(((x - a.x) * vx + (z - a.z) * vz) / l2, 0, 1) else 0
		local px, pz = a.x + vx * k, a.z + vz * k
		local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d < best then
			best, at = d, a.s + (b.s - a.s) * k
		end
	end
	return best, at
end

-- Whether a map point lies over the passage or the hall, `pad` studs round them.
function CaveTunnel.covers(t: Tunnel, x: number, z: number, pad: number): boolean
	local hall = t.hall
	if (x - hall.x) ^ 2 + (z - hall.z) ^ 2 <= (hall.r + pad) ^ 2 then
		return true
	end
	return (CaveTunnel.distance(t, x, z)) <= t.w / 2 + pad
end

-- Balls of air of the passage and the hall (y relative to the mouth's floor): along the passage a low row (the
-- floor's width) and a high one (the rounded roof) every 3 studs, in the hall a dome and a wide low ball. Studio
-- 2026-12-08: a ball near the mouth bulged out over the threshold and left a bowl 6 studs deep before every cave, so
-- no ball reaches out of the mouth (its radius at most its distance in; World/Build.tunnel opens the threshold).
function CaveTunnel.air(t: Tunnel): { Ball }
	local out: { Ball } = {}
	local r = t.w / 2 + 1
	local s = 0
	while s <= t.len + 1e-6 do
		local p = CaveTunnel.at(t, s)
		local rr = math.min(r, s)
		if rr >= 2 then
			table.insert(out, { x = p.x, y = p.y + 3, z = p.z, r = rr })
			local high = p.y + t.h - r
			if high > p.y + 4 then
				table.insert(out, { x = p.x, y = high, z = p.z, r = rr })
			end
		end
		s += 3
	end
	local hall = t.hall
	table.insert(out, { x = hall.x, y = hall.y + hall.h - hall.r, z = hall.z, r = hall.r })
	table.insert(out, { x = hall.x, y = hall.y + 4, z = hall.z, r = hall.r * 0.92 })
	return out
end

-- Balls of the lining (World/Build.tunnel fills them with the wall's material before carving the air): the roof
-- where the cliff is lower than the passage, and one material inside. From SHELL_FROM studs into the passage.
function CaveTunnel.shell(t: Tunnel): { Ball }
	local out: { Ball } = {}
	for _, b in CaveTunnel.air(t) do
		local hall = (b.x - t.hall.x) ^ 2 + (b.z - t.hall.z) ^ 2 < 1
		local _, s = CaveTunnel.distance(t, b.x, b.z)
		if hall then
			table.insert(out, { x = b.x, y = b.y, z = b.z, r = b.r + CaveTunnel.HALL_SHELL })
		elseif s >= CaveTunnel.SHELL_FROM then
			table.insert(out, { x = b.x, y = b.y, z = b.z, r = b.r + CaveTunnel.SHELL })
		end
	end
	return out
end

-- The floor (relative to the mouth's floor) at a map point of the passage or the hall, nil elsewhere and before the
-- mouth: World/Build.tunnel writes it into the terrain cell by cell. Under built steps it is the ramp's line.
function CaveTunnel.floorOf(t: Tunnel, x: number, z: number): number?
	local hall = t.hall
	local pad = CaveTunnel.FLOOR_PAD
	if (x - hall.x) ^ 2 + (z - hall.z) ^ 2 <= (hall.r + pad) ^ 2 then
		return hall.y
	end
	local m = t.mouth
	local r = math.rad(m.rot)
	-- local z in the mouth's frame (the inverse of toWorld)
	if math.sin(r) * (x - m.x) + math.cos(r) * (z - m.z) < 0 then
		return nil
	end
	local d, s = CaveTunnel.distance(t, x, z)
	if d > t.w / 2 + pad then
		return nil
	end
	return CaveTunnel.floorAt(t, s)
end

-- The map box { x0, z0, x1, z1 } of the passage and the hall, wide enough for every point floorOf answers.
function CaveTunnel.bounds(t: Tunnel): { number }
	local pad = CaveTunnel.FLOOR_PAD
	local hall = t.hall
	local x0, z0 = hall.x - hall.r - pad, hall.z - hall.r - pad
	local x1, z1 = hall.x + hall.r + pad, hall.z + hall.r + pad
	local side = t.w / 2 + pad
	for _, p in t.path do
		x0, z0 = math.min(x0, p.x - side), math.min(z0, p.z - side)
		x1, z1 = math.max(x1, p.x + side), math.max(z1, p.z + side)
	end
	return { x0, z0, x1, z1 }
end

-- Steps of a built way down (`stairs`): { s, y } of each step's front edge and its top, `rise` studs apart.
function CaveTunnel.steps(t: Tunnel, rise: number?): { { number } }
	local out: { { number } } = {}
	if not t.stairs or t.down <= 0 then
		return out
	end
	local step = rise or 1.1
	local n = math.max(1, math.floor(t.down / step + 0.5))
	local a, b = t.ramp[1], t.ramp[2]
	for i = 1, n do
		-- the step whose top is i rises under the mouth, its front edge where the ramp reaches that height
		local y = -t.down * i / n
		local lo, hi = a, b
		for _ = 1, 30 do
			local mid = (lo + hi) / 2
			if CaveTunnel.floorAt(t, mid) > y then
				lo = mid
			else
				hi = mid
			end
		end
		table.insert(out, { (lo + hi) / 2, y })
	end
	return out
end

-- What one walks on at arc length s (relative to the mouth's floor): the top of the built step there, or the floor.
function CaveTunnel.walkAt(t: Tunnel, s: number): number
	local steps = CaveTunnel.steps(t)
	if #steps == 0 or s < steps[1][1] then
		return CaveTunnel.floorAt(t, s)
	end
	local y = steps[1][2]
	for _, st in steps do
		if st[1] <= s then
			y = st[2]
		end
	end
	return y
end

return CaveTunnel
