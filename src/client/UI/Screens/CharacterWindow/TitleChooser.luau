--!strict
-- The title in the backpack window (owner 2026-10-21: "the title button is invisible; a click should show the list of
-- every title I own and let me pick one"). Replaces the S16 "◀ title ▶" cycler.
--   TitleChooser.Picker(scope, { LayoutOrder, Open, State, Touch }): the current title (medallion, rarity colour, time
--     left of a timed title) and a clearly visible "Change title" button that opens the catalog.
--   TitleChooser.currentName(use, State): the worn title's name for a one-line summary.
--   TitleChooser.Panel(scope, { Open, State, Touch }): the catalog over the whole window.
-- `State` is shared by the two (TitleChooser.state): the catalog, the shown title and the clock of timed titles.
--
-- powroty/tytuly 2026-12-15 (audit "osiagniecia" §d, owner's mock-up makieta2): the panel is a catalog of EVERY title
-- this character can wear (Logic/Titles.catalog, locked ones too), grouped by rarity (legendary first, the group name
-- in its colour), inside a group the earned ones first. A row: the name in its rarity colour (legendary "◆ Name ◆",
-- a locked one muted), under it where it comes from (Titles.sourceOf: "Deed: …", "Story: …", "Arena season: Gold"),
-- on the right "Worn" / "locked" and an (i) with the rarity, the source and, for a bought title, that it is bought.
-- "All / Owned" filters, "Unlocked 14 / 55" counts. A click selects a row; the preview shows the plate above the
-- head (the title over the character's name, as NameplateController draws it) with its details and one button:
-- "Wear title" (SetTitle; the server checks it is unlocked), "Remove title" for the worn one, "Not earned" for a
-- locked one. PC: the list on the left, the preview on the right; touch: the preview as a strip above the list.
-- A title another system adds at the end of Data/Titles (with rarity and source) shows up here by itself.
-- AUD-postac2 (audyt R01 postac-okno P7; owner 2026-12-15): titles as goals. The list has two parts, "Earned (n)" and
-- "To earn (n)" (each in its rarity groups), and a locked title that counts towards a number says how far it is
-- ("Level 50 · you have 34 / 50", Logic/Titles.progressOf, deeds from the Kronika's state) on its row and in the preview.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local ItemTooltip = require(script.Parent.Parent.Parent.Components.ItemTooltip)
local ListRow = require(script.Parent.Parent.Parent.Components.ListRow)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local TitleText = require(script.Parent.Parent.Parent.TitleText)
local Titles = require(ReplicatedStorage.Shared.Logic.Titles)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local TIMED_TICK = 30 -- S125: s between checks of the timed titles (the list and the time left)
local PANEL_WIDTH = 800 -- PC: list + preview
local PANEL_MAX_HEIGHT = 620
local PREVIEW_WIDTH = 290 -- PC: the preview column
local STRIP_HEIGHT = 128 -- touch: the preview strip above the list
local GROUP_HEIGHT = 30 -- a rarity group's header
local PART_HEIGHT = 36 -- AUD-postac2: the header of "Earned" / "To earn"
local INFO = 20 -- the (i) of a row
-- the preview's one button by what it does
local ACTION_KEYS: { [string]: string } = {
	wear = "title.pick.wear",
	takeOff = "title.pick.takeOff",
	notYet = "title.pick.notYet",
}
local STATE_WIDTH = 110 -- "Worn" / "locked" on a row's name line
local DIM = 0.45
local NONE = Titles.NONE -- the "no title" row's selection
-- a legendary title's outline, as on the nameplate (NameplateController)
local LEGENDARY_GLOW = Theme.Announce.LegendaryGlow

export type ChooserState = {
	character: any, -- Fusion state of { "character" }
	clock: any, -- Fusion.Value<number>
	catalog: any, -- Fusion.Computed<{ Titles.Entry }>
	current: any, -- Fusion.Computed<string?>: the shown title
	have: any, -- Fusion.Computed<number>: unlocked titles
	total: any, -- Fusion.Computed<number>: titles in the catalog
	selected: any, -- Fusion.Value<string>: the previewed row (a title id or Titles.NONE)
	filter: any, -- Fusion.Value<"all" | "mine">
	busy: any, -- Fusion.Value<boolean>
}

local TitleChooser = {}

function TitleChooser.state(scope: Scope): ChooserState
	local character = State.Value({ "character" })
	local vip = State.Value({ "vip", "active" }) -- S121: the VIP title
	local owned = State.Value({ "account", "cosmetics", "owned" }) -- S123: bought titles
	local achDone = State.Value({ "account", "ach", "done" }) -- S151: account achievement titles
	-- S125: timed titles need the time (the server clock with the /time offset), refreshed every TIMED_TICK s
	local clock = scope:Value(Clock.now())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(TIMED_TICK)
			if alive then
				clock:set(Clock.now())
			end
		end
	end)
	local ctx = scope:Computed(function(use): Titles.Context
		return Titles.contextOf(
			{ cosmetics = { owned = use(owned) }, ach = { done = use(achDone) } },
			use(vip) == true,
			use(clock)
		)
	end)
	local catalog = scope:Computed(function(use): { Titles.Entry }
		return Titles.catalog(use(character), nil, use(ctx))
	end)
	local current = scope:Computed(function(use): string?
		for _, entry in use(catalog) do
			if entry.current then
				return entry.id
			end
		end
		return nil
	end)
	local have = scope:Computed(function(use): number
		local n = Titles.counts(use(catalog))
		return n
	end)
	local total = scope:Computed(function(use): number
		return #use(catalog)
	end)
	return {
		character = character,
		clock = clock,
		catalog = catalog,
		current = current,
		have = have,
		total = total,
		selected = scope:Value(NONE),
		filter = scope:Value("all"),
		busy = scope:Value(false),
	}
end

-- The name of a title as the nameplate writes it (decorated, an arena season title with its season), plus the time
-- left of a timed title when `withTime`.
local function titleName(use: Fusion.Use, st: ChooserState, def: TitleData.TitleDef, withTime: boolean): string
	local args = Titles.argsOf(use(st.character), def.id)
	local name = TitleText.shown(use, def, if args then args.season else nil)
	if def.req.kind == "timed" and withTime then
		local untilTs = Titles.timedUntil(use(st.character), def.id)
		if untilTs and untilTs > use(st.clock) then
			local d, h = Time.split(untilTs - use(st.clock))
			return `{name} {Text.get(use, "title.timedLeft", { d = d, h = h })}`
		end
	end
	return name
end

-- The worn title's name for a one-line summary (the folded sets and title section; no time left), nil without one.
function TitleChooser.currentName(use: Fusion.Use, st: ChooserState): string?
	local id = use(st.current)
	local def = if id then TitleData.get(id) else nil
	return if def then titleName(use, st, def, false) else nil
end

-- "Legendary · bought": the rarity's name and the bought mark.
local function rarityLine(use: Fusion.Use, def: TitleData.TitleDef): string
	local line = Text.get(use, `title.rarity.{def.rarity}`)
	return if def.bought then `{line} · {Text.get(use, "title.pick.bought")}` else line
end

local function rarityColor(rarity: string): Color3
	return Theme.readable((UiPalette.titleRarity :: any)[rarity] or UiPalette.paper.text, "paper")
end

-- AUD-postac2 (P7): "you have 34 / 50" of a locked title that counts towards a number, nil otherwise.
local function progressText(use: Fusion.Use, character: any, def: TitleData.TitleDef, ach: any?): string?
	local have, need = Titles.progressOf(character, def, ach)
	if have == nil or need == nil then
		return nil
	end
	return Text.get(use, "title.pick.have", { have = have, need = need })
end

-- The Kronika's state for deed titles (read once when the list is built).
local function achState(character: any): any?
	local ok, st = pcall(AchievementView.read, State.Get({ "account" }), character)
	return if ok then st else nil
end

export type PickerProps = {
	LayoutOrder: number,
	Open: Fusion.Value<boolean>,
	State: ChooserState,
	Touch: boolean,
}

-- The current title and the "Change title" button (secondary: a filled, framed button on the board).
function TitleChooser.Picker(scope: Scope, props: PickerProps): Instance
	local st = props.State
	local buttonHeight = if props.Touch then Theme.Size.MinTouch else 34
	local medal = scope:Computed(function(use): string?
		local id = use(st.current)
		return if id then UiArt.title(id) else nil
	end)
	local medalShown = ArtIcon.Shown(scope, medal)
	return scope:New("Frame")({
		Name = "Title",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.new(1, 0, 0, 26 + 4 + buttonHeight),
		BackgroundTransparency = 1,
		[Children] = {
			-- S119: the title's medallion before its name once loaded (the name moves right by its width)
			ArtIcon.Image(scope, {
				Key = medal,
				Size = UDim2.fromOffset(24, 24),
				Position = UDim2.fromOffset(4, 1),
			}) :: any,
			scope:New("TextLabel")({
				Name = "Current",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(if use(medalShown) then 32 else 4, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, if use(medalShown) then -36 else -8, 0, 26)
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local id = use(st.current)
					local def = if id then TitleData.get(id) else nil
					if def then
						return titleName(use, st, def, true)
					end
					return Text.get(use, "title.none", { count = use(st.have) })
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					local id = use(st.current)
					local def = if id then TitleData.get(id) else nil
					return if def then Theme.readable(def.color, "paper") else Theme.Paper.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Button(scope, {
				Position = UDim2.fromOffset(0, 30),
				Size = UDim2.new(1, 0, 0, buttonHeight),
				Text = Text.T(scope, "title.change"),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				OnClick = function()
					props.Open:set(true)
				end,
			}),
		},
	})
end

export type PanelProps = {
	Open: Fusion.Value<boolean>,
	State: ChooserState,
	Touch: boolean,
}

-- The plate above the head as NameplateController draws it: the title (rarity colour, legendary decorated and glowing)
-- over the character's name, on a dark iron tile.
local function plateTile(scope: Scope, st: ChooserState, selDef: any, size: UDim2, big: boolean): Instance
	local titleSize = if big then 20 else 17
	local nameSize = if big then 26 else 22
	return scope:New("Frame")({
		Name = "Plate",
		Size = size,
		BackgroundColor3 = Theme.Iron.Surface,
		BorderSizePixel = 0,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Iron.Border,
				Thickness = 1,
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 2),
			}),
			scope:New("TextLabel")({
				Name = "Title",
				LayoutOrder = 1,
				Size = UDim2.new(1, -12, 0, titleSize + 4),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(selDef) ~= nil
				end),
				Text = scope:Computed(function(use): string
					local def = use(selDef)
					return if def then titleName(use, st, def, false) else ""
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = titleSize,
				TextColor3 = scope:Computed(function(use): Color3
					local def = use(selDef)
					return if def then Theme.readable(def.color, "iron") else Theme.Iron.Text
				end),
				TextStrokeColor3 = scope:Computed(function(use): Color3
					local def = use(selDef)
					return if def and def.rarity == "legendary" then LEGENDARY_GLOW else Theme.Iron.Sunken
				end),
				TextStrokeTransparency = 0,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Name",
				LayoutOrder = 2,
				Size = UDim2.new(1, -12, 0, nameSize + 4),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local c = use(st.character)
					return if type(c) == "table" and type(c.name) == "string" then c.name else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = nameSize,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Sunken,
				TextStrokeTransparency = 0,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The catalog over the whole window.
function TitleChooser.Panel(scope: Scope, props: PanelProps): Instance
	local st = props.State
	local open = props.Open
	local touch = props.Touch
	local function close()
		open:set(false)
	end
	-- owner 2026-12-08 (POPRAWKI1 #7): the backpack's slots under the list showed their item tooltips
	ItemTooltip.blockWhile(scope, open)
	-- every opening previews the worn title (or "no title")
	scope:Observer(open):onChange(function()
		if Fusion.peek(open) then
			st.selected:set(Fusion.peek(st.current) or NONE)
		end
	end)

	local function choose(id: string?)
		if Fusion.peek(st.busy) then
			return
		end
		st.busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("SetTitle", id)
			st.busy:set(false)
			if not ok then
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- the previewed row
	local selDef = scope:Computed(function(use): TitleData.TitleDef?
		local id = use(st.selected)
		return if id ~= NONE then TitleData.get(id) else nil
	end)
	local selEntry = scope:Computed(function(use): Titles.Entry?
		local id = use(st.selected)
		for _, entry in use(st.catalog) do
			if entry.id == id then
				return entry
			end
		end
		return nil
	end)
	-- the one button: "wear" | "takeOff" | "notYet", and whether it works
	local action = scope:Computed(function(use): string
		local id = use(st.selected)
		local entry = use(selEntry)
		if id == NONE or (entry and entry.current) then
			return "takeOff"
		end
		return if entry and entry.unlocked then "wear" else "notYet"
	end)
	local actionOff = scope:Computed(function(use): boolean
		local a = use(action)
		return use(st.busy) or a == "notYet" or (a == "takeOff" and use(st.current) == nil)
	end)
	local function act()
		local a = Fusion.peek(action)
		if a == "wear" then
			choose(Fusion.peek(st.selected))
		elseif a == "takeOff" and Fusion.peek(st.current) ~= nil then
			choose(nil)
		end
	end
	local buttonHeight = if touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	local actionButton = Button(scope, {
		Name = "Wear",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, buttonHeight),
		Text = scope:Computed(function(use): string
			return Text.get(use, ACTION_KEYS[use(action)] or "title.pick.wear")
		end),
		Variant = scope:Computed(function(use): Button.Variant
			return if use(action) == "wear" then "primary" else "secondary"
		end) :: any,
		Disabled = actionOff,
		TextSize = Theme.TextSize.Small,
		OnClick = act,
	})

	-- details of the previewed row: its name, "Legendary · bought", where it comes from
	local detailName = scope:Computed(function(use): string
		local def = use(selDef)
		local entry = use(selEntry)
		if not def then
			return Text.get(use, "title.pick.none")
		end
		return if entry and entry.secret then Text.get(use, "title.pick.secret") else titleName(use, st, def, true)
	end)
	local detailColor = scope:Computed(function(use): Color3
		local def = use(selDef)
		return if def then Theme.readable(def.color, "paper") else Theme.Paper.Text
	end)
	local detailSub = scope:Computed(function(use): string
		local def = use(selDef)
		local entry = use(selEntry)
		if not def then
			return Text.get(use, "title.pick.noneSub")
		end
		local source = if entry and entry.secret
			then Text.get(use, "title.pick.secretSrc")
			else Text.get(use, "title.pick.from", { source = TitleText.source(use, def) })
		local lines = { rarityLine(use, def), source }
		if entry and not entry.unlocked and not entry.secret then
			local c = use(st.character)
			local have = progressText(use, c, def, achState(c))
			if have then
				table.insert(lines, have)
			end
		end
		if def.bought then
			table.insert(lines, Text.get(use, "title.pick.boughtNote"))
		end
		return table.concat(lines, "\n")
	end)

	local function label(name: string, order: number, text: any, color: any, font: Font, size: number, height: number?)
		return scope:New("TextLabel")({
			Name = name,
			LayoutOrder = order,
			Size = if height then UDim2.new(1, 0, 0, height) else UDim2.fromScale(1, 0),
			AutomaticSize = if height then nil else Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			Text = text,
			FontFace = font,
			TextSize = size,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextWrapped = height == nil,
			TextTruncate = if height then Enum.TextTruncate.AtEnd else nil,
		})
	end

	-- PC: a column on the right (caption, plate, details, button); touch: a strip (plate | name, rarity, button)
	local preview: Instance
	if touch then
		preview = scope:New("Frame")({
			Name = "Preview",
			Size = UDim2.new(1, 0, 0, STRIP_HEIGHT),
			BackgroundTransparency = 1,
			[Children] = {
				plateTile(scope, st, selDef, UDim2.new(0.5, -6, 1, 0), false),
				scope:New("Frame")({
					Name = "Side",
					Position = UDim2.new(0.5, 6, 0, 0),
					Size = UDim2.new(0.5, -6, 1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						label("Name", 1, detailName, detailColor, Theme.Fonts.BodyBold, Theme.TextSize.Body, 26),
						scope:New("TextLabel")({
							Name = "Rarity",
							Position = UDim2.fromOffset(0, 28),
							Size = UDim2.new(1, 0, 0, 22),
							BackgroundTransparency = 1,
							Text = scope:Computed(function(use): string
								local def = use(selDef)
								return if def then rarityLine(use, def) else ""
							end),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						actionButton,
					},
				}),
			},
		})
	else
		preview = scope:New("Frame")({
			Name = "Preview",
			AnchorPoint = Vector2.new(1, 0),
			Size = UDim2.new(0, PREVIEW_WIDTH, 1, 0),
			BackgroundColor3 = Theme.Paper.Sunken,
			BorderSizePixel = 0,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Theme.Paper.Border,
					Thickness = 1,
				}),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Padding.Medium),
					PaddingBottom = UDim.new(0, Theme.Padding.Medium),
					PaddingLeft = UDim.new(0, Theme.Padding.Medium),
					PaddingRight = UDim.new(0, Theme.Padding.Medium),
				}),
				scope:New("Frame")({
					Name = "Top",
					Size = UDim2.new(1, 0, 1, -(buttonHeight + Theme.Padding.Medium)),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, Theme.Padding.Small),
						}),
						scope:New("TextLabel")({
							Name = "Caption",
							LayoutOrder = 1,
							Size = UDim2.new(1, 0, 0, 22),
							BackgroundTransparency = 1,
							Text = Text.T(scope, "title.pick.preview"),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						(function(): Instance
							local tile = plateTile(scope, st, selDef, UDim2.new(1, 0, 0, 120), true);
							(tile :: any).LayoutOrder = 2
							return tile
						end)(),
						label("Name", 3, detailName, detailColor, Theme.Fonts.BodyBold, Theme.TextSize.Body, 28),
						label(
							"Details",
							4,
							detailSub,
							Theme.Paper.TextMuted,
							Theme.Fonts.BodyMedium,
							Theme.TextSize.Small
						),
					},
				}),
				actionButton,
			},
		})
	end

	-- the list: "no title" first, then the rarity groups
	-- what the rows show (ids, unlocked, worn, secret): the catalog is a new table on every clock tick, the rows are
	-- rebuilt only when this text changes (the time left of a timed title updates inside its row)
	local catalogKey = scope:Computed(function(use): string
		local parts: { string } = {}
		for _, e in use(st.catalog) do
			table.insert(parts, `{e.id}:{e.unlocked}:{e.current}:{e.secret}`)
		end
		return table.concat(parts, ",")
	end)
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		use(catalogKey)
		local mine = use(st.filter) == "mine"
		local order = 0
		local function nextOrder(): number
			order += 1
			return order
		end
		table.insert(
			out,
			ListRow(s, {
				Name = "None",
				LayoutOrder = nextOrder(),
				Index = 1,
				Tall = true,
				Text = Text.T(s, "title.pick.none"),
				Sub = Text.T(s, "title.pick.noneSub"),
				Value = s:Computed(function(use2): string?
					return if use2(st.current) == nil then Text.get(use2, "title.pick.current") else nil
				end),
				Selected = s:Computed(function(use2): boolean
					return use2(st.selected) == NONE
				end),
				OnClick = function()
					st.selected:set(NONE)
				end,
			})
		)
		local group: string? = nil
		local index = 1
		local shown = 0
		local catalog = Fusion.peek(st.catalog)
		local character = Fusion.peek(st.character)
		local ach = achState(character)
		-- AUD-postac2 (P7): "Earned (n)", then "To earn (n)" (not with the "Owned" filter), each in rarity groups
		local function part(earned: boolean)
			local count = 0
			for _, entry in catalog do
				if entry.unlocked == earned and TitleData.get(entry.id) then
					count += 1
				end
			end
			if count == 0 then
				return
			end
			group = nil
			table.insert(
				out,
				s:New("TextLabel")({
					Name = if earned then "PartEarned" else "PartToEarn",
					LayoutOrder = nextOrder(),
					Size = UDim2.new(1, 0, 0, PART_HEIGHT),
					BackgroundTransparency = 1,
					Text = Text.T(s, if earned then "title.pick.earned" else "title.pick.toEarn", { n = count }),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Bottom,
				})
			)
			for _, entry in catalog do
				local def = TitleData.get(entry.id)
				if def and entry.unlocked == earned then
					shown += 1
					if entry.rarity ~= group then
						group = entry.rarity
						local color = rarityColor(entry.rarity)
						table.insert(
							out,
							s:New("Frame")({
								Name = `Group_{entry.rarity}`,
								LayoutOrder = nextOrder(),
								Size = UDim2.new(1, 0, 0, GROUP_HEIGHT),
								BackgroundTransparency = 1,
								[Children] = {
									s:New("TextLabel")({
										Name = "Text",
										Size = UDim2.new(1, 0, 1, -2),
										BackgroundTransparency = 1,
										Text = Text.T(s, `title.rarity.{entry.rarity}`),
										FontFace = Theme.Fonts.BodyBold,
										TextSize = Theme.TextSize.Small,
										TextColor3 = color,
										TextXAlignment = Enum.TextXAlignment.Left,
										TextYAlignment = Enum.TextYAlignment.Bottom,
									}),
									s:New("Frame")({
										Name = "Rule",
										AnchorPoint = Vector2.new(0, 1),
										Position = UDim2.fromScale(0, 1),
										Size = UDim2.new(1, 0, 0, 1),
										BackgroundColor3 = color,
										BackgroundTransparency = 0.6,
										BorderSizePixel = 0,
									}),
								},
							})
						)
					end
					index += 1
					local id = entry.id
					local main = s:Computed(function(use2): string
						if entry.secret then
							return Text.get(use2, "title.pick.secret")
						end
						local name = titleName(use2, st, def, true)
						return if entry.unlocked
							then `<font color="{Theme.readableHex(def.color, "paper")}">{name}</font>`
							else name
					end)
					local sub = s:Computed(function(use2): string
						local source = if entry.secret
							then Text.get(use2, "title.pick.secretSrc")
							else TitleText.source(use2, def)
						if not entry.unlocked and not entry.secret then
							local have = progressText(use2, use2(st.character), def, ach)
							if have then
								source = `{source} · {have}`
							end
						end
						return if def.bought then `{source} · {Text.get(use2, "title.pick.bought")}` else source
					end)
					table.insert(
						out,
						ListRow(s, {
							Name = id,
							LayoutOrder = nextOrder(),
							Index = index,
							Tall = true,
							RichText = true,
							Text = main,
							Sub = sub,
							Muted = not entry.unlocked,
							Selected = s:Computed(function(use2): boolean
								return use2(st.selected) == id
							end),
							RightInset = INFO + Theme.Padding.Small,
							OnClick = function()
								st.selected:set(id)
							end,
							[Children] = {
								-- "Worn" / "locked" on the name's line (not ListRow's Value: that one spans the row
								-- and would cover the long "where from" line under it)
								s:New("TextLabel")({
									Name = "State",
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.new(1, -(INFO + 2 * Theme.Padding.Small), 0, 0),
									Size = UDim2.new(0, STATE_WIDTH, 0.55, 0),
									BackgroundTransparency = 1,
									Visible = entry.current or not entry.unlocked,
									Text = Text.T(
										s,
										if entry.current then "title.pick.current" else "title.pick.locked"
									),
									FontFace = if entry.current then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
									TextSize = Theme.TextSize.Small,
									TextColor3 = if entry.current then Theme.Paper.Heading else Theme.Paper.TextMuted,
									TextXAlignment = Enum.TextXAlignment.Right,
									TextYAlignment = Enum.TextYAlignment.Bottom,
									TextTruncate = Enum.TextTruncate.AtEnd,
								}),
								InfoTip.new(s, {
									Name = "Info",
									AnchorPoint = Vector2.new(1, 0.5),
									Position = UDim2.new(1, -Theme.Padding.Small, 0.5, 0),
									Size = INFO,
									Title = main,
									Text = s:Computed(function(use2): string
										local lines = { rarityLine(use2, def), use2(sub) }
										if def.bought then
											table.insert(lines, Text.get(use2, "title.pick.boughtNote"))
										end
										return table.concat(lines, "\n")
									end),
								}),
							} :: any,
						})
					)
				end
			end
		end
		part(true)
		if not mine then
			part(false)
		end
		if shown == 0 then
			table.insert(
				out,
				s:New("TextLabel")({
					Name = "Empty",
					LayoutOrder = nextOrder(),
					Size = UDim2.new(1, 0, 0, Theme.Size.RowHeight),
					BackgroundTransparency = 1,
					Text = Text.T(s, "title.pick.empty"),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextWrapped = true,
				})
			)
		end
		return out
	end)

	local headerHeight = if touch then Theme.Size.MinTouch else 40
	local filterWidth = if touch then 104 else 120
	local function filterButton(key: string, value: string, x: number): Instance
		return Button(scope, {
			Name = `Filter_{value}`,
			Position = UDim2.fromOffset(x, 0),
			Size = UDim2.fromOffset(filterWidth, headerHeight),
			Text = Text.T(scope, key),
			Variant = scope:Computed(function(use): Button.Variant
				return if use(st.filter) == value then "secondary" else "ghost"
			end) :: any,
			TextSize = Theme.TextSize.Small,
			OnClick = function()
				st.filter:set(value)
			end,
		})
	end
	local closeWidth = 100
	local header = scope:New("Frame")({
		Name = "Header",
		Size = UDim2.new(1, 0, 0, headerHeight),
		BackgroundTransparency = 1,
		[Children] = {
			filterButton("title.pick.all", "all", 0),
			filterButton("title.pick.mine", "mine", filterWidth + Theme.Padding.Small),
			scope:New("TextLabel")({
				Name = "Count",
				Position = UDim2.fromOffset(2 * (filterWidth + Theme.Padding.Small) + Theme.Padding.Small, 0),
				Size = UDim2.new(
					1,
					-(2 * (filterWidth + Theme.Padding.Small) + Theme.Padding.Small + closeWidth + Theme.Padding.Small),
					1,
					0
				),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "title.pick.count", { have = use(st.have), total = use(st.total) })
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(closeWidth, headerHeight),
				Text = Text.T(scope, "title.pick.close"),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				OnClick = close,
			}),
		},
	})

	local top = headerHeight + Theme.Padding.Small + (if touch then STRIP_HEIGHT + Theme.Padding.Small else 0)
	local listRight = if touch then 0 else PREVIEW_WIDTH + Theme.Padding.Medium
	local list = scope:New("ScrollingFrame")({
		Name = "List",
		Position = UDim2.fromOffset(0, top),
		Size = UDim2.new(1, -listRight, 1, -top),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = if touch then 6 else 4,
		ScrollBarImageColor3 = Theme.Paper.Label,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:New("UIPadding")({ PaddingRight = UDim.new(0, if touch then 8 else 6) }),
			rows :: any,
		},
	})
	-- PC: the preview column right of the list, under the header
	if not touch then
		(preview :: any).Position = UDim2.new(1, 0, 0, headerHeight + Theme.Padding.Small);
		(preview :: any).Size = UDim2.new(0, PREVIEW_WIDTH, 1, -(headerHeight + Theme.Padding.Small))
	else
		(preview :: any).Position = UDim2.fromOffset(0, headerHeight + Theme.Padding.Small)
	end

	return scope:New("TextButton")({
		Name = "TitleChooser",
		Size = UDim2.fromScale(1, 1),
		ZIndex = 50,
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = DIM,
		AutoButtonColor = false,
		Text = "",
		Active = true,
		Visible = open,
		[OnEvent("Activated")] = close,
		[Children] = {
			scope:New("Frame")({
				Name = "Panel",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = if touch then UDim2.new(1, -24, 1, -16) else UDim2.new(0, PANEL_WIDTH, 1, -48),
				BackgroundColor3 = Theme.Paper.Surface,
				BorderSizePixel = 0,
				Active = true, -- clicks inside never reach the backdrop
				[Children] = {
					scope:New("UISizeConstraint")({
						MaxSize = Vector2.new(if touch then 640 else PANEL_WIDTH, PANEL_MAX_HEIGHT),
					}),
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Frame,
						Thickness = 3,
					}),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Padding.Medium),
						PaddingBottom = UDim.new(0, Theme.Padding.Medium),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					header,
					preview,
					list,
				},
			}),
		},
	})
end

return TitleChooser
