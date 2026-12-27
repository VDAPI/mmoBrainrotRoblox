--!strict
-- Backpack window (B; window id "character"), DESIGN §23. S29: equipment, backpack and statistics in one window,
-- so items drag straight from the backpack onto the gear. FIX 2026-10-14: no separate "Character" button / C key.
-- Owner 2026-11-10 (the tabs of UI plan phase 3 hid the statistics, and "nothing can be collapsed"): one window as before
-- 2026-10-31, no tabs; what is secondary folds under one header (UI/Components/Section, Logic/CharacterSections):
--   wide (PC 1240 x 720, or a wide touch screen): left 260 (name, class / level, the equipment, the sets and title
--     section), middle 500 (the backpack panel, same component as the companion backpack), right (the statistics
--     section: stat points and the derived statistics); the side columns scroll on their own;
--   narrow touch (a phone in landscape, full screen): the left column (220 to 400, scrolling) holds the name, the
--     equipment and both sections, the backpack takes the rest.
-- The columns are Logic/GearLayout.character's (pure, tested): owner 2026-11-10 via the UI plan, from the window's
-- content as measured (UI/ViewSize: in virtual px and without the window's opening motion), not the screen, whose
-- safe-area insets left a 428-px backpack on an 844x390 phone; a narrow statistics column puts a stat's controls under
-- its name (StatAllocator `Compact`). Review 2026-11-10: the size measured under the motion changed on every frame of
-- it, and every change rebuilt the whole window on a phone. Now only the kind (three columns or two, `compact`, the
-- device) rebuilds the content; the narrow layout's column widths follow the size by themselves.
-- "charStats" stands open by default (folded: the free points as a badge); "charSets" shows once a set or a title means
-- something (CharacterSections.setsShown / titlesShown), folded by default to one line: the active set and the worn
-- title; what the sets are is behind its "i".
-- S58 (ROZWOJ 2.9, 4): the build set switch (no "Copy" here: it lives in the skills window); the stat reservation
-- belongs to a set and clears on a switch.
-- S123: a portrait tile (UI/Components/PortraitFrame, the frame cosmetic) next to the name and class / level; the title
-- picker sees the bought titles (Titles.contextOf with the owned cosmetics and the VIP branch).
-- Owner 2026-10-21: the title is picked from a list (TitleChooser: a visible "Change title" button opens the catalog
-- over the whole window; powroty/tytuly 2026-12-15: every title, locked ones too, with the plate preview).
-- Audyt R01 postac-okno (owner 2026-12-15): the character card (PowerCard: power, damage, defence in %, life, crit)
-- stands on top of the statistics' column and never folds (P1, P5); the statistics' "i" says how many points a level
-- gives and what the reset costs (P4); one StatPreview feeds the card, the points' effect line and the derived list;
-- "Pokaż wszystkie" (P3) lives here, so a layout rebuild keeps it.
-- AUD-postac2 (P8): "Rozdaj" on the level-up card (UI/StatsJump) unfolds the statistics section and scrolls its column
-- to it (on a phone it sits under the equipment).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local BackpackPanel = require(script.Parent.BackpackPanel)
local Button = require(script.Parent.Parent.Components.Button)
local BuildSetSwitch = require(script.Parent.Parent.Components.BuildSetSwitch)
local CharacterSections = require(ReplicatedStorage.Shared.Logic.CharacterSections)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local DerivedList = require(script.DerivedList)
local Device = require(script.Parent.Parent.Device)
local Equipment = require(script.Equipment)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PowerCard = require(script.PowerCard)
local Progression = require(ReplicatedStorage.Shared.Data.Progression)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local Section = require(script.Parent.Parent.Components.Section)
local StatAllocator = require(script.StatAllocator)
local StatInsight = require(ReplicatedStorage.Shared.Logic.StatInsight)
local StatPreview = require(script.StatPreview)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local StatsJump = require(script.Parent.Parent.StatsJump)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TitleChooser = require(script.TitleChooser)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ViewSize = require(script.Parent.Parent.ViewSize)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Backpack: BackpackPanel.Actions,
	Unequip: (slot: string) -> (),
}

local LAYOUT = CharacterSections.LAYOUT
local LEFT_WIDTH = LAYOUT.left
local MIDDLE_WIDTH = LAYOUT.middle
local GUTTER = LAYOUT.gutter
local NARROW_GUTTER = LAYOUT.narrowGutter
local TOUCH_SLOT = GearLayout.BACKPACK.touchSlot
local TOUCH_GAP = 8
-- UI review 2: a phone's left column: a short header with the way to the statistics, and all five rows of gear under it
-- without a scroll
local NARROW_SLOT = 47 -- UI review 2: with the gap the rarity frames stand apart
local NARROW_GAP = 7

type Chooser = { open: Fusion.Value<boolean>, state: TitleChooser.ChooserState }

-- What the statistics' parts share: the reservation, its preview, "Pokaż wszystkie".
type StatsCtx = {
	pending: Fusion.Value<{ [string]: number }>,
	preview: StatPreview.Preview,
	showAll: Fusion.Value<boolean>,
}

-- What the sets and title section holds.
type Shown = { sets: Fusion.Computed<boolean>, titles: Fusion.Computed<boolean> }

-- The portrait tile (frame cosmetic) left of the name and class / level.
local function heroHeader(scope: Scope, touch: boolean, order: number): Instance
	local name = State.Value({ "character", "name" })
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local tile = if touch then 48 else 52 -- PC: the equipment and the sets under it fit without a scroll
	-- the ring and its glow reach outside the tile: room on every side inside the clipping column (owner 2026-12-09:
	-- "ucina w plecaku")
	local reach = CosmeticRules.frameReach(tile)
	local textX = tile + 2 * reach + 6
	local classColor = scope:Computed(function(use): Color3
		local class = Classes.get(use(classId) or "")
		-- S135: the glyph stands on the dark portrait tile (PortraitFrame), so readable on iron
		return if class then Theme.readable(class.color, "iron") else Theme.Iron.Heading
	end)
	return scope:New("Frame")({
		Name = "Header",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, tile + 2 * reach),
		BackgroundTransparency = 1,
		[Children] = {
			PortraitFrame(scope, {
				Name = "Portrait",
				Position = UDim2.fromOffset(reach, reach),
				Size = tile,
				FrameId = State.Value({ "account", "cosmetics", "equipped", "frame" }),
				ClassColor = classColor,
				Content = ArtIcon(scope, {
					Key = scope:Computed(function(use): string?
						local class = Classes.get(use(classId) or "")
						return if class then UiArt.classEmblem(class.id) else nil
					end),
					Glyph = scope:Computed(function(use): string
						local class = Classes.get(use(classId) or "")
						return if class then class.icon else ""
					end),
					GlyphColor = classColor,
					ImageScale = 0.8,
					Size = UDim2.fromScale(1, 1),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = math.floor(tile * 0.5) },
				}),
			}),
			scope:New("TextLabel")({
				Name = "CharName",
				Position = UDim2.fromOffset(textX, reach),
				Size = UDim2.new(1, -textX, 0, math.floor(tile * 0.55)),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return use(name) or ""
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = if touch then Theme.TextSize.Large else Theme.TextSize.Title,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "ClassLevel",
				Position = UDim2.fromOffset(textX, reach + math.floor(tile * 0.55)),
				Size = UDim2.new(1, -textX, 0, tile - math.floor(tile * 0.55)),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local class = Classes.get(use(classId) or "")
					local className = if class then Text.get(use, class.nameKey) else ""
					return Text.get(use, "charSelect.classLevel", { class = className, level = use(level) or 1 })
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small, -- at Body "Wojownik · Poziom 60" lost its level
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- A phone's header: the name over the class and level, and the button that scrolls to the statistics under the gear.
local function narrowHeader(scope: Scope, order: number, onStats: () -> ()): Instance
	local name = State.Value({ "character", "name" })
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local statsWidth = 118
	local function line(props: { [string]: any }): Instance
		props.BackgroundTransparency = 1
		props.TextXAlignment = Enum.TextXAlignment.Left
		props.TextTruncate = Enum.TextTruncate.AtEnd
		return scope:New("TextLabel")(props)
	end
	return scope:New("Frame")({
		Name = "Header",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		[Children] = {
			line({
				Name = "CharName",
				Size = UDim2.new(1, -(statsWidth + 6), 0, 24),
				Text = scope:Computed(function(use): string
					return use(name) or ""
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
			line({
				Name = "ClassLevel",
				Position = UDim2.fromOffset(0, 24),
				Size = UDim2.new(1, -(statsWidth + 6), 0, 20),
				Text = scope:Computed(function(use): string
					local class = Classes.get(use(classId) or "")
					local className = if class then Text.get(use, class.nameKey) else ""
					return Text.get(use, "charSelect.classLevel", { class = className, level = use(level) or 1 })
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
			}),
			Button(scope, {
				Name = "ToStats",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(statsWidth, Theme.Size.MinTouch),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "character.section.stats"),
				OnClick = onStats,
			}),
		},
	})
end

local function equipment(scope: Scope, props: Props, touch: boolean, order: number, narrow: boolean?): Instance
	return Equipment(scope, {
		LayoutOrder = order,
		SlotSize = if narrow then NARROW_SLOT elseif touch then TOUCH_SLOT else nil,
		Gap = if narrow then NARROW_GAP elseif touch then TOUCH_GAP else nil,
		Unequip = props.Unequip,
	})
end

-- A part of a section shown while `visible` (its height from the content).
local function part(
	scope: Scope,
	name: string,
	order: number,
	visible: Fusion.Computed<boolean>,
	child: Instance
): Instance
	return scope:New("Frame")({
		Name = name,
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = child,
	})
end

-- Stat points on top, the derived statistics below; folded, the free points as a badge. `compact`: a narrow column.
local function statsSection(scope: Scope, ctx: StatsCtx, compact: boolean, touch: boolean, order: number): Instance
	local points = State.Value({ "character", "statPoints" })
	local level = State.Value({ "character", "level" })
	local badge = scope:Computed(function(use): number?
		local n = use(points)
		return CharacterSections.pointsBadge(if type(n) == "number" then n else nil)
	end)
	return Section.new(scope, {
		Id = "charStats",
		Name = "Stats",
		LayoutOrder = order,
		Title = Text.T(scope, "character.section.stats"),
		Summary = scope:Computed(function(use): string?
			local n = use(badge)
			return if n then Text.get(use, "character.pointsLeft", { points = n }) else nil
		end),
		Accent = scope:Computed(function(use): boolean
			return use(badge) ~= nil
		end),
		-- P4: the points of a level and the reset's price (the Scroll of Oblivion at the Teacher)
		Info = scope:Computed(function(use): string
			local L = use(level)
			local price = StatInsight.resetPrice(if type(L) == "number" then L else 1) or 0
			local lines = {}
			for _, id in Stats.primary do
				table.insert(lines, `<b>{Text.get(use, `stat.{id}`)}</b>: {Text.get(use, `stat.{id}.short`)}`)
			end
			table.insert(
				lines,
				Text.get(use, "character.stats.info", {
					points = Progression.statPointsPerLevel,
					price = StatInsight.whole(price),
				})
			)
			return table.concat(lines, "\n")
		end),
		Children = {
			scope:New("Frame")({
				Name = "Allocator",
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = StatAllocator(
					scope,
					{ Pending = ctx.pending, Preview = ctx.preview, Compact = compact, Touch = touch }
				),
			}),
		},
	})
end

-- Owner 2026-11-10 (UI plan): the derived statistics as four sections after the statistics' one (one fold level):
-- "Ofensywa" open; "Defensywa", "Zasoby" and "Inne" folded (DerivedList, Data/Folds/Gear).
-- Audyt postac-okno P2, P3: the effect of each row, only the rows that matter (DerivedList).
local function derivedSections(scope: Scope, ctx: StatsCtx, touch: boolean, order: number): { Instance }
	return DerivedList(scope, { Preview = ctx.preview, ShowAll = ctx.showAll, Touch = touch, LayoutOrder = order })
end

-- P1, P5: the character card, above the statistics and never folded.
local function powerCard(scope: Scope, ctx: StatsCtx, compact: boolean, order: number): Instance
	return PowerCard(scope, { Preview = ctx.preview, Compact = compact, LayoutOrder = order })
end

-- The build sets (S58) and the title; folded, one line: the active set and the worn title.
local function setsSection(scope: Scope, touch: boolean, shown: Shown, titles: Chooser, order: number): Instance
	local buildSlot = State.Value({ "character", "buildSlot" })
	return Section.new(scope, {
		Id = "charSets",
		Name = "Sets",
		LayoutOrder = order,
		Visible = scope:Computed(function(use): boolean
			return use(shown.sets) or use(shown.titles)
		end),
		Title = scope:Computed(function(use): string
			local key = CharacterSections.setsLabel(use(shown.sets), use(shown.titles))
			return Text.get(use, key or "character.section.sets")
		end),
		-- what the sets are and where titles come from, behind the "i"
		Info = scope:Computed(function(use): string
			local lines: { string } = {}
			if use(shown.sets) then
				table.insert(lines, Text.get(use, "character.sets.hint"))
			end
			if use(shown.titles) then
				table.insert(lines, Text.get(use, "title.none.hint"))
			end
			return table.concat(lines, "\n")
		end),
		Summary = scope:Computed(function(use): string?
			local slot = use(buildSlot)
			local parts = CharacterSections.setsSummary(
				use(shown.sets),
				use(shown.titles),
				if type(slot) == "number" then slot else nil,
				use(titles.state.current)
			)
			local out: { string } = {}
			for _, p in parts do
				local key = p.key
				if p.title then
					table.insert(out, TitleChooser.currentName(use, titles.state) or "")
				elseif key then
					table.insert(out, Text.get(use, key, p.args))
				end
			end
			return if #out > 0 then table.concat(out, " · ") else nil
		end),
		Children = {
			part(
				scope,
				"SetSwitch",
				1,
				shown.sets,
				BuildSetSwitch(scope, {
					Height = if touch then Theme.Size.MinTouch else 34,
					ButtonWidth = if touch then 94 else 118, -- two and the gap within the left column
				})
			),
			part(
				scope,
				"TitlePicker",
				2,
				shown.titles,
				TitleChooser.Picker(scope, { LayoutOrder = 1, Open = titles.open, State = titles.state, Touch = touch })
			),
		},
	})
end

local function rule(scope: Scope, name: string, position: Fusion.UsedAs<UDim2>): Instance
	return scope:New("Frame")({
		Name = name,
		Position = position,
		Size = UDim2.new(0, 1, 1, 0),
		BackgroundColor3 = Theme.Paper.Rule,
		BackgroundTransparency = 0.6,
		BorderSizePixel = 0,
	})
end

-- A scrolling column, its rows in the middle (the equipment).
local function column(
	scope: Scope,
	name: string,
	position: Fusion.UsedAs<UDim2>,
	size: Fusion.UsedAs<UDim2>,
	children: { Instance }
): Instance
	return scope:New("ScrollingFrame")({
		Name = name,
		Position = position,
		Size = size,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- room for the scroll bar
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, LAYOUT.scrollPad),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
			}),
			children :: any,
		},
	})
end

local function backpack(
	scope: Scope,
	props: Props,
	touch: boolean,
	position: Fusion.UsedAs<UDim2>,
	size: Fusion.UsedAs<UDim2>
): Instance
	return scope:New("Frame")({
		Name = "Backpack",
		Position = position,
		Size = size,
		BackgroundTransparency = 1,
		[Children] = BackpackPanel(scope, {
			Actions = props.Backpack,
			SlotSize = if touch then TOUCH_SLOT else GearLayout.BACKPACK.slot,
			ButtonWidth = 100,
		}),
	})
end

local function wideLayout(
	scope: Scope,
	props: Props,
	ctx: StatsCtx,
	touch: boolean,
	compact: boolean,
	shown: Shown,
	titles: Chooser
): { Instance }
	local middleX = LEFT_WIDTH + GUTTER
	local rightX = middleX + MIDDLE_WIDTH + GUTTER
	return {
		column(scope, "Left", UDim2.new(), UDim2.new(0, LEFT_WIDTH, 1, 0), {
			heroHeader(scope, touch, 1),
			equipment(scope, props, touch, 2),
			setsSection(scope, touch, shown, titles, 3),
		}),
		rule(scope, "RuleLeft", UDim2.fromOffset(LEFT_WIDTH + GUTTER / 2, 0)),
		backpack(scope, props, touch, UDim2.fromOffset(middleX, 0), UDim2.new(0, MIDDLE_WIDTH, 1, 0)),
		rule(scope, "RuleRight", UDim2.fromOffset(rightX - GUTTER / 2, 0)),
		column(scope, "Right", UDim2.fromOffset(rightX, 0), UDim2.new(1, -rightX, 1, 0), {
			powerCard(scope, ctx, compact, 0),
			statsSection(scope, ctx, compact, touch, 1),
			derivedSections(scope, ctx, touch, 1) :: any, -- 2..5, "Pokaż wszystkie" 6
		}),
	}
end

-- The two columns of a narrow touch screen; their widths follow `columns` (the content's size) without a rebuild.
local function narrowLayout(
	scope: Scope,
	props: Props,
	ctx: StatsCtx,
	columns: Fusion.Computed<GearLayout.Character?>,
	compact: boolean,
	shown: Shown,
	titles: Chooser
): { Instance }
	local function follow(pick: (GearLayout.Character) -> UDim2): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local c = use(columns)
			return if c then pick(c) else UDim2.new()
		end)
	end
	return {
		column(
			scope,
			"Left",
			UDim2.new(),
			follow(function(c)
				return UDim2.new(0, c.left.right, 1, 0)
			end),
			{
				narrowHeader(scope, 1, StatsJump.request),
				equipment(scope, props, true, 2, true),
				powerCard(scope, ctx, compact, 3),
				statsSection(scope, ctx, compact, true, 4),
				derivedSections(scope, ctx, true, 4) :: any, -- 5..8, "Pokaż wszystkie" 9
				setsSection(scope, true, shown, titles, 10),
			}
		),
		rule(
			scope,
			"Rule",
			follow(function(c)
				return UDim2.fromOffset(c.left.right + NARROW_GUTTER / 2, 0)
			end)
		),
		-- owner 2026-11-10: the backpack as wide as GearLayout gives it (500 on every phone), not "the rest"
		backpack(
			scope,
			props,
			true,
			follow(function(c)
				return UDim2.fromOffset(c.backpack.left, 0)
			end),
			follow(function(c)
				return UDim2.new(0, c.backpack.right - c.backpack.left, 1, 0)
			end)
		),
	}
end

local function CharacterWindow(scope: Scope, props: Props): Fusion.Child
	local pending = scope:Value({} :: { [string]: number })

	-- Fewer free points than reserved (reset, spent elsewhere) starts the allocation over. FIX 2026-10-09: a
	-- level-up (more points) keeps what was reserved; a confirm clears it in StatAllocator.
	scope:Observer(State.Value({ "character", "statPoints" })):onChange(function()
		local points = State.Get({ "character", "statPoints" })
		local reserved = 0
		for _, v in Fusion.peek(pending) do
			reserved += v
		end
		if type(points) ~= "number" or points < reserved then
			pending:set({})
		end
	end)

	-- S58: reserved points belong to the build set; a switch starts the allocation over.
	scope:Observer(State.Value({ "character", "buildSlot" })):onChange(function()
		pending:set({})
	end)

	local ctx: StatsCtx = { pending = pending, preview = StatPreview(scope, pending), showAll = scope:Value(false) }

	-- Owner 2026-10-21: the title list (closed on every layout switch), drawn over the whole window
	local titles: Chooser = { open = scope:Value(false), state = TitleChooser.state(scope) }
	scope:Observer(Device.Touch):onChange(function()
		titles.open:set(false)
	end)

	-- What the sets and title section holds (Logic/CharacterSections).
	local level = State.Value({ "character", "level" })
	local buildSlot = State.Value({ "character", "buildSlot" })
	local shown: Shown = {
		sets = scope:Computed(function(use): boolean
			local L, slot = use(level), use(buildSlot)
			return CharacterSections.setsShown(
				if type(L) == "number" then L else nil,
				if type(slot) == "number" then slot else nil
			)
		end),
		titles = scope:Computed(function(use): boolean
			-- powroty/tytuly 2026-12-15: the catalog lists every title (a goal), so the picker shows with none earned
			return CharacterSections.titlesShown(use(titles.state.total))
		end),
	}

	-- The columns (Logic/GearLayout.character): PC always the same three (they need no size); touch by the content's
	-- width as measured (owner 2026-11-10 via the UI plan: the content rect, not the screen), nothing until then, so
	-- a phone never builds the PC layout first. UI/ViewSize keeps the window's opening motion out of the size.
	local view = ViewSize.new(scope)
	local columns = scope:Computed(function(use): GearLayout.Character?
		local area = use(view.size)
		if use(Device.Touch) ~= true then
			return GearLayout.character(area or { w = 1196, h = 624 }, false)
		end
		return if area then GearLayout.character(area, true) else nil
	end)
	-- What rebuilds the content: the kind of layout only. A new size moves the narrow columns (narrowLayout).
	local kind = scope:Computed(function(use): string
		local c = use(columns)
		return if c then `{c.wide}|{c.compact}` else ""
	end)

	local layout = scope:Computed(function(use, s: Scope): { Instance }
		use(kind)
		local touch = use(Device.Touch) == true
		local c = Fusion.peek(columns)
		if not c then
			return {}
		end
		local out = if c.wide
			then wideLayout(s, props, ctx, touch, c.compact, shown, titles)
			else narrowLayout(s, props, ctx, columns, c.compact, shown, titles)
		-- last: drawn over the whole window
		table.insert(out, TitleChooser.Panel(s, { Open = titles.open, State = titles.state, Touch = touch }))
		return out
	end)
	local root = scope:New("Frame")({
		Name = "Character",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { view.ruler, layout :: any },
	})
	view.watch(root)

	-- P8: the statistics unfolded and in sight (after the layout has been built and laid out)
	local function scrollToStats()
		for _, name in { "Left", "Right" } do
			local col = root:FindFirstChild(name)
			local stats = col and col:FindFirstChild("Stats")
			if col and col:IsA("ScrollingFrame") and stats and stats:IsA("GuiObject") then
				-- CanvasPosition is in screen pixels, as the absolute positions are (divided by the UI's scale, a phone
				-- scrolled past the first statistic)
				local y = stats.AbsolutePosition.Y - col.AbsolutePosition.Y
				col.CanvasPosition = Vector2.new(0, math.max(0, col.CanvasPosition.Y + y - Theme.Padding.Small))
			end
		end
	end
	local function jumpToStats()
		if not StatsJump.take() then
			return
		end
		Section.set("charStats", true)
		task.delay(0.35, function()
			if root.Parent then
				scrollToStats()
			end
		end)
	end
	scope:Observer(StatsJump.Requests):onChange(jumpToStats)
	jumpToStats()
	return root
end

return CharacterWindow
