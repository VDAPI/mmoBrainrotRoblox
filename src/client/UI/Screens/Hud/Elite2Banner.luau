--!strict
-- A short banner at the first contact with an Elite II (elites audit 2026-12-15, P7): "★★ <name>" and "Elite II ·
-- <its blows>" on a second line, 2.5 s, as one of UI/Notify's banners in the area banner's band. Once per Elite II spawn (a
-- model), when it comes within RANGE studs of the character; the chat line of its appearance and the HUD respawn timer
-- stay. The HUD mounts this (an empty folder).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local EliteInfo = require(ReplicatedStorage.Shared.Logic.EliteInfo)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local HOLD_SECONDS = 2.5
local RANGE = 70 -- studs: about its aggro range and a little more
local CHECK = 0.5
local SIZE = Vector2.new(560, 70) -- on PC; a phone: the M zone's width, 64 high

local ICON = 40 -- 2026-12-24: the Elite II's sign at the left, a picture instead of ★★ in the title

local function look(title: string, sub: string): (Scope, Notify.Live) -> Instance
	return function(s: Scope, live: Notify.Live): Instance
		local function label(name: string, text: string, y: number, h: number, size: number, color: Color3)
			return s:New("TextLabel")({
				Name = name,
				Position = UDim2.new(0, Theme.Padding.Small + ICON, y, 0),
				-- as much room on the right on PC; a phone's narrow strip gives it to the text
				Size = UDim2.new(1, -2 * Theme.Padding.Small - (if live.phone then ICON else 2 * ICON), h, 0),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = if name == "Title" then Theme.Fonts.Display else Theme.Fonts.BodyMedium,
				TextSize = size,
				TextColor3 = color,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.3,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		end
		return s:New("Frame")({
			Name = "Elite2Banner",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Iron.Sunken,
			BackgroundTransparency = Theme.HudAlpha,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({ Color = Theme.Plate.Elite2, Thickness = Theme.Stroke.Thin }),
				ArtIcon(s, {
					Name = "Icon",
					Key = UiArt.mapIcon("lair"),
					Glyph = "★",
					GlyphColor = Theme.Plate.Elite2,
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, Theme.Padding.Small, 0.5, 0),
					Size = UDim2.fromOffset(ICON, ICON),
					Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Title },
				}),
				label(
					"Title",
					title,
					0,
					0.58,
					if live.phone then Theme.TextSize.Body else Theme.TextSize.Large,
					Theme.Plate.Elite2
				),
				label("Sub", sub, 0.56, 0.4, Theme.TextSize.Small, Theme.Iron.Text),
			},
		})
	end
end

local function Elite2Banner(scope: Scope): Instance
	local seen: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any
	local handle: Notify.Handle? = nil
	table.insert(scope, function()
		if handle then
			handle.close()
		end
	end)
	local since = 0
	local function show(model: Model)
		local monsterId = model:GetAttribute("MonsterId")
		local def = if type(monsterId) == "string" then Monsters.get(monsterId) else nil
		if not def then
			return
		end
		local key = model:GetAttribute("NameKey")
		local name = Text.now(if type(key) == "string" then key else def.nameKeys.elite2)
		local level = model:GetAttribute("Level")
		local info = EliteInfo.of(def.id, "elite2", if type(level) == "number" then level else 1, nil)
		local blows: { string } = {}
		for _, id in (if info then info.abilities else {}) :: { string } do
			table.insert(blows, Text.now(`ability.{id}.name`))
		end
		local sub = Text.now("elite2.banner.sub", { list = table.concat(blows, ", ") })
		if handle then
			handle.close()
		end
		handle = Notify.push({
			class = "banner",
			tone = "area",
			text = name,
			seconds = HOLD_SECONDS,
			w = SIZE.X,
			height = function(phone: boolean): number
				return if phone then 64 else SIZE.Y
			end,
			build = look(name, sub),
		})
	end
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt: number)
			since += dt
			if since < CHECK then
				return
			end
			since = 0
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			local monsters = Workspace:FindFirstChild("Monsters")
			if not root or not root:IsA("BasePart") or not monsters then
				return
			end
			for _, model in monsters:GetChildren() do
				if
					model:IsA("Model")
					and not seen[model]
					and model:GetAttribute("Variant") == "elite2"
					and model:GetAttribute("Dead") ~= true
					and (model:GetPivot().Position - root.Position).Magnitude <= RANGE
				then
					seen[model] = true
					show(model)
					return
				end
			end
		end)
	)
	return scope:New("Folder")({ Name = "Elite2Banner" })
end

return Elite2Banner
