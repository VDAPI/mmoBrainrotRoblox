--!strict
-- start-R02 (audit "start_godzina" P4 + makieta_1, "start_wow" P3/P6, "start_systemy" P2/P6/P7; owner 2026-12-15:
-- "jedna karta awansu zamiast 4-6 toastów"): one iron card at the top of the screen for a level up, instead of the
-- toasts "Poziom N", "+1 punkt kierunku", "+N pkt umiejętności", "Prezent za poz." and the unlock toasts. It shows
-- "Poziom N", a row of chips (stat points, path points, skill points, the level's gift, each unlock with its icon),
-- "Rozdaj ▸" (the backpack while stat points wait, else the skills) and one line: tomorrow's login day at level 5
-- (P6), else what the next two levels bring (P6 "Wkrótce"); the full texts wait under its (i). It stands
-- NoticeQueue.SECONDS.levelUp in the banner's place (Logic/NoticeQueue `levelUp`: never held by a fight, nothing over
-- the middle of the screen) and folds up before it goes. The pillar of light and the fanfare stay (EffectsController).
-- The gift comes from the server as a toast right after LevelUp (TutorialService.TryGifts): NotificationController
-- hands it here first (`absorb`), so it lands on the card as a chip instead of its own toast.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Button = require(script.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Components.InfoTip)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local NoticeQueue = require(ReplicatedStorage.Shared.Logic.NoticeQueue)
local Notify = require(script.Parent.Notify)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local State = require(script.Parent.State)
local StatsJump = require(script.Parent.StatsJump)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)
local NpcQuests = require(script.Parent.NpcQuests)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Unlocks = require(ReplicatedStorage.Shared.Logic.Unlocks)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local IconLabel = require(script.Parent.Components.IconLabel)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Info = {
	level: number,
	from: number,
	stat: number,
	path: number,
	skill: number,
}

-- `art`: R02b picture over `big` (its plain stand-in); `n`: a count next to the picture (path and skill points)
type Chip = { big: string, caption: string, accent: boolean, art: string?, n: number? }

local LevelUpCard = {}

-- R02b (owner: no colour emoji): the gift chip's picture (a plain "▣" until the sheet loads)
local GIFT_ART = UiArt.hudIcon("gift")

-- The card's size: PC (in the top band) and a phone's one line.
LevelUpCard.W = 500
LevelUpCard.H = 168
LevelUpCard.PHONE_H = 58
-- The level at which the card says what tomorrow brings (audit "start_wow" P6).
LevelUpCard.TOMORROW_LEVEL = 5
-- The card names what the next levels bring when it is at most this many levels away.
LevelUpCard.SOON = 2
-- A gift toast this many seconds after the level up still lands on its card.
local ABSORB = 6
local CHIP_W = 78
local CHIPS_MAX = 5
local PHONE_ICON = 22 -- a chip's picture on a phone's one line
-- The card folds (its chips go) this long before it leaves.
local FOLD = 0.7

local opener: ((id: string) -> ())? = nil

type Live = {
	level: number,
	from: number,
	at: number,
	chips: Fusion.Value<{ Chip }>,
	details: Fusion.Value<{ string }>,
	handle: Notify.Handle?,
}
local current: Live? = nil
local scope = Fusion.scoped(Fusion)

-- UnlockController hands over the window opener ("Rozdaj ▸").
function LevelUpCard.SetOpen(open: (id: string) -> ())
	opener = open
end

local function chipsOf(info: Info): ({ Chip }, { string })
	local chips: { Chip } = {}
	local details: { string } = {}
	if info.stat > 0 then
		table.insert(chips, { big = `+{info.stat}`, caption = Text.now("levelup.stat"), accent = false })
		table.insert(details, Text.now("levelup.d.stat", { n = info.stat }))
	end
	-- (2026-12-28: no chip before the directions open: the window has nothing to spend it on yet)
	if info.path > 0 and info.level >= Unlocks.levelOf("paths") then
		local class = State.Get({ "character", "class" })
		local soon = type(class) == "string" and not Paths.classHasPaths(class)
		table.insert(chips, {
			big = "★",
			art = UiArt.hudIcon("star"),
			n = info.path,
			caption = Text.now("levelup.path"),
			accent = false,
		})
		table.insert(details, Text.now(if soon then "levelup.d.pathSoon" else "levelup.d.path", { n = info.path }))
	end
	if info.skill > 0 then
		table.insert(chips, {
			big = "◆",
			art = UiArt.hudIcon("skills"),
			n = info.skill,
			caption = Text.now("levelup.skill"),
			accent = false,
		})
		table.insert(details, Text.now("levelup.d.skill", { n = info.skill }))
	end
	for _, e in Unlocks.crossed(info.from, info.level) do
		local name = Text.now(e.nameKey)
		table.insert(chips, {
			big = e.icon,
			art = if e.art then UiArt.hudIcon(e.art) else nil,
			caption = if e.warn then Text.now("levelup.warn") else name,
			accent = true,
		})
		table.insert(
			details,
			if e.warn
				then Text.now(e.textKey, { level = e.level + 1 })
				else Text.now("levelup.d.unlock", { name = name })
		)
	end
	return chips, details
end

-- The card's one line: tomorrow's login day at TOMORROW_LEVEL, else what the next SOON levels bring.
local function lineOf(level: number): string?
	if level == LevelUpCard.TOMORROW_LEVEL then
		local raw = State.Get({ "account", "login" })
		local day = 2
		if raw ~= nil then
			local status = LoginReward.status(LoginReward.sanitize(raw), Time.dayNumber(Clock.now()))
			day = if status.claimedToday then status.nextDay else status.day
		end
		return Text.now("levelup.tomorrow", { day = day, level = Unlocks.levelOf("dungeon") })
	end
	local nextUp = Unlocks.nextReward(level, {})
	if nextUp == nil or #nextUp.ids == 0 or nextUp.level - level > LevelUpCard.SOON then
		return nil
	end
	local names: { string } = {}
	for _, id in nextUp.ids do
		local e = Unlocks.get(id)
		if e then
			table.insert(names, Text.now(e.nameKey))
		end
	end
	local what = table.concat(names, Text.now("levelup.and"))
	return if nextUp.level - level == 1
		then Text.now("levelup.soon1", { what = what })
		else Text.now("levelup.soon", { n = nextUp.level - level, what = what })
end

-- The chip's picture (or its plain sign) with the count after it; a plain count ("+3") is text only.
local function chipFace(s: Scope, chip: Chip, color: Color3, side: number, textSize: number): Instance
	local font = if side > 26 then Theme.Fonts.Display else Theme.Fonts.BodyBold
	if not chip.art then
		return s:New("TextLabel")({
			Name = "Big",
			Size = UDim2.fromOffset(0, side),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = chip.big,
			FontFace = font,
			TextSize = textSize,
			TextColor3 = color,
		})
	end
	return IconLabel(s, {
		Name = "Big",
		Key = chip.art,
		Glyph = chip.big,
		Text = if chip.n then tostring(chip.n) else "",
		Color = color,
		Icon = side,
		Gap = if chip.n then 4 else 0,
		Font = font,
		TextSize = textSize,
	})
end

local function chipView(s: Scope, chip: Chip, order: number, phone: boolean): Instance
	local color = if chip.accent then Theme.Brass.Bright else Theme.Iron.Heading
	if phone then
		return s:New("Frame")({
			Name = "Chip",
			LayoutOrder = order,
			Size = UDim2.fromOffset(0, 32),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
				}),
				chipFace(s, chip, color, PHONE_ICON, Theme.TextSize.Body),
			},
		})
	end
	return s:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = UDim2.fromOffset(CHIP_W, 58),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.2,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if chip.accent then Theme.Brass.Bright else Theme.Brass.Frame,
				Thickness = Theme.Stroke.Thin,
			}),
			s:New("Frame")({
				Name = "Face",
				Size = UDim2.new(1, 0, 0, 32),
				Position = UDim2.fromOffset(0, 3),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
					}),
					chipFace(s, chip, color, 32, Theme.TextSize.Large),
				},
			}),
			s:New("TextLabel")({
				Name = "Caption",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 2, 1, -3),
				Size = UDim2.new(1, -4, 0, 18),
				BackgroundTransparency = 1,
				Text = chip.caption,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Text,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The chips to draw: at most CHIPS_MAX (the last one says how many more).
local function shownChips(chips: { Chip }): { Chip }
	if #chips <= CHIPS_MAX then
		return chips
	end
	local out = table.move(chips, 1, CHIPS_MAX - 1, 1, {})
	table.insert(out, { big = `+{#chips - CHIPS_MAX + 1}`, caption = Text.now("levelup.more"), accent = true })
	return out
end

local function spendTarget(info: Info): string?
	local points = State.Get({ "character", "statPoints" })
	if info.stat > 0 and type(points) == "number" and points > 0 then
		return "inventory"
	end
	if info.skill > 0 or info.path > 0 then
		return "skills"
	end
	return nil
end

local function build(live: Live, info: Info, line: string?)
	return function(s: Scope, note: Notify.Live): Instance
		local phone = note.phone
		local target = spendTarget(info)
		local fold = s:Value(false)
		local row = s:Computed(function(use, inner: Scope): { Instance }
			local list: { Instance } = {}
			for i, chip in shownChips(use(live.chips)) do
				table.insert(list, chipView(inner, chip, i, phone))
			end
			return list
		end)
		local spend: Instance? = if target
			then Button(s, {
				Name = "Spend",
				Surface = "iron",
				LayoutOrder = 1,
				Text = Text.now("levelup.spend"),
				Variant = "primary",
				Size = UDim2.fromOffset(if phone then 96 else 128, Theme.Size.MinTouch),
				TextSize = Theme.TextSize.Small,
				OnClick = function()
					note.close()
					if target == "inventory" then
						-- AUD-postac2 (audyt postac-okno P8): the window opens on its statistics, unfolded
						StatsJump.request()
					end
					local open = opener
					if open and target then
						open(target)
					end
				end,
			})
			else nil
		local tip = InfoTip.new(s, {
			Surface = "iron",
			LayoutOrder = 3,
			Text = s:Computed(function(use): string
				return table.concat(use(live.details), "\n")
			end),
		})
		local title = s:New("TextLabel")({
			Name = "Title",
			LayoutOrder = 0,
			Size = if phone then UDim2.fromOffset(0, 32) else UDim2.new(1, 0, 0, 36),
			AutomaticSize = if phone then Enum.AutomaticSize.X else Enum.AutomaticSize.None,
			BackgroundTransparency = 1,
			Text = Text.now("levelup.title", { level = info.level }),
			FontFace = Theme.Fonts.Display,
			TextSize = if phone then Theme.TextSize.Large else Theme.TextSize.Title,
			TextColor3 = Theme.Brass.Bright,
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = 0.4,
		})
		local scale = s:New("UIScale")({ Scale = 0.86 })
		local root: Instance
		if phone then
			-- one line: "Poziom N", the chips' glyphs, "Rozdaj ▸" and (i)
			root = s:New("Frame")({
				Name = "LevelUp",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Active = true,
				[Children] = {
					scale,
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({ Color = Theme.Brass.Bright, Thickness = Theme.Stroke.Normal }),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Small),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					title,
					s:New("Frame")({
						Name = "Chips",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(0, 32),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 6),
							}),
							row :: any,
						},
					}),
					tip,
					(if spend then { spend } else {}) :: any,
				},
			})
		else
			local bottom: { Instance } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
				}),
				tip,
			}
			if spend then
				table.insert(bottom, spend)
			end
			if line then
				table.insert(
					bottom,
					s:New("TextLabel")({
						Name = "Line",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(0, Theme.Size.MinTouch),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = line,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
					})
				)
			end
			root = s:New("Frame")({
				Name = "LevelUp",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Active = true,
				[Children] = {
					scale,
					s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Bright,
						Thickness = Theme.Stroke.Thick,
					}),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					s:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, 6),
					}),
					title,
					s:New("Frame")({
						Name = "Chips",
						LayoutOrder = 1,
						Size = s:Computed(function(use): UDim2
							return UDim2.new(1, 0, 0, if use(fold) then 0 else 58)
						end),
						BackgroundTransparency = 1,
						ClipsDescendants = true,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 6),
							}),
							row :: any,
						},
					}),
					s:New("Frame")({
						Name = "Bottom",
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
						BackgroundTransparency = 1,
						Visible = s:Computed(function(use): boolean
							return not use(fold)
						end),
						[Children] = bottom,
					}),
				},
			})
		end
		-- the moment: the card springs open, and folds to its title before it goes
		task.defer(function()
			if scale.Parent then
				TweenService
					:Create(scale, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
					:Play()
			end
		end)
		task.delay(math.max(0, NoticeQueue.SECONDS.levelUp - FOLD), function()
			if root.Parent and not phone then
				fold:set(true)
			end
		end)
		return root
	end
end

-- A local level up: the card (one per level up; a second one while the first shows takes its place).
function LevelUpCard.show(info: Info)
	local chips, details = chipsOf(info)
	local live: Live = {
		level = info.level,
		from = info.from,
		at = os.clock(),
		chips = scope:Value(chips),
		details = scope:Value(details),
		handle = nil,
	}
	local old = current
	if old and old.handle then
		old.handle.close()
	end
	current = live
	local line = lineOf(info.level)
	-- owner 2026-12-29: the level of a hand-in lay over its reward in the conversation; it comes once that closes
	local talking = Fusion.peek(NpcQuests.Talking)
	live.handle = Notify.push({
		class = "levelUp",
		windowWaits = talking,
		wait = if talking then math.huge else nil,
		text = Text.now("levelup.title", { level = info.level }),
		w = LevelUpCard.W,
		height = function(phone: boolean): number
			return if phone then LevelUpCard.PHONE_H else LevelUpCard.H
		end,
		build = build(live, info, line),
	})
end

-- A server toast (NotificationController): the gift of the level up the card shows lands on it as a chip; true when
-- it was taken (no toast then).
function LevelUpCard.absorb(key: string, args: { [string]: any }?): boolean
	if key ~= "tutorial.gift" and key ~= "tutorial.giftMailed" then
		return false
	end
	local live = current
	local handle = live and live.handle
	if not live or not handle or not handle.alive() or os.clock() - live.at > ABSORB then
		return false
	end
	local level = args and tonumber(args.level)
	if level == nil or level <= live.from or level > live.level then
		return false
	end
	local chips = table.clone(Fusion.peek(live.chips))
	local details = table.clone(Fusion.peek(live.details))
	local mailed = key == "tutorial.giftMailed"
	local hasGift = false
	for _, chip in chips do
		hasGift = hasGift or chip.art == GIFT_ART
	end
	if not hasGift then
		-- the gift goes before the unlocks (after the points)
		local at = #chips + 1
		for i, chip in chips do
			if chip.accent then
				at = i
				break
			end
		end
		table.insert(chips, at, {
			big = "▣",
			art = GIFT_ART,
			caption = Text.now(if mailed then "levelup.giftMail" else "levelup.gift"),
			accent = false,
		})
	end
	table.insert(
		details,
		if mailed
			then Text.now("levelup.d.giftMail")
			else Text.now("levelup.d.gift", { n = args and args.n or 1, item = args and args.item or "" })
	)
	live.chips:set(chips)
	live.details:set(details)
	return true
end

return LevelUpCard
