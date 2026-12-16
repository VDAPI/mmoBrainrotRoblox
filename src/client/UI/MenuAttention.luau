--!strict
-- S155b: the HUD explains itself. The "!" of HUD menu buttons beyond the skills window (SkillsAttention):
--   * the backpack button while stat points wait to be spent (they are spent in the backpack window);
--   * a button whose feature a level up just unlocked (Logic/Unlocks, marked by UnlockController) until its window
--     is first opened; start-R02 (audit "start_systemy" P1): saved on the account (account.settings.unlockFresh,
--     UI/FirstTimeState), so leaving the game never takes the "!" away;
--   * the achievements tile after an achievement or a bestiary tier earned since the window was last open
--     (MenuAttention.Achievements, set by AchievementController; S151c lit the HUD's ★ button, which UI plan phase 1
--     took off the HUD).
--   * the guild button while the Dragon Shards of a weekly goal wait (audit R01, guild window P2; owner 2026-12-15:
--     in the HUD only for that), with the guild window's Goals tab (MenuAttention.GuildClaimable, also the Overview's
--     one "Take ◆" button).
-- UI plan phase 1: a tile of the game menu with its "!" lights the bar's ≡ (Logic/HudMenu.attention).
-- HUD R02 (hud.minimapa P2, owner question 6): three kinds of mark instead of one red "!" (IconButton Spark / Count /
-- Urgent): "new" an amber spark on the button whose window holds something new (these badges), "waiting" an amber
-- number on the ☰ (how many of its rows hold one) and on the waiting buttons, "urgent" red only while something is
-- lost if left (a season's last days). No endless pulse: a mark that arrives flashes once (MenuAttention.flash).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local FirstTimeState = require(script.Parent.FirstTimeState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildProgress = require(ReplicatedStorage.Shared.Logic.GuildProgress)
local State = require(script.Parent.State)

type Scope = Fusion.Scope<typeof(Fusion)>

local MenuAttention = {}

local scope = Fusion.scoped(Fusion)
local fresh = FirstTimeState.Fresh.Value
local statPoints = State.Value({ "character", "statPoints" })

-- Something new waits in the achievements window (AchievementController sets it on AchievementDone, clears it on
-- opening).
MenuAttention.Achievements = scope:Value(false)

-- Marks the window `id` as newly unlocked.
function MenuAttention.mark(id: string)
	FirstTimeState.Fresh.set(id, true)
end

-- The window `id` was opened: no longer new.
function MenuAttention.clear(id: string)
	FirstTimeState.Fresh.set(id, false)
end

-- Badge of a newly unlocked window (a HUD MenuEntry.badge).
function MenuAttention.unlocked(id: string): (s: Scope) -> Fusion.Computed<boolean>
	return function(s: Scope): Fusion.Computed<boolean>
		return s:Computed(function(use): boolean
			return use(fresh)[id] == true
		end)
	end
end

-- Badge of the achievements tile.
function MenuAttention.achievements(_s: Scope): Fusion.UsedAs<boolean>
	return MenuAttention.Achievements
end

export type Mark = "new" | "waiting" | "urgent"

-- How long the one flash of an arriving mark lasts (seconds).
MenuAttention.FLASH = 2

-- HUD R02 P2: true for `seconds` (default FLASH) after `on` turns true (also when it is already true as the HUD is
-- built: the mark arrived with the login), then false until it turns false and true again.
function MenuAttention.flash(s: Scope, on: Fusion.StateObject<boolean>, seconds: number?): Fusion.Value<boolean>
	local lit = s:Value(false)
	local token = 0
	local last = false
	local alive = true
	table.insert(s, function()
		alive = false
	end)
	s:Observer(on):onBind(function()
		local now = Fusion.peek(on) == true
		if now and not last then
			token += 1
			local mine = token
			lit:set(true)
			task.delay(seconds or MenuAttention.FLASH, function()
				if alive and token == mine then
					lit:set(false)
				end
			end)
		elseif not now then
			token += 1
			lit:set(false)
		end
		last = now
	end)
	return lit
end

-- HUD R02 P2: how many of `marks` are on (the number of the ☰ and of a phone's drawer button).
function MenuAttention.count(s: Scope, marks: { Fusion.UsedAs<boolean> }): Fusion.Computed<number>
	return s:Computed(function(use): number
		local n = 0
		for _, mark in marks do
			if use(mark) == true then
				n += 1
			end
		end
		return n
	end)
end

-- Badge of the backpack button: unspent stat points.
function MenuAttention.statPoints(s: Scope): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		local n = use(statPoints)
		return type(n) == "number" and n > 0
	end)
end

-- The goals whose ◆ this character can take now (indexes; Logic/GuildProgress.claimable over the client's guild
-- branch, character.guildWork and account.guildShards).
local guild = State.Value({ "guild" })
local guildWork = State.Value({ "character", "guildWork" })
local guildShards = State.Value({ "account", "guildShards" })
MenuAttention.GuildClaimable = scope:Computed(function(use): { number }
	return GuildProgress.claimable(use(guild), use(guildWork), use(guildShards))
end)

-- Badge of the guild button and the guild window's Goals tab: a goal's reward waits.
function MenuAttention.guild(s: Scope): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		return #use(MenuAttention.GuildClaimable) > 0
	end)
end

return MenuAttention
