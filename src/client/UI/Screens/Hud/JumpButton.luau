--!strict
-- walka-G (combat audit "phone", P7; the owner's answer: no jump in combat): on a phone in landscape Roblox's own jump
-- button stood almost under the attack button (covered by it, or taking the touches at its edge). It is hidden there
-- for good, and this round button (Logic/PhoneHud `jump`, in the potions' row) jumps instead, shown only out of combat
-- (UI/Notify.InCombat: a hit taken or the character attacking in the last seconds). Tablets and PC keep Roblox's.
-- Cost: a 2-per-second check of the combat clock while the phone layout is on; Roblox's button is hidden through its
-- Visible signal (no loop).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local CHECK = 0.5 -- seconds between two looks at the combat clock

-- Keeps Roblox's touch jump button hidden while `hidden` holds (it sets Visible itself on every character change).
local function hideRobloxJump(scope: Scope, hidden: Fusion.Computed<boolean>)
	local player = Players.LocalPlayer
	local watched: RBXScriptConnection? = nil
	local function apply(button: GuiObject)
		if Fusion.peek(hidden) then
			button.Visible = false
		end
	end
	local function hook(button: Instance)
		if not button:IsA("GuiObject") then
			return
		end
		if watched then
			watched:Disconnect()
		end
		watched = button:GetPropertyChangedSignal("Visible"):Connect(function()
			apply(button)
		end)
		apply(button)
	end
	-- the frame's JumpButton now or when it comes (the button can come after the frame)
	local function watchFrame(frame: Instance)
		local button = frame:FindFirstChild("JumpButton")
		if button then
			hook(button)
		end
		table.insert(
			scope,
			frame.ChildAdded:Connect(function(child)
				if child.Name == "JumpButton" then
					hook(child)
				end
			end)
		)
	end
	-- the TouchGui's TouchControlFrame now or when it comes (the frame can come after the TouchGui)
	local function findIn(gui: Instance)
		local frame = gui:FindFirstChild("TouchControlFrame")
		if frame then
			watchFrame(frame)
		end
		table.insert(
			scope,
			gui.ChildAdded:Connect(function(child)
				if child.Name == "TouchControlFrame" then
					watchFrame(child)
				end
			end)
		)
	end
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return
	end
	local touchGui = playerGui:FindFirstChild("TouchGui")
	if touchGui then
		findIn(touchGui)
	end
	table.insert(
		scope,
		playerGui.ChildAdded:Connect(function(child)
			if child.Name == "TouchGui" then
				findIn(child) -- its frame and button may come a moment later: watched by findIn
			end
		end)
	)
	-- back from the phone layout (a rotated tablet): Roblox shows its button again on the next character change
	scope:Observer(hidden):onChange(function()
		local gui = playerGui:FindFirstChild("TouchGui")
		local frame = gui and gui:FindFirstChild("TouchControlFrame")
		local button = frame and frame:FindFirstChild("JumpButton")
		if button and button:IsA("GuiObject") then
			if Fusion.peek(hidden) then
				button.Visible = false
			end
		end
	end)
	table.insert(scope, function()
		if watched then
			watched:Disconnect()
		end
	end)
end

local function JumpButton(scope: Scope): Instance
	local fighting = scope:Value(false)
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc < CHECK then
				return
			end
			acc = 0
			if Fusion.peek(PhoneLayout.Compact) then
				local now = Notify.InCombat()
				if now ~= Fusion.peek(fighting) then
					fighting:set(now)
				end
			end
		end)
	)
	hideRobloxJump(scope, PhoneLayout.Compact)

	return scope:New("TextButton")({
		Name = "JumpButton",
		AnchorPoint = PhoneLayout.Anchor(scope, "jump", Vector2.zero),
		Position = PhoneLayout.Position(scope, "jump", UDim2.new()),
		Size = PhoneLayout.Size(scope, "jump", UDim2.fromOffset(52, 52)),
		Visible = scope:Computed(function(use): boolean
			return use(PhoneLayout.Compact) and not use(fighting)
		end),
		AutoButtonColor = true,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.15,
		Text = Text.T(scope, "hud.jump"),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Text,
		[OnEvent("Activated")] = function()
			local character = Players.LocalPlayer.Character
			local humanoid = character and character:FindFirstChildOfClass("Humanoid")
			if humanoid then
				humanoid.Jump = true
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
		},
	})
end

return JumpButton
