--!strict
-- The world models prepared before the owner's rating (docs/zespol/swiat/PLAN.md "Przygotowane"), by placement id: one
-- commit each, so any of them can be dropped alone (tests/worldmodels.spec counts them from here).
--   home: the camp groups standing in its plaza (default 1); replaces: false when it stands for no generated camp;
--   rim: its back stands in the first rise of the map's rim;
--   way: the map point its way in starts from, where its ground has no road (default: the nearest road);
--   flat: the reach of the level ground under it, its outer banks past that stand in the slopes round it
export type Prepared = { home: number?, replaces: boolean?, rim: boolean?, flat: number?, way: { number }? }

local PREPARED: { [string]: Prepared } = {}

-- prepared: klify-nietoperzy
PREPARED.bat_cliffs = { replaces = false, rim = true } -- no generated camp stood there
-- (end klify-nietoperzy)

-- prepared: gawra-czarnych
PREPARED.bear_hollow = { rim = true, flat = 60, way = { -626, 664 } } -- from the lost camp on the gorge floor
-- (end gawra-czarnych)

-- prepared: zgnily-gaj
PREPARED.rotting_grove = { replaces = false, flat = 62 } -- no generated camp stood there
-- (end zgnily-gaj)

-- prepared: gniazda-skorpionow
PREPARED.scorpion_nests = { home = 2, replaces = false } -- the dunes' five packs over four homes
-- (end gniazda-skorpionow)

-- prepared: leze-bazyliszka
PREPARED.basilisk_lair = {}
-- (end leze-bazyliszka)

-- prepared: rowniny-salamander
PREPARED.salamander_springs = { home = 2, replaces = false } -- no named build stood there
-- (end rowniny-salamander)

return PREPARED
