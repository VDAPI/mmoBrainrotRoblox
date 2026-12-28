--!strict
-- HUD R02 (package `telefon`, audit R01 telefon P1, owner 2026-12-15: accepted): the game's own jump button on a
-- phone, forged iron like the rest of the right thumb's controls, inside the skill arc (Logic/PhoneControls.jumpPlace:
-- PhoneHud's `jump` place on a tall layer, the same size inside the short arc otherwise). Roblox's own TouchGui jump
-- button (70 px in the corner) lay on ~70% of the attack button, so it is hidden while this one shows, with a guard:
-- Roblox's touch controls show it again on every respawn, on a jump power change and when they rebuild TouchGui, and
-- every such change is turned back while the phone layout holds (and undone, to Roblox's own wish, once it does not).
-- A press jumps at once, a held press keeps jumping (as Roblox's button): the Humanoid's Jump is set in a render step
-- after Roblox's control module, which writes it from its own controllers every frame.
-- A tablet keeps Roblox's jump button until package uklad-2 lays out its arcs (audit P6).
-- walka-G (combat audit "phone", P7; the owner's answer: no jump in combat), merged: the button shows only out of
-- combat (UI/Notify.InCombat, checked twice a second while the phone layout is on); Roblox's stays hidden all the same.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local PathAgent = require(script.Parent.Parent.Parent.Parent.Util.PathAgent)
local PhoneControls = require(ReplicatedStorage.Shared.Logic.PhoneControls)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TouchControl = require(script.Parent.TouchControl)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local CHECK = 0.5 -- walka-G: seconds between two looks at the combat clock
local RENDER_STEP = "VaelthornTouchJump"
-- After Roblox's control module (RenderPriority.Input), which writes Humanoid.Jump every frame.
local RENDER_PRIORITY = Enum.RenderPriority.Character.Value + 1

local function humanoid(): Humanoid?
	local character = Players.LocalPlayer.Character
	local h = character and character:FindFirstChildOfClass("Humanoid")
	if h and h.Health > 0 then
		return h
	end
	return nil
end

-- Hides Roblox's TouchGui jump button while `hide` is true, for the life of `scope`.
local function guardRobloxJump(scope: Scope, hide: Fusion.Computed<boolean>)
	local player = Players.LocalPlayer
	-- button -> what Roblox wants its Visible to be
	local wanted: { [GuiObject]: boolean } = {}
	local writing = false
	local function apply(button: GuiObject)
		local want = wanted[button]
		if want == nil then
			return
		end
		writing = true
		button.Visible = want and not Fusion.peek(hide)
		writing = false
	end
	local function hook(button: Instance)
		if not button:IsA("GuiObject") or button.Name ~= "JumpButton" or wanted[button] ~= nil then
			return
		end
		wanted[button] = button.Visible
		table.insert(
			scope,
			button:GetPropertyChangedSignal("Visible"):Connect(function()
				if writing then
					return
				end
				wanted[button] = button.Visible
				if Fusion.peek(hide) and button.Visible then
					apply(button)
				end
			end)
		)
		table.insert(
			scope,
			button.Destroying:Connect(function()
				wanted[button] = nil
			end)
		)
		apply(button)
	end
	local function scan(gui: Instance)
		if gui.Name ~= "TouchGui" then
			return
		end
		for _, d in gui:GetDescendants() do
			hook(d)
		end
		table.insert(scope, gui.DescendantAdded:Connect(hook))
	end
	local function watch(playerGui: Instance)
		for _, child in playerGui:GetChildren() do
			scan(child)
		end
		table.insert(scope, playerGui.ChildAdded:Connect(scan))
	end
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if playerGui then
		watch(playerGui)
	else
		local added: RBXScriptConnection
		added = player.ChildAdded:Connect(function(child)
			if child:IsA("PlayerGui") then
				added:Disconnect()
				watch(child)
			end
		end)
		table.insert(scope, added)
	end
	scope:Observer(hide):onChange(function()
		for button in wanted do
			apply(button)
		end
	end)
	-- leaving the HUD gives Roblox its button back
	table.insert(scope, function()
		for button, want in wanted do
			writing = true
			button.Visible = want
			writing = false
		end
	end)
end

local function JumpButton(scope: Scope): Instance
	local compact = PhoneLayout.Compact
	local place = scope:Computed(function(use): PhoneHud.Place
		local size: Vector2 = use(Scale.HudSize)
		return PhoneControls.jumpPlace(size.X, size.Y)
	end)
	local held = scope:Value(false)
	local holding: InputObject? = nil
	local bound = false
	-- walka-G: no jump button in combat (the owner's answer)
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
			if Fusion.peek(compact) then
				local now = Notify.InCombat()
				if now ~= Fusion.peek(fighting) then
					fighting:set(now)
				end
			end
		end)
	)
	local shown = scope:Computed(function(use): boolean
		return use(compact) and not use(fighting)
	end)

	local function stop()
		holding = nil
		held:set(false)
		if bound then
			bound = false
			RunService:UnbindFromRenderStep(RENDER_STEP)
		end
	end
	local function start(input: InputObject)
		holding = input
		held:set(true)
		PathAgent.playerJumped()
		local h = humanoid()
		if h then
			h.Jump = true
		end
		if not bound then
			bound = true
			RunService:BindToRenderStep(RENDER_STEP, RENDER_PRIORITY, function()
				local now = humanoid()
				if now then
					now.Jump = true
				end
			end)
		end
	end
	table.insert(scope, stop)
	-- a press held when the fight starts ends with the button
	scope:Observer(shown):onChange(function()
		if not Fusion.peek(shown) then
			stop()
		end
	end)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input: InputObject)
			if input == holding then
				stop()
			end
		end)
	)

	local button = scope:New("TextButton")({
		Name = "JumpButton",
		AnchorPoint = scope:Computed(function(use): Vector2
			local _, _, _, _, ax, ay = PhoneHud.udim(use(place))
			return Vector2.new(ax, ay)
		end),
		Position = scope:Computed(function(use): UDim2
			local xs, xo, ys, yo = PhoneHud.udim(use(place))
			return UDim2.new(xs, xo, ys, yo)
		end),
		Size = scope:Computed(function(use): UDim2
			local p = use(place)
			return UDim2.fromOffset(p.w, p.h)
		end),
		Visible = shown,
		AutoButtonColor = false,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(held) then Theme.Iron.Accent else Theme.Iron.Surface
		end),
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		[Fusion.OnEvent("InputBegan")] = function(input: InputObject)
			if
				input.UserInputType == Enum.UserInputType.Touch
				or input.UserInputType == Enum.UserInputType.MouseButton1
			then
				start(input)
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Glow.Ready,
			}),
			TouchControl.face(scope, {
				Key = UiArt.hudIcon("jump"),
				Caption = Text.T(scope, "hud.jump"),
				Room = scope:Computed(function(use): number
					return use(place).w
				end),
				Color = scope:Computed(function(use): Color3
					return if use(held) then Theme.Iron.AccentText else Theme.Iron.Text
				end),
			}) :: any,
		},
	})
	Motion.feedback(scope, button :: GuiButton, nil) -- sinks while held
	guardRobloxJump(scope, compact)
	TouchControl.bindPhone(scope, "jump", button :: GuiObject)
	return button
end

return JumpButton
