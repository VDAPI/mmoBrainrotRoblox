--!strict
-- 2026-12-28: quest rewards and gifts of mana potions for a class without mana (Warrior and Hunter live on energy, which
-- no potion fills): the health potion of the same tier. One place for the server that gives them and the windows that
-- show them. Pure.

local Classes = require("../Data/Classes")

export type Stack = { id: string, n: number }

local ClassItems = {}

function ClassItems.idFor(itemId: string, classId: string?): string
	local tier = string.match(itemId, "^potion_mana_(%d+)$")
	local class = if tier and classId then Classes.get(classId) else nil
	return if class and class.resource ~= "mana" then `potion_hp_{tier}` else itemId
end

-- `reward` with its items for the class (the same table when nothing changes).
function ClassItems.reward<T>(reward: T, classId: string?): T
	local items: { Stack } = (reward :: any).items or {}
	local out, changed = {}, false
	for _, item in items do
		local id = ClassItems.idFor(item.id, classId)
		changed = changed or id ~= item.id
		table.insert(out, { id = id, n = item.n })
	end
	if not changed then
		return reward
	end
	local copy = table.clone(reward :: any)
	copy.items = out
	return copy :: any
end

return ClassItems
