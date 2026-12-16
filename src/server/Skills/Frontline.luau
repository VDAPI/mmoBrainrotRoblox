--!strict
-- Cleric A, the Frontline road (package H; rules in Logic/Frontline, numbers in Data/Skills.FRONTLINE). Server state
-- that outlives a cast:
--   strike   Rhythm (bp.strikeCount): counts the caster's landed casts of a skill; true on every `every`-th one
--   forget   drops a leaving player's counts
-- No require of Skills/Context (Context requires this module).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Logic = require(ReplicatedStorage.Shared.Logic.Frontline)

local Frontline = {}

-- player -> skillId -> landed casts since the last Rhythm heal
local counts: { [Player]: { [string]: number } } = {}

function Frontline.strike(player: Player, skillId: string, spec: Logic.RhythmSpec?): boolean
	if not spec then
		return false
	end
	local bySkill = counts[player]
	if not bySkill then
		bySkill = {}
		counts[player] = bySkill
	end
	local n, fires = Logic.rhythm(bySkill[skillId] or 0, spec)
	bySkill[skillId] = n
	return fires
end

function Frontline.forget(player: Player)
	counts[player] = nil
end

return Frontline
