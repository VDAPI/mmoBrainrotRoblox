--!strict
-- Open world S2 (owner 2026-12-15, docs/zespol/swiat/PLAN.md §2): "Oczyść szlak wozu", the simple quest of every
-- outpost's wagoner (Data/Outposts). The first talk offers it; it asks for monsters killed on the hunting grounds of the
-- road from the previous outpost (`kill` with an `area`: any monster of that area's groups counts) and is handed in at
-- the same wagoner. Handing it in opens the outpost's wagon for the character (Logic/Wagon.unlocked: the quest is done)
-- and pays a little EXP and gold. Texts: quest.<id>.title, .p1..p2, .progress, .done, .goal; the arc quest.arc.wagon.
--
-- Data/Quests adds these to `npcList` / `npcQuest` (the one world, owner 2026-12-17). Their EXP is a small
-- fixed share of the quest level's expToNext (EXP_SHARE, like the S96 stable arc's explicit share), outside the band
-- split of Data/Quests/Side, so they never move another quest's reward; tests/outposts.spec keeps all of them
-- under 5% of their bands' side budget (open question, PLAN: whether they join Side's budget now the world is live).

local Areas = require("../Areas")
local Exp = require("../../Logic/Exp")
local Outposts = require("../Outposts")
local QuestBudget = require("../../Logic/QuestBudget")
local QuestBudgetData = require("../QuestBudget")
local Types = require("./Types")

type SideQuest = Types.SideQuest
type Objective = Types.Objective

-- EXP: this share of expToNext(level) (a Meadows side quest pays 0.25, an arc's end 0.45: the wagon is the small one).
local EXP_SHARE = 0.12
-- ... and never as much as this share of its band's side budget (2026-12-25: at the top of a band, levels 9-19 and 50-69,
-- the share above would pass it; tests/outposts.spec).
local BAND_SHARE = 0.05
-- Gold: this share of the base main-quest gold 60 + 45 x level (a Meadows side quest pays 0.5 of it).
local GOLD_SHARE = 0.25

local function kill(n: number, area: string): Objective
	return { type = "kill", n = n, area = area }
end

local function rewardExp(level: number): number
	local budget = QuestBudget.bandExp(level) * QuestBudgetData.TARGET.side
	return math.min(math.floor(Exp.expToNext(level) * EXP_SHARE), math.ceil(budget * BAND_SHARE) - 1)
end

local list: { SideQuest } = {}
local byId: { [string]: SideQuest } = {}

local function wagon(id: string, outpostId: string, level: number, objectives: { Objective }, area: string)
	local outpost = assert(Outposts.byId[outpostId], `outpost {outpostId}`)
	local quest: SideQuest = {
		id = id,
		level = level,
		giver = outpost.npc,
		turnIn = outpost.npc,
		arc = "wagon",
		pages = 2,
		objectives = objectives,
		reward = {
			exp = rewardExp(level),
			gold = math.floor((60 + 45 * level) * GOLD_SHARE),
		},
		where = { map = select(2, Areas.areaById(area)) or outpost.map, area = area }, -- the area's map
		category = "side",
	}
	assert(outpost.quest == id, `{outpostId} opens with {id}`)
	table.insert(list, quest)
	byId[id] = quest
end

-- Meadows (from the city stable through the east gate and the west canyon): the Rabbit Fields at the canyon's mouth.
wagon("wagon_meadows", "meadows_post", 3, { kill(8, "meadows_rabbitfields") }, "meadows_rabbitfields")
-- The Fisher's Haven (from the merchant post along the merchant road and south to Toad Pond): the pond's own grounds, where
-- the haven's road comes down to the water.
wagon("wagon_haven", "fisher_haven", 6, { kill(10, "meadows_toadmire") }, "meadows_toadmire")
-- The Mill Village (from the city stable through Brama Młyńska down the Mill Road): the Wolf Hills west of the village
-- (2026-12-25: the ground moved to Mill Vale, Data/Lands/millvale; before it the Rabbit Fields stood in for it).
wagon("wagon_mill", "mill_village", 4, { kill(10, "meadows_wolfhills") }, "meadows_wolfhills")
-- The hamlet over Zbójecki Kanion (from the merchant post down Handlowy Trakt): the canyon its road crosses.
wagon("wagon_canyon", "canyon_hamlet", 11, { kill(10, "meadows_banditroad") }, "meadows_banditroad")
-- Duskwood (from the city through Wilczy Wąwóz into the south canyon and west to the Dusk Gate): the Werewolf Thicket
-- round the settlement (2026-12-25: Bear Hollow moved west to Stary Bór, off this road).
wagon("wagon_duskwood", "duskwood_settlement", 21, { kill(12, "duskwood_werethicket") }, "duskwood_werethicket")
-- The woodcutters' hamlet (from the forest settlement west into Stary Bór): Niedźwiedzi Jar, whose gorge begins south of it.
wagon("wagon_lumber", "lumber_hamlet", 24, { kill(12, "duskwood_bearhollow") }, "duskwood_bearhollow")
-- Ashen (from the forest settlement east to Spalony Bród): the Ash Flats round the oasis (2026-12-25: the Blood Cliffs
-- moved west to Stary Bór, off this road, and no other ground of the Duskwood reaches the quest's level).
wagon("wagon_ashen", "ashen_oasis", 46, { kill(12, "ashen_flats") }, "ashen_flats")
-- The caravanserai (from the oasis round the Forge Mountain into Kraina Żaru): Szlak Popiołu, the caravans' canyon north of it.
wagon("wagon_ember", "ember_caravanserai", 62, { kill(12, "ashen_ashroad") }, "ashen_ashroad")
-- Frostpeak (from the oasis up Popielne Schody into the valley): the Frost Valley round the trappers' camp.
wagon("wagon_frostpeak", "frostpeak_camp", 71, { kill(12, "frostpeak_valley") }, "frostpeak_valley")
-- The hunters' camp (from the trappers' camp west into Szronowa Dzicz): Zbocza Yeti, the slopes north of its road.
wagon("wagon_hunters", "hunters_camp", 72, { kill(12, "frostpeak_slopes") }, "frostpeak_slopes")
-- Wybrzeże Mgieł (from the city through Brama Młyńska, Mill Vale and Nadmorski Trakt down to Port Mgieł): Krucze Pole
-- where the trakt begins (level 8: the band 1-19's side budget keeps a wagon quest under ~level 9, tests/outposts.spec).
wagon("wagon_coast", "coast_port", 8, { kill(10, "meadows_crowfield") }, "meadows_crowfield")

return table.freeze({
	list = list,
	byId = byId,
	EXP_SHARE = EXP_SHARE,
	BAND_SHARE = BAND_SHARE,
	GOLD_SHARE = GOLD_SHARE,
})
