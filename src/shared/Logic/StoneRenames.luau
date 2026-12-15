--!strict
-- Owner 2026-12-15 (audit R01 teleporty P2, "from 14 stones to 4"): the dungeon stones are gone; a boss dungeon's
-- entrance is a place of the Stone of Travel (Logic/StonePlaces DUNGEON on its cave). Every old copy turns into the new
-- stone 1:1, keeping its count, uid, binding, lock and rest (`cd`):
--   stone_dungeon, stone_dungeon_<region>              -> stone_map (the Stone of Travel; picks its place on each use)
--   stone_dungeon_<region>_perm                        -> stone_map_perm set to that dungeon's entrance
--   stone_dungeon_perm set to a region (`at`)          -> stone_map_perm set to that dungeon's entrance
--   stone_dungeon_perm not set yet                     -> stone_map_perm not set yet
-- Pure and idempotent. AccountSchema.migrate runs it on every load (backpack, deposit, side quest choices), Logic/Mail
-- and AuctionService when they read their stores, and Logic/Inventory.add on everything that comes into a backpack or
-- the deposit (the guild vault, a trade), so no old id ever lands anywhere.

local Maps = require("../Data/Maps")
local StonePlaces = require("./StonePlaces")

local StoneRenames = {}

-- The boss cave holding the entrance of `region`'s dungeon.
local function caveOf(region: string): string?
	for _, map in Maps.byId do
		if map.dungeonRegion == region and map.dungeonEntrance then
			return map.id
		end
	end
	return nil
end

-- The dungeon region an old stone id points to ("" = any dungeon) and whether it was everlasting; nil for other ids.
local function parse(id: string): (string?, boolean)
	local perm = string.sub(id, -5) == "_perm"
	local base = if perm then string.sub(id, 1, -6) else id
	if base == "stone_dungeon" then
		return "", perm
	end
	local region = string.match(base, "^stone_dungeon_(%a+)$")
	return region, perm
end

-- Whether `id` is an old dungeon stone.
function StoneRenames.isOld(id: string): boolean
	return (parse(id)) ~= nil
end

-- The boss cave an old stone leads to (its fixed region, or the region an everlasting one was set to), for the
-- migration to count it as visited (the Stone of Travel goes only to visited maps, the dungeon stones went anywhere).
function StoneRenames.caveOf(item: any): string?
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return nil
	end
	local region, perm = parse(item.id)
	if region == "" and perm and type(item.at) == "string" then
		region = item.at
	end
	return if region and region ~= "" then caveOf(region) else nil
end

-- Turns an old dungeon stone into the new one in place. True when it changed.
function StoneRenames.apply(item: any): boolean
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return false
	end
	local region, perm = parse(item.id)
	if region == nil then
		return false
	end
	if not perm then
		item.id = "stone_map"
		item.at, item.pl, item.sp = nil, nil, nil
		return true
	end
	if region == "" then
		region = if type(item.at) == "string" then item.at else nil
	end
	local cave = if region then caveOf(region) else nil
	item.id = "stone_map_perm"
	item.sp = nil
	if cave then
		item.at, item.pl = cave, StonePlaces.DUNGEON
	else
		item.at, item.pl = nil, nil
	end
	return true
end

-- The item as it should be stored: itself, or a renamed copy (never changes the table it was given).
function StoneRenames.renamed<T>(item: T): T
	local raw: any = item
	if type(raw) ~= "table" or type(raw.id) ~= "string" or not StoneRenames.isOld(raw.id) then
		return item
	end
	local copy: any = table.clone(raw)
	StoneRenames.apply(copy)
	return copy :: T
end

-- Every item of a list (a slot map) in place; the number changed.
function StoneRenames.applyAll(items: any): number
	if type(items) ~= "table" then
		return 0
	end
	local n = 0
	for _, item in items do
		if StoneRenames.apply(item) then
			n += 1
		end
	end
	return n
end

return StoneRenames
