--!strict
-- Mailboxes (audyt-spolecznosc 2026-12-15, P3; owner: "nothing should take a trip to the capital"): service points
-- of the mail besides the Auctioneer (Data/Npcs service "mail"). A mailbox stands on every way into a map (the landing
-- of each portal arch and city gate: the passes and the gates) and in the places where people live (next to an NPC of
-- a settlement). Collecting parcels and sending gold or items works at any of them (MailService, MarketController).
--
-- The world is being rebuilt into one continuous land: the points are data only, anchored to what already moves
-- with it (the portals' landings, NPCs), so a new layout moves the mailboxes too; a spot of its own is a `{ map, x, z }`
-- entry in EXTRA. Nothing here shapes the terrain (MailService only stands a small model on the ground).

local Maps = require("./Maps")
local Npcs = require("./Npcs")
local Portals = require("./Portals")

export type Mailbox = {
	id: string,
	map: string,
	x: number, -- map-relative
	z: number,
	kind: "pass" | "settlement" | "npc", -- "npc": the Auctioneer's own (not built, the NPC is the mailbox)
}

-- Settlements: next to one of their people, `dx` / `dz` studs aside (the NPC spots are open ground).
local BY_NPC: { { npc: string, dx: number, dz: number } } = {
	{ npc = "captain", dx = 6, dz = 4 }, -- the capital's square by the spawn
	{ npc = "farmer_bartosz", dx = 6, dz = 4 }, -- Meadows: the farmstead
	{ npc = "merchant_lucjan", dx = 6, dz = 4 }, -- Meadows: the merchant road
	{ npc = "exorcist_kalina", dx = 6, dz = 4 }, -- Duskwood: the heart of the forest
	{ npc = "ferryman_oldrzych", dx = 6, dz = 4 }, -- Duskwood: the stilt village
	{ npc = "wagoner_bogna", dx = 6, dz = 4 }, -- Ashen: the caravan road
	{ npc = "waterkeeper_orren", dx = 6, dz = 4 }, -- Ashen: the oasis
	{ npc = "skald_ragnvald", dx = 6, dz = 4 }, -- Frostpeak: the giants' pass road
	{ npc = "icefisher_torvi", dx = 6, dz = 4 }, -- Frostpeak: the frozen lake
}

-- Spots of their own (map-relative); empty until the new world places some by hand.
local EXTRA: { { id: string, map: string, x: number, z: number } } = {}

-- Passes and gates: this far aside from the landing (the landing itself stays free for arrivals).
local PASS_ASIDE = 9
-- Two points of one map closer than this are one mailbox (the first kept).
local MERGE = 60

local list: { Mailbox } = {}
local byMap: { [string]: { Mailbox } } = {}

local function add(box: Mailbox)
	local same: { Mailbox } = byMap[box.map] or {}
	for _, other in same do
		if math.abs(other.x - box.x) < MERGE and math.abs(other.z - box.z) < MERGE then
			return
		end
	end
	table.insert(list, box)
	local onMap = byMap[box.map]
	if not onMap then
		onMap = {}
		byMap[box.map] = onMap
	end
	table.insert(onMap, box)
end

-- The Auctioneer (and any NPC with the mail service) first: a mailbox already, nothing else is built beside it.
for _, def in Npcs.list do
	if table.find(def.services, "mail" :: any) then
		add({ id = def.id, map = def.map, x = def.position.x, z = def.position.z, kind = "npc" })
	end
end
for _, spot in BY_NPC do
	local def = Npcs.get(spot.npc)
	if def then
		add({
			id = `npc_{spot.npc}`,
			map = def.map,
			x = def.position.x + spot.dx,
			z = def.position.z + spot.dz,
			kind = "settlement",
		})
	end
end
-- Every way into a map: the landing of a portal arch or a city gate (the target's spawn when it has no landing).
for _, portal in Portals.list do
	if portal.kind == "portal" or portal.kind == "gate" then
		local target = Maps.get(portal.target)
		local at = portal.arrive or (if target then { x = target.spawn.x, z = target.spawn.z } else nil)
		if at then
			add({ id = `pass_{portal.id}`, map = portal.target, x = at.x + PASS_ASIDE, z = at.z, kind = "pass" })
		end
	end
end
for _, spot in EXTRA do
	add({ id = spot.id, map = spot.map, x = spot.x, z = spot.z, kind = "settlement" })
end

local Mailboxes = {}

Mailboxes.list = list

function Mailboxes.onMap(mapId: string): { Mailbox }
	return byMap[mapId] or {}
end

-- The mailboxes MailService builds (not the NPCs').
function Mailboxes.built(): { Mailbox }
	local out = {}
	for _, box in list do
		if box.kind ~= "npc" then
			table.insert(out, box)
		end
	end
	return out
end

-- The nearest mailbox to a map-relative point on `mapId`, with its distance; nil when the map has none.
function Mailboxes.nearest(mapId: string, x: number, z: number): (Mailbox?, number)
	local best: Mailbox?, bestD = nil, math.huge
	for _, box in Mailboxes.onMap(mapId) do
		local d = math.sqrt((box.x - x) ^ 2 + (box.z - z) ^ 2)
		if d < bestD then
			best, bestD = box, d
		end
	end
	return best, bestD
end

return table.freeze(Mailboxes)
