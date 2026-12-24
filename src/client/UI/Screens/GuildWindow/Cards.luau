--!strict
-- Guild window, "Skills" tab: the short cards (audit R01 P2, 2026-12-15). One 64 px row each: the icon, the name, one
-- line of effect ("+6% EXP → +8%" for a skill, the bonus for a feast), the cost and the button on the right; the
-- rest (the levels, the cost rule, what opens it) behind the card's (i). A skill whose next level waits for the guild
-- level shows "Needs guild level N" in place of the cost and the button (S159g). A running feast has a gold frame
-- and its time left in place of the button. A cost the treasury cannot pay is red.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Common = require(script.Parent.Common)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Road = require(script.Parent.Road)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local HEIGHT = Theme.Size.RowHeightTall -- 64
local ICON = 48
local TEXT_X = 8 + ICON + 12
local BUTTON = 150
local COST = 130
local RIGHT = BUTTON + 8 + COST + 10 -- the cost and the button
local INFO = 32 -- the (i) left of the cost

local Cards = {}

-- "2 h", "2 h 15 min", "45 min".
function Cards.duration(use: Fusion.Use, minutes: number): string
	local total = math.max(0, math.ceil(minutes))
	local h, m = total // 60, total % 60
	if h > 0 and m > 0 then
		return Text.get(use, "guild.time.hm", { h = h, m = m })
	elseif h > 0 then
		return Text.get(use, "guild.time.h", { h = h })
	end
	return Text.get(use, "guild.time.m", { m = math.max(m, 1) })
end

-- Minutes a feast lasts for a guild of level `level` (Logic/Guild.feastMinutes: hours + GuildProgress.FEAST_BONUS_MIN).
function Cards.feastMinutes(def: GuildSkills.FeastDef, level: number): number
	return Guild.feastMinutes(def.id, level)
end

-- Members a feast's cost counts: those active in the last days (guild state activeMembers, Logic/Guild.activeCount);
-- the server takes at least Rules.feastMinPaying inside feastCost.
function Cards.memberCount(g: any): number
	if type(g) == "table" and type(g.activeMembers) == "number" then
		return g.activeMembers
	end
	return if type(g) == "table" and type(g.members) == "table" then #g.members else 1
end

-- The card's frame: background, corner, stroke (gold while `glow`).
local function frame(scope: Scope, order: number, glow: Fusion.UsedAs<boolean>?, children: { any }): Instance
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, HEIGHT),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = scope:Computed(function(use): Color3
					return if glow and use(glow) then Theme.Paper.Warning else Theme.Paper.Rule
				end),
				Thickness = scope:Computed(function(use): number
					return if glow and use(glow) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
			}),
			children :: any,
		},
	})
end

local function icon(scope: Scope, glyph: Fusion.UsedAs<string>, art: string?): Instance
	return scope:New("TextLabel")({
		Name = "Icon",
		Position = UDim2.fromOffset(8, (HEIGHT - ICON) / 2),
		Size = UDim2.fromOffset(ICON, ICON),
		BackgroundColor3 = Theme.Paper.Sunken,
		Text = scope:Computed(function(use): string
			-- no glyph behind the picture, nor while it loads
			return if art and (UiArtState.ready(use, art) or UiArtState.waiting(use, art)) then "" else use(glyph)
		end),
		TextSize = Theme.TextSize.Title,
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = Theme.Paper.Heading,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Color = Theme.Paper.Border }),
			(if art
				then ArtIcon.Image(scope, { Key = art, Size = UDim2.fromScale(1, 1), Corner = Theme.Corner.Small })
				else nil) :: any,
		},
	})
end

local function nameLabel(scope: Scope, text: Fusion.UsedAs<string>): Instance
	return scope:New("TextLabel")({
		Name = "Name",
		Position = UDim2.fromOffset(TEXT_X, 6),
		Size = UDim2.new(1, -(TEXT_X + RIGHT + INFO), 0, 26),
		BackgroundTransparency = 1,
		Text = text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

local function effectLabel(scope: Scope, text: Fusion.UsedAs<string>): Instance
	return scope:New("TextLabel")({
		Name = "Effect",
		Position = UDim2.fromOffset(TEXT_X, 34),
		Size = UDim2.new(1, -(TEXT_X + RIGHT + INFO), 0, 22),
		BackgroundTransparency = 1,
		RichText = true,
		Text = text,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

local function info(scope: Scope, title: Fusion.UsedAs<string>, text: Fusion.UsedAs<string>): Instance
	return InfoTip.new(scope, {
		Title = title,
		Text = text,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -(RIGHT + 4), 0.5, 0),
	})
end

-- The cost (or the lock / the time left) right of the (i): `wide` spans the button's room too.
local function rightLabel(
	scope: Scope,
	text: Fusion.UsedAs<string>,
	color: Fusion.UsedAs<Color3>,
	wide: Fusion.UsedAs<boolean> -- a sentence over the button's place; else a price (with the gold coin)
): Instance
	return LeadIcon(
		scope,
		scope:New("TextLabel")({
			Name = "Cost",
			AnchorPoint = Vector2.new(1, 0.5),
			BackgroundTransparency = 1,
			Position = scope:Computed(function(use): UDim2
				return if use(wide) then UDim2.new(1, -10, 0.5, 0) else UDim2.new(1, -(10 + BUTTON + 8), 0.5, 0)
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(if use(wide) then COST + 8 + BUTTON else COST, 24)
			end),
			TextTruncate = Enum.TextTruncate.AtEnd,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Right,
		}),
		{
			Currency = "gold",
			Show = scope:Computed(function(use): boolean
				return not use(wide) and use(text) ~= ""
			end),
		}
	)
end

local function actionButton(
	scope: Scope,
	key: string,
	enabled: Fusion.Computed<boolean>,
	visible: Fusion.Computed<boolean>,
	onClick: () -> ()
): Instance
	return Button(scope, {
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -10, 0.5, 0),
		Size = UDim2.fromOffset(BUTTON, Theme.Size.MinTouch),
		Variant = "primary",
		TextSize = Theme.TextSize.Small,
		Text = Text.T(scope, key),
		Disabled = scope:Computed(function(use): boolean
			return not use(enabled)
		end),
		Visible = visible,
		OnClick = onClick,
	})
end

-- The next level's effect without the words both levels share: "+6% EXP", "+8% EXP" -> "+8%" (the card's line fits
-- a phone); the whole text when nothing is shared.
function Cards.shortNext(now: string, next: string): string
	local shared = 0
	while shared < #now and shared < #next and string.byte(now, -shared - 1) == string.byte(next, -shared - 1) do
		shared += 1
	end
	local suffix = string.sub(next, #next - shared + 1)
	-- the shared tail starts after the number: "0% EXP" of "+10%" / "+20%" keeps its digit
	local digits = string.match(suffix, "^%d+") or ""
	suffix = string.sub(suffix, #digits + 1)
	if #suffix < 2 then
		return next
	end
	local head = string.sub(next, 1, #next - #suffix)
	if string.sub(suffix, 1, 1) == "%" then
		head ..= "%"
	end
	return if string.match(head, "%d") then head else next
end

-- A guild skill: "Mądrość · 3/10", "+6% EXP → +8%", the cost and "Upgrade".
function Cards.skill(scope: Scope, def: GuildSkills.SkillDef, order: number, guild: Fusion.Value<any>): Instance
	local max = Guild.skillMax(def.id)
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
	local afford = scope:Computed(function(use): boolean
		local g = use(guild)
		local c = use(cost)
		return type(g) == "table" and c ~= nil and g.treasury >= c
	end)
	local canUpgrade = scope:Computed(function(use): boolean
		local g = use(guild)
		return use(afford) and use(locked) == nil and type(g) == "table" and Guild.can(g.myRank, "upgrade", g)
	end)
	local function effect(use: Fusion.Use, lvl: number): string
		return Text.get(use, def.descKey, { value = Guild.skillEffect(def.id, lvl) })
	end
	return frame(scope, order, nil, {
		icon(scope, def.icon, UiArt.guildSkill(def.id)),
		nameLabel(
			scope,
			scope:Computed(function(use): string
				return `{Text.get(use, def.nameKey)}  ·  {use(level)}/{max}`
			end)
		),
		effectLabel(
			scope,
			scope:Computed(function(use): string
				local lvl = use(level)
				if lvl >= max then
					return `{effect(use, lvl)}  ·  {Text.get(use, "guild.skill.max")}`
				end
				local now = effect(use, lvl)
				local next = Cards.shortNext(now, effect(use, lvl + 1))
				return `{now}  <font color="#{Theme.Paper.Success:ToHex()}">→ {next}</font>`
			end)
		),
		info(
			scope,
			Text.T(scope, def.nameKey),
			scope:Computed(function(use): string
				local lvl = use(level)
				if lvl >= max then
					return Text.get(use, "guild.skill.infoMax", { max = max, now = effect(use, lvl) })
				end
				local text = Text.get(use, "guild.skill.info", {
					level = lvl,
					max = max,
					now = effect(use, lvl),
					next = effect(use, lvl + 1),
				})
				local need = Guild.skillUnlock(lvl + 1)
				if need > 1 then
					text ..= " " .. Text.get(use, "guild.skill.infoUnlock", { n = lvl + 1, need = need })
				end
				return text
			end)
		),
		rightLabel(
			scope,
			scope:Computed(function(use): string
				local need = use(locked)
				if need then
					return Text.get(use, "guild.skill.locked", { level = need })
				end
				local c = use(cost)
				return if c then Format.number(c) else ""
			end),
			scope:Computed(function(use): Color3
				if use(locked) then
					return Theme.Paper.TextMuted
				end
				return if use(afford) then Theme.Paper.Heading else Theme.Paper.Danger
			end),
			scope:Computed(function(use): boolean
				return use(locked) ~= nil
			end)
		),
		actionButton(
			scope,
			"guild.skill.upgrade",
			canUpgrade,
			scope:Computed(function(use): boolean
				return use(cost) ~= nil and use(locked) == nil
			end),
			function()
				task.spawn(function()
					if Common.invoke("GuildUpgrade", def.id) then
						Sounds.play("success")
					end
				end)
			end
		),
	})
end

-- Whether a feast is open to the guild's level, not running and paid by the treasury (the rank is the caller's).
function Cards.feastReady(g: any, def: GuildSkills.FeastDef, now: number): boolean
	if type(g) ~= "table" or (g.level or 1) < def.guildLevel then
		return false
	end
	if Guild.feastLeft(g, def.id, now) > 0 then
		return false
	end
	local cost = Guild.feastCost(def.id, Cards.memberCount(g))
	return cost ~= nil and g.treasury >= cost
end

-- A feast: "Uczta Łowców", "+10% EXP", the cost and "Hold feast"; while it runs a gold frame and the time left.
function Cards.feast(
	scope: Scope,
	def: GuildSkills.FeastDef,
	order: number,
	guild: Fusion.Value<any>,
	now: Fusion.Value<number>
): Instance
	local cost = scope:Computed(function(use): number
		return Guild.feastCost(def.id, Cards.memberCount(use(guild))) or 0
	end)
	local left = scope:Computed(function(use): number
		local g = use(guild)
		return Guild.feastLeft(if type(g) == "table" then g else nil, def.id, use(now))
	end)
	local running = scope:Computed(function(use): boolean
		return use(left) > 0
	end)
	local locked = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) ~= "table" or (g.level or 1) < def.guildLevel
	end)
	local afford = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and g.treasury >= use(cost)
	end)
	local canStart = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table"
			and not use(locked)
			and not use(running)
			and use(afford)
			and Guild.can(g.myRank, "upgrade", g)
	end)
	return frame(scope, order, running, {
		icon(scope, def.icon, Road.feastArt(def.id)),
		nameLabel(scope, Text.T(scope, def.nameKey)),
		effectLabel(
			scope,
			scope:Computed(function(use): string
				local text = Text.get(use, def.descKey, { value = def.value })
				return `<font color="#{Theme.Paper.Success:ToHex()}">{text}</font>`
			end)
		),
		info(
			scope,
			Text.T(scope, def.nameKey),
			scope:Computed(function(use): string
				local g = use(guild)
				local level = if type(g) == "table" then g.level or 1 else 1
				return Text.get(use, "guild.feast.info", {
					effect = Text.get(use, def.descKey, { value = def.value }),
					time = Cards.duration(use, Cards.feastMinutes(def, level)),
					base = Format.number(def.cost),
					per = Format.number(def.perMember),
					members = Cards.memberCount(g),
					level = def.guildLevel,
				})
			end)
		),
		rightLabel(
			scope,
			scope:Computed(function(use): string
				if use(locked) then
					return Text.get(use, "guild.skill.locked", { level = def.guildLevel })
				end
				local l = use(left)
				if l > 0 then
					return Text.get(use, "guild.feast.running", { time = Cards.duration(use, l / 60) })
				end
				return Format.number(use(cost))
			end),
			scope:Computed(function(use): Color3
				if use(locked) then
					return Theme.Paper.TextMuted
				elseif use(running) then
					return Theme.Paper.Warning
				end
				return if use(afford) then Theme.Paper.Heading else Theme.Paper.Danger
			end),
			scope:Computed(function(use): boolean
				return use(locked) or use(running)
			end)
		),
		actionButton(
			scope,
			"guild.feast.start",
			canStart,
			scope:Computed(function(use): boolean
				return not use(locked) and not use(running)
			end),
			function()
				task.spawn(function()
					if Common.invoke("GuildFeast", def.id) then
						Sounds.play("success")
					end
				end)
			end
		),
	})
end

return Cards
