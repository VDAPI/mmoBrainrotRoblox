--!strict
-- Owner 2026-12-11: the Cloak of Luring on a touch screen, one tap away (the key V's twin; the Auto popover's button
-- needs two taps): a round button left of the sprint button on a tablet (Logic/HudStack.LURE) and right of the mount
-- button on a phone (Logic/PhoneHud "lureUse"). Shown only while the account has cloak time; a tap pulls every ordinary
-- monster around (UI/LureUse); the cooldown's seconds stand on it until it is ready again, a block dims it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local LureUse = require(script.Parent.Parent.Parent.LureUse)
local Motion = require(script.Parent.Parent.Parent.Motion)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TouchControl = require(script.Parent.TouchControl)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local SIZE = HudStack.TOUCH_BUTTON

local function LureTouchButton(scope: Scope): Instance
	local lure = State.Value({ "account", "lure" })
	local runtime = State.Value({ "lure" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive and Fusion.peek(Device.Touch) == true then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)
	local has = scope:Computed(function(use): boolean
		local state = use(lure)
		return type(state) == "table" and Lure.left(state, use(now)) > 0
	end)
	local waitFor = scope:Computed(function(use): number
		return LureUse.wait(use(runtime), use(now))
	end)
	local blocked = scope:Computed(function(use): boolean
		local rt = use(runtime)
		return type(rt) == "table" and type(rt.blocked) == "string"
	end)

	local button = scope:New("TextButton")({
		Name = "LureTouchButton",
		AnchorPoint = PhoneLayout.Anchor(scope, "lureUse", Vector2.new(0.5, 0.5)),
		Position = PhoneLayout.Position(scope, "lureUse", UDim2.new(1, HudStack.LURE.x, 1, HudStack.LURE.y)),
		Size = PhoneLayout.Size(scope, "lureUse", UDim2.fromOffset(SIZE, SIZE)),
		Visible = scope:Computed(function(use): boolean
			return use(Device.Touch) == true and use(has)
		end),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.15,
		Text = "",
		[OnEvent("Activated")] = function()
			LureUse.use()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			-- HUD R02 (telefon, audit P3: "Przynęta" did not fit 64): the HUD sheet's icon (the caption until it is
			-- uploaded), the seconds only while the cooldown runs, on a plate at the bottom inside; dim while waiting
			TouchControl.face(scope, {
				Key = UiArt.hudIcon("lure"),
				Caption = Text.T(scope, "hud.lure.use"),
				Room = SIZE,
				Color = Theme.Glyph.Lure,
				Dim = scope:Computed(function(use): boolean
					return use(waitFor) > 0 or use(blocked)
				end),
				Value = scope:Computed(function(use): string
					local w = use(waitFor)
					return if w > 0 then Text.get(use, "hud.potion.wait", { s = w }) else ""
				end),
			}) :: any,
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					return if use(blocked) then Theme.Glyph.Amber else Theme.Brass.Line
				end),
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, nil) -- sinks while held
	TouchControl.bindPhone(scope, "lureUse", button :: GuiObject)
	return button
end

return LureTouchButton
