--!strict
-- S133: the player menu (actions on another player). Header: PvP dot, character name with the guild tag, level and
-- class. Below: the entries of Logic/Social.menuEntries in their fixed order; an entry unavailable right now stays,
-- greyed out, with one line saying why. On a PC it opens at the mouse (kept inside the screen); on a touch screen it is
-- a bottom sheet with large buttons. Lives in an unscaled ScreenGui (PartyController), so pixels are screen pixels.
-- HUD R02 modal (P3, art/zespol/hud/modal "menu gracza w trzech piętrach"): the header; then the four quick actions as
-- tiles with icons (Szepnij, Grupa, Handel, Pojedynek; Logic/Social.menuEntries keeps deciding which exist and why
-- one is greyed, a greyed tile's reason in one line under the tiles); the rest as rows of 40 (touch 50) with a cream
-- icon and a greyed row's reason in the same row; "Ignoruj" and "Zgłoś" apart at the bottom under a rule, red. Labels
-- at most 18 characters (hud.modal.quick.*, hud.modal.menu.followStop). Icons from the hudicons atlas once uploaded
-- (UiArt.hudIcon), a glyph until then.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local PvpDot = require(script.Parent.Parent.Components.PvpDot)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local Social = require(ReplicatedStorage.Shared.Logic.Social)
local Text = require(script.Parent.Parent.Text)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Wood = require(script.Parent.Parent.Wood)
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

local PC_WIDTH = 300
local SHEET_MAX_WIDTH = 520
local ROW_PC = 40 -- HUD R02: 40 on PC (was 38, under the PC minimum)
local ROW_TOUCH = Theme.Size.MinTouch + 6
-- Owner 2026-12-13 ("zeby tu pokazywało tez avatar i ramke"): the header starts with the target's portrait, their
-- Roblox head shot inside the portrait frame they wear (player attribute CosmeticFrame, CosmeticService).
local TILE = 44
local REACH = CosmeticRules.frameReach(TILE)
local HEADER = TILE + 2 * REACH
local TEXT_X = HEADER + 6 -- the name and level start right of the portrait
local LINE = Theme.TextSize.Small + 4 -- one line of a reason
local PAD = 8 -- the menu's inner padding on each side
local GAP = 6 -- between the menu's floors
local QUICK_H = 62 -- a quick tile (its icon over its label)
local ICON = 20 -- a row's icon
local RULE = 9 -- the rule over "Ignoruj" / "Zgłoś" with its room

-- HUD R02: the quick tiles (Social.menuEntries order), the bottom pair, and every entry's icon (hudicons name, glyph until then).
local QUICK_LABEL: { [string]: string } = {
	whisper = "hud.modal.quick.whisper",
	party = "hud.modal.quick.party",
	trade = "hud.modal.quick.trade",
	duel = "hud.modal.quick.duel",
}
local BOTTOM: { [string]: boolean } = { ignore = true, report = true }
local ICONS: { [string]: { icon: string, glyph: string } } = {
	whisper = { icon = "chat", glyph = "≡" },
	party = { icon = "party", glyph = "◉" },
	trade = { icon = "inventory", glyph = "⇄" },
	duel = { icon = "pvp", glyph = "▲" },
	mail = { icon = "mail", glyph = "□" },
	arena = { icon = "arena", glyph = "◎" },
	guild = { icon = "guild", glyph = "❖" },
	profile = { icon = "character", glyph = "●" },
	friend = { icon = "friends", glyph = "♥" },
	follow = { icon = "map", glyph = "→" },
	ignore = { icon = "st_locked", glyph = "×" },
	report = { icon = "st_info", glyph = "※" },
}
-- Labels over 18 characters get a shorter one here (UI-ZASADY: a button's label at most 18).
local SHORT: { [string]: string } = { ["social.menu.followStop"] = "hud.modal.menu.followStop" }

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

type Floors = { quick: { Social.MenuEntry }, list: { Social.MenuEntry }, bottom: { Social.MenuEntry } }

-- The entries split into the three floors, each in Social.menuEntries' order.
local function floorsOf(entries: { Social.MenuEntry }): Floors
	local out: Floors = { quick = {}, list = {}, bottom = {} }
	for _, e in entries do
		if QUICK_LABEL[e.id] then
			table.insert(out.quick, e)
		elseif BOTTOM[e.id] then
			table.insert(out.bottom, e)
		else
			table.insert(out.list, e)
		end
	end
	return out
end

local function labelOf(e: Social.MenuEntry): string
	return SHORT[e.labelKey] or e.labelKey
end

-- The quick tiles' reason line: the first greyed tile's label and reason ("Pojedynek: nie tutaj").
local function quickReason(use: Fusion.Use, quick: { Social.MenuEntry }): string?
	for _, e in quick do
		if e.reasonKey then
			return `{Text.get(use, QUICK_LABEL[e.id])}: {Text.get(use, e.reasonKey)}`
		end
	end
	return nil
end

-- Height of a reason line: one line, or two when the measured text is wider than its room.
local function reasonLines(use: Fusion.Use, text: string, width: number, size: number): number
	return if TextMeasure.width(use, text, Theme.Fonts.Body, size) > width then 2 else 1
end

-- The heights of the floors: the tiles (with their reason line), the list, the bottom pair (with its rule).
local function floorHeights(use: Fusion.Use, floors: Floors, row: number, width: number): (number, number, number)
	local quick = 0
	if #floors.quick > 0 then
		quick = QUICK_H
		local reason = quickReason(use, floors.quick)
		if reason then
			quick += 2 + reasonLines(use, reason, width, Theme.TextSize.Small) * LINE
		end
	end
	local list = 0
	for i in floors.list do
		list += row + (if i > 1 then 4 else 0)
	end
	local bottom = if #floors.bottom > 0 then RULE + row else 0
	return quick, list, bottom
end

-- The list scrolls past 45% of the screen (the tiles and the bottom pair stay).
local function listCap(screenY: number): number
	return math.max(120, screenY * 0.45)
end

-- Height of the open menu: padding, header and the floors with the gaps between them.
local function menuHeight(quick: number, list: number, bottom: number, screenY: number): number
	local h = 2 * PAD + HEADER
	for _, part in { quick, math.min(list, listCap(screenY)), bottom } do
		if part > 0 then
			h += GAP + part
		end
	end
	return h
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
			0
		),
	}
end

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

	local head = scope:Computed(function(use): Head?
		use(tick)
		local target = use(props.Target)
		return if target then headOf(target) else nil
	end)

	local floors = scope:Computed(function(use): Floors
		local target = use(props.Target)
		return floorsOf(if target then Social.menuEntries(props.Context(use, target)) else {})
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

	-- The width inside the menu (the padding and the scroll bar off).
	local inner = scope:Computed(function(use): number
		return use(width) - 2 * PAD - 4
	end)

	local heights = scope:Computed(function(use): { quick: number, list: number, bottom: number }
		local quick, list, bottom = floorHeights(use, use(floors), use(rowHeight), use(inner))
		return { quick = quick, list = list, bottom = bottom }
	end)

	local function run(e: Social.MenuEntry)
		local target = Fusion.peek(props.Target)
		props.Target:set(nil)
		if target and target.Parent == Players then
			props.OnAction(e.id, target)
		end
	end

	-- The entry's icon (cream; red for the bottom pair), greyed with its entry.
	local function icon(
		s: Scope,
		e: Social.MenuEntry,
		side: number,
		color: Color3,
		props2: { [string]: any }?
	): Instance
		local art = ICONS[e.id] or { icon = "more", glyph = "•" }
		local spec: any = {
			Name = "Icon",
			Key = UiArt.hudIcon(art.icon),
			Glyph = art.glyph,
			GlyphColor = color,
			Disabled = not e.enabled,
			Size = UDim2.fromOffset(side, side),
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = side - 2 },
		}
		local extra: { [string]: any } = props2 or {}
		for key, value in extra do
			spec[key] = value
		end
		return ArtIcon(s, spec)
	end

	-- A pressable face of the menu (a tile, a row): stone-dark, a brass hairline, greyed when the entry is off.
	local function face(s: Scope, e: Social.MenuEntry, size: UDim2, order: number, danger: boolean, children: { any })
		local off = not e.enabled
		return s:New("TextButton")({
			Name = e.id,
			LayoutOrder = order,
			Size = size,
			AutoButtonColor = not off,
			Active = not off,
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = if off then 0.5 else 0,
			Text = "",
			[OnEvent("Activated")] = function()
				if not off then
					run(e)
				end
			end,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = if danger then Wood.Tokens.DangerEdge else Wood.Tokens.BrassMid,
					Thickness = 1,
					Transparency = if off then 0.7 else 0.3,
				}),
				children :: any,
			},
		})
	end

	local tiles = scope:Computed(function(use, s: Scope): { Instance }
		local list = use(floors).quick
		local touch = use(props.Touch)
		local out: { Instance } = {}
		local n = math.max(1, #list)
		for i, e in list do
			local ink = if e.enabled then Theme.Paper.Text else Theme.Paper.TextMuted
			table.insert(
				out,
				face(s, e, UDim2.new(1 / n, -GAP * (n - 1) / n, 0, QUICK_H), i, false, {
					icon(s, e, 24, Theme.Paper.Heading, {
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.new(0.5, 0, 0, 8),
					}),
					s:New("TextLabel")({
						Name = "Label",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.new(0, 2, 1, -6),
						Size = UDim2.new(1, -4, 0, 20),
						BackgroundTransparency = 1,
						Text = Text.get(use, QUICK_LABEL[e.id]),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = if touch then Theme.TextSize.Small else Theme.TextSize.Caption,
						TextColor3 = ink,
					}),
				})
			)
		end
		return out
	end)

	-- One list row (or a bottom button): the icon, the label, a greyed row's reason at its right in the same row.
	local function row(s: Scope, use: Fusion.Use, e: Social.MenuEntry, order: number, size: UDim2, danger: boolean)
		local touch = use(props.Touch)
		local labelSize = if touch then Theme.TextSize.Body else Theme.TextSize.Small
		local label = Text.get(use, labelOf(e))
		local labelWidth = TextMeasure.width(use, label, Theme.Fonts.BodyBold, labelSize)
		local ink = if not e.enabled
			then Theme.Paper.TextMuted
			elseif danger then Theme.Paper.Danger
			else Theme.Paper.Text
		local children: { any } = {
			icon(s, e, ICON, if danger then Theme.Paper.Danger else Theme.Paper.Heading, {
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 8, 0.5, 0),
			}),
			s:New("TextLabel")({
				Name = "Label",
				Position = UDim2.fromOffset(8 + ICON + 8, 0),
				Size = UDim2.new(0, labelWidth, 1, 0),
				BackgroundTransparency = 1,
				Text = label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = labelSize,
				TextColor3 = ink,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		}
		if e.reasonKey then
			local left = 8 + ICON + 8 + labelWidth + 8
			table.insert(
				children,
				s:New("TextLabel")({
					Name = "Reason",
					Position = UDim2.fromOffset(left, 0),
					Size = UDim2.new(1, -(left + 8), 1, 0),
					BackgroundTransparency = 1,
					TextWrapped = true,
					Text = Text.get(use, e.reasonKey),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Tiny,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Right,
				})
			)
		end
		return face(s, e, size, order, danger, children)
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local height = use(rowHeight)
		local out: { Instance } = {}
		for i, e in use(floors).list do
			table.insert(out, row(s, use, e, i, UDim2.new(1, 0, 0, height), false))
		end
		return out
	end)

	local bottom = scope:Computed(function(use, s: Scope): { Instance }
		local height = use(rowHeight)
		local list = use(floors).bottom
		local n = math.max(1, #list)
		local out: { Instance } = {}
		for i, e in list do
			-- "Przestań ignorować" undoes, it is not a danger
			local danger = e.labelKey ~= "social.menu.unignore"
			table.insert(out, row(s, use, e, i, UDim2.new(1 / n, -GAP * (n - 1) / n, 0, height), danger))
		end
		return out
	end)

	local shown = scope:Computed(function(use): boolean
		return use(props.Target) ~= nil
	end)

	local function total(use: Fusion.Use): number
		local h = use(heights)
		return menuHeight(h.quick, h.list, h.bottom, viewport().Y)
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
			local y = math.clamp(at.Y, 8, math.max(8, size.Y - total(use) - 8))
			return UDim2.fromOffset(x, y)
		end),
		Size = scope:Computed(function(use): UDim2
			use(props.Target)
			return UDim2.fromOffset(use(width), total(use))
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		Visible = shown,
		-- No ZIndex here: under a Global ZIndexBehavior a raised frame drew its paper over every row and the header.
		[Children] = {
			Motion.popWhen(scope, shown), -- W28: springs open like a window
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Wood.Tokens.BrassMid, Thickness = 1.5 }),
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
			-- floor 1: the quick tiles and the first greyed tile's reason
			scope:New("Frame")({
				Name = "Quick",
				LayoutOrder = 1,
				Visible = scope:Computed(function(use): boolean
					return use(heights).quick > 0
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(heights).quick)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("Frame")({
						Name = "Tiles",
						Size = UDim2.new(1, 0, 0, QUICK_H),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, GAP),
							}),
							tiles :: any,
						},
					}),
					scope:New("TextLabel")({
						Name = "Reason",
						Position = UDim2.fromOffset(0, QUICK_H + 2),
						Size = UDim2.new(1, 0, 1, -(QUICK_H + 2)),
						BackgroundTransparency = 1,
						TextWrapped = true,
						Text = scope:Computed(function(use): string
							return quickReason(use, use(floors).quick) or ""
						end),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextYAlignment = Enum.TextYAlignment.Top,
					}),
				},
			}),
			-- floor 2: the other entries (scrolls past 45% of the screen)
			scope:New("ScrollingFrame")({
				Name = "Entries",
				LayoutOrder = 2,
				Visible = scope:Computed(function(use): boolean
					return use(heights).list > 0
				end),
				Size = scope:Computed(function(use): UDim2
					use(props.Target)
					return UDim2.new(1, 0, 0, math.min(use(heights).list, listCap(viewport().Y)))
				end),
				CanvasSize = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(heights).list)
				end),
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Wood.Tokens.BrassMid,
				BorderSizePixel = 0,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					rows :: any,
				},
			}),
			-- floor 3: "Ignoruj" and "Zgłoś", apart under a rule
			scope:New("Frame")({
				Name = "Bottom",
				LayoutOrder = 3,
				Visible = scope:Computed(function(use): boolean
					return use(heights).bottom > 0
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(heights).bottom)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("Frame")({
						Name = "Rule",
						Position = UDim2.fromOffset(0, math.floor(RULE / 2) - 1),
						Size = UDim2.new(1, 0, 0, 1),
						BackgroundColor3 = Wood.Tokens.BrassMid,
						BackgroundTransparency = 0.5,
						BorderSizePixel = 0,
					}),
					scope:New("Frame")({
						Name = "Pair",
						Position = UDim2.fromOffset(0, RULE),
						Size = UDim2.new(1, 0, 1, -RULE),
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
		},
	})
end

return PlayerMenu
