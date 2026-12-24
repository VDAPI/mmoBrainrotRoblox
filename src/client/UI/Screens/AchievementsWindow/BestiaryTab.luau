--!strict
-- The bestiary of the statistics book (S151c data, docs/DESIGN.md §20c; rebuilt for owner 2026-12-09: the map
-- headings, the monster tiles, the monster's look and statistics on the right).
-- powroty/bestiariusz 2026-12-15 (owner accepted the audit docs/zespol/powroty/audyt/ksiega, makieta.png):
-- The middle: a bar with "Known 23 / 58 · Mastered 2" and three stone filters (All / Unknown / Close to a tier,
-- Logic/Bestiary.FILTERS), then every map with creatures in the world's order (Logic/Bestiary.places) under a stone
-- heading that folds (Data/Folds best_<region>_<place>, the account's choice) with how many of them are known. A tile:
-- the family's sign (a boss its portrait) in a medallion, the whole name in up to two lines (it shrinks, never "…"),
-- a bar of the step to the next tier, four dots of the tiers and "41/50"; a master's tile has a gold edge, a full gold
-- bar and "★ master". Before the first kill: a dark "?" medallion, "???" and the levels ("Lv 10–15").
-- The details (PC and a tablet a panel on the right, a phone a sheet over the window): the model (WorldMap/Preview; it
-- stands still, a drag turns it; a dark silhouette before the first kill), the name, "map · family · Lv", the axis of
-- the four tiers (Look, Combat, Weaknesses, Master), "Slain 41 · 9 more to Weaknesses", then folding sections:
-- Combat (how it attacks, its life and attack, the Elite II ability with what to do), Weaknesses, Drops (seen ones;
-- how often from the master tier), Variants (the named Elite and Elite II), Lore (master tier); the section of the
-- highest tier reached stands open. At the bottom "Show on map" (the world map on the creature's home). Everything from
-- Logic/Bestiary over Context.st (the replicated character.ach); no rule of its own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local BestiaryData = require(ReplicatedStorage.Shared.Data.Bestiary)
local Bestiary = require(ReplicatedStorage.Shared.Logic.Bestiary)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Context = require(script.Parent.Context)
local Families = require(ReplicatedStorage.Shared.Data.Families)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemName = require(ReplicatedStorage.Shared.Logic.ItemName)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local MonsterStats = require(ReplicatedStorage.Shared.Logic.MonsterStats)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Preview = require(script.Parent.Parent.WorldMap.Preview)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Stats = require(script.Parent.Stats)
local StatsBook = require(ReplicatedStorage.Shared.Logic.StatsBook)
local Text = require(script.Parent.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local Wood = require(script.Parent.Parent.Parent.Wood)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

local BestiaryTab = {}

local B = WorldLayout.STATS_BOOK
local GAP = 6
local BACK = 44 -- a phone sheet's top row (Back)
local AXIS = 60 -- the tiers' axis in the details
local DOT = 7
local LINE = Theme.TextSize.Small + 2
-- a long name or tier label shrinks to this before it would be cut (owner: the whole name, never "…")
local NAME_MIN = 12
local LABEL_MIN = 11

-- The sign of a family on a known monster's tile (owner: the beasts and the animals apart). R02b (owner: no colour
-- emoji): the family's crest picture (hudicons crest_<family>) over a plain glyph that shows while it loads.
local FAMILY_GLYPH: { [string]: string } = {
	animal = "∵",
	humanoid = "▲",
	undead = "∩",
	beast = "◆",
	elemental = "✽",
	dragon = "Ω",
}

-- The details' sections and the tier that reveals each (0: shown from the first kill).
local SECTIONS: { { id: string, tier: number } } = {
	{ id = "combat", tier = BestiaryData.REVEAL.combat },
	{ id = "weak", tier = BestiaryData.REVEAL.weak },
	{ id = "drops", tier = 0 },
	{ id = "variants", tier = 0 },
	{ id = "lore", tier = BestiaryData.REVEAL.master },
}

local function chr(use: Fusion.Use, ctx: Context.Ctx): any
	return use(ctx.st).chr
end

local function levelsText(use: Fusion.Use, levels: { min: number, max: number }): string
	return if levels.min == levels.max
		then Text.get(use, "best.lv", { n = levels.min })
		else Text.get(use, "best.lvs", { min = levels.min, max = levels.max })
end

-- The tile's picture: "?" before the first kill, a boss's portrait, a monster's family sign.
local function picture(s: Scope, row: Bestiary.Row, size: number): Instance
	local entry = BestiaryData.get(row.id)
	if row.known and row.boss then
		local key = UiArt.boss(row.id)
		if UiArt.single(key) then
			UiArtState.ensureKey(key)
		end
		return ArtIcon(s, {
			Key = key,
			Glyph = "❖",
			GlyphColor = Theme.Brass.Bright,
			Size = UDim2.fromScale(1, 1),
			Corner = Theme.Corner.Round,
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = math.floor(size * 0.55) },
		})
	end
	local family = if row.known and entry then entry.family else nil
	return ArtIcon(s, {
		Name = "Glyph",
		Key = if family and FAMILY_GLYPH[family] then UiArt.hudIcon(`crest_{family}`) else nil,
		Glyph = if family then FAMILY_GLYPH[family] or "❖" else "?",
		GlyphColor = if row.known then Theme.Paper.Heading else Theme.Paper.TextMuted,
		ImageScale = 0.8,
		Size = UDim2.fromScale(1, 1),
		Label = { FontFace = Theme.Fonts.BodyBold, TextSize = math.floor(size * 0.55) },
	})
end

-- The four dots of the tiers (filled up to the tier reached).
local function dots(s: Scope, live: Fusion.Computed<Bestiary.Row>, tiers: number): Instance
	local list: { Instance } = {}
	for i = 1, tiers do
		table.insert(
			list,
			s:New("Frame")({
				Name = `Dot{i}`,
				LayoutOrder = i,
				Size = UDim2.fromOffset(DOT, DOT),
				BackgroundColor3 = s:Computed(function(use): Color3
					return if use(live).tier >= i then Theme.Brass.Bright else Theme.Paper.Sunken
				end),
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Paper.Rule,
					}),
				},
			})
		)
	end
	return s:New("Frame")({
		Name = "Dots",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5),
		Size = UDim2.new(0, tiers * (DOT + 4), 1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 4),
			}),
			list :: any,
		},
	})
end

-- One creature: its picture, its whole name, the step bar, the tier dots and "41/50" (unknown: "???" and the levels).
local function tile(
	s: Scope,
	ctx: Context.Ctx,
	row: Bestiary.Row,
	live: Fusion.Computed<Bestiary.Row>,
	order: number,
	phone: boolean,
	touch: boolean
): Instance
	local id = row.id
	local hovered = s:Value(false)
	local selected = s:Computed(function(use): boolean
		return use(ctx.entry) == id
	end)
	local mastered = s:Computed(function(use): boolean
		return use(live).mastered
	end)
	local pic = if phone then 40 else 48
	local nameTop = 6 + pic + 4
	local entry = BestiaryData.get(id)
	return s:New("TextButton")({
		Name = id,
		LayoutOrder = order,
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = s:Computed(function(use): Color3
			if use(selected) then
				return Theme.Paper.Selected
			end
			return if use(hovered) then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			ctx.entry:set(id)
			if touch then
				ctx.sheet:set(true)
			end
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = s:Computed(function(use): number
					return if use(selected) or use(mastered) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = s:Computed(function(use): Color3
					if use(selected) or use(mastered) then
						return Theme.Brass.Bright
					end
					return if row.boss and row.known then Theme.Brass.Line else Theme.Paper.Border
				end),
			}),
			s:New("Frame")({
				Name = "Medallion",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 6),
				Size = UDim2.fromOffset(pic, pic),
				BackgroundColor3 = Theme.Paper.Sunken,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = s:Computed(function(use): number
							return if use(mastered) then Theme.Stroke.Normal else Theme.Stroke.Thin
						end),
						Color = s:Computed(function(use): Color3
							if use(mastered) then
								return Theme.Brass.Bright
							end
							return if row.boss and row.known then Theme.Brass.Line else Theme.Paper.Rule
						end),
					}),
					picture(s, row, pic),
				},
			}),
			ArtIcon(s, {
				Name = "Star",
				Position = UDim2.new(0.5, pic / 2 - 6, 0, 2),
				Size = UDim2.fromOffset(18, 18),
				Visible = mastered,
				Key = UiArt.hudIcon("star"),
				Glyph = "★",
				GlyphColor = Theme.Brass.Bright,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			}),
			-- the whole name in up to two lines: a long one shrinks instead of "…"
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(4, nameTop),
				Size = UDim2.new(1, -8, 0, LINE * 2),
				BackgroundTransparency = 1,
				Text = if row.nameKey then Text.T(s, row.nameKey) else Text.T(s, "best.unknown"),
				FontFace = Theme.Fonts.BodyBold,
				TextScaled = true,
				TextWrapped = true,
				TextColor3 = if row.known then Theme.Paper.Text else Theme.Paper.TextMuted,
				TextYAlignment = Enum.TextYAlignment.Top,
				[Children] = {
					s:New("UITextSizeConstraint")({ MaxTextSize = Theme.TextSize.Small, MinTextSize = NAME_MIN }),
				},
			}),
			-- known: the bar of the step and the dots with "41/50"
			s:New("Frame")({
				Name = "Progress",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 8, 1, -6),
				Size = UDim2.new(1, -16, 0, 6 + 4 + LINE),
				BackgroundTransparency = 1,
				Visible = row.known,
				[Children] = {
					s:New("Frame")({
						Name = "Bar",
						Size = UDim2.new(1, 0, 0, 6),
						BackgroundColor3 = Theme.Resource.Track,
						BorderSizePixel = 0,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							s:New("Frame")({
								Name = "Fill",
								Size = s:Computed(function(use): UDim2
									return UDim2.fromScale(math.clamp(use(live).pct, 0, 1), 1)
								end),
								BackgroundColor3 = s:Computed(function(use): Color3
									return if use(mastered) then Theme.Brass.Bright else Theme.Zone.Green
								end),
								BorderSizePixel = 0,
								[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
							}),
						},
					}),
					s:New("Frame")({
						Name = "Line",
						Position = UDim2.fromOffset(0, 10),
						Size = UDim2.new(1, 0, 0, LINE),
						BackgroundTransparency = 1,
						[Children] = {
							dots(s, live, entry and #entry.tiers or 4),
							LeadIcon(
								s,
								s:New("TextLabel")({
									Name = "Count",
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.fromScale(1, 0),
									Size = UDim2.new(1, -(4 * (DOT + 4) + 2), 1, 0),
									BackgroundTransparency = 1,
									Text = s:Computed(function(use): string
										local r = use(live)
										if r.mastered then
											return Text.get(use, "best.master")
										end
										return `{Format.number(r.kills)}/{Format.number(r.goal)}`
									end),
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Small,
									TextColor3 = s:Computed(function(use): Color3
										return if use(mastered) then Theme.Brass.Bright else Theme.Paper.Label
									end),
									TextXAlignment = Enum.TextXAlignment.Right,
									TextTruncate = Enum.TextTruncate.AtEnd,
								}),
								{
									Key = UiArt.hudIcon("star"),
									Glyph = "★",
									Color = Theme.Brass.Bright,
									Show = mastered,
									Gap = 2,
								}
							),
						},
					}),
				},
			}),
			-- unknown: its levels (the silhouette's hint where to look)
			s:New("TextLabel")({
				Name = "Levels",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 4, 1, -6),
				Size = UDim2.new(1, -8, 0, LINE),
				BackgroundTransparency = 1,
				Visible = not row.known,
				Text = s:Computed(function(use): string
					return levelsText(use, row.levels)
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The shape of the middle: what forces a rebuild (the filter, the maps and which creatures are known / shown).
local function shapeOf(places: { Bestiary.Place }, filter: string): string
	local parts: { string } = { filter }
	for _, place in places do
		table.insert(parts, place.id)
		for _, row in place.rows do
			if Bestiary.passes(row, filter) then
				table.insert(parts, `{row.id}:{if row.known then 1 else 0}`)
			end
		end
	end
	return table.concat(parts, ",")
end

-- A stone filter button.
local function filterButton(s: Scope, filter: Fusion.Value<string>, id: string, order: number, touch: boolean): Instance
	local hovered = s:Value(false)
	local chosen = s:Computed(function(use): boolean
		return use(filter) == id
	end)
	return s:New("TextButton")({
		Name = `Filter_{id}`,
		LayoutOrder = order,
		Size = UDim2.new(1 / 3, -6, 0, if touch then Theme.Size.MinTouch else 40),
		AutoButtonColor = false,
		Text = Text.T(s, `best.filter.{id}`),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Stone.Text,
		TextTruncate = Enum.TextTruncate.AtEnd,
		BackgroundColor3 = s:Computed(function(use): Color3
			return Wood.stoneFace(use(chosen), use(hovered))
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			filter:set(id)
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = s:Computed(function(use): number
					return if use(chosen) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = s:Computed(function(use): Color3
					return if use(chosen) then Theme.Brass.Bright else Theme.Stone.Edge
				end),
			}),
			Wood.stoneLight(s),
			s:New("UIPadding")({ PaddingLeft = UDim.new(0, 4), PaddingRight = UDim.new(0, 4) }),
		},
	})
end

-- One number of the summary: the label over the value.
local function summaryNumber(
	s: Scope,
	order: number,
	key: string,
	value: Fusion.Computed<string>,
	gold: boolean
): Instance
	return s:New("Frame")({
		Name = key,
		LayoutOrder = order,
		Size = UDim2.new(0.5, -4, 1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("TextLabel")({
				Name = "Label",
				Size = UDim2.new(1, 0, 0, LINE),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					return TextCase.upper(Text.get(use, key))
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Value",
				Position = UDim2.fromOffset(0, LINE),
				Size = UDim2.new(1, 0, 1, -LINE),
				BackgroundTransparency = 1,
				Text = value,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = if gold then Theme.Brass.Bright else Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The bar over the maps: known / mastered and the three filters (a phone: two rows).
local function topBar(scope: Scope, ctx: Context.Ctx, filter: Fusion.Value<string>, phone: boolean, touch: boolean)
	local summary = scope:Computed(function(use): Bestiary.Summary
		return Bestiary.summary(chr(use, ctx))
	end)
	local buttons: { Instance } = {}
	for i, id in Bestiary.FILTERS do
		table.insert(buttons, filterButton(scope, filter, id, i, touch))
	end
	local numbers = scope:New("Frame")({
		Name = "Summary",
		Size = if phone then UDim2.new(1, 0, 0, 46) else UDim2.fromScale(0.38, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 8),
			}),
			summaryNumber(
				scope,
				1,
				"best.known",
				scope:Computed(function(use): string
					local sum = use(summary)
					return `{sum.known} / {sum.total}`
				end),
				false
			),
			summaryNumber(
				scope,
				2,
				"best.mastered",
				scope:Computed(function(use): string
					return tostring(use(summary).mastered)
				end),
				true
			),
		},
	})
	return scope:New("Frame")({
		Name = "Top",
		Size = UDim2.new(1, -B.scroll, 0, if phone then B.topPhone else B.top),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, B.cardPad),
				PaddingRight = UDim.new(0, B.cardPad),
				PaddingTop = UDim.new(0, 4),
				PaddingBottom = UDim.new(0, 4),
			}),
			numbers,
			scope:New("Frame")({
				Name = "Filters",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.fromScale(1, 1),
				Size = if phone then UDim2.new(1, 0, 0, Theme.Size.MinTouch) else UDim2.fromScale(0.62, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 6),
					}),
					buttons :: any,
				},
			}),
		},
	})
end

-- The middle: the summary and filters, then every map with its creatures (the page of the bestiary tab).
function BestiaryTab.list(scope: Scope, ctx: Context.Ctx, device: WorldLayout.Device): Instance
	local phone = device == "phone"
	local touch = device ~= "pc"
	local tileSize = if phone then B.tilePhone else B.tile
	local top = if phone then B.topPhone else B.top
	local filter = scope:Value("all")
	local measured = scope:Value(Vector2.zero)
	local cellWidth = Stats.cellWidth(scope, measured, tileSize.w)
	local places = scope:Computed(function(use): { Bestiary.Place }
		local branch = chr(use, ctx)
		local out: { Bestiary.Place } = {}
		for _, region in BestiaryData.REGIONS do
			for _, place in Bestiary.places(branch, region) do
				table.insert(out, place)
			end
		end
		return out
	end)
	local rowsById = scope:Computed(function(use): { [string]: Bestiary.Row }
		local out: { [string]: Bestiary.Row } = {}
		for _, place in use(places) do
			for _, row in place.rows do
				out[row.id] = row
			end
		end
		return out
	end)
	-- PC opens on the first creature known (a phone would open its sheet: it waits for a tap)
	if not touch and Fusion.peek(ctx.entry) == nil then
		for _, place in Fusion.peek(places) do
			for _, row in place.rows do
				if row.known and Fusion.peek(ctx.entry) == nil then
					ctx.entry:set(row.id)
				end
			end
		end
	end
	local shape = scope:Computed(function(use): string
		return shapeOf(use(places), use(filter))
	end)
	local content = scope:Computed(function(use, s: Scope): { Instance }
		use(shape)
		local chosen = Fusion.peek(filter)
		local out: { Instance } = {}
		local order = 0
		for pi, place in Fusion.peek(places) do
			local shown: { Bestiary.Row } = {}
			for _, row in place.rows do
				if Bestiary.passes(row, chosen) then
					table.insert(shown, row)
				end
			end
			if #shown > 0 then
				local open, setOpen = Section.state(s, `best_{place.id}`)
				order += 1
				table.insert(
					out,
					Stats.heading(s, {
						Order = order,
						Title = s:Computed(function(use2): string
							local levels = Bestiary.placeLevels(place)
							return `{Text.get(use2, place.key)}   {levelsText(use2, levels)}`
						end),
						Right = s:Computed(function(use2): string
							local p = use2(places)[pi]
							return if p then `{p.known} / {p.total}` else ""
						end),
						Open = open,
						Toggle = function()
							setOpen(not Fusion.peek(open))
						end,
					})
				)
				local tiles: { Instance } = {}
				for ri, row in shown do
					local rowId = row.id
					local live = s:Computed(function(use2): Bestiary.Row
						return use2(rowsById)[rowId] or row
					end)
					table.insert(tiles, tile(s, ctx, row, live, ri, phone, touch))
				end
				order += 1
				table.insert(out, Stats.grid(s, order, cellWidth, tileSize.h, tiles, open))
			end
		end
		if order == 0 then
			table.insert(
				out,
				s:New("TextLabel")({
					Name = "Nothing",
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, LINE * 2),
					BackgroundTransparency = 1,
					Text = Text.T(s, `best.none.{chosen}`),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextWrapped = true,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		return out
	end)
	return scope:New("Frame")({
		Name = "Bestiary",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == StatsBook.BESTIARY
		end),
		[Children] = {
			topBar(scope, ctx, filter, phone, touch),
			scope:New("ScrollingFrame")({
				Name = "Maps",
				Position = UDim2.fromOffset(0, top + B.gap),
				Size = UDim2.new(1, 0, 1, -(top + B.gap)),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Paper.Label,
				[Out("AbsoluteSize")] = measured,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, B.gap) }),
					-- the cards' and tiles' edges stay inside the scrolling frame (it clips what stands past its sides)
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Stroke.Normal),
						PaddingBottom = UDim.new(0, Theme.Stroke.Normal),
						PaddingLeft = UDim.new(0, Theme.Stroke.Normal),
						PaddingRight = UDim.new(0, B.scroll - 6),
					}),
					content :: any,
				},
			}),
		},
	})
end

-- Details ---------------------------------------------------------------------------------------------------------------

local function selection(use: Fusion.Use, ctx: Context.Ctx): Bestiary.View?
	local id = use(ctx.entry)
	if not id then
		return nil
	end
	return Bestiary.view(chr(use, ctx), id)
end

-- A text line with its arguments; `element` names an element key (translated here).
local function lineText(use: Fusion.Use, line: Bestiary.Line): string
	local args: { [string]: any } = {}
	for k, v in (line.args or {}) :: { [string]: any } do
		args[k] = if k == "element" and type(v) == "string" then Text.get(use, v) else v
	end
	return Text.get(use, line.key, args)
end

-- The axis of the tiers: a circle per tier ("✓" reached, else its kills) on a line, the tier's name under it.
local function axis(s: Scope, use: Fusion.Use, view: Bestiary.View, order: number): Instance
	local n = #view.steps
	local items: { Instance } = {}
	local circle = 28
	for i, step in view.steps do
		local x = if n > 1 then (i - 1) / (n - 1) else 0.5
		table.insert(
			items,
			s:New("Frame")({
				Name = `Step{i}`,
				AnchorPoint = Vector2.new(x, 0),
				Position = UDim2.fromScale(x, 0),
				Size = UDim2.fromScale(1 / n, 1),
				BackgroundTransparency = 1,
				ZIndex = 2,
				[Children] = {
					s:New("TextLabel")({
						Name = "Circle",
						AnchorPoint = Vector2.new(x, 0),
						Position = UDim2.fromScale(x, 0),
						Size = UDim2.fromOffset(circle, circle),
						BackgroundColor3 = if step.done then Theme.Brass.Bright else Theme.Paper.Sunken,
						Text = if step.done then "✓" else Format.number(step.goal),
						FontFace = Theme.Fonts.BodyBold,
						TextScaled = true,
						TextColor3 = if step.done then Theme.Paper.Sunken else Theme.Paper.Text,
						ZIndex = 2,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							s:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = Theme.Stroke.Thin,
								Color = if step.done then Theme.Brass.Line else Theme.Paper.Rule,
							}),
							s:New("UIPadding")({
								PaddingLeft = UDim.new(0, 4),
								PaddingRight = UDim.new(0, 4),
								PaddingTop = UDim.new(0, 5),
								PaddingBottom = UDim.new(0, 5),
							}),
						},
					}),
					s:New("TextLabel")({
						Name = "Name",
						AnchorPoint = Vector2.new(x, 1),
						Position = UDim2.fromScale(x, 1),
						Size = UDim2.new(1, 0, 0, LINE),
						BackgroundTransparency = 1,
						Text = Text.get(use, step.key),
						FontFace = Theme.Fonts.BodyBold,
						TextScaled = true,
						TextColor3 = if step.done then Theme.Paper.Text else Theme.Paper.TextMuted,
						TextXAlignment = if i == 1
							then Enum.TextXAlignment.Left
							elseif i == n then Enum.TextXAlignment.Right
							else Enum.TextXAlignment.Center,
						[Children] = {
							s:New("UITextSizeConstraint")({
								MaxTextSize = Theme.TextSize.Small,
								MinTextSize = LABEL_MIN,
							}),
						},
					}),
				},
			})
		)
	end
	-- the line through the circles (gold up to the tier reached)
	local reached = 0
	for i, step in view.steps do
		if step.done then
			reached = i
		end
	end
	local half = circle / 2
	return s:New("Frame")({
		Name = "Axis",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, AXIS),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("Frame")({
				Name = "Track",
				Position = UDim2.fromOffset(half, half - 1),
				Size = UDim2.new(1, -circle, 0, 3),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
				[Children] = {
					s:New("Frame")({
						Name = "Done",
						Size = UDim2.fromScale(if n > 1 then math.max(0, reached - 1) / (n - 1) else 0, 1),
						BackgroundColor3 = Theme.Brass.Bright,
						BorderSizePixel = 0,
					}),
				},
			}),
			items :: any,
		},
	})
end

-- The section that stands open by default: the one of the highest tier reached (drops before the combat tier).
local function defaultOpen(view: Bestiary.View): string
	local best = "drops"
	for _, sec in SECTIONS do
		if sec.tier > 0 and view.tier >= sec.tier then
			best = sec.id
		end
	end
	return best
end

-- The lines of the details (instances in layout order). `opened` keeps the sections the player folded or opened.
function BestiaryTab.lines(
	s: Scope,
	use: Fusion.Use,
	ctx: Context.Ctx,
	opened: Fusion.Value<{ [string]: boolean }>
): { Instance }
	local out: { Instance } = {}
	local function text(value: string, font: Font, size: number, color: Color3)
		table.insert(
			out,
			s:New("TextLabel")({
				LayoutOrder = #out + 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = value,
				FontFace = font,
				TextSize = size,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		)
	end
	local function body(value: string, muted: boolean?)
		text(value, Theme.Fonts.Body, Theme.TextSize.Small, if muted then Theme.Paper.TextMuted else Theme.Paper.Text)
	end
	local view = selection(use, ctx)
	local entry = if view then BestiaryData.get(view.id) else nil
	if not view or not entry then
		body(Text.get(use, "best.select"), true)
		return out
	end
	local id = view.id
	text(
		if view.nameKey then Text.get(use, view.nameKey) else Text.get(use, "best.unknown"),
		Theme.Fonts.Display,
		Theme.TextSize.Large,
		Theme.Paper.Heading
	)
	-- one line of where and what: the map, the family (or "Boss"), the levels
	local meta = { Text.get(use, view.placeKey) }
	local family = if view.family then Families.get(view.family) else nil
	if view.boss then
		table.insert(meta, Text.get(use, "best.boss"))
	elseif family then
		table.insert(meta, Text.get(use, family.nameKey))
	end
	table.insert(meta, levelsText(use, view.levels))
	text(table.concat(meta, " · "), Theme.Fonts.BodyMedium, Theme.TextSize.Small, Theme.Paper.TextMuted)
	table.insert(out, axis(s, use, view, #out + 1))
	-- "Slain 41 · 9 more to Weaknesses"
	local progress = Text.get(use, "best.killed", { n = Format.number(view.kills) })
	if view.mastered then
		progress = `{progress} · {Text.get(use, "best.master")}`
	elseif view.nextKey then
		progress = `{progress} · {Text.get(use, "best.toNext", {
			tier = Text.get(use, view.nextKey),
			n = Format.number(view.left),
		})}`
	end
	text(progress, Theme.Fonts.BodyBold, Theme.TextSize.Small, Theme.Brass.Bright)
	if view.mastered then
		LeadIcon(s, out[#out], { Key = UiArt.hudIcon("star"), Glyph = "★", Color = Theme.Brass.Bright })
	end
	if view.familyPct > 0 and family then
		body(Text.get(use, "best.bonus", {
			pct = view.familyPct,
			family = Text.get(use, family.nameKey),
			per = BestiaryData.FAMILY_PCT,
			cap = BestiaryData.FAMILY_CAP,
		}))
	end

	local open = use(opened)
	local default = defaultOpen(view)
	local function section(sec: string, right: string, build: () -> ())
		local key = `{id}:{sec}`
		local isOpen = if open[key] ~= nil then open[key] else sec == default
		table.insert(
			out,
			Stats.heading(s, {
				Order = #out + 1,
				Title = Text.get(use, `best.section.{sec}`),
				Right = right,
				Open = isOpen,
				Toggle = function()
					local now = table.clone(Fusion.peek(opened))
					now[key] = not isOpen
					opened:set(now)
				end,
			})
		)
		if isOpen then
			build()
		end
	end
	local function locked(tier: number): string
		return Text.get(use, "best.from", { n = Format.number(entry.tiers[tier]) })
	end
	local function lockedLine(tier: number)
		body(
			Text.get(use, "best.lockedLeft", {
				tier = Text.get(use, `best.tier.{tier}`),
				n = Format.number(math.max(0, entry.tiers[tier] - view.kills)),
			}),
			true
		)
	end

	-- Combat
	local combatTier = BestiaryData.REVEAL.combat
	section("combat", if view.tier >= combatTier then "" else locked(combatTier), function()
		if not view.attack then
			lockedLine(combatTier)
			return
		end
		local attack: { string } = {}
		for _, line in view.attack do
			table.insert(attack, lineText(use, line))
		end
		body(table.concat(attack, " · "))
		-- a monster's life and attack in the middle of its levels (the world map's card line)
		local def = if view.boss then nil else Monsters.get(id)
		if def then
			local mid = math.floor((view.levels.min + view.levels.max) / 2 + 0.5)
			local stats = MonsterStats.compute(def :: any, mid, "normal")
			body(Text.get(use, "worldmap.card.monsterStats", {
				level = stats.level,
				hp = Format.number(stats.maxHp),
				atk = Format.number(math.floor(stats.attack + 0.5)),
			}))
		end
		local ability = view.ability
		if ability then
			body(Text.get(use, "best.ability", {
				name = Text.get(use, ability.nameKey),
				hint = Text.get(use, ability.hintKey),
			}))
		end
	end)

	-- Weaknesses
	local weakTier = BestiaryData.REVEAL.weak
	section("weak", if view.tier >= weakTier then "" else locked(weakTier), function()
		if not view.weak then
			lockedLine(weakTier)
			return
		end
		for _, line in view.weak do
			body(`• {lineText(use, line)}`)
		end
		if view.defence then
			body(Text.get(use, "best.defence", { name = Text.get(use, `monsterDefence.{view.defence}.name`) }))
		end
	end)

	-- audit lochy-R01 (P4): a dungeon boss's named items, a tick at the ones seen (the drops list leaves them out)
	local listed: { [string]: boolean } = {}
	local bossLoot = view.loot
	if bossLoot and #bossLoot > 0 then
		local seenN = 0
		for _, drop in bossLoot do
			listed[drop.id] = true
			if drop.seen then
				seenN += 1
			end
		end
		section("bossLoot", `{seenN} / {#bossLoot}`, function()
			local lang = use(Text.Lang)
			for _, drop in bossLoot do
				body(`{if drop.seen then "✓" else "○"} {ItemName.get(lang, drop.id)}`, not drop.seen)
			end
		end)
	end

	-- Drops (from their first drop; how often from the master tier)
	if #view.drops > 0 then
		section("drops", `{view.dropsSeen} / {#view.drops}`, function()
			local lang = use(Text.Lang)
			for _, drop in view.drops do
				if listed[drop.id] then
					continue
				end
				if drop.seen then
					local name = ItemName.get(lang, drop.id)
					body(if drop.freq then `• {name} · {Text.get(use, `best.freq.{drop.freq}`)}` else `• {name}`)
				else
					body(`• {Text.get(use, "best.unknown")}`, true)
				end
			end
			if not view.mastered then
				body(Text.get(use, "best.freqLater", { n = Format.number(entry.tiers[#entry.tiers]) }), true)
			end
		end)
	end

	-- Variants (the named Elite and Elite II)
	if #view.variants > 0 then
		section("variants", `{view.variantsSeen} / {#view.variants}`, function()
			for _, variant in view.variants do
				local kind = Text.get(use, `variant.{variant.variant}`)
				if variant.nameKey then
					body(`• {Text.get(use, variant.nameKey)} ({kind}) × {Format.number(variant.kills)}`)
				else
					body(`• {Text.get(use, "best.unknown")} ({kind})`, true)
				end
			end
		end)
	end

	-- Lore (master tier), shown when the text exists
	local masterTier = BestiaryData.REVEAL.master
	local lore = Text.get(use, entry.loreKey)
	if lore ~= entry.loreKey and lore ~= "" then
		section("lore", if view.tier >= masterTier then "" else locked(masterTier), function()
			if view.loreKey then
				text(lore, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.Text)
			else
				lockedLine(masterTier)
			end
		end)
	end
	return out
end

-- The preview of the selection: the model (a dark silhouette before the first kill), turned by a drag.
local function preview(scope: Scope, ctx: Context.Ctx, height: number): Instance
	local api = Preview.new(scope, ctx.props.BuildLook)
	local spec = scope:Computed(function(use): Preview.Spec?
		local id = use(ctx.entry)
		local entry = if id then BestiaryData.get(id) else nil
		if not entry then
			return nil
		end
		local known = Bestiary.kills(chr(use, ctx), entry.id) > 0
		return {
			kind = if entry.boss then "boss" else "monster",
			id = entry.id,
			variant = "normal",
			glyph = "?",
			color = Theme.Paper.TextMuted,
			silhouette = not known,
		}
	end)
	scope:Observer(spec):onBind(function()
		api.show(Fusion.peek(spec))
	end)
	return scope:New("Frame")({
		Name = "PreviewHolder",
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = Theme.Paper.Sunken,
		Visible = scope:Computed(function(use): boolean
			return use(spec) ~= nil
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Rule,
			}),
			api.frame,
			scope:New("TextLabel")({
				Name = "Hint",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -6, 1, -2),
				Size = UDim2.new(1, -12, 0, LINE),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "best.drag"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 3,
			}),
		},
	})
end

local function scroller(scope: Scope, ctx: Context.Ctx, top: number, bottom: Fusion.Computed<number>): Instance
	local opened = scope:Value({} :: { [string]: boolean })
	local lines = scope:Computed(function(use, s: Scope): { Instance }
		return BestiaryTab.lines(s, use, ctx, opened)
	end)
	return scope:New("ScrollingFrame")({
		Name = "Lines",
		Position = UDim2.fromOffset(0, top),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 1, -(top + use(bottom)))
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Label,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingBottom = UDim.new(0, Theme.Stroke.Room),
			}),
			lines :: any,
		},
	})
end

-- "Show on map" at the bottom of the details (the world map on the creature's home); its height, 0 without one.
local function mapButton(
	scope: Scope,
	ctx: Context.Ctx,
	position: UDim2,
	size: UDim2,
	anchor: Vector2
): (Instance, Fusion.Computed<number>)
	local show = ctx.props.ShowOnMap
	local where = scope:Computed(function(use): Bestiary.Where?
		local id = use(ctx.entry)
		return if id and show then Bestiary.where(id) else nil
	end)
	local height = scope:Computed(function(use): number
		return if use(where) then Theme.Size.MinTouch + GAP else 0
	end)
	local button = Button(scope, {
		Size = UDim2.fromScale(1, 1),
		Variant = "primary",
		Text = Text.T(scope, "best.showOnMap"),
		OnClick = function()
			local target = Fusion.peek(where)
			if target and show then
				show(target)
			end
		end,
	})
	local holder = scope:New("Frame")({
		Name = "MapButton",
		AnchorPoint = anchor,
		Position = position,
		Size = size,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(where) ~= nil
		end),
		[Children] = { button },
	})
	return holder, height
end

-- PC and a tablet: the panel at the right edge (shown while the bestiary tab is open).
function BestiaryTab.panel(scope: Scope, ctx: Context.Ctx, width: number): Instance
	local holder = preview(scope, ctx, B.preview)
	local button, bottom =
		mapButton(scope, ctx, UDim2.fromScale(0, 1), UDim2.new(1, 0, 0, Theme.Size.MinTouch), Vector2.new(0, 1))
	return scope:New("Frame")({
		Name = "BestiaryDetails",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.new(0, width, 1, 0),
		BackgroundColor3 = Theme.Paper.Raised,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == StatsBook.BESTIARY
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Padding.Medium),
				PaddingBottom = UDim.new(0, Theme.Padding.Medium),
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			holder,
			scroller(scope, ctx, B.preview + GAP, bottom),
			button,
		},
	})
end

-- A phone: the sheet over the window (Back and "Show on map" in one row, a smaller preview, the lines: ~170 px of
-- details on the smallest phone).
function BestiaryTab.sheet(scope: Scope, ctx: Context.Ctx): Instance
	local holder = preview(scope, ctx, B.previewPhone) :: Frame
	holder.Position = UDim2.fromOffset(0, BACK + GAP)
	local backWidth = BACK + 72
	local button =
		mapButton(scope, ctx, UDim2.fromScale(1, 0), UDim2.new(1, -(backWidth + GAP), 0, BACK), Vector2.new(1, 0))
	local bottom = scope:Computed(function(): number
		return 0
	end)
	return scope:New("TextButton")({
		Name = "BestiarySheet",
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Paper.Surface,
		Text = "",
		ZIndex = 10,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == StatsBook.BESTIARY and use(ctx.sheet) and use(ctx.entry) ~= nil
		end),
		[OnEvent("Activated")] = function() end,
		[Children] = {
			Button(scope, {
				Size = UDim2.fromOffset(backWidth, BACK),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return `← {Text.get(use, "ach.back")}`
				end),
				OnClick = function()
					ctx.sheet:set(false)
				end,
			}),
			holder,
			scroller(scope, ctx, BACK + GAP + B.previewPhone + GAP, bottom),
			button,
		},
	})
end

return BestiaryTab
