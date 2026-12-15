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
