--!strict
-- Switches the main screen with the session phase: CharacterSelect ("loading"/"select") or Hud
-- ("playing"). Handles the selection camera (blurred city view) and registers the HUD menu windows.
-- UI plan phase 1 (owner 2026-10-31, "too much information and too many options on one screen"; Logic/HudMenu): the
-- HUD bar keeps six buttons (MENU), every other window is a tile of the game menu (TILES), its "!" lights the bar's ≡.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local CharacterSelect = require(script.Parent.Parent.UI.Screens.CharacterSelect)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local CharacterWindow = require(script.Parent.Parent.UI.Screens.CharacterWindow)
local Config = require(ReplicatedStorage.Shared.Config)
local FinderNav = require(script.Parent.Parent.UI.FinderNav)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Gate = require(ReplicatedFirst.Gate)
local GameMenu = require(script.Parent.Parent.UI.Screens.GameMenu)
local BackpackPanel = require(script.Parent.Parent.UI.Screens.BackpackPanel)
local HudBar = require(ReplicatedStorage.Shared.Logic.HudBar)
local HudEditor = require(script.Parent.Parent.UI.Screens.HudEditor)
local HudMenu = require(ReplicatedStorage.Shared.Logic.HudMenu)
local HudIntro = require(script.Parent.Parent.UI.HudIntro)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local Mail = require(ReplicatedStorage.Shared.Logic.Mail)
local Net = require(ReplicatedStorage.Shared.Net)
local MenuAttention = require(script.Parent.Parent.UI.MenuAttention) -- S155b
local SkillsAttention = require(script.Parent.Parent.UI.SkillsAttention)
local SkillsWindow = require(script.Parent.Parent.UI.Screens.SkillsWindow)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local Hud = require(script.Parent.Parent.UI.Screens.Hud)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local SeasonState = require(script.Parent.Parent.UI.SeasonState)
local SeasonView = require(ReplicatedStorage.Shared.Logic.SeasonView)
local Town = require(ReplicatedStorage.Shared.Data.Town)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

type Scope = Fusion.Scope<typeof(Fusion)>

local ScreenController = {
	Name = "ScreenController",
	Deps = {
		"UIController",
		"WindowManager",
		"StateController",
		"TargetController",
		"ItemController",
		"SkillController",
		"PartyController",
		"MovementController",
		"NavController",
		"VfxController",
		"MountController",
		"LoginRewardController", -- S100: the HUD button's status and badge, the tile's "!"
		"ReturningController", -- powroty 2026-12-15: the "What has changed" tile's "!" (an unread entry)
		"EmoteController", -- S123: the emote wheel (UI plan phase 1: a tile of the game menu)
		"CameraController", -- Studio review 2026-10-31: the select shot is a camera claim ("select")
	},
}

local UIController: any
local CameraController: any
local WindowManager: any
local TargetController: any
local ItemController: any
local SkillController: any
local PartyController: any
local MovementController: any
local NavController: any
local VfxController: any
local MountController: any
local LoginRewardController: any
local ReturningController: any
local EmoteController: any

-- S127: menu entries that need the world (an arena server has none of it).
local function worldOnly(_use: Fusion.Use): boolean
	return ServerModeView.isWorld()
end

-- UI plan phase 1: the game menu's tiles (UI/Screens/GameMenu) by id, laid out in the order of HudMenu.TILES. Their
-- windows are registered by GuildController, PartyController, SocialController (friends, S133), MarketController
-- (mail), ArenaController (S126), RankingsController (S124), BloodMoonController (S129), AchievementController
-- (S151b), MountController (S97), PremiumController (wardrobe, VIP), SeasonController (S152b), LoginRewardController
-- (S100) and ReturningController ("What's new", S153); the emote wheel is EmoteController's (S123).
-- AUD-sklep: the VIP flag of the vipRecall tile
local vipActive = State.Value({ "vip", "active" })

local TILE_DEFS: { [string]: GameMenu.Tile } = {
	-- audit R01 (guild window P2): "!" while a weekly goal's ◆ waits; start-R02: also after the level up that lets the
	-- character join (10) or found (20) a guild, until it opens
	guild = {
		id = "guild",
		icon = "▲", -- R02b: plain glyphs under the pictures (no colour emoji)
		art = UiArt.menu("guild"),
		labelKey = "menu.tile.guild",
		badge = function(s: Scope): Fusion.UsedAs<boolean>
			local weekly = MenuAttention.guild(s)
			local fresh = MenuAttention.unlocked("guild")(s)
			return s:Computed(function(use): boolean
				return use(weekly) or use(fresh)
			end)
		end,
	},
	-- audit 2026-12-15: "!" after a party finder listing for the player's level (FinderController)
	party = {
		id = "party",
		icon = "∴",
		art = UiArt.menu("party"),
		labelKey = "menu.tile.party",
		badge = function(_s: Scope): Fusion.UsedAs<boolean>
			return FinderNav.Badge
		end,
	},
	friends = { id = "friends", icon = "●", art = UiArt.menu("friends"), labelKey = "menu.tile.friends" },
	-- "!" while parcels wait (the envelope in the corner shows their number)
	mail = {
		id = "mail",
		icon = "≡",
		art = UiArt.hudIcon("mail"),
		labelKey = "menu.tile.mail",
		badge = function(s: Scope): Fusion.UsedAs<boolean>
			local mail = State.Value({ "mail" })
			local fresh = MenuAttention.unlocked("mail")(s) -- start-R02: sending letters just unlocked
			return s:Computed(function(use): boolean
				return (Mail.badge(use(mail))) > 0 or use(fresh)
			end)
		end,
	},
	-- S155b: "!" after the level up that unlocks it
	arena = {
		id = "arena",
		icon = "×",
		art = UiArt.menu("arena"),
		labelKey = "menu.tile.arena",
		badge = MenuAttention.unlocked("arena"),
	},
	rankings = { id = "rankings", icon = "★", art = UiArt.menu("rankings"), labelKey = "menu.tile.rankings" },
	-- always (the window tells when the next one rises; the event has its own panel on the HUD)
	bloodmoon = { id = "bloodmoon", icon = "◐", art = UiArt.menu("bloodmoon"), labelKey = "menu.tile.bloodmoon" },
	-- S151c: "!" after an achievement or a bestiary tier earned since the window was last open
	achievements = {
		id = "achievements",
		icon = "★",
		art = UiArt.menu("achievements"),
		labelKey = "menu.tile.achievements",
		badge = MenuAttention.achievements,
	},
	-- S97: from the mount level, or earlier with a mount (MountController.Access); S155b: "!" after the unlock
	mounts = {
		id = "mounts",
		icon = "»",
		art = UiArt.menu("mounts"),
		labelKey = "menu.tile.mounts",
		badge = MenuAttention.unlocked("mounts"),
		visible = function(_use: Fusion.Use): boolean
			return ServerModeView.isWorld() -- start-R02: the level (or an owned mount) is HudReveal.view's
		end,
	},
	wardrobe = { id = "wardrobe", icon = "❖", art = UiArt.menu("wardrobe"), labelKey = "menu.tile.wardrobe" },
	-- S123: the emote wheel (T; a touch screen has only this tile)
	emotes = {
		id = "emotes",
		icon = "♪",
		art = UiArt.hudIcon("emotes"),
		labelKey = "menu.tile.emotes",
		open = function()
			EmoteController.Toggle()
		end,
	},
	-- S152b: "!" while a reward waits (the ❖ by the portrait shows then too)
	season = {
		id = "season",
		icon = "❖",
		art = UiArt.hudIcon("season"),
		labelKey = "menu.tile.season",
		badge = function(s: Scope): Fusion.UsedAs<boolean>
			return s:Computed(function(use): boolean
				return SeasonView.claimCount(use(SeasonState.View)) > 0
			end)
		end,
	},
	-- S100: "!" while today's reward waits (the ☆ by the portrait shows then too); the Wanderer's Calendar
	login = {
		id = "login",
		icon = "☆",
		art = UiArt.hudIcon("login"),
		labelKey = "menu.tile.login",
		badge = function(_s: Scope): Fusion.UsedAs<boolean>
			return LoginRewardController.Badge
		end,
	},
	vip = { id = "vip", icon = "★", art = UiArt.hudIcon("vip"), labelKey = "menu.tile.vip" },
	-- AUD-sklep (audit vip P7): the VIP's free return to the city next to the VIP tile, only with VIP (the server
	-- refuses with the time left during the cooldown or in the city: the toast says it)
	vipRecall = {
		id = "vipRecall",
		icon = "«",
		art = UiArt.hudIcon("recall"),
		labelKey = "menu.tile.vipRecall",
		visible = function(use: Fusion.Use): boolean
			return use(vipActive) == true
		end,
		open = function()
			task.spawn(function()
				local ok, err, args = Net.Invoke("VipRecall")
				if ok then
					Sounds.play("success")
				else
					Sounds.play("error")
					Toast.push(Text.now(err or "error.internal", if type(args) == "table" then args else nil), "error")
				end
			end)
		end,
	},
	-- powroty 2026-12-15: "!" while an entry is unread (the letter opens on its own only after a long break)
	whatsnew = {
		id = "whatsnew",
		icon = "✽",
		art = UiArt.hudIcon("whatsnew"),
		labelKey = "menu.tile.whatsnew",
		badge = function(_s: Scope): Fusion.UsedAs<boolean>
			return ReturningController.Badge
		end,
	},
}

local TILES: { GameMenu.Tile } = {}
for _, id in HudMenu.TILES do
	local def = TILE_DEFS[id]
	assert(def, `no menu tile {id}`)
	table.insert(TILES, def)
end

-- UI plan phase 4 (Logic/HudReveal): the bar's buttons come with the tutorial; owner 2026-11-10: per button again
-- (the hubs are gone), the backpack's and the skills' with its "backpack" step, the ≡ from the start.
-- start-R02 (owner 2026-12-15): after the tutorial they keep coming with the level (HudReveal.view: the map and the
-- quests at its end, the shop and the party at 3, the guild at 10 or with a guild); the arena, the mounts and VIP
-- stay hidden and from level 18 stand grey with a padlock and their level (`lockedAt`). A view that appears pulses
-- for 3 s with one sentence (UI/HudIntro).
local tutorialState = State.Value({ "character", "tutorial" })
local levelState = State.Value({ "character", "level" })
local guildState = State.Value({ "character", "guildId" })
local mailState = State.Value({ "mail" })

local function viewOf(use: Fusion.Use, id: string): HudReveal.View
	local level = use(levelState)
	-- a mount bought early shows the stable; parcels waiting (a level gift mailed) show the mail before its level
	local owns = if id == "mounts"
		then use(MountController.Access) == true
		elseif id == "mail" then Mail.badge(use(mailState)) > 0
		else false
	return HudReveal.view(id, HudReveal.stage(use(tutorialState)), {
		level = if type(level) == "number" then level else 1,
		guild = use(guildState) ~= nil,
		owns = owns,
	})
end

local function revealed(id: string): (use: Fusion.Use) -> boolean
	return function(use: Fusion.Use): boolean
		return viewOf(use, id) ~= "hidden"
	end
end

-- The level a view waits for while it stands locked (Hud MenuEntry.locked).
local function lockedAt(id: string): (use: Fusion.Use) -> number?
	return function(use: Fusion.Use): number?
		return if viewOf(use, id) == "locked" then HudReveal.levelOf(id) else nil
	end
end

-- S127: the world map and the journal need the world (hidden on an arena server)
local function revealedInWorld(id: string): (use: Fusion.Use) -> boolean
	local shown = revealed(id)
	return function(use: Fusion.Use): boolean
		return shown(use) and worldOnly(use)
	end
end

-- The bar's gear (owner 2026-12-09): the settings window, on top of any other.
local function openSettings()
	WindowManager.Toggle("settings")
end

-- The HUD bar (DESIGN §23): Logic/HudMenu.BAR in that order. Owner 2026-11-10: the six direct buttons of UI plan
-- phase 1 again (the hubs of phase 3 are gone), each opening its own window.
local MENU: { Hud.MenuEntry } = {
	-- S155b: "!" while stat points wait (MenuAttention)
	{
		id = "inventory",
		icon = "▣",
		hotkey = "B",
		tooltipKey = "hud.menu.inventory",
		badge = MenuAttention.statPoints,
		visible = revealed("inventory"),
	},
	{
		id = "skills",
		icon = "❖",
		hotkey = "K",
		tooltipKey = "hud.menu.skills",
		badge = SkillsAttention.badge,
		count = SkillsAttention.count, -- audit R01 P2: the points waiting, as the badge's number
		visible = revealed("skills"),
	},
	{ id = "map", icon = "◎", hotkey = "M", tooltipKey = "hud.menu.map", visible = revealedInWorld("map") },
	{ id = "quests", icon = "!", hotkey = "L", tooltipKey = "hud.menu.quests", visible = revealedInWorld("quests") },
	{
		id = "premium",
		icon = "◆",
		hotkey = nil,
		tooltipKey = "hud.menu.shop",
		visible = revealed("premium"),
		locked = lockedAt("premium"),
	},
	-- UI plan phase 1: "!" while a tile of the game menu has one
	-- owner 2026-12-09 ("menu to powinny być po prostu ustawienia"): the gear opens the settings; every former tile of the
	-- game menu is a view of the bar's "⋯" dropdown (its "!" shows there)
	{ id = "menu", icon = "≡", hotkey = nil, tooltipKey = "menu.settings", open = openSettings },
}

-- Owner 2026-12-07 (Logic/HudBar): every view the HUD bar can pin, the six above, then each tile of the game menu (with
-- its picture, name, "!" and click; it waits for the end of the tutorial like the bar's late buttons, its key stays)
-- and the settings window. The bar shows the player's pinned ones, the "⋯" dropdown the rest.
local BAR_VIEWS: { Hud.MenuEntry } = table.clone(MENU)
for _, tile in TILES do
	local tileVisible = tile.visible
	local shown = revealed(tile.id)
	table.insert(BAR_VIEWS, {
		id = tile.id,
		icon = tile.icon,
		art = tile.art,
		tooltipKey = tile.labelKey,
		badge = tile.badge,
		open = tile.open,
		visible = function(use: Fusion.Use): boolean
			return shown(use) and (tileVisible == nil or tileVisible(use))
		end,
		locked = lockedAt(tile.id),
	})
end
for _, id in HudBar.VIEWS do
	local found = false
	for _, entry in BAR_VIEWS do
		found = found or entry.id == id
	end
	assert(found, `no HUD bar view {id}`)
end

-- The default keys of the windows registered here (Data/Keybinds `win_<id>` decides; WindowManager).
local HOTKEYS: { [string]: Enum.KeyCode } = {
	inventory = Enum.KeyCode.B,
	skills = Enum.KeyCode.K,
}

local SELECT_BLUR = 14

local current: "select" | "hud" | nil = nil
local screenScope: Scope? = nil
local blur: BlurEffect

local backpackActions: BackpackPanel.Actions

local function registerWindows()
	backpackActions = {
		Equip = function(index: number)
			ItemController.Equip(index, nil)
		end,
		Use = ItemController.Use,
		Split = ItemController.Split,
		Destroy = ItemController.Destroy,
		Lock = ItemController.ToggleLock,
		LootLog = function()
			WindowManager.Open("lootlog")
		end,
		-- audit 2026-12-15 (przedmioty-plecak, przedmioty-sortowanie): the item menu, "Porządki", the open deposit
		Menu = ItemController.OpenMenu,
		Tidy = ItemController.Tidy,
		Deposit = ItemController.Deposit,
	}
	-- The bar's windows but the world map, the journal and the Dragon Shop (WorldController, QuestController,
	-- PremiumController); the tiles' windows are their controllers' (TILE_DEFS).
	WindowManager.Register({
		id = "skills",
		titleKey = "window.skills.title",
		size = WindowManager.Size("L"), -- HUD R02: was 920 x 640
		hotkey = HOTKEYS.skills,
		build = function(scope: Scope)
			return SkillsWindow(scope, { ShowModal = WindowManager.ShowModal, Preview = VfxController.Preview })
		end,
	})
	-- S29: the backpack window: equipment + backpack + statistics in one (WindowRules.MAIN, opened by B without a
	-- service). FIX 2026-10-14: the separate "Character" button and its C key are gone; the window has the backpack's
	-- title. Owner 2026-11-10: no tabs any more (UI plan phase 3 had them), the statistics and the sets fold
	-- (UI/Components/Section), so the window is three columns wide again (1240 x 700 before UI plan phase 3).
	WindowManager.Register({
		id = "character",
		titleKey = "window.inventory.title",
		size = Vector2.new(1240, 720),
		build = function(scope: Scope)
			return CharacterWindow(scope, {
				Backpack = backpackActions,
				Unequip = function(slot: string)
					ItemController.Unequip(slot, nil)
				end,
			})
		end,
	})
	-- The companion backpack next to service windows. Audit 2026-12-15: 660 high, a whole page of 42 slots shows on PC
	-- with the hint line too (Logic/GearLayout.backpack).
	WindowManager.Register({
		id = "inventory",
		titleKey = "window.inventory.title",
		size = Vector2.new(560, 656), -- HUD R02: Logic/WindowFrame.BACKPACK (audit 2026-12-15: a whole page of 42)
		hotkey = HOTKEYS.inventory,
		build = function(scope: Scope)
			return BackpackPanel(scope, { Actions = backpackActions })
		end,
	})
	-- UI plan phase 3: the settings in their own window; owner 2026-12-09: the bar's gear and Esc open it (the tile menu
	-- is gone, its tiles are views of the bar's "⋯" dropdown)
	-- audit R01 (ustawienia P1, P6): tabs in a column on the left (wider), the confirmations through ShowModal
	WindowManager.Register({
		id = "settings",
		titleKey = "window.settings.title",
		size = WindowManager.Size("M"), -- HUD R02: was 640 x 700 (audit R01 ustawienia: the tab column, asked 720)
		build = function(s, close)
			return GameMenu(
				s,
				close,
				{ OpenWindow = WindowManager.Open, Settings = true, ShowModal = WindowManager.ShowModal }
			)
		end,
	})
end

local function selectCamera()
	local camera = Workspace.CurrentCamera
	local city = Maps.get(Config.StartingMap)
	if not camera or not city then
		return
	end
	-- S21: the shot of the city plan (eye and look point, x y z map-relative) over the market, the town hall
	-- and the castle.
	local origin = Vector3.new(city.offset.x, city.offset.y, city.offset.z)
	local shot = Town.city.selectCamera
	local centre = origin + Vector3.new(shot.look[1], shot.look[2], shot.look[3])
	local eye = origin + Vector3.new(shot.eye[1], shot.eye[2], shot.eye[3])
	CameraController.Claim("select")
	camera.CFrame = CFrame.lookAt(eye, centre)
	blur.Size = SELECT_BLUR
	blur.Enabled = true
	-- Streaming: without a character nothing streams in around the camera unless we ask.
	task.spawn(function()
		pcall(function()
			Players.LocalPlayer:RequestStreamAroundAsync(centre)
		end)
	end)
end

-- The select shot lets go; with no other owner the player's camera comes back (CameraController).
local function gameCamera()
	blur.Enabled = false
	CameraController.Release("select")
end

-- start-R02: the views usable now (shown, not locked) of the pinned bar; one that joins them later in this HUD pulses
-- with its sentence (UI/HudIntro). What shows when the HUD is built is the baseline (no pulse on entering).
local REVEAL_SETTLE = 4

local function watchReveal(scope: Scope)
	HudIntro.reset()
	local saved = State.Value({ "account", "settings", "hudBar" })
	local usable = scope:Computed(function(use): { [string]: boolean }
		local out: { [string]: boolean } = {}
		for _, id in (HudBar.read(use(saved))) do
			for _, entry in BAR_VIEWS do
				if entry.id == id then
					local visible = entry.visible
					local locked = entry.locked
					if (visible == nil or visible(use)) and (locked == nil or locked(use) == nil) then
						out[id] = true
					end
				end
			end
		end
		return out
	end)
	local before = Fusion.peek(usable)
	-- the character's state may still be arriving: what changes in the first seconds is the baseline too
	local settled = os.clock() + REVEAL_SETTLE
	scope:Observer(usable):onChange(function()
		local now = Fusion.peek(usable)
		if os.clock() < settled then
			before = now
			return
		end
		local fresh: { string } = {}
		for _, id in (HudBar.read(Fusion.peek(saved))) do
			if now[id] and not before[id] then
				table.insert(fresh, id)
			end
		end
		before = now
		if #fresh > 0 then
			HudIntro.queue(fresh)
		end
	end)
end

local function show(screen: "select" | "hud")
	if current == screen then
		return
	end
	current = screen
	if screenScope then
		Fusion.doCleanup(screenScope)
	end
	WindowManager.CloseAll()
	WindowManager.DismissModals()

	local scope = UIController.Scope:innerScope()
	screenScope = scope
	local layer = UIController.GetLayer("Screens")

	if screen == "select" then
		WindowManager.SetHotkeysEnabled(false)
		selectCamera()
		-- start-R02 kreator: Preview = the creator's "Show attack" (the skill's own effect)
		local selectUi =
			CharacterSelect(scope, { ShowModal = WindowManager.ShowModal, Preview = VfxController.Preview })
		selectUi.Parent = layer
	else
		WindowManager.SetHotkeysEnabled(true)
		gameCamera()
		Hud(scope, {
			Menu = BAR_VIEWS,
			OpenWindow = WindowManager.Toggle,
			ShowWindow = WindowManager.Open,
			StopGuide = function()
				NavController.Clear()
			end,
			ToggleWalk = NavController.ToggleWalk,
			StopWalk = function()
				NavController.StopWalk()
				TargetController.Stop()
			end,
			IsOpen = WindowManager.IsOpen,
			Target = TargetController.Target,
			OnPlayerMenu = function(player: Player, at: Vector2)
				PartyController.OpenMenu(player, at)
			end,
			ShowModal = WindowManager.ShowModal, -- 2026-12-15 pvp_ochrona (P2): the novice shield's dialog
			OnAttack = TargetController.AttackNearest,
			Sprinting = MovementController.Sprinting,
			OnSprint = MovementController.ToggleSprint,
			Riding = MountController.Riding,
			HasMount = MountController.Has,
			OnMount = MountController.Toggle,
			LoginStatus = LoginRewardController.Status,
			LoginBadge = LoginRewardController.Badge,
			OpenLogin = LoginRewardController.Open,
			UsePotion = ItemController.UsePotion,
			AssignPotion = ItemController.SetPotion,
			CastSlot = SkillController.CastSlot,
			AimStart = SkillController.AimStart,
			AimMove = SkillController.AimMove,
			AimEnd = SkillController.AimEnd,
			ClearSlot = SkillController.ClearSlot,
			SkillUsable = SkillController.Usable,
			SkillColor = SkillController.Color,
			SkillCost = SkillController.Cost,
			-- walka-G: the phone's "Cel" button walks the shared target list of walka-A (those hitting you first, then
			-- the nearest, only visible ones), the same as Tab
			SelectTarget = function()
				TargetController.CycleTarget(false) -- walka-A: the same list as Tab (Logic/TargetCycle)
			end,
		}).Parent =
			layer
		-- HUD R02 (dostosowanie): the "Układ HUD" overlay over the HUD (opened by HudEditor.open)
		HudEditor.mount(scope, UIController.GetLayer("Modals"), {
			CloseWindows = WindowManager.CloseAll,
			SetEscape = WindowManager.SetEscapeOverride,
			SetHotkeys = WindowManager.SetHotkeysEnabled,
		})
		local name = State.Get({ "character", "name" })
		if name then
			Toast.push(Text.now("toast.enterWorld", { name = name }), "success")
		end
		watchReveal(scope)
	end
end

function ScreenController.Init(registry)
	UIController = registry.Get("UIController")
	CameraController = registry.Get("CameraController")
	WindowManager = registry.Get("WindowManager")
	TargetController = registry.Get("TargetController")
	ItemController = registry.Get("ItemController")
	SkillController = registry.Get("SkillController")
	PartyController = registry.Get("PartyController")
	MovementController = registry.Get("MovementController")
	NavController = registry.Get("NavController")
	VfxController = registry.Get("VfxController")
	MountController = registry.Get("MountController")
	LoginRewardController = registry.Get("LoginRewardController")
	ReturningController = registry.Get("ReturningController")
	EmoteController = registry.Get("EmoteController")
	blur = Instance.new("BlurEffect")
	blur.Name = "Vaelthorn_SelectBlur"
	blur.Enabled = false
	blur.Parent = Lighting
	registerWindows()
end

function ScreenController.Start()
	local phase = State.Value({ "session", "phase" })
	local function apply()
		local now = Fusion.peek(phase)
		show(if now == "playing" then "hud" else "select")
		-- owner 2026-12-09: the join screen (ReplicatedFirst/Loading) fades out once the world is up; on the select
		-- screen CharacterSelect says when its list is in (not while it still loads or auto-picks)
		-- owner 2026-12-10: and stays over the entry until the character stands in the world
		-- start-R02 wczytywanie (audit P3): ...on streamed ground: it waits for the map transition to end too
		-- (WorldController's VaelInTransit, cleared once the server releases the character), so no travel screen
		-- shows between the two; at most Gate.Data.ENTRY_SAFETY seconds
		if now == "playing" then
			task.spawn(function()
				local player = Players.LocalPlayer
				local from = os.clock()
				local function waiting(): boolean
					return os.clock() - from < Gate.Data.ENTRY_SAFETY and Fusion.peek(phase) == "playing"
				end
				while waiting() do
					local character = player.Character
					if character and character:FindFirstChild("HumanoidRootPart") then
						break
					end
					task.wait(0.1)
				end
				task.wait(0.2) -- the entry's MapTransition comes before its model; let it land
				-- 2026-12-24: ...and to the generation of the open maps' lists (TownDetailController's VaelWarming)
				while
					waiting()
					and (player:GetAttribute("VaelInTransit") == true or player:GetAttribute("VaelWarming") == true)
				do
					task.wait(0.1)
				end
				task.wait(0.3) -- the first frames of the world draw under it
				if Fusion.peek(phase) == "playing" then
					player:SetAttribute("VaelUiReady", true)
				end
			end)
		end
	end
	UIController.Scope:Observer(phase):onBind(apply)

	-- Respawns (and the first spawn) hand the camera back to the new humanoid while playing.
	Players.LocalPlayer.CharacterAdded:Connect(function()
		if current == "hud" then
			task.defer(gameCamera)
		end
	end)
end

return ScreenController
