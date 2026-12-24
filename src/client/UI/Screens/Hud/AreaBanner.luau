--!strict
-- Small banner at the top when entering a monster area (S20, DESIGN §3.6): "Bandits' Road · 9–14" in the
-- level difference colour, 2.5 s. S33: the hunting ground profile's icon after it and its name below.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"; owner question 4,
-- default): it says the same as the minimap's caption, so it stays short: the name and the levels only (the profile
-- stays on the minimap and the map card), 3 s, as one of UI/Notify's banners in the band under the target (a phone's
-- M zone); a newer area's banner takes the older one's place at once. The HUD still mounts this (an empty folder).
-- HUD R02 komunikaty P4 (one entry banner): Hud/ZoneBanner owns the entry banner now and watches AreaState.Banner
-- itself (the area's name, "Lv 34–39" and the zone's chip in one line without a box), so entering a hunting ground no
-- longer shows two banners one after the other. This module keeps only the cave room's short name (audit Jaskinie P1,
-- merged 2026-12-16) and returns an empty folder.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AreaState = require(script.Parent.Parent.Parent.AreaState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local ROOM_SECONDS = 2 -- audit 2026-12-15: a cave room's name, short
local ROOM_W = 320

-- The banner's look: one line in the level difference colour; `marks` stars before it (2026-12-24: pictures, not ★★).
local MARK = 22
local function look(line: string, color: Color3, marks: number): (Scope, Notify.Live) -> Instance
	return function(s: Scope, live: Notify.Live): Instance
		local lead = marks * MARK
		local stars: { Instance } = {}
		for i = 1, marks do
			table.insert(
				stars,
				ArtIcon(s, {
					Name = "Star",
					Key = UiArt.hudIcon("star"),
					Glyph = "★",
					GlyphColor = color,
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, Theme.Padding.Small + (i - 1) * MARK, 0.5, 0),
					Size = UDim2.fromOffset(MARK - 2, MARK - 2),
					Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Body },
				})
			)
		end
		return s:New("Frame")({
			Name = "AreaBanner",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Iron.Sunken,
			BackgroundTransparency = Theme.HudAlpha,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("TextLabel")({
					Name = "Label",
					Position = UDim2.fromOffset(Theme.Padding.Small + lead, 0),
					-- as much room on the right: the name stays in the middle
					Size = UDim2.new(1, -2 * (Theme.Padding.Small + lead), 1, 0),
					BackgroundTransparency = 1,
					Text = line,
					FontFace = Theme.Fonts.Display,
					TextSize = if live.phone then Theme.TextSize.Body else Theme.TextSize.Large,
					TextColor3 = color,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.3,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				stars :: any,
			},
		})
	end
end

local function AreaBanner(scope: Scope): Instance
	local handle: Notify.Handle? = nil
	table.insert(scope, function()
		if handle then
			handle.close()
		end
	end)
	-- Audit "Jaskinie" P1 (2026-12-15): entering a cave room, its name for ROOM_SECONDS (two stars in an Elite II's room),
	-- in the cave's colour
	scope:Observer(AreaState.RoomBanner):onChange(function()
		local banner = Fusion.peek(AreaState.RoomBanner)
		if not banner then
			return
		end
		local name = Text.now(banner.room.nameKey)
		if handle then
			handle.close()
		end
		handle = Notify.push({
			class = "banner",
			tone = "area",
			text = name,
			seconds = ROOM_SECONDS,
			w = ROOM_W,
			height = function(phone: boolean): number
				return if phone then 36 else 40
			end,
			build = look(name, Theme.readable(UiPalette.map.catRoom, "iron"), if banner.room.elite2 then 2 else 0),
		})
	end)
	return scope:New("Folder")({ Name = "AreaBanner" })
end

return AreaBanner
