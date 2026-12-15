--!strict
-- Channel bar above the skill bar: channelled skills (Evocation, Prayer — state `skills.channel`) and the
-- teleport stones (state `travel`), gathering (state `gather`) and quest interactions (S27, state `questUse`). Fills
-- over the channel time; disappears when done or interrupted. S76: aiming (castTime, `kind = "castTime"`) reads
-- "Aiming: <skill>" in the danger colour. S96: mounting (state `mountCast` = { endsAt, duration, label }).
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): it stands in the zone map's cast line
-- (Logic/HudZones `castLine` on PC and a tablet, Logic/PhoneHud `castBar` on a phone), which it shares with the weapon
-- pool's name (Hud/PoolLabel): while a cast runs the bar wins and the name waits.
-- HUD R02 (package `pasek`, audit hud.pasek P5): the line of the PC console (300 x 22, Logic/HudZones `castLine`): the
-- cast's icon in a ring at its left end (the skill's picture or glyph; a HUD icon for a mount, a teleport, gathering),
-- its name, the seconds left at the right, a bright edge at the fill's front; a cast that ends before its time reads
-- "Interrupted" in red for 0.5 s with the fill frozen where it stopped. The clock runs only while something shows.
-- The player may move, scale and hide it (HudSlots.bind "castBar").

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

type Channel = {
	label: string,
	endsAt: number,
	duration: number,
	aiming: boolean?,
	art: string?, -- the icon's picture key (UiArt)
	glyph: string, -- its glyph until the picture is in
}
-- A cast that ended early: its fill stays where it stopped, red, for INTERRUPTED_FOR seconds.
type Stopped = { progress: number }

local INTERRUPTED_FOR = 0.5
-- a cast whose state went away this close to its end finished (the server's clear can arrive a little early)
local END_SLACK = 0.15
local ICON = 26 -- the ring at the left end (a little over the 22-px line)

local function CastBar(scope: Scope): Instance
	local skillChannel = State.Value({ "skills", "channel" })
	local travel = State.Value({ "travel" })
	local gather = State.Value({ "gather" })
	local questUse = State.Value({ "questUse" }) -- S27: holding a quest interaction
	local mountCast = State.Value({ "mountCast" }) -- S96: mounting
	local now = scope:Value(Workspace:GetServerTimeNow())
	local stopped = scope:Value(nil :: Stopped?)

	local channel = scope:Computed(function(use): Channel?
		local t = use(travel)
		if type(t) == "table" and t.endsAt then
			return {
				label = Text.get(use, if type(t.label) == "string" then t.label else "teleport.channel"),
				endsAt = t.endsAt,
				duration = t.duration or 5,
				art = UiArt.hudIcon("map"),
				glyph = "◎",
			}
		end
		local m = use(mountCast)
		if type(m) == "table" and m.endsAt then
			return {
				label = Text.get(use, if type(m.label) == "string" then m.label else "mount.casting"),
				endsAt = m.endsAt,
				duration = m.duration or 1.5,
				art = UiArt.hudIcon("mount"),
				glyph = "◆",
			}
		end
		local u = use(questUse)
		if type(u) == "table" and u.endsAt then
			return {
				label = Text.get(use, if type(u.label) == "string" then u.label else "quest.use.default"),
				endsAt = u.endsAt,
				duration = u.duration or 2,
				art = UiArt.hudIcon("quests"),
				glyph = "◆",
			}
		end
		local g = use(gather)
		if type(g) == "table" and g.endsAt then
			return {
				label = Text.get(use, if g.category == "ore" then "gather.mining" else "gather.picking"),
				endsAt = g.endsAt,
				duration = g.duration or 2,
				art = nil,
				glyph = if g.category == "ore" then "⚒" else "☘",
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
				art = if skill then UiArt.skill(skill.id) else nil,
				glyph = if skill then skill.glyph else "◆",
			}
		end
		return nil
	end)

	-- the clock runs only while a cast or its "Interrupted" shows
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			if Fusion.peek(channel) ~= nil or Fusion.peek(stopped) ~= nil then
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)

	local function progressOf(c: Channel, t: number): number
		return math.clamp(1 - (c.endsAt - t) / math.max(0.1, c.duration), 0, 1)
	end

	-- a cast that went away (or was replaced) before its end was interrupted
	local last: Channel? = nil
	local token = 0
	scope:Observer(channel):onChange(function()
		local c = Fusion.peek(channel)
		local before = last
		last = c
		if c ~= nil then
			stopped:set(nil) -- a cast holds the line (a new one replaces an old one's end at once)
			return
		end
		if before == nil or Workspace:GetServerTimeNow() >= before.endsAt - END_SLACK then
			return
		end
		token += 1
		local mine = token
		stopped:set({ progress = progressOf(before, Workspace:GetServerTimeNow()) })
		task.delay(INTERRUPTED_FOR, function()
			if token == mine then
				stopped:set(nil)
			end
		end)
	end)

	local progress = scope:Computed(function(use): number
		local s = use(stopped)
		if s then
			return s.progress
		end
		local c = use(channel)
		return if c then progressOf(c, use(now)) else 0
	end)
	local fillColor = scope:Computed(function(use): Color3
		if use(stopped) then
			return Theme.Badge.Req
		end
		local c = use(channel)
		return if c and c.aiming then Theme.Resource.Hp else Theme.Resource.Mana
	end)
	local artKey = scope:Computed(function(use): string?
		local c = use(channel)
		return if c then c.art else nil
	end)

	local root = scope:New("Frame")({
		Name = "CastBar",
		-- W29: under the target frame on a phone in landscape (Logic/PhoneHud)
		AnchorPoint = PhoneLayout.Anchor(scope, "castBar", Vector2.zero),
		Position = PhoneLayout.Position(scope, "castBar", HudSlots.at(scope, "castLine")),
		Size = PhoneLayout.Size(scope, "castBar", HudSlots.sizeOf(scope, "castLine")),
		BackgroundColor3 = Theme.Resource.Track,
		Visible = scope:Computed(function(use): boolean
			if use(stopped) ~= nil then
				return true
			end
			local c = use(channel)
			return c ~= nil and use(now) < c.endsAt
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({
				Color = scope:Computed(function(use): Color3
					return if use(stopped) then Theme.Badge.Urgent else Theme.Brass.Line
				end),
				Thickness = Theme.Stroke.Thin,
			}),
			scope:New("Frame")({
				Name = "Fill",
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromScale(use(progress), 1)
				end),
				BackgroundColor3 = fillColor,
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					-- the fill's lit top
					scope:New("UIGradient")({
						Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(190, 190, 190)),
						Rotation = 90,
					}),
				},
			}),
			-- the bright edge at the fill's front
			scope:New("Frame")({
				Name = "Edge",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromScale(use(progress), 0.5)
				end),
				Size = UDim2.new(0, 3, 1, 4),
				BackgroundColor3 = Theme.Glow.Hot,
				BorderSizePixel = 0,
				Visible = scope:Computed(function(use): boolean
					local p = use(progress)
					return use(stopped) == nil and p > 0.02 and p < 0.99
				end),
				ZIndex = 2,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			}),
			-- the cast's icon in a ring at the left end
			scope:New("Frame")({
				Name = "Icon",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0, 2, 0.5, 0),
				Size = UDim2.fromOffset(ICON, ICON),
				BackgroundColor3 = Theme.Iron.Sunken,
				ZIndex = 3,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Normal }),
					ArtIcon(scope, {
						Key = artKey,
						Glyph = scope:Computed(function(use): string
							local c = use(channel)
							return if c then c.glyph else ""
						end),
						GlyphColor = Theme.Glow.Hot,
						ImageScale = 0.8,
						ZIndex = 3,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Label",
				Position = UDim2.fromOffset(ICON / 2 + 8, 0),
				Size = UDim2.new(1, -(ICON / 2 + 8) - 56, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					if use(stopped) then
						return Text.get(use, "hud.cast.interrupted")
					end
					local c = use(channel)
					return if c then c.label else ""
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(stopped) then Theme.Badge.ReqText else Theme.Iron.Text
				end),
				TextStrokeTransparency = 0.4,
				ZIndex = 2,
			}),
			-- the seconds left at the right end
			scope:New("TextLabel")({
				Name = "Seconds",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -8, 0, 0),
				Size = UDim2.new(0, 52, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local c = use(channel)
					if use(stopped) or not c then
						return ""
					end
					local left = math.max(0, c.endsAt - use(now))
					local mark = Text.get(use, "format.decimal") -- "1,8 s" in Polish
					return Text.get(use, "hud.cast.seconds", {
						s = (string.gsub(string.format("%.1f", left), "%.", mark)),
					})
				end),
				TextXAlignment = Enum.TextXAlignment.Right,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.4,
				ZIndex = 2,
			}),
		},
	})
	HudSlots.bind(scope, "castBar", root :: GuiObject)
	return root
end

return CastBar
