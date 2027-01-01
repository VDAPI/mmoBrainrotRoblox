--!strict
-- HUD R02 (package `pasek`, audit hud.pasek P1 + P2): what a skill slot shows, for the PC bar (UI/Screens/Hud/SkillBar)
-- and the phone's skill arc (Hud/MobileSkills, package `telefon`). Pure: the client hands in the cooldown state branch
-- (`skills`: cd = { [skillId] = readyAt }, gcd = readyAt, cdr, reload) and the server time.
--
-- * The slot's own cooldown is a clock dial (a dark wedge that a bright hand sweeps clockwise from 12 o'clock) with
--   the seconds; the global cooldown (state.gcd) is a thin amber rim round the slot with no number (problem 1: it was
--   6% of the slot on an 8 s skill). `phase`.
-- * One state channel at a time, never two veils over each other (problem 3): the wrong weapon (grey + a mark in the
--   corner) wins over out of range (a red key + a red line on top), which wins over no mana / energy (a red cost plate
--   + the picture dimmed). `channel`.
-- * The dial is drawn from two half discs, each clipped to its half of the slot and rotated (Roblox has no conic
--   fill): `dial`.

local Crossbow = require("./Crossbow")
local Paths = require("./Paths")
local SkillData = require("../Data/Skills")
local Skills = require("./Skills")

local SkillSlotState = {}

export type Channel = "weapon" | "range" | "resource"
export type Phase = "empty" | "ready" | "cooldown" | "global"
export type Cooldowns = { cd: { [string]: number }?, gcd: number?, cdr: number?, reload: number? }

export type View = {
	phase: Phase,
	left: number, -- seconds of the slot's own cooldown left (0 when none)
	fraction: number, -- 0..1 of the dial (own cooldown left / its full length)
	globalFraction: number, -- 0..1 of the global cooldown left (the rim)
}

-- The dial's dark wedge alpha (the picture stays readable under it: ~60% dark, critic R01 pass 2).
SkillSlotState.DIAL_ALPHA = 0.4

-- The one state channel a slot shows (nil: none). `element`, `range`, `resource` are the three checks of
-- SkillController.Usable (true = fine).
function SkillSlotState.channel(element: boolean, range: boolean, resource: boolean): Channel?
	if not element then
		return "weapon"
	elseif not range then
		return "range"
	elseif not resource then
		return "resource"
	end
	return nil
end

-- Seconds left of the slot's own cooldown and of the global one at server time `now`.
function SkillSlotState.remaining(state: Cooldowns?, skillId: string?, now: number): (number, number)
	if type(state) ~= "table" then
		return 0, 0
	end
	local own = 0
	if skillId and type(state.cd) == "table" then
		local at = state.cd[skillId]
		own = if type(at) == "number" then math.max(0, at - now) else 0
	end
	local gcd = if type(state.gcd) == "number" then math.max(0, state.gcd - now) else 0
	return own, gcd
end

-- The latest moment any cooldown of `state` ends (the bar's clock runs only until then: no work per frame at rest).
function SkillSlotState.busyUntil(state: Cooldowns?): number
	if type(state) ~= "table" then
		return 0
	end
	local last = if type(state.gcd) == "number" then state.gcd else 0
	if type(state.cd) == "table" then
		for _, at in state.cd do
			if type(at) == "number" and at > last then
				last = at
			end
		end
	end
	return last
end

-- The full cooldown of `skillId` for character `c` as the server counts it (S64; S144 the Crossbow's Quick Reload),
-- never under the global one: the dial's 100%.
function SkillSlotState.total(c: Paths.Char, skillId: string, state: Cooldowns?): number
	local skill = SkillData.get(skillId)
	if not skill then
		return SkillData.GCD
	end
	local cdr = if type(state) == "table" and type(state.cdr) == "number" then state.cdr else 0
	local reload = if type(state) == "table" and type(state.reload) == "number" then state.reload else 0
	local rank = math.max(1, Paths.skillRank(c, skillId))
	local def, behaviour = Paths.effectiveFor(c, skillId, Paths.weaponTypesOf(c.equipment), rank)
	return math.max(SkillData.GCD, Skills.cooldown(def, rank, Crossbow.cdrFor(skill.pool, cdr, reload), behaviour))
end

-- One shared frozen table each: Fusion takes a fresh table for a change, so while any cooldown ran, every slot at rest
-- redid its dial, rim, seconds and flash each frame.
local EMPTY: View = table.freeze({ phase = "empty" :: Phase, left = 0, fraction = 0, globalFraction = 0 })
local READY: View = table.freeze({ phase = "ready" :: Phase, left = 0, fraction = 0, globalFraction = 0 })

-- What the slot shows: its own cooldown wins over the global one (which only adds the rim while nothing longer runs).
function SkillSlotState.view(hasSkill: boolean, own: number, gcd: number, total: number): View
	if not hasSkill then
		return EMPTY
	end
	if own > 0 and own > gcd then
		return {
			phase = "cooldown",
			left = own,
			fraction = math.clamp(own / math.max(total, 0.001), 0, 1),
			globalFraction = 0,
		}
	end
	if gcd > 0 then
		return {
			phase = "global",
			left = 0,
			fraction = 0,
			globalFraction = math.clamp(gcd / SkillData.GCD, 0, 1),
		}
	end
	return READY
end

-- The seconds on the dial: whole seconds from 10 up, one decimal under it with the language's mark ("2,5" in
-- Polish, format.decimal), "" with nothing left.
function SkillSlotState.seconds(left: number, mark: string): string
	if left <= 0 then
		return ""
	end
	if left >= 10 then
		return tostring(math.ceil(left))
	end
	local text = string.format("%.1f", math.max(0.1, math.ceil(left * 10) / 10))
	return (string.gsub(text, "%.", mark))
end

export type Dial = {
	hand: number, -- the bright hand's angle, degrees clockwise from 12 o'clock (the wedge runs from it to 12)
	right: number, -- the rotation of the right half's disc
	rightShown: boolean,
	left: number, -- the rotation of the left half's disc
	leftShown: boolean,
}

-- The two half discs of a dial `fraction` dark (1 = a full dark disc, 0 = none). A half disc at rotation r covers the
-- angles r..r+180 clockwise from 12 o'clock; the right one is clipped to 0..180, the left one to 180..360, so the
-- wedge is `hand`..360.
function SkillSlotState.dial(fraction: number): Dial
	local f = math.clamp(fraction, 0, 1)
	local hand = (1 - f) * 360
	return {
		hand = hand,
		right = math.min(hand, 180),
		rightShown = f > 0 and hand < 180,
		left = math.max(hand, 180),
		leftShown = f > 0,
	}
end

-- A slot's ready flash (S28): a real cooldown (longer than the global one) ended. `was` = the slot was in one.
function SkillSlotState.cooling(own: number): boolean
	return own > SkillData.GCD + 0.05
end

return SkillSlotState
