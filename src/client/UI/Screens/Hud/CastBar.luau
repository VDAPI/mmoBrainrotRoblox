--!strict
-- Channel bar above the skill bar: channelled skills (Evocation, Prayer — state `skills.channel`) and the
-- teleport stones (state `travel`), gathering (state `gather`) and quest interactions (S27, state `questUse`). Fills
-- over the channel time; disappears when done or interrupted. S76: aiming (castTime, `kind = "castTime"`) reads
-- "Aiming: <skill>" in the danger colour. S96: mounting (state `mountCast` = { endsAt, duration, label }).
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): it stands in the zone map's cast line
-- (Logic/HudZones `castLine` on PC and a tablet, Logic/PhoneHud `castBar` on a phone), which it shares with the weapon
-- pool's name (Hud/PoolLabel): while a cast runs the bar wins and the name waits.
-- walka-telegrafy P6 (2026-12-15, owner): a skill's picture on the left, the seconds left on the right, aiming in
-- amber (not the life colour); a cast that ends early (moved, hit) flashes red with "Interrupted" for 0.4 s.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

type Channel = { label: string, endsAt: number, duration: number, aiming: boolean?, skill: string?, glyph: string? }

local AIM_COLOR = Color3.fromHex("#E8A33A") -- amber: aiming
local BROKEN_COLOR = Color3.fromHex("#C8402F")
local BROKEN_SECONDS = 0.4
local EARLY = 0.15 -- seconds before its end a cast that stops counts as finished, not interrupted

local function CastBar(scope: Scope): Instance
	local skillChannel = State.Value({ "skills", "channel" })
	local travel = State.Value({ "travel" })
	local gather = State.Value({ "gather" })
	local questUse = State.Value({ "questUse" }) -- S27: holding a quest interaction
	local mountCast = State.Value({ "mountCast" }) -- S96: mounting
	local now = scope:Value(Workspace:GetServerTimeNow())
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			now:set(Workspace:GetServerTimeNow())
		end)
	)

	local channel = scope:Computed(function(use): Channel?
		local t = use(travel)
		if type(t) == "table" and t.endsAt then
			return {
				label = Text.get(use, if type(t.label) == "string" then t.label else "teleport.channel"),
				endsAt = t.endsAt,
				duration = t.duration or 5,
			}
		end
		local m = use(mountCast)
		if type(m) == "table" and m.endsAt then
			return {
				label = Text.get(use, if type(m.label) == "string" then m.label else "mount.casting"),
				endsAt = m.endsAt,
				duration = m.duration or 1.5,
			}
		end
		local u = use(questUse)
		if type(u) == "table" and u.endsAt then
			return {
				label = Text.get(use, if type(u.label) == "string" then u.label else "quest.use.default"),
				endsAt = u.endsAt,
				duration = u.duration or 2,
			}
		end
		local g = use(gather)
		if type(g) == "table" and g.endsAt then
			return {
				label = Text.get(use, if g.category == "ore" then "gather.mining" else "gather.picking"),
				endsAt = g.endsAt,
				duration = g.duration or 2,
			}
		end
		local c = use(skillChannel)
		if type(c) == "table" and c.endsAt then
			local skill = SkillData.get(c.skill or "")
			local aiming = c.kind == "castTime"
			local name = if skill then Text.get(use, skill.nameKey) else Text.get(use, "cast.channel")
			return {
				label = if aiming then Text.get(use, "cast.aiming", { skill = name }) else name,
				endsAt = c.endsAt,
				duration = c.duration or 3,
				aiming = aiming,
				skill = if skill then skill.id else nil,
				glyph = if skill then skill.glyph else nil,
			}
		end
		return nil
	end)
	-- walka-telegrafy P6: a cast that stopped well before its end was interrupted: the bar stays red for BROKEN_SECONDS
	local brokenUntil = scope:Value(0)
	local last: Channel? = nil
	scope:Observer(channel):onChange(function()
		local c = Fusion.peek(channel)
		local before = last
		last = c
		if c == nil and before and Workspace:GetServerTimeNow() < before.endsAt - EARLY then
			brokenUntil:set(Workspace:GetServerTimeNow() + BROKEN_SECONDS)
		end
	end)
	local broken = scope:Computed(function(use): boolean
		return use(now) < use(brokenUntil)
	end)
	local artKey = scope:Computed(function(use): string?
		local c = use(channel)
		return if c and c.skill then UiArt.skill(c.skill) else nil
	end)
	local hasIcon = scope:Computed(function(use): boolean
		local c = use(channel)
		return c ~= nil and c.skill ~= nil
	end)
	local progress = scope:Computed(function(use): number
		local c = use(channel)
		if not c then
			return 0
		end
		return math.clamp(1 - (c.endsAt - use(now)) / math.max(0.1, c.duration), 0, 1)
	end)

	return scope:New("Frame")({
		Name = "CastBar",
		-- W29: under the target frame on a phone in landscape (Logic/PhoneHud)
		AnchorPoint = PhoneLayout.Anchor(scope, "castBar", Vector2.zero),
		Position = PhoneLayout.Position(scope, "castBar", HudSlots.at(scope, "castLine")),
		Size = PhoneLayout.Size(scope, "castBar", HudSlots.sizeOf(scope, "castLine")),
		BackgroundColor3 = Theme.Resource.Track,
		Visible = scope:Computed(function(use): boolean
			local c = use(channel)
			return (c ~= nil and use(now) < c.endsAt) or use(broken)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("Frame")({
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromScale(if use(broken) then 1 else use(progress), 1)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					if use(broken) then
						return BROKEN_COLOR
					end
					local c = use(channel)
					return if c and c.aiming then AIM_COLOR else Theme.Resource.Mana
				end),
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			-- the skill's picture (its glyph until the picture loads), a square on the left
			ArtIcon(scope, {
				Key = artKey,
				Glyph = scope:Computed(function(use): string
					local c = use(channel)
					return if c and c.glyph then c.glyph else ""
				end),
				GlyphColor = Theme.Iron.Text,
				Size = UDim2.fromScale(1, 1),
				Corner = Theme.Corner.Small,
				ZIndex = 3,
				Visible = scope:Computed(function(use): boolean
					return use(hasIcon) and not use(broken)
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
				Children = scope:New("UIAspectRatioConstraint")({ AspectRatio = 1 }),
			}),
			-- the seconds left on the right
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -6, 0, 0),
				Size = UDim2.new(0, 40, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local c = use(channel)
					if not c or use(broken) then
						return ""
					end
					local left = string.format("%.1f", math.max(0, c.endsAt - use(now)))
					return (string.gsub(left, "%.", Text.get(use, "cast.decimal")))
				end),
				FontFace = Theme.Fonts.Numbers,
				TextSize = Theme.TextSize.Small,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.4,
				ZIndex = 2,
			}),
			scope:New("TextLabel")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					if use(broken) then
						return Text.get(use, "cast.interruptedBar")
					end
					local c = use(channel)
					return if c then c.label else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.4,
				ZIndex = 2,
			}),
		},
	})
end

return CastBar
