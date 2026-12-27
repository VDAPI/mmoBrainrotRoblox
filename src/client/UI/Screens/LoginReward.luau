--!strict
-- The Wanderer's Calendar window (powroty/logowanie 2026-12-15; replaces the S100 seven-card streak window). A wood
-- window (Window surface "paper") with one line on top: "Dzień 9 z 28", the calm note that a break never resets the
-- calendar and the flame of the day streak with its "i"; under it the 28 fields (7 x 4 on PC), each with its number,
-- the main reward's icon and one value ("650", "×2", "Skrzynia"); claimed fields dim with a green ✓, today's in a gold
-- frame with "DZIŚ", the milestones (7 / 14 / 21 / 28) in brass with their cosmetic's tag. The reward's items keep
-- their tooltips (ItemSlot). The pinned footer: today's field and the flame on top, the next chest and the calendar's
-- cosmetic under it (the chest's and the claiming character's details behind its "i"), and "Odbierz"; once claimed,
-- tomorrow's field and the countdown to the next UTC day.
-- Phone (PhoneLayout.Compact): one week at a time (its seven cards in one row, UI review 2), "Tydzień 2 z 4" with ◀ ▶; the week of today first.
-- Every number + label pair keeps a fixed column (the value centred under the icon, TextTruncate), so nothing drifts.
-- Reads narrow state branches only (account.login, the character's level, class and name).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Types = require(ReplicatedStorage.Shared.Types)
local Window = require(script.Parent.Parent.Components.Window)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

type Result = {
	day: number,
	gold: number,
	items: { Types.ItemInstance },
	mailed: boolean,
	cosmetic: string?,
	flame: number,
}
type Flame = { count: number, pct: number }

export type Props = {
	Claim: () -> Result?, -- LoginRewardController.Claim (reports a refusal itself)
	Flame: Fusion.UsedAs<Flame>,
	Close: () -> (),
}

local HEADER = 40
local CELL_HEIGHT = 96
local CELL_HEIGHT_PHONE = 104
local CELL_GAP = 8
local ICON = 36
local VALUE = 22 -- the value line under the icon
local TOP = 20 -- the number and the tag line
local CHEST_GLYPH = "▣"
local FLAME_ART = UiArt.hudIcon("streak") -- R02b: the flame is a picture (a plain "▲" until it loads)
local WEEKS = LoginReward.FIELDS // LoginReward.DAYS

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		Size = UDim2.new(1, 0, 0, 20),
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

-- The cell's value line: the chest, the gold, or the count of its first item.
local function valueOf(contents: LoginReward.Contents): (string?, string)
	if contents.chest then
		return "login.cell.chest", ""
	elseif contents.gold > 0 then
		return nil, Format.number(contents.gold)
	end
	local first = contents.items[1]
	return nil, if first then `×{first.n}` else ""
end

-- The milestone's tag key ("+ tytuł", "+ ślad", "+ wygląd").
local function tagKey(field: number): string?
	local m = LoginReward.milestone(field)
	return if m then `login.tag.{m.tag}` else nil
end

-- One field: number, tag / ✓ / DZIŚ, the icons, the value.
local function cell(
	scope: Scope,
	field: number,
	contents: LoginReward.Contents,
	cosmetic: string?,
	status: Fusion.UsedAs<LoginReward.Status>,
	pulse: Fusion.UsedAs<boolean>
): Instance
	local isToday = scope:Computed(function(use): boolean
		return use(status).day == field
	end)
	local done = scope:Computed(function(use): boolean
		local s = use(status)
		return field < s.day or (field == s.day and s.claimedToday)
	end)
	local milestone = contents.chest or LoginReward.milestone(field) ~= nil
	-- the icons: gold (when the field has it), the first item's slot (its tooltip), or the chest / the cosmetic glyph
	local icons: { Instance } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 4),
		}),
	}
	local cosmeticDef = if cosmetic then Cosmetics.get(cosmetic) else nil
	if contents.chest then
		local look = if field == LoginReward.FIELDS then cosmeticDef else nil
		-- on a light disc for the last field: a dark cosmetic ("Cień") vanished on the board
		table.insert(
			icons,
			scope:New("Frame")({
				Name = "Chest",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(ICON, ICON),
				BackgroundColor3 = Theme.Brass.Bright,
				BackgroundTransparency = if look then 0.35 else 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					ArtIcon(scope, {
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = if look then UDim2.fromScale(0.84, 0.84) else UDim2.fromScale(1, 1),
						Key = if look then UiArt.cosmetic(look.id) else UiArt.hudIcon("login"),
						Glyph = if look then look.icon else CHEST_GLYPH,
						GlyphColor = if look then Theme.Paper.Surface else Theme.Brass.Bright,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
					}),
				},
			})
		)
	else
		if contents.gold > 0 then
			table.insert(
				icons,
				CurrencyIcon(scope, { Currency = "gold", Size = UDim2.fromOffset(28, 28), LayoutOrder = 1 })
			)
		end
		local first = contents.items[1]
		if first then
			table.insert(
				icons,
				ItemSlot(scope, {
					SlotId = `view:login:{field}`,
					Item = ItemRoll.makeStack(first.id, first.n, `login:{field}`),
					Size = ICON,
					LayoutOrder = 2,
					TooltipCtx = { hints = false, merchantOpen = false },
				})
			)
		end
	end
	local valueKey, valueText = valueOf(contents)
	local tag = tagKey(field)
	return scope:New("Frame")({
		Name = `Field{field}`,
		LayoutOrder = field,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(isToday) then Theme.Paper.Raised else Theme.Paper.Surface
		end),
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(done) and not use(isToday) then 0.55 else 0.05
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				-- start-R02 (audit "start_wow" P6): the chests (milestone fields 7/14/21/28) are the goals, framed in brass from day 1
				Color = scope:Computed(function(use): Color3
					if use(isToday) then
						return Theme.Brass.Bright
					end
					return if milestone then Theme.Brass.Frame else Theme.Paper.Rule
				end),
				Thickness = scope:Tween(
					scope:Computed(function(use): number
						if not use(isToday) then
							return if milestone then Theme.Stroke.Normal else Theme.Stroke.Thin
						end
						return if use(pulse) then 6 else Theme.Stroke.Thick
					end),
					Theme.Anim.Slow
				),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 4),
				PaddingBottom = UDim.new(0, 4),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 6),
			}),
			-- top line: the number left, the state or the milestone's tag right
			label(scope, {
				Name = "Number",
				Size = UDim2.fromOffset(28, TOP),
				Text = tostring(field),
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(isToday) then Theme.Paper.Heading else Theme.Paper.TextMuted
				end),
			}),
			label(scope, {
				Name = "State",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(1, -30, 0, TOP),
				TextXAlignment = Enum.TextXAlignment.Right,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				Text = scope:Computed(function(use): string
					if use(done) then
						return "✓"
					elseif use(isToday) then
						return Text.get(use, "login.today")
					end
					return if tag then Text.get(use, tag) else ""
				end),
				TextColor3 = scope:Computed(function(use): Color3
					if use(done) then
						return Theme.Paper.Success
					end
					return if use(isToday) then Theme.Paper.Heading else Theme.Brass.Bright
				end),
			}),
			scope:New("Frame")({
				Name = "Icons",
				Position = UDim2.fromOffset(0, TOP),
				Size = UDim2.new(1, 0, 1, -(TOP + VALUE)),
				BackgroundTransparency = 1,
				[Children] = icons,
			}),
			label(scope, {
				Name = "Value",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, VALUE),
				TextXAlignment = Enum.TextXAlignment.Center,
				FontFace = Theme.Fonts.BodyBold,
				Text = if valueKey then Text.T(scope, valueKey) else valueText,
				TextColor3 = if milestone then Theme.Paper.Heading else Theme.Paper.Text,
			}),
		},
	})
end

local function LoginRewardWindow(scope: Scope, props: Props): Window.Parts
	local login = State.Value({ "account", "login" })
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local name = State.Value({ "character", "name" })
	local compact = PhoneLayout.Compact

	-- The clock (every second): only texts and the status change, nothing is rebuilt.
	local now = scope:Value(Clock.now())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				now:set(Clock.now())
			end
		end
	end)

	local state = scope:Computed(function(use): LoginReward.State
		return LoginReward.sanitize(use(login))
	end)
	local status = scope:Computed(function(use): LoginReward.Status
		return LoginReward.status(use(state), Time.dayNumber(use(now)))
	end)
	local cycle = scope:Computed(function(use): number
		return use(status).cycle
	end)
	local busy = scope:Value(false)
	local pulse = scope:Value(false)
	local result = scope:Value(nil :: Result?)
	-- the phone's week: today's first, then ◀ ▶
	local week = scope:Value(LoginReward.weekOf(Fusion.peek(status).day))

	local function claim()
		if Fusion.peek(busy) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local got = props.Claim()
			busy:set(false)
			if not got then
				return
			end
			result:set(got)
			pulse:set(true)
			task.delay(0.45, function()
				if alive then
					pulse:set(false)
				end
			end)
		end)
	end

	-- Cells: rebuilt only when the level, the class, the calendar's cycle, the flame or the phone's week changes.
	local cells = scope:Computed(function(use, s: Scope): { Instance }
		local L = use(level)
		local c = use(classId)
		local lvl = if type(L) == "number" then L else 1
		local class = if type(c) == "string" then c else ""
		local pct = use(props.Flame).pct
		local cyc = use(cycle)
		local from, to = 1, LoginReward.FIELDS
		if use(compact) then
			local w = use(week)
			from, to = (w - 1) * LoginReward.DAYS + 1, w * LoginReward.DAYS
		end
		local list = {}
		for field = from, to do
			local contents = LoginReward.contents(field, lvl, class, pct)
			table.insert(list, cell(s, field, contents, LoginReward.cosmeticPlanned(field, cyc), status, pulse))
		end
		return list
	end)

	local flameText = scope:Computed(function(use): string
		local f = use(props.Flame)
		return Text.get(use, "login.flame", { n = f.count })
	end)

	-- the calm note fills the room between the day and the flame (and gives way first)
	local note = label(scope, {
		Name = "Note",
		LayoutOrder = 2,
		Size = UDim2.fromOffset(0, HEADER),
		Text = Text.T(scope, "login.keeps"),
		TextColor3 = Theme.Paper.TextMuted,
		Visible = scope:Computed(function(use): boolean
			return not use(compact)
		end),
	})
	scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill, Parent = note })

	local header = scope:New("Frame")({
		Name = "Header",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, HEADER),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
			}),
			label(scope, {
				Name = "Day",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(0, HEADER),
				AutomaticSize = Enum.AutomaticSize.X,
				TextTruncate = Enum.TextTruncate.None,
				Text = scope:Computed(function(use): string
					return Text.get(use, "login.streak", { day = use(status).day, total = LoginReward.FIELDS })
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
			}),
			note,
			ArtIcon(scope, {
				Name = "FlameIcon",
				LayoutOrder = 3,
				Key = FLAME_ART,
				Glyph = "▲",
				GlyphColor = Theme.Brass.Bright,
				Size = UDim2.fromOffset(HEADER - 6, HEADER - 6),
				ScaleType = Enum.ScaleType.Fit,
				Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
				Visible = scope:Computed(function(use): boolean
					return use(props.Flame).count > 0
				end),
			}),
			label(scope, {
				Name = "Flame",
				LayoutOrder = 4,
				Size = UDim2.fromOffset(0, HEADER),
				AutomaticSize = Enum.AutomaticSize.X, -- the words stand right after their flame
				TextTruncate = Enum.TextTruncate.None,
				Text = flameText,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(props.Flame).pct > 0 then Theme.Brass.Bright else Theme.Paper.TextMuted
				end),
				Visible = scope:Computed(function(use): boolean
					return use(props.Flame).count > 0
				end),
			}),
			InfoTip.new(scope, {
				LayoutOrder = 5,
				Text = Text.T(scope, "login.flame.info", LoginReward.flameArgs()),
			}),
		},
	})

	-- Phone: the week's switch.
	local weekBar = scope:New("Frame")({
		Name = "Week",
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		Visible = compact,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			Button(scope, {
				Name = "Prev",
				LayoutOrder = 1,
				Text = "◀",
				Variant = "secondary",
				Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
				Disabled = scope:Computed(function(use): boolean
					return use(week) <= 1
				end),
				OnClick = function()
					week:set(math.max(1, Fusion.peek(week) - 1))
				end,
			}),
			label(scope, {
				LayoutOrder = 2,
				Size = UDim2.fromOffset(160, Theme.Size.MinTouch),
				TextXAlignment = Enum.TextXAlignment.Center,
				FontFace = Theme.Fonts.BodyBold,
				Text = scope:Computed(function(use): string
					return Text.get(use, "login.week", { n = use(week), total = WEEKS })
				end),
			}),
			Button(scope, {
				Name = "Next",
				LayoutOrder = 3,
				Text = "▶",
				Variant = "secondary",
				Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
				Disabled = scope:Computed(function(use): boolean
					return use(week) >= WEEKS
				end),
				OnClick = function()
					week:set(math.min(WEEKS, Fusion.peek(week) + 1))
				end,
			}),
		},
	})

	local grid = scope:New("Frame")({
		Name = "Fields",
		LayoutOrder = 4,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIGridLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				CellPadding = UDim2.fromOffset(CELL_GAP, CELL_GAP),
				CellSize = scope:Computed(function(use): UDim2
					if use(compact) then
						return UDim2.new(1 / LoginReward.DAYS, -CELL_GAP, 0, CELL_HEIGHT_PHONE)
					end
					return UDim2.new(1 / LoginReward.DAYS, -CELL_GAP, 0, CELL_HEIGHT)
				end),
			}),
			cells :: any,
		},
	})

	-- What came (after a claim in this window): gold, the items with their tooltips, the cosmetic.
	local received = scope:Computed(function(use, s: Scope): Instance?
		local got = use(result)
		if not got then
			return nil
		end
		local cosmeticDef = if got.cosmetic then Cosmetics.get(got.cosmetic) else nil
		local slots: { Instance } = {}
		for i, item in got.items do
			table.insert(
				slots,
				ItemSlot(s, {
					SlotId = `view:login:got:{i}`,
					Item = item,
					Size = ICON,
					LayoutOrder = 2 + i,
					TooltipCtx = { hints = false, merchantOpen = false },
				})
			)
		end
		return s:New("Frame")({
			Name = "Received",
			LayoutOrder = 3,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
				}),
				label(s, {
					LayoutOrder = 1,
					Size = UDim2.fromOffset(0, ICON),
					AutomaticSize = Enum.AutomaticSize.X,
					TextTruncate = Enum.TextTruncate.None,
					Text = Text.T(s, if got.mailed then "login.mailed" else "login.got"),
					FontFace = Theme.Fonts.BodyBold,
					TextColor3 = if got.mailed then Theme.Paper.Warning else Theme.Paper.Heading,
				}),
				if got.gold > 0
					then s:New("Frame")({
						Name = "Gold",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(0, ICON),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 4),
							}),
							CurrencyIcon(s, { Currency = "gold", Size = UDim2.fromOffset(20, 20), LayoutOrder = 1 }),
							label(s, {
								LayoutOrder = 2,
								Size = UDim2.fromOffset(0, 20),
								AutomaticSize = Enum.AutomaticSize.X,
								TextTruncate = Enum.TextTruncate.None,
								Text = Format.number(got.gold),
								FontFace = Theme.Fonts.BodyBold,
							}),
						},
					})
					else nil :: any,
				if cosmeticDef
					then label(s, {
						Name = "Cosmetic",
						LayoutOrder = 100,
						Size = UDim2.fromOffset(0, ICON),
						AutomaticSize = Enum.AutomaticSize.X,
						TextTruncate = Enum.TextTruncate.None,
						Text = Text.T(s, "quest.reward.cosmetic", { name = Text.T(s, cosmeticDef.nameKey) }),
						FontFace = Theme.Fonts.BodyBold,
						TextColor3 = Theme.Brass.Bright,
					})
					else nil :: any,
				slots :: any,
			},
		})
	end)

	local claimable = scope:Computed(function(use): boolean
		return use(status).claimable
	end)

	local classNow = scope:Computed(function(use): string
		local c = use(classId)
		local class = if type(c) == "string" then Classes.get(c) else nil
		return if class then Text.get(use, class.nameKey) else ""
	end)

	-- The footer's two lines left of "Odbierz": today (and the flame) over the next chest and the calendar's cosmetic
	-- (its "i": what a chest holds and who claims); once claimed, tomorrow's field over the countdown.
	local lines = scope:New("Frame")({
		Name = "Status",
		LayoutOrder = 1,
		Size = UDim2.fromScale(0, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
			}),
			label(scope, {
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 24),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				Text = scope:Computed(function(use): string
					local s = use(status)
					if s.claimedToday then
						return Text.get(use, "login.claimed", { next = s.nextDay })
					end
					local f = use(props.Flame)
					if f.pct > 0 then
						return Text.get(use, "login.todayFlame", { day = s.day, pct = f.pct })
					end
					return Text.get(use, "login.todayLine", { day = s.day })
				end),
			}),
			scope:New("Frame")({
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 4),
					}),
					label(scope, {
						LayoutOrder = 1,
						Size = UDim2.new(1, -28, 0, 22),
						TextColor3 = Theme.Paper.TextMuted,
						Text = scope:Computed(function(use): string
							local s = use(status)
							if s.claimedToday then
								local left = Time.format(Time.remaining(Time.nextDayAt(use(now)), use(now)))
								return Text.get(use, "login.timer", { time = left })
							end
							local chest = LoginReward.toChest(s.day)
							local chestText = if chest == 0
								then Text.get(use, "login.chestToday")
								else Text.get(use, "login.chestIn", { n = chest })
							local id = LoginReward.cosmeticPlanned(LoginReward.FIELDS, s.cycle)
							local def = if id then Cosmetics.get(id) else nil
							if not def then
								return chestText
							end
							local look = Text.get(use, "login.lookAt", {
								name = Text.get(use, def.nameKey),
								day = LoginReward.FIELDS,
							})
							return `{chestText} · {look}`
						end),
					}),
					InfoTip.new(scope, {
						LayoutOrder = 2,
						Text = scope:Computed(function(use): string
							local L = use(level)
							local chest = Text.get(use, "login.chest", { class = use(classNow) })
							local who = Text.get(use, "login.claimFor", {
								name = use(name) or "",
								level = if type(L) == "number" then L else 1,
							})
							return `{chest} {who}`
						end),
					}),
				},
			}),
		},
	})

	return {
		Scroll = true,
		Content = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			header,
			weekBar,
			received :: any,
			grid,
		},
		Footer = {
			lines,
			Button(scope, {
				Name = "Claim",
				LayoutOrder = 2,
				Text = Text.T(scope, "login.claim"),
				Variant = "primary",
				Size = UDim2.fromOffset(220, Theme.Size.ButtonHeight),
				Disabled = busy,
				Visible = claimable,
				OnClick = claim,
			}),
		},
	}
end

return LoginRewardWindow
