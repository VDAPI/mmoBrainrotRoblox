--!strict
-- Owner 2026-12-17 ("budynki na mapie oznaczone, ważniejsze, typu ratusz, sukiennice"): the city's important buildings
-- marked on the world map (M) and the minimap, a symbol with the building's name. `id` = a special building of the city
-- plan (Data/Town city.specials); `major` = its name shows at every zoom of the map and it is drawn on the minimap,
-- the others name themselves with the map's Labels switch and on hover. Logic/CityLandmarks joins them with the plan.
-- A new important building (e.g. a class's place) = one line here and its name in both languages.

export type Landmark = { id: string, nameKey: string, major: boolean? }

local MapLandmarks: { Landmark } = {
	{ id = "ratusz", nameKey = "map.building.ratusz", major = true },
	{ id = "hala", nameKey = "map.building.hala", major = true },
	{ id = "swiatynia", nameKey = "map.building.swiatynia", major = true },
	{ id = "donzon", nameKey = "map.building.donzon", major = true },
	{ id = "arena", nameKey = "map.building.arena", major = true },
	{ id = "gildia", nameKey = "map.building.gildia", major = true },
	{ id = "karczma", nameKey = "map.building.karczma", major = true },
	{ id = "kuznia", nameKey = "map.building.kuznia" },
	{ id = "wieza", nameKey = "map.building.wieza" },
	{ id = "apteka", nameKey = "map.building.apteka" },
	{ id = "loza", nameKey = "map.building.loza" },
	{ id = "stajnia", nameKey = "map.building.stajnia" },
	{ id = "mlyn", nameKey = "map.building.mlyn" },
	{ id = "spichlerz", nameKey = "map.building.spichlerz" },
}

return MapLandmarks
