--!strict
-- R02 (hud.sloty P4): the items the player has already seen, for the "new" ✽ mark on a backpack slot. Client only,
-- for this session (no save): everything the character carries when it loads is seen; an item that arrives later is
-- new until it is pointed at (hover, a tap) or the backpack it was shown in closes. A worn item is always seen, so
-- one taken off never comes back "new". UI/State feeds it (baseline on a snapshot or a new character, observe on an
-- equipment diff); slots read `isNew`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Types = require(ReplicatedStorage.Shared.Types)

local scope = Fusion.scoped(Fusion)
local seen: { [string]: boolean } = {}

local SeenItems = {
	-- bumped whenever the seen set grows (a slot's Computed reads it)
	Version = scope:Value(0),
}

local function bump()
	SeenItems.Version:set(Fusion.peek(SeenItems.Version) + 1)
end

-- Adds every item of a slot table (inventory / equipment); true when something was new.
local function addAll(list: any): boolean
	if type(list) ~= "table" then
		return false
	end
	local added = false
	for _, item in list do
		if type(item) == "table" and type(item.uid) == "string" and not seen[item.uid] then
			seen[item.uid] = true
			added = true
		end
	end
	return added
end

-- A snapshot or a new character: everything it carries and wears is seen.
function SeenItems.baseline(character: any)
	if type(character) ~= "table" then
		return
	end
	local a = addAll(character.inventory)
	local b = addAll(character.equipment)
	if a or b then
		bump()
	end
end

-- The equipment changed: what is worn is seen.
function SeenItems.observe(character: any)
	if type(character) == "table" and addAll(character.equipment) then
		bump()
	end
end

-- True while `item` has not been seen (reactive through Version).
function SeenItems.isNew(use: Fusion.Use, item: Types.ItemInstance?): boolean
	use(SeenItems.Version)
	return item ~= nil and not seen[item.uid]
end

function SeenItems.mark(item: Types.ItemInstance?)
	if item and not seen[item.uid] then
		seen[item.uid] = true
		bump()
	end
end

-- Every item of a slot table (the backpack a closing panel showed).
function SeenItems.markAll(list: any)
	if addAll(list) then
		bump()
	end
end

return SeenItems
