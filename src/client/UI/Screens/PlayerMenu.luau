--!strict
-- S133: the player menu (actions on another player). Header: PvP dot, character name with the guild tag, level and
-- class. On a PC it opens at the mouse (kept inside the screen); on a touch screen it is a bottom sheet with large
-- buttons. Lives in an unscaled ScreenGui (PartyController), so pixels are screen pixels.
-- 2026-12-15 (audyt-spolecznosc P1, P5): three zones from Logic/Social.menuLayout. A row of four big icons (Whisper,
-- Party, Trade, Profile), "More" (Letter, Duel, Guild, Friend, Follow; folds, open on a PC and closed on a touch
-- screen at first, then as the player left it), and after a line Ignore and Report in red. A player the local player
-- ignores gets one bar "You ignore this player · Stop" instead of a reason under every contact. An entry unavailable
-- right now stays, greyed out, with one short line saying why (a greyed icon says it under the icon row).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local PvpDot = require(script.Parent.Parent.Components.PvpDot)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local Social = require(ReplicatedStorage.Shared.Logic.Social)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Target: Fusion.Value<Player?>,
	At: Fusion.UsedAs<Vector2>,
	Touch: Fusion.UsedAs<boolean>,
	-- What the local player knows about the target right now (Logic/Social.MenuContext).
	Context: (use: Fusion.Use, target: Player) -> Social.MenuContext,
	OnAction: (id: string, target: Player) -> (),
}

local PC_WIDTH = 280
local SHEET_MAX_WIDTH = 520
local ROW_PC = 36
local ROW_TOUCH = Theme.Size.MinTouch + 4
local ICON_PC = 54
local ICON_TOUCH = 64
local FOLD = 26 -- the "More" line
local GAP = 6 -- between the zones
-- Owner 2026-12-13 ("zeby tu pokazywało tez avatar i ramke"): the header starts with the target's portrait, their
-- Roblox head shot inside the portrait frame they wear (player attribute CosmeticFrame, CosmeticService).
local TILE = 44
local REACH = CosmeticRules.frameReach(TILE)
local HEADER = TILE + 2 * REACH
local TEXT_X = HEADER + 6 -- the name and level start right of the portrait
local LINE = Theme.TextSize.Small + 4 -- one line of a reason
local PAD = 8 -- the menu's inner padding on each side

-- "More" open or closed for the rest of the session (nil: the device's default).
local moreOpen: boolean? = nil

local function escape(text: string): string
	return (string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

-- The menu's ScreenGui keeps the top bar inset (mouse positions are inset-relative), so its area is the viewport
-- minus that inset.
local function viewport(): Vector2
	local camera = Workspace.CurrentCamera
	local size = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	return size - GuiService:GetGuiInset()
end

-- Owner 2026-12-13 ("ramka na dole buguje sie"): every height is computed here from the content and set explicitly
-- (AutomaticSize did not grow again for a wrapped reason line).

-- Height of a reason line: one line, or two when the measured text is wider than the row.
local function reasonHeight(use: Fusion.Use, key: string, width: number): number
	local text = Text.get(use, key)
	local lines = if TextMeasure.width(use, text, Theme.Fonts.Body, Theme.TextSize.Small) > width then 2 else 1
	return lines * LINE
end

-- Height of one entry: its button and, when it is greyed out, the reason line under it.
local function entryHeight(use: Fusion.Use, e: Social.MenuEntry, row: number, width: number): number
	if e.reasonKey then
		return row + 2 + reasonHeight(use, e.reasonKey, width)
	end
	return row
end

-- Height of the "More" list (rows plus the 4 px gaps between them).
local function listHeight(use: Fusion.Use, entries: { Social.MenuEntry }, row: number, width: number): number
	local list = 0
	for i, e in entries do
		list += entryHeight(use, e, row, width)
		if i > 1 then
			list += 4
		end
	end
	return list
end

-- The first reason of a zone's greyed entries (shown once under the zone).
local function zoneReason(entries: { Social.MenuEntry }): string?
	for _, e in entries do
		if e.reasonKey then
			return e.reasonKey
		end
	end
	return nil
end

-- The "More" list scrolls past 40% of the screen.
local function listCap(screenY: number): number
	return math.max(120, screenY * 0.4)
end

-- Character name, guild tag, level, class and PvP state from the target's character attributes.
type Head = { name: string, tag: string?, level: number?, class: string?, pvp: string, frame: string?, userId: number }

local function headOf(target: Player): Head
	local model = target.Character
	local function attr(name: string): any
		return if model then model:GetAttribute(name) else nil
	end
	local charName = attr("CharName")
	local tag = attr("GuildTag")
	local zone = attr("PvpZone")
	local frame = target:GetAttribute("CosmeticFrame")
	return {
		frame = if type(frame) == "string" and frame ~= "" then frame else nil,
		userId = target.UserId,
		name = if type(charName) == "string" then charName else target.DisplayName,
		tag = if type(tag) == "string" and tag ~= "" then tag else nil,
		level = attr("Level"),
		class = attr("ClassId"),
		pvp = PvpRules.indicator(
			attr("PvpEnabled") == true,
			if type(zone) == "string" then zone :: any else nil,
			nil,
			nil,
			0,
			attr("Novice") == true -- 2026-12-15 pvp_ochrona (P2)
		),
	}
end

-- The heights of the zones under the header (0 = the zone is not shown).
type Heights = {
	banner: number,
	icons: number,
	iconReason: number,
	fold: number,
	list: number,
	bottom: number,
	bottomReason: number,
}

local function PlayerMenu(scope: Scope, props: Props): Instance
	-- Re-read the attributes a few times a second while the menu is open (they replicate with the character).
	local tick = scope:Value(0)
	local elapsed = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			elapsed += dt
			if elapsed >= 0.5 and Fusion.peek(props.Target) ~= nil then
				elapsed = 0
				tick:set(Fusion.peek(tick) + 1)
			end
		end)
	)
	local folded = scope:Value(false)
	table.insert(
		scope,
		scope:Observer(props.Target):onChange(function()
			if Fusion.peek(props.Target) ~= nil then
				local open = moreOpen
				if open == nil then
					open = not Fusion.peek(props.Touch)
				end
				folded:set(not open)
			end
		end)
	)

	local head = scope:Computed(function(use): Head?
		use(tick)
		local target = use(props.Target)
		return if target then headOf(target) else nil
	end)

	local layout = scope:Computed(function(use): Social.MenuLayout
		local target = use(props.Target)
		if not target then
			return { banner = nil, icons = {}, more = {}, bottom = {} }
		end
		return Social.menuLayout(props.Context(use, target))
	end)

	local width = scope:Computed(function(use): number
		use(props.Target)
		if use(props.Touch) then
			return math.min(SHEET_MAX_WIDTH, viewport().X - 32)
		end
		return PC_WIDTH
	end)

	local rowHeight = scope:Computed(function(use): number
		return if use(props.Touch) then ROW_TOUCH else ROW_PC
	end)

	-- The text width inside the menu (the padding and the scroll bar off).
	local inner = scope:Computed(function(use): number
		return use(width) - 2 * PAD - 4
	end)

	local heights = scope:Computed(function(use): Heights
		local l = use(layout)
		local row = use(rowHeight)
		local room = use(inner)
		local iconReason = zoneReason(l.icons)
		local bottomReason = zoneReason(l.bottom)
		return {
			banner = if l.banner then row + 8 else 0,
			icons = if #l.icons > 0 then (if use(props.Touch) then ICON_TOUCH else ICON_PC) else 0,
			iconReason = if iconReason then reasonHeight(use, iconReason, room) else 0,
			fold = if #l.more > 0 then FOLD else 0,
			list = if #l.more > 0 and not use(folded) then listHeight(use, l.more, row, room) else 0,
			bottom = if #l.bottom > 0 then 1 + GAP + row else 0,
			bottomReason = if bottomReason then reasonHeight(use, bottomReason, room) else 0,
		}
	end)

	-- Height of the open menu: padding, header and every shown zone with the gaps between them (the list capped).
	local function menuHeight(use: Fusion.Use, screenY: number): number
		local h = use(heights)
		local total = 2 * PAD + HEADER
		for _, part in
			{ h.banner, h.icons, h.iconReason, h.fold, math.min(h.list, listCap(screenY)), h.bottom, h.bottomReason }
		do
			if part > 0 then
				total += GAP + part
			end
		end
		return total
	end

	local function run(id: string)
		local target = Fusion.peek(props.Target)
		props.Target:set(nil)
		if target and target.Parent == Players then
			props.OnAction(id, target)
		end
	end

	local function reasonLine(
		s: Scope,
		order: number,
		key: Fusion.UsedAs<string?>,
		height: Fusion.UsedAs<number>
	): Instance
		return s:New("TextLabel")({
			Name = "Reason",
			LayoutOrder = order,
			Size = s:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(height))
			end),
			Visible = s:Computed(function(use): boolean
				return use(height) > 0
			end),
			BackgroundTransparency = 1,
			TextWrapped = true,
			Text = s:Computed(function(use): string
				local k = use(key)
				return if k then Text.get(use, k) else ""
			end),
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end

	-- Zone 1: the big icons (glyph over the label).
	local icons = scope:Computed(function(use, s: Scope): { Instance }
		local l = use(layout)
		local out = {}
		local n = math.max(1, #l.icons)
		for i, e in l.icons do
			table.insert(
				out,
				s:New("TextButton")({
					Name = e.id,
					LayoutOrder = i,
					Size = UDim2.new(1 / n, -(GAP * (n - 1)) / n, 1, 0),
					AutoButtonColor = e.enabled,
					BackgroundColor3 = Theme.Paper.Raised,
					BackgroundTransparency = if e.enabled then 0 else 0.5,
					Text = "",
					[OnEvent("Activated")] = function()
						if e.enabled then
							Sounds.play("click")
							run(e.id)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							Color = Theme.Paper.Border,
							Thickness = 1,
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						}),
						s:New("TextLabel")({
							Name = "Glyph",
							Size = UDim2.fromScale(1, 0.55),
							BackgroundTransparency = 1,
							Text = Social.MENU_ICONS[e.id] or "",
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Large,
							TextColor3 = Theme.Paper.Heading,
							TextTransparency = if e.enabled then 0 else 0.5,
						}),
						s:New("TextLabel")({
							Name = "Label",
							Position = UDim2.fromScale(0, 0.55),
							Size = UDim2.new(1, 0, 0.45, -2),
							BackgroundTransparency = 1,
							Text = Text.T(s, e.labelKey),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextTransparency = if e.enabled then 0 else 0.5,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
					} :: any,
				})
			)
		end
		return out
	end)

	-- Zone 2: the "More" list (an entry with its reason line under it).
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local touch = use(props.Touch)
		local height = use(rowHeight)
		local room = use(inner)
		local out = {}
		for i, e in use(layout).more do
			local children: { Instance } = {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
				Button(s, {
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, height),
					TextSize = if touch then Theme.TextSize.Body else Theme.TextSize.Small,
					Variant = "secondary",
					Text = Text.T(s, e.labelKey),
					Disabled = not e.enabled,
					OnClick = function()
						run(e.id)
					end,
				}),
			}
			if e.reasonKey then
				table.insert(children, reasonLine(s, 2, e.reasonKey, reasonHeight(use, e.reasonKey, room)))
			end
			table.insert(
				out,
				s:New("Frame")({
					Name = e.id,
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, entryHeight(use, e, height, room)),
					BackgroundTransparency = 1,
					[Children] = children,
				})
			)
		end
		return out
	end)

	-- Zone 3: Ignore and Report side by side (red: nobody clicks them by chance).
	local bottom = scope:Computed(function(use, s: Scope): { Instance }
		local l = use(layout)
		local out = {}
		local n = math.max(1, #l.bottom)
		for i, e in l.bottom do
			table.insert(
				out,
				Button(s, {
					LayoutOrder = i,
					Size = UDim2.new(1 / n, -(GAP * (n - 1)) / n, 1, 0),
					TextSize = if use(props.Touch) then Theme.TextSize.Body else Theme.TextSize.Small,
					Variant = "danger",
					Text = Text.T(s, e.labelKey),
					Disabled = not e.enabled,
					OnClick = function()
						run(e.id)
					end,
				})
			)
		end
		return out
	end)

	local shown = scope:Computed(function(use): boolean
		return use(props.Target) ~= nil
	end)

	local function sized(key: string): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, (use(heights) :: any)[key])
		end)
	end
	local function visible(key: string): Fusion.Computed<boolean>
		return scope:Computed(function(use): boolean
			return (use(heights) :: any)[key] > 0
		end)
	end

	return scope:New("Frame")({
		Name = "PlayerMenu",
		AnchorPoint = scope:Computed(function(use): Vector2
			return if use(props.Touch) then Vector2.new(0.5, 1) else Vector2.zero
		end),
		Position = scope:Computed(function(use): UDim2
			if use(props.Touch) then
				return UDim2.new(0.5, 0, 1, -12)
			end
			local at = use(props.At)
			local size = viewport()
			local x = math.clamp(at.X, 8, math.max(8, size.X - PC_WIDTH - 8))
			local y = math.clamp(at.Y, 8, math.max(8, size.Y - menuHeight(use, size.Y) - 8))
			return UDim2.fromOffset(x, y)
		end),
		Size = scope:Computed(function(use): UDim2
			use(props.Target)
			return UDim2.fromOffset(use(width), menuHeight(use, viewport().Y))
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		Visible = shown,
		-- No ZIndex here: under a Global ZIndexBehavior a raised frame drew its paper over every row and the header.
		[Children] = {
			Motion.popWhen(scope, shown), -- W28: springs open like a window
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 1.5 }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, PAD),
				PaddingBottom = UDim.new(0, PAD),
				PaddingLeft = UDim.new(0, PAD),
				PaddingRight = UDim.new(0, PAD),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			scope:New("Frame")({
				Name = "Header",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, HEADER),
				BackgroundTransparency = 1,
				[Children] = {
					PortraitFrame(scope, {
						Name = "Portrait",
						Position = UDim2.fromOffset(REACH, REACH),
						Size = TILE,
						FrameId = scope:Computed(function(use): string?
							local h = use(head)
							return if h then h.frame else nil
						end),
						ClassColor = scope:Computed(function(use): Color3
							local h = use(head)
							local class = if h and type(h.class) == "string" then Classes.get(h.class) else nil
							return if class then Theme.readable(class.color, "iron") else Theme.Iron.Heading
						end),
						Content = scope:New("ImageLabel")({
							Name = "Avatar",
							Size = UDim2.fromScale(1, 1),
							BackgroundTransparency = 1,
							Image = scope:Computed(function(use): string
								local h = use(head)
								if not h or h.userId <= 0 then
									return ""
								end
								return `rbxthumb://type=AvatarHeadShot&id={h.userId}&w=150&h=150`
							end),
							ScaleType = Enum.ScaleType.Crop,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
							},
						}),
					}),
					PvpDot(scope, {
						State = scope:Computed(function(use): string
							local h = use(head)
							return if h then h.pvp else "off"
						end),
						Position = UDim2.fromOffset(TEXT_X, HEADER / 2 - 19),
						Size = 14,
						Tooltip = false,
					}) :: Instance,
					scope:New("TextLabel")({
						Name = "Name",
						Position = UDim2.fromOffset(TEXT_X + 22, HEADER / 2 - 25),
						Size = UDim2.new(1, -(TEXT_X + 22), 0, 26),
						BackgroundTransparency = 1,
						RichText = true,
						Text = scope:Computed(function(use): string
							local h = use(head)
							if not h then
								return ""
							end
							local name = escape(h.name)
							if h.tag then
								return `<font color="#{Theme.Paper.Heading:ToHex()}">[{escape(h.tag)}]</font> {name}`
							end
							return name
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						Name = "Level",
						Position = UDim2.fromOffset(TEXT_X, HEADER / 2 + 1),
						Size = UDim2.new(1, -TEXT_X, 0, 22),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local h = use(head)
							if not h then
								return ""
							end
							local parts = {}
							if type(h.level) == "number" then
								table.insert(parts, Text.get(use, "hud.level", { level = h.level }))
							end
							local class = if type(h.class) == "string" then Classes.get(h.class) else nil
							if class then
								table.insert(parts, Text.get(use, class.nameKey))
							end
							return table.concat(parts, " · ")
						end),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				} :: any,
			}),
			-- the banner of an ignored player: "You ignore this player" and Stop
			scope:New("Frame")({
				Name = "Ignoring",
				LayoutOrder = 1,
				Size = sized("banner"),
				Visible = visible("banner"),
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Paper.Warning, Thickness = 1.5 }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 4),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
					scope:New("TextLabel")({
						Size = UDim2.new(1, -96, 1, 0),
						BackgroundTransparency = 1,
						TextWrapped = true,
						Text = Text.T(scope, "social.ignoring.banner"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Warning,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					Button(scope, {
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0, 90, 1, 0),
						TextSize = Theme.TextSize.Small,
						Variant = "secondary",
						Text = Text.T(scope, "social.ignoring.stop"),
						OnClick = function()
							run("ignore")
						end,
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Icons",
				LayoutOrder = 2,
				Size = sized("icons"),
				Visible = visible("icons"),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, GAP),
					}),
					icons :: any,
				},
			}),
			reasonLine(
				scope,
				3,
				scope:Computed(function(use): string?
					return zoneReason(use(layout).icons)
				end),
				scope:Computed(function(use): number
					return use(heights).iconReason
				end)
			),
			scope:New("TextButton")({
				Name = "More",
				LayoutOrder = 4,
				Size = sized("fold"),
				Visible = visible("fold"),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{Text.get(use, "social.menu.more")} {if use(folded) then "▶" else "▼"}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				[OnEvent("Activated")] = function()
					local open = Fusion.peek(folded)
					moreOpen = open
					folded:set(not open)
				end,
			}),
			scope:New("ScrollingFrame")({
				Name = "Entries",
				LayoutOrder = 5,
				Size = scope:Computed(function(use): UDim2
					use(props.Target)
					return UDim2.new(1, 0, 0, math.min(use(heights).list, listCap(viewport().Y)))
				end),
				Visible = visible("list"),
				CanvasSize = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(heights).list)
				end),
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				BorderSizePixel = 0,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					rows :: any,
				},
			}),
			scope:New("Frame")({
				Name = "Bottom",
				LayoutOrder = 6,
				Size = sized("bottom"),
				Visible = visible("bottom"),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("Frame")({
						Name = "Line",
						Size = UDim2.new(1, 0, 0, 1),
						BackgroundColor3 = Theme.Paper.Border,
						BorderSizePixel = 0,
					}),
					scope:New("Frame")({
						Name = "Buttons",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, 0, 0, use(rowHeight))
						end),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, GAP),
							}),
							bottom :: any,
						},
					}),
				},
			}),
			reasonLine(
				scope,
				7,
				scope:Computed(function(use): string?
					return zoneReason(use(layout).bottom)
				end),
				scope:Computed(function(use): number
					return use(heights).bottomReason
				end)
			),
		},
	})
end

return PlayerMenu
