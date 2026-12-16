--!strict
-- Auction house and mail on the client (DESIGN §18): the auction window (Auctioneer, service "auction"),
-- the mail window (service "mail", or the mail icon of the HUD: owner 2026-10-21, Hud/MailButton shows the number of
-- parcels waiting). Collecting needs the mailbox nearby; AtMailbox follows the distance to the Auctioneer.
-- audyt-spolecznosc 2026-12-15 (P3): and to every mailbox of Data/Mailboxes (the models tagged "Mailbox", MailService):
-- each gets a prompt that opens the mail, and the window's "Guide" leads to the nearest one (NavController).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local AuctionWindow = require(script.Parent.Parent.UI.Screens.AuctionWindow)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Mailboxes = require(ReplicatedStorage.Shared.Data.Mailboxes)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local MailCompose = require(script.Parent.Parent.UI.Screens.MailCompose)
local MailWindow = require(script.Parent.Parent.UI.Screens.MailWindow)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)

local MarketController = {
	Name = "MarketController",
	-- S133: SocialController; P3: NavController (the guide to the nearest mailbox)
	Deps = { "WindowManager", "NotificationController", "SocialController", "NavController" },
}

local MAILBOX_NPCS: { string } = {}
for _, def in Npcs.list do
	if table.find(def.services, "mail" :: any) then
		table.insert(MAILBOX_NPCS, def.id)
	end
end

local scope = Fusion.scoped(Fusion)
local WindowManager: any
local NavController: any
local MAILBOX_TAG = "Mailbox"
local auctionTab = scope:Value("browse")
local atMailbox = scope:Value(false)

function MarketController.OpenAuction()
	WindowManager.Close("npc")
	WindowManager.Open("auction")
end

function MarketController.OpenMail()
	WindowManager.Close("npc")
	WindowManager.Open("mail")
end

-- P3: the nearest mailbox to the character: on its map, else the city's (the Auctioneer). Returns the mailbox and
-- the distance on the same map (nil elsewhere).
function MarketController.NearestMailbox(): (Mailboxes.Mailbox?, number?)
	local mapId = State.Get({ "character", "location", "map" })
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = if type(mapId) == "string" then Maps.get(mapId) else nil
	if map and root then
		local box, d = Mailboxes.nearest(map.id, root.Position.X - map.offset.x, root.Position.Z - map.offset.z)
		if box then
			return box, d
		end
	end
	return Mailboxes.onMap("city")[1], nil
end

-- P3: "Guide" of the mail window: the path to the nearest mailbox (another map: through its portals).
function MarketController.GuideMailbox()
	local box = MarketController.NearestMailbox()
	if not box then
		return
	end
	if box.kind == "npc" then
		NavController.GuideToNpc(box.id)
	else
		NavController.Guide({ map = box.map, x = box.x, z = box.z, labelKey = "mail.box.name" })
	end
	WindowManager.Close("mail")
end

-- P3: a prompt on a mailbox model (client side, in the player's language) that opens the mail.
local function promptOn(model: Instance)
	local box = if model:IsA("Model") then model.PrimaryPart else nil
	if not box or box:FindFirstChildOfClass("ProximityPrompt") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now("mail.box.open")
	prompt.ObjectText = Text.now("mail.box.name")
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = Npcs.INTERACT_RANGE
	prompt.RequiresLineOfSight = false
	prompt.Parent = box
	Keybinds.bindPrompt(prompt, "interact")
	prompt.Triggered:Connect(function()
		MarketController.OpenMail()
	end)
end

function MarketController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	NavController = registry.Get("NavController")
	local NotificationController = registry.Get("NotificationController")
	local SocialController = registry.Get("SocialController")
	WindowManager.Register({
		id = "auction",
		titleKey = "window.auction.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return AuctionWindow(s, { ShowModal = WindowManager.ShowModal, Tab = auctionTab })
		end,
	})
	WindowManager.Register({
		id = "mail",
		titleKey = "window.mail.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return MailWindow(s, {
				ResolveArgs = NotificationController.ResolveArgs,
				AtMailbox = atMailbox,
				Compose = SocialController.ComposeTo,
				IgnoreName = SocialController.IgnoreByName,
				Guide = MarketController.GuideMailbox,
				Nearest = MarketController.NearestMailbox,
			})
		end,
	})
	-- S133: a letter to another player (SocialController.ComposeTo fills the recipient and opens it)
	WindowManager.Register({
		id = "mailCompose",
		titleKey = "window.mailCompose.title",
		size = WindowManager.Size("M"), -- HUD R02: was 760 x 680
		build = function(s, close)
			return MailCompose(s, { AtMailbox = atMailbox, Close = close })
		end,
	})
end

function MarketController.Start()
	for _, model in CollectionService:GetTagged(MAILBOX_TAG) do
		promptOn(model)
	end
	CollectionService:GetInstanceAddedSignal(MAILBOX_TAG):Connect(function(model)
		task.defer(promptOn, model) -- the parts stream in after the tagged model
	end)
	scope:Observer(Text.Lang):onChange(function()
		for _, model in CollectionService:GetTagged(MAILBOX_TAG) do
			local prompt = model:FindFirstChildWhichIsA("ProximityPrompt", true)
			if prompt then
				prompt.ActionText = Text.now("mail.box.open")
				prompt.ObjectText = Text.now("mail.box.name")
			end
		end
	end)
	task.spawn(function()
		while true do
			task.wait(0.5)
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local world = Workspace:FindFirstChild("World")
			local folder = world and world:FindFirstChild("Npcs")
			local near = false
			if root and folder then
				for _, id in MAILBOX_NPCS do
					local model = folder:FindFirstChild(id) :: Model?
					if model and (model:GetPivot().Position - root.Position).Magnitude <= Npcs.INTERACT_RANGE + 6 then
						near = true
					end
				end
			end
			if root and not near then
				for _, model in CollectionService:GetTagged(MAILBOX_TAG) do
					if model:IsA("Model") and model.PrimaryPart then
						local offset = model:GetPivot().Position - root.Position
						if Vector3.new(offset.X, 0, offset.Z).Magnitude <= Npcs.INTERACT_RANGE + 4 then
							near = true
							break
						end
					end
				end
				-- a model not streamed in yet still has its prompt added when it arrives
			end
			if Fusion.peek(atMailbox) ~= near then
				atMailbox:set(near)
			end
		end
	end)
end

return MarketController
