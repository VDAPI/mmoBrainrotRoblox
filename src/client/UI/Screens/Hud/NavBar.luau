--!strict
-- Owner 2026-12-29 ("a mini menu at the bottom centre over the skills, Go of the stop / start kind"): the guide bar
-- stands over the cast line (Logic/HudZones `guide`) and has one button, "Stop" while the character walks there and "Go"
-- when it does not (the keys, a hit or Stop ended the walk; the target stays). It shows for a target the player chose
-- (NavTarget.Shown), not for the story's suggestion.
-- Guide bar (S25, DESIGN §23): "→ Blacksmith Dorgan · 84 m [Stop] ×" while a guide target is set
-- (UI/NavTarget, NavController keeps the distance: since 2026-12-15 to the target itself, also through the portals
-- on the way, not to the next portal), "via: <map>" when the target is on another map, a walking
-- arrow while the character walks there by itself. A click on the bar opens the world map on the target and
-- its card; × ends the guide. Under it the /navdebug line for admins.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): on a phone the bar left the minimap's column (it
-- reached the skill arc): it stands in the M zone under the cast line while the zone reaches down
-- far enough (Logic/PhoneHud `navBar`), else it takes a line of the stack ("guide", UI/HudSlots).
-- Owner 2026-11-10 ("too much text"; UI plan package A, a HUD line at most 32 characters): the bar says the target
-- and the distance only; the map the way goes through sits in the bar's tooltip ("Dorgan, via Meadows"), which also
-- shows a name the bar cut.
-- Open world S3 (audit R01 nawigacja P4/P6, 2026-12-17; UI/NavRoute, nil with the open world off: the bar as above):
-- "Kowal Dorgan · 1,2 km · ~2 min" (metres under 1 km; the name is cut first so the line keeps 32 characters), the text
-- in the warning colour when the route crosses a pass into a land above the character's level (the tooltip then names
-- that land and its level instead of the way's next map), and a "Wagon" button before × when the wagon is faster (its tooltip: both times).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NavRoute = require(script.Parent.Parent.Parent.NavRoute)
local NavTarget = require(script.Parent.Parent.Parent.NavTarget)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	ShowWindow: (id: string) -> (),
	StopGuide: () -> (),
	ToggleWalk: () -> (),
}

local ICON = 20 -- R02 ikony: the signpost / footprints before the text
local LINE = 32 -- UI-ZASADY §2: a HUD line (the guide)
local CHAR = 7.4 -- px of an average letter of the bar's text: what really fits (2026-12-28: the distance was cut off)
local WAGON_W = 64 -- the "Wagon" button
local GO_W = 60 -- the "Stop" / "Go" button
local GO_PHONE = 52

-- "84 m" under a kilometre, else "1,2 km" (the decimal mark is the language's: nav.km).
local function distanceText(use: Fusion.Use, studs: number): string
	local n = math.floor(studs)
	if n < 1000 then
		return Text.get(use, "nav.m", { n = n })
	end
	local tenths = math.floor(n / 100 + 0.5)
	return Text.get(use, "nav.km", { a = tenths // 10, b = tenths % 10 })
end

-- `name` cut (with "…") so that the line built around it keeps `limit` characters.
local function fit(name: string, rest: number, limit: number): string
	local room = limit - rest
	local length = utf8.len(name) or #name
	if length <= room or room < 4 then
		return name
	end
	local cut = utf8.offset(name, room) or (#name + 1)
	return string.sub(name, 1, cut - 1) .. "…"
end

local function NavBar(scope: Scope, props: Props): Instance
	local target = NavTarget.Target
	local compact = PhoneLayout.Compact
	local inM = PhoneLayout.Has(scope, "navBar")
	-- a phone whose M zone is too short: one line of the stack
	local slot = HudSlots.join(
		scope,
		"guide",
		scope:Computed(function(use): HudSlots.Box
			local line = Theme.Size.MinTouch
			return {
				shown = use(compact) and use(NavTarget.Shown) and not use(inM),
				w = PhoneHud.PANEL_WIDTH,
				h = line,
				line = line,
			}
		end)
	)
	local barWidth = scope:Computed(function(use): number
		if not use(compact) then
			return if use(Device.Touch) then HudZones.GUIDE.touchW else HudZones.GUIDE.w
		end
		local place = use(PhoneLayout.Places).navBar
		return if place then place.w else PhoneHud.PANEL_WIDTH
	end)
	local goWidth = scope:Computed(function(use): number
		return if use(compact) then GO_PHONE else GO_W
	end)
	-- what the buttons right of the text take: ×, Stop / Go and, when it is faster, the wagon
	local buttons = scope:Computed(function(use): number
		return Theme.Size.MinTouch + 4 + use(goWidth) + 2 + (if use(NavRoute.Wagon) then WAGON_W + 2 else 0)
	end)
	local function targetName(use: Fusion.Use, t: NavTarget.Target): string
		return if t.label then t.label elseif t.labelKey then Text.get(use, t.labelKey) else ""
	end
	-- R02 ikony: the signpost (footprints while walking there) before the text; the arrow glyph until it loads
	local iconKey = scope:Computed(function(use): string
		return UiArt.hudIcon(if use(NavTarget.Walking) then "walk" else "guide")
	end)
	local pictured = ArtIcon.Shown(scope, iconKey)
	local text = scope:Computed(function(use): string
		local t = use(target)
		if not t then
			return ""
		end
		local distance = math.floor(use(NavTarget.Distance) or 0)
		local name = targetName(use, t)
		local eta = use(NavRoute.Eta)
		local wagon = use(NavRoute.Wagon) ~= nil
		local px = use(barWidth) - use(buttons) - ICON - 16
		local limit = math.min(LINE, math.floor(px / CHAR))
		local line
		if eta then
			-- S3: the whole walk, its length and time
			local d = distanceText(use, distance)
			-- (beside the "Wagon" button the length only: its tooltip has the times)
			local tail = if eta < 60 or wagon
				then Text.get(use, "nav.barTailNear", { d = d })
				else Text.get(use, "nav.barTail", { d = d, minutes = math.ceil(eta / 60) })
			local rest = (utf8.len(tail) or #tail) + 3
			line = `{fit(name, rest, limit)} · {tail}`
		else
			local rest = #tostring(distance) + 5
			line = Text.get(use, "nav.bar", { name = fit(name, rest, limit), n = distance })
		end
		if use(pictured) or UiArtState.waiting(use, use(iconKey)) then
			return line
		end
		local arrow = if use(NavTarget.Walking) then "»" else "→"
		return `{arrow} {line}`
	end)

	local stackAt = HudSlots.position(scope, slot)
	local overCast = HudSlots.point(scope, "guide", 0.5, 1)
	local frame = scope:New("Frame")({
		Name = "NavBar",
		AnchorPoint = scope:Computed(function(use): Vector2
			return if use(compact) then Vector2.zero else Vector2.new(0.5, 1)
		end),
		Position = scope:Computed(function(use): UDim2
			if not use(compact) then
				return use(overCast)
			end
			local place = use(PhoneLayout.Places).navBar
			return if place then UDim2.fromOffset(place.x, place.y) else use(stackAt)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(barWidth), 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			if not (use(NavTarget.Shown) or use(NavTarget.Debug) ~= nil) then
				return false
			end
			return not use(compact) or use(inM) or use(slot) ~= nil
		end),
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			scope:New("Frame")({
				Name = "Bar",
				LayoutOrder = 1,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(barWidth), Theme.Size.MinTouch)
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Visible = NavTarget.Shown,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						Color = Theme.Brass.Line,
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					}),
					scope:New("TextButton")({
						Name = "Open",
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, -use(buttons), 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = text,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(NavRoute.WarnLevel) then Theme.Iron.Warning else Theme.Brass.Bright
						end),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[OnEvent("Activated")] = function()
							local t = Fusion.peek(target)
							if not t then
								return
							end
							NavTarget.MapFocus:set({
								map = t.map,
								x = t.x,
								z = t.z,
								zoom = 3,
								card = if t.kind
										and t.id
										and t.kind ~= "point"
									then { kind = t.kind, id = t.id, extra = { map = t.map, x = t.x, z = t.z } } :: any
									else nil,
							})
							props.ShowWindow("map")
						end,
						[Children] = {
							scope:New("UIPadding")({
								PaddingLeft = scope:Computed(function(use): UDim
									return UDim.new(0, if use(pictured) then 10 + ICON + 4 else 10)
								end),
							}),
							ArtIcon.Image(scope, {
								Key = iconKey,
								Name = "Icon",
								AnchorPoint = Vector2.new(1, 0.5),
								Position = UDim2.new(0, -4, 0.5, 0),
								Size = UDim2.fromOffset(ICON, ICON),
							}),
						},
					}),
					scope:New("TextButton")({
						-- S3: a faster wagon (UI/NavRoute): walks to the wagoner of this land's outpost
						Name = "Wagon",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(1, -Theme.Size.MinTouch - 4 - use(goWidth) - 2, 0.5, 0)
						end),
						Size = UDim2.new(0, WAGON_W, 1, -8),
						Visible = scope:Computed(function(use): boolean
							return use(NavRoute.Wagon) ~= nil
						end),
						BackgroundColor3 = Theme.Iron.Raised,
						Text = Text.T(scope, "nav.wagon"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Brass.Bright,
						[OnEvent("Activated")] = function()
							NavRoute.TakeWagon()
						end,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							scope:New("UIStroke")({
								Color = Theme.Brass.Line,
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							}),
						},
					}),
					scope:New("TextButton")({
						Name = "Walk",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -Theme.Size.MinTouch - 4, 0.5, 0),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(0, use(goWidth), 1, if use(compact) then 0 else -8)
						end),
						BackgroundColor3 = scope:Computed(function(use): Color3
							return if use(NavTarget.Walking) then Theme.Iron.Raised else Theme.Accent.Deep
						end),
						Text = scope:Computed(function(use): string
							return Text.get(use, if use(NavTarget.Walking) then "nav.halt" else "nav.go")
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Plain,
						[OnEvent("Activated")] = props.ToggleWalk,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							scope:New("UIStroke")({
								Color = Theme.Brass.Line,
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							}),
						},
					}),
					scope:New("TextButton")({
						Name = "Stop",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -2, 0.5, 0),
						Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
						BackgroundTransparency = 1,
						Text = "×",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						[OnEvent("Activated")] = props.StopGuide,
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Debug",
				LayoutOrder = 0,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(barWidth), 0)
				end),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = Theme.HudAlpha,
				Visible = scope:Computed(function(use): boolean
					return use(NavTarget.Debug) ~= nil
				end),
				Text = scope:Computed(function(use): string
					return use(NavTarget.Debug) or ""
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Danger,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		},
	})
	local bar = frame:FindFirstChild("Bar")
	local open = bar and bar:FindFirstChild("Open")
	if open and open:IsA("GuiObject") then
		Tooltip.attach(
			scope,
			open,
			scope:Computed(function(use): string
				local t = use(target)
				if not t then
					return ""
				end
				-- S3: the soft gate of a pass (the route leads on anyway): the land and its level
				local level = use(NavRoute.WarnLevel)
				local land = Maps.get(use(NavRoute.WarnMap) or "")
				if level and land then
					return Text.get(use, "nav.barWarn", { map = Text.get(use, land.nameKey), level = level })
				end
				local via = use(NavTarget.Via)
				local map = if via then Maps.get(via) else nil
				if map then
					return Text.get(use, "nav.barVia", { name = targetName(use, t), map = Text.get(use, map.nameKey) })
				end
				return targetName(use, t)
			end)
		)
	end
	local wagon = bar and bar:FindFirstChild("Wagon")
	if wagon and wagon:IsA("GuiObject") then
		Tooltip.attach(
			scope,
			wagon,
			scope:Computed(function(use): string
				local offer = use(NavRoute.Wagon)
				if not offer then
					return ""
				end
				return Text.get(use, "nav.wagonTip", {
					minutes = math.max(1, math.ceil(offer.seconds / 60)),
					total = math.max(1, math.ceil(offer.walk / 60)),
				})
			end)
		)
	end
	return frame
end

return NavBar
