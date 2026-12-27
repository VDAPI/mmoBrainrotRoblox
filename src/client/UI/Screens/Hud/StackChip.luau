--!strict
-- Owner 2026-11-10 ("things covering each other, nothing folds"; UI plan package A): the '+N' chip of the HUD column.
-- Logic/HudStack.place never puts an element past the column's floor: it gives the least height, then folds panels to
-- their header line, and what still has no room waits behind this chip (UI/HudSlots.Hidden, at HudSlots.Chip: the
-- floor's end of the column on PC and a tablet, the last line's right end of a phone's stack). A click or a tap opens
-- the list of what waits, one line each; picking one brings it back (HudSlots.bring: it stays in the column and the
-- others fold or wait before it) and closes the list. PC and a tablet open the list left of the chip, a phone over the
-- stack's lane above the chip, so it never reaches the thumb's controls (Logic/HudStack.chipList). Package A review
-- (owner 2026-11-10): the list never runs above the layer (on a phone four rows started under Roblox's top bar); a
-- longer one scrolls.
-- HUD R02 kolumna (audit hud.kolumna P6): the chip shows the medallions of what waits (the first two, overlapping)
-- before "+N", so the player sees which panels are behind it; each row of the list starts with its medallion.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local PAD = HudStack.LIST_PAD
local SEAL = 20 -- the chip's medallions (PC, phone; a tablet's chip 72 x 44 takes 26)
local SEAL_TOUCH = 26
local SEAL_OVERLAP = 8
local SEALS_SHOWN = 2

local function StackChip(scope: Scope): Instance
	local open = scope:Value(false)
	local hidden = HudSlots.Hidden
	local chip = HudSlots.Chip
	local compact = PhoneLayout.Compact
	local row = PanelHeader.Height(scope)
	local shown = scope:Computed(function(use): boolean
		-- UI review 2: nothing of the column stands under a phone's death screen (HudCover.covered)
		return use(chip) ~= nil and #use(hidden) > 0 and not (use(HudCover.Dead) and use(compact))
	end)
	-- nothing left to bring: the list closes with the chip
	scope:Observer(shown):onChange(function()
		if not Fusion.peek(shown) then
			open:set(false)
		end
	end)
	-- the list's rectangle for the rows it holds (Logic/HudStack.chipList; rows past its room scroll)
	local listRect = scope:Computed(function(use): HudStack.Rect?
		local at = use(chip)
		return if at then (HudStack.chipList(at, #use(hidden), use(row), use(compact))) else nil
	end)

	-- the kinds of the first hidden panels (Hud/PanelHeader.KIND_OF; the party strip and the guide have none)
	local seals = scope:Computed(function(use): { string }
		local out: { string } = {}
		-- UI review 2: a phone's chip is 52 wide: one medallion beside the count
		local most = if use(compact) then 1 else SEALS_SHOWN
		for _, id in use(hidden) do
			local kind = PanelHeader.KIND_OF[id]
			if kind and not table.find(out, kind) and #out < most then
				table.insert(out, kind)
			end
		end
		return out
	end)
	local sealSide = scope:Computed(function(use): number
		return if use(Device.Touch) and not use(compact) then SEAL_TOUCH else SEAL
	end)

	local button = scope:New("TextButton")({
		Name = "StackChip",
		Position = scope:Computed(function(use): UDim2
			local at = use(chip)
			return if at then UDim2.fromOffset(at.left, at.top) else UDim2.new()
		end),
		Size = scope:Computed(function(use): UDim2
			local at = use(chip)
			return if at then UDim2.fromOffset(at.right - at.left, at.bottom - at.top) else UDim2.new()
		end),
		Visible = shown,
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		ZIndex = 3,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			open:set(not Fusion.peek(open))
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Line,
				Thickness = Theme.Stroke.Thin,
			}),
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 4),
			}),
			scope:New("Frame")({
				Name = "Seals",
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, -SEAL_OVERLAP),
					}),
					scope:ForValues(seals, function(_use, s: Scope, kind: string): Instance
						return PanelHeader.medallion(s, kind, sealSide, { ZIndex = 3 })
					end) :: any,
				},
			}),
			scope:New("TextLabel")({
				Name = "Count",
				LayoutOrder = 2,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `+{#use(hidden)}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Brass.Bright,
				ZIndex = 3,
			}),
		},
	}) :: GuiObject
	Tooltip.attach(
		scope,
		button,
		scope:Computed(function(use): string
			return Text.get(use, "hud.stack.chip", { n = #use(hidden) })
		end)
	)

	local list = scope:New("ScrollingFrame")({
		Name = "StackList",
		-- PC and a tablet: left of the chip, bottom-aligned with it; a phone: over the stack's lane, its bottom over the
		-- chip; never above the layer (Logic/HudStack.chipList), the rest scrolls
		Position = scope:Computed(function(use): UDim2
			local rect = use(listRect)
			return if rect then UDim2.fromOffset(rect.left, rect.top) else UDim2.new()
		end),
		Size = scope:Computed(function(use): UDim2
			local rect = use(listRect)
			return if rect then UDim2.fromOffset(rect.right - rect.left, rect.bottom - rect.top) else UDim2.new()
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Iron.Rule,
		VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
		BorderSizePixel = 0,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Visible = scope:Computed(function(use): boolean
			return use(open) and use(shown)
		end),
		ZIndex = 4,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, PAD),
				PaddingBottom = UDim.new(0, PAD),
				PaddingLeft = UDim.new(0, PAD),
				PaddingRight = UDim.new(0, PAD),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, PAD) }),
			scope:ForValues(hidden, function(_use, s: Scope, id: string): Instance
				return s:New("TextButton")({
					Name = id,
					Size = s:Computed(function(use): UDim2
						return UDim2.new(1, 0, 0, use(row))
					end),
					AutoButtonColor = true,
					BackgroundColor3 = Theme.Iron.Raised,
					Text = "",
					ZIndex = 5,
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						HudSlots.bring(id)
						open:set(false)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 8) }),
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						-- HUD R02 (audit P6): the panel's medallion before its name
						if PanelHeader.KIND_OF[id]
							then PanelHeader.medallion(
								s,
								PanelHeader.KIND_OF[id],
								s:Computed(function(use): number
									return math.min(26, use(row) - 10)
								end),
								{ LayoutOrder = 1, ZIndex = 5 }
							) :: any
							else nil,
						s:New("TextLabel")({
							Name = "Name",
							LayoutOrder = 2,
							Size = UDim2.fromScale(0, 1),
							BackgroundTransparency = 1,
							Text = Text.T(s, `hud.stack.{id}`),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = if Fusion.peek(Device.Touch) then Theme.TextSize.Body else Theme.TextSize.Small,
							TextColor3 = Theme.Iron.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
							ZIndex = 5,
							[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
						}),
					},
				})
			end) :: any,
		},
	})

	return scope:New("Frame")({
		Name = "StackChipLayer",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { button :: Instance, list } :: any,
	})
end

return StackChip
