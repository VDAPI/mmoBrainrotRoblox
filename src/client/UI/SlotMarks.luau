--!strict
-- R02 (hud.sloty P4): the marks a slot reads from the character, so every window gives the same answer.
--   SlotMarks.better(use, item): the green ▲ "better than what you wear": the item can be equipped now and scores more
--     than the piece it would replace (Logic/ItemScore.isUpgrade with ItemScore.replaced, the same choice as the
--     tooltip's comparison and the "Better item" card); an empty slot counts as worse. Never on a worn item, another
--     class's item or an off-hand under a two-hander (ItemCompare.comparable).
--   SlotMarks.isNew(use, item): the ✽ "new" mark (UI/SeenItems).
-- One shared score context (class, level, leading path, worn weapon's pool) is rebuilt only when those change.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemCompare = require(ReplicatedStorage.Shared.Logic.ItemCompare)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local SeenItems = require(script.Parent.SeenItems)
local State = require(script.Parent.State)
local Types = require(ReplicatedStorage.Shared.Types)

local scope = Fusion.scoped(Fusion)
local equipment = State.Value({ "character", "equipment" })
local level = State.Value({ "character", "level" })
local classId = State.Value({ "character", "class" })
local path = State.Value({ "character", "path" })

local context = scope:Computed(function(use): ItemScore.Context
	use(equipment)
	use(level)
	use(classId)
	use(path)
	return ItemScore.contextFor(State.Get({ "character" }))
end)

local SlotMarks = {}

function SlotMarks.better(use: Fusion.Use, item: Types.ItemInstance?): boolean
	if not item then
		return false
	end
	local def = Items.get(item.id)
	if not def or not def.slot or def.category ~= "equipment" then
		return false
	end
	local ctx = use(context)
	local eq = use(equipment)
	if type(eq) ~= "table" or ctx.classId == "" or not ItemCompare.comparable(item, eq, ctx) then
		return false
	end
	for _, worn in eq do
		if type(worn) == "table" and worn.uid == item.uid then
			return false
		end
	end
	local lv = use(level)
	return ItemScore.isUpgrade(item, ItemScore.replaced(def, eq, ctx), ctx, if type(lv) == "number" then lv else 1)
end

function SlotMarks.isNew(use: Fusion.Use, item: Types.ItemInstance?): boolean
	return SeenItems.isNew(use, item)
end

return SlotMarks
