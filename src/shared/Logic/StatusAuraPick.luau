--!strict
-- Which lasting auras a model shows now (Data/StatusAuras, owner 2026-12-07). Pure: the client controller feeds it
-- the decoded "Effects" kinds and the "EffectSources" skills.

local StatusAuras = require("../Data/StatusAuras")

local StatusAuraPick = {}

export type Pick = {
	key: string, -- "<kind>/<style>/<skill or ->": the same key = the same aura keeps running
	kind: string,
	style: string,
	skill: string?,
	priority: number,
}

-- The auras for these kinds (`sources[kind]` = the skill behind it), the strongest first, at most `max` (one per style:
-- two marks from different kinds show once). `own`: the local character (kinds marked ownOnly show only there).
function StatusAuraPick.pick(kinds: { string }, sources: { [string]: string }, max: number, own: boolean?): { Pick }
	local list: { Pick } = {}
	for _, kind in kinds do
		local def = StatusAuras.kinds[kind]
		if def and (own or not def.ownOnly) then
			local skill = sources[kind]
			local style = (skill and StatusAuras.skills[skill]) or def.style
			local shown = skill and StatusAuras.own[skill]
			if StatusAuras.styles[style] and not (shown and shown[kind]) then
				table.insert(list, {
					key = `{kind}/{style}/{skill or "-"}`,
					kind = kind,
					style = style,
					skill = skill,
					priority = def.priority,
				})
			end
		end
	end
	table.sort(list, function(a, b)
		if a.priority ~= b.priority then
			return a.priority > b.priority
		end
		return a.kind < b.kind
	end)
	local out: { Pick } = {}
	local seen: { [string]: boolean } = {}
	for _, p in list do
		if #out >= max then
			break
		end
		if not seen[p.style] then
			seen[p.style] = true
			table.insert(out, p)
		end
	end
	return out
end

-- How many models may show auras on this quality.
function StatusAuraPick.budget(low: boolean): (number, number)
	if low then
		return 1, math.max(1, math.floor(StatusAuras.maxModels * StatusAuras.lowShare))
	end
	return StatusAuras.maxPerModel, StatusAuras.maxModels
end

return StatusAuraPick
