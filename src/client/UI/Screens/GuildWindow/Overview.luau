--!strict
-- Guild window, "Overview" tab. Audit R01 (guild window P1, owner 2026-12-15): "what the guild does today". On top the
-- banner, "[TAG] Name" with an "i" (leader, founding date), the "Guild chat" button (P7), the level with its EXP bar
-- and one line "members · online". Under it three tiles: the week's goals (three small bars and "Take ◆" right here),
-- the player's own guild EXP (this week, today against the daily cap) and "Active now" (one small badge per bonus:
-- skills, running feasts with their time left, the rally; their full lines behind the tile's "i", UI/GuildText). Then
-- the message of the day (editable with the right) and the guild log (S159g; newest first). The treasury stands only
-- in the Bank tab.
-- Owner 2026-11-10 (UI plan E): the guild log (every entry) is a Section folded by default (guildLog, saved on the
-- account), so the overview ends with its title.
-- Review 2026-11-11 ("Edytuj" 36 high on touch): the button is a whole touch target on touch and 40 on PC, and the
-- message starts under it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Common = require(script.Parent.Common)
local Device = require(script.Parent.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildBonus = require(ReplicatedStorage.Shared.Logic.GuildBonus)
local GuildProgress = require(ReplicatedStorage.Shared.Logic.GuildProgress)
local GuildProgressData = require(ReplicatedStorage.Shared.Data.GuildProgress)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local GuildText = require(script.Parent.Parent.Parent.GuildText)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local MenuAttention = require(script.Parent.Parent.Parent.MenuAttention)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, Out = Fusion.Children, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

local Rules = GuildProgressData.Rules

local HEADER = 92 -- the banner and the three lines beside it
local TILE = 176 -- the least height of a tile
local TILE_GAP = 10
local TILE_PAD = 12
local NARROW = 620 -- under this page width (virtual px) the tiles stand one under another
local CHAT_W = 168 -- the "Guild chat" button
local CHIP_H = 28

-- One localized line of the guild log (Logic/Guild.LogEntry).
local function logLine(use: Fusion.Use, entry: any): string
	local args: { [string]: any } = { name = entry.n or "?", amount = Format.number(tonumber(entry.a) or 0) }
	if entry.k == "put" or entry.k == "take" then
		local colour = Theme.hex(ItemText.rarityName(entry.r or 1, "paper"))
		local count = if (tonumber(entry.a) or 1) > 1 then ` ×{entry.a}` else ""
		args.item = `<font color="{colour}">{ItemText.get(use, entry.i or "")}</font>{count}`
	elseif entry.k == "upgrade" then
		local def = GuildSkills.get(entry.x or "")
		args.skill = if def then Text.get(use, def.nameKey) else tostring(entry.x)
		args.level = entry.a
	elseif entry.k == "feast" then
		local def = GuildSkills.feastById[entry.x or ""]
		args.feast = if def then Text.get(use, def.nameKey) else tostring(entry.x)
	elseif entry.k == "goal" then
		local def = GuildProgressData.goalById[entry.x or ""]
		args.goal = if def then Text.get(use, def.nameKey) else tostring(entry.x)
	elseif entry.k == "rank" then
		args.rank = Text.get(use, `guild.rank.{entry.x}`)
	elseif entry.k == "level" then
		args.level = entry.a
	end
	local text = Text.get(use, `guild.log.{entry.k}`, args)
	if entry.w then
		text = `<font color="{Theme.hex(Theme.Paper.Danger)}">{text}</font>` -- 2026-12-15 (skarbiec P5): a big withdrawal
	end
	return `<font color="{Theme.hex(Theme.Paper.TextMuted)}">{Common.stamp(tonumber(entry.t) or 0)}</font>  {text}`
end

-- A tile of the "today" row: a raised panel with padding and a vertical list (`children` after the layout).
local function tile(scope: Scope, order: number, size: Fusion.UsedAs<UDim2>, children: { any }): Instance
	return scope:New("Frame")({
		Name = `Tile{order}`,
		LayoutOrder = order,
		Size = size,
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Transparency = 0.3 }),
			scope:New("UISizeConstraint")({ MinSize = Vector2.new(0, TILE) }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, TILE_PAD),
				PaddingLeft = UDim.new(0, TILE_PAD),
				PaddingRight = UDim.new(0, TILE_PAD),
			}),
			Common.list(scope, 6),
			children :: any,
		},
	})
end

type LabelProps = { font: Font?, size: number?, color: Fusion.UsedAs<Color3>?, height: number? }

-- A one-line label of a tile.
local function label(scope: Scope, order: number, text: Fusion.UsedAs<string>, props: LabelProps?): Instance
	local p: LabelProps = props or {}
	return scope:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, p.height or 24),
		BackgroundTransparency = 1,
		RichText = true,
		Text = text,
		FontFace = p.font or Theme.Fonts.Body,
		TextSize = p.size or Theme.TextSize.Small,
		TextColor3 = p.color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

-- One short badge of a running bonus (`part` of Logic/GuildBonus.parts).
local function chipText(use: Fusion.Use, part: GuildBonus.Part): string
	if part.kind == "rally" then
		return Text.get(use, "guild.chip.rally", { exp = part.stats.expBonus or 0 })
	end
	local stat, value = next(part.stats)
	local text = Text.get(use, `guild.chip.{stat}`, { value = value or 0 })
	if part.kind == "feast" then
		return Text.get(use, "guild.chip.feast", { effect = text, time = GuildText.time(use, part.left or 0) })
	end
	return text
end

local function Overview(scope: Scope, showModal: (spec: any) -> (), goTo: (tab: string) -> ()): Instance
	local guild = State.Value({ "guild" })
	local work = State.Value({ "character", "guildWork" })
	local shards = State.Value({ "account", "guildShards" })

	local function field(name: string): Fusion.Computed<any>
		return scope:Computed(function(use): any
			local g = use(guild)
			return if type(g) == "table" then g[name] else nil
		end)
	end

	-- fields read by several labels, made once (not inside other Computeds)
	local guildLevel = field("level")
	local levelInto = field("levelInto")
	local levelNeed = field("levelNeed")
	local motd = field("motd")
	local week = field("week")

	-- the feasts' time left and the end of the week (minutes)
	local now = scope:Value(Clock.now())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 15 then
				accumulator = 0
				now:set(Clock.now())
			end
		end)
	)

	-- "Edytuj", "Czat gildii", "Odbierz": a whole touch target on touch, 40 on PC
	local buttonHeight = scope:Computed(function(use): number
		return if use(Device.Touch) == true then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	end)

	local emblem = scope:Computed(function(use): string -- the emblem's picture
		local g = use(guild)
		local id = if type(g) == "table" and g.banner then g.banner.e else nil
		return UiArt.banner(GuildBanners.emblem(id).id)
	end)
	local colour = scope:Computed(function(use): Color3
		local g = use(guild)
		local id = if type(g) == "table" and g.banner then g.banner.c else nil
		return Theme.tint(GuildBanners.colour(id).hex)
	end)

	-- the page's width (virtual px): three tiles side by side, or one under another when narrow
	local pageSize = scope:Value(Vector2.zero)
	local narrow = scope:Computed(function(use): boolean
		local unit = use(Scale.Value)
		local width = if unit > 0 then use(pageSize).X / unit else 0
		return width > 0 and width < NARROW
	end)
	local tileSize = scope:Computed(function(use): UDim2
		if use(narrow) then
			return UDim2.fromScale(1, 0)
		end
		return UDim2.new(1 / 3, -math.ceil(TILE_GAP * 2 / 3), 0, 0)
	end)

	---------------------------------------------------------------- header
	local about = scope:Computed(function(use): string
		local g = use(guild)
		if type(g) ~= "table" then
			return ""
		end
		local leader = "?"
		for _, member in g.members do
			if member.key == g.leader then
				leader = member.name
			end
		end
		local at = tonumber(g.createdAt)
		return Text.get(use, "guild.overview.about", {
			leader = leader,
			date = if at then os.date("!%d.%m.%Y", at) :: string else "?",
		})
	end)

	local header = scope:New("Frame")({
		Name = "Header",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, HEADER),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Banner",
				Size = UDim2.fromOffset(64, 72),
				BackgroundColor3 = colour,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = 2 }),
					ArtIcon(scope, {
						Name = "Emblem",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(48, 48),
						Key = emblem,
						Glyph = "◆",
						GlyphColor = Theme.Plain,
						GlyphStroke = 0.4,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
					}),
				},
			}),
			InfoLine.new(scope, {
				Name = "Name",
				Position = UDim2.fromOffset(78, 0),
				Size = UDim2.new(1, -(78 + CHAT_W + 8), 0, 40),
				Text = scope:Computed(function(use): string
					local g = use(guild)
					return if type(g) == "table" then `[{g.tag}]  {g.name}` else ""
				end),
				Info = about,
				Font = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Title,
				Color = Theme.Paper.Heading,
			}),
			-- audit R01 P7: the guild's chat channel in one click
			Button(scope, {
				Name = "GuildChat",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(CHAT_W, use(buttonHeight))
				end),
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "guild.chat.button"),
				OnClick = Common.focusChat,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(78, 47),
				Size = UDim2.fromOffset(68, 22),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "guild.overview.level", { level = use(guildLevel) or 1 })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			Bar(scope, {
				Position = UDim2.fromOffset(78 + 72, 52),
				Size = UDim2.new(1, -(78 + 72 + 168), 0, 12),
				Value = scope:Computed(function(use): number
					return use(levelInto) or 0
				end),
				Max = scope:Computed(function(use): number
					return use(levelNeed) or 1
				end),
				Color = Theme.Brass.Frame,
				Surface = "paper",
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 0, 0, 47),
				Size = UDim2.fromOffset(160, 22),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local need = use(levelNeed)
					if type(need) ~= "number" then
						return Text.get(use, "guild.level.max")
					end
					return `{Format.number(use(levelInto) or 0)} / {Format.number(need)}`
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(78, 70),
				Size = UDim2.new(1, -78, 0, 22),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local g = use(guild)
					if type(g) ~= "table" then
						return ""
					end
					local online = 0
					for _, member in g.members do
						if member.online then
							online += 1
						end
					end
					return Text.get(use, "guild.overview.members", {
						n = #g.members,
						limit = g.limit,
						online = `<font color="{Theme.hex(Theme.Paper.Success)}">● {online}</font>`,
					})
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
	---------------------------------------------------------------- tile 1: the week's goals
	local claimable = MenuAttention.GuildClaimable
	local goalRows = {}
	for index = 1, 3 do
		local goal = scope:Computed(function(use): any
			local w = use(week)
			return if type(w) == "table" and type(w.goals) == "table" then w.goals[index] else nil
		end)
		local status = scope:Computed(function(use): string
			return GuildProgress.goalStatus(use(guild), index, use(work), use(shards))
		end)
		goalRows[index] = scope:New("Frame")({
			Name = `Goal{index}`,
			LayoutOrder = 1 + index,
			Size = UDim2.new(1, 0, 0, 24),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(goal) ~= nil
			end),
			[Children] = {
				scope:New("TextLabel")({
					Size = UDim2.new(0.5, -4, 1, 0),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local current = use(goal)
						local def = if current then GuildProgressData.goalById[current.id] else nil
						return if def then Text.get(use, def.nameKey) else ""
					end),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				Bar(scope, {
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.new(0.5, -24, 0, 10),
					Value = scope:Computed(function(use): number
						local current = use(goal)
						return if current then current.n else 0
					end),
					Max = scope:Computed(function(use): number
						local current = use(goal)
						return if current then math.max(1, current.target) else 1
					end),
					Color = scope:Computed(function(use): Color3
						local current = use(goal)
						return if current and current.done then Theme.Paper.Success else Theme.Brass.Frame
					end),
					Surface = "paper",
				}),
				-- the Dragon Currency waits / ✓ taken
				LeadIcon(
					scope,
					scope:New("TextLabel")({
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0, 20, 1, 0),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local s = use(status)
							return if s == "claimed" or s == "account" then "✓" else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Success,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					{
						Currency = "dragon",
						Side = 18,
						Gap = 0,
						Show = scope:Computed(function(use): boolean
							return use(status) == "claim"
						end),
					}
				),
			},
		})
	end
	local goalsTile = tile(scope, 1, tileSize, {
		label(
			scope,
			1,
			scope:Computed(function(use): string
				local w = use(week)
				local number = if type(w) == "table" and w.w then w.w else Time.weekNumber(use(now))
				local d, h = Time.split(math.max(0, Time.weekStart(number + 1) - use(now)))
				local left = Text.get(use, "guild.overview.goals.left", { d = d, h = h })
				return `{Text.get(use, "guild.overview.goals")}  <font color="{Theme.hex(Theme.Paper.TextMuted)}">{left}</font>`
			end),
			{ font = Theme.Fonts.BodyBold, size = Theme.TextSize.Body, color = Theme.Paper.Heading, height = 26 }
		),
		goalRows[1],
		goalRows[2],
		goalRows[3],
		-- "Take ◆" right here (the first goal whose shards wait), else the way to the Goals tab
		Button(scope, {
			Name = "Claim",
			LayoutOrder = 9,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(buttonHeight))
			end),
			TextSize = Theme.TextSize.Small,
			Variant = scope:Computed(function(use): any
				return if #use(claimable) > 0 then "primary" else "secondary"
			end),
			Text = scope:Computed(function(use): string
				if #use(claimable) > 0 then
					return Text.get(use, "guild.goal.claim", { shards = Rules.claimShards })
				end
				return Text.get(use, "guild.overview.goals.more")
			end),
			OnClick = function()
				local list = Fusion.peek(claimable)
				if #list > 0 then
					Common.claimGoal(list[1])
				else
					goTo("goals")
				end
			end,
		}),
	})

	---------------------------------------------------------------- tile 2: the player's own guild EXP
	local mine = scope:Computed(function(use): { week: number, today: number }
		local w, done = use(week), use(work)
		local day = Time.dayNumber(use(now))
		return {
			week = if type(w) == "table" then tonumber(w.mine) or 0 else 0,
			today = if type(done) == "table" and done.day == day then tonumber(done.today) or 0 else 0,
		}
	end)
	local mineTile = tile(scope, 2, tileSize, {
		InfoLine.new(scope, {
			LayoutOrder = 1,
			Text = Text.T(scope, "guild.overview.mine"),
			Info = Text.T(scope, "guild.overview.mine.info", { cap = Rules.dailyCap, min = Rules.claimMin }),
			Font = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.Heading,
		}),
		label(
			scope,
			2,
			scope:Computed(function(use): string
				return Text.get(use, "guild.overview.mine.week", { n = Format.number(use(mine).week) })
			end),
			{ font = Theme.Fonts.Display, size = Theme.TextSize.Title, height = 36 }
		),
		label(
			scope,
			3,
			scope:Computed(function(use): string
				return Text.get(use, "guild.overview.mine.today", {
					today = Format.number(use(mine).today),
					cap = Format.number(Rules.dailyCap),
				})
			end),
			{ color = Theme.Paper.TextMuted, height = 22 }
		),
		Bar(scope, {
			LayoutOrder = 4,
			Size = UDim2.new(1, 0, 0, 10),
			Value = scope:Computed(function(use): number
				return use(mine).today
			end),
			Max = Rules.dailyCap,
			Color = Theme.Brass.Frame,
			Surface = "paper",
		}),
		-- the least guild EXP of the week behind a goal's Dragon Shards, while it is missing
		label(
			scope,
			5,
			scope:Computed(function(use): string
				local left = Rules.claimMin - use(mine).week
				return if left > 0 then Text.get(use, "guild.overview.mine.need", { n = Format.number(left) }) else ""
			end),
			{ color = Theme.Paper.TextMuted, height = 22 }
		),
	})

	---------------------------------------------------------------- tile 3: active now
	local parts = scope:Computed(function(use): { GuildBonus.Part }
		return GuildBonus.parts(use(guild), use(now))
	end)
	local chips = scope:Computed(function(use, s: Scope): { Instance }
		local out = {}
		for order, part in use(parts) do
			local text = chipText(use, part)
			local timed = part.kind ~= "skill"
			local tint = if timed then Theme.Paper.Warning else Theme.Paper.Success
			table.insert(
				out,
				s:New("TextLabel")({
					LayoutOrder = order,
					Size = UDim2.fromOffset(
						TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small) + 16,
						CHIP_H
					),
					BackgroundColor3 = Theme.Paper.Sunken,
					Text = text,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = tint,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0, CHIP_H // 2) }),
						s:New("UIStroke")({ Color = tint, Transparency = 0.3 }),
					},
				})
			)
		end
		if #out == 0 then
			table.insert(out, Common.paragraph(s, 1, Text.get(use, "guild.bonuses.none")))
		end
		return out
	end)
	local bonusTile = tile(scope, 3, tileSize, {
		InfoLine.new(scope, {
			LayoutOrder = 1,
			Text = Text.T(scope, "guild.overview.active"),
			Info = scope:Computed(function(use): string
				return table.concat(GuildText.lines(use, use(guild), use(now)), "\n")
			end),
			InfoVisible = scope:Computed(function(use): boolean
				return #use(parts) > 0
			end),
			Font = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.Heading,
		}),
		scope:New("Frame")({
			Name = "Chips",
			LayoutOrder = 2,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					Wraps = true,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				-- the stroke draws outside each chip
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				}),
				chips :: any,
			},
		}),
	})

	local tiles = scope:New("Frame")({
		Name = "Today",
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Out("AbsoluteSize")] = pageSize,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(narrow) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
				end),
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, TILE_GAP),
			}),
			goalsTile,
			mineTile,
			bonusTile,
		},
	})

	---------------------------------------------------------------- message of the day
	local canMotd = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and Guild.can(g.myRank, "motd", g)
	end)
	-- the message starts under "Edytuj" (under the title without it)
	local motdTop = scope:Computed(function(use): number
		return if use(canMotd) then 6 + use(buttonHeight) + 4 else 34
	end)

	local function editMotd()
		local g = State.Get({ "guild" })
		showModal({
			Title = Text.now("guild.motd.edit"),
			Message = Text.now("guild.motd.hint", { max = GuildSkills.Rules.motdMax }),
			ConfirmText = Text.now("common.confirm"),
			CancelText = Text.now("common.cancel"),
			Input = { Placeholder = if g then g.motd else "", MaxLength = GuildSkills.Rules.motdMax },
			OnConfirm = function(text: string)
				return Common.modalInvoke("GuildSetMotd", text)
			end,
		})
	end

	local logRows = scope:Computed(function(use, s: Scope): { Instance }
		local g = use(guild)
		local list = {}
		local entries = if type(g) == "table" and type(g.log) == "table" then g.log else {}
		for i = #entries, 1, -1 do
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = #entries - i + 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					RichText = true,
					TextWrapped = true,
					Text = logLine(use, entries[i]),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		if #list == 0 then
			table.insert(list, Common.paragraph(s, 1, Text.get(use, "guild.log.empty")))
		end
		return list
	end)

	return Common.page(scope, 14, {
		header,
		tiles,
		-- Message of the day on parchment.
		scope:New("Frame")({
			LayoutOrder = 3,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(motdTop) + 76)
			end),
			BackgroundColor3 = Theme.Paper.Raised,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(12, 8),
					Size = UDim2.new(1, -150, 0, 24),
					BackgroundTransparency = 1,
					Text = Text.T(scope, "guild.motd"),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				scope:New("TextLabel")({
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(12, use(motdTop))
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, -24, 1, -(use(motdTop) + 8))
					end),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local motd = use(motd)
						return if type(motd) == "string" and motd ~= "" then motd else Text.get(use, "guild.motd.empty")
					end),
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Top,
				}),
				Button(scope, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -8, 0, 6),
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(130, use(buttonHeight))
					end),
					TextSize = Theme.TextSize.Small,
					Text = Text.T(scope, "guild.motd.editButton"),
					Visible = canMotd,
					OnClick = editMotd,
				}),
			},
		}),
		Section.new(scope, {
			Id = "guildLog",
			LayoutOrder = 4,
			Title = Text.T(scope, "guild.log"),
			Children = {
				scope:New("Frame")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						Common.list(scope, 4),
						logRows :: any,
					},
				}),
			},
		}),
	})
end

return Overview
