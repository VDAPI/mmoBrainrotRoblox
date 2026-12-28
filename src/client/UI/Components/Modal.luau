--!strict
-- Confirmation dialog over a dimmed overlay, optionally with a text field (e.g. "type the name to
-- delete"). OnConfirm may yield (server call); returning false keeps the dialog open and shows the error.
-- Shown through WindowManager.ShowModal, which guarantees one modal at a time.
-- Owner 2026-10-21 (descriptions: nothing removed, only hidden): `Details` is the longer text of a short message,
-- under the shared "More ›" (Components/Details), closed. Owner 2026-10-31: `Check` = one switch above the buttons
-- (off at first, e.g. "do not ask again"), its state reported through OnChange.
-- Owner 2026-11-10 ("too much text, things covering each other"), UI package C: a modal is a small window. Its title
-- stands on one line in an iron title bar with the × (cancel, like Esc; only a dialog that can be cancelled has it);
-- the short message (at most 90 characters, not repeating the title), its Details under "Więcej ›", the field and
-- the switch scroll in the body; the buttons stay in a footer under it. ModalWidth (520) wide, less on a narrow
-- screen, at most the screen less Roblox's top bar less 16 tall, centred under the bar (Logic/WindowFrame.modal).
-- Owner 2026-12-09 (the wooden board, UI/Wood): a wooden frame with brass studs, the title centred on a dark plaque,
-- the red ×, the message on the dark-brown board sunk into the wood, the buttons on the wood under it.
-- HUD R02 F0b-1 (art/zespol/hud/modal P5, okno): the window's frame (UI/Wood: planks, brass fittings, the title on a
-- brass ribbon, the navy board with a brass rim). Optional:
--   Variant "danger"  a red frame with a red glow round it (and a red seal ring round the Icon)
--   Icon / IconKey    a seal over the message: a glyph, or a Logic/UiArt picture with the glyph as its fallback
--   Hold              seconds the confirm button must be held (a fill runs over it; letting go early drains it), for
--                     things that cannot be undone but are too small for typing a name (destroying an item)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Button = require(script.Parent.Button)
local ArtIcon = require(script.Parent.ArtIcon)
local Details = require(script.Parent.Details)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local Theme = require(script.Parent.Parent.Theme)
local TextInput = require(script.Parent.TextInput)
local Toggle = require(script.Parent.Toggle)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type UsedAs<T> = Fusion.UsedAs<T>

export type InputSpec = {
	Placeholder: UsedAs<string>?,
	-- When set, the confirm button stays disabled until the text equals this exactly.
	MustMatch: string?,
	MaxLength: number?,
	Initial: string?, -- owner 2026-12-08 (the Portal Master's amount): the text the field starts with
	OnChange: ((text: string) -> ())?, -- every change of the text (a live price in the message)
}

export type CheckSpec = {
	Label: UsedAs<string>,
	OnChange: (checked: boolean) -> (),
}

export type Spec = {
	Title: UsedAs<string>, -- one line in the title bar (at most 28 characters)
	Message: UsedAs<string>?, -- the short message (at most 90 characters, not repeating the title)
	Details: UsedAs<string>?, -- the longer text under "Więcej ›" (closed; at most 240 characters)
	Check: CheckSpec?, -- a switch above the buttons, off at first
	ConfirmText: UsedAs<string>,
	CancelText: UsedAs<string>?, -- nil = no cancel button (info dialog)
	Variant: ("primary" | "danger")?,
	Input: InputSpec?,
	-- Audit 2026-12-15: a control of the caller's own under the message (the split picker's amount), built in the
	-- dialog's scope
	Content: ((scope: Fusion.Scope<typeof(Fusion)>) -> Instance)?,
	-- Returns (ok, errorText?). Errors are already localized by the caller.
	OnConfirm: ((text: string) -> (boolean, string?))?,
	OnCancel: (() -> ())?,
	-- HUD R02 (optional):
	Icon: string?, -- the seal's glyph over the message (e.g. "!")
	IconKey: string?, -- the seal's picture (Logic/UiArt key; the glyph shows until it is uploaded)
	Window: string?, -- 2026-12-28: the window that asks: closed (walked away from the merchant), it takes the question along
	Hold: number?, -- seconds the confirm button must be held instead of a click
}

export type Props = Spec & {
	Close: () -> (),
	Closing: Fusion.Value<boolean>?, -- W28: true plays the closing motion (WindowManager removes the dialog after it)
}

local DIM = 0.45 -- overlay transparency once the dialog is in place
local SEAL = 56 -- HUD R02: the seal's diameter (the mock-up's medallion at ~85%)
local GLOW = 8 -- a danger dialog's red glow past its frame
local HOLD_DRAIN = 0.3 -- s: a hold let go early drains back in this long
local PLAQUE_MARGIN = 6 -- the title plaque is its band less this much (owner 2026-12-25: the title inside its brass edge)

local function Modal(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local text = scope:Value(if props.Input and props.Input.Initial then props.Input.Initial else "")
	if props.Input and props.Input.OnChange then
		local onChange = props.Input.OnChange
		scope:Observer(text):onChange(function()
			onChange(Fusion.peek(text))
		end)
	end
	local busy = scope:Value(false)
	local errorText = scope:Value(nil :: string?)

	local canConfirm = scope:Computed(function(use): boolean
		if use(busy) then
			return false
		end
		local input = props.Input
		if input and input.MustMatch then
			return use(text) == input.MustMatch
		end
		return true
	end)

	local function cancel()
		if Fusion.peek(busy) then
			return
		end
		if props.OnCancel then
			props.OnCancel()
		end
		props.Close()
	end

	local function doConfirm()
		if not Fusion.peek(canConfirm) then
			return
		end
		if not props.OnConfirm then
			props.Close()
			return
		end
		busy:set(true)
		errorText:set(nil)
		task.spawn(function()
			local ok, err = props.OnConfirm(Fusion.peek(text))
			busy:set(false)
			if ok then
				props.Close()
			else
				errorText:set(err)
			end
		end)
	end

	-- HUD R02: `Hold` seconds of holding the confirm button instead of a click (Enter in the field does not confirm)
	local hold = props.Hold
	local holdProgress = scope:Value(0)
	local holding = false
	local holdLoop: RBXScriptConnection? = nil
	local function stopLoop()
		if holdLoop then
			holdLoop:Disconnect()
			holdLoop = nil
		end
	end
	table.insert(scope, stopLoop)
	local function setHolding(on: boolean)
		if not hold then
			return
		end
		holding = on and Fusion.peek(canConfirm)
		if holdLoop or not holding then
			return
		end
		holdLoop = RunService.Heartbeat:Connect(function(dt: number)
			local rate = if holding then dt / hold else -dt / HOLD_DRAIN
			local now = math.clamp(Fusion.peek(holdProgress) + rate, 0, 1)
			holdProgress:set(now)
			if holding and now >= 1 then
				holding = false
				holdProgress:set(0)
				stopLoop()
				doConfirm()
			elseif not holding and now <= 0 then
				stopLoop()
			end
		end)
	end
	local function confirm()
		if hold then
			return
		end
		doConfirm()
	end

	-- W28: the dialog opens and closes like a window, the dim behind it fades with it
	local motion = Motion.progress(scope, props.Closing)
	local compact = PhoneLayout.Compact
	local danger = props.Variant == "danger"
	local headerHeight = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.HEADER_COMPACT else WindowFrame.HEADER
	end)
	local pad = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING
	end)
	-- The Modals layer (the overlay covers it) in screen pixels, and Roblox's top bar in virtual ones.
	local layerSize = scope:Value(Vector2.zero)
	local topBar = scope:Computed(function(use): number
		return use(Scale.TopBar) / use(Scale.Value)
	end)
	-- Logic/WindowFrame.modal at the largest height: its width, and the room the body may scroll in under the title
	-- bar and over the footer.
	local room = scope:Computed(function(use): WindowFrame.Rect
		local real: Vector2 = use(layerSize)
		local layer = if real.X > 0 and real.Y > 0 then real / use(Scale.Value) else use(Scale.VirtualSize)
		return WindowFrame.modal({ w = layer.X, h = layer.Y }, math.huge, use(topBar))
	end)
	local maxBody = scope:Computed(function(use): number
		local r = use(room)
		return math.max(
			0,
			r.bottom - r.top - use(headerHeight) - WindowFrame.FOOTER_GAP - WindowFrame.FOOTER - use(pad)
		)
	end)
	local padding = scope:Computed(function(use): UDim
		return UDim.new(0, use(pad))
	end)

	local buttonsEdge = scope:Computed(function(use): UDim
		return UDim.new(0, (WindowFrame.FOOTER_GAP + use(pad)) / 2)
	end)
	local body: ScrollingFrame
	body = scope:New("ScrollingFrame")({
		Name = "Body",
		LayoutOrder = 2,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Wood.Tokens.BrassMid,
		ZIndex = 2,
		VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
		[Children] = {
			-- grows with its content up to the room under the title bar, then scrolls
			scope:New("UISizeConstraint")({
				MaxSize = scope:Computed(function(use): Vector2
					return Vector2.new(math.huge, use(maxBody))
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = padding,
				PaddingBottom = padding,
				PaddingLeft = padding,
				PaddingRight = padding,
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
			}),
			if props.Icon or props.IconKey
				then scope:New("Frame")({
					Name = "Seal",
					LayoutOrder = 1,
					Size = UDim2.fromOffset(SEAL, SEAL),
					BackgroundColor3 = Wood.Tokens.Plaque,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = Theme.Stroke.Thick,
							Color = if danger then Wood.Tokens.Danger else Wood.Tokens.BrassMid,
						}),
						ArtIcon(scope, {
							Key = props.IconKey,
							Glyph = props.Icon or "!",
							GlyphColor = if danger then Theme.Paper.Danger else Wood.Tokens.PlaqueText,
							ImageScale = 0.7,
							Size = UDim2.fromScale(1, 1),
							Label = {
								FontFace = Theme.Fonts.Display,
								TextSize = Theme.TextSize.Title,
							},
						}),
					},
				}) :: any
				else nil,
			if props.Message
				then scope:New("TextLabel")({
					Name = "Message",
					LayoutOrder = 2,
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					Text = props.Message,
					RichText = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextWrapped = true,
				}) :: any
				else nil,
			if props.Details
				then Details.new(scope, {
					Name = "Details",
					LayoutOrder = 3,
					Children = {
						scope:New("TextLabel")({
							BackgroundTransparency = 1,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							Text = props.Details,
							RichText = true,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextWrapped = true,
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
					},
				}) :: any
				else nil,
			if props.Content
				then (function(): any
					local content: any = props.Content(scope)
					content.LayoutOrder = 4
					return content
				end)()
				else nil,
			if props.Input
				then TextInput(scope, {
					LayoutOrder = 4,
					Text = text,
					Placeholder = props.Input.Placeholder,
					MaxLength = props.Input.MaxLength,
					Error = errorText,
					OnSubmit = function()
						confirm()
					end,
				})
				else scope:New("TextLabel")({
					Name = "Error",
					LayoutOrder = 6,
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					Visible = scope:Computed(function(use): boolean
						return use(errorText) ~= nil
					end),
					Text = scope:Computed(function(use): string
						return use(errorText) or ""
					end),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Danger,
					TextWrapped = true,
				}),
			if props.Check
				then Toggle(scope, {
					LayoutOrder = 5,
					Value = scope:Value(false),
					Label = props.Check.Label,
					OnChange = props.Check.OnChange,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				}) :: any
				else nil,
		},
	}) :: ScrollingFrame
	-- an error shows at the end of a body that scrolls: scroll to it
	scope:Observer(errorText):onChange(function()
		if Fusion.peek(errorText) ~= nil then
			body.CanvasPosition = Vector2.new(0, math.huge)
		end
	end)

	-- owner 2026-12-09: the wood round the board
	local inset = scope:Computed(function(use): number
		return if use(compact) then Wood.INSET_COMPACT else Wood.INSET
	end)
	local closeWidth = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.CLOSE_WIDE else WindowFrame.CLOSE
	end)

	-- The confirm button; with `Hold`, a press over it fills it and confirms once full (letting go drains it).
	local confirmSize = if props.CancelText
		then UDim2.new(0.5, -Theme.Padding.Medium / 2, 1, 0)
		else UDim2.fromScale(0.6, 1)
	local confirmButton: Instance = Button(scope, {
		LayoutOrder = 2,
		Text = props.ConfirmText,
		Variant = props.Variant or "primary",
		Size = if hold then UDim2.fromScale(1, 1) else confirmSize,
		Disabled = scope:Computed(function(use): boolean
			return not use(canConfirm)
		end),
		OnClick = confirm,
	})
	if hold then
		local function isPress(input: InputObject): boolean
			return input.UserInputType == Enum.UserInputType.MouseButton1
				or input.UserInputType == Enum.UserInputType.Touch
		end
		confirmButton = scope:New("Frame")({
			Name = "Hold",
			LayoutOrder = 2,
			BackgroundTransparency = 1,
			Size = confirmSize,
			[Children] = {
				confirmButton,
				scope:New("TextButton")({
					Name = "Press",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Text = "",
					AutoButtonColor = false,
					ClipsDescendants = true,
					ZIndex = 3,
					[OnEvent("InputBegan")] = function(input: InputObject)
						if isPress(input) then
							setHolding(true)
						end
					end,
					[OnEvent("InputEnded")] = function(input: InputObject)
						if isPress(input) then
							setHolding(false)
						end
					end,
					[OnEvent("MouseLeave")] = function()
						setHolding(false)
					end,
					[Children] = scope:New("Frame")({
						Name = "Fill",
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromScale(use(holdProgress), 1)
						end),
						BackgroundColor3 = Theme.Plain,
						BackgroundTransparency = 0.6,
						BorderSizePixel = 0,
						ZIndex = 3,
					}),
				}),
			},
		})
	end

	return scope:New("TextButton")({
		Name = "ModalOverlay",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = scope:Computed(function(use): number
			return 1 - (1 - DIM) * math.clamp(use(motion), 0, 1)
		end),
		AutoButtonColor = false,
		Text = "",
		Active = true,
		[Out("AbsoluteSize")] = layerSize,

		[Children] = {
			scope:New("Frame")({
				Name = "Dialog",
				-- centred in the room under Roblox's top bar (it is never taller than that less 16)
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(0.5, 0, 0.5, use(topBar) / 2 + Motion.rise(use(motion)))
				end),
				Size = scope:Computed(function(use): UDim2
					local r = use(room)
					return UDim2.fromOffset(r.right - r.left, 0)
				end),
				AutomaticSize = Enum.AutomaticSize.Y,
				-- the frame's dark background shows in the seams between planks (UI/Wood)
				BackgroundColor3 = Wood.SEAM,
				Active = true,

				[Children] = {
					Motion.scale(scope, motion),
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = if danger then Theme.Stroke.Thick else Theme.Stroke.Normal,
						Color = if danger then Wood.Tokens.DangerEdge else Theme.Wood.Edge,
					}),
					-- a danger dialog: a red glow round the frame
					(if danger
						then scope:New("Frame")({
							Name = "Glow",
							BackgroundTransparency = 1,
							Size = UDim2.fromScale(1, 1),
							Interactable = false,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
								scope:New("UIStroke")({
									ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
									Thickness = GLOW,
									Color = Wood.Tokens.Danger,
									Transparency = 0.6,
								}),
							},
						})
						else {}) :: any,
					-- HUD R02: the wooden frame (planks, stiles, brass fittings; the atlas picture once uploaded)
					Wood.frame(scope, {
						Header = headerHeight,
						Bottom = scope:Computed(function(use): number
							return WindowFrame.FOOTER_GAP + WindowFrame.FOOTER + use(pad)
						end),
						Inset = inset,
						Compact = compact,
						ZIndex = 1,
						FittingZIndex = 3,
					}) :: any,
					-- the title band, the board and the buttons, one under another (the studs stay out of the list)
					scope:New("Frame")({
						Name = "Stack",
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						ZIndex = 2,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							-- the title band: the title centred on its plaque and the × of a dialog that can be cancelled
							scope:New("Frame")({
								Name = "Header",
								LayoutOrder = 1,
								Size = scope:Computed(function(use): UDim2
									return UDim2.new(1, 0, 0, use(headerHeight))
								end),
								BackgroundTransparency = 1,
								[Children] = {
									Wood.rule(scope, {
										Side = scope:Computed(function(use): number
											return WindowFrame.CLOSE_INSET + use(closeWidth) + Theme.Padding.Small
										end),
									}),
									Wood.plaque(scope, {
										Text = props.Title,
										TextSize = scope:Computed(function(use): number
											return if use(compact) then Theme.TextSize.Body else Theme.TextSize.Large
										end),
										Height = scope:Computed(function(use): number
											return use(headerHeight) - PLAQUE_MARGIN
										end),
										MaxWidth = scope:Computed(function(use): number
											local r = use(room)
											local side = WindowFrame.CLOSE_INSET
												+ use(closeWidth)
												+ Theme.Padding.Medium
											return r.right - r.left - 2 * side
										end),
									}),
									-- the × at the band's right end (its own row: the plaque stays centred, out of the list)
									scope:New("Frame")({
										Name = "Bar",
										BackgroundTransparency = 1,
										Size = UDim2.fromScale(1, 1),
										ZIndex = 2,
										[Children] = {
											scope:New("UIPadding")({
												PaddingRight = UDim.new(0, WindowFrame.CLOSE_INSET),
											}),
											scope:New("UIListLayout")({
												FillDirection = Enum.FillDirection.Horizontal,
												HorizontalAlignment = Enum.HorizontalAlignment.Right,
												VerticalAlignment = Enum.VerticalAlignment.Center,
											}),
											if props.CancelText
												then Wood.close(scope, {
													Size = scope:Computed(function(use): UDim2
														return UDim2.fromOffset(use(closeWidth), WindowFrame.CLOSE)
													end),
													OnClick = cancel,
													ZIndex = 2,
												}) :: any
												else nil,
										},
									}),
								},
							}),
							-- the board the message lies on, sunk into the wood
							scope:New("Frame")({
								Name = "BoardHolder",
								LayoutOrder = 2,
								BackgroundTransparency = 1,
								Size = UDim2.fromScale(1, 0),
								AutomaticSize = Enum.AutomaticSize.Y,
								[Children] = {
									scope:New("UIPadding")({
										PaddingLeft = scope:Computed(function(use): UDim
											return UDim.new(0, use(inset))
										end),
										PaddingRight = scope:Computed(function(use): UDim
											return UDim.new(0, use(inset))
										end),
									}),
									scope:New("Frame")({
										Name = "Board",
										BackgroundColor3 = Theme.Paper.Surface,
										BorderSizePixel = 0,
										Size = UDim2.fromScale(1, 0),
										AutomaticSize = Enum.AutomaticSize.Y,
										[Children] = {
											scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
											scope:New("UIStroke")({
												ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
												Thickness = Theme.Stroke.Thin,
												Color = Wood.Tokens.Ink,
											}),
											Wood.rim(scope, 1),
											Wood.boardShadow(scope, 1),
											body,
										},
									}),
								},
							}),
							-- the footer: the buttons stay under the scrolling body
							scope:New("Frame")({
								Name = "Buttons",
								LayoutOrder = 3,
								BackgroundTransparency = 1,
								Size = scope:Computed(function(use): UDim2
									return UDim2.new(1, 0, 0, WindowFrame.FOOTER_GAP + WindowFrame.FOOTER + use(pad))
								end),
								[Children] = {
									-- owner 2026-12-09 (a window's footer hung low on its frame): the buttons in the
									-- middle of the band, as much wood over them as under them
									scope:New("UIPadding")({
										PaddingTop = buttonsEdge,
										PaddingBottom = buttonsEdge,
										PaddingLeft = padding,
										PaddingRight = padding,
									}),
									scope:New("UIListLayout")({
										FillDirection = Enum.FillDirection.Horizontal,
										HorizontalAlignment = Enum.HorizontalAlignment.Center,
										SortOrder = Enum.SortOrder.LayoutOrder,
										Padding = UDim.new(0, Theme.Padding.Medium),
									}),
									if props.CancelText
										then Button(scope, {
											LayoutOrder = 1,
											Text = props.CancelText,
											Variant = "secondary",
											Size = UDim2.new(0.5, -Theme.Padding.Medium / 2, 1, 0),
											Disabled = busy,
											OnClick = cancel,
										}) :: any
										else nil,
									confirmButton,
								},
							}),
						},
					}),
				},
			}),
		},
	})
end

return Modal
