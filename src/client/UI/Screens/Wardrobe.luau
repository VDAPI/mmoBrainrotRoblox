--!strict
-- Wardrobe (DESIGN §22–23): a preview of the own character in a ViewportFrame (with the selected cosmetic tried on, or
-- the pet next to it), categories (outfits, auras, trails, weapon effects, pets) and per item: owned -> "Wear" /
-- "Take off", otherwise the price in Dragon Shards and "Buy".
-- S97: the "mountskin" tab previews the character's active mount (or the horse) in the tried-on / worn skin; skins
-- earned in the game (boss loot, quest rewards) show where they come from instead of a price and have no button
-- until owned. UI/WardrobeStart picks the first tab (the mounts window opens the mount skins).
-- S120: buying asks first (UI/PremiumConfirm: name, kind, price, balance after); "Top up" next to the balance opens the
-- Dragon Shop on the currency tab; WardrobeStart.try opens with a cosmetic tried on (the shop's "Try on").
-- S121: saved looks under the preview (Products.OUTFITS_PLUS tiles: saved with a colour dot, empty dimmed, locked
-- above Logic/Premium.outfitSlots with a lock that opens the shop's Passes tab), "Wear" (OutfitWear) and "Save current"
-- (OutfitSave, asking before overwriting); VIP cosmetics of the month say "VIP reward (11.2026)".
-- S123 (DESIGN-17 §4): two-level tabs (Data/Cosmetics.groups, then the group's kinds; both scroll sideways on a phone),
-- ownership through Logic/CosmeticRules (free emotes say "Free"), starter pack cosmetics say "In a pack: …" without a
-- button, the offer of the week marks its rows (the discounted one with the old price struck through; prices from
-- Logic/WeeklyOffer.priceOf, sent with the purchase). Per kind: a dye on the worn outfit in the preview (a line
-- without an outfit), the portrait frame tile, the title over the character (chat frames removed 2026-12-12); titles are worn
-- with SetTitle ("Take off" hides the title); emotes and level-up effects preview in the window (2026-12-09, below).
-- S132 (DESIGN-17 §9a): outfits replace the class look. The outfit list has a class filter ("My class", the four
-- classes, "Shared"; "My class" = the active class's outfits and the shared ones) and the class's default outfit on
-- top; an outfit of another class can be bought but not worn ("Only for: {class}"). Outfits are tried on with
-- Util/AvatarBuild (the class look of Logic/CharacterLook.resolve, the dye inside); another class's outfit (or the
-- filter on another class) shows on the mannequin with the character's face, skin and hair. Over the preview of the
-- look group: "Change appearance" (the look window; "free" while the free change is left) and the mode line (class
-- look or the Roblox avatar). A saved look says which class it was saved on.
-- Owner 2026-12-07 (look shop): the "Features" tab (kind "look") sells the premium choices of the creator; a tried
-- one shows on the character's look (the mannequin), an owned one opens the look window ("Change appearance").
-- S154: the "Weapon looks" tab (a group without kinds, UI/Screens/WardrobeTransmog): the collection of item looks to
-- look through and the way to the blacksmith, who puts them on (weapon effects stay on their own tab).
-- 2026-10-21 (owner: too many detailed descriptions): the hint under the preview is one short line, "looks only" (and
-- for marks and gestures "others see them") behind its "i".
-- Review 2026-11-11 (a phone cut off the saved looks with "Załóż" / "Zapisz obecny", and the list showed 1.3 rows): the
-- parts stand where Logic/GearLayout.wardrobe puts them in the content's own size (UI/ViewSize). On a low screen the
-- preview gives up height so the saved looks end at the content's bottom, and the hint line moves behind an (i) at
-- their label; on a phone the outfit list's class filter stands in the balance row, so the list keeps 2 rows.
-- Owner 2026-12-09 ("the previews glitch and don't work; I should move the model left, right and round, it turns by
-- itself and I can do nothing"): the preview stands still until the player turns it (Components/PreviewTurn: drag,
-- ◀ ▶, the mouse wheel). The copy of the character leaves behind what is no part of its look (the respawn glow, the
-- gathering pickaxe, effects, the cloak of luring) and stands at rest holding its weapon as in the game, its cloth
-- hanging (Anim/PreviewRig: it was a frozen copy caught mid-stride, astride, mid-swing). A viewport draws no particles
-- or trails: the aura, the trail and the weapon effect are drawn by Vfx/PreviewFx, and a tried-on gesture or level-up
-- plays in the preview again and again ("Preview" plays it from the start) instead of on the character behind the
-- window.
-- D1 2026-12-22 ("I don't see a preview of the companions"): the pet beside the figure is alive (Anim/PetActor); on the
-- pets' tab it stands in front of the figure and the camera goes close to it (PetActor.closeUp): there the player's
-- hand turns the pet, the figure stays behind it for its size.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local BodyB = require(ReplicatedStorage.Shared.Util.BodyB)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Button = require(script.Parent.Parent.Components.Button)
local CosmeticLights = require(ReplicatedStorage.Shared.Data.CosmeticLights)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Device = require(script.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local HuntShop = require(ReplicatedStorage.Shared.Data.HuntShop)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local LightLook = require(ReplicatedStorage.Shared.Util.LightLook)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local MountData = require(ReplicatedStorage.Shared.Data.Mounts)
local Mounts = require(ReplicatedStorage.Shared.Logic.Mounts)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PetActor = require(script.Parent.Parent.Parent.Anim.PetActor)
local PetBonuses = require(ReplicatedStorage.Shared.Data.PetBonuses)
local PetProgress = require(ReplicatedStorage.Shared.Logic.PetProgress)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local PremiumConfirm = require(script.Parent.Parent.PremiumConfirm)
local PreviewFx = require(script.Parent.Parent.Parent.Vfx.PreviewFx)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewRig = require(script.Parent.Parent.Parent.Anim.PreviewRig)
local PreviewTurn = require(script.Parent.Parent.Components.PreviewTurn)
local Products = require(ReplicatedStorage.Shared.Data.Products)
local ScheduledEvents = require(ReplicatedStorage.Shared.Data.ScheduledEvents)
local Seasons = require(ReplicatedStorage.Shared.Data.Seasons)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local WanderingMerchantData = require(ReplicatedStorage.Shared.Data.WanderingMerchant)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local TutorialData = require(ReplicatedStorage.Shared.Data.Tutorial)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)
local ViewSize = require(script.Parent.Parent.ViewSize)
local WardrobeTransmog = require(script.Parent.WardrobeTransmog)
local WardrobeStart = require(script.Parent.Parent.WardrobeStart)
local WeeklyClock = require(script.Parent.Parent.WeeklyClock)
local WeeklyOffer = require(ReplicatedStorage.Shared.Logic.WeeklyOffer)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	-- S120: "Top up" (PremiumController.OpenShop("currency")); S121: a locked look opens the "passes" tab
	OpenShop: ((tab: string?) -> ())?,
	OpenLook: (() -> ())?, -- S132: the look window (PremiumController.OpenLook)
	GuideToSmith: (() -> ())?, -- S154: the weapon looks tab leads to the blacksmith (NpcController.GuideToNpc)
	OpenPet: (() -> ())?, -- owner 2026-12-15: the pet window (levels, feeding) from the pet tab
}

-- S121: the preview with room for the saved looks under it, and their tiles (review 2026-11-11: the places of the
-- parts come from Logic/GearLayout.wardrobe, these are its PC numbers)
local OUTFIT_TILE = 44
-- the content on PC (GearLayout.area of the 980 x 640 window), until the view has measured its own
local AREA_PC = GearLayout.area({ w = 1920, h = 1080 }, { w = 980, h = 640 }, false)
local RIBBON_ORBIT = 13.8 -- an aura whose ribbons lie wide round the feet (CosmeticStyles `ribbons`): none is cut
local MOUNT_ORBIT = 15 -- S97: the camera further out for a mount
local CHARACTER_ORBIT = 11
local LIGHT_ORBIT = 12.1 -- a worn light circles wider than the body: a little further out, so no piece is cut
local LOOK_AT = Vector3.new(0, 0.2, 0) -- the point the camera looks at (the figure's root at the origin)
-- D1: where the pet stands (the figure's soles at -3): at its right hand, turned a little towards the starting view, and
-- on the pets' tab in front of it, seen half from its side
local PET_BESIDE = CFrame.new(2.6, -3, -0.6) * CFrame.Angles(0, math.rad(-20), 0)
local PET_CLOSE = CFrame.new(0.7, -3, -3.8) * CFrame.Angles(0, math.rad(15), 0)
-- lower with a worn light: the camera is further out, so the same height over the head shows and the figure stands in
-- the middle instead of under an empty top
local LIGHT_LOOK_AT = Vector3.new(0, -0.3, 0)
-- S123: the kind tabs under the group tabs, then the balance; both are Components/Tabs' scrolling strip (adoption
-- stage 2026-11-10: WindowFrame.tabStrip(true), 44-px tabs over the bar's room, 50 high as these offsets were)
local KIND_TABS_Y = WindowFrame.tabStrip(true).height
-- S132: the pseudo-id of the class's default outfit (the class filter of the outfit list: GearLayout.wardrobe's
-- `filter`, Components/Tabs' own scrolling strip)
local CLASS_DEFAULT = "$class"
-- S154: the pseudo-group of the weapon looks tab (not a Data/Cosmetics group)
local TRANSMOG = "transmog"

local function invoke(name: string, ...: any)
	local args = table.pack(...)
	task.spawn(function()
		local ok, err = Net.Invoke(name, table.unpack(args, 1, args.n))
		if ok then
			Sounds.play("success")
		else
			NetCall.fail(err)
		end
	end)
end

-- What a character in the world carries that is no part of its look (2026-12-09): the respawn protection's glowing
-- ball (EffectsController), the gathering pickaxe (GatherController), and whatever a viewport draws wrong or not at
-- all.
local NOT_LOOK_NAMES = {
	VaelthornRespawnGlow = true,
	VaelthornPickaxe = true,
	VaelthornRod = true,
	-- the effects in the world (the aura's shell, the trail's attachments): PreviewFx draws them here
	VaelthornAura = true,
	VaelthornTrail = true,
	VaelthornWeaponFx = true,
	VaelthornLight = true,
} :: { [string]: boolean }
local NOT_LOOK_CLASSES = {
	"LuaSourceContainer",
	"BillboardGui",
	"ProximityPrompt",
	"ClickDetector",
	"ForceField",
	"Highlight",
	"SelectionBox",
	"ParticleEmitter",
	"Trail",
	"Beam",
	"Fire",
	"Smoke",
	"Sparkles",
	"Light",
	"Sound",
}

local function notLook(item: Instance): boolean
	if NOT_LOOK_NAMES[item.Name] then
		return true
	end
	for _, class in NOT_LOOK_CLASSES do
		if item:IsA(class) then
			return true
		end
	end
	return false
end

-- Clone of the local character without scripts, for the viewport: on foot, without the cloak of luring, nothing but
-- its look (the pose and the cloth: PreviewRig).
local function cloneCharacter(): Model?
	local character = Players.LocalPlayer.Character
	if not character then
		return nil
	end
	local archivable = character.Archivable
	character.Archivable = true
	local clone = character:Clone()
	character.Archivable = archivable
	if not clone then
		return nil
	end
	MountLook.strip(clone)
	CosmeticLook.applyLure(clone, false)
	for _, d in clone:GetDescendants() do
		if notLook(d) then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
		end
	end
	clone:PivotTo(CFrame.new())
	return clone
end

-- S97: where a skin earned in the game comes from ("Loot: Morvane", "Quest reward: Ride Home").
local function obtainText(use: Fusion.Use, def: Cosmetics.Def): string
	local obtain = def.obtain
	if obtain and obtain.boss then
		local boss = Bosses.get(obtain.boss)
		return Text.get(
			use,
			"wardrobe.obtain.boss",
			{ boss = if boss then Text.get(use, boss.nameKey) else obtain.boss }
		)
	elseif obtain and obtain.bossWin then
		-- S132: a class outfit for defeating the boss with that class
		local boss = Bosses.get(obtain.bossWin)
		return Text.get(
			use,
			"wardrobe.obtain.bossWin",
			{ boss = if boss then Text.get(use, boss.nameKey) else obtain.bossWin }
		)
	elseif obtain and obtain.quest and string.sub(obtain.quest, 1, 9) == "contract_" then
		-- S134k: the reward of the last hunting contract
		return Text.get(use, "wardrobe.obtain.contracts")
	elseif obtain and obtain.quest then
		return Text.get(use, "wardrobe.obtain.quest", { quest = Text.get(use, `quest.{obtain.quest}.title`) })
	elseif obtain and obtain.hunt == "shop" then
		-- S134k: the Huntmaster's shop (Hunter's Marks)
		local entry = HuntShop.byKey[def.id]
		return Text.get(use, "wardrobe.obtain.hunt", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.hunt == "trophy" then
		-- Hunter A P5: the Huntmaster's shop (Trophies)
		local entry = HuntShop.byKey[def.id]
		return Text.get(use, "wardrobe.obtain.trophy", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.pack then
		-- S123: only in a starter pack
		return Text.get(use, "wardrobe.obtain.pack", { pack = Text.get(use, `premium.pack.{obtain.pack}`) })
	elseif obtain and obtain.vipMonth then
		-- S121: the VIP cosmetic of the month
		local year, month = Time.monthLabel(obtain.vipMonth)
		local label = if year and month then string.format("%02d.%04d", month, year) else obtain.vipMonth
		return Text.get(use, "wardrobe.obtain.vip", { month = label })
	elseif obtain and obtain.arena == "shop" then
		-- S128: the arena shop at the Arena Master (Arena Tokens)
		local entry = Arena.shopOf(def.id)
		return Text.get(use, "wardrobe.obtain.arena", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.arena == "season" then
		return Text.get(use, "wardrobe.obtain.arenaSeason")
	elseif obtain and obtain.achievement then
		-- S151: the reward of an achievement
		return Text.get(use, "wardrobe.obtain.achievement", { name = Text.get(use, `ach.{obtain.achievement}.name`) })
	elseif obtain and obtain.merchant then
		-- S159w: the wandering merchant's caravan dyes (gold, one a visit)
		return Text.get(use, "wardrobe.obtain.merchant", { price = WanderingMerchantData.dyePrice })
	elseif obtain and obtain.region then
		-- Q-nagrody: the region chronicle (every side arc of the region)
		return Text.get(use, "wardrobe.obtain.region", { region = Text.get(use, `map.{obtain.region}.name`) })
	elseif obtain and obtain.login then
		-- powroty 2026-12-15: a milestone of the Wanderer's Calendar
		return Text.get(use, "wardrobe.obtain.login")
	elseif obtain and obtain.tutorial then
		-- S155: the tutorial reward of a new character at level 5; start-R02: or a level gift's look (GIFTS cosmetic)
		local level = TutorialData.REWARD_LEVEL
		for _, gift in TutorialData.GIFTS do
			if gift.cosmetic == def.id then
				level = gift.level
			end
		end
		return Text.get(use, "wardrobe.obtain.tutorial", { level = level })
	elseif obtain and obtain.season then
		-- S152: a reward of a season pass (kept for good)
		local season = Seasons.get(obtain.season)
		return Text.get(
			use,
			"wardrobe.obtain.season",
			{ season = if season then Text.get(use, season.nameKey) else obtain.season }
		)
	elseif obtain and obtain.event then
		-- S129: a reward of a wall-clock event (Data/ScheduledEvents; S130 "tourney")
		local event = ScheduledEvents.get(obtain.event)
		return Text.get(
			use,
			"wardrobe.obtain.event",
			{ event = if event then Text.get(use, event.nameKey) else obtain.event }
		)
	end
	return ""
end

-- Owner 2026-12-09: a pet's two small bonuses in one short line ("+3% złota · +1% łupu"; "" for none).
-- Owner 2026-12-15 (pets variant A): at the pet's level on the account (level 1 for a pet not owned yet)
local function petBonusText(use: Fusion.Use, id: string?): string
	local parts: { string } = {}
	local decimal = Text.get(use, "format.decimal")
	local level = if id then PetProgress.entry(use(State.Value({ "account", "pets", "levels" })), id).lv else 1
	for _, b in PetBonuses.atLevel(id, level) do
		local v = if b.value == math.floor(b.value)
			then tostring(b.value)
			else (string.gsub(string.format("%.1f", b.value), "%.", decimal))
		table.insert(parts, Text.get(use, `petbonus.{b.stat}`, { v = v }))
	end
	return table.concat(parts, " · ")
end

local function Wardrobe(scope: Scope, props: Props?): Fusion.Child
	local start = WardrobeStart.kind
	local startTry = WardrobeStart.try and Cosmetics.get(WardrobeStart.try)
	WardrobeStart.kind = nil
	WardrobeStart.try = nil
	if startTry then
		start = startTry.kind -- S120: the tab of the tried-on cosmetic
	end
	local kind = scope:Value(if start and table.find(Cosmetics.kinds, start :: any) then start else "outfit")
	-- review 2026-11-11: the parts from the content's own size (GearLayout.wardrobe)
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.Wardrobe
		return GearLayout.wardrobe(use(view.size) or AREA_PC, use(Device.Touch), use(PhoneLayout.Compact))
	end)
	local function at(pick: (GearLayout.Wardrobe) -> GearLayout.Rect?): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return if r then UDim2.fromOffset(r.left, r.top) else UDim2.new()
		end)
	end
	local function sized(pick: (GearLayout.Wardrobe) -> GearLayout.Rect?): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return if r then UDim2.fromOffset(r.right - r.left, r.bottom - r.top) else UDim2.new()
		end)
	end
	local function previewRect(l: GearLayout.Wardrobe): GearLayout.Rect?
		return l.preview
	end
	local function hintRect(l: GearLayout.Wardrobe): GearLayout.Rect?
		return l.hint
	end
	-- the hint stands under the saved looks while there is room, else behind the (i) at their label
	local hinted = scope:Computed(function(use): boolean
		return use(layout).hint ~= nil
	end)
	-- S123: the group of the kind (two-level tabs)
	local function groupOf(k: string): string
		for _, group in Cosmetics.groups do
			if table.find(group.kinds, k :: any) then
				return group.id
			end
		end
		return Cosmetics.groups[1].id
	end
	local group = scope:Value(groupOf(Fusion.peek(kind)))
	local mountState = State.Value({ "character", "mounts" })
	-- owner 2026-12-12 ("every possible mount to preview here"): the mount the skin is shown on (nil: the active one),
	-- picked with ‹ › over the preview
	local shownMount = scope:Value(nil :: string?)
	-- owner 2026-12-12 ("I can't test an outfit + a dye, so unintuitive"): the outfit and the dye tried last stay on the
	-- preview together while the other tab is browsed (any outfit with any dye, before buying); ✕ takes them off
	local keptOutfit = scope:Value(nil :: string?)
	local keptDye = scope:Value(nil :: string?)
	local tried = scope:Value(if startTry then startTry.id else nil :: string?) -- previewed (not yet equipped) cosmetic
	local account = State.Value({ "account" })
	local shards = State.Value({ "account", "dragonShards" })

	local titleState = State.Value({ "character", "title" }) -- S123: bought titles are worn on the character
	-- S132: the class look of the active character
	local classId = State.Value({ "character", "class" })
	local charLook = State.Value({ "character", "look" })
	local lookFree = State.Value({ "character", "lookFree" })
	local filter = scope:Value("mine") -- "mine" | a class id | "common"
	local function owns(acc: any, def: Cosmetics.Def): boolean
		return CosmeticRules.owns(def, if type(acc) == "table" then acc else nil)
	end
	local function myClass(): string?
		local c = Fusion.peek(classId)
		return if type(c) == "string" then c else nil
	end
	-- owner 2026-12-13: the mount whose looks the mount tab shows (picked with ‹ ›, else the active one, else the horse)
	local function mountShown(use: any?): string
		local picked = if use then use(shownMount) else Fusion.peek(shownMount)
		local state = if use then use(mountState) else Fusion.peek(mountState)
		return picked or Mounts.activeOf(state) or "mount_horse"
	end
	local function equippedOf(acc: any, k: string, use: any?): string?
		if type(acc) ~= "table" then
			return nil
		end
		if k == "outfit" then
			return CharacterLook.outfitOf(acc, myClass()) -- S132: the outfit of the active class
		end
		if k == "mountskin" then
			-- owner 2026-12-13: one look per mount
			local worn = acc.cosmetics.mountSkins
			return if type(worn) == "table" then worn[mountShown(use)] else nil
		end
		return if k == "pet" then acc.pets.equipped else acc.cosmetics.equipped[k]
	end
	-- S132: the class the filter shows (nil = "My class" / "Shared": the active class)
	local function filterClass(f: string): string?
		return if f ~= "mine" and f ~= "common" then f else nil
	end
	-- S123: the preview of an emote or a level-up effect; 2026-12-09: in the window's preview (it played on the own
	-- character in the world, hidden behind the window): tried on, then played from the start (`replay`, below)
	local replay: (def: Cosmetics.Def) -> () = function() end
	local function preview(def: Cosmetics.Def)
		if Fusion.peek(tried) ~= def.id then
			tried:set(def.id) -- the rebuild plays it from the start
		else
			replay(def)
		end
		if def.kind == "levelup" then
			Sounds.play("fanfare")
		end
	end

	-- Preview ------------------------------------------------------------------------------------
	local viewport = scope:New("ViewportFrame")({
		Position = at(previewRect),
		Size = sized(previewRect),
		BackgroundColor3 = Theme.Paper.Sunken,
		Ambient = Color3.fromRGB(160, 150, 140),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1, -1),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
		},
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)

	local model: Model? = nil
	local pet: PetActor.Actor? = nil
	local petShown: string? = nil -- which pet `pet` is and where it stands
	local closeUp = PetActor.closeUp()
	local petClose = false
	local rig: PreviewRig.Rig? = nil
	local fx: PreviewFx.Handle? = nil
	local orbit = CHARACTER_ORBIT
	local turn: PreviewTurn.Turn? = nil -- the camera in the player's hand (made with the overlay, below)
	local onMount = false -- the preview shows a mount (it starts from the side)
	local function shownOn(mount: boolean)
		if mount ~= onMount then
			onMount = mount
			local t = turn
			if t then
				t.front(if mount then PreviewOrbit.SIDE else PreviewOrbit.THREE_QUARTER)
			end
		end
	end
	-- the camera to the pet (its tab) or back to the figure; the view starts anew at each change
	local function showClose(actor: PetActor.Actor?)
		closeUp.set(actor)
		local close = actor ~= nil
		if close ~= petClose then
			petClose = close
			local t = turn
			if t then
				t.front()
				t.state.yaw = t.state.goal
			end
		end
	end
	-- The pet of the preview (nil: none), in front of the figure (`close`) or beside it. The same one in the same place
	-- stays as it is: the account changes often (a pet's experience, gold) and it would stand up again every time.
	local function showPet(id: string?, close: boolean)
		local key = if id then `{id}/{close}` else nil
		if key ~= petShown then
			petShown = key
			if pet then
				pet.stop()
			end
			pet = if id then PetActor.new(viewport, id, if close then PET_CLOSE else PET_BESIDE) else nil
		end
		showClose(if close then pet else nil)
	end
	local function clear()
		if rig then
			rig.stop()
			rig = nil
		end
		if fx then
			fx.stop()
			fx = nil
		end
		if model then
			model:Destroy()
			model = nil
		end
	end
	replay = function(def: Cosmetics.Def)
		if def.kind == "emote" and rig then
			rig.play(def.emote, true)
		elseif def.kind == "levelup" and fx then
			fx.replay()
		end
	end
	local function rebuild()
		clear()
		local acc = Fusion.peek(account)
		local triedId = Fusion.peek(tried)
		local triedDef = triedId and Cosmetics.get(triedId)
		-- S97: the mount skin tab (or a tried-on mount skin) shows the active mount instead of the character.
		if Fusion.peek(kind) == "mountskin" or (triedDef and triedDef.kind == "mountskin") then
			orbit = MOUNT_ORBIT
			showPet(nil, false)
			shownOn(true)
			-- owner 2026-12-13: a tried look shows on the mount it fits, otherwise the shown mount wears its own look
			local tryingSkin = triedDef ~= nil and triedDef.kind == "mountskin"
			local mountId = if tryingSkin and triedDef and triedDef.mount then triedDef.mount else mountShown()
			local skinId = if tryingSkin and triedDef then triedDef.id else equippedOf(acc, "mountskin")
			local mount = MountLook.preview(mountId, skinId)
			if mount then
				mount:PivotTo(mount:GetPivot() * CFrame.new(0, -3, 0))
				mount.Parent = viewport
				model = mount
			end
			return
		end
		orbit = CHARACTER_ORBIT
		shownOn(false)
		if type(acc) ~= "table" then
			showPet(nil, false)
			return
		end
		local look = table.clone(acc.cosmetics.equipped)
		local petId = acc.pets.equipped
		local trying = Fusion.peek(tried)
		local def = trying and Cosmetics.get(trying)
		-- S132: the outfit of the active class (or the tried one); the class default with CLASS_DEFAULT
		local mine = myClass()
		local outfitId = CharacterLook.outfitOf(acc, mine)
		if trying == CLASS_DEFAULT then
			outfitId = nil
		end
		local otherClass: string? = nil
		-- the outfit and the dye kept from the outfit and dye tabs (owner 2026-12-12)
		local shownKindNow = Fusion.peek(kind)
		local together = shownKindNow == "outfit"
			or shownKindNow == "dye"
			or (def ~= nil and (def.kind == "outfit" or def.kind == "dye"))
		local keptOutfitDef = if together then Cosmetics.get(Fusion.peek(keptOutfit) or "") else nil
		local keptDyeId = if together then Fusion.peek(keptDye) else nil
		if keptOutfitDef and keptOutfitDef.kind == "outfit" and not (def and def.kind == "outfit") then
			outfitId = keptOutfitDef.id
			if keptOutfitDef.class ~= nil and keptOutfitDef.class ~= mine then
				otherClass = keptOutfitDef.class
			end
		end
		if keptDyeId and not (def and def.kind == "dye") then
			look.dye = keptDyeId
		end
		if def then
			if def.kind == "pet" then
				petId = def.id
			elseif def.kind == "outfit" then
				outfitId = def.id
				if def.class ~= nil and def.class ~= mine then
					otherClass = def.class
				end
			elseif def.kind ~= "look" then -- owner 2026-12-07: a "look" one goes over the character's look (below)
				look[def.kind] = def.id
			end
		end
		if look.light and LightLook.ready(look.light) then
			orbit = LIGHT_ORBIT
		end
		if Fusion.peek(kind) == "outfit" and otherClass == nil then
			local shown = filterClass(Fusion.peek(filter))
			if shown and shown ~= mine then
				otherClass = shown
				local keptHere = keptOutfitDef ~= nil and keptOutfitDef.class == shown and outfitId == keptOutfitDef.id
				if not (def and def.kind == "outfit" and def.class == shown) and not keptHere then
					outfitId = nil -- the shown class's default outfit
				end
			end
		end
		local avatar = acc.settings.robloxAvatar == true
		-- owner 2026-12-11: the Roblox avatar wears nothing of the game's look, so an outfit, a dye or a look shown here
		-- is the game outfit worn after the switch (the mannequin in the class look)
		local shownKind = Fusion.peek(kind)
		if shownKind == "outfit" or shownKind == "dye" or shownKind == "look" then
			avatar = false
		end
		-- owner 2026-12-07: a tried "look" cosmetic: its choice over the character's look, in the class look
		local shownLook: any = Fusion.peek(charLook)
		if def and def.kind == "look" and def.unlock then
			local withChoice = table.clone(CharacterLook.normalize(shownLook)) :: any
			withChoice[def.unlock.field] = def.unlock.choice
			withChoice.hairColor = CharacterLook.fitHairColor(withChoice.hair, withChoice.hairColor)
			shownLook = withChoice
			avatar = false
		end
		if otherClass then
			-- another class: the mannequin in that class's look with the character's face, skin and hair
			local figure = AvatarBuild.previewFigure()
			model = figure
			AvatarBuild.applyProcedural(
				figure,
				CharacterLook.resolve({
					classId = otherClass,
					look = shownLook,
					outfitId = outfitId,
					dye = look.dye,
					robloxAvatar = false,
				}),
				true
			)
		else
			local clone = cloneCharacter()
			if not clone then
				showPet(nil, false)
				return
			end
			model = clone
			if mine then
				local spec = CharacterLook.resolve({
					classId = mine,
					look = shownLook,
					outfitId = outfitId,
					dye = look.dye,
					robloxAvatar = avatar,
				})
				-- catalog clothing 2026-11-01: the clone wears the catalog items of the character's description; another
				-- set (a tried outfit with other items) shows the procedural stand-ins, on the mannequin in the class look
				local same = clone:GetAttribute(AvatarBuild.LOOK_KEY) == CharacterLook.lookKey(spec)
				if not same and spec.mode == "class" then
					clone:Destroy()
					local figure = AvatarBuild.previewFigure()
					model = figure
					AvatarBuild.applyProcedural(figure, spec, true)
				else
					-- owner 2026-12-13: a viewport fits no layered clothing (its raw layers stood off the body): the
					-- layered looks' rigid stand-ins, as on the mannequin
					AvatarBuild.applyProcedural(clone, spec, not same, true)
				end
			end
		end
		-- 2026-12-09: standing at rest with the weapon held as in the game, the tried gesture played; the effects drawn
		-- by PreviewFx (a viewport draws no particles or trails; only a tried level-up plays)
		local shown = model :: Model
		PreviewRig.prepare(shown)
		shown.Parent = viewport
		rig = PreviewRig.start(shown)
		if rig and def and def.kind == "emote" and def.emote then
			rig.play(def.emote)
		end
		fx = PreviewFx.start(viewport, shown, look, if def and def.kind == "levelup" then def.id else nil)
		local aura = CosmeticStyles.list[look.aura or ""]
		if aura and aura.ribbons then
			orbit = RIBBON_ORBIT
		end
		showPet(petId, Fusion.peek(kind) == "pet")
	end
	rebuild()
	scope:Observer(tried):onChange(function()
		local id = Fusion.peek(tried)
		local def = id and Cosmetics.get(id)
		if def and def.kind == "outfit" then
			keptOutfit:set(def.id)
		elseif def and def.kind == "dye" then
			keptDye:set(def.id)
		end
		rebuild()
	end)
	scope:Observer(keptOutfit):onChange(rebuild)
	scope:Observer(keptDye):onChange(rebuild)
	scope:Observer(account):onChange(rebuild)
	scope:Observer(kind):onChange(rebuild)
	scope:Observer(filter):onChange(rebuild) -- S132
	scope:Observer(charLook):onChange(rebuild)
	scope:Observer(mountState):onChange(function()
		if Fusion.peek(kind) == "mountskin" and Fusion.peek(shownMount) == nil then
			rebuild()
		end
	end)
	scope:Observer(shownMount):onChange(function()
		-- owner 2026-12-13: a look tried on another mount comes off when the shown mount changes
		local triedDef = Cosmetics.get(Fusion.peek(tried) or "")
		if triedDef and triedDef.kind == "mountskin" and triedDef.mount ~= Fusion.peek(shownMount) then
			tried:set(nil)
		end
		if Fusion.peek(kind) == "mountskin" then
			rebuild()
		end
	end)
	table.insert(scope, function()
		clear()
		showPet(nil, false)
	end)

	-- List ---------------------------------------------------------------------------------------
	-- S123: the purchase spec at the price of the week (sent along: the server refuses another price)
	local function buySpec(def: Cosmetics.Def, price: number, balance: number): PremiumConfirm.Spec
		return {
			name = Text.now(def.nameKey),
			desc = Text.now(`wardrobe.kind.{def.kind}`),
			price = price,
			shards = balance,
			remote = "PremiumBuyCosmetic",
			arg = def.id,
			arg2 = price,
		}
	end
	-- Owner 2026-12-09 ("the wardrobe is all wrong"): the list is the shelf every vendor has (Components/VendorShop):
	-- cards in groups (yours, the offer of the week, for sale, to earn), the name under an owned card and the price
	-- under one for sale, and the bar of the picked (tried-on) card under the shelf: its name, one line (where it comes
	-- from, a pet's two bonuses, why not) and its buttons. A click on a card tries it on, as the rows did.
	local SHELF_GROUPS = { "owned", "weekly", "shop", "earned" }
	local shelfGroups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		for _, id in SHELF_GROUPS do
			table.insert(out, { Id = id, Title = Text.get(use, `wardrobe.shelf.{id}`) })
		end
		return out
	end)
	-- a cosmetic's square: its colour with the glyph, the picture once loaded
	local function swatch(color: string, glyph: string, art: string?): (s: Scope, size: number) -> Instance
		return function(s: Scope, size: number): Instance
			return s:New("TextLabel")({
				Size = UDim2.fromOffset(size, size),
				BackgroundColor3 = Theme.tint(color),
				Text = s:Computed(function(use): string
					return if art and UiArtState.ready(use, art) then "" else glyph
				end),
				TextScaled = true,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Plain,
				TextStrokeTransparency = 0.4,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 8),
						PaddingBottom = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 8),
					}),
					if art then ArtIcon.Image(s, { Key = art, Corner = Theme.Corner.Small }) else nil :: any,
				} :: any,
			})
		end
	end
	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local list: { VendorShop.Entry } = {}
		local acc = use(account)
		local k = use(kind)
		local now = use(WeeklyClock.WeekStart)
		local offer = WeeklyOffer.at(now)
		local equipped = if k == "title" then nil else equippedOf(acc, k, use)
		local wornTitle = use(titleState)
		local shownMountId = if k == "mountskin" then mountShown(use) else nil
		local balance = use(shards) or 0
		use(Text.Lang)
		-- S132: the class filter of the outfits and the class's default outfit first
		local mine = use(classId)
		local f = use(filter)
		local shownClass = if k == "outfit" then (filterClass(f) or (if f == "mine" then mine else nil)) else nil
		if type(shownClass) == "string" then
			local classLook = ClassLooks.get(shownClass)
			local isMine = shownClass == mine
			local isOn = isMine and equipped == nil
			local class = Classes.get(shownClass)
			local name = Text.get(use, if classLook then classLook.nameKey else "wardrobe.classDefault")
			local note = Text.get(use, "wardrobe.classDefault")
			if not isMine then
				local className = if class then Text.get(use, class.nameKey) else shownClass
				note = VendorShop.red(Text.get(use, "wardrobe.onlyFor", { class = className }))
			end
			table.insert(list, {
				Key = CLASS_DEFAULT,
				Group = "owned",
				Name = if isOn then `✓ {name}` else name,
				Icon = swatch(
					if classLook then classLook.outfit.colors.main else UiPalette.neutral.swatch,
					if class then class.icon else "",
					nil
				),
				Tip = name,
				Caption = name,
				Badge = if isOn then "✓" else nil,
				Dim = not isMine,
				Note = note,
				Actions = if isOn
					then {}
					else {
						{
							Text = Text.get(use, "wardrobe.wear"),
							Variant = "secondary",
							Disabled = not isMine,
							Run = function()
								invoke("CosmeticEquip", "outfit", nil)
							end,
						},
					},
			})
		end
		-- a dye the worn outfit does not take is neither bought nor put on (CosmeticService.DyeRefusal)
		local noDye = k == "dye" and not BodyB.takesDye(CharacterLook.bodyBOf(CharacterLook.outfitOf(acc, mine), mine))
		for _, def in Cosmetics.list do
			if def.kind ~= k then
				continue
			end
			if k == "light" and not CosmeticLook.offered(def) and not owns(acc, def) then
				continue -- 2026-12-22: not released yet, or its model is not in the place
			end
			if k == "mountskin" and def.mount ~= shownMountId then
				continue -- owner 2026-12-13: only the looks of the shown mount
			end
			if k == "outfit" then
				if f == "mine" and def.class ~= nil and def.class ~= mine then
					continue
				elseif f == "common" and def.class ~= nil then
					continue
				elseif filterClass(f) and def.class ~= f then
					continue
				end
			end
			-- S132: an outfit of another class: bought like any cosmetic, never worn by this class
			local otherClass = k == "outfit" and def.class ~= nil and def.class ~= mine
			local onlyFor: string? = nil
			if otherClass then
				local class = Classes.get(def.class :: string)
				onlyFor = Text.get(
					use,
					"wardrobe.onlyFor",
					{ class = if class then Text.get(use, class.nameKey) else def.class }
				)
			end
			local isOwned = owns(acc, def)
			local isOn = if k == "title" then def.title ~= nil and wornTitle == def.title else equipped == def.id
			local price = WeeklyOffer.priceOf(def.id, now) or def.price
			local inOffer = table.find(offer.items, def.id) ~= nil
			-- S97: earned in the game (or S123: in a starter pack), not for sale
			local earned = def.obtain ~= nil and not isOwned
			local name = Text.get(use, def.nameKey)
			local notes: { string } = {}
			if isOwned and def.free == true then
				table.insert(notes, Text.get(use, "wardrobe.free"))
			elseif isOwned then
				table.insert(notes, Text.get(use, "premium.owned"))
			elseif earned then
				table.insert(notes, obtainText(use, def))
			elseif price < def.price then
				table.insert(notes, `<s>{Format.number(def.price)}</s> · {Text.get(use, "wardrobe.weekly")}`)
			elseif inOffer then
				table.insert(notes, Text.get(use, "wardrobe.weekly"))
			end
			-- owner 2026-12-09: a pet's two small bonuses
			local bonus = if k == "pet" then petBonusText(use, def.id) else ""
			if bonus ~= "" then
				table.insert(notes, bonus)
			end
			if onlyFor then
				table.insert(notes, VendorShop.red(onlyFor))
			end
			if noDye then
				table.insert(notes, VendorShop.red(Text.get(use, "wardrobe.error.noDye")))
			end
			local actions: { VendorShop.Action } = {}
			-- S123: emotes and level-up effects also preview before buying
			if (k == "emote" and not isOwned) or k == "levelup" then
				table.insert(actions, {
					Text = Text.get(use, "wardrobe.preview"),
					Variant = "secondary",
					Width = 110,
					Run = function()
						preview(def)
					end,
				})
			end
			if isOn then
				table.insert(actions, {
					Text = Text.get(use, "wardrobe.takeOff"),
					Variant = "secondary",
					Run = function()
						if k == "title" then
							invoke("SetTitle", nil) -- hides the title (Titles.NONE)
						else
							invoke("CosmeticEquip", def.kind, nil, def.mount)
						end
					end,
				})
			elseif isOwned then
				table.insert(actions, {
					Text = Text.get(
						use,
						if k == "emote"
							then "wardrobe.preview"
							elseif k == "look" then "wardrobe.changeLook"
							else "wardrobe.wear"
					),
					Variant = "secondary",
					Disabled = otherClass or noDye,
					Run = function()
						if k == "look" then
							local open = props and props.OpenLook -- owner 2026-12-07: worn through the look window
							if open then
								open()
							end
						elseif k == "emote" then
							preview(def)
						elseif k == "title" then
							invoke("SetTitle", def.title)
						else
							invoke("CosmeticEquip", def.kind, def.id)
						end
					end,
				})
			elseif not earned then
				local short = balance < price
				if short then
					table.insert(notes, VendorShop.red(Text.get(use, "error.notEnoughShards")))
				end
				table.insert(actions, {
					Text = Text.get(use, "wardrobe.buy"),
					Disabled = short or noDye,
					Run = function()
						-- S120: every purchase for Dragon Currency asks first.
						PremiumConfirm.ask(buySpec(def, price, Fusion.peek(shards) or 0))
					end,
				})
			end
			local group = if isOwned then "owned" elseif earned then "earned" elseif inOffer then "weekly" else "shop"
			table.insert(list, {
				Key = def.id,
				Group = group,
				Name = if isOn then `✓ {name}` else name,
				Price = if isOwned or earned then nil else { currency = "dragon", amount = price },
				Icon = swatch(def.color, def.icon, UiArt.cosmetic(def.id)),
				Tip = name,
				TipDetails = if bonus ~= "" then bonus else nil,
				Caption = if isOwned or earned then name else nil,
				Badge = if isOn then "✓" elseif price < def.price and not isOwned then "%" else nil,
				Dim = earned or (otherClass and isOwned),
				Note = table.concat(notes, " · "),
				Actions = actions,
			})
		end
		return list
	end)
	-- the picked card is the tried one; a picked card of another tab stays tried on
	local picked = scope:Value(Fusion.peek(tried))
	scope:Observer(picked):onChange(function()
		local key = Fusion.peek(picked)
		if Fusion.peek(tried) ~= key then
			tried:set(key)
		end
	end)
	scope:Observer(tried):onChange(function()
		local key = Fusion.peek(tried)
		if Fusion.peek(picked) ~= key then
			picked:set(key)
		end
	end)
	local barAmount = scope:Value(1)

	local openShop = props and props.OpenShop

	-- S121: saved looks ---------------------------------------------------------------------------
	local outfits = State.Value({ "account", "outfits" })
	local passes = State.Value({ "passes" })
	local selectedOutfit = scope:Value(1)
	local function outfitAt(list: any, i: number): any
		local outfit = if type(list) == "table" then list[i] else nil
		if type(outfit) ~= "table" or type(outfit.equipped) ~= "table" then
			return nil
		end
		if next(outfit.equipped) == nil and outfit.pet == nil then
			return nil
		end
		return outfit
	end
	local slots = scope:Computed(function(use): number
		local owned = use(passes)
		return Premium.outfitSlots(if type(owned) == "table" then owned else {})
	end)
	local function outfitNames(use: Fusion.Use, outfit: any): string
		local names = {}
		for _, k in Cosmetics.kinds do
			local id = if k == "pet" then outfit.pet else outfit.equipped[k]
			local def = if type(id) == "string" then Cosmetics.get(id) else nil
			if def then
				table.insert(names, Text.get(use, def.nameKey))
			end
		end
		return table.concat(names, ", ")
	end
	local tiles: { any } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 6),
		}),
	}
	for i = 1, Products.OUTFITS_PLUS do
		local locked = scope:Computed(function(use): boolean
			return i > use(slots)
		end)
		local tile = scope:New("TextButton")({
			LayoutOrder = i,
			Size = UDim2.fromOffset(OUTFIT_TILE, OUTFIT_TILE),
			AutoButtonColor = false,
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = scope:Computed(function(use): number
				return if outfitAt(use(outfits), i) == nil or use(locked) then 0.55 else 0.1
			end),
			Text = scope:Computed(function(use): string
				return if use(locked) then "■" else tostring(i)
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(locked) then Theme.Paper.TextMuted else Theme.Paper.Text
			end),
			[OnEvent("Activated")] = function()
				Sounds.play("click")
				if Fusion.peek(locked) then
					-- the Wardrobe+ card is on the Passes tab (never a dead tile)
					if openShop then
						openShop("passes")
					else
						Toast.push(Text.now("wardrobe.error.outfitLocked"), "error")
					end
					return
				end
				selectedOutfit:set(i)
				-- owner 2026-12-13: a saved look goes on with the click on its tile (the Wear button under the tiles is
				-- gone); an empty tile is only picked for "Save current"
				if outfitAt(Fusion.peek(outfits), i) ~= nil then
					invoke("OutfitWear", i)
				end
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = scope:Computed(function(use): Color3
						return if use(selectedOutfit) == i and not use(locked)
							then Theme.Brass.Frame
							else Theme.Paper.Rule
					end),
					Thickness = scope:Computed(function(use): number
						return if use(selectedOutfit) == i and not use(locked)
							then Theme.Stroke.Thick
							else Theme.Stroke.Thin
					end),
				}),
				-- the colour of the saved outfit (or a gold dot) on a saved look
				scope:New("Frame")({
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.new(1, -4, 1, -4),
					Size = UDim2.fromOffset(10, 10),
					Visible = scope:Computed(function(use): boolean
						return outfitAt(use(outfits), i) ~= nil and not use(locked)
					end),
					BackgroundColor3 = scope:Computed(function(use): Color3
						local outfit = outfitAt(use(outfits), i)
						local def = outfit and outfit.equipped.outfit and Cosmetics.get(outfit.equipped.outfit)
						return if def then Theme.tint(def.color) else Theme.Paper.Label
					end),
					[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
				}),
			},
		}) :: GuiObject
		Tooltip.attach(
			scope,
			tile,
			scope:Computed(function(use): string
				if use(locked) then
					return Text.get(use, "wardrobe.outfit.locked")
				end
				local outfit = outfitAt(use(outfits), i)
				if outfit == nil then
					return Text.get(use, "wardrobe.outfit.empty")
				end
				-- S132: the class the look was saved on; owner 2026-12-13: a click puts it on
				local wearHint = Text.get(use, "wardrobe.outfit.clickToWear")
				local class = if type(outfit.class) == "string" then Classes.get(outfit.class) else nil
				if class then
					local saved = Text.get(use, "wardrobe.set.class", { class = Text.get(use, class.nameKey) })
					return `{outfitNames(use, outfit)} · {saved} · {wearHint}`
				end
				return `{outfitNames(use, outfit)} · {wearHint}`
			end)
		)
		table.insert(tiles, tile)
	end
	local outfitRow = scope:New("Frame")({
		Position = at(function(l: GearLayout.Wardrobe): GearLayout.Rect?
			return l.outfits
		end),
		Size = sized(function(l: GearLayout.Wardrobe): GearLayout.Rect?
			return l.outfits
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Size = UDim2.new(1, 0, 0, 20),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "wardrobe.outfits"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- review 2026-11-11: on a low screen the hint line's text behind an (i) at the label's right end (right of
			-- the five tiles); the mount skins' line on their tab
			InfoTip.new(scope, {
				Name = "HintInfo",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, 0, 0, 10),
				Visible = scope:Computed(function(use): boolean
					return not use(hinted) and use(group) ~= TRANSMOG
				end),
				Text = scope:Computed(function(use): string
					if use(kind) == "mountskin" then
						return Text.get(use, "wardrobe.mountskin.hint")
					end
					local g = use(group)
					local info = `{Text.get(use, "wardrobe.hint.short")} {Text.get(use, "wardrobe.hint.info")}`
					return if g == "marks" or g == "gestures"
						then `{info} {Text.get(use, "wardrobe.hint.social")}`
						else info
				end),
			}),
			scope:New("Frame")({
				Position = UDim2.fromOffset(0, 22),
				Size = UDim2.new(1, 0, 0, OUTFIT_TILE),
				BackgroundTransparency = 1,
				[Children] = tiles :: any,
			}),
			-- owner 2026-12-13 ("two Wear buttons, the one under the looks does nothing"): no Wear button here any
			-- more, a click on a saved look's tile puts it on (above); the one Wear is the picked card's
			Button(scope, {
				Position = UDim2.fromOffset(0, 22 + OUTFIT_TILE + 6),
				Size = UDim2.new(1, 0, 0, 44),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "wardrobe.outfit.save"),
				Disabled = scope:Computed(function(use): boolean
					return use(selectedOutfit) > use(slots)
				end),
				OnClick = function()
					local i = Fusion.peek(selectedOutfit)
					if outfitAt(Fusion.peek(outfits), i) == nil then
						invoke("OutfitSave", i)
						return
					end
					PremiumConfirm.modal({
						Title = Text.now("wardrobe.outfits"),
						Message = Text.now("wardrobe.outfit.overwrite", { n = i }),
						ConfirmText = Text.now("wardrobe.outfit.save"),
						CancelText = Text.now("common.cancel"),
						OnConfirm = function(_text: string): (boolean, string?)
							invoke("OutfitSave", i)
							return true, nil
						end,
					})
				end,
			}),
		},
	})

	-- S132: the class filter tabs of the outfit list
	local filterTabs = { { id = "mine", label = Text.T(scope, "wardrobe.filter.mine") } }
	for _, id in Classes.order do
		local class = Classes.get(id)
		if class then
			table.insert(filterTabs, { id = id :: string, label = Text.T(scope, class.nameKey) })
		end
	end
	table.insert(filterTabs, { id = "common", label = Text.T(scope, "wardrobe.filter.common") })

	-- S123: two-level tabs: the groups, then the kinds of the chosen group (both scroll sideways on a phone)
	local groupTabs = {}
	for _, g in Cosmetics.groups do
		table.insert(groupTabs, { id = g.id, label = Text.T(scope, `wardrobe.group.{g.id}`) })
	end
	-- S154: the collection of item looks (WardrobeTransmog), a group of its own without kinds
	table.insert(groupTabs, { id = TRANSMOG, label = Text.T(scope, "wardrobe.tab.transmog") })
	local notTransmog = scope:Computed(function(use): boolean
		return use(group) ~= TRANSMOG
	end)
	scope:Observer(group):onChange(function()
		local g = Fusion.peek(group)
		if groupOf(Fusion.peek(kind)) ~= g then
			for _, entry in Cosmetics.groups do
				if entry.id == g then
					kind:set(entry.kinds[1])
				end
			end
		end
	end)
	-- 2026-12-22: the tab of the worn lights only while there is one to show (offered, or the account's own)
	local lightsShown = scope:Computed(function(use): boolean
		local acc = use(account)
		for id in CosmeticLights.list do
			local def = Cosmetics.get(id)
			if def and (CosmeticLook.offered(def) or owns(acc, def)) then
				return true
			end
		end
		return false
	end)
	local kindTabs = scope:Computed(function(use, s: Scope): Instance
		local g = use(group)
		if g == TRANSMOG then
			return s:New("Frame")({ Name = "NoKinds", Size = UDim2.new(), BackgroundTransparency = 1 })
		end
		local tabs = {}
		for _, entry in Cosmetics.groups do
			if entry.id == g then
				for _, k in entry.kinds do
					if k == "light" and not use(lightsShown) then
						continue
					end
					table.insert(tabs, { id = k :: string, label = Text.T(s, `wardrobe.kind.{k}`) })
				end
			end
		end
		return Tabs(s, { Selected = kind, Tabs = tabs, Scroll = true, Position = UDim2.fromOffset(0, KIND_TABS_Y) })
	end)

	-- S123: what the tried-on (or worn) cosmetic of the open kind looks like, over the preview
	local function shownOf(use: Fusion.Use, k: string): Cosmetics.Def?
		local triedId = use(tried)
		local triedDef = if triedId then Cosmetics.get(triedId) else nil
		if triedDef and triedDef.kind == k then
			return triedDef
		end
		local acc = use(account)
		if k == "title" then
			local worn = use(titleState)
			local def = if type(worn) == "string" then TitleData.get(worn) else nil
			if def and (def.req :: any).kind == "cosmetic" then
				return Cosmetics.get((def.req :: any).id)
			end
			return nil
		end
		local id = equippedOf(acc, k, use)
		return if type(id) == "string" then Cosmetics.get(id) else nil
	end
	-- owner 2026-12-11: one side of the game outfit / Roblox avatar switch (lit while it is the worn one)
	local function modeButton(s: Scope, order: number, avatarSide: boolean): Instance
		local on = s:Computed(function(use): boolean
			local acc = use(account)
			local avatar = type(acc) == "table" and acc.settings.robloxAvatar == true
			return avatar == avatarSide
		end)
		return Button(s, {
			Name = if avatarSide then "AvatarMode" else "ClassMode",
			LayoutOrder = order,
			Size = UDim2.new(0.5, -3, 1, 0),
			Variant = s:Computed(function(use): any
				return if use(on) then "primary" else "secondary"
			end),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(s, if avatarSide then "wardrobe.mode.avatar" else "wardrobe.mode.class"),
			OnClick = function()
				if not Fusion.peek(on) then
					Sounds.play("click")
					Net.Send("SetSetting", "robloxAvatar", avatarSide)
				end
			end,
		})
	end
	local overlay = scope:New("Frame")({
		Name = "PreviewOverlay",
		Position = at(previewRect),
		Size = sized(previewRect),
		BackgroundTransparency = 1,
		ZIndex = 5,
		[Children] = {
			-- owner 2026-12-12: every mount to try a mount skin on (‹ name ›), the active one first
			(function(): any
				local function current(): string
					return Fusion.peek(shownMount) or Mounts.activeOf(Fusion.peek(mountState)) or "mount_horse"
				end
				local function step(by: number)
					local list = MountData.list
					local index = 1
					for i, m in list do
						if m.id == current() then
							index = i
						end
					end
					shownMount:set(list[(index - 1 + by) % #list + 1].id)
				end
				local function arrow(name: string, glyph: string, x: number, by: number): any
					return scope:New("TextButton")({
						Name = name,
						AnchorPoint = Vector2.new(x, 0),
						Position = UDim2.fromScale(x, 0),
						Size = UDim2.fromOffset(30, 30),
						BackgroundColor3 = Theme.Paper.Raised,
						BackgroundTransparency = 0.2,
						Text = glyph,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Text,
						AutoButtonColor = true,
						[OnEvent("Activated")] = function()
							step(by)
						end,
						[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
					}) :: any
				end
				return scope:New("Frame")({
					Name = "MountPick",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.new(0.5, 0, 0, 10),
					Size = UDim2.new(1, -60, 0, 30),
					BackgroundTransparency = 1,
					ZIndex = 6,
					Visible = scope:Computed(function(use): boolean
						local id = use(tried)
						local def = id and Cosmetics.get(id)
						return use(kind) == "mountskin" or (def ~= nil and def.kind == "mountskin")
					end),
					[Children] = {
						arrow("Prev", "‹", 0, -1),
						arrow("Next", "›", 1, 1),
						scope:New("TextLabel")({
							Name = "MountName",
							AnchorPoint = Vector2.new(0.5, 0),
							Position = UDim2.fromScale(0.5, 0),
							Size = UDim2.new(1, -72, 1, 0),
							BackgroundColor3 = Theme.Paper.Raised,
							BackgroundTransparency = 0.35,
							Text = scope:Computed(function(use): string
								use(shownMount)
								use(mountState)
								local m = MountData.get(current())
								return if m then Text.get(use, m.nameKey) else ""
							end),
							TextTruncate = Enum.TextTruncate.None,
							TextScaled = false,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
						}),
					},
				}) :: any
			end)(),
			-- owner 2026-12-12: what the preview wears on the outfit and dye tabs (outfit + dye), ✕ back to the worn ones,
			-- (i) what a dye is
			scope:New("Frame")({
				Name = "TryOn",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 10),
				Size = UDim2.new(1, -20, 0, 28),
				BackgroundColor3 = Theme.Paper.Raised,
				BackgroundTransparency = 0.3,
				ZIndex = 6,
				Visible = scope:Computed(function(use): boolean
					local k = use(kind)
					return k == "outfit" or k == "dye"
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("TextLabel")({
						Name = "Combo",
						Position = UDim2.fromOffset(8, 0),
						Size = UDim2.new(1, -66, 1, 0),
						BackgroundTransparency = 1,
						TextXAlignment = Enum.TextXAlignment.Left,
						Text = scope:Computed(function(use): string
							local acc = use(account)
							local outfit = Cosmetics.get(use(keptOutfit) or "")
							local dye = Cosmetics.get(use(keptDye) or "")
							local wornDye = if type(acc) == "table"
								then Cosmetics.get(acc.cosmetics.equipped.dye or "")
								else nil
							local outfitName = if outfit
								then Text.get(use, outfit.nameKey)
								else Text.get(use, "wardrobe.try.worn")
							local d = dye or wornDye
							local shownLook = if outfit then outfit.id else CharacterLook.outfitOf(acc, use(classId))
							if d and not BodyB.takesDye(CharacterLook.bodyBOf(shownLook, use(classId))) then
								return `{outfitName}: {Text.get(use, "wardrobe.try.refused")}`
							end
							local dyeName = if d then Text.get(use, d.nameKey) else Text.get(use, "wardrobe.try.noDye")
							return `{outfitName} + {dyeName}`
						end),
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
					}),
					InfoTip.new(scope, {
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -34, 0.5, 0),
						Title = Text.T(scope, "wardrobe.try.title"),
						Text = Text.T(scope, "wardrobe.try.info"),
					}),
					scope:New("TextButton")({
						Name = "Reset",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -4, 0.5, 0),
						Size = UDim2.fromOffset(24, 24),
						BackgroundTransparency = 1,
						Text = "×",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						Visible = scope:Computed(function(use): boolean
							return use(keptOutfit) ~= nil or use(keptDye) ~= nil
						end),
						[OnEvent("Activated")] = function()
							keptOutfit:set(nil)
							keptDye:set(nil)
							tried:set(nil)
						end,
					}),
				},
			}),
			-- the portrait frame
			PortraitFrame(scope, {
				Name = "FramePreview",
				-- the thickest frame's glow stays inside the preview (owner 2026-12-09: rings were cut)
				Position = UDim2.fromOffset(CosmeticRules.frameReach(120), CosmeticRules.frameReach(120)),
				Size = 120,
				FrameId = scope:Computed(function(use): string?
					local def = shownOf(use, "frame")
					return if def then def.id else nil
				end),
				ClassColor = Theme.Paper.Heading,
				Visible = scope:Computed(function(use): boolean
					return use(kind) == "frame"
				end),
				Content = scope:New("TextLabel")({
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local id = use(classId)
						local class = if type(id) == "string" then Classes.get(id) else nil
						return if class then class.icon else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Hero,
					TextColor3 = Theme.Paper.Heading,
				}),
			}),
			-- the title over the character (nameplate style)
			scope:New("TextLabel")({
				Name = "TitlePreview",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 16),
				Size = UDim2.new(1, -20, 0, 30),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(kind) == "title" and shownOf(use, "title") ~= nil
				end),
				Text = scope:Computed(function(use): string
					local def = shownOf(use, "title")
					local title = def and def.title and TitleData.get(def.title)
					return if title then `« {Text.get(use, title.nameKey)} »` else ""
				end),
				TextColor3 = scope:Computed(function(use): Color3
					local def = shownOf(use, "title")
					local title = def and def.title and TitleData.get(def.title)
					return if title then Theme.readable(title.color, "paper") else Theme.Paper.Text
				end),
				TextStrokeTransparency = 0.4,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Large,
			}),
			-- S132: "Change appearance" (the look window) and the mode line over the preview of the look group
			Button(scope, {
				Name = "ChangeLook",
				-- under the try-on line of the outfit and dye tabs (Studio test 2026-12-14: the line covered it)
				Position = scope:Computed(function(use): UDim2
					local k = use(kind)
					return UDim2.fromOffset(10, if k == "outfit" or k == "dye" then 44 else 10)
				end),
				Size = UDim2.fromOffset(190, 44),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Visible = scope:Computed(function(use): boolean
					return use(group) == "look" and props ~= nil and props.OpenLook ~= nil
				end),
				Text = scope:Computed(function(use): string
					return Text.get(
						use,
						if use(lookFree) == true then "wardrobe.changeLookFree" else "wardrobe.changeLook"
					)
				end),
				OnClick = function()
					local open = props and props.OpenLook
					if open then
						open()
					end
				end,
			}),
			-- owner 2026-12-15 (pets variant A): "My pet" over the preview of the pet tab opens the pet window
			Button(scope, {
				Name = "OpenPet",
				Position = UDim2.fromOffset(10, 10),
				Size = UDim2.fromOffset(190, 44),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Visible = scope:Computed(function(use): boolean
					local acc = use(account)
					local has = type(acc) == "table" and acc.pets.equipped ~= nil
					return use(kind) == "pet" and has and props ~= nil and props.OpenPet ~= nil
				end),
				Text = Text.T(scope, "pet.open"),
				OnClick = function()
					local open = props and props.OpenPet
					if open then
						open()
					end
				end,
			}),
			-- owner 2026-12-11: the switch between the game outfit and the own Roblox avatar (the same setting as in the
			-- settings window; the server changes the look), under the preview of the look group
			scope:New("Frame")({
				Name = "LookMode",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -10),
				Size = UDim2.new(1, -20, 0, 40),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(group) == "look"
				end),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					modeButton(scope, 1, false),
					modeButton(scope, 2, true),
				},
			}),
			-- owner 2026-12-09: the two small bonuses of the shown (tried or worn) pet
			scope:New("TextLabel")({
				Name = "PetBonus",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -10),
				Size = UDim2.new(1, -20, 0, 44),
				BackgroundColor3 = Theme.Paper.Surface,
				BackgroundTransparency = 0.25,
				Visible = scope:Computed(function(use): boolean
					local def = shownOf(use, "pet")
					return use(kind) == "pet" and def ~= nil and petBonusText(use, def.id) ~= ""
				end),
				Text = scope:Computed(function(use): string
					local def = shownOf(use, "pet")
					local bonus = if def then petBonusText(use, def.id) else ""
					return Text.get(use, "wardrobe.pet.bonus", { bonus = bonus })
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Success,
				[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
			}),
			-- owner 2026-12-11: over the switch, why an outfit or a dye does not show on the Roblox avatar
			scope:New("TextLabel")({
				Name = "PreviewNote",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -56),
				Size = UDim2.new(1, -20, 0, 44),
				BackgroundColor3 = Theme.Paper.Surface,
				BackgroundTransparency = 0.25,
				Visible = scope:Computed(function(use): boolean
					local acc = use(account)
					local avatar = type(acc) == "table" and acc.settings.robloxAvatar == true
					local k = use(kind)
					return avatar and use(group) == "look" and (k == "outfit" or k == "dye" or k == "look")
				end),
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(kind) == "dye" then "wardrobe.dye.avatar" else "wardrobe.outfit.avatar")
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
			}),
		},
	})
	-- 2026-12-09: the preview turns only by the player's hand; its drag area and ◀ ▶ lie in the overlay, under the
	-- overlay's own buttons
	turn = PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Parent = overlay :: Frame,
		Yaw = if onMount then PreviewOrbit.SIDE else PreviewOrbit.THREE_QUARTER,
		Aim = function(): (Vector3, number)
			local at = if orbit == LIGHT_ORBIT then LIGHT_LOOK_AT else LOOK_AT
			return closeUp.aim(at, orbit / math.cos(PreviewOrbit.PITCH), camera, viewport)
		end,
		Spin = closeUp.spin,
	})
	-- the bar of the picked card (VendorShop.bar; the hint while none is picked), its own width measured
	local barView = ViewSize.new(scope)
	local barFrame = scope:New("Frame")({
		Name = "PickBar",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, VendorShop.BAR),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		Visible = notTransmog,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			barView.ruler,
			scope:Computed(function(use, s: Scope): { Instance }
				local size = use(barView.size)
				local width = if size
					then size.w
					else AREA_PC.w - GearLayout.WARDROBE.preview - GearLayout.WARDROBE.gutter
				local entry = VendorShop.find(use(entries), use(picked))
				if entry == nil then
					return {
						s:New("TextLabel")({
							Name = "Hint",
							Position = UDim2.fromOffset(8, 0),
							Size = UDim2.new(1, -16, 1, 0),
							BackgroundTransparency = 1,
							Text = Text.get(use, "wardrobe.pick"),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextWrapped = true,
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
					}
				end
				return VendorShop.bar(s, use, entry, barAmount, width)
			end) :: any,
		},
	})
	barView.watch(barFrame)
	local root = scope:New("Frame")({
		Name = "Wardrobe",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			viewport :: Instance,
			overlay,
			outfitRow,
			scope:New("Frame")({
				Position = at(hintRect),
				Size = sized(hintRect),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(hinted) and use(kind) ~= "mountskin" and use(group) ~= TRANSMOG
				end),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Top,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					scope:New("TextLabel")({
						LayoutOrder = 1,
						Size = UDim2.new(),
						AutomaticSize = Enum.AutomaticSize.XY,
						BackgroundTransparency = 1,
						Text = Text.T(scope, "wardrobe.hint.short"),
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
					}),
					-- S123: the marks and gestures are seen by others (one more sentence)
					InfoTip.new(scope, {
						LayoutOrder = 2,
						Text = scope:Computed(function(use): string
							local g = use(group)
							local info = Text.get(use, "wardrobe.hint.info")
							return if g == "marks" or g == "gestures"
								then `{info} {Text.get(use, "wardrobe.hint.social")}`
								else info
						end),
					}),
				},
			}),
			-- S97: an extra line on the mount skin tab (the look works on every mount)
			scope:New("TextLabel")({
				Position = at(hintRect),
				Size = sized(hintRect),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(hinted) and use(kind) == "mountskin"
				end),
				Text = Text.T(scope, "wardrobe.mountskin.hint"),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
			}),
			scope:New("Frame")({
				Position = at(function(l: GearLayout.Wardrobe): GearLayout.Rect?
					return l.right
				end),
				Size = sized(function(l: GearLayout.Wardrobe): GearLayout.Rect?
					return l.right
				end),
				BackgroundTransparency = 1,
				[Children] = {
					Tabs(scope, { Selected = group, Tabs = groupTabs, Scroll = true }),
					kindTabs :: any,
					scope:New("TextLabel")({
						Position = at(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.balance
						end),
						Size = sized(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.balance
						end),
						BackgroundTransparency = 1,
						Visible = notTransmog,
						Text = scope:Computed(function(use): string
							return `◆ {Format.number(use(shards) or 0)}`
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Link,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					-- S120: "Top up" opens the Dragon Shop on the currency tab (44 px high on a phone).
					Button(scope, {
						Position = at(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.topUp
						end),
						Size = sized(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.topUp
						end),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "premium.topUp"),
						Visible = scope:Computed(function(use): boolean
							return openShop ~= nil and use(notTransmog)
						end),
						OnClick = function()
							if openShop then
								openShop()
							end
						end,
					}),
					-- S132: the class filter of the outfits
					scope:New("Frame")({
						Name = "ClassFilter",
						Position = at(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.filter
						end),
						Size = sized(function(l: GearLayout.Wardrobe): GearLayout.Rect?
							return l.filter
						end),
						BackgroundTransparency = 1,
						Visible = scope:Computed(function(use): boolean
							return use(kind) == "outfit" and use(notTransmog)
						end),
						[Children] = Tabs(scope, {
							Selected = filter,
							Tabs = filterTabs,
							Scroll = true,
						}),
					}),
					-- owner 2026-12-09: the shelf of cards (VendorShop) and the bar of the picked card under it
					scope:New("ScrollingFrame")({
						Name = "Shelf",
						Position = scope:Computed(function(use): UDim2
							local l = use(layout)
							return UDim2.fromOffset(0, if use(kind) == "outfit" then l.listTop else l.listTopPlain)
						end),
						Size = scope:Computed(function(use): UDim2
							local l = use(layout)
							local top = if use(kind) == "outfit" then l.listTop else l.listTopPlain
							return UDim2.new(1, 0, 1, -(top + VendorShop.BAR + 6))
						end),
						CanvasSize = UDim2.new(),
						AutomaticCanvasSize = Enum.AutomaticSize.Y,
						ScrollingDirection = Enum.ScrollingDirection.Y,
						BackgroundTransparency = 1,
						BorderSizePixel = 0,
						ScrollBarThickness = 6,
						ScrollBarImageColor3 = Theme.Paper.Rule,
						Visible = notTransmog,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 10),
							}),
							scope:New("UIPadding")({
								PaddingRight = UDim.new(0, 10),
								PaddingBottom = UDim.new(0, 8),
								PaddingLeft = UDim.new(0, Theme.Stroke.Room),
								PaddingTop = UDim.new(0, Theme.Stroke.Room),
							}),
							scope:Computed(function(use, s: Scope): { Instance }
								return VendorShop.shelf(s, use, use(shelfGroups), use(entries), picked, nil)
							end) :: any,
						},
					}),
					barFrame,
					-- S154: the weapon looks (the collection of item looks) under the group tabs
					WardrobeTransmog(scope, {
						Visible = scope:Computed(function(use): boolean
							return not use(notTransmog)
						end),
						Position = UDim2.fromOffset(0, KIND_TABS_Y),
						Size = UDim2.new(1, 0, 1, -KIND_TABS_Y),
						GuideToSmith = props and props.GuideToSmith,
					}),
				},
			}),
		},
	})
	view.watch(root)
	return root
end

return Wardrobe
