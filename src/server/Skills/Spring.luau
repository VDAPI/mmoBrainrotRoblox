--!strict
-- Cleric A, the Spring road (package F; rules in Logic/Spring, numbers in Data/Skills.SPRING). Server state that
-- outlives a cast; Skills/Context, Skills/Types/Support and SkillService call these:
--   manaTick    Dew (hook hotManaBack % of max mana): a tick of a SPRING.manaSkills heal that restored HP gives its
--               healer mana, at most SPRING.manaCap % of max mana per second
--   zoneStart   Twin Springs (bp.zoneLimit): registers a new healing field of the caster's skill; the oldest fields
--               over the limit end now (their ticks stop). zoneEnd forgets a finished field.
--   forget      drops a leaving player's state
-- No require of Skills/Context (Context requires this module).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Logic = require(ReplicatedStorage.Shared.Logic.Spring)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)

local SPRING = SkillData.SPRING

local Spring = {}

export type Field = { ended: boolean }

local windows: { [Player]: Logic.ManaWindow } = {}
-- player -> skillId -> live fields, the oldest first
local fields: { [Player]: { [string]: { Field } } } = {}

function Spring.manaTick(services: any, healer: Player?, skillId: string?, healed: number)
	if not healer or healer.Parent == nil or healed <= 0 or not skillId or not SPRING.manaSkills[skillId] then
		return
	end
	local pct = services.PassiveHook(healer, "hotManaBack")
	if pct <= 0 or services.Resource.IsDead(healer) then
		return
	end
	local window = windows[healer]
	if not window then
		window = { at = -math.huge, given = 0 }
		windows[healer] = window
	end
	local amount = Logic.manaBack(window, os.clock(), services.Stat.GetValue(healer, "maxMana"), pct)
	if amount > 0 then
		services.Resource.Add(healer, "mana", amount)
	end
end

function Spring.zoneStart(player: Player, skillId: string, limit: number?): Field
	local field: Field = { ended = false }
	local bySkill = fields[player]
	if not bySkill then
		bySkill = {}
		fields[player] = bySkill
	end
	local live = bySkill[skillId] or {}
	bySkill[skillId] = live
	for _ = 1, Logic.evictCount(#live, limit) do
		local oldest = table.remove(live, 1)
		if oldest then
			oldest.ended = true
		end
	end
	table.insert(live, field)
	return field
end

function Spring.zoneEnd(player: Player, skillId: string, field: Field)
	field.ended = true
	local live = fields[player] and fields[player][skillId]
	local index = live and table.find(live, field)
	if live and index then
		table.remove(live, index)
	end
end

function Spring.forget(player: Player)
	windows[player] = nil
	fields[player] = nil
end

return Spring
