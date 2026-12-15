--!strict
-- Audit przedmioty-lup 2026-12-15 (P8): what this session's grind brought, for the loot log's summary line: gold from
-- kills (CombatFx "reward") and from items the loot filter hid (LootGold), materials and equipment of each rarity
-- picked up (LootController). Session only: a new character or a rejoin starts at zero.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Types = require(ReplicatedStorage.Shared.Types)

local scope = Fusion.scoped(Fusion)

local LootSession = {
	Gold = scope:Value(0),
	Materials = scope:Value(0),
	-- equipment picked up from Unique, by rarity
	Equipment = scope:Value({} :: { [number]: number }),
}

function LootSession.addGold(gold: number)
	if gold > 0 then
		LootSession.Gold:set(Fusion.peek(LootSession.Gold) + gold)
	end
end

function LootSession.addItems(items: { Types.ItemInstance })
	local materials = 0
	local equipment = table.clone(Fusion.peek(LootSession.Equipment))
	local changed = false
	for _, item in items do
		local def = Items.get(item.id)
		if def and def.category == "material" then
			materials += item.n
		elseif def and def.category == "equipment" and item.rarity >= Rarities.UNIQUE then
			equipment[item.rarity] = (equipment[item.rarity] or 0) + 1
			changed = true
		end
	end
	if materials > 0 then
		LootSession.Materials:set(Fusion.peek(LootSession.Materials) + materials)
	end
	if changed then
		LootSession.Equipment:set(equipment)
	end
end

function LootSession.reset()
	LootSession.Gold:set(0)
	LootSession.Materials:set(0)
	LootSession.Equipment:set({})
end

return LootSession
