--!strict
-- City NPCs on the client: localized nameplates with the service icon and a "Talk [E]" prompt on every NPC
-- model (attribute NpcId). Talking opens the dialog window; its buttons open the service windows (shop,
-- vault, forge, backpacks). Walking away closes them. Services from later sessions say "soon". S104: an NPC the
-- character does not see yet (NpcDef.showFrom, Logic/NpcVisibility) is invisible here, without plate and prompt, and
-- appears as soon as its quest starts (the server refuses to talk with it meanwhile). While hidden its parts do not
-- collide and are not hit by raycasts for this client (the originals come back when it appears).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AlchemyWindow = require(script.Parent.Parent.UI.Screens.AlchemyWindow)
local BackpackShop = require(script.Parent.Parent.UI.Screens.BackpackShop)
local BlacksmithWindow = require(script.Parent.Parent.UI.Screens.BlacksmithWindow)
local DepositWindow = require(script.Parent.Parent.UI.Screens.DepositWindow)
local ExpFreezeWindow = require(script.Parent.Parent.UI.Screens.ExpFreezeWindow)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local ExpReset = require(ReplicatedStorage.Shared.Logic.ExpReset)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local HuntShopWindow = require(script.Parent.Parent.UI.Screens.HuntShopWindow)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local AnglerWindow = require(script.Parent.Parent.UI.Screens.AnglerWindow)
local PortalShopWindow = require(script.Parent.Parent.UI.Screens.PortalShopWindow)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcDialog = require(script.Parent.Parent.UI.Screens.NpcDialog)
local NpcMarkState = require(script.Parent.Parent.UI.NpcMarkState)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local NpcPresence = require(script.Parent.Parent.UI.NpcPresence)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PlateStyle = require(script.Parent.Parent.UI.PlateStyle)
local ShopWindow = require(script.Parent.Parent.UI.Screens.ShopWindow)
local Shops = require(ReplicatedStorage.Shared.Data.Shops)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)
local UnbindPicker = require(script.Parent.Parent.UI.Screens.UnbindPicker)
local WagonWindow = require(script.Parent.Parent.UI.Screens.WagonWindow)
local WanderingMerchantWindow = require(script.Parent.Parent.UI.Screens.WanderingMerchantWindow)

local NpcController = {
	Name = "NpcController",
	Deps = {
		"WindowManager",
		"UIController",
		"QuestController",
		"GuildController",
		"MarketController",
		"NavController",
		"ArenaController", -- S128: the arena shop tab (ArenaController depends on no NPC code)
	},
}

local scope = Fusion.scoped(Fusion)
-- S134k: the same Value as UI/NpcPresence (screens outside the NPC windows read it there)
NpcController.Current = NpcPresence.Current
NpcController.Quests = nil :: any
NpcController.Guild = nil :: any
NpcController.Market = nil :: any
NpcController.Arena = nil :: any
NpcController.Nav = nil :: any
NpcController.Items = nil :: any -- ItemController (not a Dep: it depends on this controller)
-- Target of the forge's upgrade tab ({ location, key }), set by dropping an item on the anvil.
NpcController.UpgradeTarget = scope:Value(nil :: any)
-- S134j: target of the forge's Transmute tab, set by dropping an item on its anvil.
NpcController.RerollTarget = scope:Value(nil :: any)
-- S154: target of the forge's Appearance tab (transmog), set by dropping an item on its anvil.
NpcController.TransmogTarget = scope:Value(nil :: any)
-- S160k: target of the forge's Effect tab ("Change effect"), set by dropping an item on its anvil.
NpcController.EffectTarget = scope:Value(nil :: any)
NpcController.SmithTab = scope:Value("upgrade")
-- Owner 2026-12-15: the Great Forge's crafters, one window each (BlacksmithWindow Mode = the crafter id) with its tab
local CRAFTERS = { "weaponsmith", "armorer", "jeweler" }
local crafterTabs: { [string]: any } = {}
for _, id in CRAFTERS do
	crafterTabs[id] = scope:Value("craft")
end

local WindowManager: any
-- A crafter's forge window (BlacksmithWindow Mode = the crafter id).
local function crafterWindow(s: any, crafter: string): any
	return BlacksmithWindow(s, {
		UpgradeTarget = NpcController.UpgradeTarget,
		RerollTarget = NpcController.RerollTarget,
		TransmogTarget = NpcController.TransmogTarget,
		EffectTarget = NpcController.EffectTarget,
		ShowModal = WindowManager.ShowModal,
		Tab = crafterTabs[crafter],
		Mode = crafter,
	})
end

local CLOSE_DISTANCE = 20
-- Windows of an NPC; closing them goes through WindowRules, so the companion backpack closes with the last.
local SERVICE_WINDOWS = {
	"npc",
	"shop",
	"deposit",
	"blacksmith",
	"weaponsmith",
	"armorer",
	"jeweler",
	"backpacks",
	"alchemy",
	"guildfound",
	"auction",
	"mail",
	"huntshop", -- S134k
	"wanderer", -- S159w
	"portalshop", -- S160k
	"expfreeze", -- shop audit 2026-12-15 (P3): the monk's EXP freeze window
	"angler", -- owner 2026-12-15
	"wagon", -- open world S2: an outpost's wagon (WagonWindow)
}
-- S97: the mounts window opens anywhere (J, the HUD menu); it closes with the NPC's windows only when the
-- stablemaster's dialog opened it. S126: the arena window the same way (U, the HUD menu, the Arena Master).
-- S132: the look window too (the wardrobe opens it anywhere for the free change).
local NPC_OPTIONAL: { string } = { "mounts", "arena", "look" }
local fromNpc: { [string]: boolean } = {}

local function closeServiceWindows()
	WindowManager.CloseMany(SERVICE_WINDOWS)
	for id in fromNpc do
		WindowManager.Close(id)
	end
	table.clear(fromNpc)
end

local SERVICE_TO_WINDOW: { [string]: string } = {
	shop = "shop",
	deposit = "deposit",
	blacksmith = "blacksmith",
	weaponsmith = "weaponsmith", -- owner 2026-12-15: the Great Forge's crafters
	armorer = "armorer",
	jeweler = "jeweler",
	backpacks = "backpacks",
	alchemy = "alchemy",
	mounts = "mounts", -- S97: the stablemaster (MountController registers the window)
	arena = "arena", -- S126: the Arena Master (ArenaController registers the window)
	look = "look", -- S132: the barber (PremiumController registers the window)
	wanderer = "wanderer", -- S159w: the wandering merchant's goods
	portalshop = "portalshop", -- S160k: the Portal Master's teleport stones
	expfreeze = "expfreeze", -- shop audit 2026-12-15 (P3): the Monk of Oblivion's EXP freeze window
	angler = "angler", -- owner 2026-12-15: the Master Angler's rods (AnglerController registers the window)
	wagon = "wagon", -- open world S2: the wagon's destinations (registered below; WagonService)
}

local function heal(npcId: string)
	task.spawn(function()
		local ok, err = Net.Invoke("HealMe", npcId)
		if ok then
			Sounds.play("potion")
			Toast.push(Text.now("heal.done"), "success")
		else
			Toast.push(Text.now(err or "error.internal"), "error")
		end
	end)
end

-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion's "Reset level progress": one confirmation with the level,
-- the progress that goes and the price (Logic/ExpReset); the server checks again and takes the gold.
local function expReset(npcId: string)
	local level = State.Get({ "character", "level" }) or 1
	local exp = State.Get({ "character", "exp" }) or 0
	local gold = State.Get({ "character", "gold" }) or 0
	local ok, err, price = ExpReset.check(level, exp, gold, Config.MaxLevel)
	if not ok and err ~= "shop.error.gold" then
		Sounds.play("error")
		Toast.push(Text.now(err or "error.internal"), "warning")
		return
	end
	local progress = Exp.progress(level, exp, Config.MaxLevel) * 100
	local pct = if progress < 1 then "<1" else tostring(math.floor(progress))
	WindowManager.ShowModal({
		Title = Text.now("expreset.title"),
		Message = Text.now("expreset.message", { level = level, pct = pct, gold = Format.number(price) }),
		Details = Text.now("expreset.message.info"),
		ConfirmText = Text.now("expreset.confirm"),
		CancelText = Text.now("common.cancel"),
		Variant = "danger",
		OnConfirm = function(): (boolean, string?)
			local done, failure = Net.Invoke("ResetLevelExp", npcId)
			if done then
				Sounds.play("coin")
				return true, nil
			end
			return false, Text.now(failure or "error.internal")
		end,
	})
end

-- Owner 2026-12-11: the Monk of Oblivion's timed EXP freeze: each option (Config.ExpFreeze.options) asks with its time and
-- price (Logic/ExpFreeze; while frozen it adds to the time left), "off" ends the freeze early for free; the server checks
-- again and takes the gold. Shop audit 2026-12-15 (P3): asked from the freeze window (UI/Screens/ExpFreezeWindow).
local function expFreeze(npcId: string, optionId: string)
	local now = Clock.now()
	local left =
		ExpFreeze.left(State.Get({ "character", "expFrozen" }), State.Get({ "character", "expFrozenUntil" }), now)
	if optionId == "off" then
		if left <= 0 then
			Sounds.play("error")
			Toast.push(Text.now("expfreeze.error.notFrozen"), "warning")
			return
		end
		local key, args = ExpFreeze.leftText(left)
		WindowManager.ShowModal({
			Title = Text.now("expfreeze.offTitle"),
			Message = Text.now("expfreeze.offMessage", { left = Text.now(key, args) }),
			ConfirmText = Text.now("expfreeze.offConfirm"),
			CancelText = Text.now("common.cancel"),
			Variant = "danger",
			OnConfirm = function(): (boolean, string?)
				local done, failure = Net.Invoke("UnfreezeExp", npcId)
				if done then
					Sounds.play("success")
					return true, nil
				end
				return false, Text.now(failure or "error.internal")
			end,
		})
		return
	end
	local level = State.Get({ "character", "level" }) or 1
	local gold = State.Get({ "character", "gold" }) or 0
	local ok, err, price = ExpFreeze.checkFreeze(level, optionId, left, gold, Config.MaxLevel)
	if not ok and err ~= "shop.error.gold" then
		Sounds.play("error")
		Toast.push(Text.now(err or "error.internal"), "warning")
		return
	end
	local after = ExpFreeze.extendedUntil(State.Get({ "character", "expFrozenUntil" }), now, optionId) - now
	local key, args = ExpFreeze.leftText(after)
	WindowManager.ShowModal({
		Title = Text.now("expfreeze.title"),
		Message = Text.now(if left > 0 then "expfreeze.messageMore" else "expfreeze.message", {
			level = level,
			time = Text.now(`expfreeze.option.{optionId}`),
			gold = Format.number(price),
		}),
		Details = Text.now("expfreeze.message.info", { total = Text.now(key, args) }),
		ConfirmText = Text.now("expfreeze.confirm"),
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local done, failure = Net.Invoke("BuyExpFreeze", npcId, optionId)
			if done then
				Sounds.play("coin")
				return true, nil
			end
			return false, Text.now(failure or "error.internal")
		end,
	})
end

-- S95: leads to the vendor of the player's class (the dealer's "Where can I buy gear?", the shop's "Guide me").
function NpcController.GuideToNpc(npcId: string)
	local def = Npcs.get(npcId)
	if not def or not NpcController.Nav.GuideToNpc(npcId) then
		Toast.push(Text.now("error.internal"), "error")
		return
	end
	closeServiceWindows()
	Toast.push(
		Text.now("npc.vendors.guide", { name = Text.now(def.nameKey), where = Text.now(`npc.{npcId}.where`) }),
		"info",
		4
	)
end

local function guideToClassVendor()
	local vendorId = Shops.vendorOf(State.Get({ "character", "class" }))
	if not vendorId then
		Toast.push(Text.now("error.internal"), "error")
		return
	end
	NpcController.GuideToNpc(vendorId)
end

function NpcController.OpenService(service: string)
	local npcId = Fusion.peek(NpcController.Current)
	if not npcId then
		return
	end
	if service == "heal" then
		heal(npcId)
		return
	end
	if service == "quests" then
		WindowManager.Close("npc")
		-- S134k: the Huntmaster's "quests" is the journal's hunting tab (the board keeps its window)
		if npcId == Contracts.HUNTMASTER then
			NpcController.Quests.OpenContracts()
		else
			NpcController.Quests.OpenBoard()
		end
		return
	elseif service == "huntshop" then
		-- S134k: the Huntmaster's shop for Hunter's Marks
		WindowManager.Close("npc")
		WindowManager.Open("huntshop")
		return
	elseif service == "guild" then
		NpcController.Guild.OpenFromNpc()
		return
	elseif service == "auction" then
		NpcController.Market.OpenAuction()
		return
	elseif service == "mail" then
		NpcController.Market.OpenMail()
		return
	elseif service == "vendors" then
		guideToClassVendor()
		return
	elseif service == "expreset" then
		WindowManager.Close("npc")
		expReset(npcId)
		return
	elseif service == "arenashop" or service == "arena" then
		-- S128: the arena window at the Arena Master (the shop's buttons work), "arenashop" on the shop tab; it closes
		-- with the NPC's windows like before (NPC_OPTIONAL)
		WindowManager.Close("npc")
		NpcController.Arena.OpenAtMaster(if service == "arenashop" then "shop" else "main")
		fromNpc.arena = true
		return
	end
	local window = SERVICE_TO_WINDOW[service]
	if not window then
		Toast.push(Text.now("npc.service.soon"), "info")
		return
	end
	WindowManager.Close("npc")
	WindowManager.Open(window)
	if table.find(NPC_OPTIONAL, window) then
		fromNpc[window] = true
	end
end

function NpcController.Talk(npcId: string)
	local def = Npcs.get(npcId)
	if not def or def.decoration then
		return
	end
	NpcController.Current:set(npcId)
	-- S25: talking (opening a service) ends the guide's walk.
	NpcController.Nav.StopWalk(true)
	closeServiceWindows()
	-- Owner 2026-12-09: opening the window no longer counts "talk to X" objectives; the right answer of the quest's talk
	-- step in the NPC's window does (UI/Screens/NpcDialog, Logic/QuestTalk).
	WindowManager.Open("npc")
end

-- W30: the NPC whose dialogue (or one of its service windows) is open now, or nil (NpcAnimController: talk gestures).
function NpcController.TalkingTo(): string?
	local npcId = Fusion.peek(NpcController.Current)
	if not npcId then
		return nil
	end
	for _, id in SERVICE_WINDOWS do
		if Fusion.peek(WindowManager.IsOpen(id)) then
			return npcId
		end
	end
	for id in fromNpc do
		if Fusion.peek(WindowManager.IsOpen(id)) then
			return npcId
		end
	end
	return nil
end

-- Opens the forge on the upgrade tab with an item (drop on the anvil from anywhere).
function NpcController.SetUpgradeTarget(location: string, key: string)
	NpcController.UpgradeTarget:set({ location = location, key = key })
	NpcController.SmithTab:set("upgrade")
end

-- S134j: the Transmute tab with an item (drop on its anvil).
function NpcController.SetRerollTarget(location: string, key: string)
	NpcController.RerollTarget:set({ location = location, key = key })
	NpcController.SmithTab:set("reroll")
end

-- S154: the Appearance tab with an item (drop on its anvil).
function NpcController.SetTransmogTarget(location: string, key: string)
	NpcController.TransmogTarget:set({ location = location, key = key })
	NpcController.SmithTab:set("transmog")
end

-- S160k: the Effect tab with an item (drop on its anvil).
function NpcController.SetEffectTarget(location: string, key: string)
	NpcController.EffectTarget:set({ location = location, key = key })
	NpcController.SmithTab:set("effect")
end

function NpcController.OpenUnbind()
	WindowManager.Open("unbind")
end

-- S104: decorated figures by NPC id, shown or hidden for the character (NpcMarkState.Hidden).
-- `physics` keeps each hidden part's original CanCollide / CanQuery until the NPC is shown again.
type Figure = {
	model: Model,
	gui: BillboardGui,
	prompt: ProximityPrompt?,
	physics: { [BasePart]: { collide: boolean, query: boolean } },
}
local figures: { [string]: Figure } = {}
-- Owner 2026-12-08: the NPC walking with this player as a quest companion (Workspace.World.Companions, its figure
-- here) is not also standing at its place for them: the placed figure hides until the companion goes. id -> true.
local away: { [string]: boolean } = {}
-- NPCs hidden here at least once (restored when shown again even without showFrom)
local touched: { [string]: boolean? } = {}

-- 2026-12-25 (lags): NPCs too far to be seen are not drawn (Logic/GraphicsLevel.npcFar): every figure of the world is
-- Persistent (the world map clones it), so all 96 were in the picture from the Market. id -> true.
local far: { [string]: boolean? } = {}
local FAR_EVERY = 0.5 -- seconds between two looks at the distances
local FAR_JUMP = 40 -- studs the camera moves at once (a teleport, a scene's cut) for a look right away

local function applyVisibility(npcId: string)
	local entry = figures[npcId]
	local def = Npcs.get(npcId)
	if not entry or not entry.model.Parent or not def then
		return
	end
	local hidden = NpcMarkState.isHidden(npcId) or away[npcId] == true
	local undrawn = hidden or far[npcId] == true
	-- a near NPC that was never hidden is left exactly as built
	if def.showFrom == nil and not undrawn and not touched[npcId] then
		return
	end
	touched[npcId] = if undrawn then true else nil
	for _, part in entry.model:GetDescendants() do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = if undrawn then 1 else 0
			if hidden and not entry.physics[part] then
				entry.physics[part] = { collide = part.CanCollide, query = part.CanQuery }
				part.CanCollide = false
				part.CanQuery = false
			end
		elseif part:IsA("Decal") then
			part.LocalTransparencyModifier = if undrawn then 1 else 0
		elseif part:IsA("Light") then
			part.Enabled = not hidden
		end
	end
	if not hidden then
		for part, saved in entry.physics do
			part.CanCollide = saved.collide
			part.CanQuery = saved.query
		end
		table.clear(entry.physics)
	end
	entry.gui.Enabled = not hidden
	if entry.prompt then
		entry.prompt.Enabled = not hidden
	end
	-- (a companion's place: the talk that sent it off may still be open, it closes the usual way)
	if NpcMarkState.isHidden(npcId) and Fusion.peek(NpcController.Current) == npcId then
		closeServiceWindows()
		NpcController.Current:set(nil)
	end
end

local function watchFar()
	local clock, last = 0, Vector3.zero
	RunService.Heartbeat:Connect(function(dt)
		local camera = Workspace.CurrentCamera
		if not camera then
			return
		end
		clock += dt
		local eye = camera.CFrame.Position
		if clock < FAR_EVERY and (eye - last).Magnitude < FAR_JUMP then
			return
		end
		clock, last = 0, eye
		local quality = State.Get({ "account", "settings", "quality" })
		for npcId, entry in figures do
			local head = entry.gui.Adornee
			if head and head:IsA("BasePart") then
				local was = far[npcId] == true
				local now = GraphicsLevel.npcFar(quality, was, (head.Position - eye).Magnitude)
				if now ~= was then
					far[npcId] = if now then true else nil
					applyVisibility(npcId)
				end
			end
		end
	end)
end

local function decorate(model: Model)
	local npcId = model:GetAttribute("NpcId")
	local def = if type(npcId) == "string" then Npcs.get(npcId) else nil
	local head = model:FindFirstChild("Head") :: BasePart?
	if not def or not head or model:FindFirstChild("VaelthornPlate") then
		return
	end
	-- S136: the service glyph over the name on an iron plate (Logic/Nameplate.npc, UI/PlateStyle)
	local view = Nameplate.npc({ icon = def.icon, companion = false, mine = false })
	local gui = Instance.new("BillboardGui")
	gui.Name = "VaelthornPlate"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(280, 60)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 2.6, 0)
	gui.MaxDistance = Nameplate.npcDistance(def.decoration) -- owner 2026-10-21: the guards' plates only close by
	-- owner 2026-12-17: drawn over buildings and props (like the players' plates, S135); MaxDistance keeps it local
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.Parent = model
	local icon = Instance.new("TextLabel")
	icon.Name = "ServiceIcon" -- R01 znaczniki: hidden while a quest mark shows (UI/QuestMarkIcon)
	icon:SetAttribute("Shown", view.showIcon)
	icon.BackgroundTransparency = 1
	icon.Size = UDim2.new(1, 0, 0, 28)
	icon.Text = def.icon
	icon.Visible = view.showIcon
	icon.TextSize = Theme.TextSize.Large
	icon.FontFace = Theme.Fonts.BodyBold
	icon.TextColor3 = Theme.Brass.Bright
	icon.TextStrokeColor3 = Theme.Shade
	icon.TextStrokeTransparency = 0.3
	icon.Parent = gui
	-- S119: the silhouette of the NPC's service (Logic/UiArt.serviceOfNpc) once loaded.
	UiArtState.decorate(icon, UiArt.serviceOfNpc(def), { size = 24 })
	local name = Instance.new("TextLabel")
	name.Position = UDim2.fromOffset(0, 30)
	name.Size = UDim2.new(1, 0, 0, 28)
	name.Text = Text.now(def.nameKey)
	name.TextSize = Theme.TextSize.Body
	name.FontFace = Theme.Fonts.BodyBold
	PlateStyle.name(name)
	name.Parent = gui
	-- shop audit 2026-12-15 (P1): what the NPC sells, small under its name ("Mikstury", "Kamienie teleportu")
	local offer: TextLabel? = nil
	if def.offer then
		gui.Size = UDim2.fromOffset(280, 80)
		local line = Instance.new("TextLabel")
		line.Name = "Offer"
		line.Position = UDim2.fromOffset(0, 56)
		line.Size = UDim2.new(1, 0, 0, 20)
		line.Text = Text.now(`npc.{def.id}.offer`)
		line.BackgroundTransparency = 1
		line.TextSize = Theme.TextSize.Small
		line.FontFace = Theme.Fonts.BodyBold
		line.TextColor3 = Theme.Brass.Bright
		line.TextStrokeColor3 = Theme.Shade
		line.TextStrokeTransparency = 0.2
		line.Parent = gui
		offer = line
	end
	scope:Observer(Text.Lang):onChange(function()
		name.Text = Text.now(def.nameKey)
		if offer then
			offer.Text = Text.now(`npc.{def.id}.offer`)
		end
	end)
	far[def.id] = nil -- a new figure (the wandering merchant's next place) stands as built
	figures[def.id] = { model = model, gui = gui, prompt = nil, physics = {} }
	if def.decoration then
		applyVisibility(def.id)
		return
	end
	local root = model:FindFirstChild("HumanoidRootPart") or head
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now("npc.talk")
	prompt.ObjectText = Text.now(def.nameKey)
	Keybinds.bindPrompt(prompt, "interact")
	prompt.MaxActivationDistance = Npcs.INTERACT_RANGE
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.Parent = root
	prompt.Triggered:Connect(function()
		NpcController.Talk(def.id)
	end)
	scope:Observer(Text.Lang):onChange(function()
		prompt.ActionText = Text.now("npc.talk")
		prompt.ObjectText = Text.now(def.nameKey)
	end)
	figures[def.id].prompt = prompt
	applyVisibility(def.id)
end

local function registerWindows()
	WindowManager.Register({
		id = "npc",
		titleKey = "window.npc.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s, close)
			return NpcDialog(s, {
				NpcId = NpcController.Current,
				OnService = NpcController.OpenService,
				Close = close,
				-- Q-dialogi: the conversation shows its quests itself; a row that reaches here is a hunting contract
				OnQuest = function(row)
					local npcId = Fusion.peek(NpcController.Current)
					if not npcId then
						return
					end
					-- S99: the hunting contract at the board is handled in the board window (one place); S134k: at the
					-- Huntmaster and the scouts in the journal's hunting tab ("Accept all" / "Hand in all" there)
					if row.kind == "contract" then
						WindowManager.Close("npc")
						if npcId == Contracts.BOARD then
							NpcController.Quests.OpenBoard()
						else
							NpcController.Quests.OpenContracts()
						end
						return
					end
					NpcController.Quests.OpenQuest(npcId, row)
				end,
			})
		end,
	})
	WindowManager.Register({
		id = "shop",
		titleKey = "window.shop.title",
		-- shop audit 2026-12-15 (P1): named by what this NPC's shop sells ("Mikstury"), "Sklep" without a name
		title = function(use: Fusion.Use): string
			local def = Npcs.get(use(NpcController.Current) or "")
			local key = if def and def.shop then `shop.name.{def.shop}` else nil
			return if key and Locale.has(key, use(Text.Lang))
				then Text.get(use, key)
				else Text.get(use, "window.shop.title")
		end,
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return ShopWindow(s, {
				NpcId = NpcController.Current,
				ShowModal = WindowManager.ShowModal,
				Guide = NpcController.GuideToNpc,
			})
		end,
	})
	WindowManager.Register({
		id = "deposit",
		titleKey = "window.deposit.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return DepositWindow(s, { ShowModal = WindowManager.ShowModal })
		end,
	})
	WindowManager.Register({
		id = "blacksmith",
		titleKey = "window.blacksmith.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return BlacksmithWindow(s, {
				UpgradeTarget = NpcController.UpgradeTarget,
				RerollTarget = NpcController.RerollTarget,
				TransmogTarget = NpcController.TransmogTarget,
				EffectTarget = NpcController.EffectTarget,
				ShowModal = WindowManager.ShowModal,
				Tab = NpcController.SmithTab,
				Mode = "smith",
			})
		end,
	})
	WindowManager.Register({
		id = "weaponsmith",
		titleKey = "window.weaponsmith.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return crafterWindow(s, "weaponsmith")
		end,
	})
	WindowManager.Register({
		id = "armorer",
		titleKey = "window.armorer.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return crafterWindow(s, "armorer")
		end,
	})
	WindowManager.Register({
		id = "jeweler",
		titleKey = "window.jeweler.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return crafterWindow(s, "jeweler")
		end,
	})
	WindowManager.Register({
		id = "backpacks",
		titleKey = "window.backpacks.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return BackpackShop(s, NpcController.Current)
		end,
	})
	WindowManager.Register({
		id = "alchemy",
		titleKey = "window.alchemy.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return AlchemyWindow(s, { NpcId = NpcController.Current })
		end,
	})
	-- S134k: the Huntmaster's shop (Hunter's Marks)
	WindowManager.Register({
		id = "huntshop",
		titleKey = "huntshop.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return HuntShopWindow(s, { NpcId = NpcController.Current, ShowModal = WindowManager.ShowModal })
		end,
	})
	-- S159w: the wandering merchant's goods (gold, Hunter's Marks)
	WindowManager.Register({
		id = "wanderer",
		titleKey = "wanderer.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return WanderingMerchantWindow(s, { NpcId = NpcController.Current, ShowModal = WindowManager.ShowModal })
		end,
	})
	-- S160k: the Portal Master's teleport stones (Dragon Shards)
	WindowManager.Register({
		id = "portalshop",
		titleKey = "portalshop.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return PortalShopWindow(s, { NpcId = NpcController.Current, ShowModal = WindowManager.ShowModal })
		end,
	})
	-- shop audit 2026-12-15 (P3): the Monk of Oblivion's EXP freeze (each purchase and the unfreezing ask first)
	WindowManager.Register({
		id = "expfreeze",
		titleKey = "expfreeze.window.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return ExpFreezeWindow(s, {
				NpcId = NpcController.Current,
				Buy = function(optionId: string)
					local npcId = Fusion.peek(NpcController.Current)
					if npcId then
						expFreeze(npcId, optionId)
					end
				end,
				Unfreeze = function()
					local npcId = Fusion.peek(NpcController.Current)
					if npcId then
						expFreeze(npcId, "off")
					end
				end,
			})
		end,
	})
	-- owner 2026-12-15: the Master Angler's rods and upgrades
	WindowManager.Register({
		id = "angler",
		titleKey = "angler.title",
		size = NpcWindow.SIZE,
		build = function(s)
			return AnglerWindow(s, { NpcId = NpcController.Current })
		end,
	})
	-- open world S2 (Data/Outposts, WagonService): the travel window at an outpost (tabs Wóz / Kamienie, audit R01
	-- teleporty P1 + P4); a ride closes the windows so the 3 s fade (WagonController) is seen, the server checks it all
	-- again; a stone is used as from the backpack (ItemController.Use)
	WindowManager.Register({
		id = "wagon",
		titleKey = "wagon.title",
		size = NpcWindow.SIZE,
		build = function(s)
			return WagonWindow(s, {
				NpcId = NpcController.Current,
				UseStone = function(index: number)
					if NpcController.Items then
						NpcController.Items.Use(index)
					end
				end,
				Ride = function(outpostId: string)
					task.spawn(function()
						if NetCall.invoke("WagonRide", outpostId) then
							Sounds.play("coin")
							closeServiceWindows()
						end
					end)
				end,
			})
		end,
	})
	WindowManager.Register({
		id = "unbind",
		titleKey = "window.unbind.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = UnbindPicker,
	})
end

function NpcController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	NpcController.Quests = registry.Get("QuestController")
	NpcController.Guild = registry.Get("GuildController")
	NpcController.Market = registry.Get("MarketController")
	NpcController.Nav = registry.Get("NavController")
	NpcController.Arena = registry.Get("ArenaController")
	NpcController.Items = registry.Get("ItemController") -- the travel window's stones tab (Use)
	registerWindows()
end

function NpcController.Start()
	watchFar()
	-- S104: NPCs appear (or hide) when the character's story moves
	scope:Observer(NpcMarkState.Hidden):onChange(function()
		for npcId in figures do
			applyVisibility(npcId)
		end
	end)
	-- A mounts (arena) window closed by hand and reopened with J (U) no longer belongs to the NPC.
	for _, id in NPC_OPTIONAL do
		local isOpen = WindowManager.IsOpen(id)
		scope:Observer(isOpen):onChange(function()
			if not Fusion.peek(isOpen) then
				fromNpc[id] = nil
			end
		end)
	end
	local function watch(folder: Instance)
		for _, child in folder:GetChildren() do
			if child:IsA("Model") then
				task.spawn(decorate, child)
			end
		end
		folder.ChildAdded:Connect(function(child)
			if child:IsA("Model") then
				task.defer(decorate, child)
			end
		end)
	end
	task.spawn(function()
		local world = Workspace:WaitForChild("World")
		local folder = world:WaitForChild("Npcs", Config.FolderWait)
		if folder then
			watch(folder)
		end
	end)
	-- the player's own quest companion (CompanionService): its NPC is away from its place while it walks with them
	-- (until it heads off after the arrival)
	task.spawn(function()
		local world = Workspace:WaitForChild("World")
		local companions = world:WaitForChild("Companions", 120)
		if not companions then
			return
		end
		local function refreshAway()
			local now: { [string]: boolean } = {}
			for _, model in companions:GetChildren() do
				local npcId = model:GetAttribute("CompanionNpc")
				if
					model:GetAttribute("CompanionOf") == Players.LocalPlayer.UserId
					and type(npcId) == "string"
					and model:GetAttribute("CompanionPhase") ~= "arrived"
				then
					now[npcId] = true
				end
			end
			local changed: { [string]: boolean } = {}
			for npcId in away do
				if not now[npcId] then
					changed[npcId] = true
				end
			end
			for npcId in now do
				if not away[npcId] then
					changed[npcId] = true
				end
			end
			away = now
			for npcId in changed do
				applyVisibility(npcId)
			end
		end
		local watched: { [Instance]: RBXScriptConnection } = {}
		local function track(model: Instance)
			if not watched[model] then
				watched[model] = model:GetAttributeChangedSignal("CompanionPhase"):Connect(refreshAway)
			end
			refreshAway()
		end
		for _, child in companions:GetChildren() do
			track(child)
		end
		companions.ChildAdded:Connect(track)
		companions.ChildRemoved:Connect(function(child)
			local connection = watched[child]
			if connection then
				connection:Disconnect()
				watched[child] = nil
			end
			refreshAway()
		end)
	end)

	-- Close service windows when walking away from the NPC.
	task.spawn(function()
		while true do
			task.wait(0.5)
			local npcId = Fusion.peek(NpcController.Current)
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local world = Workspace:FindFirstChild("World")
			local folder = world and world:FindFirstChild("Npcs")
			local model = npcId and folder and folder:FindFirstChild(npcId) :: Model?
			if npcId and root and model then
				if (model:GetPivot().Position - root.Position).Magnitude > CLOSE_DISTANCE then
					closeServiceWindows()
					NpcController.Current:set(nil)
				end
			elseif npcId == Npcs.WANDERER.id and folder and not model then
				-- S159w: the wandering merchant packed up and left
				closeServiceWindows()
				NpcController.Current:set(nil)
			end
		end
	end)
end

return NpcController
