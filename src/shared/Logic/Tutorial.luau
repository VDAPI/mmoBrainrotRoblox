--!strict
-- The hands-on tutorial of a new character (S155, docs/DESIGN.md §20 "Samouczek"; pure). Six action steps in a fixed
-- order, each finished by doing it, never by a "Next" button. start-R02 (audit "pierwsza godzina" P1-P3, owner
-- 2026-12-15: the fight first, the loot and the gear inside the tutorial): move and turn the camera, take the captain's
-- quest (the goblin raid on the market, Logic/TutorialRaid), attack a goblin, use a skill, pick up the first valuable
-- drop, equip it. A closing card with a fanfare and the next goal follows. The potion is no step any more: its hint
-- (Tutorial.POTION) shows the moment HP falls under Data/Tutorial.POTION_HP, until the first drink (state.potion).
-- It runs alongside the story quests (Data/Quests/Main) and can be skipped at any time.
--   server steps  the server sees them (quest, attack, skill, loot, equip): TutorialService.Event
--   client steps  only the client sees them (move): the TutorialEvent remote, whitelisted by clientAllowed
-- An event of a later step counts ahead (state.pending), so nobody repeats what they already did; an event of an
-- earlier step is ignored. The save is character.tutorial (State); characters made before S155 have done = true and
-- reward = true (AccountSchema), CharacterFactory starts new ones at step 1.
-- The onboarding funnel (one per game in Roblox: LogOnboardingFunnelStepEvent): the action steps 1-6, then the first
-- ten story quests as 7-16, then level 5 as 17; funnelStep is the only source of these numbers.

local Binding = require("./Binding")
local Elements = require("../Data/Elements")
local ItemRoll = require("./ItemRoll")
local Items = require("../Data/Items")
local Keybinds = require("./Keybinds")
local Maps = require("../Data/Maps")
local Npcs = require("../Data/Npcs")
local Quests = require("../Data/Quests")
local Rng = require("./Rng")
local TutorialData = require("../Data/Tutorial")
local Types = require("../Types")

local Tutorial = {}

export type Kind = "server" | "client"
-- `keys`: placeholder in the PC text -> Data/Keybinds action (the player's own key goes in, Tutorial.keyArgs).
-- `anchor`: the HUD element the hint points at (UI/HudAnchors); nil = no element (the hint stands in its default place).
export type Step = {
	id: string,
	kind: Kind,
	textKey: string,
	anchor: string?,
	keys: { [string]: string },
}
export type State = {
	step: number,
	done: boolean,
	skipped: boolean,
	reward: boolean,
	drop: boolean, -- S155b: the first valuable drop was picked up (Data/Tutorial.FIRST_DROP; audit 2026-10-21: not on spawn)
	pending: { [string]: boolean }?, -- later steps already done (counted when their turn comes)
	-- owner 2026-12-10: the highest level whose gift (Data/Tutorial.GIFTS) is settled; nil = a save from before the
	-- gifts (the server sets it to the character's level, no back pay)
	gifts: number?,
	-- start-R02: the character drank a potion once (the potion hint is over); nil = not yet
	potion: boolean?,
}
export type FunnelKind = "tutorial" | "quest" | "level"
export type FunnelEntry = { kind: FunnelKind, key: string }

local function step(id: string, kind: Kind, anchor: string?, keys: { [string]: string }?): Step
	return table.freeze({
		id = id,
		kind = kind,
		textKey = `tutorial.{id}`,
		anchor = anchor,
		keys = table.freeze(keys or {}),
	})
end

-- Fixed order. The last entry, `done`, is never an event: the server finishes the tutorial after `equip` and the client
-- shows the closing card for Data/Tutorial.DONE_SECONDS. start-R02: "loot" = the first valuable drop reached the
-- backpack (LootService.FirstPicked; its bag is the world guide's target), "equip" = a weapon put on after it
-- (EquipmentService.Changed); "move" also wants the camera turned (Data/Tutorial.LOOK_DEGREES).
Tutorial.STEPS = table.freeze({
	step("move", "client", "joystick"),
	step("quest", "server", "questTracker", { interact = "interact" }),
	step("attack", "server", "attackButton", { target = "target_next" }),
	step("skill", "server", "skillBar", { key = "skill_1" }),
	step("loot", "server", nil, { interact = "interact" }),
	step("equip", "server", "backpackButton", { key = "win_inventory" }),
	step("done", "server", nil),
} :: { Step })

-- start-R02 (P2): the potion hint, outside the order: it stands over the current step while the character's HP is
-- under Data/Tutorial.POTION_HP and it never drank (Tutorial.potionHint); a drink ends it for good (Tutorial.drank).
Tutorial.POTION = step("potion", "server", "potionBar", { key = "potion_hp" })

-- Owner 2026-11-10 (UI plan package A: the tutorial's pointers must survive the HUD's rework): the element each anchor
-- points at, by its Name in Screens/Hud, on PC and on a touch screen (nil: no element on that device), and `drawer`:
-- a menu button that may stand in the phone's closed drawer, whose button (DRAWER) it points at then. "joystick" has no
-- element (Logic/HudZones.thumb). The names are frozen: tests/tutorial.spec checks that Screens/Hud still builds each.
Tutorial.ANCHOR_NAMES = table.freeze({
	questTracker = table.freeze({ pc = "QuestTracker", touch = "QuestTracker" }),
	backpackButton = table.freeze({ pc = "inventory", touch = "inventory", drawer = true }),
	potionBar = table.freeze({ pc = "PotionBar", touch = "PotionBar" }),
	attackButton = table.freeze({ touch = "AttackButton" }),
	skillBar = table.freeze({ pc = "Skill1", touch = "MobileSkill1" }),
} :: { [string]: { pc: string?, touch: string?, drawer: boolean? } })
Tutorial.DRAWER = "MenuToggle"

-- Number of steps finished by an action (every step but `done`).
Tutorial.ACTIONS = #Tutorial.STEPS - 1

local indexOf: { [string]: number } = {}
for i, s in Tutorial.STEPS do
	indexOf[s.id] = i
end
-- start-R02: the step the HUD's "backpack" stage begins at (Logic/HudReveal reads indexOf.backpack): the fight, which
-- needs the skills window and fills the backpack. An alias only: it is no step, so no event and no pending entry.
local STEP_INDEX = table.clone(indexOf)
indexOf.backpack = indexOf.attack
Tutorial.indexOf = table.freeze(indexOf)

-- The funnel key of the reward level ("level5").
Tutorial.LEVEL_KEY = `level{TutorialData.REWARD_LEVEL}`

-- The story quests in the funnel (the first ten of Data/Quests/Main, in order).
Tutorial.FUNNEL_QUESTS = 10

local function entry(kind: FunnelKind, key: string): FunnelEntry
	return table.freeze({ kind = kind, key = key })
end

local funnel: { FunnelEntry } = {}
for i = 1, Tutorial.ACTIONS do
	table.insert(funnel, entry("tutorial", Tutorial.STEPS[i].id))
end
for i = 1, math.min(Tutorial.FUNNEL_QUESTS, #Quests.Main.list) do
	table.insert(funnel, entry("quest", Quests.Main.list[i].id))
end
table.insert(funnel, entry("level", Tutorial.LEVEL_KEY))
Tutorial.FUNNEL = table.freeze(funnel)

-- The funnel step of `kind` + `key` (1 = the first), nil when it is not in the funnel.
function Tutorial.funnelStep(kind: FunnelKind, key: string): number?
	for i, entry in Tutorial.FUNNEL do
		if entry.kind == kind and entry.key == key then
			return i
		end
	end
	return nil
end

-- The step of an id: an action step, "done" or the potion hint (nil for anything else).
function Tutorial.stepOf(id: string): Step?
	local index = STEP_INDEX[id]
	if index then
		return Tutorial.STEPS[index]
	end
	return if id == Tutorial.POTION.id then Tutorial.POTION else nil
end

-- A new character's state (CharacterFactory).
function Tutorial.newState(): State
	return { step = 1, done = false, skipped = false, reward = false, drop = false, gifts = 1 }
end

-- A clean copy of a saved state (bad or missing fields: a finished tutorial with the reward taken, like the
-- characters made before S155). S155b: a save without `drop` gets the first drop only while its level reward still
-- waits (a character of S155 below level 5); every older one counts as given.
function Tutorial.sanitize(raw: any): State
	if type(raw) ~= "table" then
		return { step = 1, done = true, skipped = false, reward = true, drop = true }
	end
	local n = tonumber(raw.step) or 1
	local state: State = {
		step = math.clamp(math.floor(n), 1, #Tutorial.STEPS),
		done = raw.done == true,
		skipped = raw.skipped == true,
		reward = raw.reward ~= false,
		drop = if raw.drop == nil then raw.reward ~= false else raw.drop == true,
		gifts = if type(raw.gifts) == "number" then math.max(0, math.floor(raw.gifts)) else nil,
		potion = if raw.potion == true then true else nil,
	}
	if type(raw.pending) == "table" then
		local pending: { [string]: boolean } = {}
		for id, value in raw.pending do
			local i = if type(id) == "string" then STEP_INDEX[id] else nil
			if value == true and i and i <= Tutorial.ACTIONS then
				pending[id] = true
			end
		end
		if next(pending) ~= nil then
			state.pending = pending
		end
	end
	return state
end

local function copy(state: State): State
	local out: State = {
		step = state.step,
		done = state.done,
		skipped = state.skipped,
		reward = state.reward,
		drop = state.drop,
		gifts = state.gifts,
		potion = state.potion,
	}
	if state.pending then
		out.pending = table.clone(state.pending)
	end
	return out
end

-- The step shown now, nil once the tutorial is finished or skipped.
function Tutorial.current(state: State): Step?
	if state.done then
		return nil
	end
	return Tutorial.STEPS[state.step]
end

-- The closing hint of a tutorial finished by doing it (not skipped), nil otherwise.
function Tutorial.finale(state: State): Step?
	if state.done and not state.skipped and state.step == #Tutorial.STEPS then
		return Tutorial.STEPS[#Tutorial.STEPS]
	end
	return nil
end

-- Counts `event` (a step id): the current step moves on (and through every later step already done), a later step
-- waits in `pending`, an earlier step, an unknown name and anything after the end change nothing. Returns the new state
-- and whether the event counted.
function Tutorial.advance(state: State, event: string): (State, boolean)
	local index = STEP_INDEX[event]
	if state.done or not index or index > Tutorial.ACTIONS or index < state.step then
		return state, false
	end
	local out = copy(state)
	if index > out.step then
		local pending = out.pending or {}
		if pending[event] then
			return state, false
		end
		pending[event] = true
		out.pending = pending
		return out, true
	end
	out.step += 1
	local pending = out.pending
	while pending and out.step <= Tutorial.ACTIONS and pending[Tutorial.STEPS[out.step].id] do
		pending[Tutorial.STEPS[out.step].id] = nil
		out.step += 1
	end
	if pending and next(pending) == nil then
		out.pending = nil
	end
	if out.step > Tutorial.ACTIONS then
		out.step = #Tutorial.STEPS
		out.done = true
		out.pending = nil
	end
	return out, true
end

-- Skips the rest (at any step); a finished tutorial stays as it is. The reward does not depend on it.
function Tutorial.skip(state: State): State
	if state.done then
		return state
	end
	local out = copy(state)
	out.skipped = true
	out.done = true
	out.pending = nil
	return out
end

-- start-R02 (P2): whether the potion hint shows now: HP at `hpShare` of the maximum (0..1) is under
-- Data/Tutorial.POTION_HP, the character never drank and the tutorial was not skipped (it may be finished: the first
-- wound often comes on the Meadows).
function Tutorial.potionHint(state: State, hpShare: number): boolean
	return not state.skipped and state.potion ~= true and hpShare > 0 and hpShare < TutorialData.POTION_HP
end

-- The state after the first drink (the potion hint is over); the same table when it already was.
function Tutorial.drank(state: State): State
	if state.potion then
		return state
	end
	local out = copy(state)
	out.potion = true
	return out
end

-- Whether the client may report `event` (only the steps the server cannot see).
function Tutorial.clientAllowed(event: string): boolean
	local index = STEP_INDEX[event]
	return index ~= nil and Tutorial.STEPS[index].kind == "client"
end

-- start-R02 (P4, "the text says where the arrow really leads"): the text of a step whose golden arrow points somewhere
-- other than the step's own target (the attack step with no monster near: the story quest's target) names that place:
-- "Follow the golden arrow: {target}" (Tutorial.FOLLOW, `follow`; the target from Tutorial.followName).
Tutorial.FOLLOW = "tutorial.follow"

-- The text key of a step: `.touch` on a touch screen, `.pc` otherwise; Tutorial.FOLLOW while the arrow leads elsewhere
-- (`follow`). UI plan package A: on a phone in landscape (`phone`, UI/PhoneLayout.Compact) `.phone` when that key
-- exists (`has`), since the phone's HUD differs from a tablet's (the backpack sits in the drawer behind "Menu").
function Tutorial.text(
	s: Step,
	touch: boolean,
	follow: boolean?,
	phone: boolean?,
	has: ((key: string) -> boolean)?
): string
	if follow then
		return Tutorial.FOLLOW
	end
	if touch and phone and has and has(`{s.textKey}.phone`) then
		return `{s.textKey}.phone`
	end
	return `{s.textKey}.{if touch then "touch" else "pc"}`
end

-- The anchor of a step now: none while its arrow leads elsewhere (`follow`: the tile stands in its default place and
-- the golden guide arrow, UI/GuidePointer, leads the way).
function Tutorial.anchorOf(s: Step, follow: boolean?): string?
	if follow then
		return nil
	end
	return s.anchor
end

-- W28: what the world guide (golden arrow, ground chevrons, marker over the target, screen-edge arrow:
-- Controllers/GuidePointerController) points at during a step. "npc": that NPC (Data/Npcs id); "quest": the tracked
-- quest's target (QuestTrack.Target, through the portals of the route); "monster": the player's target or the nearest
-- living monster (the quest's target when none is near: the text follows, Tutorial.FOLLOW); "bag" (start-R02): the bag
-- of the first valuable drop (none while it is not on the ground). Steps done in the HUD (move, skill, equip, the
-- potion hint, done) have no world target.
export type Guide = { kind: "npc" | "quest" | "monster" | "bag", id: string? }

-- The NPC who gives the first story quest (the "quest" step).
Tutorial.CAPTAIN = "captain"

-- The guide of step `s` (nil = none). `mainTaken`: a story quest is taken (the captain's step then follows the quest).
function Tutorial.guide(s: Step?, mainTaken: boolean?): Guide?
	if not s then
		return nil
	end
	if s.id == "quest" then
		return if mainTaken then { kind = "quest" } else { kind = "npc", id = Tutorial.CAPTAIN }
	elseif s.id == "attack" then
		return { kind = "monster" }
	elseif s.id == "loot" then
		return { kind = "bag" }
	end
	return nil
end

-- start-R02 (P4): the locale key that names where the golden arrow leads for a target of the quest tracker (an NPC by
-- its name, a hinted place, else the map), nil when it names nothing.
function Tutorial.followName(target: { map: string?, npc: string?, place: string? }?): string?
	if not target then
		return nil
	end
	if target.npc then
		local npc = Npcs.get(target.npc)
		if npc then
			return npc.nameKey
		end
	end
	if target.place then
		return target.place
	end
	local map = if target.map then Maps.get(target.map) else nil
	return if map then map.nameKey else nil
end

-- The key labels of a step's PC text from the player's bindings (account.settings.keys).
function Tutorial.keyArgs(s: Step, binds: Keybinds.Overrides?): { [string]: string }
	local args: { [string]: string } = {}
	for placeholder, action in s.keys do
		args[placeholder] = Keybinds.label(Keybinds.key(binds, action))
	end
	return args
end

-- Whether the level reward is due: Data/Tutorial.REWARD_LEVEL reached and not taken yet. Skipping does not matter: the
-- reward is for reaching the level, not for clicking through.
function Tutorial.rewardDue(state: State, level: number): boolean
	return level >= TutorialData.REWARD_LEVEL and not state.reward
end

-- Owner 2026-12-10: the gifts of the levels a character of `level` reached and has not had yet (Data/Tutorial.GIFTS, in
-- level order); none while `gifts` is unset (an older save: Tutorial.withGifts(state, level) first).
function Tutorial.giftsDue(state: State, level: number): { TutorialData.Gift }
	local out: { TutorialData.Gift } = {}
	local settled = state.gifts
	if settled == nil then
		return out
	end
	for _, gift in TutorialData.GIFTS do
		if gift.level > settled and gift.level <= level then
			table.insert(out, gift)
		end
	end
	return out
end

-- The state with every gift up to `level` settled.
function Tutorial.withGifts(state: State, level: number): State
	local out = copy(state)
	out.gifts = math.max(out.gifts or 0, level)
	return out
end

-- The blessing line of a gift's class blessing (Data/Blessings): the class's main stat (the Cleric's Faith is Int).
local BLESSING_LINE: { [string]: string } = { Warrior = "warrior", Hunter = "hunter", Mage = "sage", Cleric = "sage" }
function Tutorial.blessingLine(classId: string): string
	return BLESSING_LINE[classId] or "guardian"
end

-- The stacks of one gift for a character of `classId` (items, then the class blessing).
function Tutorial.giftItems(gift: TutorialData.Gift, classId: string): { TutorialData.RewardItem }
	local out: { TutorialData.RewardItem } = {}
	for _, item in gift.items do
		table.insert(out, { id = item.id, n = item.n })
	end
	if gift.blessing then
		table.insert(out, { id = `blessing_{Tutorial.blessingLine(classId)}_{gift.blessing}`, n = 1 })
	end
	return out
end

-- S155b: whether the first valuable drop is still due (Data/Tutorial.FIRST_DROP; skipping does not matter). Audit
-- 2026-10-21: `drop` is set on pickup, so while its bag still lies on the ground (`bagOut`) no second one comes.
function Tutorial.firstDropDue(state: State, bagOut: boolean?): boolean
	return not state.drop and not bagOut
end

-- S155b: the first valuable drop (Data/Tutorial.FIRST_DROP) for a character of `classId` at `level` wielding
-- `weapon`: the same weapon definition (a named boss item or none: the class's starting weapon) at FIRST_DROP.rarity,
-- with the wielded weapon's element (a Mage keeps the school of the skill pool), bound (no mule farming with fresh
-- characters). nil when the class has no weapon.
function Tutorial.firstDrop(
	classId: string,
	level: number,
	weapon: Types.ItemInstance?,
	rng: Rng.Rng,
	uid: string
): Types.ItemInstance?
	local defId: string? = nil
	local wielded = weapon and Items.get(weapon.id)
	if weapon and wielded and wielded.slot == "weapon" and wielded.fixedBonuses == nil then
		defId = weapon.id
	else
		local gear: { string } = Items.startingGear[classId] or {}
		for _, id in gear do
			local def = Items.get(id)
			if def and def.slot == "weapon" then
				defId = id
				break
			end
		end
	end
	local def = defId and Items.get(defId)
	if not defId or not def then
		return nil
	end
	local item = ItemRoll.rollItem(defId, math.max(1, level), TutorialData.FIRST_DROP.rarity, rng, uid, classId)
	if def.elemental then
		item.el = if weapon and weapon.el then weapon.el else Elements.DEFAULT
	end
	return Binding.apply(item, "reward") -- binds on pickup (Data/Binding)
end

-- S155b: the state with the first drop given.
function Tutorial.withDrop(state: State): State
	local out = copy(state)
	out.drop = true
	return out
end

-- S155b: whether the account already knows the game: another character (slot summaries, Logic/CharacterFactory)
-- reached Data/Tutorial.REWARD_LEVEL. The hint then offers "I know the game, skip" more plainly.
function Tutorial.veteran(slots: any): boolean
	if type(slots) ~= "table" then
		return false
	end
	for _, summary in slots do
		if type(summary) == "table" and (tonumber(summary.level) or 0) >= TutorialData.REWARD_LEVEL then
			return true
		end
	end
	return false
end

-- Studs walked after one more sample: `walked` plus the ground distance (dx, dz; y ignored) while the player steers
-- (`steering`: Humanoid.MoveDirection non-zero); a jump longer than Data/Tutorial.MAX_STEP (a spawn pivot, a
-- teleport) never counts.
function Tutorial.walk(walked: number, dx: number, dz: number, steering: boolean): number
	local d = math.sqrt(dx * dx + dz * dz)
	if not steering or d > TutorialData.MAX_STEP then
		return walked
	end
	return walked + d
end

-- Whether the character walked far enough (studs the player steered, Tutorial.walk) to finish the "move" step.
function Tutorial.moved(walked: number): boolean
	return walked >= TutorialData.MOVE_STUDS
end

-- start-R02 (P7): degrees of camera turn after one sample with a yaw change of `delta` degrees (wrapped to -180..180);
-- a jump over MAX_TURN in one sample is a snap (a teleport, a cutscene's end), not the player turning.
local MAX_TURN = 45
function Tutorial.turn(turned: number, delta: number): number
	local d = math.abs((delta + 180) % 360 - 180)
	if d > MAX_TURN then
		return turned
	end
	return turned + d
end

-- Whether the camera turned far enough (Tutorial.turn) for the "move" step, or the character `walked` long without it.
function Tutorial.looked(turned: number, walked: number?): boolean
	return turned >= TutorialData.LOOK_DEGREES or (walked or 0) >= TutorialData.LOOK_STUDS
end

return Tutorial
