--!strict
-- Build set switch (S58, ROZWOJ 2.9, 4): "Set 1" / "Set 2" and, with ShowModal, "Copy" with a confirmation. The server
-- checks every rule (combat, death, cooldown; anywhere since owner 2026-12-08) and sends the success toast and the path weapon
-- warning; here only an error toast. Used in the skills window header (S59 full window: Height 44 on a phone) and in
-- the character window. S135: the two sets are drawn as tab cards (the active one with an iron frame), "Copy" stays
-- a secondary button.
-- HUD R02 (package `pasek`, audit hud.pasek P3): `Compact` is the action bar's iron switch at the bar's left end: "I"
-- over "II" in a narrow column, the active one amber; `Locked` (in a fight: the server refuses then anyway) greys both
-- out with a lock and the tooltip says why.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Button = require(script.Parent.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Modal = require(script.Parent.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local Toast = require(script.Parent.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	ShowModal: ((Modal.Spec) -> ())?, -- given: a "Copy" button with a confirmation
	Height: number?, -- default Theme.Size.ButtonHeightSmall; S59 phone header: 44
	ButtonWidth: number?, -- default 96
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	Size: UsedAs<UDim2>?, -- default automatic width
	LayoutOrder: UsedAs<number>?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
	Compact: boolean?, -- HUD R02: the action bar's column "I" over "II" (Height = the bar slot's, ButtonWidth ~22)
	Locked: UsedAs<boolean>?, -- HUD R02: greyed out with a lock (in a fight)
}

-- HUD R02: the action bar's narrow iron column (audit hud.pasek P3).
local function compactSwitch(
	scope: Fusion.Scope<typeof(Fusion)>,
	props: Props,
	slot: Fusion.Computed<number>,
	switchTo: (n: number) -> ()
): Instance
	local height = props.Height or 56
	local width = props.ButtonWidth or 22
	local gap = 2
	local locked = scope:Computed(function(use): boolean
		return props.Locked ~= nil and use(props.Locked) == true
	end)

	local buttons: { Instance } = {}
	for n = 1, 2 do
		local active = scope:Computed(function(use): boolean
			return use(slot) == n
		end)
		local button = scope:New("TextButton")({
			Name = `Set{n}`,
			LayoutOrder = n,
			Size = UDim2.fromOffset(width, math.floor((height - gap) / 2)),
			AutoButtonColor = false,
			BackgroundColor3 = scope:Computed(function(use): Color3
				if use(active) and not use(locked) then
					return Theme.Accent.Base
				end
				return Theme.Iron.Sunken
			end),
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(active) and not use(locked) then 0 else Theme.HudAlpha
			end),
			Text = tostring(n),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = scope:Computed(function(use): Color3
				if use(locked) then
					return Theme.Iron.TextMuted
				end
				return if use(active) then Theme.Accent.Text else Theme.Iron.Text
			end),
			TextTransparency = scope:Computed(function(use): number
				return if not use(locked) then 0 elseif use(active) then 0.2 else 1 -- the lock stands on the other one
			end),
			[Fusion.OnEvent("Activated")] = function()
				if Fusion.peek(locked) then
					Sounds.play("error")
					Toast.push(Text.now("paths.error.combat"), "error")
					return
				end
				Sounds.play("click")
				switchTo(n)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = scope:Computed(function(use): Color3
						return if use(active) and not use(locked) then Theme.Accent.EdgeDark else Theme.Brass.Line
					end),
				}),
			},
		})
		Tooltip.attach(
			scope,
			button :: GuiObject,
			scope:Computed(function(use): string
				return if use(locked)
					then Text.get(use, "paths.error.combat")
					else Text.get(use, "buildset.set", { n = n })
			end)
		)
		table.insert(buttons, button)
	end
	return scope:New("Frame")({
		Name = "BuildSetSwitch",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(width, height),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Sets",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Vertical,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, gap),
					}),
					buttons :: any,
				},
			}),
			-- the lock over the set that cannot be picked while locked (the HUD icon sheet's; nothing until it is uploaded:
			-- the grey alone says it)
			ArtIcon(scope, {
				Name = "Lock",
				Key = UiArt.hudIcon("st_locked"),
				Glyph = "",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromScale(0.5, if use(slot) == 1 then 0.75 else 0.25)
				end),
				Size = UDim2.fromOffset(width - 2, width - 2),
				ZIndex = 3,
				Visible = locked,
			}) :: any,
		},
	})
end

local function BuildSetSwitch(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local height = props.Height or Theme.Size.ButtonHeightSmall
	local width = props.ButtonWidth or 96
	local roles = Theme.surface(props.Surface)
	local busy = scope:Value(false)
	local stored = State.Value({ "character", "buildSlot" })
	local slot = scope:Computed(function(use): number
		return if use(stored) == 2 then 2 else 1
	end)

	local function switchTo(n: number)
		if Fusion.peek(busy) or Fusion.peek(slot) == n then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("SwitchBuildSet")
			busy:set(false)
			if not ok then
				Sounds.play("error")
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	if props.Compact then
		return compactSwitch(scope, props, slot, switchTo)
	end

	local buttons: { Instance } = {}
	for n = 1, 2 do
		local active = scope:Computed(function(use): boolean
			return use(slot) == n
		end)
		table.insert(
			buttons,
			scope:New("TextButton")({
				Name = `Set{n}`,
				LayoutOrder = n,
				Size = UDim2.fromOffset(width, height),
				AutoButtonColor = false,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(active) then roles.Surface else roles.Sunken
				end),
				Text = Text.T(scope, "buildset.set", { n = n }),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(active) then roles.Heading else roles.TextMuted
				end),
				[Fusion.OnEvent("Activated")] = function()
					if not Fusion.peek(busy) then
						Sounds.play("click")
						switchTo(n)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = scope:Computed(function(use): number
							return if use(active) then Theme.Stroke.Normal else Theme.Stroke.Thin
						end),
						Color = scope:Computed(function(use): Color3
							if use(active) then
								return if props.Surface == "iron" then Theme.Brass.Line else Theme.Brass.Frame
							end
							return roles.Border
						end),
					}),
				},
			})
		)
	end

	local showModal = props.ShowModal
	if showModal then
		table.insert(
			buttons,
			Button(scope, {
				Name = "Copy",
				Text = Text.T(scope, "buildset.copy"),
				Variant = "secondary",
				Surface = props.Surface,
				Disabled = busy,
				Size = UDim2.fromOffset(width, height),
				TextSize = Theme.TextSize.Small,
				LayoutOrder = 3,
				OnClick = function()
					local from = Fusion.peek(slot)
					showModal({
						Title = Text.now("buildset.copy.title"),
						Message = Text.now("buildset.copy.message", { from = from, to = 3 - from }),
						-- owner 2026-10-21: what is copied and that the free reset stays, under "More ›"
						Details = Text.now("buildset.copy.message.info", { from = from, to = 3 - from }),
						ConfirmText = Text.now("buildset.copy"),
						CancelText = Text.now("common.cancel"),
						OnConfirm = function(): (boolean, string?)
							local ok, err = Net.Invoke("CopyBuildSet")
							if ok then
								return true, nil
							end
							return false, Text.now(err or "error.internal")
						end,
					})
				end,
			})
		)
	end

	return scope:New("Frame")({
		Name = "BuildSetSwitch",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Size = props.Size or UDim2.fromOffset(0, height),
		AutomaticSize = if props.Size then Enum.AutomaticSize.None else Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			buttons :: any,
		},
	})
end

return BuildSetSwitch
