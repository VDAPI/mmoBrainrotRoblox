--!strict
-- Potions (DESIGN §9): three bar slots (hp / mana / energy) holding a chosen potion id, a shared cooldown
-- per kind (Logic/Potions.interval of the character level, S54) and drinking from the backpack. Cooldowns replicate
-- as state branch `potions` = { [kind] = server time when ready }.
-- S122: the Elixir of Wholeness (use.kind "fullElixir", DESIGN-17 §3) fits every bar slot and restores everything;
-- its own cooldown and daily limit are saved on the character (Logic/FullElixir), where it does not work is the one
-- list Logic/UseBlocks.LISTS.fullElixir asked through src/server/UseGuards. It never goes through `drink`.
-- S126: guards of the ordinary potions (AddGuard: ArenaService counts the potions of a ranked match) and the Drank
-- signal after every ordinary potion.
-- Owner 2026-11-10: an ordinary potion is drunk at full too (it is used up, starts its cooldown and restores nothing);
-- before, "You don't need that right now" refused it (S155 let only the tutorial's potion step through).
-- Audit R01 (mikstury P1, P2): the bar shows two slots (life and the class resource); a slot is a kind, an emptied
-- quality falls back to the nearest one carried (slotPotion).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Signal = require(ReplicatedStorage.Packages.Signal)

local Analytics = require(script.Parent.Parent.Analytics)
local Classes = require(Shared.Data.Classes)
local Config = require(Shared.Config)
local FullElixir = require(Shared.Logic.FullElixir)
local Items = require(Shared.Data.Items)
local Net = require(Shared.Net)
local Potions = require(Shared.Logic.Potions)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Types = require(Shared.Types)
local UseBlocks = require(Shared.Logic.UseBlocks)
local UseGuards = require(script.Parent.Parent.UseGuards)

local PotionService = {
	Name = "PotionService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"InventoryService",
		"ResourceService",
		"StatService",
		"StatusEffectService",
	},
	-- S126: (player, itemId) after an ordinary potion was drunk (never the Elixir of Wholeness)
	Drank = Signal.new(),
}

-- S126: a guard returns an error key to refuse an ordinary potion (checked after the level, before the cooldown).
export type Guard = (player: Player, def: Items.ItemDef) -> string?
local guards: { Guard } = {}

local PlayerStateService: any
local CharacterService: any
local InventoryService: any
local ResourceService: any
local StatService: any
local StatusEffectService: any

local KINDS: { [string]: boolean } = { hp = true, mana = true, energy = true }
local readyAt: { [Player]: { [string]: number } } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- Drinks the potion stack at `index`. Returns (ok, errorKey?). walka-E: `auto` = Auto Potions drank it (the client's
-- slot shows a small "A"); the client gets "PotionDrunk" (resource, restored, auto) for the sip's flash and number.
local function drink(player: Player, index: number, auto: boolean?): (boolean, string?, { [string]: any }?)
	local item = InventoryService.Get(player, index)
	local def = item and Items.get(item.id)
	local use = def and def.use
	if not item or not use or use.kind ~= "potion" or not use.resource then
		return false, "inventory.cannotUse"
	end
	local resource = use.resource :: "hp" | "mana" | "energy"
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	if ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	-- S87 (balance plan D3): Great potions from 45, Mighty from 70 (old stacks too: the definition decides)
	if not Potions.canDrink(def, character.level) then
		-- owner 2026-12-09: the refusal names the level needed and the player's own
		return false, "potion.error.level", { level = Potions.requiredLevel(def), have = character.level }
	end
	for _, guard in guards do
		local refused = guard(player, def :: Items.ItemDef)
		if refused then
			return false, refused
		end
	end
	local timers = readyAt[player] or {}
	readyAt[player] = timers
	local t = now()
	if (timers[resource] or 0) > t then
		return false, "potion.cooldown"
	end
	InventoryService.ConsumeAt(player, index)
	-- walka-E: a share of the pool (Logic/Potions.restore), not a flat amount; 2026-12-15 (audyt-spolecznosc P7):
	-- + potionHeal % (guild skill "healer")
	local amount = Potions.restore(def, ResourceService.Max(player, resource))
	-- Berserker (Bloodbath's drawback): HP potions heal less (StatusEffectService.HealTakenMul, 1 without the hook)
	if resource == "hp" then
		amount *= StatusEffectService.HealTakenMul(player)
	end
	local restored =
		ResourceService.Add(player, resource, Potions.restored(amount, StatService.GetValue(player, "potionHeal")))
	timers[resource] = t + Potions.interval(character.level)
	PlayerStateService.Set(player, { "potions", resource }, timers[resource])
	Net.Fire(player, "PotionDrunk", resource, math.floor(restored + 0.5), auto == true)
	QuestEvents.fire(player, "potion", nil)
	PotionService.Drank:Fire(player, item.id)
	return true, nil
end

-- S126: adds a guard of the ordinary potions (the first refusal wins).
function PotionService.AddGuard(guard: Guard)
	table.insert(guards, guard)
end

-- S122: drinks the Elixir of Wholeness at `index` (backpack or any bar slot). Place blocks first (UseGuards), then
-- the saved cooldown, the daily limit and "already full"; consuming, restoring and counting happen without a yield.
local function drinkFull(player: Player, index: number): (boolean, string?)
	local item = InventoryService.Get(player, index)
	local def = item and Items.get(item.id)
	if not item or not def or not def.use or def.use.kind ~= "fullElixir" then
		return false, "inventory.cannotUse"
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	-- a dead pool would be "missing" everything: the limited elixir would be used up for nothing
	if ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	local reason = UseGuards.first(player, UseBlocks.LISTS.fullElixir)
	if reason then
		return false, UseBlocks.key("fullElixir", reason)
	end
	local t = os.time()
	local state = character.fullElixir
	local ok, err = FullElixir.check(state, t, {
		hp = ResourceService.Missing(player, "hp"),
		mana = ResourceService.Missing(player, "mana"),
		energy = ResourceService.Missing(player, "energy"),
	})
	if not ok then
		return false, err
	end
	local counted = FullElixir.count(state, t)
	InventoryService.ConsumeAt(player, index)
	ResourceService.Restore(player)
	PlayerStateService.Set(player, { "character", "fullElixir" }, counted)
	-- no QuestEvents "potion": the elixir does not count for "drink a potion" objectives (DECYZJE S122)
	Net.Fire(
		player,
		"Toast",
		"fullElixir.used",
		{ left = FullElixir.leftToday(counted, t), max = Config.FullElixir.dailyLimit },
		"success"
	)
	Analytics.custom(player, "FullElixir", 1)
	return true, nil
end

-- Audit R01 (mikstury P2, owner 2026-12-15): the backpack index of the potion a bar slot `kind` drinks now. The slot's
-- own potion while the backpack has it; once it is gone, the nearest quality carried (Logic/Potions.fallback: lower
-- first, then higher), and the slot points to that one from now on (one toast, not one per press). The Elixir of
-- Wholeness in a slot is never replaced. Returns (index?, itemId?).
local function slotPotion(player: Player, character: Types.CharacterData, kind: string): (number?, string?)
	local itemId = (character.potionBar :: any)[kind]
	local index = itemId and InventoryService.Find(player, itemId)
	if index then
		return index, itemId
	end
	local def = itemId and Items.get(itemId)
	if def and def.use and def.use.kind == "fullElixir" then
		return nil, nil
	end
	local replacement = Potions.fallback(itemId, kind, character.level, function(id: string): boolean
		return InventoryService.Find(player, id) ~= nil
	end)
	if not replacement then
		return nil, nil
	end
	PlayerStateService.Set(player, { "character", "potionBar", kind }, replacement)
	if itemId then
		Net.Fire(player, "Toast", "potion.switched", {
			from = `@item.{itemId}.name`,
			to = `@item.{replacement}.name`,
		}, "info")
	end
	return InventoryService.Find(player, replacement), replacement
end

-- Hotkey / bar button: drinks the potion of the bar slot `kind` (`auto`: Auto Potions, see drink).
local function usePotion(player: Player, kind: string, auto: boolean?): (boolean, string?, { [string]: any }?)
	if not KINDS[kind] then
		return false, "error.badRequest"
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local index, itemId = slotPotion(player, character, kind)
	if not index or not itemId then
		return false, "potion.none"
	end
	local def = Items.get(itemId)
	if def and def.use and def.use.kind == "fullElixir" then
		return drinkFull(player, index)
	end
	return drink(player, index, auto)
end

-- S134d (Auto Potions): drinks the potion of the bar slot `kind` exactly like the key ("res" = the class resource,
-- Data/Classes.resource). The Elixir of Wholeness in a slot is skipped ("potion.none"): it is the limited premium
-- elixir of S122, never drunk by the service. Audit R01: an emptied quality falls back like the key (slotPotion).
function PotionService.DrinkKind(player: Player, kind: string): (boolean, string?, { [string]: any }?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local slot = kind
	if kind == "res" then
		local class = Classes.get(character.class)
		slot = if class then class.resource else "mana"
	end
	local itemId = (character.potionBar :: any)[slot]
	local def = itemId and Items.get(itemId)
	if def and def.use and def.use.kind == "fullElixir" then
		return false, "potion.none"
	end
	return usePotion(player, slot, true)
end

-- S134d: whether the bar slot `kind` ("hp", "mana", "energy", "res") has a potion to drink (Auto Hunt stops without HP
-- potions while Auto Potions drink them). The Elixir of Wholeness does not count. Audit R01: any quality the slot falls
-- back to counts (Logic/Potions.fallback), as the key would drink it.
function PotionService.HasPotion(player: Player, kind: string): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false
	end
	local slot = kind
	if kind == "res" then
		local class = Classes.get(character.class)
		slot = if class then class.resource else "mana"
	end
	local itemId = (character.potionBar :: any)[slot]
	local def = itemId and Items.get(itemId)
	if def and def.use and def.use.kind == "fullElixir" then
		return false
	end
	if itemId and InventoryService.Find(player, itemId) ~= nil then
		return true
	end
	return Potions.fallback(itemId, slot, character.level, function(id: string): boolean
		return InventoryService.Find(player, id) ~= nil
	end) ~= nil
end

local function setPotionSlot(player: Player, kind: string, itemId: string?): (boolean, string?)
	if not KINDS[kind] then
		return false, "error.badRequest"
	end
	-- S122: one rule for every slot (Potions.fitsSlot): the Elixir of Wholeness fits all three
	if itemId ~= nil and not Potions.fitsSlot(Items.get(itemId), kind) then
		return false, "error.badRequest"
	end
	if not PlayerStateService.GetCharacter(player) then
		return false, "error.wrongPhase"
	end
	PlayerStateService.Set(player, { "character", "potionBar", kind }, itemId)
	return true, nil
end

function PotionService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	InventoryService = registry.Get("InventoryService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	StatusEffectService = registry.Get("StatusEffectService")
	InventoryService.UseHandlers.potion = function(player: Player, index: number)
		return drink(player, index)
	end
	InventoryService.UseHandlers.fullElixir = function(player: Player, index: number)
		return drinkFull(player, index)
	end
end

function PotionService.Start()
	Net.Handle("UsePotion", function(player: Player, kind: string)
		return usePotion(player, kind)
	end)
	Net.Handle("SetPotionSlot", setPotionSlot)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		readyAt[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "potions" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		readyAt[player] = nil
	end)
end

return PotionService
