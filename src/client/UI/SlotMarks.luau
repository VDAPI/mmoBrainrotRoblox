--!strict
-- audyt-plecak2 (R01 sortowanie P2): the two marks on a backpack slot (Components/ItemSlot, "inv:*" slots only).
--   SlotMarks.isUpgrade(use, item)   green ▲: the item scores better than what it would replace (Logic/ItemScore, the
--                                    same test as the "Better item!" card; off with that card's "betterItem" option)
--   SlotMarks.isNew(use, uid)        gold dot: got since the player last looked at it (Logic/NewItems, client only,
--                                    never saved); SlotMarks.seen(uid) on hover / tap puts it out

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local NewItems = require(ReplicatedStorage.Shared.Logic.NewItems)
local State = require(script.Parent.State)
local Types = require(ReplicatedStorage.Shared.Types)

type ItemInstance = Types.ItemInstance

local SlotMarks = {}

local scope = Fusion.scoped(Fusion)

-- "New" items --------------------------------------------------------------------------------------------------------

local tracker = NewItems.new()
local fresh = scope:Value({} :: { [string]: boolean })

local inventory = State.Value({ "character", "inventory" })
local equipment = State.Value({ "character", "equipment" })
local deposit = State.Value({ "account", "deposit", "items" })
local characterId = State.Value({ "character", "id" })

local function uidsOf(items: any, out: { string })
	if type(items) ~= "table" then
		return
	end
	for _, item in items do
		if type(item) == "table" and type(item.uid) == "string" then
			table.insert(out, item.uid)
		end
	end
end

local function refresh()
	local owner = Fusion.peek(characterId)
	if type(owner) ~= "string" or owner == "" or not State.HasSnapshot() then
		return
	end
	local backpack, elsewhere = {}, {}
	uidsOf(Fusion.peek(inventory), backpack)
	uidsOf(Fusion.peek(equipment), elsewhere)
	uidsOf(Fusion.peek(deposit), elsewhere)
	if NewItems.update(tracker, owner, backpack, elsewhere) then
		fresh:set(tracker.fresh)
	end
end

for _, value in { inventory, equipment, deposit, characterId } do
	scope:Observer(value):onChange(refresh)
end
refresh()

function SlotMarks.isNew(use: Fusion.Use, uid: string?): boolean
	return uid ~= nil and use(fresh)[uid] == true
end

function SlotMarks.seen(uid: string?)
	if uid and NewItems.seen(tracker, uid) then
		fresh:set(tracker.fresh)
	end
end

-- UI review 2: the backpack was open and closed again: everything in it has been seen, the next star is a new item's.
function SlotMarks.seenAll()
	if next(tracker.fresh) ~= nil then
		tracker.fresh = {}
		fresh:set(tracker.fresh)
	end
end

-- Upgrades -----------------------------------------------------------------------------------------------------------

local level = State.Value({ "character", "level" })
local class = State.Value({ "character", "class" })
local path = State.Value({ "character", "path" })
local betterItem = State.Value({ "account", "settings", "betterItem" })

-- What the answer depends on besides the item, as one string: the worn items (uid and "+N"), level, class, leading
-- path and weapon pool (the state tables change in place, so their references say nothing). Each item's answer is kept
-- while it stays the same (one score per item, not per redraw).
local function fingerprint(worn: any, ctx: ItemScore.Context): string
	local parts = { tostring(ctx.level), ctx.classId, ctx.pathId or "", ctx.poolId or "" }
	if type(worn) == "table" then
		for _, slot in Items.equipmentSlots do
			local item = worn[slot]
			table.insert(parts, if type(item) == "table" then `{item.uid}+{item.up}` else "-")
		end
	end
	return table.concat(parts, "|")
end

type Hit = { key: string, upgrade: boolean }
local cache: { [ItemInstance]: Hit } = setmetatable({}, { __mode = "k" }) :: any

function SlotMarks.isUpgrade(use: Fusion.Use, item: ItemInstance?): boolean
	-- subscribe to everything the answer depends on
	local worn = use(equipment)
	use(level)
	use(class)
	use(path)
	if use(betterItem) == false or not item then
		return false
	end
	local def = Items.get(item.id)
	if not def or def.category ~= "equipment" or not def.slot or def.slot == "backpack" then
		return false
	end
	local ctx = ItemScore.contextFor(State.Get({ "character" }))
	if ctx.classId == "" then
		return false
	end
	local key = `{fingerprint(worn, ctx)}|{item.up}`
	local hit = cache[item]
	if hit and hit.key == key then
		return hit.upgrade
	end
	local wearing = if type(worn) == "table" then worn else {}
	local current = ItemScore.replaced(def, wearing, ctx)
	local upgrade = not ItemScore.blocked(def, wearing) and ItemScore.isUpgrade(item, current, ctx, ctx.level or 1)
	cache[item] = { key = key, upgrade = upgrade }
	return upgrade
end

return SlotMarks
