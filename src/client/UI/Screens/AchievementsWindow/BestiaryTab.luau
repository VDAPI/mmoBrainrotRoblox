--!strict
-- The bestiary of the statistics book (S151c data, docs/DESIGN.md §20c; rebuilt for owner 2026-12-09: "jedna zakładka
-- to potwory i jest zakładka z nazwą mapy i na niej są potwory i za zabicie potwora pokazuje się w bestiariuszu i
-- pokazane ile razy został zabity, tam też będą bossy", the sketch with the map headings, the monster tiles and the
-- monster's look and statistics on the right).
-- The middle: every map with creatures in the world's order (Logic/Bestiary.places: a region's map with its monsters
-- and the world boss, its cave, its boss dungeon) under a stone heading with how many of them are known (a click folds
-- the map; remembered while the game runs), then their tiles: the family's sign (a boss its portrait, gold-edged) with
-- the name and how many were slain, "?" and "???" until the first kill. The details of the chosen one (PC and a
-- tablet a panel on the right, a phone a sheet over the window): the model from the first kill (WorldMap/Preview, the
-- map cards' builder), the name, the map, the family, "Slain: N" and what the kills reveal (Data/Bestiary.REVEAL: the
-- levels with a monster's life and attack, where and how it attacks, then the drops seen and the defence, then the
-- weaknesses; "Kill N to learn more" before). Everything from Logic/Bestiary over Context.st (the replicated
-- character.ach); no rule of its own. While the achievements are paused (Config.Achievements.paused) the bestiary has
-- no points and no bonus to show.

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
local MonsterStats = require(ReplicatedStorage.Shared.Logic.MonsterStats)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Preview = require(script.Parent.Parent.WorldMap.Preview)
local SectionLabel = require(script.Parent.Parent.Parent.Components.SectionLabel)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Stats = require(script.Parent.Stats)
local StatsBook = require(ReplicatedStorage.Shared.Logic.StatsBook)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

local BestiaryTab = {}

local B = WorldLayout.STATS_BOOK
local GAP = 6
local PREVIEW = 190
local TOP = 44

-- The sign of a family on a known monster's tile.
local FAMILY_GLYPH: { [string]: string } = {
	animal = "🐺",
	humanoid = "⚔",
	undead = "☠",
	beast = "🐺",
	elemental = "✽",
	dragon = "🐉",
}

-- The maps folded by a click (place id -> true), kept while the game runs.
local folded: { [string]: boolean } = {}

local function chr(use: Fusion.Use, ctx: Context.Ctx): any
	return use(ctx.st).chr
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
			Glyph = "👑",
			GlyphColor = Theme.Brass.Bright,
			Size = UDim2.fromScale(1, 1),
			Corner = Theme.Corner.Round,
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = math.floor(size * 0.55) },
		})
	end
	return s:New("TextLabel")({
		Name = "Glyph",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = if row.known and entry then FAMILY_GLYPH[entry.family] or "❖" else "?",
		FontFace = Theme.Fonts.BodyBold,
		TextSize = math.floor(size * 0.55),
		TextColor3 = if row.known then Theme.Paper.Heading else Theme.Paper.TextMuted,
	})
end

-- One creature: its picture, its name ("???" before the first kill) and how many were slain.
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
	local pic = if phone then 44 else 52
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
					return if use(selected) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = s:Computed(function(use): Color3
					if use(selected) then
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
						Thickness = Theme.Stroke.Thin,
						Color = if row.boss and row.known then Theme.Brass.Line else Theme.Paper.Rule,
					}),
					picture(s, row, pic),
				},
			}),
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(4, 6 + pic + 4),
				Size = UDim2.new(1, -8, 0, Theme.TextSize.Small + 2),
				BackgroundTransparency = 1,
				Text = if row.nameKey then Text.T(s, row.nameKey) else Text.T(s, "best.unknown"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = if row.known then Theme.Paper.Text else Theme.Paper.TextMuted,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Kills",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 4, 1, -5),
				Size = UDim2.new(1, -8, 0, Theme.TextSize.Small + 2),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local r = use(live)
					return if r.known then `× {Format.number(r.kills)}` else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
			}),
		},
	})
end

-- The shape of the middle: what forces a rebuild (the maps and which creatures are known).
local function shapeOf(places: { Bestiary.Place }): string
	local parts: { string } = {}
	for _, place in places do
		table.insert(parts, place.id)
		for _, row in place.rows do
			table.insert(parts, `{row.id}:{if row.known then 1 else 0}`)
		end
	end
	return table.concat(parts, ",")
end

-- The middle: every map with its creatures (the page of the bestiary tab).
function BestiaryTab.list(scope: Scope, ctx: Context.Ctx, device: WorldLayout.Device): Instance
	local phone = device == "phone"
	local touch = device ~= "pc"
	local tileSize = if phone then B.tilePhone else B.tile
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
		return shapeOf(use(places))
	end)
	local content = scope:Computed(function(use, s: Scope): { Instance }
		use(shape)
		local out: { Instance } = {}
		for pi, place in Fusion.peek(places) do
			local placeId = place.id
			local open = s:Value(folded[placeId] ~= true)
			s:Observer(open):onChange(function()
				if Fusion.peek(open) then
					folded[placeId] = nil
				else
					folded[placeId] = true
				end
			end)
			table.insert(
				out,
				Stats.heading(s, {
					Order = pi * 2 - 1,
					Title = Text.T(s, place.key),
					Right = s:Computed(function(use2): string
						local p = use2(places)[pi]
						return if p then `{p.known}/{p.total}` else ""
					end),
					Open = open,
				})
			)
			local tiles: { Instance } = {}
			for ri, row in place.rows do
				local rowId = row.id
				local live = s:Computed(function(use2): Bestiary.Row
					return use2(rowsById)[rowId] or row
				end)
				table.insert(tiles, tile(s, ctx, row, live, ri, phone, touch))
			end
			table.insert(out, Stats.grid(s, pi * 2, cellWidth, tileSize.h, tiles, open))
		end
		return out
	end)
	return scope:New("ScrollingFrame")({
		Name = "Bestiary",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Label,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == StatsBook.BESTIARY
		end),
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

-- The lines of the details (instances in layout order).
function BestiaryTab.lines(s: Scope, use: Fusion.Use, ctx: Context.Ctx): { Instance }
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
	local function section(key: string)
		table.insert(out, SectionLabel(s, { LayoutOrder = #out + 1, Text = Text.get(use, key) }))
	end
	local view = selection(use, ctx)
	local entry = if view then BestiaryData.get(view.id) else nil
	if not view or not entry then
		text(Text.get(use, "best.select"), Theme.Fonts.Body, Theme.TextSize.Body, Theme.Paper.TextMuted)
		return out
	end
	local function locked(tier: number)
		text(
			Text.get(use, "best.lockedAt", { n = entry.tiers[tier] }),
			Theme.Fonts.Body,
			Theme.TextSize.Small,
			Theme.Paper.TextMuted
		)
	end
	local region = Text.get(use, `map.{view.region}.name`)
	text(
		if view.nameKey then Text.get(use, view.nameKey) else Text.get(use, "best.unknown"),
		Theme.Fonts.Display,
		Theme.TextSize.Large,
		Theme.Paper.Heading
	)
	local meta = { Text.get(use, Bestiary.placeKey(view.id) or `map.{view.region}.name`) }
	local family = if view.family then Families.get(view.family) else nil
	if family then
		table.insert(meta, Text.get(use, family.nameKey))
	end
	if view.boss then
		table.insert(meta, Text.get(use, "best.boss"))
	end
	text(table.concat(meta, " · "), Theme.Fonts.BodyMedium, Theme.TextSize.Small, Theme.Paper.TextMuted)
	if not view.known then
		text(
			Text.get(use, "best.unknownHint", { region = region }),
			Theme.Fonts.Body,
			Theme.TextSize.Small,
			Theme.Paper.Text
		)
		return out
	end
	text(
		Text.get(use, "best.killed", { n = Format.number(view.kills) }),
		Theme.Fonts.BodyBold,
		Theme.TextSize.Large,
		Theme.Paper.Text
	)

	section("best.section.about")
	if view.levels then
		local levels = view.levels
		text(
			if levels.min == levels.max
				then Text.get(use, "best.level", { n = levels.min })
				else Text.get(use, "best.levels", { min = levels.min, max = levels.max }),
			Theme.Fonts.BodyMedium,
			Theme.TextSize.Body,
			Theme.Paper.Text
		)
		-- a monster's life and attack in the middle of its levels (the world map's card line)
		local def = if view.boss then nil else Monsters.get(view.id)
		if def then
			local mid = math.floor((levels.min + levels.max) / 2 + 0.5)
			local stats = MonsterStats.compute(def :: any, mid, "normal")
			text(
				Text.get(use, "worldmap.card.monsterStats", {
					level = stats.level,
					hp = Format.number(stats.maxHp),
					atk = Format.number(math.floor(stats.attack + 0.5)),
				}),
				Theme.Fonts.Body,
				Theme.TextSize.Small,
				Theme.Paper.Text
			)
		end
		text(
			Text.get(use, if view.cave then "best.where.cave" else "best.where.open", { region = region }),
			Theme.Fonts.Body,
			Theme.TextSize.Small,
			Theme.Paper.Text
		)
		local attack: { string } = {}
		local lines: { Bestiary.Line } = view.attack or {}
		for _, line in lines do
			table.insert(attack, lineText(use, line))
		end
		text(table.concat(attack, " · "), Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.Text)
	else
		locked(BestiaryData.REVEAL.portrait)
	end

	-- audit lochy-R01 (P4): a dungeon boss's named items, a tick at the ones seen (the drops list below leaves them out)
	local listed: { [string]: boolean } = {}
	if view.loot then
		section("best.section.bossLoot")
		for _, drop in view.loot do
			listed[drop.id] = true
			text(
				`{if drop.seen then "✓" else "○"} {ItemName.get(use(Text.Lang), drop.id)}`,
				Theme.Fonts.Body,
				Theme.TextSize.Small,
				if drop.seen then Theme.Paper.Success else Theme.Paper.Text
			)
		end
	end

	section("best.section.drops")
	if view.drops then
		for _, drop in view.drops do
			if listed[drop.id] then
				continue
			end
			text(
				if drop.seen
					then `• {ItemName.get(use(Text.Lang), drop.id)}`
					else `• {Text.get(use, "best.unknown")}`,
				Theme.Fonts.Body,
				Theme.TextSize.Small,
				if drop.seen then Theme.Paper.Text else Theme.Paper.TextMuted
			)
		end
		if view.defence then
			text(
				Text.get(use, "best.defence", { name = Text.get(use, `monsterDefence.{view.defence}.name`) }),
				Theme.Fonts.BodyMedium,
				Theme.TextSize.Small,
				Theme.Paper.Text
			)
		end
	else
		locked(BestiaryData.REVEAL.drops)
	end

	section("best.section.weak")
	if view.weak then
		for _, line in view.weak do
			text(`• {lineText(use, line)}`, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.Text)
		end
	else
		locked(BestiaryData.REVEAL.weak)
	end
	return out
end

-- The preview of the selection: the model from the first kill, "?" before.
local function preview(scope: Scope, ctx: Context.Ctx): (Instance, Fusion.Computed<boolean>)
	local api = Preview.new(scope, ctx.props.BuildLook)
	local spec = scope:Computed(function(use): Preview.Spec?
		local view = selection(use, ctx)
		if not view then
			return nil
		end
		if not view.known then
			return { kind = "glyph", id = view.id, glyph = "?", color = Theme.Paper.TextMuted }
		end
		return { kind = if view.boss then "boss" else "monster", id = view.id, variant = "normal" }
	end)
	scope:Observer(spec):onBind(function()
		api.show(Fusion.peek(spec))
	end)
	local shown = scope:Computed(function(use): boolean
		return use(spec) ~= nil
	end)
	local holder = scope:New("Frame")({
		Name = "PreviewHolder",
		Size = UDim2.new(1, 0, 0, PREVIEW),
		BackgroundColor3 = Theme.Paper.Sunken,
		Visible = shown,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Rule,
			}),
			api.frame,
		},
	})
	return holder, shown
end

local function scroller(scope: Scope, ctx: Context.Ctx, offset: Fusion.Computed<number>): Instance
	local lines = scope:Computed(function(use, s: Scope): { Instance }
		return BestiaryTab.lines(s, use, ctx)
	end)
	return scope:New("ScrollingFrame")({
		Name = "Lines",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(offset))
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 1, -use(offset))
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
			}),
			lines :: any,
		},
	})
end

-- PC and a tablet: the panel at the right edge (shown while the bestiary tab is open).
function BestiaryTab.panel(scope: Scope, ctx: Context.Ctx, width: number): Instance
	local holder, shown = preview(scope, ctx)
	local offset = scope:Computed(function(use): number
		return if use(shown) then PREVIEW + GAP * 2 else 0
	end)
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
			scroller(scope, ctx, offset),
		},
	})
end

-- A phone: the sheet over the window (Back, the preview, the lines).
function BestiaryTab.sheet(scope: Scope, ctx: Context.Ctx): Instance
	local height = Theme.Size.MinTouch
	local holder, shown = preview(scope, ctx)
	local offset = scope:Computed(function(use): number
		return TOP + GAP + (if use(shown) then PREVIEW + GAP else 0)
	end)
	local holderFrame = holder :: Frame
	holderFrame.Position = UDim2.fromOffset(0, TOP + GAP)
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
				Size = UDim2.fromOffset(height + 72, height),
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
			scroller(scope, ctx, offset),
		},
	})
end

return BestiaryTab
