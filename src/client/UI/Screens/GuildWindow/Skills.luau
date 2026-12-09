--!strict
-- Guild window, "Skills" tab: the treasury and five cards (DESIGN §19) with level x/5, the current and next
-- effect, the treasury cost and "Upgrade" (officers and the leader). S159g: the next level may wait for a guild level
-- (Data/GuildProgress.SKILL_UNLOCK), shown instead of the cost.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Common = require(script.Parent.Common)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local function card(scope: Scope, def: GuildSkills.SkillDef, order: number, guild: Fusion.Value<any>): Instance
	local level = scope:Computed(function(use): number
		local g = use(guild)
		return if type(g) == "table" then Guild.skillLevel(g.skills, def.id) else 0
	end)
	local cost = scope:Computed(function(use): number?
		return Guild.upgradeCost(def.id, use(level))
	end)
	-- S159g: the guild level the next skill level waits for (nil when open or at max)
	local locked = scope:Computed(function(use): number?
		local g = use(guild)
		local need = Guild.skillUnlock(use(level) + 1)
		return if type(g) == "table" and use(cost) ~= nil and (g.level or 1) < need then need else nil
	end)
	local canUpgrade = scope:Computed(function(use): boolean
		local g = use(guild)
		local c = use(cost)
		return type(g) == "table"
			and c ~= nil
			and use(locked) == nil
			and Guild.can(g.myRank, "upgrade", g)
			and g.treasury >= c
	end)
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 84),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Transparency = 0.4 }),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(10, 10),
				Size = UDim2.fromOffset(64, 64),
				BackgroundColor3 = Theme.Paper.Surface,
				Text = scope:Computed(function(use): string
					return if UiArtState.ready(use, UiArt.guildSkill(def.id)) then "" else def.icon
				end),
				TextScaled = true,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Paper.Heading,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, 8),
						PaddingBottom = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 8),
					}),
					-- S119: the guild skill's tile over the whole square (past the padding) once loaded.
					ArtIcon.Image(scope, {
						Key = UiArt.guildSkill(def.id),
						Size = UDim2.new(1, 16, 1, 16),
						Position = UDim2.fromOffset(-8, -8),
						Corner = Theme.Corner.Small,
					}),
				},
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(86, 8),
				Size = UDim2.new(1, -280, 0, 26),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{Text.get(use, def.nameKey)}  ·  {use(level)}/{Guild.skillMax(def.id)}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(86, 36),
				Size = UDim2.new(1, -280, 0, 40),
				BackgroundTransparency = 1,
				RichText = true,
				TextWrapped = true,
				Text = scope:Computed(function(use): string
					local lvl = use(level)
					local now = Text.get(use, "guild.skill.now", {
						effect = Text.get(use, def.descKey, { value = Guild.skillEffect(def.id, lvl) }),
					})
					if lvl >= Guild.skillMax(def.id) then
						return now
					end
					local next = Text.get(use, "guild.skill.next", {
						effect = Text.get(use, def.descKey, { value = Guild.skillEffect(def.id, lvl + 1) }),
					})
					return `{now}\n<font color="#{Theme.Paper.Success:ToHex()}">{next}</font>`
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -10, 0, 6),
				Size = UDim2.fromOffset(180, 24),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local need = use(locked)
					if need then
						return Text.get(use, "guild.skill.locked", { level = need })
					end
					local c = use(cost)
					return if c then `◉ {Format.number(c)}` else Text.get(use, "guild.skill.max")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -10, 1, -8),
				-- review 2026-11-11: a whole touch target (the card's cost line ends 2 px above it)
				Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "guild.skill.upgrade"),
				Disabled = scope:Computed(function(use): boolean
					return not use(canUpgrade)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(cost) ~= nil
				end),
				OnClick = function()
					task.spawn(function()
						if Common.invoke("GuildUpgrade", def.id) then
							Sounds.play("levelUp")
						end
					end)
				end,
			}),
		},
	})
end

-- 2026-12-10: a feast card: the bonus for the members, its time, the treasury cost (cost + per member) and "Start";
-- while it runs the time left instead of the button.
local function feastCard(
	scope: Scope,
	def: GuildSkills.FeastDef,
	order: number,
	guild: Fusion.Value<any>,
	now: Fusion.Value<number>
): Instance
	local cost = scope:Computed(function(use): number
		local g = use(guild)
		local members = if type(g) == "table" and type(g.members) == "table" then #g.members else 1
		return Guild.feastCost(def.id, members) or 0
	end)
	local left = scope:Computed(function(use): number
		local g = use(guild)
		return Guild.feastLeft(if type(g) == "table" then g else nil, def.id, use(now))
	end)
	local locked = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) ~= "table" or (g.level or 1) < def.guildLevel
	end)
	local canStart = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table"
			and not use(locked)
			and use(left) <= 0
			and Guild.can(g.myRank, "upgrade", g)
			and g.treasury >= use(cost)
	end)
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 76),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Transparency = 0.4 }),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(10, 14),
				Size = UDim2.fromOffset(48, 48),
				BackgroundColor3 = Theme.Paper.Surface,
				Text = def.icon,
				TextScaled = true,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Paper.Heading,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, 6),
						PaddingRight = UDim.new(0, 6),
					}),
				},
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(70, 8),
				Size = UDim2.new(1, -250, 0, 24),
				BackgroundTransparency = 1,
				Text = Text.T(scope, def.nameKey),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(70, 36),
				Size = UDim2.new(1, -250, 0, 30),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "guild.feast.line", {
					effect = Text.T(scope, def.descKey, { value = def.value }),
					hours = def.hours,
				}),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -10, 0, 4),
				Size = UDim2.fromOffset(170, 22),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					if use(locked) then
						return Text.get(use, "guild.skill.locked", { level = def.guildLevel })
					end
					local l = use(left)
					if l > 0 then
						return Text.get(use, "guild.feast.left", { min = math.ceil(l / 60) })
					end
					return `◉ {Format.number(use(cost))}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -10, 1, -6),
				Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "guild.feast.start"),
				Disabled = scope:Computed(function(use): boolean
					return not use(canStart)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(left) <= 0
				end),
				OnClick = function()
					task.spawn(function()
						if Common.invoke("GuildFeast", def.id) then
							Sounds.play("levelUp")
						end
					end)
				end,
			}),
		},
	})
end

local function Skills(scope: Scope): Instance
	local guild = State.Value({ "guild" })
	local cards = {}
	for i, def in GuildSkills.list do
		table.insert(cards, card(scope, def, i + 1, guild))
	end
	-- 2026-12-10: feasts under the skills, a clock ticking every 20 s while the tab is open
	local now = scope:Value(os.time())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(20)
			if alive then
				now:set(os.time())
			end
		end
	end)
	table.insert(
		cards,
		scope:New("TextLabel")({
			LayoutOrder = 50,
			Size = UDim2.new(1, 0, 0, 30),
			BackgroundTransparency = 1,
			Text = Text.T(scope, "guild.feast.title"),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	)
	for i, def in GuildSkills.feasts do
		table.insert(cards, feastCard(scope, def, 50 + i, guild, now))
	end
	return scope:New("ScrollingFrame")({
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		[Children] = {
			Common.list(scope, 8),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local g = use(guild)
					local treasury = if type(g) == "table" then g.treasury else 0
					local key = if type(g) == "table" and Guild.can(g.myRank, "upgrade", g)
						then "guild.skill.treasury"
						else "guild.skill.treasuryNoRight"
					return Text.get(use, key, { gold = Format.number(treasury) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			cards :: any,
		},
	})
end

return Skills
