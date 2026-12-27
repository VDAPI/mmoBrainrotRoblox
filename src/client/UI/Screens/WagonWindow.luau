--!strict
-- The travel window at an outpost's wagon (audit R01 teleporty P1 + P4, owner 2026-12-17; mock-up
-- zespol/audyt/R01/teleporty/makieta_1.png), opened by the NPC service "wagon" (the city's stablemaster, the outposts'
-- wagoners). Two tabs in one window:
--   Wóz       the route strip (the open world's regions, every outpost as a dot, "tu jesteś", a dashed line to the
--             choice; PC: a column at the left, phone: a strip on top) and the outposts grouped by region (a header
--             with the region's levels). A row is the name alone (UI-ZASADY §4, as Components/FoldRow): "tu jesteś",
--             a road not cleared greyed with "Oczyść szlak", a landing above the level greyed with "od poz. X", ★ on
--             the row recommended for the level. The row chosen at first is the ★ one, else the first ride that can be
--             taken (Logic/WagonList.build). A click chooses the row and folds out the surroundings (the levels of
--             the monster areas round it, the nearest one) or why it is closed. The footer: "Jazda ok. 3 s" and the
--             primary "Jedź" with the fare (gold only); the server checks everything again (WagonRide).
--   Kamienie  the character's travel stones: a row per stone (its rest at the right), folded out "Użyj", which uses
--             it as from the backpack (ItemController.Use: the Stone of Travel opens its picker).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Chevron = require(script.Parent.Parent.Components.Chevron)
local Device = require(script.Parent.Parent.Device)
local FoldRow = require(script.Parent.Parent.Components.FoldRow)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ItemText = require(script.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Outposts = require(ReplicatedStorage.Shared.Data.Outposts)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local TeleportStone = require(ReplicatedStorage.Shared.Logic.TeleportStone)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Wagon = require(ReplicatedStorage.Shared.Logic.Wagon)
local WagonList = require(ReplicatedStorage.Shared.Logic.WagonList)
local Window = require(script.Parent.Parent.Components.Window)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	Ride: (outpostId: string) -> (), -- WagonRide through UI/NetCall
	UseStone: (index: number) -> (), -- a travel stone from the backpack (ItemController.Use)
}

local GAP = Theme.Padding.Small
local MAP_W = 300 -- PC: the route column
local NOTE_W = 150 -- a row's short reason at its right
local ARROW_ROOM = 34
local DOT = 12
local DOT_HERE = 16
local DASHES = 18
local HEADER_H = 32
local BUTTON_W = 220

-- The colour of a region's stripe: its levels' band against the character's (the city: the safe green).
local function stripeOf(min: number?, max: number?, level: number): Color3
	if not min or not max then
		return Theme.Paper.Success
	end
	return Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf({ lv = { min, max } } :: any, level)])
end

-- A list row of a name (Components/FoldRow's look with a wider short reason at the right): the head chooses and folds,
-- the body is built while it is open.
type RowProps = {
	Name: string,
	Order: number,
	Title: string,
	Note: string?,
	NoteColor: Color3?,
	Locked: boolean?, -- a lock before the note
	Star: boolean?, -- recommended: a star instead of the note
	Grey: boolean,
	Stripe: Color3?,
	Selected: Fusion.UsedAs<boolean>,
	Open: Fusion.UsedAs<boolean>,
	Height: number,
	OnClick: () -> (),
	Build: (Scope) -> { Instance },
}

local STAR = 22 -- the recommended row's star

local function row(scope: Scope, props: RowProps): Instance
	local hover = scope:Value(false)
	local note = props.Note
	local reserve = ARROW_ROOM + (if note and note ~= "" then NOTE_W elseif props.Star then STAR + 6 else 0)
	return scope:New("Frame")({
		Name = props.Name,
		LayoutOrder = props.Order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(props.Selected) or use(hover) then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		BackgroundTransparency = if props.Grey then 0.45 else 0,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(props.Selected) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = scope:Computed(function(use): Color3
					if use(props.Selected) then
						return Theme.Brass.Frame
					end
					return if use(hover) then Theme.Accent.Top else Theme.Paper.Rule
				end),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:New("TextButton")({
				Name = "Head",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, props.Height),
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				Text = "",
				[OnEvent("MouseEnter")] = function()
					hover:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hover:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					props.OnClick()
				end,
				[Children] = {
					if props.Stripe
						then scope:New("Frame")({
							Name = "Band",
							Position = UDim2.fromOffset(6, 8),
							Size = UDim2.new(0, 6, 1, -16),
							BackgroundColor3 = props.Stripe,
							BackgroundTransparency = if props.Grey then 0.6 else 0,
							BorderSizePixel = 0,
						})
						else nil :: any,
					scope:New("TextLabel")({
						Name = "Title",
						Position = UDim2.fromOffset(FoldRow.INDENT, 0),
						Size = UDim2.new(1, -(FoldRow.INDENT + reserve), 1, 0),
						BackgroundTransparency = 1,
						Text = props.Title,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = if props.Grey then Theme.Paper.TextMuted else Theme.Paper.Text,
					}),
					if note and note ~= ""
						then LeadIcon(
							scope,
							scope:New("TextLabel")({
								Name = "Note",
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.new(1, -ARROW_ROOM, 0, 0),
								Size = UDim2.new(0, NOTE_W, 1, 0),
								BackgroundTransparency = 1,
								Text = note,
								TextXAlignment = Enum.TextXAlignment.Right,
								TextTruncate = Enum.TextTruncate.AtEnd,
								FontFace = Theme.Fonts.Body,
								TextSize = Theme.TextSize.Small,
								TextColor3 = props.NoteColor or Theme.Paper.TextMuted,
							}),
							{
								Key = UiArt.hud("lock"),
								Glyph = "×",
								Color = Theme.Paper.TextMuted,
								Side = 14,
								Show = props.Locked == true,
							}
						)
						else nil :: any,
					if props.Star
						then ArtIcon(scope, {
							Name = "Star",
							Key = UiArt.hudIcon("star"),
							Glyph = "★",
							GlyphColor = Theme.Paper.Heading,
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(1, -ARROW_ROOM, 0.5, 0),
							Size = UDim2.fromOffset(STAR, STAR),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
						})
						else nil :: any,
					Chevron(scope, {
						Name = "Arrow",
						Open = props.Open,
						Size = 18,
						Color = scope:Computed(function(use): Color3
							return if use(hover) then Theme.Accent.Top else Theme.Paper.TextMuted
						end),
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -10, 0.5, 0),
					}),
				},
			}),
			scope:Computed(function(use, s: Scope): Instance?
				if not use(props.Open) then
					return nil
				end
				return s:New("Frame")({
					Name = "Body",
					LayoutOrder = 2,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, FoldRow.INDENT),
							PaddingRight = UDim.new(0, 12),
							PaddingBottom = UDim.new(0, FoldRow.BOTTOM),
						}),
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, FoldRow.GAP),
						}),
						props.Build(s) :: any,
					},
				})
			end) :: any,
		},
	})
end

-- A region's header: its name at the left, its levels at the right, a rule under them.
local function regionHeader(scope: Scope, order: number, name: string, levels: string): Instance
	return scope:New("Frame")({
		Name = "Region",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, HEADER_H),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Name = "Name",
				Size = UDim2.new(1, -80, 1, -2),
				BackgroundTransparency = 1,
				Text = name,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Bottom,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
			scope:New("TextLabel")({
				Name = "Levels",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, 80, 1, -2),
				BackgroundTransparency = 1,
				Text = levels,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextYAlignment = Enum.TextYAlignment.Bottom,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
			scope:New("Frame")({
				Name = "Rule",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
			}),
		},
	})
end

local function list(scope: Scope, name: string, rows: Fusion.Child): Instance
	return scope:New("ScrollingFrame")({
		Name = name,
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			-- the chosen row's frame keeps its room at the top and the left edge (UI-ZASADY §7 "Krawędzie")
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingRight = UDim.new(0, 10),
				PaddingBottom = UDim.new(0, GAP),
			}),
			rows :: any,
		},
	})
end

-- The route strip: the regions as faint shapes, the outposts as dots, "tu jesteś" and a dashed line to the choice.
local function routeMap(
	scope: Scope,
	view: WagonList.View,
	here: Fusion.UsedAs<string?>,
	chosen: Fusion.UsedAs<string?>,
	quests: Fusion.UsedAs<any>
): Instance
	local shapes: { Instance } = {}
	for _, m in view.maps do
		local map = Maps.get(m.id)
		local zone = if map and map.zone == "red"
			then Theme.Zone.Red
			elseif map and map.zone == "yellow" then Theme.Zone.Yellow
			else Theme.Zone.Green
		table.insert(
			shapes,
			scope:New("Frame")({
				Name = m.id,
				Position = UDim2.fromScale(m.u0, m.v0),
				Size = UDim2.fromScale(m.u1 - m.u0, m.v1 - m.v0),
				BackgroundColor3 = zone,
				BackgroundTransparency = 0.82,
				BorderSizePixel = 0,
				ZIndex = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({ Color = zone, Transparency = 0.55, Thickness = Theme.Stroke.Thin }),
				},
			})
		)
	end
	local dashes = scope:Computed(function(use, s: Scope): { Instance }
		local from = view.points[use(here) or ""]
		local to = view.points[use(chosen) or ""]
		local out: { Instance } = {}
		if not from or not to or use(here) == use(chosen) then
			return out
		end
		local du, dv = to.u - from.u, to.v - from.v
		local angle = math.deg(math.atan2(dv, du * view.aspect))
		for i = 1, DASHES do
			local t = (i - 0.5) / DASHES
			table.insert(
				out,
				s:New("Frame")({
					Name = "Dash",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(from.u + du * t, from.v + dv * t),
					Size = UDim2.fromOffset(7, 3),
					Rotation = angle,
					BackgroundColor3 = Theme.Accent.Top,
					BorderSizePixel = 0,
					ZIndex = 2,
				})
			)
		end
		return out
	end)
	local dots = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local h, c, q = use(here), use(chosen), use(quests)
		for _, outpost in Outposts.list do
			local p = view.points[outpost.id]
			if not p then
				continue
			end
			local isHere = outpost.id == h
			local open = Wagon.unlocked(outpost, q)
			local size = if isHere or outpost.id == c then DOT_HERE else DOT
			local color = if isHere
				then Theme.Accent.Top
				elseif outpost.id == c then Theme.Brass.Bright
				elseif open then Theme.Paper.Text
				else Theme.Paper.TextMuted
			table.insert(
				out,
				s:New("Frame")({
					Name = outpost.id,
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(p.u, p.v),
					Size = UDim2.fromOffset(size, size),
					BackgroundColor3 = color,
					BackgroundTransparency = if open or isHere then 0 else 0.4,
					ZIndex = if isHere then 4 else 3,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						s:New("UIStroke")({
							Color = if isHere then Theme.Paper.Text else Theme.Paper.Sunken,
							Thickness = Theme.Stroke.Normal,
						}),
					},
				})
			)
		end
		return out
	end)
	return scope:New("Frame")({
		Name = "Route",
		BackgroundColor3 = Theme.Paper.Sunken,
		Size = UDim2.fromScale(1, 1),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = Theme.Stroke.Thin }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, GAP),
				PaddingBottom = UDim.new(0, GAP + Theme.TextSize.Small),
				PaddingLeft = UDim.new(0, GAP),
				PaddingRight = UDim.new(0, GAP),
			}),
			-- the legend under the map (on the map the name covered borders and dots)
			scope:New("TextLabel")({
				Name = "Here",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.fromScale(0.5, 1),
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small),
				BackgroundTransparency = 1,
				RichText = true,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = scope:Computed(function(use): string
					local mine = `● {Text.get(use, "wagon.row.here")}`
					local id = use(chosen)
					local target = if id and id ~= use(here) then Outposts.byId[id] else nil
					if not target then
						return mine
					end
					local color = Theme.hex(Theme.Brass.Bright)
					return `{mine}   <font color="{color}">● {Text.get(use, target.nameKey)}</font>`
				end),
				Visible = scope:Computed(function(use): boolean
					return use(here) ~= nil
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Accent.Top,
			}),
			scope:New("Frame")({
				Name = "Box",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIAspectRatioConstraint")({
						AspectRatio = view.aspect,
						AspectType = Enum.AspectType.FitWithinMaxSize,
					}),
					shapes :: any,
					dashes :: any,
					dots :: any,
				},
			}),
		},
	})
end

local function WagonWindow(scope: Scope, props: Props): Window.Parts
	local quests = State.Value({ "character", "quests" })
	local gold = State.Value({ "character", "gold" })
	local level = State.Value({ "character", "level" })
	local inventory = State.Value({ "character", "inventory" })

	local tab = scope:Value("wagon")
	local picked = scope:Value(nil :: string?) -- the player's choice (nil: the default)
	local openRow = scope:Value(nil :: string?) -- the folded-out row (one at a time)

	local phone = scope:Computed(function(use): boolean
		return WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact)) == "phone"
	end)

	local here = scope:Computed(function(use): string?
		local npcId = use(props.NpcId)
		local outpost = if npcId then Wagon.atNpc(npcId) else nil
		return if outpost then outpost.id else nil
	end)

	type Built = { groups: { WagonList.Group }, default: string?, byId: { [string]: WagonList.Row } }
	local built = scope:Computed(function(use): Built
		local from = use(here)
		if not from then
			return { groups = {}, default = nil, byId = {} }
		end
		local groups, default = WagonList.build(from, use(quests), use(gold) or 0, use(level) or 1)
		local byId: { [string]: WagonList.Row } = {}
		for _, group in groups do
			for _, r in group.rows do
				byId[r.id] = r
			end
		end
		return { groups = groups, default = default, byId = byId }
	end)

	local chosen = scope:Computed(function(use): string?
		local b = use(built)
		local mine = use(picked)
		if mine and b.byId[mine] then
			return mine
		end
		return b.default
	end)
	local chosenRow = scope:Computed(function(use): WagonList.Row?
		return use(built).byId[use(chosen) or ""]
	end)

	local wagonRows = scope:Computed(function(use, s: Scope): { Instance }
		local b = use(built)
		local playerLevel = use(level) or 1
		local small = use(phone)
		local out: { Instance } = {}
		local order = 0
		if #b.groups == 0 then
			return out
		end
		for _, group in b.groups do
			order += 1
			local levels = if group.min and group.max then `{group.min}–{group.max}` else ""
			table.insert(out, regionHeader(s, order, Text.get(use, group.nameKey), levels))
			local stripe = stripeOf(group.min, group.max, playerLevel)
			for _, r in group.rows do
				order += 1
				local grey = not r.here and (not r.open or r.lock ~= nil)
				local note: string? = nil
				local noteColor: Color3? = nil
				local star = false
				if r.reason == "here" then
					note, noteColor = Text.get(use, WagonList.REASON_KEYS.here), Theme.Accent.Top
				elseif r.reason == "closed" then
					note = Text.get(use, WagonList.REASON_KEYS.closed)
				elseif r.reason == "level" then
					note = Text.get(use, WagonList.REASON_KEYS.level, { level = r.lock })
				elseif r.star then
					star = true
				end
				local id = r.id
				table.insert(
					out,
					row(s, {
						Name = id,
						Order = order,
						Title = Text.get(use, r.nameKey),
						Note = note,
						NoteColor = noteColor,
						Locked = r.reason == "closed" or r.reason == "level",
						Star = star,
						Grey = grey,
						Stripe = stripe,
						Height = if small then Theme.Size.MinTouch else Theme.Size.RowHeight,
						Selected = s:Computed(function(use2): boolean
							return use2(chosen) == id
						end),
						Open = s:Computed(function(use2): boolean
							return use2(openRow) == id
						end),
						OnClick = function()
							if Fusion.peek(openRow) == id then
								openRow:set(nil)
							else
								openRow:set(id)
							end
							if not r.here and r.open and r.lock == nil then
								picked:set(id)
							end
						end,
						Build = function(bs: Scope): { Instance }
							local lines: { Instance } = {}
							local near = WagonList.nearby(id)
							if near then
								table.insert(
									lines,
									FoldRow.line(
										bs,
										1,
										Text.get(use, "wagon.levels", { min = near.min, max = near.max }),
										stripeOf(near.min, near.max, playerLevel),
										true
									)
								)
								table.insert(
									lines,
									FoldRow.line(
										bs,
										2,
										Text.get(use, "wagon.near", { name = Text.get(use, near.nearKey) })
									)
								)
							end
							local outpost = Outposts.byId[id]
							if r.reason == "closed" and outpost and outpost.quest then
								table.insert(
									lines,
									FoldRow.line(
										bs,
										3,
										Text.get(use, "wagon.quest", {
											quest = Text.get(use, `quest.{outpost.quest}.title`),
										}),
										Theme.Paper.Warning,
										true
									)
								)
							elseif r.reason == "level" then
								table.insert(
									lines,
									FoldRow.line(bs, 3, Text.get(use, "portal.areaLocked"), Theme.Paper.Danger, true)
								)
							elseif r.reason == "gold" then
								table.insert(
									lines,
									FoldRow.line(bs, 3, Text.get(use, "shop.error.gold"), Theme.Paper.Danger, true)
								)
							end
							if #lines == 0 then
								local map = Maps.get(r.map)
								table.insert(
									lines,
									FoldRow.line(bs, 1, if map then Text.get(use, map.nameKey) else "", nil, true)
								)
							end
							return lines
						end,
					})
				)
			end
		end
		return out
	end)

	-- Kamienie: the character's travel stones, by backpack order.
	local stoneRows = scope:Computed(function(use, s: Scope): { Instance }
		local bag = use(inventory)
		local small = use(phone)
		use(Text.Lang) -- the stones' names follow the language
		local found: { { index: number, item: any } } = {}
		if type(bag) == "table" then
			for key, item in bag do
				local index = tonumber(key)
				local def = if type(item) == "table" then Items.get(item.id) else nil
				local use_ = def and def.use
				if index and use_ and use_.kind == "teleport" then
					table.insert(found, { index = index, item = item })
				end
			end
		end
		table.sort(found, function(a, b)
			return a.index < b.index
		end)
		local out: { Instance } = {}
		if #found == 0 then
			table.insert(out, FoldRow.line(s, 1, Text.get(use, "wagon.stones.empty"), nil, false))
			return out
		end
		local now = Workspace:GetServerTimeNow()
		for i, entry in found do
			local item = entry.item
			local minutes = TeleportStone.minutesLeft(item, now)
			local count = tonumber(item.count) or 1
			local note = if minutes > 0
				then Text.get(use, "wagon.stones.rest", { minutes = minutes })
				elseif count > 1 then `×{count}`
				else nil
			local key = `stone:{entry.index}`
			local index = entry.index
			table.insert(
				out,
				row(s, {
					Name = key,
					Order = i,
					Title = ItemText.name(item.id),
					Note = note,
					NoteColor = if minutes > 0 then Theme.Paper.Warning else nil,
					Grey = minutes > 0,
					Height = if small then Theme.Size.MinTouch else Theme.Size.RowHeight,
					Selected = false,
					Open = s:Computed(function(use2): boolean
						return use2(openRow) == key
					end),
					OnClick = function()
						openRow:set(if Fusion.peek(openRow) == key then nil else key)
					end,
					Build = function(bs: Scope): { Instance }
						return {
							Button(bs, {
								Name = "Use",
								LayoutOrder = 1,
								Size = UDim2.fromOffset(
									160,
									if small then Theme.Size.ButtonHeight else Theme.Size.ButtonHeightSmall
								),
								Text = Text.get(use, "wagon.stones.use"),
								Disabled = minutes > 0,
								OnClick = function()
									props.UseStone(index)
								end,
							}),
						}
					end,
				})
			)
		end
		return out
	end)

	local view = WagonList.view()
	local route = routeMap(scope, view, here, chosen, quests)

	local wagonPage = scope:New("Frame")({
		Name = "WagonPage",
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(tab) == "wagon"
		end),
		[Children] = {
			scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			scope:New("Frame")({
				Name = "RouteHolder",
				BackgroundTransparency = 1,
				-- a phone has no room for a map that can be read: the list takes the page
				Visible = scope:Computed(function(use): boolean
					return not use(phone)
				end),
				Size = UDim2.new(0, MAP_W, 1, 0),
				[Children] = route,
			}),
			scope:New("Frame")({
				Name = "ListHolder",
				BackgroundTransparency = 1,
				Position = scope:Computed(function(use): UDim2
					return if use(phone) then UDim2.new() else UDim2.fromOffset(MAP_W + Theme.Padding.Medium, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					return if use(phone)
						then UDim2.fromScale(1, 1)
						else UDim2.new(1, -(MAP_W + Theme.Padding.Medium), 1, 0)
				end),
				[Children] = list(scope, "Outposts", wagonRows),
			}),
		},
	})

	local stonesPage = scope:New("Frame")({
		Name = "StonesPage",
		LayoutOrder = 3,
		Size = UDim2.fromScale(1, 0),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(tab) == "stones"
		end),
		[Children] = {
			scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			list(scope, "Stones", stoneRows),
		},
	})

	local content = scope:New("Frame")({
		Name = "Travel",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			Tabs(scope, {
				LayoutOrder = 1,
				Selected = tab,
				Tabs = {
					{ id = "wagon", label = Text.T(scope, "wagon.tab.wagon") },
					{ id = "stones", label = Text.T(scope, "wagon.tab.stones") },
				},
			}),
			wagonPage,
			stonesPage,
		},
	})

	local onWagon = scope:Computed(function(use): boolean
		return use(tab) == "wagon"
	end)

	local footer = {
		scope:New("TextLabel")({
			Name = "Duration",
			LayoutOrder = 1,
			-- only for a ride: nothing to say without a destination
			Visible = scope:Computed(function(use): boolean
				local r = use(chosenRow)
				return use(onWagon) and r ~= nil and not r.here
			end),
			Size = UDim2.fromOffset(170, Theme.Size.ButtonHeight),
			BackgroundTransparency = 1,
			Text = Text.T(scope, "wagon.duration", { seconds = Outposts.FADE_SECONDS }),
			TextXAlignment = Enum.TextXAlignment.Left,
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Text,
		}),
		Button(scope, {
			Name = "Ride",
			LayoutOrder = 2,
			Visible = onWagon,
			Size = UDim2.fromOffset(BUTTON_W, Theme.Size.ButtonHeight),
			Variant = "price",
			Text = scope:Computed(function(use): string
				local r = use(chosenRow)
				return Text.get(use, if r and not r.here then "wagon.ride" else "wagon.pick")
			end),
			Price = scope:Computed(function(use): string?
				local r = use(chosenRow)
				return if r and not r.here then Format.number(r.price) else nil
			end),
			PriceCurrency = "gold",
			PriceShort = scope:Computed(function(use): boolean
				local r = use(chosenRow)
				return r ~= nil and r.reason == "gold"
			end),
			Disabled = scope:Computed(function(use): boolean
				local r = use(chosenRow)
				return r == nil or not r.ok
			end),
			OnClick = function()
				local r = Fusion.peek(chosenRow)
				if r and r.ok then
					props.Ride(r.id)
				end
			end,
		}),
	}

	return {
		Content = content,
		Footer = footer :: any,
		Help = Text.T(scope, "wagon.info"),
	}
end

return WagonWindow
