--!strict
-- Personal gathering nodes (owner 2026-12-15, audit R01 zbieranie P1). Every player gathers every ore vein and herb
-- once per its respawn; the others still see it whole. The server keeps "gathered until" per player and spot and
-- mirrors it into the state branch `gatherSpent` ({ [spot] = server time }); the client dims the node, shows its
-- timer and greys it on the minimap. A spot is the node's map, kind and rounded place, the same on the server
-- (GatherService), on the node model (attribute Spot) and in the minimap sketch (WorldBuilder rounds the icons the
-- same way). Pure (Lune).

local GatherSpot = {}

-- How a node piece looks while spent for this player (Data/GatherLooks.spent): "ore" = the vein mined out (rock
-- coloured), "rock" = darker, "hide" = gone (the cut plant's stem, flower and buds), "wilt" = withered (leaves).
export type Spent = "ore" | "rock" | "hide" | "wilt"

local ROLES: { [string]: Spent } = {
	-- ore pieces (Logic/GatherLayout names and Logic/GatherMesh roles)
	ore = "ore",
	vein = "ore",
	glint = "ore",
	streak = "ore",
	rock = "rock",
	cap = "rock",
	stone = "rock",
	side = "rock",
	-- herb pieces
	stem = "hide",
	petal = "hide",
	centre = "hide",
	bud = "hide",
	leaf = "wilt",
	ground = "wilt",
}

local function round(n: number): number
	return math.floor(n + 0.5)
end

-- The spot of a node of `kind` at map-relative (x, z) on `mapId`.
function GatherSpot.key(mapId: string, kind: string, x: number, z: number): string
	return `{mapId}:{kind}:{round(x)}:{round(z)}`
end

export type Place = { map: string, x: number, z: number }

-- The places of a kind's nodes as one string ("map,x,z;…": an attribute of World.GatherNodes, the nodes themselves
-- stream in only near the player) and back.
function GatherSpot.encode(places: { Place }): string
	local out = {}
	for _, p in places do
		table.insert(out, `{p.map},{round(p.x)},{round(p.z)}`)
	end
	return table.concat(out, ";")
end

function GatherSpot.decode(text: string): { Place }
	local out: { Place } = {}
	for map, x, z in string.gmatch(text, "([%w_]+),(%-?%d+),(%-?%d+)") do
		table.insert(out, { map = map :: string, x = tonumber(x) :: number, z = tonumber(z) :: number })
	end
	return out
end

-- The role of a node piece by its name (`Rock`, `Ore`, `vein_2`, `petal_1.003`, …), lower case without the number.
function GatherSpot.role(name: string): string
	local base = string.gsub(name, "%.%d+$", "")
	local cut = string.find(base, "_", 1, true)
	return string.lower(if cut then string.sub(base, 1, cut - 1) else base)
end

-- How the piece named `name` looks while the node is spent (nil: unchanged).
function GatherSpot.spentLook(name: string): Spent?
	return ROLES[GatherSpot.role(name)]
end

-- Whole seconds left until `untilTime` (0 once over).
function GatherSpot.left(untilTime: number, now: number): number
	return math.max(0, math.ceil(untilTime - now))
end

-- "m:ss" of a number of seconds (0:42, 1:05).
function GatherSpot.clock(seconds: number): string
	local s = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", s // 60, s % 60)
end

-- Removes the spots whose time is over from `spent` (spot -> until); returns the removed spots.
function GatherSpot.prune(spent: { [string]: number }, now: number): { string }
	local gone = {}
	for spot, untilTime in spent do
		if untilTime <= now then
			table.insert(gone, spot)
		end
	end
	for _, spot in gone do
		spent[spot] = nil
	end
	table.sort(gone)
	return gone
end

return GatherSpot
