--!strict
-- Equipping (DESIGN §5.1, §5.6, §5.7). Validates level and class, handles rings (ring1/ring2), two-handed
-- weapons (they push the off-hand back into the backpack), backpack swaps (only when everything fits) and
-- binding on equip. Plugs equipment into StatService (modifier source + weapon provider), exposes legendary
-- effect totals (hooks) and shows the weapon and off-hand on the character (placeholder parts, Data/WeaponLooks, or
-- the owner's real models from ReplicatedStorage.Assets.Weapons, S52).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Binding = require(Shared.Logic.Binding)
local GearPower = require(Shared.Logic.GearPower)
local Inventory = require(Shared.Logic.Inventory)
local ItemRoll = require(Shared.Logic.ItemRoll)
local ItemScore = require(Shared.Logic.ItemScore)
local Items = require(Shared.Data.Items)
local Net = require(Shared.Net)
local Paths = require(Shared.Logic.Paths)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Rarities = require(Shared.Data.Rarities)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)
local WeaponBuild = require(Shared.Util.WeaponBuild)
local WeaponLooks = require(Shared.Data.WeaponLooks)
local WornLight = require(Shared.Util.WornLight)

type ItemInstance = Types.ItemInstance

local EquipmentService = {
	Name = "EquipmentService",
	Deps = { "PlayerStateService", "CharacterService", "InventoryService", "StatService" },
	-- (player, slot) after an equipment slot changed.
	Changed = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any
local InventoryService: any
local StatService: any

local hookCache: { [Player]: { [string]: number } } = {}

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

-- Sum of legendary effects from equipped items, e.g. { bossDamage = 8, doubleAttack = 5 }.
function EquipmentService.GetHooks(player: Player): { [string]: number }
	local cached = hookCache[player]
	if cached then
		return cached
	end
	local hooks: { [string]: number } = {}
	local char = character(player)
	if not char then
		return hooks -- not cached: a late read (DoT tick after leaving) must not pin the player or a stale {}
	end
	for slot, item in char.equipment do
		if slot ~= "backpack" then
			for hook, value in ItemRoll.itemStats(item).hooks do
				hooks[hook] = (hooks[hook] or 0) + value
			end
		end
	end
	hookCache[player] = hooks
	return hooks
end

function EquipmentService.GetHook(player: Player, hook: string): number
	return EquipmentService.GetHooks(player)[hook] or 0
end

-- S134j: drops the hook sum after an equipped item changed in place (blacksmith upgrade or reroll).
function EquipmentService.InvalidateHooks(player: Player)
	hookCache[player] = nil
end

-- Weapon visuals ------------------------------------------------------------------------------------------

local HELD_NAMES = { weapon = "VaelthornWeapon", offhand = "VaelthornOffhand" }

-- S52 /weaponpreview: a look shown in the hand without an item, until the next equipment change or respawn.
local previews: { [Player]: { slot: string, def: Items.ItemDef, rarity: number } } = {}
-- Owner 2026-12-10: the fishing rod in the hand (FishingService) puts the weapon and the off-hand away until it goes.
local stowed: { [Player]: boolean } = {}

-- Builds the held model of `slot`. S22: the main part carries Attachments "VaelthornGrip" (the palm) and
-- "VaelthornTip" (the farthest point) and the attribute "WeaponType" for the client's attack animation (trail
-- between them, arrows from the grip of a bow, bolts from the tip of a wand). S52: a real model of the item (or of
-- the nearest lower tier of its type) replaces the Part look; names, attributes and the glow stay the same.
local function updateHeldModel(player: Player, slot: "weapon" | "offhand")
	local model = player.Character
	if not model then
		return
	end
	local name = HELD_NAMES[slot]
	local old = model:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	if stowed[player] then
		return
	end
	local char = character(player)
	local item = char and (char.equipment :: any)[slot] :: ItemInstance?
	local def = item and Items.get(item.id)
	local rarity = item and item.rarity
	local preview = previews[player]
	if preview and preview.slot == slot then
		def, rarity = preview.def, preview.rarity
	end
	if not def or not rarity then
		return
	end
	-- S110: the build itself lives in Util/WeaponBuild (AnimLab mannequins use it too)
	local accent = Color3.fromHex(Rarities.get(rarity).hex)
	local held = WeaponBuild.attach(model, def.type, accent, name, def, rarity)
	if held and Rarities.get(rarity).valuable then
		local light = Instance.new("PointLight")
		light.Color = accent
		light.Range = 6
		light.Brightness = 1
		WornLight.mark(light, "weapon")
		light.Parent = held
	end
end

-- S132: builds the held models again (CosmeticService after Humanoid:ApplyDescription changed the character).
function EquipmentService.RefreshHeld(player: Player)
	updateHeldModel(player, "weapon")
	updateHeldModel(player, "offhand")
end

-- Owner 2026-12-10 (FishingService): `true` takes the held weapon and off-hand out of the hands (the fishing rod is
-- there), `false` builds them again. Only the looks: the equipment and its stats stay. `quiet` only forgets the flag
-- (the character is leaving; the next one builds its weapon as always).
function EquipmentService.SetStowed(player: Player, value: boolean, quiet: boolean?)
	if (stowed[player] == true) == value then
		return
	end
	if value then
		stowed[player] = true
	else
		stowed[player] = nil
	end
	if not quiet then
		EquipmentService.RefreshHeld(player)
	end
end

-- Which real model an item shows and its source part, or nil (Part look); S110: Util/WeaponBuild.modelFor.
function EquipmentService.ModelFor(def: Items.ItemDef): (string?, BasePart?)
	return WeaponBuild.modelFor(def)
end

local function updateWeaponModel(player: Player)
	updateHeldModel(player, "weapon")
	updateHeldModel(player, "offhand")
end

-- S52 /weaponpreview: shows the look of `def` (a held type) in the right slot of the hand without an item. Returns
-- the slot and the real model it uses (nil = Part look); nil slot when the type is not held.
function EquipmentService.Preview(player: Player, def: Items.ItemDef, rarity: number?): (string?, string?)
	if not WeaponLooks.get(def.type) then
		return nil, nil
	end
	local slot: "weapon" | "offhand" = if def.slot == "offhand" then "offhand" else "weapon"
	previews[player] = { slot = slot, def = def, rarity = rarity or Rarities.COMMON }
	updateHeldModel(player, slot)
	return slot, (EquipmentService.ModelFor(def))
end

-- Equip / unequip -----------------------------------------------------------------------------------------

local function changed(player: Player, slots: { string })
	local char = character(player)
	if not char then
		return
	end
	for _, slot in slots do
		PlayerStateService.Set(player, { "character", "equipment", slot }, char.equipment[slot])
		EquipmentService.Changed:Fire(player, slot)
	end
	hookCache[player] = nil
	StatService.Invalidate(player)
	-- Any equipment change ends a /weaponpreview (S52).
	local hadPreview = previews[player] ~= nil
	previews[player] = nil
	if hadPreview or table.find(slots, "weapon") or table.find(slots, "offhand") then
		updateWeaponModel(player)
	end
end

-- Owner 2026-12-09: the level refusal names the level needed and the player's own ({ level, have } for the text).
local function canUse(
	char: Types.CharacterData,
	def: Items.ItemDef,
	item: ItemInstance
): (boolean, string?, { [string]: any }?)
	local required = ItemRoll.requiredLevel(item)
	if char.level < required then
		return false, "equip.error.level", { level = required, have = char.level }
	end
	if def.classes and not table.find(def.classes, char.class) then
		return false, "equip.error.class", nil
	end
	return true, nil, nil
end

local function resolveSlot(char: Types.CharacterData, def: Items.ItemDef, requested: string?): string?
	local group = def.slot
	if not group then
		return nil
	end
	if group == "ring" then
		if requested == "ring1" or requested == "ring2" then
			return requested
		end
		if char.equipment.ring1 == nil then
			return "ring1"
		elseif char.equipment.ring2 == nil then
			return "ring2"
		end
		return "ring1"
	end
	if requested ~= nil and requested ~= group then
		return nil
	end
	return group
end

function EquipmentService.Equip(
	player: Player,
	index: number,
	requested: string?
): (boolean, string?, { [string]: any }?)
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local key = tostring(index)
	local item = char.inventory[key]
	local def = item and Items.get(item.id)
	if not item then
		return false, "error.stale" -- W28: the click before already took it (silent on the client)
	end
	if not def or not def.slot then
		return false, "equip.error.slot"
	end
	local ok, err, errArgs = canUse(char, def, item)
	if not ok then
		return false, err, errArgs
	end
	local slot = resolveSlot(char, def, requested)
	if not slot then
		return false, "equip.error.slot"
	end
	local equipment = char.equipment
	local inventory = char.inventory
	local capacity = InventoryService.CapacityOf(char, player)

	-- Off-hand is blocked by a two-handed weapon.
	if slot == "offhand" then
		local weapon = equipment.weapon
		local weaponDef = weapon and Items.get(weapon.id)
		if weaponDef and weaponDef.weapon and weaponDef.weapon.twoHanded then
			return false, "equip.error.twoHanded"
		end
	end

	-- Backpacks: the current contents (plus the old backpack) must fit the new capacity.
	if slot == "backpack" then
		-- S121: Logic/Inventory.capacityOf (with Merchant's Pockets)
		local newCapacity = InventoryService.CapacityFor(player, def.id)
		local used = Inventory.used(inventory) -- the new backpack leaves, the old one takes its place
		if used > newCapacity then
			return false, "equip.error.backpackFit"
		end
		local old = equipment.backpack
		inventory[key] = nil
		equipment.backpack = item
		Binding.onEquip(item, def) -- owner 2026-10-31: ordinary backpacks never bind (Logic/Binding)
		if old then
			inventory[key] = old
			-- S121: a backpack equipped from an overflow slot never leaves the old one in the overflow (the used
			-- count fits newCapacity, so a slot is free there)
			if index > newCapacity then
				local free = Inventory.firstFree(inventory, newCapacity)
				if free then
					inventory[key] = nil
					inventory[tostring(free)] = old
				end
			end
		end
		if newCapacity < capacity then
			Inventory.compact(inventory, newCapacity)
		end
		InventoryService.SyncAll(player)
		changed(player, { "backpack" })
		-- owner 2026-10-23: a backpack counts for "equip an item" (gearUp hands one out on accept)
		QuestEvents.fire(player, "equip", { rarity = item.rarity })
		return true, nil
	end

	-- A two-handed weapon pushes the off-hand into the backpack.
	local touched = { slot }
	local offhandToStore: ItemInstance? = nil
	if slot == "weapon" and def.weapon and def.weapon.twoHanded and equipment.offhand then
		offhandToStore = equipment.offhand
	end

	-- S121: equipping from an overflow slot never puts anything back into the overflow.
	local fromOverflow = index > capacity
	if fromOverflow then
		local needed = (if equipment[slot] then 1 else 0) + (if offhandToStore then 1 else 0)
		if Inventory.freeSlots(inventory, capacity) < needed then
			return false, "equip.error.full"
		end
	end
	local previous = equipment[slot]
	inventory[key] = previous -- swap (nil when the slot was empty)
	if fromOverflow and previous then
		local free = Inventory.firstFree(inventory, capacity) :: number
		inventory[key] = nil
		InventoryService.SetSlot(player, free, previous)
	end
	if offhandToStore then
		local free = if inventory[key] == nil and not fromOverflow
			then index
			else Inventory.firstFree(inventory, capacity)
		if not free then
			inventory[key] = item -- undo
			return false, "equip.error.full"
		end
		inventory[tostring(free)] = offhandToStore :: ItemInstance
		(equipment :: any).offhand = nil
		table.insert(touched, "offhand")
		InventoryService.SetSlot(player, free, offhandToStore)
	end
	Binding.onEquip(item, def) -- bind on equip (DESIGN §5.6, Logic/Binding)
	-- 2026-12-28: a weaker item put on over a better one is no "new item" of a quest
	local context = ItemScore.contextFor(char)
	local worse = previous ~= nil and ItemScore.score(item, context) < ItemScore.score(previous, context)
	equipment[slot] = item
	InventoryService.SetSlot(player, index, inventory[key])
	changed(player, touched)
	QuestEvents.fire(player, "equip", { rarity = item.rarity, worse = worse })
	return true, nil
end

function EquipmentService.Unequip(player: Player, slot: string, targetIndex: number?): (boolean, string?)
	-- audit przedmioty-ekwipunek P8: taking off waits for the trade like equipping and the ring swap
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if slot == "backpack" then
		return false, "equip.error.backpackSlot"
	end
	if Items.slotGroup[slot] == nil then
		return false, "error.badRequest"
	end
	local item = char.equipment[slot]
	if not item then
		-- W28: already off (a second click on the same slot): the state already matches
		return true, nil
	end
	local capacity = InventoryService.CapacityOf(char, player)
	local index: number? = nil
	if
		targetIndex
		and targetIndex >= 1
		and targetIndex <= capacity
		and char.inventory[tostring(targetIndex)] == nil
	then
		index = targetIndex
	else
		index = Inventory.firstFree(char.inventory, capacity)
	end
	if not index then
		return false, "equip.error.full"
	end
	char.equipment[slot] = nil
	InventoryService.SetSlot(player, index, item)
	changed(player, { slot })
	return true, nil
end

-- Swaps the two ring slots (S29: dragging a ring onto the other ring slot). Either may be empty.
function EquipmentService.SwapRings(player: Player): (boolean, string?)
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local equipment = char.equipment :: any
	if equipment.ring1 == nil and equipment.ring2 == nil then
		return true, nil -- W28: nothing to swap, nothing changes
	end
	equipment.ring1, equipment.ring2 = equipment.ring2, equipment.ring1
	changed(player, { "ring1", "ring2" })
	return true, nil
end

-- Audit przedmioty-ekwipunek P7 (owner 2026-12-15: "build sets take the weapon and the off-hand"): after a build set
-- switch (PathService) the weapon and the off-hand the set remembers (item uids, Logic/Paths `gear`) go on again when
-- they are in the backpack, the weapon first (a two-hander puts the off-hand away by itself). Only puts on: a
-- remembered item that is gone, or a free hand, changes nothing. Every equip goes through Equip (level, class, trade).
function EquipmentService.EquipGear(player: Player, gear: { weapon: string?, offhand: string? }?)
	if not gear then
		return
	end
	for _, slot in { "weapon", "offhand" } do
		local uid = (gear :: any)[slot]
		local char = character(player)
		if type(uid) ~= "string" or not char then
			continue
		end
		local worn = (char.equipment :: any)[slot]
		if worn and worn.uid == uid then
			continue
		end
		for key, item in char.inventory do
			local index = tonumber(key)
			if item.uid == uid and index then
				EquipmentService.Equip(player, index, slot)
				break
			end
		end
	end
end

-- StatService plug-ins ------------------------------------------------------------------------------------

-- Audit przedmioty-ekwipunek P2: the sums live in Logic/GearPower, so the backpack window's power bar adds the same.
local function modifierSource(_player: Player, char: Types.CharacterData)
	return GearPower.source(char.equipment)
end

local function weaponProvider(
	_player: Player,
	char: Types.CharacterData
): { dmg: number, mdmg: number, speed: number, ranged: boolean, element: string? }?
	return GearPower.weapon(char.equipment)
end

-- S57 (ROZWOJ 2.8): base types in the weapon and off-hand slots, for the path weapon rules (Logic/Paths.weaponOk).
function EquipmentService.WeaponTypes(player: Player): Paths.WeaponTypes
	local char = character(player)
	if not char then
		return {}
	end
	return Paths.weaponTypesOf(char.equipment)
end

function EquipmentService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	InventoryService = registry.Get("InventoryService")
	StatService = registry.Get("StatService")
	StatService.RegisterModifierSource("equipment", modifierSource)
	StatService.SetWeaponProvider(weaponProvider)
	StatService.SetHooksProvider(EquipmentService.GetHooks) -- audyt postac-okno P5: the character power
end

function EquipmentService.Start()
	Net.Handle("EquipItem", function(player: Player, index: number, slot: string?)
		return EquipmentService.Equip(player, index, slot)
	end)
	Net.Handle("UnequipItem", function(player: Player, slot: string, index: number?)
		return EquipmentService.Unequip(player, slot, index)
	end)
	Net.Handle("SwapRings", function(player: Player)
		return EquipmentService.SwapRings(player)
	end)
	CharacterService.ModelSpawned:Connect(function(player: Player)
		previews[player] = nil
		stowed[player] = nil -- a new body holds no rod (FishingService forgets it too)
		updateWeaponModel(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		hookCache[player] = nil
		previews[player] = nil
		stowed[player] = nil
	end)
	-- S134g: once after migration 10 converted a Legendary / Mythic of the account: one toast in the world, then the
	-- flag is cleared (no remote: the server shows it and forgets it)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		task.delay(4, function()
			if not PlayerStateService.HasState(player) then
				return
			end
			if PlayerStateService.Get(player, { "account", "legendRework" }) ~= true then
				return
			end
			PlayerStateService.Set(player, { "account", "legendRework" }, false)
			Net.Fire(player, "Toast", "items.toast.legendRework", nil, "info")
		end)
	end)
end

return EquipmentService
