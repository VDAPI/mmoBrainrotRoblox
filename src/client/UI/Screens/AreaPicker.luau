--!strict
-- "Where to?" window (S22, DESIGN §3.6): the monster areas of a region map for a portal or a city gate.
-- Rows sorted by level. The lowest area is selected at first; "Set off" (or Enter) travels. Warnings of the portal (red
-- zone, map above your level) sit on top. Works with touch: tall rows in a scrolling list.
-- S33: the hunting ground profile ("⚡ Fast EXP · EXP ×1 · items ×0.6 · gold ×0.7"), "Recommended" on the best area of
-- every profile; owner 2026-11-10 ("zbyt szczegółowe opisy"): the profile's description behind an (i).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's window parts: "Set off"
-- is the window's pinned footer (Window.Parts `Footer`) and the list fills what the header line and the warnings leave
-- (UIFlexItem), so no fixed reserve under it can cut a row or leave a gap.
-- Review 2026-11-11: the column and the rows are Logic/WorldLayout's AREA_PICKER; the portal passes its two dangers as
-- one line (WorldController).
-- Owner 2026-12-09 ("żeby była sama nazwa, a to w opcji rozwijanej, wtedy będzie czytelniej, np. po kliknięciu"): a row
-- is the area's name (Components/FoldRow: the level band's stripe, "🔒" when locked, "◈" on an active contract's hunting
-- ground, "★" when recommended). A click selects it and folds out the rest: the levels in the band colour with
-- "★ Recommended" / "◈ Contract" / "from level X", the monsters, the hunting ground's EXP, items and gold with its (i).
-- A second click folds it back and keeps the choice. A locked area folds out too, to be read; it is never the choice.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local AreaProfileText = require(script.Parent.Parent.AreaProfileText)
local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Button = require(script.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Device)
local FoldRow = require(script.Parent.Parent.Components.FoldRow)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ScrollFade = require(script.Parent.Parent.Components.ScrollFade)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Window = require(script.Parent.Parent.Components.Window)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	MapId: Fusion.UsedAs<string?>,
	Warnings: Fusion.UsedAs<{ string }>,
	Selected: Fusion.Value<string?>,
	-- owner 2026-12-09: the area whose levels, monsters and hunting ground are folded out (nil: names only)
	Open: Fusion.Value<string?>,
	Busy: Fusion.UsedAs<boolean>,
	OnGo: () -> (),
}

local A = WorldLayout.AREA_PICKER
-- the open area's hunting ground line leaves room for its (i)
local INFO_ROOM = 30

local GO = 340 -- the button, wide enough for the longest place's name
local CONTRACT_HEX = "#" .. Theme.Paper.Heading:ToHex()

-- The tag after an open area's levels: "from level X" when locked, else S99 "◈ Contract" and "★ Recommended".
local function tagText(use: Fusion.Use, area: any, locked: boolean, recommended: boolean, contract: boolean): string
	if locked then
		return Text.get(use, "portal.choose.fromLevel", { level = area.lv[1] })
	end
	local parts: { string } = {}
	if contract then
		table.insert(parts, `<font color="{CONTRACT_HEX}">{Text.get(use, "portal.choose.contract")}</font>`)
	end
	if recommended then
		table.insert(parts, Text.get(use, "portal.choose.recommended"))
	end
	return table.concat(parts, "  ")
end

-- The marks after a folded area's name: the tag's pictures alone.
local function marksOf(locked: boolean, recommended: boolean, contract: boolean): { { art: string, glyph: string } }
	local parts: { { art: string, glyph: string } } = {}
	if locked then
		return parts
	end
	if contract then
		table.insert(parts, { art = UiArt.hudIcon("target"), glyph = "◈" })
	end
	if recommended then
		table.insert(parts, { art = UiArt.hudIcon("star"), glyph = "★" })
	end
	return parts
end

local function kindsText(use: Fusion.Use, kinds: { string }): string
	local names = {}
	for _, kind in kinds do
		local def = Monsters.get(kind)
		if def then
			table.insert(names, Text.get(use, def.nameKeys.normal))
		end
	end
	return table.concat(names, " · ")
end

-- The open area's hunting ground: its line in the profile's colour (wrapped when it must) and the (i) of what it feels
-- like at its right.
local function profileLine(s: Scope, order: number, text: string, color: Color3, info: string, dim: boolean): Instance
	return s:New("Frame")({
		Name = "Profile",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("TextLabel")({
				Name = "Line",
				Size = UDim2.new(1, -INFO_ROOM, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = text,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color,
				TextTransparency = if dim then 0.4 else 0,
			}),
			InfoTip.new(s, {
				Name = "ProfileInfo",
				Text = info,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
			}),
		},
	})
end

-- The colours of the rows' stripes, a line each, and the star.
local function bandKey(use: Fusion.Use): string
	local lines = {}
	for _, band in { "grey", "green", "white", "yellow", "red" } do
		local hex = Theme.readableHex((LevelBand.COLORS :: any)[band], "paper")
		table.insert(lines, `<font color="{hex}">■</font> {Text.get(use, `worldmap.band.{band}`)}`)
	end
	table.insert(lines, `★ {Text.get(use, "portal.choose.star")}`)
	return table.concat(lines, "\n")
end

local function AreaPicker(scope: Scope, props: Props): Window.Parts
	local level = State.Value({ "character", "level" })
	-- S99: the hunting ground of the active hunting contract gets "◈ Contract" (the default choice stays, S22); S134k: of
	-- every active one
	local contractState = State.Value({ "character", "quests", "contract" })

	-- a phone's compact rows (Logic/WorldLayout.areaPicker)
	local compact = scope:Computed(function(use): boolean
		return WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact)) == "phone"
	end)

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local mapId = use(props.MapId)
		local playerLevel = use(level) or 1
		local small = use(compact)
		local list = {}
		local best = AreaAdvice.bestByProfile(playerLevel, mapId or "")
		-- S134k: every hunting ground of an active, unfinished contract
		local contractAreas: { [string]: boolean } = {}
		for _, taken in Contracts.activeList(Contracts.stateOf({ contract = use(contractState) })) do
			if not Contracts.isTakenComplete(taken) then
				contractAreas[taken.contract.area] = true
			end
		end
		for i, area in AreaAdvice.sorted(mapId or "") do
			local locked = AreaAdvice.locked(area, playerLevel)
			local bandHex = LevelBand.COLORS[AreaAdvice.bandOf(area, playerLevel)]
			local recommended = best[area.profile or "none"] == area
			local contract = contractAreas[area.id] == true
			local profile = AreaProfiles.get(area.profile)
			-- what the open row shows, in the language of the moment: the levels in the band colour with the tag, the
			-- monsters, the hunting ground
			local levels = Text.get(use, "portal.choose.levels", { min = area.lv[1], max = area.lv[2] })
			local tag = tagText(use, area, locked, recommended, contract)
			local head = `<b><font color="{Theme.readableHex(bandHex, "paper")}">{levels}</font></b>`
			local levelsText = if tag ~= "" then `{head}   {tag}` else head
			local monsters = Text.get(use, "portal.choose.monsters", { list = kindsText(use, area.kinds) })
			local profileText = if profile
				then `{AreaProfileText.tag(use, profile)} · {AreaProfileText.mults(use, profile)}`
				else nil
			local profileInfo = if profile
				then `{AreaProfileText.tag(use, profile)}: {Text.get(use, profile.descKey)}`
				else ""
			table.insert(
				list,
				FoldRow.new(s, {
					Name = area.id,
					LayoutOrder = i,
					Title = Text.get(use, area.nameKey),
					Height = if small then A.compactRow else A.row,
					Locked = locked,
					Stripe = Theme.tint(bandHex),
					MarkArts = marksOf(locked, recommended, contract),
					Selected = s:Computed(function(use2): boolean
						return use2(props.Selected) == area.id
					end),
					Open = s:Computed(function(use2): boolean
						return use2(props.Open) == area.id
					end),
					OnToggle = function()
						if Fusion.peek(props.Open) == area.id then
							props.Open:set(nil)
							return
						end
						props.Open:set(area.id)
						if not locked then
							props.Selected:set(area.id)
						end
					end,
					Build = function(b: Scope): { Instance }
						local lines = {
							FoldRow.line(
								b,
								1,
								levelsText,
								if locked then Theme.Paper.TextMuted else Theme.Paper.Heading,
								true,
								true
							),
							FoldRow.line(b, 2, monsters),
						}
						if profile and profileText then
							table.insert(
								lines,
								profileLine(b, 3, profileText, AreaProfileText.color(profile), profileInfo, locked)
							)
						end
						return lines
					end,
				})
			)
		end
		return list
	end)

	local warningText = scope:Computed(function(use): string
		return table.concat(use(props.Warnings) or {}, "\n")
	end)
	local hasWarnings = scope:Computed(function(use): boolean
		return #(use(props.Warnings) or {}) > 0
	end)

	local function startAt(): number
		local chosen = Fusion.peek(props.Selected)
		for i, area in AreaAdvice.sorted(Fusion.peek(props.MapId) or "") do
			if area.id == chosen then
				local height = if Fusion.peek(compact) then A.compactRow else A.row
				return math.max(0, i - 3) * (height + A.rowGap) * Fusion.peek(Scale.Value) -- screen pixels
			end
		end
		return 0
	end

	-- UI review 2: scrolled to its end the list still starts with a whole row: what is left of a row stands under the
	-- last one
	local listSize = scope:Value(Vector2.zero)
	local spare = scope:Computed(function(use): number
		local step = (if use(compact) then A.compactRow else A.row) + A.rowGap
		local shown = use(listSize).Y / use(Scale.Value)
		return if shown > 0 then math.floor((shown - A.pad + A.rowGap) % step) else 0
	end)

	local list = scope:New("ScrollingFrame")({
		Name = "List",
		Size = UDim2.fromScale(1, 1),
		-- UI review 2: opens with the preselected area in view, two rows over it
		CanvasPosition = Vector2.new(0, startAt()),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Fusion.Out("AbsoluteSize")] = listSize,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, A.rowGap),
			}),
			-- the selected row's frame keeps its room at the top and the left edge
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, A.pad),
				PaddingLeft = UDim.new(0, A.pad),
				PaddingBottom = scope:Computed(function(use): UDim
					return UDim.new(0, use(spare))
				end),
			}),
			rows :: any,
		},
	})
	local content = {
		scope:New("Frame")({
			Name = "AreaPicker",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, A.gap),
				}),
				InfoLine.new(scope, {
					Name = "Header",
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, A.header),
					Text = scope:Computed(function(use): string
						local map = Maps.get(use(props.MapId) or "")
						return Text.get(use, "portal.choose.header", {
							map = if map then Text.get(use, map.nameKey) else "",
							level = use(level) or 1,
						})
					end),
					Info = scope:Computed(bandKey), -- UI review 2: what the stripes' colours say
					Font = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
				}),
				scope:New("TextLabel")({
					Name = "Warnings",
					LayoutOrder = 2,
					Visible = hasWarnings,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = warningText,
					TextWrapped = true,
					TextXAlignment = Enum.TextXAlignment.Left,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Warning,
				}),
				scope:New("Frame")({
					Name = "ListArea",
					LayoutOrder = 3,
					-- the rest of the body above the footer, whatever the warnings take
					Size = UDim2.fromScale(1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
						list,
						ScrollFade(scope, list, {
							Color = Theme.Paper.Surface,
							Position = UDim2.fromScale(0, 1),
							Width = UDim.new(1, -10),
						}),
					},
				}),
			},
		}),
	}
	return {
		Content = content,
		Footer = Button(scope, {
			Name = "Go",
			Size = UDim2.fromOffset(GO, Theme.Size.ButtonHeight),
			Variant = "primary",
			-- a locked area is never the choice (the lowest one is chosen at first, even when it is locked)
			Disabled = scope:Computed(function(use): boolean
				local area = Areas.areaById(use(props.Selected) or "")
				return use(props.Busy) or area == nil or AreaAdvice.locked(area, use(level) or 1)
			end),
			Text = scope:Computed(function(use): string
				local area = Areas.areaById(use(props.Selected) or "")
				local go = Text.get(use, "portal.choose.go")
				return if area then `{go}: {Text.get(use, area.nameKey)}` else go
			end),
			OnClick = props.OnGo,
		}),
	}
end

return AreaPicker
