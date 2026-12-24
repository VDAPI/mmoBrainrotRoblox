--!strict
-- Party finder board (S134f, DESIGN §17): the "Parties" tab of the party window. No free text (moderation).
-- Audit 2026-12-15 (owner: "akceptuję wszystko"; mock-up "Drużyny"):
--   * on top one click: "Looking for a party here" posts the target the player stands at (Logic/PartyFinder.quick: the
--     hunting ground, else a fitting boss; UI/FinderNav.open presets one from the dungeon gate, a map card, an event
--     panel) with the data's band; "Set ▸" unfolds the whole form: the kind, the target from a list grouped by region,
--     the band narrowed with -/+ (Logic/PartyFinder.clampBand), the wanted classes, "I accept by hand" and "Renew by
--     itself", Post / Remove.
--   * the list (state branch `finder`, sent only while this tab is open: FinderWatch): this server's listings, then the
--     other servers' ("Join ›" moves the player to the leader's server). One line each: the kind's picture, the target,
--     the band coloured by Logic/LevelBand against the player, the party's class emblems and empty circles for free
--     places (a wanted class's emblem faded in a brass ring), "Guide", "Join" (greyed out with a short reason; canJoin
--     is the same rule as the server) and (i) with the leader, the time left and the whole reason.
--   * an empty board offers the one-click listing and says how many players near the level are on the server.
-- Owner 2026-11-10 (UI plan E, Logic/WorldLayout.FINDER): the form's cells are 290 px.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AreaState = require(script.Parent.Parent.AreaState)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Device)
local FinderNav = require(script.Parent.Parent.FinderNav)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PartyFinder = require(ReplicatedStorage.Shared.Logic.PartyFinder)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Kind = PartyFinder.Kind
type Listing = PartyFinder.Listing
type Target = PartyFinder.Target

export type Props = {
	-- Guide to a place (map-relative); nil = no "Guide" buttons.
	Guide: ((place: PartyFinder.Place, labelKey: string) -> ())?,
	-- audit lochy-R01 P3: the target picked at first ("Find a party" at a boss gate); nil = the nearest one
	Preset: { kind: string, id: string }?,
}

local ROW = 52
local DOT = 24
local MAX = Config.PartyFinder.maxMembers
local CELL = WorldLayout.FINDER
-- the row's right part: band, the party's circles, Guide, Join, (i)
local BAND_W = 64
local JOIN_W = 112
local GUIDE_W = 40
local RIGHT_W = BAND_W + MAX * (DOT + 2) + GUIDE_W + JOIN_W + 26 + 5 * 6

local invoke = NetCall.invoke

local KIND_ICON: { [string]: string } = {
	boss = "boss",
	elite2 = "lair",
	invasion = "elite",
	worldboss = "worldboss",
	ground = "area",
}

local function small(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

local function hlist(scope: Scope, gap: number, align: Enum.HorizontalAlignment?): Instance
	return scope:New("UIListLayout")({
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = align or Enum.HorizontalAlignment.Left,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, gap),
	})
end

-- A class emblem in a round frame (the class's first letter until the sheet is loaded; the glyphs showed Roblox's
-- logo, owner 2026-12-09). `wanted` = a free place a wanted class may take: faded in a brass ring.
local function classDot(scope: Scope, order: number, classId: string?, wanted: boolean): Instance
	local class = if classId then Classes.get(classId) else nil
	local filled = class ~= nil and not wanted
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.fromOffset(DOT, DOT),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if filled then 0 else 1,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if wanted then Theme.Brass.Bright else Theme.Paper.TextMuted,
				Thickness = if wanted then 2 else 1,
				Transparency = if filled or wanted then 0 else 0.45,
			}),
			if classId and class
				then (ArtIcon :: any)(scope, {
					Key = UiArt.classEmblem(classId),
					Glyph = string.sub(classId, 1, 1),
					GlyphColor = Theme.Paper.Text,
					Size = UDim2.fromScale(0.82, 0.82),
					Position = UDim2.fromScale(0.5, 0.5),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Transparency = if wanted then 0.55 else 0,
				})
				else nil,
		} :: any,
	})
end

-- "Guide" as the map's guide picture (a word would not fit the line).
local function guideButton(scope: Scope, visible: boolean, onClick: () -> ()): Instance
	local button = Button(scope, {
		LayoutOrder = 3,
		Size = UDim2.fromOffset(GUIDE_W, CELL.button),
		Text = scope:Computed(function(use): string
			local key = UiArt.mapIcon("guide")
			return if UiArtState.ready(use, key) or UiArtState.waiting(use, key) then "" else "»"
		end),
		Visible = visible,
		OnClick = onClick,
	})
	ArtIcon.Image(scope, {
		Key = UiArt.mapIcon("guide"),
		Size = UDim2.fromScale(0.7, 0.7),
		Position = UDim2.fromScale(0.5, 0.5),
		AnchorPoint = Vector2.new(0.5, 0.5),
	}).Parent =
		button
	return button
end

local function mapName(use: Fusion.Use, mapId: string): string
	local map = Maps.get(mapId)
	return if map then Text.get(use, map.nameKey) else mapId
end

local function PartyFinderTab(scope: Scope, props: Props): Instance
	local board = State.Value({ "finder" })
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local party = State.Value({ "party" })
	local mapId = State.Value({ "character", "location", "map" })
	local worldEvent = State.Value({ "worldEvent" })
	local worldBoss = State.Value({ "worldBoss" })
	local myId = Players.LocalPlayer.UserId

	Net.Send("FinderWatch", true)
	table.insert(scope, function()
		Net.Send("FinderWatch", false)
	end)

	local now = scope:Value(Workspace:GetServerTimeNow())
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt: number)
			acc += dt
			if acc >= 1 then
				acc = 0
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)

	-- The target ---------------------------------------------------------------------------------------------------
	-- The running events as targets (offered only while they run).
	local function eventTarget(use: Fusion.Use, kind: string): Target?
		if kind == "worldboss" then
			return PartyFinder.worldBossTarget(use(worldBoss))
		end
		local e = use(worldEvent)
		if type(e) == "table" and e.kind == "invasion" and type(e.level) == "number" and type(e.id) == "string" then
			return { kind = "invasion", id = e.id, nameKey = "finder.kind.invasion", level = e.level, top = e.level }
		end
		return nil
	end
	local function targetFor(use: Fusion.Use, kind: string, id: string): Target?
		if kind == "invasion" or kind == "worldboss" then
			return eventTarget(use, kind)
		end
		return PartyFinder.target(kind :: Kind, id)
	end

	-- nil: the one-click target where the player stands
	local chosen = scope:Value(nil :: { kind: string, id: string }?)
	local wantMin = scope:Value(nil :: number?)
	local wantMax = scope:Value(nil :: number?)
	local want = scope:Value({} :: { string })
	local manual = scope:Value(false)
	local auto = scope:Value(false)
	local formOpen = scope:Value(false)
	local formKind = scope:Value("ground")

	local function choose(kind: string, id: string)
		chosen:set({ kind = kind, id = id })
		formKind:set(kind)
		wantMin:set(nil)
		wantMax:set(nil)
	end
	local function takePreset()
		local preset = Fusion.peek(FinderNav.Preset)
		if preset then
			FinderNav.Preset:set(nil)
			choose(preset.kind, preset.id)
		end
	end
	takePreset()
	scope:Observer(FinderNav.Preset):onChange(takePreset)

	local target = scope:Computed(function(use): Target?
		local c = use(chosen)
		if c then
			local t = targetFor(use, c.kind, c.id)
			if t then
				return t
			end
		end
		local area = use(AreaState.Current)
		local map = use(mapId)
		return PartyFinder.quick(
			if type(map) == "string" then map else nil,
			if area then area.id else nil,
			tonumber(use(level)) or 1
		)
	end)
	local band = scope:Computed(function(use): { number }
		local t = use(target)
		if not t then
			return { 1, 1, 1, 1 }
		end
		local lo, hi = PartyFinder.bandFor(t.kind, t.level, t.top)
		local a, b = PartyFinder.clampBand(lo, hi, use(wantMin), use(wantMax))
		return { a, b, lo, hi }
	end)
	local mine = scope:Computed(function(use): number?
		local b = use(board)
		return if type(b) == "table" then b.mine else nil
	end)
	-- the switches follow the own listing's when there is one
	scope:Observer(board):onChange(function()
		local b = Fusion.peek(board)
		local opts = if type(b) == "table" then b.opts else nil
		if type(opts) == "table" then
			manual:set(opts.manual == true)
			auto:set(opts.auto == true)
		end
	end)

	local function postNow()
		local t = Fusion.peek(target)
		if not t then
			Toast.push(Text.now("finder.error.target"), "warning")
			return
		end
		local b = Fusion.peek(band)
		task.spawn(function()
			if
				invoke(
					"FinderPost",
					t.kind,
					t.id,
					b[1],
					b[2],
					Fusion.peek(want),
					Fusion.peek(manual),
					Fusion.peek(auto)
				)
			then
				Sounds.play("click")
				Toast.push(Text.now("finder.posted"), "success")
			end
		end)
	end
	local function nudge(which: "min" | "max", step: number)
		local b = Fusion.peek(band)
		if which == "min" then
			wantMin:set(math.clamp(b[1] + step, b[3], b[2]))
		else
			wantMax:set(math.clamp(b[2] + step, b[1], b[4]))
		end
	end
	local function toggleClass(id: string)
		local list = table.clone(Fusion.peek(want))
		local at = table.find(list, id)
		if at then
			table.remove(list, at)
		elseif #list < Config.PartyFinder.maxWant then
			table.insert(list, id)
		end
		want:set(list)
	end

	local targetText = scope:Computed(function(use): string
		local t = use(target)
		if not t then
			return Text.get(use, "finder.noTarget")
		end
		local b = use(band)
		return Text.get(use, "finder.targetLine", { target = Text.get(use, t.nameKey), min = b[1], max = b[2] })
	end)

	-- One click (P4) --------------------------------------------------------------------------------------------------
	local quickBar = scope:New("Frame")({
		Name = "Quick",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, CELL.button),
		BackgroundTransparency = 1,
		[Children] = {
			Button(scope, {
				Name = "Here",
				Size = UDim2.fromOffset(220, CELL.button),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(mine) then "finder.renew" else "finder.here")
				end),
				OnClick = postNow,
			}),
			small(scope, {
				Position = UDim2.fromOffset(230, 0),
				Size = UDim2.new(1, -230 - 128, 1, 0),
				Text = targetText,
				TextColor3 = Theme.Paper.TextMuted,
			}),
			Button(scope, {
				Name = "Set",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(118, CELL.button),
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(formOpen) then "finder.setClose" else "finder.set")
				end),
				OnClick = function()
					formOpen:set(not Fusion.peek(formOpen))
				end,
			}),
		},
	})

	-- The form under "Set ▸" ------------------------------------------------------------------------------------------
	local kindChips = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local kinds: { string } = table.clone(PartyFinder.STATIC) :: any
		for _, k in { "invasion", "worldboss" } do
			if eventTarget(use, k) then
				table.insert(kinds, k)
			end
		end
		for i, k in kinds do
			table.insert(
				out,
				Button(s, {
					LayoutOrder = i,
					Size = UDim2.fromOffset(120, CELL.button),
					TextSize = Theme.TextSize.Small,
					Text = Text.get(use, `finder.kind.{k}`),
					Variant = if use(formKind) == k then "primary" else "secondary",
					OnClick = function()
						formKind:set(k)
						if k == "invasion" or k == "worldboss" then
							local t = eventTarget(Fusion.peek, k)
							if t then
								choose(k, t.id)
							end
						end
					end,
				})
			)
		end
		return out
	end)

	local targetList = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local k = use(formKind)
		if k == "invasion" or k == "worldboss" then
			return out
		end
		local current = use(target)
		local myLevel = tonumber(use(level)) or 1
		for g, group in PartyFinder.byMap(k :: Kind) do
			local buttons: { Instance } = {}
			for i, t in group.targets do
				local lo, hi = PartyFinder.bandFor(t.kind, t.level, t.top)
				local fits = myLevel >= lo and myLevel <= hi
				table.insert(
					buttons,
					Button(s, {
						LayoutOrder = i,
						TextSize = Theme.TextSize.Small,
						Text = `{Text.get(use, t.nameKey)} ({lo}–{hi})`,
						Variant = if current and current.id == t.id
							then "primary"
							elseif fits then "secondary"
							else "ghost",
						OnClick = function()
							choose(t.kind, t.id)
						end,
					})
				)
			end
			table.insert(
				out,
				s:New("Frame")({
					LayoutOrder = g,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
						small(s, {
							LayoutOrder = 0,
							Size = UDim2.new(1, 0, 0, 20),
							Text = mapName(use, group.map),
							FontFace = Theme.Fonts.BodyBold,
							TextColor3 = Theme.Paper.Heading,
						}),
						s:New("Frame")({
							LayoutOrder = 1,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIGridLayout")({
									CellSize = UDim2.fromOffset(200, 40),
									CellPadding = UDim2.fromOffset(6, 4),
									SortOrder = Enum.SortOrder.LayoutOrder,
								}),
								buttons :: any,
							},
						}),
					},
				})
			)
		end
		return out
	end)

	local function stepper(s: Scope, order: number, text: Fusion.UsedAs<string>, onLeft: () -> (), onRight: () -> ())
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(CELL.cell, CELL.button),
			BackgroundTransparency = 1,
			[Children] = {
				Button(s, { Size = UDim2.fromOffset(CELL.button, CELL.button), Text = "−", OnClick = onLeft }),
				small(s, {
					Position = UDim2.fromOffset(CELL.button + 4, 0),
					Size = UDim2.fromOffset(WorldLayout.finderStepperText(), CELL.button),
					Text = text,
					TextXAlignment = Enum.TextXAlignment.Center,
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(CELL.button, CELL.button),
					Text = "+",
					OnClick = onRight,
				}),
			},
		})
	end

	local classButtons = {}
	for i, id in Classes.order do
		local class = Classes.get(id)
		local emblem = UiArt.classEmblem(id)
		local button = Button(scope, {
			LayoutOrder = i,
			Size = UDim2.fromOffset(CELL.button, CELL.button),
			Text = scope:Computed(function(use): string
				if UiArtState.ready(use, emblem) or UiArtState.waiting(use, emblem) then
					return ""
				end
				return if class then string.sub(id, 1, 1) else "?"
			end),
			Variant = scope:Computed(function(use): any
				return if table.find(use(want), id) then "primary" else "secondary"
			end),
			OnClick = function()
				toggleClass(id)
			end,
		})
		ArtIcon.Image(scope, {
			Key = emblem,
			Size = UDim2.fromScale(0.78, 0.78),
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
		}).Parent =
			button
		table.insert(classButtons, button)
	end

	local function switch(s: Scope, order: number, key: string, value: Fusion.Value<boolean>): Instance
		return Button(s, {
			LayoutOrder = order,
			Size = UDim2.fromOffset(CELL.cell, CELL.button),
			TextSize = Theme.TextSize.Small,
			Text = s:Computed(function(use): string
				return `{if use(value) then "✓ " else ""}{Text.get(use, key)}`
			end),
			Variant = s:Computed(function(use): any
				return if use(value) then "primary" else "secondary"
			end),
			OnClick = function()
				value:set(not Fusion.peek(value))
			end,
		})
	end

	local form = scope:New("Frame")({
		Name = "Form",
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.35,
		Visible = formOpen,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			scope:New("Frame")({
				Name = "Kinds",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, CELL.button),
				BackgroundTransparency = 1,
				[Children] = { hlist(scope, 6), kindChips :: any },
			}),
			scope:New("ScrollingFrame")({
				Name = "Targets",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 150),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				Visible = scope:Computed(function(use): boolean
					local k = use(formKind)
					return k ~= "invasion" and k ~= "worldboss"
				end),
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					targetList :: any,
				},
			}),
			small(scope, {
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 20),
				Text = targetText,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Paper.Heading,
			}),
			scope:New("Frame")({
				Name = "Grid",
				LayoutOrder = 4,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.fromOffset(CELL.cell, CELL.button),
						CellPadding = UDim2.fromOffset(8, 6),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					stepper(
						scope,
						1,
						scope:Computed(function(use): string
							return Text.get(use, "finder.levelMin", { level = use(band)[1] })
						end),
						function()
							nudge("min", -1)
						end,
						function()
							nudge("min", 1)
						end
					),
					stepper(
						scope,
						2,
						scope:Computed(function(use): string
							return Text.get(use, "finder.levelMax", { level = use(band)[2] })
						end),
						function()
							nudge("max", -1)
						end,
						function()
							nudge("max", 1)
						end
					),
					scope:New("Frame")({
						LayoutOrder = 3,
						BackgroundTransparency = 1,
						[Children] = {
							hlist(scope, CELL.gap),
							small(scope, {
								LayoutOrder = 0,
								Size = UDim2.fromOffset(WorldLayout.finderClassLabel(#Classes.order), CELL.button),
								Text = Text.T(scope, "finder.want"),
								TextColor3 = Theme.Paper.TextMuted,
							}),
							classButtons :: any,
						},
					}),
					switch(scope, 4, "finder.manual", manual),
					switch(scope, 5, "finder.auto", auto),
					scope:New("Frame")({
						LayoutOrder = 6,
						BackgroundTransparency = 1,
						[Children] = {
							hlist(scope, 6),
							Button(scope, {
								LayoutOrder = 1,
								Size = UDim2.fromOffset(140, CELL.button),
								Variant = "primary",
								TextSize = Theme.TextSize.Small,
								Text = scope:Computed(function(use): string
									return Text.get(use, if use(mine) then "finder.renew" else "finder.post")
								end),
								OnClick = postNow,
							}),
							Button(scope, {
								LayoutOrder = 2,
								Size = UDim2.fromOffset(140, CELL.button),
								Variant = "danger",
								TextSize = Theme.TextSize.Small,
								Text = Text.T(scope, "finder.remove"),
								Disabled = scope:Computed(function(use): boolean
									return use(mine) == nil
								end),
								OnClick = function()
									task.spawn(invoke, "FinderCancel")
								end,
							}),
						},
					}),
				},
			}),
		},
	})

	-- The board ------------------------------------------------------------------------------------------------------
	local filter = scope:Value("all")
	local filterButtons = {}
	-- review 2026-11-11 (the filters 40 high on touch): whole touch targets on touch, 40 on PC (the strip is 48)
	local filterSize = scope:Computed(function(use): UDim2
		return UDim2.fromOffset(
			110,
			if use(Device.Touch) == true then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
		)
	end)
	for i, id in PartyFinder.FILTERS do
		table.insert(
			filterButtons,
			Button(scope, {
				LayoutOrder = i,
				Size = filterSize,
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, if id == "all" then "finder.all" else `finder.filter.{id}`),
				Variant = scope:Computed(function(use): any
					return if use(filter) == id then "primary" else "secondary"
				end),
				OnClick = function()
					filter:set(id)
				end,
			})
		)
	end

	local function row(
		s: Scope,
		use: Fusion.Use,
		order: number,
		listing: Listing,
		joiner: PartyFinder.Joiner,
		t: number
	)
		local ok, why = PartyFinder.canJoin(listing, joiner, t)
		local myLevel = joiner.level
		local bandColor = Theme.readable(LevelBand.COLORS[LevelBand.of(listing.level, myLevel)], "paper")
		local place = listing.at
		local guide = props.Guide
		local far = listing.far == true
		-- the party's circles: members, then free places (the wanted classes first, faded in a brass ring)
		local dots: { Instance } = {}
		local members = listing.members or { listing.leaderClass }
		for i = 1, MAX do
			local cls = members[i]
			if cls then
				table.insert(dots, classDot(s, i, cls, false))
			else
				local wanted = listing.want[i - #members]
				table.insert(dots, classDot(s, i, wanted, wanted ~= nil))
			end
		end
		local wantNames = {}
		for _, id in listing.want do
			local class = Classes.get(id)
			table.insert(wantNames, if class then Text.get(use, class.nameKey) else id)
		end
		local leaderClass = Classes.get(listing.leaderClass)
		local info = {
			Text.get(use, "finder.info.leader", {
				name = listing.leaderName,
				level = listing.leaderLevel,
				class = if leaderClass then Text.get(use, leaderClass.nameKey) else listing.leaderClass,
			}),
			Text.get(use, "finder.info.band", {
				kind = Text.get(use, `finder.kind.{listing.kind}`),
				min = listing.minLevel,
				max = listing.maxLevel,
				size = listing.size,
				total = MAX,
			}),
			Text.get(use, "finder.info.want", {
				list = if #wantNames > 0 then table.concat(wantNames, ", ") else Text.get(use, "finder.anyClass"),
			}),
			Text.get(use, "finder.expires", { time = Time.format(math.max(0, listing.expiresAt - t)) }),
		}
		if far then
			table.insert(info, Text.get(use, "finder.info.far"))
		end
		if listing.manual then
			table.insert(info, Text.get(use, "finder.info.manual"))
		end
		if not ok then
			table.insert(info, Text.get(use, why or "error.internal"))
		end
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = if ok then 0.35 else 0.6,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				ArtIcon(s, {
					Key = UiArt.mapIcon(KIND_ICON[listing.kind] or "area"),
					Glyph = "•",
					GlyphColor = Theme.Paper.Heading,
					Size = UDim2.fromOffset(36, 36),
					Position = UDim2.new(0, 8, 0.5, 0),
					AnchorPoint = Vector2.new(0, 0.5),
					Transparency = if ok then 0 else 0.4,
				}),
				small(s, {
					Position = UDim2.fromOffset(52, 0),
					Size = UDim2.new(1, -(52 + RIGHT_W), 1, 0),
					Text = Text.get(use, listing.nameKey),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = if ok then Theme.Paper.Heading else Theme.Paper.TextMuted,
				}),
				s:New("Frame")({
					Name = "Right",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -6, 0.5, 0),
					Size = UDim2.fromOffset(RIGHT_W, ROW),
					BackgroundTransparency = 1,
					[Children] = {
						hlist(s, 6, Enum.HorizontalAlignment.Right),
						s:New("TextLabel")({
							LayoutOrder = 1,
							Size = UDim2.fromOffset(BAND_W, 26),
							BackgroundColor3 = Theme.Shade,
							BackgroundTransparency = 0.55,
							Text = `{listing.minLevel}–{listing.maxLevel}`,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = bandColor,
							[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						}),
						s:New("Frame")({
							LayoutOrder = 2,
							Size = UDim2.fromOffset(MAX * (DOT + 2), DOT),
							BackgroundTransparency = 1,
							[Children] = { hlist(s, 2), dots :: any },
						}),
						guideButton(s, guide ~= nil and place ~= nil, function()
							if guide and place then
								guide(place, listing.nameKey)
							end
						end),
						Button(s, {
							LayoutOrder = 4,
							Size = UDim2.fromOffset(JOIN_W, CELL.button),
							Variant = "primary",
							TextSize = Theme.TextSize.Small,
							Text = Text.get(
								use,
								if not ok
									then PartyFinder.shortKey(why, listing, myLevel)
									elseif far then "finder.joinFar"
									else "finder.join"
							),
							Disabled = not ok,
							OnClick = function()
								task.spawn(function()
									local done, result = NetCall.invokeExtra("FinderJoin", listing.id)
									if not done then
										return
									end
									if result == "joined" then
										Sounds.play("invite")
									else
										Sounds.play("click")
									end
									if result == "asked" then
										Toast.push(Text.now("finder.asked"), "info")
									elseif result == "moving" then
										Toast.push(Text.now("finder.moving"), "info")
									end
								end)
							end,
						}),
						InfoTip.new(s, {
							LayoutOrder = 5,
							Title = Text.get(use, listing.nameKey),
							Text = table.concat(info, "\n"),
						}),
					},
				}),
			},
		})
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local b = use(board)
		local out: { Instance } = {}
		local list: { Listing } = if type(b) == "table" and type(b.listings) == "table" then b.listings else {}
		local f = use(filter)
		local joiner = {
			id = myId,
			level = tonumber(use(level)) or 1,
			class = tostring(use(classId) or ""),
			inParty = type(use(party)) == "table",
		}
		local t = use(now)
		local shown: { Listing } = {}
		local anyFar = false
		for _, listing in list do
			if f == "all" or PartyFinder.group(listing.kind) == f then
				table.insert(shown, listing)
				anyFar = anyFar or listing.far == true
			end
		end
		local section: string? = nil
		for i, listing in shown do
			local here = if listing.far == true then "finder.section.far" else "finder.section.here"
			if anyFar and here ~= section then
				section = here
				table.insert(
					out,
					small(s, {
						LayoutOrder = i * 2 - 1,
						Size = UDim2.new(1, 0, 0, 20),
						Text = Text.get(use, here),
						TextColor3 = Theme.Paper.TextMuted,
					})
				)
			end
			table.insert(out, row(s, use, i * 2, listing, joiner, t))
		end
		if #out == 0 then
			-- P8: the empty board offers the one-click listing
			local near = if type(b) == "table" then tonumber(b.near) or 0 else 0
			local target0 = use(target)
			table.insert(
				out,
				s:New("Frame")({
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							Padding = UDim.new(0, 6),
						}),
						small(s, {
							LayoutOrder = 1,
							Size = UDim2.new(1, 0, 0, 24),
							Text = Text.get(use, "finder.none"),
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Center,
						}),
						Button(s, {
							LayoutOrder = 2,
							Size = UDim2.fromOffset(320, CELL.button),
							Variant = "primary",
							TextSize = Theme.TextSize.Small,
							Visible = target0 ~= nil and use(mine) == nil,
							Text = Text.get(use, "finder.here"),
							OnClick = postNow,
						}),
						small(s, {
							LayoutOrder = 3,
							Size = UDim2.new(1, 0, 0, 20),
							Visible = target0 ~= nil and use(mine) == nil,
							Text = use(targetText),
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Center,
						}),
						small(s, {
							LayoutOrder = 4,
							Size = UDim2.new(1, 0, 0, 20),
							Text = Text.get(use, "finder.near", { n = near }),
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Center,
						}),
					},
				})
			)
		end
		return out
	end)

	return scope:New("ScrollingFrame")({
		Name = "PartyFinder",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
			-- room at the edges for a chosen button's frame (owner 2026-12-09: "Wszystkie" was cut at the left)
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingRight = UDim.new(0, 8),
			}),
			quickBar,
			form,
			scope:New("ScrollingFrame")({
				Name = "Filter",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 48),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.X,
				ScrollingDirection = Enum.ScrollingDirection.X,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 4,
				[Children] = {
					hlist(scope, 6),
					-- the chosen chip's frame is drawn outside it: room at the strip's ends
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingRight = UDim.new(0, Theme.Stroke.Room),
					}),
					filterButtons :: any,
				},
			}),
			scope:New("Frame")({
				Name = "Listings",
				LayoutOrder = 4,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					rows :: any,
				},
			}),
		},
	})
end

return PartyFinderTab
