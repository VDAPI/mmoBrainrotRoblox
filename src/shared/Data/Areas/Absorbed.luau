--!strict
-- 2026-12-25 (docs/zespol/swiat/UKLAD-POTWOROW.md): hunting grounds taken in by a larger neighbour. An absorbed id is no
-- area any more, but it stays valid everywhere a player's save, a taken contract, a quest, a map stone or an admin
-- command may still hold it: `idOf` gives the id of the ground it belongs to now (any other id unchanged), and
-- Data/Areas.areaById, Logic/QuestLogic, Logic/StonePlaces and /tparea read ids through it. The place itself stays as a
-- seat of the larger ground (map-relative circle): its own mood (Data/Ambience keeps the old id's), its monster camp
-- (Data/WorldModels camp of the ground, the second of its Logic/WorldModels.camps).

export type Seat = { ground: string, map: string, x: number, z: number, r: number }

local seats: { [string]: Seat } = {
	-- the Misty Crossroads: the bowl round the totem and the cult's yard
	duskwood_crossroads = { ground = "duskwood_cultvillage", map = "duskwood", x = 340, z = -80, r = 170 },
	-- the Dead Oasis: the dry lake with the last pond and the caravans' rest
	ashen_oasis = { ground = "ashen_flats", map = "ashen", x = -530, z = 612, r = 215 },
	-- the Burnt Ruins: the town's knoll inside its walls and the drifts east of it
	ashen_burntruins = { ground = "ashen_golemfields", map = "ashen", x = 40, z = 612, r = 235 },
	-- the Mammoth Tundra: the graveyard's hollow and the plateau east of it
	frostpeak_tundra = { ground = "frostpeak_pass", map = "frostpeak", x = 190, z = -540, r = 225 },
	-- the Ruins of the Dragon Temple: the terraces up to the great glacier
	frostpeak_temple = { ground = "frostpeak_icewatch", map = "frostpeak", x = 640, z = -80, r = 190 },
}

local Absorbed = {}

Absorbed.seats = table.freeze(seats)

-- The id of the ground `id` stands for today.
function Absorbed.idOf(id: string): string
	local seat = seats[id]
	return if seat then seat.ground else id
end

-- The absorbed place a map-relative point lies in (its old id), nil outside every one.
function Absorbed.at(mapId: string, x: number, z: number): string?
	for id, seat in seats do
		if seat.map == mapId and (x - seat.x) ^ 2 + (z - seat.z) ^ 2 <= seat.r * seat.r then
			return id
		end
	end
	return nil
end

return table.freeze(Absorbed)
