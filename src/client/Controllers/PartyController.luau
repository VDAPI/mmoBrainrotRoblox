--!strict
-- Parties on the client (DESIGN §17): the party window (P), member frames under the portrait, the invitation
-- and the player menu on other players.
-- S133: the player menu (UI/Screens/PlayerMenu, entries from Logic/Social.menuEntries): Whisper, Write a letter,
-- Trade and Duel (S10), Invite to party, Invite to guild (S12, leader / officer), Profile (S15), Add / remove friend,
-- Ignore / stop ignoring, Follow player. It opens with a right click on a player, the "Actions" button next to the
-- target frame (a click or tap selects the player first) and, on a touch screen, by holding a finger on a player for
-- Config.Social.holdSeconds without moving it (a camera drag cancels). The first time a character selects another
-- player a one-time hint explains this (character.playerMenuHint).
-- 2026-12-15 (audyt-spolecznosc P1, P5): the menu has three zones (Logic/Social.menuLayout); "Report" opens a short
-- guide to Roblox's own report with "Ignore now" (SocialController.Report).
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the invitation is
-- a prompt (Components/Prompt in UI/Notify's queue, the band under the target; a phone's M zone): "<name> invites you
-- to a party (N s)" with ✓, × and the bar of the time left, no longer a box over the middle of the screen. A newer
-- invitation takes the older one's place.
-- HUD R02 grupa (audit hud.grupa P3): F1-F4 (Data/Keybinds party_1..4, rebindable) target the party members in the
-- order of their rows; a right click on a row opens the player menu; the row of the current target is outlined
-- (PartyFrames Options). The invitation names the inviter's level and class (PartyInvited carries user id, level and
-- class for the prompt's portrait; `PartyController.Inviter` keeps them while the prompt shows).

local Players = game:GetService("Players")
local TextChatService = game:GetService("TextChatService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Device = require(script.Parent.Parent.UI.Device)
local FinderNav = require(script.Parent.Parent.UI.FinderNav)
local DuelSpot = require(ReplicatedStorage.Shared.Logic.DuelSpot)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuiService = game:GetService("GuiService")
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local HudGate = require(script.Parent.Parent.UI.HudGate)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Notify = require(script.Parent.Parent.UI.Notify)
local PartyState = require(ReplicatedStorage.Shared.Logic.PartyState)
local PartyFrames = require(script.Parent.Parent.UI.Screens.PartyFrames)
local PartyWindow = require(script.Parent.Parent.UI.Screens.PartyWindow)
local PlayerMenu = require(script.Parent.Parent.UI.Screens.PlayerMenu)
local ProfileWindow = require(script.Parent.Parent.UI.Screens.ProfileWindow)
local Prompt = require(script.Parent.Parent.UI.Components.Prompt)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local Social = require(ReplicatedStorage.Shared.Logic.Social)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local PartyController = {
	Name = "PartyController",
	Deps = { "WindowManager", "UIController", "TargetController", "SocialController" },
}

local scope = Fusion.scoped(Fusion)
local Registry: any
local WindowManager: any
local TargetController: any
local SocialController: any

local invite: Notify.Handle? = nil
-- HUD R02 grupa: who invites now (for the prompt's portrait), nil without an invitation
export type Inviter = { userId: number, name: string, level: number, class: string }
PartyController.Inviter = scope:Value(nil :: Inviter?)
local menuFor = scope:Value(nil :: Player?)
local menuAt = scope:Value(Vector2.zero)

local invoke = NetCall.invoke

local function respond(accept: boolean)
	invite = nil
	PartyController.Inviter:set(nil)
	task.spawn(invoke, "PartyRespond", accept)
end

-- The invitation: one line with ✓ and × and the bar of the time left, until answered or its time runs out.
-- HUD R02 grupa: with the inviter's level and class when the server sent them.
local function showInvite(fromName: string, seconds: number, userId: number?, level: number?, classId: string?)
	if invite then
		invite.close() -- the server answers the newest invitation only (PartyRespond names no inviter)
	end
	local class = if type(classId) == "string" then Classes.get(classId) else nil
	local who: Inviter? = if type(userId) == "number"
		then {
			userId = userId,
			name = fromName,
			level = if type(level) == "number" then level else 1,
			class = (if class then class.id else "Warrior") :: string,
		}
		else nil
	PartyController.Inviter:set(who)
	invite = Prompt.push({
		class = "partyInvite",
		icon = "◆",
		seconds = seconds,
		line = function(use: Fusion.Use, left: number): string
			if class and type(level) == "number" then
				return Text.get(use, "party.invitedFrom", {
					name = fromName,
					level = level,
					class = Text.get(use, class.nameKey),
					seconds = left,
				})
			end
			return Text.get(use, "party.invited", { name = fromName, seconds = left })
		end,
		accept = function()
			respond(true)
		end,
		decline = function()
			respond(false)
		end,
		gone = function()
			if Fusion.peek(PartyController.Inviter) == who then
				PartyController.Inviter:set(nil)
			end
		end,
	})
end

-- S133: the player menu -------------------------------------------------------------------------------------------

local function charName(player: Player): string
	local model = player.Character
	local name = model and model:GetAttribute("CharName")
	return if type(name) == "string" then name else player.DisplayName
end

-- Whether the player's character stands on the local player's map (streamed in and inside the map's footprint).
local function onMyMap(player: Player): boolean
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart")
	local map = Maps.get(State.Get({ "character", "location", "map" }) or "")
	if not root or not root:IsA("BasePart") or not map then
		return false
	end
	local x, z = root.Position.X - map.offset.x, root.Position.Z - map.offset.z
	return math.abs(x) <= map.size.x / 2 + 50 and math.abs(z) <= map.size.z / 2 + 50
end

local function following(userId: number): boolean
	local target = Fusion.peek(NavTarget.Target)
	return target ~= nil and target.keep == true and target.follow == userId
end

-- 2026-12-15 pvp_pojedynek: why a duel with `target` cannot start where we stand, as far as the client knows (the map,
-- both PvP zones; the server checks the distance and the other rings itself).
local function duelBlocked(use: Fusion.Use, target: Player): string?
	local map = Maps.get(use(State.Value({ "character", "location", "map" })) or "")
	local zone = use(State.Value({ "zone" }))
	local model = target.Character
	local theirs = model and model:GetAttribute("PvpZone")
	-- a zone not known yet is left to the server
	local zones = {}
	if type(zone) == "table" and type(zone.pvp) == "string" then
		table.insert(zones, zone.pvp)
	end
	if type(theirs) == "string" then
		table.insert(zones, theirs)
	end
	return DuelSpot.placeReason({
		sameMap = map ~= nil and onMyMap(target),
		biome = if map then map.biome else nil,
		zones = zones,
		zoneNames = { if type(zone) == "table" and type(zone.nameKey) == "string" then zone.nameKey else "" },
	})
end

-- What the local player knows about `target` (Logic/Social.MenuContext).
local function menuContext(use: Fusion.Use, target: Player): Social.MenuContext
	local social = use(State.Value({ "account", "social" }))
	local friends = if type(social) == "table" and type(social.friends) == "table" then social.friends else {}
	local ignored = if type(social) == "table" and type(social.ignored) == "table" then social.ignored else {}
	local key = Social.key(target.UserId)
	local party = use(State.Value({ "party" }))
	local inMyParty, notLeader = false, false
	if type(party) == "table" and type(party.members) == "table" then
		notLeader = party.leader ~= Players.LocalPlayer.UserId
		for _, member in party.members do
			if member.id == target.UserId then
				inMyParty = true
			end
		end
	end
	local model = target.Character
	local tag = model and model:GetAttribute("GuildTag")
	use(NavTarget.Target)
	return {
		sameMap = onMyMap(target),
		isFriend = friends[key] ~= nil,
		isIgnored = ignored[key] ~= nil,
		friendsFull = Social.count(friends) >= Config.Social.maxFriends,
		ignoredFull = Social.count(ignored) >= Config.Social.maxIgnored,
		guildRank = use(State.Value({ "guild", "myRank" })),
		guildCanInvite = (function(): boolean
			local guild = use(State.Value({ "guild" }))
			local rank = if type(guild) == "table" then guild.myRank else nil
			return Guild.can(rank, "invite", guild)
		end)(),
		targetInGuild = type(tag) == "string" and tag ~= "",
		inMyParty = inMyParty,
		notPartyLeader = notLeader,
		duelAllowed = ServerModeView.isWorld(),
		duelBlocked = duelBlocked(use, target), -- 2026-12-15 pvp_pojedynek
		arenaChallenge = false, -- S126-S127 have no arena invitation by name (docs/DECYZJE.md S133)
		canReport = false, -- no client API opens the Roblox report dialog: "Report" is a guide (P5, DECYZJE S133)
		following = following(target.UserId),
	}
end

-- "Follow player": the character walks after the target on this map (NavController, stopped by own movement).
local function follow(target: Player)
	local nav = Registry.Get("NavController")
	if following(target.UserId) then
		nav.Clear()
		return
	end
	local map = State.Get({ "character", "location", "map" })
	if type(map) ~= "string" or not onMyMap(target) then
		Toast.push(Text.now("social.reason.otherMap"), "info")
		return
	end
	nav.Walk({ map = map, x = 0, z = 0, follow = target.UserId, keep = true, label = charName(target) })
end

local function act(id: string, target: Player)
	local userId, name = target.UserId, charName(target)
	if id == "whisper" then
		SocialController.Whisper(userId, name)
	elseif id == "mail" then
		SocialController.ComposeTo(name)
	elseif id == "trade" then
		SocialController.RequestTrade(userId)
	elseif id == "duel" then
		SocialController.Challenge(userId)
	elseif id == "party" then
		SocialController.InviteParty(userId, name)
	elseif id == "guild" then
		task.spawn(function()
			if invoke("GuildInvite", userId) then
				Toast.push(Text.now("guild.inviteSent", { name = name }), "success")
			end
		end)
	elseif id == "profile" then
		PartyController.OpenProfile(userId)
	elseif id == "friend" then
		if Social.isFriend(State.Get({ "account", "social" }), userId) then
			SocialController.RemoveFriend(userId, name)
		else
			SocialController.AddFriend(userId)
		end
	elseif id == "ignore" then
		if Social.isIgnored(State.Get({ "account", "social" }), userId) then
			SocialController.Unignore(userId, name)
		else
			SocialController.Ignore(userId, name)
		end
	elseif id == "follow" then
		follow(target)
	elseif id == "report" then
		SocialController.Report(userId, name)
	end
end

-- Player whose character is under the screen point.
local function playerAt(position: Vector2): Player?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	local ray = camera:ScreenPointToRay(position.X, position.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local exclude: { Instance } = {}
	if Players.LocalPlayer.Character then
		table.insert(exclude, Players.LocalPlayer.Character)
	end
	-- Client-only decorations never take a click (S21).
	for _, name in { "Vaelthorn_TownDetail", "Vaelthorn_ClientDecor" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(exclude, folder)
		end
	end
	params.FilterDescendantsInstances = exclude
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * 300, params)
	local model = hit and hit.Instance:FindFirstAncestorOfClass("Model")
	return if model then Players:GetPlayerFromCharacter(model) else nil
end

local profileData = scope:Value(nil :: any)

-- Loads another player's profile and opens the profile window (S15).
function PartyController.OpenProfile(userId: number)
	profileData:set(nil)
	WindowManager.Open("profile")
	task.spawn(function()
		local ok, data = Net.Invoke("PlayerProfile", userId)
		if ok then
			profileData:set(data)
		else
			WindowManager.Close("profile")
			Toast.push(Text.now(data or "error.internal"), "error")
		end
	end)
end

-- Audit lochy-R01 P3 ("Find a party" at a boss gate): the party window on its finder tab with this target picked.
local finderPreset: { kind: string, id: string }? = nil -- kept nil: FinderNav carries the target now

function PartyController.OpenFinder(kind: string, id: string)
	-- 2026-12-15: one way into the board (UI/FinderNav, party finder audit P1)
	FinderNav.open(kind, id)
end

function PartyController.OpenMenu(target: Player, at: Vector2)
	if target == Players.LocalPlayer then
		return
	end
	Sounds.play("click")
	menuAt:set(at)
	menuFor:set(target)
end

function PartyController.CloseMenu()
	menuFor:set(nil)
end

-- Targets a party member by user id (a click on its row, F1-F4); nothing while its character is not streamed in.
function PartyController.SelectMember(userId: number)
	local member = Players:GetPlayerByUserId(userId)
	if member and member.Character then
		TargetController.SetTarget(member.Character)
	end
end

-- HUD R02 grupa: F1-F4 (party_1..4) pick the n-th other member, in the order of the rows.
local function selectNth(n: number)
	local member = PartyState.nth(State.Get({ "party" }), Players.LocalPlayer.UserId, n)
	if member then
		PartyController.SelectMember(member.id)
	end
end

function PartyController.Init(registry)
	Registry = registry
	WindowManager = registry.Get("WindowManager")
	TargetController = registry.Get("TargetController")
	SocialController = registry.Get("SocialController")
	local UIController = registry.Get("UIController")
	WindowManager.Register({
		id = "party",
		titleKey = "window.party.title",
		size = WindowManager.Size("L"), -- HUD R02: was 660 x 620
		hotkey = Enum.KeyCode.P,
		-- S134f: the finder tab guides to a listing; owner 2026-12-09: "Recent fights" is a tab of this window
		build = function(s)
			local log = Registry.Get("FightLogController")
			local preset = finderPreset
			finderPreset = nil
			return PartyWindow(s, {
				Preset = preset,
				FightLog = { Recent = log.Recent, Selected = log.Selected },
				Guide = function(place: any, labelKey: string)
					local nav = Registry.Get("NavController")
					nav.Guide({ map = place.map, x = place.x, z = place.z, labelKey = labelKey })
				end,
				-- audyt-spolecznosc 2026-12-15 (druzyna P7; owner: guiding only, the stones stay the teleport): the road
				-- to a member on any map; NavController follows the member's place from the `party` branch
				GoTo = function(member: any)
					local map = Maps.get(if type(member.map) == "string" then member.map else "")
					if not map then
						return
					end
					Registry.Get("NavController").Guide({
						map = map.id,
						x = member.x - map.offset.x,
						z = member.z - map.offset.z,
						follow = member.id,
						label = member.name,
					})
					WindowManager.Close("party")
				end,
				ShowModal = WindowManager.ShowModal, -- P8: "Kick" and "Hand over the lead" ask first
			})
		end,
	})
	WindowManager.Register({
		id = "profile",
		titleKey = "window.profile.title",
		size = WindowManager.Size("S"), -- HUD R02: was 560 x 640
		build = function(s)
			return ProfileWindow(s, profileData, {
				-- S151b: "All" in the own profile (AchievementController from the registry: no Deps cycle)
				OpenAchievements = function()
					WindowManager.Close("profile")
					Registry.Get("AchievementController").Open(nil)
				end,
			})
		end,
	})
	-- owner 2026-10-21: hidden under the loading / select screen (UI/HudGate)
	local layer = HudGate.Layer(UIController.GetLayer("Screens"))
	PartyFrames(scope, PartyController.SelectMember, {
		Target = TargetController.Target,
		-- HUD R02 grupa: a right click on a row opens the player menu at the mouse
		OpenMenu = function(userId: number, _at: Vector2)
			local member = Players:GetPlayerByUserId(userId)
			if member then
				local inset = GuiService:GetGuiInset()
				PartyController.OpenMenu(member, UserInputService:GetMouseLocation() - Vector2.new(0, inset.Y))
			end
		end,
	}).Parent =
		layer
	-- The player menu lives in an unscaled ScreenGui so it opens exactly at the mouse.
	local gui = Instance.new("ScreenGui")
	gui.Name = "Vaelthorn_PlayerMenu"
	gui.DisplayOrder = 60
	-- Sibling like every other layer: Instance.new defaults to Global, which drew the menu's own background over its
	-- buttons and header (owner: "right click on a player shows invisible options").
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.ResetOnSpawn = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	PlayerMenu(scope, {
		Target = menuFor,
		At = menuAt,
		Touch = Device.Touch,
		Context = menuContext,
		OnAction = act,
	}).Parent =
		gui
end

-- S133: the one-time hint when the character selects another player for the first time.
local function watchHint()
	local hinted = false
	scope:Observer(TargetController.Target):onChange(function()
		local model = Fusion.peek(TargetController.Target)
		local player = if model then Players:GetPlayerFromCharacter(model) else nil
		if hinted or not player or player == Players.LocalPlayer then
			return
		end
		if State.Get({ "character", "playerMenuHint" }) ~= false then
			return
		end
		hinted = true
		local key = if Fusion.peek(Device.Touch) then "social.hint.touch" else "social.hint.pc"
		Toast.push(Text.now(key), "info", 10)
		Net.Send("SocialHintSeen")
	end)
end

-- S133: holding a finger on a player opens the menu (cancelled by moving the finger: the camera drag).
type Hold = { input: InputObject, start: Vector2, token: number }
local hold: Hold? = nil
local holdToken = 0

local function startHold(input: InputObject)
	holdToken += 1
	local token = holdToken
	local start = Vector2.new(input.Position.X, input.Position.Y)
	hold = { input = input, start = start, token = token }
	task.delay(Config.Social.holdSeconds, function()
		local current = hold
		if not current or current.token ~= token then
			return
		end
		hold = nil
		local target = playerAt(current.start)
		if target and target ~= Players.LocalPlayer then
			PartyController.OpenMenu(target, current.start)
		end
	end)
end

function PartyController.Start()
	Net.On(
		"PartyInvited",
		function(fromName: string, seconds: number, userId: number?, level: number?, classId: string?)
			Sounds.play("invite")
			showInvite(fromName, seconds, userId, level, classId)
		end
	)

	watchHint()

	-- 2026-12-15: leaving or losing the party (kick, disband) points the chat back at the general channel, like the
	-- guild does (GuildController)
	scope:Observer(State.Value({ "party" })):onChange(function()
		if type(State.Get({ "party" })) == "table" then
			return
		end
		local config = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
		local target = config and config.TargetTextChannel
		if config and target and target:GetAttribute("VaelthornChannel") == "party" then
			local channels = TextChatService:FindFirstChild("TextChannels")
			local general = channels and channels:FindFirstChild("RBXGeneral")
			config.TargetTextChannel = if general and general:IsA("TextChannel") then general else nil
		end
	end)

	UserInputService.InputBegan:Connect(function(input, processed)
		local kind = input.UserInputType
		if (kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch) and Fusion.peek(menuFor) then
			-- A click or tap in the world closes the menu (its own buttons close it after their action).
			if not processed then
				menuFor:set(nil)
			end
		end
		if processed then
			return
		end
		if kind == Enum.UserInputType.Keyboard then
			local action = Keybinds.actionFor(input.KeyCode)
			local n = if action then tonumber(string.match(action, "^party_(%d)$")) else nil
			if n then
				selectNth(n)
			end
			return
		end
		if kind == Enum.UserInputType.Touch then
			startHold(input)
			return
		end
		if kind ~= Enum.UserInputType.MouseButton2 then
			return
		end
		local at = Vector2.new(input.Position.X, input.Position.Y)
		local target = playerAt(at)
		if target then
			PartyController.OpenMenu(target, at)
		end
	end)
	UserInputService.InputChanged:Connect(function(input: InputObject)
		local current = hold
		if current and input == current.input then
			local moved = Vector2.new(input.Position.X, input.Position.Y) - current.start
			if moved.Magnitude > Config.Social.holdMove then
				hold = nil
			end
		end
	end)
	UserInputService.InputEnded:Connect(function(input: InputObject)
		local current = hold
		if current and input == current.input then
			hold = nil
		end
	end)
	-- The menu closes when its player leaves.
	Players.PlayerRemoving:Connect(function(player)
		if Fusion.peek(menuFor) == player then
			menuFor:set(nil)
		end
	end)
end

return PartyController
