--!strict
-- Quest shapes (DESIGN §20). Objective types:
--   talk     talk to `npc`
--   kill     kill `n` of `monster` (any kind when nil), `variant` ("normal" / "elite" = elite or Elite II /
--            S98: "elite2" = Elite II only), `region` (1–4, any kind of that region when `monster` is nil),
--            `lvMin` (S159: only monsters of this level or higher; the daily and weekly hunts in the level range)
--   collect  quest items dropped by `monster` with `chance` while the quest is active (virtual, `item` key)
--   gather   gather `n` from nodes of `node` (kind id) or `category` ("ore" / "herb")
--   fish     catch `n` fish
--   reach    enter `map` (and come within `radius` of x/z when given)
--   boss     defeat `boss`
--   upgrade  upgrade any item to +`up` or higher
--   equip    equip an item of rarity >= `rarity` (any when nil)
--   level    reach character level `level`
--   loot / stats / learn / potion   tutorial actions (pick up loot, spend a stat point, put a skill on the bar
--            (SkillService: SetHotbar, PutOnBar, auto-put on unlock), drink a potion)
--   duel     finish `n` duels (an arena match counts too)
--   handin   (S159) hand in `n` side quests, hunting contracts or story quests (QuestEvents "quest", `data.n` each)
--   dismantle (S159) dismantle `n` items at the blacksmith (QuestEvents "dismantle", `data.n` each)
--   use      (S27) hold an interaction at the quest anchor `anchor` (one) or every one of `anchors` (progress =
--            distinct anchors done); `action` = locale key of the prompt, `hold` seconds, `fx` = what the player
--            sees change at the anchor afterwards (client only)
--   deliver  (S27) carry the virtual quest item `item` (given on accept, shown in the journal) and talk to `npc`
--            (the quest's turn-in NPC when nil)
--   event    (S98) take part in `n` world events; counted from S101 through QuestEvents.fire(player, "event", ...)
--            (S101 decides the event data; the objective matches on the kind alone, QuestLogic.amount `t == kind`)
--   escort   (S101b) walk with the leading companion `npc` to x/z on `map` (within `radius`; `via` = waypoints of
--            the way there, `place` = locale key of the goal): counted only by CompanionService when the leading
--            companion arrives with the player (`QuestEvents.fire(player, "escort", { npc, quest })`).
--            Q-zasadzki: `wagon` = a covered wagon rolls behind the companion; `ambush` = ambush points on the way
--            (QuestAmbush: at the `at`-th `via` point the body stops and `waves` waves of `monster` jump out of cover on
--            both sides of the road; Data/AmbushRules, Logic/Ambush, AmbushService); a lost fight sends it back to the
--            last checkpoint (the last `via` point passed, never past an ambush not won)
-- Q-typy-zadan (2026-12-15, Logic/QuestSpawns, Data/QuestSpawnRules; the servers QuestEncounterService and
-- QuestSpawnService). Encounters shared by every player near with the objective open; their monsters never stand below
-- the quest's level. The point of an encounter = `anchor` (a quest anchor) or `map` + x/z, or the middle of `area`:
--   packLeader  (n = 1) the Elite leader `monster` (named by `name`, a locale key) with `guards` (default
--               QuestSpawnRules.pack.guards) normal `guard` (default `monster`) at its point; it spawns when a player
--               comes within `radius` (default pack.trigger) or into `area`; counts when the leader falls
--   defend      (n = waves) hold the circle of `radius` around the point (`place` = locale key of its name): waves of
--               `monster` scaled by the players in the circle, each in a time limit; a failure (time out, nobody left)
--               sets the progress back to 0; `name` = a named Elite in the last wave
--   track       (n = #anchors + 1) use the trail's `anchors` in their order (`action` / `hold` like `use`), then the
--               quarry: an Elite `monster` (`name`) at the last anchor (or x/z) spawns near it
--   mechanic    (n = #anchors) use each of `anchors` (`action` / `hold`): it wakes its guardian, an Elite `monster`
--               (`name`); the point counts when the guardian falls
--   miniboss    (n = 1) the named Elite `monster` (`name`) of this quest only, at its point; stronger
--               (QuestSpawnRules.miniboss), it comes back only for players who still need it. Q-fabula: `phases` =
--               HP thresholds of a fight in phases (the story's finale, Brother Ilvar): at each `at` (share of its HP)
--               `guards` normal `guard` rise around it, `say` (a locale key) is shown to the players near, and with
--               `shield` it takes no damage until those guards are down
-- S27: `kill` and `collect` take `area` (a monster area id): only monsters of groups from that area count.
-- `line` (S102): `talk` / `deliver` only: what the NPC says about the quest while it is active (NpcDialog).
-- S102: `use`, `deliver`, `reach` with a place and `area` work in the story too (Logic/SideQuests.QuestLike, mainEntry).

-- S98 (docs/DESIGN-15.md §3.1): quest categories in journal-tab order (Data/Quests.CATEGORIES). The stable arc of
-- S96 is "side" (no separate "mount" category).
export type Category = "main" | "side" | "contract" | "boss" | "daily" | "weekly"

export type Objective = {
	type: string,
	n: number,
	npc: string?,
	monster: string?,
	variant: string?,
	region: number?,
	item: string?,
	chance: number?,
	node: string?,
	category: string?,
	map: string?,
	x: number?,
	z: number?,
	radius: number?,
	boss: string?,
	up: number?,
	rarity: number?,
	level: number?,
	area: string?, -- S27
	anchor: string?, -- S27 use
	anchors: { string }?, -- S27 use
	action: string?, -- S27 use: locale key of the prompt ("quest.use.fence")
	hold: number?, -- S27 use: seconds
	fx: string?, -- S27 use: client effect at the anchor once done (Data/Quests/Side FX list)
	place: string?, -- S27 reach with x/z: locale key of the place ("place.stonecircle"); S101b escort too
	via: { { x: number, z: number } }?, -- S101b escort: waypoints between the start and x/z
	line: string?, -- S102 talk / deliver: locale key the NPC says while the quest is active
	lvMin: number?, -- S159 kill: the lowest monster level that counts
	name: string?, -- Q-typy-zadan: locale key of a named foe (packLeader, defend, track, mechanic, miniboss)
	guard: string?, -- Q-typy-zadan packLeader: the guards' kind (default `monster`)
	guards: number?, -- Q-typy-zadan packLeader: number of guards (default QuestSpawnRules.pack.guards)
	phases: { QuestPhase }?, -- Q-fabula miniboss: the phases of the fight, `at` going down
	after: number?, -- Q-fabula use / track / mechanic: no anchor opens before objective `after` is complete
	-- Q-otwarty-swiat: the named place (Data/QuestPlaces) the step's map / x / z come from (filled at load by the
	-- builders; consumers read Logic/QuestPlace.point) and an escort's named `route` (its `via`, QuestPlace.route)
	at: string?,
	route: string?,
	wagon: boolean?, -- Q-zasadzki escort: a covered wagon rolls behind the companion (the body the foes go for)
	ambush: { QuestAmbush }?, -- Q-zasadzki escort: the ambush points on the way
}

-- Q-zasadzki (2026-12-16): one ambush of an escort (Objective.ambush; Logic/Ambush, Data/AmbushRules).
export type QuestAmbush = {
	at: number, -- index into the escort's `via`: the point where the body stops
	waves: number, -- 1..3
	monster: string, -- the foes' kind
	cover: ("bush" | "sand" | "rock")?, -- what they hide behind (default bush): bushes, sand mounds, boulders
	cry: string?, -- their shouts: ambush.cry.<cry><n> (Logic/Ambush.CRIES)
	scout: { x: number, z: number }?, -- after the last wave a scout of `monster` runs off towards this point
}

-- Q-fabula (2026-12-15): one phase of a `miniboss` fight (Objective.phases; Logic/QuestSpawns.phaseDue).
export type QuestPhase = {
	at: number, -- share of the boss's HP (0..1) at which the phase starts
	guard: string, -- the kind of the helpers that rise
	guards: number, -- how many (normal monsters at the quest's level)
	shield: boolean?, -- the boss takes no damage while they live
	say: string?, -- locale key shown to the players near when the phase starts
}

-- S101b: dialogue (DESIGN-15 §3.5): choices, recall, barks, companion. Every field is optional; a quest without them
-- works as before. Texts: quest.<id>.say.<choiceId> (the player's answer) and .say.<choiceId>.reply (the NPC's),
-- quest.<id>.<page>.<choiceId> (a page variant picked by `recall`), quest.<id>.bark.<event><n> (comments),
-- quest.<id>.comp.<event><n> (companion lines).
export type ChoiceEffect =
	-- an extra point for the tracker and the map (Q-otwarty-swiat: `at` = its Data/QuestPlaces id)
	{ kind: "hint", map: string, x: number, z: number, place: string, at: string? }
	| { kind: "focus", index: number } -- the tracker leads to objective `index` first (another order of objectives)
	| { kind: "item", id: string, n: number } -- a small consumable from Config.Dialogue.gifts, once per character
export type DialogueChoice = { id: string, effect: ChoiceEffect? } -- nil = flavour only (another reply)
-- The page with the answers: an offer page number (p1..pN: side quests; story quests once they have pages, S102),
-- "text" (the single offer page of a story quest without pages) or "done" (the hand-in page, both kinds).
export type ChoicePage = { page: number | "text" | "done", options: { DialogueChoice } } -- 2–3 options
export type BarkSet = { -- number of variants per event (texts quest.<id>.bark.<event><n>, n from 1)
	by: string?, -- fixed speaker (NPC id); nil = companion when near, the turn-in NPC for done, else the giver
	accept: number?,
	half: number?,
	near: number?,
	done: number?,
	death: number?,
	stuck: number?,
}
export type CompanionDef = {
	npc: string, -- whose figure walks with the player (a clone; the NPC itself keeps standing for everyone else)
	mode: "follow" | "lead",
	during: { number }, -- objective indices while the companion is present
	map: string, -- one map
	from: { x: number, z: number }?, -- where it joins (default: the NPC's own place when it stands on `map`)
	fromAt: string?, -- Q-otwarty-swiat: the Data/QuestPlaces id `from` comes from
	-- owner 2026-12-27 (follow): it walks on over to the map its NPC stands on and goes only at the NPC's own place
	meet: boolean?,
	-- variants of quest.<id>.comp.<event><n>; Q-zasadzki: ambush (the foes jump out), cleared (the ambush is won),
	-- retreat (back to the last checkpoint)
	lines: {
		join: number?,
		wait: number?,
		arrive: number?,
		back: number?,
		ambush: number?,
		cleared: number?,
		retreat: number?,
	}?,
}

export type Reward = {
	exp: number,
	gold: number,
	items: { { id: string, n: number } }?,
	-- S27: one item of N to choose, rolled for the character's class when the quest is complete; "final" uses the
	-- higher rarity of an arc's last quest (Config.SideQuest.choiceRarity).
	choice: ("normal" | "final")?,
	mount: string?, -- S96: a Data/Mounts id given on hand-in (once per character)
	cosmetic: string?, -- S97: account cosmetic granted on turn-in; nothing when already owned
	marks: number?, -- S134k: Hunter's Marks of a hunting contract (Logic/Contracts.marksFor)
	shards: number?, -- S159: Dragon Shards of the daily / weekly set bonus (account, once per account and period)
}

export type MainQuest = {
	id: string,
	level: number, -- recommended level; can be accepted from level - 2
	giver: string, -- NPC id
	turnIn: string, -- NPC id
	objectives: { Objective },
	reward: Reward,
	category: Category?, -- S98: "main" (set by Main.luau's q)
	-- S102: story pages (FABULA §2.1) and wiki visibility
	pages: number?, -- offer pages quest.<id>.p1..pN; nil = the single page quest.<id>.text
	wiki: boolean?, -- false = left out of the wiki until published (S102-S105 published in S109)
	-- S101b (DESIGN-15 §3.5): at most one page with answers, page variants by an earlier answer, comments, companion
	choices: ChoicePage?,
	recall: { [string]: string }?, -- page key ("p1".."pN", "text", "progress", "done") -> quest whose answer picks
	barks: BarkSet?,
	companion: CompanionDef?,
	start: { { id: string, n: number } }?, -- items given on accept (owner 2026-10-23: gearUp's backpack)
}

-- S27: side quest (Data/Quests/Side). Several may be active at once (Config.SideQuest.maxActive); taken from
-- `level - Config.SideQuest.levelSlack` once every `requires` quest (side or main) is done. `arc` groups them in
-- the journal; `pages` = number of story pages (quest.<id>.p1..pN); `where` hints the tracker when no objective
-- points anywhere better.
export type SideQuest = {
	id: string,
	level: number,
	giver: string,
	turnIn: string,
	arc: string,
	pages: number,
	requires: { string }?,
	objectives: { Objective },
	reward: Reward,
	where: { map: string, area: string?, x: number?, z: number?, at: string? }?,
	minLevel: number?, -- S96: never offered below this character level, whatever levelSlack says
	wiki: boolean?, -- S96: false = left out of the wiki (released in S97)
	category: Category?, -- S98: "side" (Side.luau) or "boss" (Boss.luau); set by the builders, never nil in data
	choices: ChoicePage?, -- S101b (see MainQuest)
	recall: { [string]: string }?,
	barks: BarkSet?,
	companion: CompanionDef?,
}

export type DailyTemplate = {
	id: string,
	minLevel: number,
	-- Builds the objective for a character level (region and amounts scale with level).
	-- owner 2026-10-23: `rng` (Logic/Rng, the period's draw) picks the prey of the "kill N of monster X" hunts; nil
	-- (the wiki) gives a fixed example
	objective: (level: number, rng: any?) -> Objective,
	hidden: boolean?, -- S98: in the data but never picked (Daily and Weekly templates)
	-- S159: the template's group (Daily.SLOTS: powroty 2026-12-15 one "combat", "cave", "gather" and "town" task first,
	-- the rest from any group), its draw weight (default 1) and `pvp` (duels / arena: never in the slots, lower weight,
	-- at most Daily.MAX_PVP a period)
	slot: ("combat" | "gather" | "town" | "cave")?,
	weight: number?,
	pvp: boolean?,
	-- powroty 2026-12-15: drawn only while the character has a quest to hand in (QuestLogic.dailyFor `ctx.handin`)
	needsHandin: boolean?,
	-- owner 2026-12-15 (audit R01 powtarzalne): the daily contract's difficulty, 1-3 (Daily.TIER_EXP / TIER_MARKS;
	-- nil = Daily's default)
	tier: number?,
}

-- S98 (docs/DESIGN-15.md §3.3): a hunting contract of Data/Quests/Contracts (filled by S99), one per level 1-99, id
-- `contract_<level>`; `map` is the region of the hunting ground (its scout is `scout_<map>`). No giver / turnIn: the
-- NPCs that hand it out (the questboard and the scout) come from S99's Logic/Contracts.giversOf. S134k: the objective
-- names one normal monster kind of the area (`monster` and `area`); S134k also gives it the Huntmaster.
export type ContractQuest = {
	id: string,
	level: number,
	category: "contract",
	map: string,
	area: string,
	objectives: { Objective },
	reward: Reward,
}

return nil
