--!strict
-- Audit R01 P1 (owner 2026-12-15: "the guild bonus visible in the HUD"): the guild's emblem in the effects row under
-- the portrait, at the effect icons' size, in the banner's colour. While a feast runs it gets a gold frame and the
-- countdown to the first feast's end under it; hover (PC) or long press (touch) lists where the bonus comes from, one
-- source a line ("Mądrość 10: +20% EXP", "Uczta Łowców: +10% EXP (1 h 12 min)", "Zryw: ..."). No guild, no icon.
-- The sources are Logic/GuildBonus (the server's stat sources split the same way: GuildService), their lines
-- UI/GuildText.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildText = require(script.Parent.Parent.Parent.GuildText)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildBonus = require(ReplicatedStorage.Shared.Logic.GuildBonus)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local TICK = 1 -- countdown refresh (seconds)

local GuildBadge = {}

-- `side`: the effect icons' side (Hud/init EFFECT_ICON).
function GuildBadge.new(scope: Scope, side: number, layoutOrder: number): Instance
	local guild = State.Value({ "guild" })
	local now = scope:Value(Clock.now())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= TICK then
				accumulator = 0
				now:set(Clock.now())
			end
		end)
	)

	local inGuild = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and g.id ~= nil
	end)
	local feastLeft = scope:Computed(function(use): number
		return GuildBonus.soonest(use(guild), use(now))
	end)
	local feasting = scope:Computed(function(use): boolean
		return use(feastLeft) > 0
	end)
	local colour = scope:Computed(function(use): Color3
		local g = use(guild)
		local id = if type(g) == "table" and type(g.banner) == "table" then g.banner.c else nil
		return Theme.tint(GuildBanners.colour(id).hex)
	end)
	local emblem = scope:Computed(function(use): GuildBanners.Emblem
		local g = use(guild)
		local id = if type(g) == "table" and type(g.banner) == "table" then g.banner.e else nil
		return GuildBanners.emblem(id)
	end)

	local frame = scope:New("Frame")({
		Name = "GuildBonus",
		LayoutOrder = layoutOrder,
		Size = UDim2.fromOffset(side, side + 16),
		BackgroundTransparency = 1,
		Active = true,
		Visible = inGuild,
		[Children] = {
			scope:New("Frame")({
				Name = "Emblem",
				Size = UDim2.fromOffset(side, side),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				[Children] = {
					ArtIcon(scope, {
						Key = scope:Computed(function(use): string?
							return UiArt.banner(use(emblem).id)
						end),
						Glyph = scope:Computed(function(use): string
							return use(emblem).glyph
						end),
						GlyphColor = colour,
						Size = UDim2.fromScale(1, 1),
						Label = { TextScaled = true, FontFace = Theme.Fonts.BodyBold },
					}) :: any,
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					-- the banner's colour; gold and thicker while a feast runs
					scope:New("UIStroke")({
						Color = scope:Computed(function(use): Color3
							return if use(feasting) then Theme.Brass.Bright else use(colour)
						end),
						Thickness = scope:Computed(function(use): number
							return if use(feasting) then Theme.Stroke.Thick else Theme.Stroke.Normal
						end),
					}),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, 5),
						PaddingBottom = UDim.new(0, 5),
						PaddingLeft = UDim.new(0, 5),
						PaddingRight = UDim.new(0, 5),
					}),
				},
			}),
			-- the countdown of the first feast to end (empty without a feast)
			scope:New("TextLabel")({
				Name = "Countdown",
				Position = UDim2.fromOffset(-8, side),
				Size = UDim2.fromOffset(side + 16, 16),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local left = use(feastLeft)
					return if left > 0 then Time.format(left) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.3,
			}),
		},
	})

	local tooltip = scope:Computed(function(use): string
		local g = use(guild)
		if type(g) ~= "table" then
			return ""
		end
		local lines = GuildText.lines(use, g, use(now))
		if #lines == 0 then
			table.insert(lines, Text.get(use, "guild.hud.none"))
		end
		table.insert(lines, 1, tostring(g.name or ""))
		return table.concat(lines, "\n")
	end)
	Tooltip.attach(scope, frame :: GuiObject, tooltip)
	return frame
end

return GuildBadge
