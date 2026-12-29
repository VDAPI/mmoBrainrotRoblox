--!strict
-- Game window: framed panel with a title bar and close button. Draggable by the title bar on PC,
-- full screen on touch devices. Opened and stacked by WindowManager; content goes in [Children].
-- S135/S136 (Data/UiWindows `surface`): parchment body (iron for the admin overlay), iron frame with an inner brass
-- line, dark iron title bar with a Merriweather title and a brass rule.
-- Owner 2026-12-09 (his plan: "w stylu drewnianej tablicy", a wooden board like his reference quest journal): the
-- frame and the title band are wood (UI/Wood: planks, seams, brass studs in the corners), the title stands centred on
-- a dark plaque with a light stone edge, the × is red with a light edge, and the content lies on the dark-brown board
-- sunk into the wood (Theme.Paper, white text). A window with a Footer has its buttons on a wooden band under the
-- board, like the reference's green button. Every rectangle stays where Logic/WindowFrame puts it: the board is drawn
-- inside the content's padding.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C: the frame follows
-- Logic/WindowFrame, which tests/uiframe.spec proves on every screen. On a touch screen the window starts under
-- Roblox's top bar (UI/Scale.TopBar; its title bar used to stand under the bar's buttons); a phone
-- (UI/PhoneLayout.Compact) gets the 44-px title bar, the tighter padding, a 20-px title and a 52 x 44 ×. The title
-- keeps to one line, '…' at its end. A dragged PC window keeps its title bar top bar + 8 down and 80 px of it on the
-- screen (WindowFrame.clampDrag; it could reach the screen's top edge, under the bar).
-- Optional parts, for the windows that adopt them (UI packages D and E; a window without them looks as before):
--   Footer        actions pinned under the content, outside its scroll (ButtonHeight 52 buttons, right-aligned)
--   Scroll        the content in one vertical ScrollingFrame
--   HeaderAction  a button in the title bar's left corner (WindowManager's phone switch to and from the backpack)
--   Help          the (?) in the title bar's left corner: 1-3 sentences in an InfoTip popover (limit 240 characters)
-- HUD R02 F0b-1 (art/zespol/hud/okno, family A "dark oak with brass"): UI/Wood draws the frame (planks, stiles, brass
-- fittings; one 9-slice atlas picture once uploaded), the navy board with its brass rim, the title on a brass ribbon
-- over a brass rule, the red × in a brass ring. Fixed places: the × always in the right corner, "‹ service" / (?) in
-- the left one (a back button next to the × made thumbs miss). The scroll bar is brass.
--   Title         the title band's own line instead of the window's (the wardrobe names its department on a phone)
--   Corner        what stands in the title bar's left corner (`CornerRoom` wide: the wardrobe's balance)
--   Scene         a window that lays out everything under its title band itself (the wardrobe, mock-up R03): no padding
--                 round the content, `Band` more wood over the board and `Rail` left of it for the content's own tabs
--                 with `Boards` two boards instead of one, at these rectangles of the content (the look windows,
--                 Logic/LookLayout), planks round them and an upright between them, `Foot` wood under them, `Switch`
--                 in the title band's right corner, left of the × (its room is the scene's own reckoning:
--                 LookLayout.SEX, the title keeps the middle)
--   Zoom          the window's own scale over the UI scale on PC (Logic/WindowFrame.zoom)
-- A window without OnClose is a screen of its own (the character creator): no ×, it stands still, and its layer starts
-- under Roblox's top bar already.
-- A window's build function (WindowManager.WindowDef.build) may return them with its content as Window.Parts.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Sounds)
local InfoTip = require(script.Parent.InfoTip)
local ScrollFade = require(script.Parent.ScrollFade)
local Theme = require(script.Parent.Parent.Theme)
local TouchPad = require(script.Parent.TouchPad)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

-- A button in the title bar, left of the ×: one line of text, hidden while `Visible` is false.
export type HeaderAction = {
	Text: UsedAs<string>,
	OnClick: () -> (),
	Visible: UsedAs<boolean>?,
	Name: string?,
}

export type Scene = {
	Band: UsedAs<number>,
	Rail: UsedAs<number>?,
	Boards: Fusion.StateObject<{ WindowFrame.Rect }>?, -- the left and the right one
	Foot: UsedAs<number>?,
	Switch: Instance?,
}

-- What a window's build function may return instead of its bare content: the content plus the optional parts, which
-- WindowManager passes on to the Window as props.
export type Parts = {
	Content: Fusion.Child,
	Footer: Fusion.Child?,
	Scroll: boolean?,
	HeaderAction: HeaderAction?,
	Help: UsedAs<string>?,
	Title: UsedAs<string>?,
	Corner: Instance?,
	CornerRoom: UsedAs<number>?,
	Scene: Scene?,
	Zoom: UsedAs<number>?,
}

export type Props = {
	Title: UsedAs<string>,
	Size: Vector2, -- desktop size in virtual pixels
	Offset: Vector2?, -- initial offset from the screen centre (desktop), e.g. side-by-side windows
	-- UI package C: the offset as a value its opener may set later (WindowManager moves a service aside when the
	-- backpack opens next to it); wins over Offset, and dragging the window writes to it
	Place: Fusion.Value<Vector2>?,
	OnClose: (() -> ())?, -- nil: see the header
	OnFocus: (() -> ())?,
	ZIndex: UsedAs<number>?,
	Name: string?,
	Surface: Theme.SurfaceName?, -- S136: "paper" (default) or "iron" (the admin overlay); Data/UiWindows
	Still: boolean?, -- it stands at once (it takes the place of another window of the same talk)
	Closing: Fusion.Value<boolean>?, -- W28: true plays the closing motion (WindowManager removes the window after it)
	-- UI package C (optional, see the header):
	Footer: Fusion.Child?,
	Scroll: boolean?,
	HeaderAction: HeaderAction?,
	Help: UsedAs<string>?, -- HUD R02: the (?) in the left corner (rich text, 1-3 sentences)
	Corner: Instance?,
	CornerRoom: UsedAs<number>?,
	Scene: Scene?,
	Zoom: UsedAs<number>?,
	[typeof(Children)]: Fusion.Child?,
}

-- Owner 2026-12-09: the room kept for a header action (the phone's switch to and from the backpack) on each side of the
-- centred title plaque, and the gap between the plaque and the buttons.
local ACTION_ROOM = 152
-- UI review 2: a button in the left corner is this tall, inside the band (its touch area stays 44), and stands this far
-- past the frame's plank.
local ACTION_HEIGHT = 30
local ACTION_INSET = 4
local PLAQUE_GAP = 12
-- HUD R02: the (?) disc's drawn diameter (the mock-up's 30 at ~85% of 1080p; its target is the ×'s 44).
local HELP_SIZE = 30
-- The plaque is the title band less this much (top and bottom together).
local PLAQUE_MARGIN = 6

-- A title bar button (a stone face, as wide as its one line of text).
local function headerButton(scope: Scope, action: HeaderAction): Instance
	local hovered = scope:Value(false)
	local pressed = scope:Value(false)
	local function click()
		Sounds.play("click")
		action.OnClick()
	end
	local button = scope:New("TextButton")({
		Name = action.Name or "HeaderAction",
		LayoutOrder = 1,
		Visible = action.Visible,
		Size = UDim2.fromOffset(0, ACTION_HEIGHT),
		AutomaticSize = Enum.AutomaticSize.X,
		AutoButtonColor = false,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return Wood.stoneFace(use(pressed), use(hovered))
		end),
		Text = action.Text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Stone.Text,
		TextWrapped = false,
		ZIndex = 2,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
			pressed:set(false)
		end,
		[OnEvent("MouseButton1Down")] = function()
			pressed:set(true)
		end,
		[OnEvent("MouseButton1Up")] = function()
			pressed:set(false)
		end,
		[OnEvent("Activated")] = click,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Wood.Tokens.BrassMid,
			}),
			Wood.stoneLight(scope),
			Wood.bevel(scope),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			scope:New("UISizeConstraint")({ MinSize = Vector2.new(WindowFrame.CLOSE, 0) }),
		},
	})
	TouchPad.attach(scope, button, click)
	return button
end

-- The light of a scene's board: the board's own navy, a little lighter at two thirds (where a figure stands), darker at
-- the bottom (mock-up R03).
local function sceneShade(scope: Scope): Instance
	return scope:New("UIGradient")({
		Name = "SceneShade",
		Rotation = 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Theme.mix(Theme.Plain, Theme.Shade, 0.16)),
			ColorSequenceKeypoint.new(0.6, Theme.Plain),
			ColorSequenceKeypoint.new(1, Theme.mix(Theme.Plain, Theme.Shade, 0.38)),
		}),
	})
end

local function Window(scope: Scope, props: Props): Instance
	-- Offset from the screen centre, in virtual pixels (desktop only).
	local offset: Fusion.Value<Vector2> = props.Place or scope:Value(props.Offset or Vector2.zero) :: any
	-- W28: the opening motion (scale up and rise into place) and, once `Closing` is set, the same path backwards
	local motion = Motion.progress(scope, props.Closing, props.Still)
	local dragging = false
	local dragStart = Vector2.zero
	local offsetStart = Vector2.zero

	local fullscreen = Device.Touch
	local compact = PhoneLayout.Compact
	-- Roblox's top bar in the layer's virtual pixels (the windows' layer covers the whole screen, the bar included)
	local onClose = props.OnClose
	local topBar = scope:Computed(function(use): number
		return if onClose then use(Scale.TopBar) / use(Scale.Value) else 0
	end)
	local headerHeight = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.HEADER_COMPACT else WindowFrame.HEADER
	end)
	local scene = props.Scene
	-- the title band with the scene's own band of wood under it: where the board starts
	local boardTop = scope:Computed(function(use): number
		return use(headerHeight) + (if scene then use(scene.Band) else 0)
	end)
	-- on a touch screen every window covers the screen, whatever its own scale
	local zoom = scope:Computed(function(use): number
		return if props.Zoom ~= nil and not use(fullscreen) then use(props.Zoom) else 1
	end)
	local padding = scope:Computed(function(use): UDim
		if scene then
			return UDim.new()
		end
		return UDim.new(0, if use(compact) then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING)
	end)
	local size = { w = props.Size.X, h = props.Size.Y }

	-- The offset kept where WindowFrame.clampDrag allows on this screen, under this top bar.
	local function clampOffset(value: Vector2, screen: Vector2, bar: number): Vector2
		local z = Fusion.peek(zoom)
		local drawn = { w = size.w * z, h = size.h * z }
		local o = WindowFrame.clampDrag({ w = screen.X, h = screen.Y }, drawn, { x = value.X, y = value.Y }, bar)
		return Vector2.new(o.x, o.y)
	end
	-- Where the PC window stands: clamped again whenever the screen or the top bar changes, not only while dragged.
	local shown = scope:Computed(function(use): Vector2
		use(zoom)
		return clampOffset(use(offset), use(Scale.VirtualSize), use(topBar))
	end)

	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input)
			if dragging and input.UserInputType == Enum.UserInputType.MouseMovement then
				local delta = Scale.toVirtual(Vector2.new(input.Position.X, input.Position.Y)) - dragStart
				offset:set(clampOffset(offsetStart + delta, Fusion.peek(Scale.VirtualSize), Fusion.peek(topBar)))
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input)
			if input.UserInputType == Enum.UserInputType.MouseButton1 then
				dragging = false
			end
		end)
	)

	local body = Theme.surface(props.Surface).Surface
	-- S135: the frame is square on the phone and only slightly rounded on PC
	local corner = Theme.Corner.Small
	-- Owner 2026-12-09: the wood round the board (inside the content's padding)
	local inset = scope:Computed(function(use): number
		return if use(compact) then Wood.INSET_COMPACT else Wood.INSET
	end)
	-- owner 2026-12-29 ("as if there were two windows in one"): a wooden window without a scene has ONE inner field,
	-- from edge to edge of the frame's planks (WindowFrame.WOOD), under its title, its content and its footer. The board
	-- lay over the planks on both sides with a rim of its own, wider than the title band and the footer's tray.
	local whole = scene == nil and props.Surface ~= "iron"
	local wood = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.WOOD_COMPACT else WindowFrame.WOOD
	end)
	-- the wood under the board: the footer's band (its buttons FOOTER_GAP under the body, as high over the frame's
	-- bottom as WindowFrame puts them) or the plain inset
	local shelfHeight = scope:Computed(function(use): number
		if scene and scene.Foot ~= nil then
			return use(scene.Foot)
		elseif props.Footer then
			local pad = if use(compact) then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING
			local drop = if use(compact) then WindowFrame.FOOTER_DROP_COMPACT else WindowFrame.FOOTER_DROP
			return pad - drop + WindowFrame.FOOTER + WindowFrame.FOOTER_GAP
		end
		return use(inset)
	end)

	local closeWidth = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.CLOSE_WIDE else WindowFrame.CLOSE
	end)
	-- The room each corner of the title band keeps (the plaque stays centred, so both sides keep the wider one): the
	-- × on the right; the header action and the (?) on the left.
	local sideRoom = scope:Computed(function(use): number
		local left = (if props.HeaderAction then ACTION_ROOM else 0)
			+ (if props.Help then WindowFrame.CLOSE + Theme.Padding.Small else 0)
			+ (if props.CornerRoom ~= nil then use(props.CornerRoom) else 0)
		return math.max(if onClose then use(closeWidth) else 0, left)
	end)

	-- The content: as passed, in one vertical scroll (Scroll), above a pinned footer (Footer).
	local footer = props.Footer
	-- owner 2026-12-09: the footer's buttons drop into the content's bottom padding (WindowFrame.FOOTER_DROP)
	local drop = scope:Computed(function(use): number
		return if use(compact) then WindowFrame.FOOTER_DROP_COMPACT else WindowFrame.FOOTER_DROP
	end)
	local bodySize = scope:Computed(function(use): UDim2
		local space = if footer then WindowFrame.FOOTER + WindowFrame.FOOTER_GAP - use(drop) else 0
		return UDim2.new(1, 0, 1, -space)
	end)
	local content: Fusion.Child = props[Children] :: any
	if props.Scroll then
		content = scope:New("ScrollingFrame")({
			Name = "Scroll",
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			Size = bodySize,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			-- HUD R02: a brass bar (the text-coloured 6 px one was lost on the board)
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = if props.Surface == "iron"
				then Theme.surface(props.Surface).TextMuted
				else Wood.Tokens.BrassMid,
			VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
			-- the scroll clips at its edge: room for the frame lines of fields and cards, and a gap before its bar
			[Children] = {
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingBottom = UDim.new(0, Theme.Padding.Small),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingRight = UDim.new(0, Theme.Padding.Small),
				}),
				content :: any,
			},
		})
		content = {
			content,
			-- a row cut at the edge fades into the board
			ScrollFade(scope, content :: any, {
				Color = body,
				Position = scope:Computed(function(use): UDim2
					local size = use(bodySize)
					return UDim2.new(0, 0, size.Y.Scale, size.Y.Offset)
				end),
				Width = UDim.new(1, -Theme.Padding.Small),
			}),
		} :: any
	elseif footer then
		content = scope:New("Frame")({
			Name = "Body",
			BackgroundTransparency = 1,
			Size = bodySize,
			[Children] = content :: any,
		})
	end
	-- HUD R02 F0b-1: the dead `Rule` (transparent since 2026-12-09) is gone; the board's lower edge parts the content
	-- from the buttons.
	local footerRow: Fusion.Child = if footer
		then scope:New("Frame")({
			Name = "Footer",
			BackgroundTransparency = 1,
			AnchorPoint = Vector2.new(0, 1),
			Position = scope:Computed(function(use): UDim2
				return UDim2.new(0, 0, 1, use(drop))
			end),
			Size = UDim2.new(1, 0, 0, WindowFrame.FOOTER),
			[Children] = {
				scope:New("Frame")({
					Name = "Buttons",
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 1),
					[Children] = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							-- owner 2026-12-09 ("przycisk Ruszaj niewycentrowany"): centred under the board
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, Theme.Padding.Small),
						}),
						footer :: any,
					},
				}),
			},
		})
		else {}

	-- the board, or the two boards of a scene with the upright between them
	local boards: { Instance } = {}
	local places = if scene then scene.Boards else nil
	if places then
		local function placed(pick: ({ WindowFrame.Rect }) -> WindowFrame.Rect): (any, any)
			return scope:Computed(function(use): UDim2
				local r = pick(use(places))
				return UDim2.fromOffset(r.left, use(headerHeight) + r.top)
			end),
				scope:Computed(function(use): UDim2
					local r = pick(use(places))
					return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
				end)
		end
		for i, name in { "BoardLeft", "BoardRight" } do
			local at, extent = placed(function(list): WindowFrame.Rect
				return list[i]
			end)
			table.insert(
				boards,
				Wood.board(scope, {
					Name = name,
					At = at,
					Size = extent,
					Top = 0,
					Inset = 0,
					Bottom = 0,
					Shade = sceneShade(scope),
					Color = Theme.Paper.Raised,
					ZIndex = 2,
				})
			)
		end
		local at, extent = placed(function(list): WindowFrame.Rect
			return { left = list[1].right, top = list[1].top, right = list[2].left, bottom = list[1].bottom }
		end)
		table.insert(boards, Wood.post(scope, at, extent, 1))
	else
		-- the navy board the content lies on, sunk into the wood under the title band (a footer's buttons stand on
		-- the wood under it)
		table.insert(
			boards,
			Wood.board(scope, {
				Flat = whole,
				Top = if whole then wood else boardTop,
				Left = if scene then scene.Rail else nil,
				Shade = if scene then sceneShade(scope) else nil,
				Inset = if whole then wood else inset,
				Bottom = if whole then wood else shelfHeight,
				Color = if scene then Theme.Paper.Raised else body,
				ZIndex = 2,
			})
		)
	end

	if whole and footer then
		-- the one thin line that parts the content from the buttons
		table.insert(
			boards,
			scope:New("Frame")({
				Name = "FooterLine",
				AnchorPoint = Vector2.new(0, 1),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(wood), 1, -use(shelfHeight))
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -2 * use(wood), 0, Theme.Stroke.Thin)
				end),
				BackgroundColor3 = Wood.Tokens.BrassMid,
				BackgroundTransparency = 0.45,
				BorderSizePixel = 0,
				ZIndex = 2,
				Interactable = false,
			})
		)
	end

	return scope:New("Frame")({
		Name = props.Name or "Window",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = scope:Computed(function(use): UDim2
			local rise = Motion.rise(use(motion))
			if use(fullscreen) then
				-- from the bottom of Roblox's top bar to the bottom of the layer (the device's safe area)
				return UDim2.new(0.5, 0, 0.5, use(topBar) / 2 + rise)
			end
			local o: Vector2 = use(shown)
			return UDim2.new(0.5, o.X, 0.5, o.Y + rise)
		end),
		Size = scope:Computed(function(use): UDim2
			if use(fullscreen) then
				return UDim2.new(1, 0, 1, -use(topBar))
			end
			return UDim2.fromOffset(props.Size.X, props.Size.Y)
		end),
		ZIndex = props.ZIndex,
		-- the frame's dark background shows in the seams between planks (UI/Wood); an iron window keeps its iron
		BackgroundColor3 = if props.Surface == "iron" then body else Wood.SEAM,
		Active = true, -- swallow clicks so they do not reach the world

		[OnEvent("InputBegan")] = function(input: InputObject)
			if
				props.OnFocus
				and (
					input.UserInputType == Enum.UserInputType.MouseButton1
					or input.UserInputType == Enum.UserInputType.Touch
				)
			then
				props.OnFocus()
			end
		end,

		[Children] = {
			-- owner 2026-12-29 ("the windows jump as if they were only being made"): the window only rises into place.
			-- A scale that grew from 0.93 wrapped every text and measured every list anew on each frame of the opening.
			scope:New("UIScale")({ Scale = zoom }),
			scope:New("UICorner")({
				CornerRadius = scope:Computed(function(use): UDim
					return if use(fullscreen) then UDim.new(0, 0) else corner
				end),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Wood.Edge,
			}),
			-- HUD R02: the wooden frame (planks, stiles, brass fittings, rivets; the atlas picture once uploaded)
			(if props.Surface == "iron"
				then {}
				else Wood.frame(scope, {
					Header = if whole then wood else boardTop,
					Bottom = if whole then wood else shelfHeight,
					Inset = if whole then wood else inset,
					Compact = compact,
					ZIndex = 1,
					FittingZIndex = 4,
					Drawn = places ~= nil,
				})) :: any,
			boards :: any,
			scope:New("Frame")({
				Name = "Header",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(headerHeight))
				end),
				BackgroundTransparency = 1,
				Active = true,
				ZIndex = 3,

				[OnEvent("InputBegan")] = function(input: InputObject)
					if
						input.UserInputType == Enum.UserInputType.MouseButton1
						and onClose
						and not Fusion.peek(fullscreen)
					then
						dragging = true
						dragStart = Scale.toVirtual(Vector2.new(input.Position.X, input.Position.Y))
						offsetStart = Fusion.peek(shown)
					end
				end,

				[Children] = {
					-- the brass rule across the band, clear of the corners' buttons
					Wood.rule(scope, {
						Side = scope:Computed(function(use): number
							return WindowFrame.CLOSE_INSET + use(sideRoom) + PLAQUE_GAP / 2
						end),
						ZIndex = 3,
					}),
					-- the title on its ribbon, centred on the band and clear of the buttons on both sides
					Wood.plaque(scope, {
						Text = props.Title,
						TextSize = scope:Computed(function(use): number
							return if use(compact) then Theme.TextSize.Body else Theme.TextSize.Large
						end),
						Height = scope:Computed(function(use): number
							return use(headerHeight) - PLAQUE_MARGIN
						end),
						MaxWidth = scope:Computed(function(use): number
							local width = if use(fullscreen) then use(Scale.VirtualSize).X else props.Size.X
							return width - 2 * (WindowFrame.CLOSE_INSET + use(sideRoom) + PLAQUE_GAP)
						end),
						ZIndex = 3,
					}),
					-- the left corner: the header action ("‹ service" on a phone) and the (?) help
					scope:New("Frame")({
						Name = "Left",
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 1),
						ZIndex = 4,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Left,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, Theme.Padding.Small),
							}),
							scope:New("UIPadding")({
								PaddingLeft = scope:Computed(function(use): UDim
									if props.HeaderAction == nil and props.Corner == nil then
										return UDim.new(0, WindowFrame.CLOSE_INSET)
									end
									local wood = if use(compact) then WindowFrame.WOOD_COMPACT else WindowFrame.WOOD
									return UDim.new(0, wood + ACTION_INSET)
								end),
							}),
							props.Corner :: any,
							(if props.HeaderAction then headerButton(scope, props.HeaderAction) else {}) :: any,
							(if props.Help
								then scope:New("Frame")({
									Name = "Help",
									LayoutOrder = 2,
									BackgroundTransparency = 1,
									Size = UDim2.fromOffset(WindowFrame.CLOSE, WindowFrame.CLOSE),
									ZIndex = 4,
									[Children] = InfoTip.new(scope, {
										Text = props.Help,
										Title = props.Title,
										Glyph = "?",
										Ring = true,
										Size = HELP_SIZE,
										AnchorPoint = Vector2.new(0.5, 0.5),
										Position = UDim2.fromScale(0.5, 0.5),
										ZIndex = 4,
									}),
								})
								else {}) :: any,
						},
					}),
					-- the × alone in the right corner
					scope:New("Frame")({
						Name = "Bar",
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 1),
						ZIndex = 4,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Right,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, Theme.Padding.Small),
							}),
							(if scene and scene.Switch then scene.Switch else {}) :: any,
							scope:New("UIPadding")({
								PaddingRight = UDim.new(0, WindowFrame.CLOSE_INSET),
							}),
							-- WindowFrame.rect's ×: 44 x 44, on a phone 52 wide and as tall as its title bar
							(if onClose
								then Wood.close(scope, {
									LayoutOrder = 3,
									Size = scope:Computed(function(use): UDim2
										return UDim2.fromOffset(use(closeWidth), WindowFrame.CLOSE)
									end),
									OnClick = onClose,
									ZIndex = 4,
								})
								else {}) :: any,
						},
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Content",
				BackgroundTransparency = 1,
				ZIndex = 3,
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(headerHeight))
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 1, -use(headerHeight))
				end),
				ClipsDescendants = true,
				[Children] = {
					scope:New("UIPadding")({
						PaddingTop = padding,
						PaddingBottom = padding,
						PaddingLeft = padding,
						PaddingRight = padding,
					}),
					content :: any,
					footerRow :: any,
				},
			}),
		},
	})
end

return Window
