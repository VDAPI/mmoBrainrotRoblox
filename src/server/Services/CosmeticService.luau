--!strict
-- Cosmetics on characters (DESIGN §22): the account's equipped outfit, aura, trail and weapon effect are
-- applied to every spawned character model (Util/CosmeticLook; re-applied when the weapon model changes),
-- and the equipped pet is spawned in Workspace.VaelthornPets with attribute OwnerId. Pets are anchored
-- and never move on the server; every client moves all pets smoothly behind their owners (PetController).
-- S97: Grant (boss drops, quest rewards) and the mount skin slot ("mountskin": nothing on the character, the ridden
-- mount is rebuilt through MountService.RefreshLook; MountService depends on this service, so it is taken lazily).
-- S121: saved looks (Garderoba+, DESIGN-17 §2): account.outfits is an array 1..n without holes; OutfitSave stores the
-- current look, OutfitWear puts on what the account still owns (Logic/Premium.outfitLooks). Products.OUTFITS_FREE
-- looks without the pass, OUTFITS_PLUS with it; looks above the limit stay saved but cannot be worn.
-- S123 (DESIGN-17 §4): dye, frame and levelup slots in account.cosmetics.equipped like the outfit; the
-- dye recolours the worn outfit. The frame and level-up effect are mirrored as player attributes
-- CosmeticFrame, CosmeticLevelUp (on the Player, so they outlive respawns and exist before the first
-- model) for the HUD portrait and the level-up effect of every client (chat frames removed 2026-12-12/15). Emotes and titles have
-- no slot (EmoteService, SetTitle). A bought title owned or taken refreshes the shown title (TitleService, taken lazily:
-- it is never needed during Init).
-- S132 (DESIGN-17 §9a): class looks. The character spawns from a HumanoidDescription this service gives
-- CharacterService (SetDescriptionProvider): standard R15, the class look (face, skin, hair of character.look, the
-- class outfit of account.cosmetics.classOutfits[class]) or the player's Roblox avatar in standard proportions
-- (settings.robloxAvatar; the avatar's description cached per player). The procedural look is drawn over it
-- (Util/AvatarBuild, the dye already in Logic/CharacterLook.resolve); RefreshAppearance re-applies the description only
-- when a catalog id or the mode changed (model attribute VaelthornLookKey). SetCharacterLook: the free change, then gold
-- at the barber. Class outfits of a quest (GrantQuestOutfits) and of a boss win (GrantBossWin), given back on entering
-- the world when the save proves them. The mannequin of the client previews (ReplicatedStorage.VaelthornMannequin).
-- 2026-12-22: the worn light (slot equipped.light, next to the aura; Data/CosmeticLights): owned, equipped and drawn the
-- way the aura is.
-- Catalog clothing 2026-11-01: the dev try-on (/trylook, Logic/TryLook) keeps a trial per player for the session,
-- worn over the look through every respawn until it is cleared.

local Players = game:GetService("Players")
local InsertService = game:GetService("InsertService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local AvatarBuild = require(Shared.Util.AvatarBuild)
local BodyB = require(Shared.Util.BodyB)
local BodyLooks = require(Shared.Data.BodyLooks)
local CharacterLook = require(Shared.Logic.CharacterLook)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local ClassLooks = require(Shared.Data.ClassLooks)
local CosmeticLook = require(Shared.Util.CosmeticLook)
local Cosmetics = require(Shared.Data.Cosmetics)
local MountData = require(Shared.Data.Mounts)
local Log = require(Shared.Util.Log)
local LookBuild = require(Shared.Util.LookBuild)
local Lure = require(Shared.Logic.Lure)
local Net = require(Shared.Net)
local PetBonuses = require(Shared.Data.PetBonuses)
local PetProgress = require(Shared.Logic.PetProgress)
local Premium = require(Shared.Logic.Premium)
local Quests = require(Shared.Data.Quests)
local Types = require(Shared.Types)

local log = Log.new("CosmeticService")

local CosmeticService = {
	Name = "CosmeticService",
	-- S121: Garderoba+ (MonetizationService); S132: the barber (NpcService depends only on WorldService)
	-- owner 2026-12-09: the pet's two small bonuses (StatService modifier source "pet")
	Deps = {
		"DataService",
		"PlayerStateService",
		"CharacterService",
		"MonetizationService",
		"NpcService",
		"StatService",
	},
}

local DataService: any
local PlayerStateService: any
local CharacterService: any
local MonetizationService: any
local NpcService: any
local StatService: any
local Registry: any
local MountService: any
local TitleService: any
local EquipmentService: any

-- Lazy: MountService depends on this service (RollBossDrop), so a Deps entry here would be a cycle. Never call during
-- Init.
local function mountService(): any
	MountService = MountService or Registry.Get("MountService")
	return MountService
end

-- Lazy (S123): TitleService -> PathService pulls in many services; only a bought title needs it, never during Init.
local function titleService(): any
	TitleService = TitleService or Registry.Get("TitleService")
	return TitleService
end

-- Lazy (S132): the held models again after Humanoid:ApplyDescription (EquipmentService depends on CharacterService and
-- the item services; taken during play only).
local function equipmentService(): any
	EquipmentService = EquipmentService or Registry.Get("EquipmentService")
	return EquipmentService
end

-- S123: equipped slots mirrored as player attributes (nil = none).
local ATTRIBUTES: { [string]: string } = {
	frame = "CosmeticFrame",
	levelup = "CosmeticLevelUp",
}

local petFolder: Folder
local pets: { [Player]: Model } = {}
-- owner 2026-12-15: a ranked match turns the pet's stats off (PetService.SetSuspended)
local petSuspended: { [Player]: boolean } = {}
local modelWatch: { [Player]: { RBXScriptConnection } } = {}

-- S132: the model attribute with the look key (mode + catalog ids) of the description the model wears.
local LOOK_KEY = AvatarBuild.LOOK_KEY
-- the player's own description (false = Roblox refused it: the class look until the next attempt)
local avatars: { [Player]: HumanoidDescription | false } = {}
local fetching: { [Player]: boolean } = {}
local spawnKey: { [Player]: string } = {}
local busy: { [Player]: boolean } = {}
local again: { [Player]: boolean } = {}
-- dev try-on (/trylook): the trial worn over the look
local trials: { [Player]: CharacterLook.Trial? } = {}

local function account(player: Player): Types.AccountData?
	return DataService.GetData(player)
end

-- A Roblox method by its new name (…Async) or its old one; nil when neither exists. Verify the Async variant in the
-- Roblox documentation (the old names are deprecated, not removed).
local function method(object: Instance, asyncName: string, oldName: string): ((...any) -> ...any)?
	for _, name in { asyncName, oldName } do
		local ok, fn = pcall(function()
			return (object :: any)[name]
		end)
		if ok and type(fn) == "function" then
			return fn
		end
	end
	return nil
end

local function removePet(player: Player)
	local pet = pets[player]
	pets[player] = nil
	if pet then
		pet:Destroy()
	end
end

local function spawnPet(player: Player)
	removePet(player)
	-- owner 2026-12-09: the pet out (or none now) gives its bonuses (the "pet" modifier source)
	StatService.Invalidate(player)
	local data = account(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local id = data and data.pets.equipped
	if not id or not root then
		return
	end
	local pet = CosmeticLook.buildPet(id)
	if not pet then
		return
	end
	pet.Name = `Pet_{player.UserId}`
	pet:SetAttribute("OwnerId", player.UserId)
	pet:SetAttribute("PetId", id)
	pet.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	pet:PivotTo(root.CFrame * CFrame.new(2.5, 0, 2.5))
	pet.Parent = petFolder
	pets[player] = pet
end

local function publishAttributes(player: Player)
	local data = account(player)
	for kind, attribute in ATTRIBUTES do
		local id = data and data.cosmetics.equipped[kind]
		local def = if type(id) == "string" then Cosmetics.get(id) else nil
		player:SetAttribute(attribute, if def and def.kind == kind then def.id else nil)
	end
end

-- S132: the player's own HumanoidDescription (cached; yields on the first call). Nil when Roblox refused it.
local function avatarOf(player: Player): HumanoidDescription?
	local cached = avatars[player]
	if cached == false then
		return nil
	elseif cached ~= nil then
		return cached :: HumanoidDescription
	end
	if fetching[player] then
		while fetching[player] and player.Parent do
			task.wait(0.1)
		end
		local now = avatars[player]
		return if now == false or now == nil then nil else now :: HumanoidDescription
	end
	fetching[player] = true
	local fetch = method(Players, "GetHumanoidDescriptionFromUserIdAsync", "GetHumanoidDescriptionFromUserId")
	local ok, result = false, nil :: any
	if fetch then
		ok, result = pcall(fetch, Players, player.UserId)
	end
	fetching[player] = nil
	if not player.Parent then
		return nil
	end
	if ok and typeof(result) == "Instance" and result:IsA("HumanoidDescription") then
		avatars[player] = result
		return result
	end
	log:warn("no avatar description for %s (%s): class look", player.Name, tostring(result))
	avatars[player] = false
	return nil
end

-- S132: the look of the active character (`char`: the one being spawned). With the avatar switched on and the avatar's
-- description known, avatar mode; otherwise the class look.
local function specOf(player: Player, char: Types.CharacterData?): CharacterLook.LookSpec?
	local data = account(player)
	local c: Types.CharacterData? = char or PlayerStateService.GetCharacter(player)
	if not data or not c then
		return nil
	end
	local cached = avatars[player]
	local avatar = data.settings.robloxAvatar == true and cached ~= nil and cached ~= false
	return CharacterLook.resolve({
		classId = c.class,
		look = c.look,
		outfitId = CharacterLook.outfitOf(data, c.class, CharacterLook.fitOf(c.look)),
		dye = data.cosmetics.equipped.dye,
		robloxAvatar = avatar,
		lure = Lure.active(data.lure, os.time()),
		trial = trials[player],
	})
end

local function keyOf(spec: CharacterLook.LookSpec): string
	return CharacterLook.lookKey(spec)
end

-- S132: the description of the active character (fetches the avatar's first when the switch is on; may yield).
local function describe(player: Player, char: Types.CharacterData?): (HumanoidDescription?, CharacterLook.LookSpec?)
	local data = account(player)
	if data and data.settings.robloxAvatar == true then
		avatarOf(player)
	end
	local spec = specOf(player, char)
	if not spec then
		return nil, nil
	end
	local base = if spec.mode == "avatar" then avatarOf(player) else nil
	local ok, description = pcall(AvatarBuild.description, spec, base)
	if not ok then
		log:warn("description for %s failed: %s", player.Name, tostring(description))
		return nil, spec
	end
	return description, spec
end

local function applyLook(player: Player)
	publishAttributes(player)
	local data = account(player)
	local model = player.Character
	local spec = specOf(player)
	if not data or not model or not spec then
		return
	end
	-- owner 2026-12-16 (postac R02): body B on, off or rescaled sets a new HipHeight (Util/BodyB); a rider gets off
	-- first and on again over it (the S97 RefreshLook way), so the mount keeps the new height under it
	local mounts = mountService()
	local riding = (BodyB.worn(model) or (spec.mode == "class" and BodyB.ready(spec.bodyB))) and mounts.IsRiding(player)
	if riding then
		mounts.Dismount(player, "look")
	end
	-- S132: the class look (outfit and dye are in the spec), then the effects as before; never applyOutfit / applyDye
	local hand = model:FindFirstChild("RightHand")
	AvatarBuild.applyProcedural(model, spec)
	-- 2026-12-25: another body (body B on or off, a man's or a woman's) took the held models with the old hands
	if hand ~= model:FindFirstChild("RightHand") and player.Character == model then
		equipmentService().RefreshHeld(player)
	end
	if riding and player.Character == model then
		mounts.Ride(player, true)
	end
	CosmeticLook.applyEffects(model, data.cosmetics.equipped)
	-- the Cloak of Luring follows the outfit (its cape went with the old look, its fit depends on the new one)
	if model:GetAttribute("LureCape") == true then
		CosmeticLook.applyLure(model, true)
	end
end

-- One refresh: the description when the look key changed (or the avatar is still unknown), then the procedural look.
local function refreshNow(player: Player)
	local model = player.Character
	local data = account(player)
	local spec = specOf(player)
	if not model or not spec or not data then
		return
	end
	local unknownAvatar = data.settings.robloxAvatar == true and avatars[player] == nil
	if model:GetAttribute(LOOK_KEY) ~= keyOf(spec) or unknownAvatar then
		local description, used = describe(player, nil)
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		if description and used and humanoid and player.Character == model then
			local mounts = mountService()
			-- a description resets HipHeight: off the mount and on again (the S97 RefreshLook way)
			local riding = mounts.IsRiding(player)
			if riding then
				mounts.Dismount(player, "look")
			end
			-- the procedural state off first, so the description lands on the model's own colours, clothes and face
			-- (otherwise the next applyLook restores the stale class colours and the parked face over it)
			AvatarBuild.clearProcedural(model)
			local apply = method(humanoid, "ApplyDescriptionAsync", "ApplyDescription")
			local applied, why = false, "no ApplyDescription" :: any
			if apply then
				applied, why = pcall(apply, humanoid, description)
			end
			if player.Character ~= model then
				return
			end
			if applied then
				model:SetAttribute(LOOK_KEY, keyOf(used))
			else
				log:warn("ApplyDescription for %s failed: %s", player.Name, tostring(why))
			end
			if riding then
				mounts.Ride(player, true)
			end
			-- D4: the held models (main hand and off hand) again after the description. 2026-12-07: always, not only
			-- when it took them: a description that swaps or rescales the hands leaves the old weld on a hand that is
			-- gone or a grip measured on the old hand, and the weapon hangs beside the fist.
			local char = PlayerStateService.GetCharacter(player)
			local equipment = if char then char.equipment :: any else nil
			if equipment and (equipment.weapon or equipment.offhand) then
				equipmentService().RefreshHeld(player)
			end
		end
	end
	applyLook(player)
end

-- S132: the appearance again after a change of outfit, look, the avatar switch or an admin command: the description
-- only when a catalog id or the mode changed, then the procedural look. One at a time per player; a change during a
-- running one runs once more after it.
function CosmeticService.RefreshAppearance(player: Player)
	if busy[player] then
		again[player] = true
		return
	end
	busy[player] = true
	task.spawn(function()
		repeat
			again[player] = nil
			local ok, err = pcall(refreshNow :: any, player)
			if not ok then
				log:warn("appearance of %s failed: %s", player.Name, tostring(err))
			end
		until not again[player] or not player.Parent
		busy[player] = nil
		again[player] = nil
	end)
end

local function watchModel(player: Player, model: Model)
	local old = modelWatch[player]
	if old then
		for _, connection in old do
			connection:Disconnect()
		end
	end
	local function relook(child: Instance)
		if child.Name == "VaelthornWeapon" then
			task.defer(function()
				local data = account(player)
				if data and player.Character == model then
					CosmeticLook.applyWeapon(model, data.cosmetics.equipped.weapon)
				end
			end)
		elseif child.Name == "VaelthornOffhand" then
			-- S132: a quiver from the equipment hides the procedural one (and brings it back when it goes)
			-- (its CosmeticLook.applyEffects dresses the off-hand in the weapon effect too)
			task.defer(function()
				if player.Character == model then
					applyLook(player)
				end
			end)
		end
	end
	modelWatch[player] = { model.DescendantAdded:Connect(relook), model.DescendantRemoving:Connect(relook) }
end

local function onModel(player: Player, model: Model, described: boolean?)
	-- the spawn key only counts when the model was really loaded from that description (a plain fallback keeps none)
	local key = if described then spawnKey[player] else nil
	spawnKey[player] = nil
	if key then
		model:SetAttribute(LOOK_KEY, key)
	end
	applyLook(player)
	spawnPet(player)
	watchModel(player, model)
	if not key then
		-- the description was refused at spawn (a plain character): one more try on the standing model
		CosmeticService.RefreshAppearance(player)
	end
end

-- Why the dye `id` cannot be bought or put on now: the active character wears a body B outfit whose dye
-- map is not in the place (Util/BodyB.takesDye; the player would pay for nothing). Nil for any other cosmetic. Asked by every purchase of a dye
-- (shop, wandering merchant, Huntmaster) and by the slot.
function CosmeticService.DyeRefusal(player: Player, id: string?): string?
	local def = if id then Cosmetics.get(id) else nil
	local data = account(player)
	local char = PlayerStateService.GetCharacter(player)
	if not def or def.kind ~= "dye" or not data or not char then
		return nil
	end
	local worn = CharacterLook.outfitOf(data, char.class, CharacterLook.fitOf(char.look))
	local look = CharacterLook.bodyBOf(worn, char.class)
	return if BodyB.takesDye(look) then nil else "wardrobe.error.noDye"
end

-- owner 2026-12-13: a mount look goes on the mount it fits (account.cosmetics.mountSkins[def.mount]); taking one off
-- names the mount (`mount`).
local function equip(player: Player, kind: string, id: string?, mount: string?): (boolean, string?)
	local data = account(player)
	if not data then
		return false, "error.wrongPhase"
	end
	local owned = if kind == "pet" then data.pets.owned else data.cosmetics.owned
	-- S123: emotes and titles have no slot (canEquip refuses them); dye, frame, levelup are slots.
	-- S132: an outfit is worn by the active character's class (account.cosmetics.classOutfits[class]; nil = the class
	-- look)
	local char = PlayerStateService.GetCharacter(player)
	-- 2026-12-25: per class and sex (CharacterLook.outfitBranch)
	local sex = CharacterLook.fitOf(if char then char.look else nil)
	local ok, err = Premium.canEquip(kind, id, owned, if char then char.class else nil, sex)
	if not ok then
		return false, err
	end
	local refusal = CosmeticService.DyeRefusal(player, id)
	if refusal then
		return false, refusal
	end
	if kind == "outfit" and char then
		PlayerStateService.Set(player, { "account", "cosmetics", CharacterLook.outfitBranch(sex), char.class }, id)
		CosmeticService.RefreshAppearance(player)
	elseif kind == "pet" then
		PlayerStateService.Set(player, { "account", "pets", "equipped" }, id)
		spawnPet(player)
	elseif kind == "mountskin" then
		local def = if id then Cosmetics.get(id) else nil
		local target = if def then def.mount else mount
		if type(target) ~= "string" or not MountData.get(target) then
			return false, "error.badRequest"
		end
		PlayerStateService.Set(player, { "account", "cosmetics", "mountSkins", target }, id)
		mountService().RefreshLook(player)
	else
		PlayerStateService.Set(player, { "account", "cosmetics", "equipped", kind }, id)
		applyLook(player)
	end
	return true, nil
end

-- Gives one cosmetic to the account (boss drops, quest rewards). False for an unknown or already owned id.
-- S121: `toastKey` replaces cosmetic.got (the VIP cosmetic of the month says so); args { name }.
-- S151: `quiet` = no toast (an achievement's toast names the cosmetic); every grant fires QuestEvents "cosmetic" (the
-- achievements count the cosmetics earned in the game).
function CosmeticService.Grant(player: Player, id: string, toastKey: string?, quiet: boolean?): boolean
	local def = Cosmetics.get(id)
	local data = account(player)
	if not def or not data then
		return false
	end
	local branch = if def.kind == "pet" then "pets" else "cosmetics"
	local owned = if def.kind == "pet" then data.pets.owned else data.cosmetics.owned
	if owned[id] or (def.pair and owned[def.pair]) then
		return false
	end
	PlayerStateService.Set(player, { "account", branch, "owned", id }, true)
	if quiet ~= true then
		Net.Fire(player, "Toast", toastKey or "cosmetic.got", { name = `@{def.nameKey}` }, "success")
	end
	DataService.Save(player)
	CosmeticService.OwnedChanged(player, id)
	QuestEvents.fire(player, "cosmetic", { id = id })
	return true
end

-- start-R02 (the level 7 gift, TutorialService): wears an owned aura / trail / weapon effect when its slot is empty, so a
-- gift shows on the character at once (a slot the player filled stays as it is). True when it was put on.
function CosmeticService.WearIfFree(player: Player, id: string): boolean
	local def = Cosmetics.get(id)
	local data = account(player)
	if not def or not data or (def.kind ~= "aura" and def.kind ~= "trail" and def.kind ~= "weapon") then
		return false
	end
	if data.cosmetics.equipped[def.kind] ~= nil or not data.cosmetics.owned[id] then
		return false
	end
	local ok = equip(player, def.kind, id)
	return ok
end

-- S123: after a cosmetic was given or taken (purchase, Grant, admin): a bought title chosen on the character shows
-- or hides at once.
function CosmeticService.OwnedChanged(player: Player, id: string)
	local def = Cosmetics.get(id)
	if def and def.kind == "title" then
		titleService().Refresh(player)
	end
end

-- S123 (admin /cosmetic take): the account no longer owns `id`; worn, it comes off. False when not owned (a free one
-- can never be taken).
function CosmeticService.Take(player: Player, id: string): boolean
	local def = Cosmetics.get(id)
	local data = account(player)
	if not def or not data or def.free == true then
		return false
	end
	local isPet = def.kind == "pet"
	local owned = if isPet then data.pets.owned else data.cosmetics.owned
	-- 2026-12-25: a pair is owned with either of the two, so both go
	local gone: { [string]: boolean } = { [id] = true }
	if def.pair then
		gone[def.pair] = true
	end
	local had = false
	for each in gone do
		if owned[each] == true then
			PlayerStateService.Set(player, { "account", if isPet then "pets" else "cosmetics", "owned", each }, nil)
			had = true
		end
	end
	if not had then
		return false
	end
	if isPet and data.pets.equipped == id then
		PlayerStateService.Set(player, { "account", "pets", "equipped" }, nil)
		spawnPet(player)
	elseif def.kind == "outfit" then
		-- S132: off every class that wore it
		local worn = false
		for _, branch in { CharacterLook.outfitBranch("m"), CharacterLook.outfitBranch("f") } do
			local wornBy: { [string]: string } = (data.cosmetics :: any)[branch] or {}
			for classId, outfit in table.clone(wornBy) do
				if gone[outfit] then
					PlayerStateService.Set(player, { "account", "cosmetics", branch, classId }, nil)
					worn = true
				end
			end
		end
		if worn then
			CosmeticService.RefreshAppearance(player)
		end
	elseif def.kind == "mountskin" then
		local mount = def.mount
		local worn = data.cosmetics.mountSkins
		if mount and type(worn) == "table" and worn[mount] == id then
			PlayerStateService.Set(player, { "account", "cosmetics", "mountSkins", mount }, nil)
			mountService().RefreshLook(player)
		end
	elseif not isPet and data.cosmetics.equipped[def.kind] == id then
		PlayerStateService.Set(player, { "account", "cosmetics", "equipped", def.kind }, nil)
		applyLook(player)
	end
	DataService.Save(player)
	CosmeticService.OwnedChanged(player, id)
	return true
end

-- S121: saves the current look as look `index` (1..Premium.outfitSlots).
local function saveOutfit(player: Player, index: number): (boolean, string?)
	local data = account(player)
	if not data then
		return false, "error.wrongPhase"
	end
	if index < 1 or index > Premium.outfitSlots(MonetizationService.Passes(player)) then
		return false, "wardrobe.error.outfitLocked"
	end
	local outfits: { Types.Outfit } = {}
	for i = 1, math.max(index, #(data.outfits or {})) do
		local saved = data.outfits and data.outfits[i]
		outfits[i] = if type(saved) == "table" then saved else { equipped = {} }
	end
	-- S132: with the class outfit of the active character's class and the class it was saved on
	local char = PlayerStateService.GetCharacter(player)
	outfits[index] = Premium.snapshotOutfit(
		data.cosmetics,
		data.pets,
		if char then char.class else nil,
		CharacterLook.fitOf(if char then char.look else nil)
	)
	PlayerStateService.Set(player, { "account", "outfits" }, outfits)
	DataService.Save(player)
	Net.Fire(player, "Toast", "wardrobe.outfit.saved", { n = index }, "success")
	return true, nil
end

-- S121: puts on look `index`: only what the account still owns, the rest of each slot is taken off.
-- S132: the outfit goes to the class of the active character (when allowed and owned), never into `equipped`.
local function wearOutfit(player: Player, index: number): (boolean, string?)
	local data = account(player)
	local char = PlayerStateService.GetCharacter(player)
	if not data or not char then
		return false, "error.wrongPhase"
	end
	local outfit = data.outfits and data.outfits[index]
	if index < 1 or index > Premium.outfitSlots(MonetizationService.Passes(player)) then
		return false, "wardrobe.error.outfitLocked"
	end
	if
		type(outfit) ~= "table"
		or type(outfit.equipped) ~= "table"
		or (next(outfit.equipped) == nil and outfit.pet == nil)
	then
		return false, "wardrobe.outfit.empty"
	end
	local sex = CharacterLook.fitOf(char.look)
	local looks, pet, classOutfit = Premium.applySet(outfit, char.class, data.cosmetics.owned, data.pets.owned, sex)
	local loose: any = looks
	loose.mountskin = nil -- owner 2026-12-13: mount looks live per mount, a saved look leaves them alone
	PlayerStateService.Set(player, { "account", "cosmetics", "equipped" }, looks)
	PlayerStateService.Set(player, { "account", "pets", "equipped" }, pet)
	if classOutfit then
		PlayerStateService.Set(
			player,
			{ "account", "cosmetics", CharacterLook.outfitBranch(sex), char.class },
			classOutfit
		)
	end
	CosmeticService.RefreshAppearance(player)
	spawnPet(player)
	Net.Fire(player, "Toast", "wardrobe.outfit.worn", nil, "success")
	return true, nil
end

-- S132: the class outfits of the quest `questId` for a character of `classId` (obtain.quest); the number given.
function CosmeticService.GrantQuestOutfits(player: Player, questId: string, classId: string): number
	local n = 0
	for _, id in CharacterLook.questOutfits(questId, classId) do
		if CosmeticService.Grant(player, id) then
			n += 1
		end
	end
	return n
end

-- S132: the class outfits of a won boss for a winner of `classId` (obtain.bossWin; no roll); the number given.
function CosmeticService.GrantBossWin(player: Player, bossId: string, classId: string): number
	local n = 0
	for _, id in CharacterLook.bossWinOutfits(bossId, classId) do
		if CosmeticService.Grant(player, id) then
			n += 1
		end
	end
	return n
end

-- S132: what the save proves for good. A handed-in quest; a won boss = the story quest with that boss objective or the
-- S98 boss quest handed in (bossRuns counts only today and starts at the dungeon's door, so it is no proof).
local function questDone(character: Types.CharacterData, questId: string): boolean
	local quests = character.quests
	local index = Quests.Main.indexOf[questId]
	if index then
		return (tonumber(quests.mainDone) or 0) >= index
	end
	return quests.side.done[questId] == true
end

local function bossWon(character: Types.CharacterData, bossId: string): boolean
	if questDone(character, `boss_{bossId}`) then
		return true
	end
	for _, quest in Quests.Main.list do
		for _, objective: any in quest.objectives do
			if objective.type == "boss" and objective.boss == bossId and questDone(character, quest.id) then
				return true
			end
		end
	end
	return false
end

-- S132: class outfits earned before this session (or before the account owned them), given on entering the world.
local function grantEarned(player: Player, character: Types.CharacterData)
	if PlayerStateService.GetCharacter(player) ~= character then
		return
	end
	local ids = CharacterLook.earnedOutfits(character.class, function(questId: string): boolean
		return questDone(character, questId)
	end, function(bossId: string): boolean
		return bossWon(character, bossId)
	end)
	for _, id in ids do
		CosmeticService.Grant(player, id)
	end
end

-- S132: the look change (SetCharacterLook): free once from anywhere, then gold next to the barber (owner 2026-12-09:
-- only hair, its colour, brows or beard: free at the barber). The gold, the free
-- flag and the look are written in one step without a yield.
local function setLook(player: Player, ...: string?): (boolean, string?)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	-- the fields in CharacterLook.WIRE order (owner 2026-12-07); a missing one keeps the character's value
	local current = CharacterLook.normalize(char.look) :: any
	local look: any = CharacterLook.fromWire({ ... })
	for _, key in CharacterLook.WIRE do
		-- (no sex = a man, owner 2026-12-25: never kept)
		if look[key] == nil and key ~= "sex" then
			look[key] = current[key]
		end
	end
	local valid, bad = CharacterLook.isValid(look)
	if not valid then
		return false, bad
	end
	look = CharacterLook.normalize(look) -- sanitized: canonical body code, an old build folded into it
	-- owner 2026-12-07 (look shop): a premium choice needs its cosmetic, unless the character wears it already
	local data = account(player)
	if #CharacterLook.locked(look, if data then data.cosmetics.owned else nil, char.look) > 0 then
		return false, "look.error.locked"
	end
	local near = NpcService.NearService(player, "look") ~= nil
	local ok, err, cost = CharacterLook.canChange(char, look, near)
	if not ok then
		return false, err
	end
	-- owner 2026-12-09: a hair-only change at the barber is free and keeps the free change
	local _, free = CharacterLook.changeCost(char, look)
	if cost > 0 then
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return gold - cost
		end)
		Analytics.gold(player, -cost, balance, "look")
	end
	if free then
		PlayerStateService.Set(player, { "character", "lookFree" }, false)
	end
	PlayerStateService.Set(player, { "character", "look" }, look)
	CosmeticService.RefreshAppearance(player)
	DataService.Save(player)
	Analytics.custom(player, if free then "LookChangeFree" else "LookChangeGold", 1)
	Net.Fire(player, "Toast", "look.changed", nil, "success")
	return true, nil
end

-- Catalog clothing 2026-11-01 (admin /trylook): the dev trial of `player` (nil = none) and setting it (nil clears),
-- then the appearance again. Kept for the session only, never saved.
function CosmeticService.GetTrial(player: Player): CharacterLook.Trial?
	return trials[player]
end

function CosmeticService.SetTrial(player: Player, trial: CharacterLook.Trial?)
	trials[player] = trial
	CosmeticService.RefreshAppearance(player)
end

-- S132 (admin /charlook): the look without a cost and without touching the free change. False for a bad look or no
-- character.
function CosmeticService.AdminSetLook(player: Player, look: ClassLooks.Look): boolean
	if not PlayerStateService.GetCharacter(player) or not CharacterLook.isValid(look) then
		return false
	end
	PlayerStateService.Set(player, { "character", "look" }, CharacterLook.normalize(look))
	CosmeticService.RefreshAppearance(player)
	return true
end

-- S132: "Show my Roblox avatar" (SettingsService and admin /avatarmode): the setting, then the appearance.
function CosmeticService.SetRobloxAvatar(player: Player, on: boolean)
	PlayerStateService.Set(player, { "account", "settings", "robloxAvatar" }, on)
	if on and avatars[player] == false then
		avatars[player] = nil -- refused before: ask Roblox again
	end
	CosmeticService.RefreshAppearance(player)
end

-- W09, W10: the look parts of Data/BodyLooks into ReplicatedStorage (BodyLooks.PARTS_FOLDER): hairstyles, brows,
-- lashes and heads, which AvatarBuild puts on characters (hair) and previews (all). A part that does not load keeps the
-- fallback (procedural hair, the mannequin's head and brows).
-- 2026-12-09: only the parts some figure of the place can wear. The block body (every look today) wears the face kit's
-- hairstyles once the imported kit has them (AvatarBuild.robloxHairNeeded) and never the brows, lashes and heads of
-- the dynamic faces (AvatarBuild.applyProcedural). This also ends the two "Request asset was not found" warnings of
-- every server start: hair_short and hair_fringe wear 2012 Roblox textures that Roblox lists as Mesh assets, so the
-- engine's typed image lookup misses them, although the texture itself loads and shows (checked in Studio Play).
local function loadLookParts()
	local folder = Instance.new("Folder")
	folder.Name = BodyLooks.PARTS_FOLDER
	local jobs: { { name: string, id: number, class: string, hair: boolean? } } = {}
	for hairId, def in BodyLooks.hairs do
		if AvatarBuild.robloxHairNeeded(hairId) then
			table.insert(jobs, { name = `hair_{hairId}`, id = def.id, class = "Accessory", hair = true })
		end
	end
	if not BodyLooks.current().blocky then
		for browsId, id in BodyLooks.brows do
			table.insert(jobs, { name = `brows_{browsId}`, id = id, class = "Accessory" })
		end
		for faceId, def in BodyLooks.heads do
			table.insert(jobs, { name = `lashes_{faceId}`, id = def.lashes, class = "Accessory" })
			table.insert(jobs, { name = `head_{faceId}`, id = def.head, class = "MeshPart" })
		end
	end
	for _, job in jobs do
		local ok, loaded = pcall(function()
			return InsertService:LoadAsset(job.id)
		end)
		local item = if ok and loaded then loaded:FindFirstChildWhichIsA(job.class, true) else nil
		if item then
			LookBuild.stripScripts(item)
			for _, extra in item:GetDescendants() do
				if extra:IsA("Camera") then
					extra:Destroy()
				end
			end
			item.Name = job.name
			if job.hair then
				-- Studio review 2026-10-31: a classic hair (MeshPart handle with a texture) gets the tint shell
				-- (AvatarBuild.hairShell), once its mesh size is known
				local handle = item:FindFirstChild("Handle")
				local waited = 0
				while handle and handle:IsA("MeshPart") and handle.MeshSize.Magnitude == 0 and waited < 5 do
					waited += task.wait(0.1)
				end
				AvatarBuild.hairShell(item)
			end
			item.Parent = folder
		else
			log:warn("look part %s (%d) did not load", job.name, job.id)
		end
		if ok and loaded then
			loaded:Destroy()
		end
	end
	folder.Parent = ReplicatedStorage
	-- owner 2026-10-21: a character that spawned before the hairstyles loaded wore the block hair; dress everybody again
	for _, player in Players:GetPlayers() do
		task.spawn(pcall, CosmeticService.RefreshAppearance, player)
	end
end

-- S132: the standard figure of the client previews (creator, wardrobe, look window). Catalog clothing 2026-11-01: the
-- body and face only (an empty outfit), so no class's catalog item sits under every preview's procedural garments.
-- Owner 2026-11-01: the classes' classic clothes for the client previews (only the server can turn a catalog id into
-- its texture: the Shirt / Pants of a figure built with them).
local function loadClothes()
	local folder = Instance.new("Folder")
	folder.Name = AvatarBuild.CLOTHES
	for _, classId in { "Warrior", "Cleric", "Hunter", "Mage" } do
		local classLook = ClassLooks.get(classId)
		local outfit = classLook and classLook.outfit
		if outfit and (outfit.shirt or 0) ~= 0 then
			local ok, model = pcall(function()
				local description = Instance.new("HumanoidDescription")
				description.Shirt = outfit.shirt or 0
				description.Pants = outfit.pants or 0
				return Players:CreateHumanoidModelFromDescription(description, Enum.HumanoidRigType.R15)
			end)
			if ok and model then
				local shirt = model:FindFirstChildOfClass("Shirt")
				if shirt then
					shirt.Name = `s{outfit.shirt}`
					shirt.Parent = folder
				end
				local pants = model:FindFirstChildOfClass("Pants")
				if pants then
					pants.Name = `p{outfit.pants}`
					pants.Parent = folder
				end
				model:Destroy()
			else
				log:warn("no clothes of %s for the previews (%s)", classId, tostring(model))
			end
			for _, garment in outfit.garments do
				for _, item in CharacterLook.garmentPieces(garment) do
					if not folder:FindFirstChild(`a{item.id}`) then
						local loaded, asset = pcall(function()
							return InsertService:LoadAsset(item.id)
						end)
						local accessory = if loaded and asset
							then asset:FindFirstChildWhichIsA("Accessory", true)
							else nil
						if accessory then
							LookBuild.stripScripts(accessory)
							accessory.Name = `a{item.id}`
							accessory.Parent = folder
						else
							log:warn("catalog piece %d did not load for the previews", item.id)
						end
						if loaded and asset then
							asset:Destroy()
						end
					end
				end
			end
		end
	end
	folder.Parent = ReplicatedStorage
end

-- The bare figure of the default look with the body code `body` (nil = the standard body), its joints solved, or nil.
local function bareFigure(body: string?): Model?
	local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
	look.body = body
	local spec = CharacterLook.resolve({
		classId = "Warrior",
		look = look,
		robloxAvatar = false,
		spec = { colors = { main = "#808080", second = "#808080" }, garments = {}, shirt = 0, pants = 0 },
	})
	local ok, model = pcall(function()
		return Players:CreateHumanoidModelFromDescription(AvatarBuild.description(spec, nil), Enum.HumanoidRigType.R15)
	end)
	if not ok or not model then
		log:warn("no figure for the previews (%s)", tostring(model))
		return nil
	end
	return model :: Model
end

-- Owner 2026-12-08: the shape figures of the previews (AvatarBuild.SHAPES): the default figure at the largest body
-- type, slim (slenderness 0) and slender (1); the previews blend their parts like Roblox does on the real body.
local function buildShapes()
	local folder = Instance.new("Folder")
	folder.Name = AvatarBuild.SHAPES
	local top = BodyLooks.BODY_STEPS
	local shapes: { [string]: { number } } = { type = { 0, 0, 0, 0, 0, top, 0 }, slender = { 0, 0, 0, 0, 0, top, top } }
	for name, notches in shapes do
		local figure = bareFigure(CharacterLook.bodyCode(notches))
		if figure then
			LookBuild.stripScripts(figure)
			AvatarBuild.solveJoints(figure)
			for _, item in figure:GetDescendants() do
				if item:IsA("BasePart") then
					item.Anchored = true
					item.CanCollide = false
				end
			end
			figure.Name = name
			figure:PivotTo(CFrame.new())
			figure.Parent = folder
		end
	end
	local old = ReplicatedStorage:FindFirstChild(AvatarBuild.SHAPES)
	if old then
		old:Destroy()
	end
	folder.Parent = ReplicatedStorage
end

local function buildMannequin()
	local model = bareFigure(nil)
	if not model then
		log:warn("no mannequin: the previews use the block figure")
		return
	end
	local mannequin = model :: Model
	LookBuild.stripScripts(mannequin)
	-- W09: outside the Workspace no joint is solved: every part where its joint puts it before the figure is anchored
	AvatarBuild.solveJoints(mannequin)
	mannequin.Name = AvatarBuild.MANNEQUIN
	mannequin.Archivable = true
	for _, item in mannequin:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
		end
	end
	local humanoid = mannequin:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	end
	mannequin:PivotTo(CFrame.new())
	local old = ReplicatedStorage:FindFirstChild(AvatarBuild.MANNEQUIN)
	if old then
		old:Destroy()
	end
	mannequin.Parent = ReplicatedStorage
end

-- Owner 2026-12-15: the pet model of the player out in the world (nil without one); PetService sets its fight
-- attributes (PetTarget, PetStrike, PetSkill) for PetController.
function CosmeticService.PetModel(player: Player): Model?
	return pets[player]
end

-- Owner 2026-12-15: a ranked match turns the pet's stats off and back on (PetService.SetSuspended).
function CosmeticService.SetPetSuspended(player: Player, on: boolean)
	if (petSuspended[player] == true) == on then
		return
	end
	if on then
		petSuspended[player] = true
	else
		petSuspended[player] = nil
	end
	StatService.Invalidate(player)
end

-- Admin: owns every cosmetic and pet (S123: free ones are owned anyway; bought titles too, so the picker shows them).
function CosmeticService.GrantAll(player: Player)
	for _, def in Cosmetics.list do
		if def.free ~= true then
			PlayerStateService.Set(
				player,
				{ "account", if def.kind == "pet" then "pets" else "cosmetics", "owned", def.id },
				true
			)
		end
	end
	titleService().Refresh(player)
end

function CosmeticService.Init(registry)
	Registry = registry
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	MonetizationService = registry.Get("MonetizationService")
	NpcService = registry.Get("NpcService")
	StatService = registry.Get("StatService")
	-- owner 2026-12-09: the two small bonuses of the pet the account has out (Data/PetBonuses)
	-- owner 2026-12-15 (pets variant A): by the pet's level (Logic/PetProgress, Data/PetLevels.GROWTH); none in a
	-- ranked match
	StatService.RegisterModifierSource("pet", function(player: Player): any
		local data = account(player)
		local id = data and data.pets.equipped
		if not data or not id or petSuspended[player] then
			return nil
		end
		local flat = PetBonuses.flatAt(id, PetProgress.entry(data.pets.levels, id).lv)
		return if flat then { key = "source.pet", flat = flat } else nil
	end)
end

function CosmeticService.Start()
	petFolder = Instance.new("Folder")
	petFolder.Name = "VaelthornPets"
	petFolder.Parent = Workspace

	Net.Handle("CosmeticEquip", equip)
	Net.Handle("OutfitSave", saveOutfit)
	Net.Handle("OutfitWear", wearOutfit)
	Net.Handle("SetCharacterLook", setLook)
	-- S132: the character spawns in its look (CharacterService yields for it; the avatar's description first)
	CharacterService.SetDescriptionProvider(function(player: Player, character: Types.CharacterData)
		local description, spec = describe(player, character)
		if spec and description then
			spawnKey[player] = keyOf(spec)
		end
		return description
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player, character: Types.CharacterData)
		task.defer(grantEarned, player, character)
	end)
	CharacterService.ModelSpawned:Connect(onModel)
	CharacterService.CharacterLeaving:Connect(removePet)
	-- S123: the frame / chat frame / level-up attributes exist before the first character model
	PlayerStateService.Ready:Connect(function(player: Player)
		publishAttributes(player)
		-- S132: the avatar's description early, so a switched-on avatar does not wait at the first spawn
		local data = account(player)
		if data and data.settings.robloxAvatar == true then
			task.spawn(avatarOf, player)
		end
	end)
	task.spawn(loadLookParts)
	task.spawn(loadClothes)
	task.spawn(buildMannequin)
	task.spawn(buildShapes)
	Players.PlayerRemoving:Connect(function(player)
		removePet(player)
		petSuspended[player] = nil
		local watch = modelWatch[player]
		modelWatch[player] = nil
		if watch then
			for _, connection in watch do
				connection:Disconnect()
			end
		end
		avatars[player] = nil
		fetching[player] = nil
		spawnKey[player] = nil
		busy[player] = nil
		again[player] = nil
		trials[player] = nil
	end)
end

return CosmeticService
