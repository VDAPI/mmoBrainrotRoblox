--!strict
-- Guild window, "Skills" tab: the guild road (audit R01 P3, 2026-12-15). Guild levels 1-20 as a sideways path (it
-- scrolls sideways, also on a phone), each level a 44 px circle with the glyphs of what it opens under it: the next
-- skill levels (Data/GuildProgress.SKILL_UNLOCK), the feasts (GuildSkills.feasts guildLevel), the banner emblems and
-- colours (Data/GuildBanners) and the longer feasts (GuildProgress.FEAST_BONUS_MIN, read only when it is there). The
-- guild's level is gold, the passed ones green; a tap picks a level and the line under the path names its rewards
-- (the next level by default, so it reads "Next level (7): ..."). The whole road folds under "Droga gildii"
-- (Section "guildRoad", Data/Folds/World); folded, the header's line says "Level 6 -> 7".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildProgressData = require(ReplicatedStorage.Shared.Data.GuildProgress)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- One level's column: the circle (a whole touch target) and the glyph row under it.
local NODE = 72
local CIRCLE = Theme.Size.MinTouch
local TOP = 4
local GLYPHS = 22
local BAR = 6
local PATH_HEIGHT = TOP + CIRCLE + 2 + GLYPHS + BAR + 4

local MAX = GuildProgressData.MAX_LEVEL

export type Reward = { glyph: string?, key: string, args: { [string]: any } }

local Road = {}

-- What guild level `level` opens (the localization keys and their values; level 1 is the start).
function Road.rewards(level: number): { Reward }
	local list: { Reward } = {}
	for n, need in GuildProgressData.SKILL_UNLOCK do
		if need == level then
			table.insert(list, { glyph = "★", key = "guild.road.r.skills", args = { n = n } })
		end
	end
	for _, feast in GuildSkills.feasts do
		if feast.guildLevel == level then
			table.insert(list, { glyph = feast.icon, key = feast.nameKey, args = {} })
		end
	end
	-- GuildProgress.FEAST_BONUS_MIN (balance R01) is read only when the data has it
	local bonus = (GuildProgressData :: any).FEAST_BONUS_MIN
	local extra = if type(bonus) == "table" then bonus[level] else nil
	if type(extra) == "number" and extra > 0 then
		table.insert(list, { glyph = "⏳", key = "guild.road.r.feastLonger", args = { min = extra } })
	end
	if level > 1 then
		for _, emblem in GuildBanners.EMBLEMS do
			if emblem.level == level then
				table.insert(
					list,
					{ glyph = emblem.glyph, key = "guild.road.r.emblem", args = { glyph = emblem.glyph } }
				)
			end
		end
		for _, colour in GuildBanners.COLOURS do
			if colour.level == level then
				table.insert(list, {
					glyph = `<font color="{colour.hex}">●</font>`,
					key = "guild.road.r.colour",
					args = { nameKey = colour.nameKey },
				})
			end
		end
	end
	local rules = GuildProgressData.Rules
	if level == 1 then
		table.insert(list, { key = "guild.road.r.vaultBase", args = { n = rules.vaultBase } })
	else
		table.insert(list, { key = "guild.road.r.vault", args = { n = rules.vaultPerLevel } })
	end
	return list
end

-- "skills up to level 4 · Feast of Fortune · +2 vault slots" for a Computed.
local function rewardText(use: Fusion.Use, level: number): string
	local parts = {}
	for _, reward in Road.rewards(level) do
		local args = reward.args
		if args.nameKey then
			args = { name = Text.get(use, args.nameKey) }
		end
		table.insert(parts, Text.get(use, reward.key, args))
	end
	return table.concat(parts, " · ")
end

local function glyphRow(level: number): string
	local glyphs = {}
	for _, reward in Road.rewards(level) do
		if reward.glyph then
			table.insert(glyphs, reward.glyph)
		end
	end
	return table.concat(glyphs, "")
end

local function node(scope: Scope, level: number, current: Fusion.Computed<number>, selected: Fusion.Value<number>)
	local passed = scope:Computed(function(use): boolean
		return level < use(current)
	end)
	return scope:New("Frame")({
		Name = `Level{level}`,
		LayoutOrder = level,
		Size = UDim2.fromOffset(NODE, PATH_HEIGHT - BAR),
		BackgroundTransparency = 1,
		[Children] = {
			-- the path to the next level, behind the circles
			if level < MAX
				then scope:New("Frame")({
					Name = "Link",
					Position = UDim2.new(0.5, 0, 0, TOP + CIRCLE / 2 - 2),
					Size = UDim2.new(1, 0, 0, 4),
					BorderSizePixel = 0,
					BackgroundColor3 = scope:Computed(function(use): Color3
						return if use(passed) then Theme.Paper.Success else Theme.Paper.Rule
					end),
					ZIndex = 1,
				})
				else nil,
			scope:New("TextButton")({
				Name = "Circle",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, TOP),
				Size = UDim2.fromOffset(CIRCLE, CIRCLE),
				AutoButtonColor = false,
				ZIndex = 2,
				BackgroundColor3 = scope:Computed(function(use): Color3
					local now = use(current)
					return if level == now
						then Theme.Paper.Warning
						elseif level < now then Theme.Paper.Accent
						else Theme.Paper.Sunken
				end),
				Text = tostring(level),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = scope:Computed(function(use): Color3
					return if level == use(current) then Theme.Paper.DangerText else Theme.Paper.Text
				end),
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					selected:set(level)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = scope:Computed(function(use): Color3
							return if use(selected) == level then Theme.Paper.Heading else Theme.Paper.Border
						end),
						Thickness = scope:Computed(function(use): number
							return if use(selected) == level then Theme.Stroke.Thick else Theme.Stroke.Thin
						end),
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Glyphs",
				Position = UDim2.fromOffset(0, TOP + CIRCLE + 2),
				Size = UDim2.new(1, 0, 0, GLYPHS),
				BackgroundTransparency = 1,
				RichText = true,
				Text = glyphRow(level),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
			}),
		},
	})
end

-- The folded "Droga gildii" part (LayoutOrder `order`) for the guild state `guild`.
function Road.new(scope: Scope, guild: Fusion.Value<any>, order: number): Instance
	local current = scope:Computed(function(use): number
		local g = use(guild)
		return if type(g) == "table" then math.clamp(g.level or 1, 1, MAX) else 1
	end)
	-- the level whose rewards the line names: the next one until a tap picks another
	local selected = scope:Value(math.min(Fusion.peek(current) + 1, MAX))
	return Section.new(scope, {
		Id = "guildRoad",
		LayoutOrder = order,
		Title = Text.T(scope, "guild.road.title"),
		Info = Text.T(scope, "guild.road.info"),
		Summary = scope:Computed(function(use): string?
			local now = use(current)
			if now >= MAX then
				return Text.get(use, "guild.road.summaryMax", { level = now })
			end
			return Text.get(use, "guild.road.summary", { level = now, next = now + 1 })
		end),
		Build = function(s: Scope): any
			local nodes = {}
			for level = 1, MAX do
				table.insert(nodes, node(s, level, current, selected))
			end
			local path: ScrollingFrame = s:New("ScrollingFrame")({
				Name = "Path",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, PATH_HEIGHT),
				CanvasSize = UDim2.fromOffset(MAX * NODE, 0),
				ScrollingDirection = Enum.ScrollingDirection.X,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = BAR,
				ScrollBarImageColor3 = Theme.Paper.Border,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					nodes :: any,
				},
			}) :: any
			-- the guild's level stands third from the left (Roblox stops the scroll at the canvas's end)
			task.defer(function()
				if path.Parent then
					path.CanvasPosition = Vector2.new(math.max(0, (Fusion.peek(current) - 3) * NODE), 0)
				end
			end)
			return {
				path :: Instance,
				s:New("TextLabel")({
					Name = "Rewards",
					LayoutOrder = 2,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					RichText = true,
					TextWrapped = true,
					Text = s:Computed(function(use): string
						local level = use(selected)
						local now = use(current)
						local key = if level == now + 1
							then "guild.road.next"
							elseif level == now then "guild.road.now"
							else "guild.road.at"
						local rewards = rewardText(use, level)
						return Text.get(use, key, {
							level = level,
							rewards = `<font color="#{Theme.Paper.Success:ToHex()}">{rewards}</font>`,
						})
					end),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
			}
		end,
	})
end

return Road
