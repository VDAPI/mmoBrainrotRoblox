--!strict
-- UI plan phase 4 (`wyglad/UI-PLAN.md` §5 "Nowy gracz", DESIGN §23): the HUD grows with the tutorial. A new character
-- first sees what the fight needs: the portrait, the skill and potion bars, the minimap, the story quests in the
-- tracker, the chat and the ≡ (the settings and the language are there). Owner 2026-11-10: the window hubs are gone,
-- so the reveal goes by the bar's own buttons (Logic/HudMenu.BAR), each with the stage its hub had: the backpack and
-- the skills (the Character hub) with the tutorial's "backpack" step (its hint points at the backpack), the world map,
-- the quests and the Dragon Shop, and the tracker's other groups, when the tutorial ends or is skipped. Nothing becomes
-- unreachable: every window key still opens its window and the game menu keeps its tiles from the start. Characters
-- made before the tutorial (no save or a finished one) see everything. Pure (Lune): tests/hudreveal.spec.

-- start-R02 (audit "start_systemy" P3/P6, owner 2026-12-15): after the tutorial the HUD keeps growing with the level
-- (Config.Onboarding.hud): the tutorial's end brings the world map and the quests, the Dragon Shop and the party come
-- at 3, the guild at 10 (or with a guild), the mail with sending letters. Systems a character cannot use yet (the
-- arena, the mounts, VIP) stay hidden and from Config.Onboarding.hudPeek stand grey with a padlock and their level
-- (`HudReveal.view`). Every key still opens its window; the HUD only stops advertising what does not work yet.

local Arena = require("../Data/Arena")
local Config = require("../Config")
local Tutorial = require("./Tutorial")

local HudReveal = {}

export type Stage = "start" | "backpack" | "full"

local RANK: { [Stage]: number } = { start = 1, backpack = 2, full = 3 }

-- The tutorial stage a bar button waits for; a button not listed waits for the end of the tutorial.
HudReveal.BUTTON_STAGE = table.freeze({
	menu = "start",
	inventory = "backpack",
	skills = "backpack",
} :: { [string]: Stage })

-- The tracker's groups (Hud/QuestTracker) shown during the tutorial; the others wait for its end.
HudReveal.TRACKER_EARLY = table.freeze({ quests = true } :: { [string]: boolean })

-- How far the tutorial (character.tutorial, raw) is for the HUD: "start" before its "backpack" step, "backpack" from
-- it (or once the backpack was opened ahead), "full" when it is finished, skipped or missing.
function HudReveal.stage(raw: any): Stage
	if type(raw) ~= "table" then
		return "full"
	end
	local state = Tutorial.sanitize(raw)
	if state.done then
		return "full"
	end
	local pending = state.pending
	if state.step >= Tutorial.indexOf.backpack or (pending ~= nil and pending.backpack == true) then
		return "backpack"
	end
	return "start"
end

-- Whether stage `stage` has reached `need`.
function HudReveal.reached(stage: Stage, need: Stage): boolean
	return RANK[stage] >= RANK[need]
end

-- Whether the bar's button `id` shows at `stage`.
function HudReveal.button(id: string, stage: Stage): boolean
	return HudReveal.reached(stage, HudReveal.BUTTON_STAGE[id] or "full")
end

-- The level each view waits for once the tutorial is over (nil: none).
local LEVEL: { [string]: number } = {}
for id, level in Config.Onboarding.hud :: { [string]: number } do
	LEVEL[id] = level
end
LEVEL.mail = Config.PlayerMail.minLevel
LEVEL.arena = Arena.MIN_LEVEL
LEVEL.mounts = Config.Mount.minLevel
HudReveal.LEVEL = table.freeze(LEVEL)

-- The views that show grey with a padlock from Config.Onboarding.hudPeek until their level (the others stay hidden).
HudReveal.PEEK = table.freeze({ arena = true, mounts = true, vip = true } :: { [string]: boolean })

export type View = "hidden" | "locked" | "shown"
export type Ctx = { level: number?, guild: boolean?, owns: boolean? }

-- How the view `id` stands at the tutorial's `stage` for a character of `ctx.level`: hidden, locked (grey with its
-- level) or shown. `ctx.guild`: the character is in a guild (the guild view shows at any level); `ctx.owns`: the
-- character already has what the view is about (a mount bought early), so it shows.
function HudReveal.view(id: string, stage: Stage, ctx: Ctx?): View
	if not HudReveal.button(id, stage) then
		return "hidden"
	end
	local need = LEVEL[id]
	local c: Ctx = ctx or {}
	local level = c.level or 1
	if need == nil or level >= need or c.owns == true or (id == "guild" and c.guild == true) then
		return "shown"
	end
	if HudReveal.PEEK[id] and level >= Config.Onboarding.hudPeek then
		return "locked"
	end
	return "hidden"
end

-- The level a view waits for (nil: none).
function HudReveal.levelOf(id: string): number?
	return LEVEL[id]
end

-- Whether the tracker's group `id` shows at `stage`.
function HudReveal.trackerGroup(id: string, stage: Stage): boolean
	return stage == "full" or HudReveal.TRACKER_EARLY[id] == true
end

return HudReveal
