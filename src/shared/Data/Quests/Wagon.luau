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
local Types = require("./Types")

type SideQuest = Types.SideQuest
type Objective = Types.Objective

-- EXP: this share of expToNext(level) (a Meadows side quest pays 0.25, an arc's end 0.45: the wagon is the small one).
local EXP_SHARE = 0.12
-- Gold: this share of the base main-quest gold 60 + 45 x level (a Meadows side quest pays 0.5 of it).
local GOLD_SHARE = 0.25

local function kill(n: number, area: string): Objective
	return { type = "kill", n = n, area = area }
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
			exp = math.floor(Exp.expToNext(level) * EXP_SHARE),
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
-- The Mill Village (from the city stable through Brama Młyńska down the Mill Road): no monster lives in Mill Vale yet
-- (Data/Lands/millvale `areas`), so the nearest hunting ground on the wagon's road: the Rabbit Fields before the city's
-- Merchants' Gate, where the flour goes on to the merchant post. (Once Mill Vale has its own ground: move it there.)
wagon("wagon_mill", "mill_village", 4, { kill(10, "meadows_rabbitfields") }, "meadows_rabbitfields")
-- Duskwood (from the city through Wilczy Wąwóz into the south canyon and west to the Dusk Gate): Bear Hollow on the way
-- down from the canyon, then the Werewolf Thicket round the settlement.
wagon(
	"wagon_duskwood",
	"duskwood_settlement",
	21,
	{ kill(6, "duskwood_bearhollow"), kill(6, "duskwood_werethicket") },
	"duskwood_werethicket"
)
-- Ashen (from the forest settlement east to Spalony Bród): the Blood Cliffs on Duskwood's side of the ford, then the
-- Ash Flats round the oasis.
wagon("wagon_ashen", "ashen_oasis", 46, { kill(5, "duskwood_bloodcliffs"), kill(7, "ashen_flats") }, "ashen_flats")
-- Frostpeak (from the oasis up Popielne Schody into the valley): the Frost Valley round the trappers' camp.
wagon("wagon_frostpeak", "frostpeak_camp", 71, { kill(12, "frostpeak_valley") }, "frostpeak_valley")
-- Wybrzeże Mgieł (from the city through Brama Młyńska, Mill Vale and Nadmorski Trakt down to Port Mgieł): Krucze Pole
-- where the trakt begins (level 8: the band 1-19's side budget keeps a wagon quest under ~level 9, tests/outposts.spec).
wagon("wagon_coast", "coast_port", 8, { kill(10, "meadows_crowfield") }, "meadows_crowfield")

return table.freeze({
	list = list,
	byId = byId,
	EXP_SHARE = EXP_SHARE,
	GOLD_SHARE = GOLD_SHARE,
})
