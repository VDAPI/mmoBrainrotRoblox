--!strict
-- Spawner definition (DESIGN §15.1). Since S19 every spawner is a monster group generated from the named
-- areas (Logic/AreaSpawns): 1–4 members that wander, fight and respawn together.

export type Spawner = {
	id: string,
	monster: string, -- Data/Monsters id of the first member (the group's main kind)
	members: { string }?, -- kind of every member (length = count); nil = `monster` for all
	choices: { string }?, -- Elite II: the kind is picked from this list on every respawn
	variant: "normal" | "elite" | "elite2",
	level: { min: number, max: number },
	position: { x: number, y: number, z: number }, -- relative to the map offset
	radius: number,
	count: number,
	respawn: { min: number, max: number }, -- seconds (the whole group after its last member died)
	areaId: string?,
	-- S134i: the Elite II hideout (Data/Areas lairs) of the spawner: its Elite II comes back without the map's
	-- announcement, the Blood Moon, the Cloak of Luring and Auto Hunt leave its groups alone
	lair: string?,
	-- Open world (Logic/GroundSpawns, Data/MeadowsGrounds; none when it is off): the hunting ground's own group.
	role: string?, -- "camp" | "pack" | "ambush" | "roam"; set = the ground owns the count (no extra copies)
	sizes: { [number]: number }?, -- size weights of every spawn (in place of the area profile's)
	kind: string?, -- every member is this kind (a camp, a pack, an ambush)
	route: { { number } }?, -- a pack's closed loop, map-relative { x, z } waypoints (MonsterService walks it)
	post: boolean?, -- waits where it stands, no wandering (a camp's seat, an ambush; Logic/SpawnPlaces rolls the place)
	side: number?, -- an ambush group: which side of its road it waits on (1 | -1)
	partner: string?, -- the ambush group across the road: a fight with one pulls the other
	-- 2026-12-24 (Logic/SpawnerPlan): a pack of a camp's crowd that has no seat of its own: it comes back round this
	-- point (map-relative x, z), beside the camp's other packs
	near: { number }?,
	-- open world prototype (Logic/FrostPacks, Data/Packs): a pack that walks its loop of rest points (map-relative
	-- { x, z }) and rolls `herd.size` members of `herd.kinds` on every spawn; nil = an ordinary group
	herdRoute: { { number } }?,
	herd: {
		kinds: { string },
		size: { number },
		speed: number,
		pause: { number },
		spacing: number,
	}?,
	-- S5 tunnel ways (Logic/TunnelWay.spawners): the group waits under the rock; MonsterService stands its members on
	-- the floor by a short ray down (the map's height function is the mountain over the tunnel)
	-- 2026-12-23: also a group on the upper floor of a prepared place (Logic/SpawnerPlan, camp.upper): the height
	-- function is the ground under it
	under: boolean?,
	tunnel: string?, -- the tunnel way's id (Data/WorldWays)
	-- 2026-12-25 party hunting grounds (Areas.Party): the group's courtyard (0 = the ground's Elite) and the kind of its
	-- members that heals the others. `lair` holds the area's id: a fixed group everything that spares hideouts spares
	court: number?,
	healer: string?,
}

return nil
