--!strict
-- Voyages from Port Mgieł (Wybrzeże Mgieł, docs/zespol/swiat/PLAN.md §2 v3 "Miejsce na rozwój"): the captain's
-- (Data/Npcs captain_maren, service "voyage") sailings to the islands over the sea. None is open yet: the dialog lists
-- them as disabled buttons with "Wkrótce" (UI/Screens/NpcDialog). A future land over the sea opens one by setting
-- `open` and giving it a destination (then a voyage service on the server, like the wagons' WagonService).
-- Texts: voyage.<id>.name; voyage.soon (the disabled buttons' reason).

export type Voyage = {
	id: string,
	nameKey: string,
	open: boolean,
}

local LIST: { Voyage } = {
	{ id = "mist_isle", nameKey = "voyage.mist_isle.name", open = false },
	{ id = "coral_reach", nameKey = "voyage.coral_reach.name", open = false },
	{ id = "drowned_isles", nameKey = "voyage.drowned_isles.name", open = false },
}

local byId: { [string]: Voyage } = {}
for _, v in LIST do
	byId[v.id] = v
end

return table.freeze({
	list = LIST,
	get = function(id: string): Voyage?
		return byId[id]
	end,
	SOON_KEY = "voyage.soon",
})
