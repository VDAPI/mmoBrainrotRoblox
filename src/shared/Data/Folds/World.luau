--!strict
-- Fold defaults of the world and social windows (Data/Folds, Logic/SectionFold): section id -> open by default,
-- true / false or { pc = ..., phone = ... }. Owner 2026-11-10 ("bardzo dużo napisów, niektóre rzeczy zasłaniają inne,
-- nic się nie zwija"), UI plan package E: what a phone needs room for folds there, what is history folds everywhere.
local folds: { [string]: boolean | { pc: boolean, phone: boolean } } = {
	-- the rankings' podium of the first three (RankingsWindow): a phone keeps its rows
	rankPodium = { pc = true, phone = false },
	-- powroty/rankingi 2026-12-15: the winners of the week before (on top of the week's list) and of the last weeks
	-- (the Fame tab), folded: one summary line
	rankLastWeek = false,
	rankWeeks = false,
	-- the hunting contracts' block over the board's tabs (QuestBoard)
	boardHunt = { pc = true, phone = false },
	-- the quest journal (QuestJournal, Q-dziennik): the quests to take on this map under "Teraz", the side quests and
	-- the hunting contracts to take. Owner 2026-12-27: what can be taken now stands open, what comes later (a higher
	-- level, an earlier quest first) is folded everywhere, the conversation with an NPC too (npcLater)
	journalNearby = true,
	journalSideOffers = true,
	journalHuntOffers = true,
	journalSideLater = false,
	journalBossLater = false,
	journalHuntLater = false,
	npcLater = false,
	-- the world map (WorldMap): the band legend over the map (folded, it is one "Legenda" line) and an NPC card's
	-- shop list
	mapShop = false,
	-- owner 2026-12-09 ("filtry i legenda niech domyślnie będą zwinięte"): the map's legend and its filter panel
	-- (WorldMap/Panels; filters foldable since owner 2026-12-07) start folded on every device. New ids (they were
	-- mapLegend and mapFilters, open on PC): a choice saved under the old ids, often a reopened panel kept as open,
	-- no longer counts.
	mapLegendPanel = false,
	mapFilterPanel = false,
	-- the guild window (GuildWindow): the guild's chronicle, the banner pickers and the ranks' rights table
	guildLog = false,
	guildBanner = false,
	guildRights = false,
	-- UI package C's adoption: how guild EXP is earned (GuildWindow/Goals) and the Blood Moon's rules and rewards
	-- (BloodMoonWindow), titled parts that were folded for the session only (Components/Details)
	guildSources = false,
	-- audit R01 P3 (2026-12-15): the guild road under the guild skills and feasts (GuildWindow/Road), folded on a phone
	guildRoad = { pc = true, phone = false },
	bloodMoonRules = false,
	-- powroty/bestiariusz 2026-12-15: the statistics book's duels and players by class (a summary in the heading)
	statsPvp = false,
	statsClasses = false,
}

-- powroty/bestiariusz: the bestiary's maps (best_<region>_<open | cave | dungeon>, Logic/Bestiary.places), open
for _, region in { "meadows", "duskwood", "ashen", "frostpeak" } do
	for _, place in { "open", "cave", "dungeon" } do
		folds[`best_{region}_{place}`] = true
	end
end

return table.freeze(folds)
