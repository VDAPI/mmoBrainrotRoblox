--!strict
-- Owner 2026-12-17 ("budynki na mapie oznaczone, ważniejsze, typu ratusz, sukiennice"): the city's important buildings
-- marked on the world map (M) and the minimap, a symbol with the building's name. `id` = a special building of the city
-- plan (Data/Town city.specials); `major` = its name shows at every zoom of the map and it is drawn on the minimap,
-- the others name themselves with the map's Labels switch and on hover. Logic/CityLandmarks joins them with the plan.
-- A new important building (e.g. a class's place) = one line here and its name in both languages.

-- `art` = the picture of its symbol (Logic/UiArt key): what the player finds there (its service or its class's emblem).
export type Landmark = { id: string, nameKey: string, art: string?, major: boolean? }

local MapLandmarks: { Landmark } = {
	{ id = "ratusz", nameKey = "map.building.ratusz", art = "mapa/service_deposit", major = true },
	{ id = "hala", nameKey = "map.building.hala", art = "mapa/service_vendors", major = true },
	{ id = "swiatynia", nameKey = "map.building.swiatynia", art = "klasy/class_cleric", major = true },
	{ id = "donzon", nameKey = "map.building.donzon", art = "klasy/class_warrior", major = true },
	{ id = "arena", nameKey = "map.building.arena", art = "hudicons/arena", major = true },
	{ id = "gildia", nameKey = "map.building.gildia", art = "mapa/service_guild", major = true },
	{ id = "karczma", nameKey = "map.building.karczma", art = "hudicons/feast", major = true },
	{ id = "kuznia", nameKey = "map.building.kuznia", art = "mapa/service_blacksmith" },
	{ id = "wieza", nameKey = "map.building.wieza", art = "klasy/class_mage" },
	{ id = "apteka", nameKey = "map.building.apteka", art = "mapa/service_alchemy" },
	{ id = "loza", nameKey = "map.building.loza", art = "klasy/class_hunter" },
	{ id = "stajnia", nameKey = "map.building.stajnia", art = "mapa/service_mounts" },
	{ id = "mlyn", nameKey = "map.building.mlyn", art = "mapa/map_herb" },
	{ id = "spichlerz", nameKey = "map.building.spichlerz", art = "hudicons/parcel" },
}

return MapLandmarks
