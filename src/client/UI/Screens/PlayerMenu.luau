--!strict
-- S133: the player menu (actions on another player). Header: PvP dot, character name with the guild tag, level and
-- class. Below: the entries of Logic/Social.menuEntries in their fixed order; an entry unavailable right now stays,
-- greyed out, with one line saying why. On a PC it opens at the mouse (kept inside the screen); on a touch screen it is
-- a bottom sheet with large buttons. Lives in an unscaled ScreenGui (PartyController), so pixels are screen pixels.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
<<<<<<< HEAD
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
=======
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
local PvpDot = require(script.Parent.Parent.Components.PvpDot)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local Social = require(ReplicatedStorage.Shared.Logic.Social)
local Text = require(script.Parent.Parent.Text)
<<<<<<< HEAD
local TextMeasure = require(script.Parent.Parent.TextMeasure)
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Target: Fusion.Value<Player?>,
	At: Fusion.UsedAs<Vector2>,
	Touch: Fusion.UsedAs<boolean>,
	-- What the local player knows about the target right now (Logic/Social.MenuContext).
	Context: (use: Fusion.Use, target: Player) -> Social.MenuContext,
	OnAction: (id: string, target: Player) -> (),
}

local PC_WIDTH = 260
local SHEET_MAX_WIDTH = 520
local ROW_PC = 38
local ROW_TOUCH = Theme.Size.MinTouch + 6
<<<<<<< HEAD
-- Owner 2026-12-13 ("zeby tu pokazywało tez avatar i ramke"): the header starts with the target's portrait, their
-- Roblox head shot inside the portrait frame they wear (player attribute CosmeticFrame, CosmeticService).
local TILE = 44
local REACH = CosmeticRules.frameReach(TILE)
local HEADER = TILE + 2 * REACH
local TEXT_X = HEADER + 6 -- the name and level start right of the portrait
local LINE = Theme.TextSize.Small + 4 -- one line of a reason
local PAD = 8 -- the menu's inner padding on each side
=======
local HEADER = 50
local REASON_LINE = 2 * Theme.TextSize.Small + 4 -- a reason may wrap to two lines
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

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

<<<<<<< HEAD
-- Owner 2026-12-13 ("ramka na dole buguje sie"): the menu, its list and every row used AutomaticSize, and Roblox did
-- not grow them again for a wrapped reason line ("Gracz należy już do gildii."), so the last button hung below the
-- paper. Every height is now computed here from the content and set explicitly.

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

-- Height of the whole list (rows plus the 4 px gaps between them).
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

-- The list scrolls past 60% of the screen.
local function listCap(screenY: number): number
	return math.max(200, screenY * 0.6)
end

-- Height of the open menu: padding, header, the gap and the (capped) list.
local function menuHeight(list: number, screenY: number): number
	return 2 * PAD + HEADER + 6 + math.min(list, listCap(screenY))
end

-- Character name, guild tag, level, class and PvP state from the target's character attributes.
type Head = { name: string, tag: string?, level: number?, class: string?, pvp: string, frame: string?, userId: number }
=======
-- Height of the open PC menu: padding, header, rows and their reason lines; the list scrolls past 60% of the screen.
local function menuHeight(entries: { Social.MenuEntry }, screenY: number): number
	local list = 0
	for _, e in entries do
		list += ROW_PC + 4
		if e.reasonKey then
			list += REASON_LINE + 2
		end
	end
	return 16 + HEADER + 6 + math.min(list, math.max(200, screenY * 0.6))
end

-- Character name, guild tag, level, class and PvP state from the target's character attributes.
type Head = { name: string, tag: string?, level: number?, class: string?, pvp: string }
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

local function headOf(target: Player): Head
	local model = target.Character
	local function attr(name: string): any
		return if model then model:GetAttribute(name) else nil
	end
	local charName = attr("CharName")
	local tag = attr("GuildTag")
	local zone = attr("PvpZone")
<<<<<<< HEAD
	local frame = target:GetAttribute("CosmeticFrame")
	return {
		frame = if type(frame) == "string" and frame ~= "" then frame else nil,
		userId = target.UserId,
=======
	return {
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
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

	local entries = scope:Computed(function(use): { Social.MenuEntry }
		local target = use(props.Target)
		return if target then Social.menuEntries(props.Context(use, target)) else {}
	end)

<<<<<<< HEAD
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

	local list = scope:Computed(function(use): number
		return listHeight(use, use(entries), use(rowHeight), use(inner))
	end)

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local touch = use(props.Touch)
		local height = use(rowHeight)
		local room = use(inner)
=======
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local touch = use(props.Touch)
		local height = if touch then ROW_TOUCH else ROW_PC
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		local out = {}
		for i, e in use(entries) do
			local children: { Instance } = {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
				Button(s, {
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, height),
					TextSize = if touch then Theme.TextSize.Body else Theme.TextSize.Small,
					Variant = if e.id == "ignore" and e.labelKey == "social.menu.ignore" then "danger" else "secondary",
					Text = Text.T(s, e.labelKey),
					Disabled = not e.enabled,
					OnClick = function()
						local target = Fusion.peek(props.Target)
						props.Target:set(nil)
						if target and target.Parent == Players then
							props.OnAction(e.id, target)
						end
					end,
				}),
			}
			if e.reasonKey then
				table.insert(
					children,
					s:New("TextLabel")({
						LayoutOrder = 2,
<<<<<<< HEAD
						Size = UDim2.new(1, 0, 0, reasonHeight(use, e.reasonKey, room)),
=======
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
						BackgroundTransparency = 1,
						TextWrapped = true,
						Text = Text.T(s, e.reasonKey),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
					})
				)
			end
			table.insert(
				out,
				s:New("Frame")({
					Name = e.id,
					LayoutOrder = i,
<<<<<<< HEAD
					Size = UDim2.new(1, 0, 0, entryHeight(use, e, height, room)),
=======
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
					BackgroundTransparency = 1,
					[Children] = children,
				})
			)
		end
		return out
	end)

<<<<<<< HEAD
=======
	local width = scope:Computed(function(use): number
		use(props.Target)
		if use(props.Touch) then
			return math.min(SHEET_MAX_WIDTH, viewport().X - 32)
		end
		return PC_WIDTH
	end)

>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	local shown = scope:Computed(function(use): boolean
		return use(props.Target) ~= nil
	end)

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
<<<<<<< HEAD
			local y = math.clamp(at.Y, 8, math.max(8, size.Y - menuHeight(use(list), size.Y) - 8))
			return UDim2.fromOffset(x, y)
		end),
		Size = scope:Computed(function(use): UDim2
			use(props.Target)
			return UDim2.fromOffset(use(width), menuHeight(use(list), viewport().Y))
		end),
=======
			local y = math.clamp(at.Y, 8, math.max(8, size.Y - menuHeight(use(entries), size.Y) - 8))
			return UDim2.fromOffset(x, y)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(width), 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		BackgroundColor3 = Theme.Paper.Surface,
		Visible = shown,
		-- No ZIndex here: under a Global ZIndexBehavior a raised frame drew its paper over every row and the header.
		[Children] = {
			Motion.popWhen(scope, shown), -- W28: springs open like a window
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 1.5 }),
			scope:New("UIPadding")({
<<<<<<< HEAD
				PaddingTop = UDim.new(0, PAD),
				PaddingBottom = UDim.new(0, PAD),
				PaddingLeft = UDim.new(0, PAD),
				PaddingRight = UDim.new(0, PAD),
=======
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			scope:New("Frame")({
				Name = "Header",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, HEADER),
				BackgroundTransparency = 1,
				[Children] = {
<<<<<<< HEAD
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
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
					PvpDot(scope, {
						State = scope:Computed(function(use): string
							local h = use(head)
							return if h then h.pvp else "off"
						end),
<<<<<<< HEAD
						Position = UDim2.fromOffset(TEXT_X, HEADER / 2 - 19),
=======
						Position = UDim2.fromOffset(0, 13),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
						Size = 14,
						Tooltip = false,
					}) :: Instance,
					scope:New("TextLabel")({
						Name = "Name",
<<<<<<< HEAD
						Position = UDim2.fromOffset(TEXT_X + 22, HEADER / 2 - 25),
						Size = UDim2.new(1, -(TEXT_X + 22), 0, 26),
=======
						Position = UDim2.fromOffset(22, 0),
						Size = UDim2.new(1, -22, 0, 26),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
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
<<<<<<< HEAD
						Position = UDim2.fromOffset(TEXT_X, HEADER / 2 + 1),
						Size = UDim2.new(1, -TEXT_X, 0, 22),
=======
						Position = UDim2.fromOffset(22, 26),
						Size = UDim2.new(1, -22, 0, 22),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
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
			scope:New("ScrollingFrame")({
				Name = "Entries",
				LayoutOrder = 1,
<<<<<<< HEAD
				Size = scope:Computed(function(use): UDim2
					use(props.Target)
					return UDim2.new(1, 0, 0, math.min(use(list), listCap(viewport().Y)))
				end),
				CanvasSize = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(list))
				end),
=======
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
				ScrollBarThickness = 4,
				BorderSizePixel = 0,
				BackgroundTransparency = 1,
				[Children] = {
<<<<<<< HEAD
=======
					scope:New("UISizeConstraint")({
						MaxSize = scope:Computed(function(use): Vector2
							use(props.Target)
							return Vector2.new(math.huge, math.max(200, viewport().Y * 0.6))
						end),
					}),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					rows :: any,
				},
			}),
		},
	})
end

return PlayerMenu
