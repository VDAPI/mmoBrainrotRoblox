--!strict
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"; UI plan package A): the one header
-- line of every HUD event panel (world boss, world event, Blood Moon, tourney, arena), of the timers panel and of the
-- quest tracker. The name (at most 20 characters: Logic/TextCaps panelTitle), one key value at the right (the boss's
-- HP, the time left, the score), where the panel has details an "i" (InfoTip) that opens them without folding, and the
-- fold arrow ("▲" turned down when open, right when folded). The whole line is one button: a click or a tap folds or
-- opens the panel (the "i" keeps its own click). HEIGHT_PC tall on PC, Theme.Size.MinTouch on a tablet and
-- HEIGHT_PHONE on a phone, where it is one line of the stack (Logic/PhoneHud.LINE), so a folded panel is exactly its
-- header (Logic/HudStack folds a panel to that line when the column has no room). The panels keep their open state on
-- the account through Section.state (ids in Data/Folds/Hud.luau).
-- Package A review (owner 2026-11-10, one home for a thing): the value stands in the header while the panel is folded.
-- An open panel's body says it in words ("Zostało 12:34" under the name, the boss's HP on its bar, "Zapisy do 20:45"),
-- so the open header leaves it out (`showsValue`). `KeepValue` keeps it while open where the body does not say it.
-- HUD R02 kolumna (audit hud.kolumna P1, P2, P5; owner 2026-12-15: smaller than the mock-ups, ~85 %): the column is
-- one thing, not a stack of windows. Every panel of it is a forged iron plate of one width (`width`: the column's
-- PANEL_PC on PC) with a lit top edge, rivets in its corners and a strip of its kind's colour down its left edge
-- (`plate`); its kind shows as a medallion at the start of the header (`Kind`: boss crown, event swords, Blood Moon
-- disc, tourney cup, arena shield, timers hourglass, quests scroll) instead of an emoji in the title. A medallion is
-- the hudicons picture "md_<kind>" once the sheet carries it (UiArt, F0c); until then it is drawn here in code inside
-- an iron ring (the hudframes "medallion" ring once uploaded). `caption` is the thin second level of a panel (the
-- tracker's "CONTRACTS 1", the timers' "DAILY 2/3 · 0:52"): small capitals, one line, it folds its rows.
--
--   PanelHeader.new(scope, { Kind = "moon", Title = name, Value = hp, Open = open, OnClick = toggle })
--   PanelHeader.plate(scope, { Kind = "moon", Content = body })   -- the iron plate round a panel's body

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Chevron = require(script.Parent.Parent.Parent.Components.Chevron)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Kind = string -- "boss" | "event" | "moon" | "tourney" | "arena" | "timers" | "quests"

export type Props = {
	Title: UsedAs<string>, -- the panel's name (at most 20 characters, no glyph: the medallion says the kind)
	Value: UsedAs<string>?, -- its one key value while folded ("" or nil: none)
	KeepValue: UsedAs<boolean>?, -- the value stays while open too (the open body does not say it)
	Open: UsedAs<boolean>, -- the arrow: "▲" turned down when open, right when folded
	OnClick: () -> (), -- folds or opens (or brings a panel the column folded)
	Info: UsedAs<string>?, -- the details behind an "i" (InfoTip)
	InfoShown: UsedAs<boolean>?, -- while false no "i" (the quest tracker's comes with the pointer)
	Kind: Kind?, -- HUD R02: the medallion at the start and the value's colour (PanelHeader.KINDS)
	Color: UsedAs<Color3>?, -- the name's colour (default Theme.Iron.Text with a kind, else Theme.Brass.Bright)
	Height: UsedAs<number>?, -- a header of its own height (the quest tracker's top line); default PanelHeader.height
	Name: string?,
	LayoutOrder: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	-- owner 2026-12-16 after testing R02 (the daily contracts' header opened the board instead of folding): a small
	-- button of its own after the arrow ("Tablica ›"); it takes its own clicks, so the rest of the line only folds
	Action: { Text: UsedAs<string>, Tip: UsedAs<string>?, OnClick: () -> () }?,
}

local PanelHeader = {}

PanelHeader.HEIGHT_PC = 32
PanelHeader.HEIGHT_PHONE = 52
-- HUD R02: the thin caption of a panel's second level (PC; touch keeps the touch minimum)
PanelHeader.CAPTION_PC = 22
-- HUD R02: the plate's kind strip and its inner padding (the content starts right of the strip)
PanelHeader.STRIP = 4
PanelHeader.ROW_INSET = 9
PanelHeader.PAD_LEFT = 14 -- 10 past the strip, as much as on the right
PanelHeader.PAD_RIGHT = 10
-- UI review 2: the column's plates are denser than the other HUD tiles (small text over the busiest ground)
PanelHeader.ALPHA = 0.06
local MEDALLION_MAX = 30
local MEDALLION_PC = 22 -- one size in every header of the PC column, so their names start on one line
local ARROW = 18
local VALUE = 76 -- at most; the name takes what a shorter value leaves ("In…" beside "8:09" on a phone)
local INFO = 28
local ROW_GAP = 6
local RIVET = 4

-- HUD R02 (audit P2): each kind's strip / medallion colour and its value's colour (existing roles only) and the
-- medallion's picture in the hudicons sheet (drawn in code below until it is there). Read when drawn (`kindLook`), so
-- the module loads without Theme's roles (tests/panelheader.spec).
export type KindLook = { strip: Color3, value: Color3, icon: string }
PanelHeader.KINDS = table.freeze({ "boss", "event", "moon", "tourney", "arena", "timers", "quests" })
local looks: { [string]: KindLook } = {}
function PanelHeader.kindLook(kind: Kind?): KindLook?
	if not kind or not table.find(PanelHeader.KINDS, kind) then
		return nil
	end
	local cached = looks[kind]
	if cached then
		return cached
	end
	local made: KindLook
	if kind == "boss" then
		made = { strip = Theme.Resource.Hp, value = Theme.Iron.Danger, icon = "md_boss" }
	elseif kind == "event" then
		made = { strip = Theme.Accent.Base, value = Theme.Iron.Warning, icon = "md_event" }
	elseif kind == "moon" then
		made = { strip = Theme.Glyph.Blood, value = Theme.Iron.Danger, icon = "md_moon" }
	elseif kind == "tourney" then
		made = { strip = Theme.Resource.Mana, value = Theme.Iron.Link, icon = "md_tourney" }
	elseif kind == "arena" then
		made = { strip = Theme.Medal.Bronze, value = Theme.Medal.Bronze, icon = "md_arena" }
	elseif kind == "timers" then
		made = { strip = Theme.Medal.Silver, value = Theme.Iron.Text, icon = "md_timers" }
	else
		made = { strip = Theme.Brass.Bright, value = Theme.Brass.Bright, icon = "md_quests" }
	end
	looks[kind] = made
	return made
end

-- HUD R02: the kind of each element of the column (Logic/HudStack.ORDER ids; Hud/StackChip's medallions).
PanelHeader.KIND_OF = table.freeze({
	worldBoss = "boss",
	worldEvent = "event",
	bloodMoon = "moon",
	tourney = "tourney",
	arena = "arena",
	elite = "timers",
	timers = "timers",
	questTracker = "quests",
} :: { [string]: string })

-- Whether the header shows its value: a value, and the panel folded or the value kept while open (`KeepValue`).
function PanelHeader.showsValue(text: string?, open: boolean, keep: boolean?): boolean
	return text ~= nil and text ~= "" and (not open or keep == true)
end

-- The header's height: a phone's stack line, a tablet's touch minimum, PC's line.
function PanelHeader.height(touch: boolean, compact: boolean): number
	if compact then
		return PanelHeader.HEIGHT_PHONE
	end
	return if touch then Theme.Size.MinTouch else PanelHeader.HEIGHT_PC
end

-- The header's height now (it follows the device and the phone layout).
function PanelHeader.Height(scope: Scope): Fusion.Computed<number>
	return scope:Computed(function(use): number
		return PanelHeader.height(use(Device.Touch) == true, use(PhoneLayout.Compact))
	end)
end

-- HUD R02 (audit P1): the one width of the column's elements (owner 2026-12-15: ~85 % of the mock-up's 320 =
-- HudStack.PANEL_PC on PC), a tablet's PANEL_TOUCH, a phone's stack line (beside its '+N' chip).
function PanelHeader.width(touch: boolean, compact: boolean): number
	if compact then
		return PhoneHud.PANEL_WIDTH
	end
	return if touch then HudStack.PANEL_TOUCH else HudStack.PANEL_PC
end

function PanelHeader.Width(scope: Scope): Fusion.Computed<number>
	return scope:Computed(function(use): number
		return PanelHeader.width(use(Device.Touch) == true, use(PhoneLayout.Compact))
	end)
end

-- The caption's height (PC thin, touch a tap target).
function PanelHeader.captionHeight(touch: boolean): number
	return if touch then Theme.Size.MinTouch else PanelHeader.CAPTION_PC
end

local look = PanelHeader.kindLook

-- ------------------------------------------------------------------------------------------------ the medallion

local function round(s: Scope, radius: UDim?): Instance
	return s:New("UICorner")({ CornerRadius = radius or Theme.Corner.Round })
end

-- One block of a drawn sign: centre and size as fractions of the sign's box.
local function piece(
	s: Scope,
	x: number,
	y: number,
	w: number,
	h: number,
	color: Color3,
	extra: { [any]: any }?
): Instance
	local props: { [any]: any } = {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(x, y),
		Size = UDim2.fromScale(w, h),
		BackgroundColor3 = color,
		BorderSizePixel = 0,
	}
	if extra then
		for k, v in extra do
			props[k] = v
		end
	end
	return s:New("Frame")(props)
end

-- The kind's sign drawn in code while the hudicons sheet lacks its picture.
local function sign(s: Scope, kind: Kind, ink: Color3, shade: Color3): { Instance }
	if kind == "boss" then -- a crown: three points over a band
		return {
			piece(s, 0.5, 0.76, 0.86, 0.2, ink),
			piece(s, 0.18, 0.5, 0.26, 0.26, ink, { Rotation = 45 }),
			piece(s, 0.5, 0.36, 0.3, 0.3, ink, { Rotation = 45 }),
			piece(s, 0.82, 0.5, 0.26, 0.26, ink, { Rotation = 45 }),
			piece(s, 0.5, 0.62, 0.86, 0.16, ink),
		}
	elseif kind == "event" then -- crossed swords with their guards
		return {
			piece(s, 0.5, 0.5, 0.14, 1.05, ink, { Rotation = 45 }),
			piece(s, 0.5, 0.5, 0.14, 1.05, ink, { Rotation = -45 }),
			piece(s, 0.27, 0.73, 0.38, 0.12, ink, { Rotation = 45 }),
			piece(s, 0.73, 0.73, 0.38, 0.12, ink, { Rotation = -45 }),
		}
	elseif kind == "moon" then -- the blood moon: a full disc with two craters
		return {
			piece(s, 0.5, 0.5, 0.88, 0.88, ink, { [Children] = round(s) }),
			piece(s, 0.36, 0.4, 0.24, 0.24, shade, { BackgroundTransparency = 0.45, [Children] = round(s) }),
			piece(s, 0.63, 0.64, 0.17, 0.17, shade, { BackgroundTransparency = 0.45, [Children] = round(s) }),
		}
	elseif kind == "tourney" then -- a cup: bowl, stem, foot
		return {
			piece(s, 0.5, 0.36, 0.78, 0.5, ink, { [Children] = round(s, UDim.new(0.45, 0)) }),
			piece(s, 0.5, 0.18, 0.78, 0.18, ink),
			piece(s, 0.5, 0.7, 0.16, 0.26, ink),
			piece(s, 0.5, 0.88, 0.58, 0.12, ink, { [Children] = round(s, UDim.new(0.3, 0)) }),
		}
	elseif kind == "arena" then -- a shield with a stripe
		return {
			piece(s, 0.5, 0.34, 0.74, 0.44, ink),
			piece(s, 0.5, 0.6, 0.54, 0.54, ink, { Rotation = 45 }),
			piece(s, 0.5, 0.52, 0.12, 0.7, shade, { BackgroundTransparency = 0.35 }),
		}
	elseif kind == "timers" then -- an hourglass: two plates and the two triangles the font draws
		local function half(y: number, text: string): Instance
			return s:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, y),
				Size = UDim2.fromScale(0.9, 0.42),
				BackgroundTransparency = 1,
				Text = text,
				TextScaled = true,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = ink,
			})
		end
		return {
			piece(s, 0.5, 0.06, 0.8, 0.12, ink),
			half(0.3, "▼"),
			half(0.7, "▲"),
			piece(s, 0.5, 0.94, 0.8, 0.12, ink),
		}
	end
	-- quests: a scroll with two lines of writing
	return {
		piece(s, 0.5, 0.5, 0.62, 0.7, ink),
		piece(s, 0.5, 0.14, 0.86, 0.16, ink, { [Children] = round(s) }),
		piece(s, 0.5, 0.86, 0.86, 0.16, ink, { [Children] = round(s) }),
		piece(s, 0.5, 0.42, 0.4, 0.07, shade),
		piece(s, 0.5, 0.58, 0.4, 0.07, shade),
	}
end

-- HUD R02 (audit P2): the kind's medallion, `size` virtual pixels: the picture "hudicons/md_<kind>" once uploaded,
-- else an iron ring round a disc of the kind's colour with its sign drawn in code. `props` go onto its frame.
function PanelHeader.medallion(scope: Scope, kind: Kind, size: UsedAs<number>, props: { [string]: any }?): Instance
	local kindLook = look(kind) or look("quests") :: KindLook
	local key = UiArt.hudIcon(kindLook.icon)
	local picture = ArtIcon.Shown(scope, key)
	local drawn = scope:Computed(function(use): boolean
		return not use(picture)
	end)
	local ringId, ring = UiArt.regionArt(UiArt.hudFrame("medallion"))
	local frame: { [any]: any } = {
		Name = "Medallion",
		Size = scope:Computed(function(use): UDim2
			local side = use(size)
			return UDim2.fromOffset(side, side)
		end),
		BackgroundColor3 = Theme.Iron.Sunken:Lerp(kindLook.strip, 0.45),
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(picture) then 1 else 0
		end),
		[Children] = {
			round(scope),
			-- the iron ring and its lit inner edge
			scope:New("UIStroke")({
				Color = Theme.Brass.Dark:Lerp(Theme.Iron.Raised, 0.5),
				Thickness = Theme.Stroke.Normal,
				Enabled = drawn,
			}),
			scope:New("Frame")({
				Name = "Rim",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = drawn,
				[Children] = {
					round(scope),
					scope:New("UIStroke")({
						Color = Theme.Brass.Frame,
						Thickness = Theme.Stroke.Thin,
						Transparency = 0.35,
					}),
				},
			}),
			if ringId and ring
				then scope:New("ImageLabel")({
					Name = "Ring",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromScale(1.2, 1.2),
					BackgroundTransparency = 1,
					Image = ringId,
					ImageRectOffset = Vector2.new(ring.x, ring.y),
					ImageRectSize = Vector2.new(ring.w, ring.h),
					Visible = drawn,
					ZIndex = 2,
				}) :: any
				else nil,
			scope:New("Frame")({
				Name = "Sign",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.54, 0.54),
				BackgroundTransparency = 1,
				Visible = drawn,
				ZIndex = 3,
				[Children] = sign(scope, kind, Theme.Brass.Light, Theme.Iron.Sunken) :: any,
			}),
			ArtIcon.Image(scope, { Key = key, Name = "Picture", ZIndex = 4 }),
		},
	}
	if props then
		for k, v in props do
			frame[k] = v
		end
	end
	return scope:New("Frame")(frame)
end

-- ------------------------------------------------------------------------------------------------ the plate

export type PlateProps = {
	Kind: Kind?,
	Content: Instance, -- fills the plate, transparent, with its own layout (PanelHeader.PAD_LEFT clears the strip)
	Name: string?,
}

-- HUD R02 (audit P1): the forged iron plate of a column element: navy iron, a dark outer line with a lit top edge, a
-- brass rivet in each corner and the kind's strip down the left edge; `Content` fills it.
function PanelHeader.plate(scope: Scope, props: PlateProps): Instance
	return scope:New("Frame")({
		Name = props.Name or "Plate",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = PanelHeader.ALPHA,
		[Children] = {
			round(scope, Theme.Corner.Small),
			PanelHeader.trim(scope, props.Kind) :: any,
			props.Content,
		},
	})
end

-- The plate's trim on a frame of its own (the quest tracker, UI review 2): the outer line, the lit top edge, the kind's
-- strip and the rivets.
-- `quiet`: the strip in plain iron while true (the quest tracker's gold card says it already).
function PanelHeader.trim(scope: Scope, kind: Kind?, quiet: UsedAs<boolean>?): { Instance }
	local kindLook = look(kind)
	local function rivet(x: number, y: number): Instance
		return scope:New("Frame")({
			Name = "Rivet",
			AnchorPoint = Vector2.new(x, y),
			Position = UDim2.new(x, if x > 0 then -3 else 3 + PanelHeader.STRIP, y, if y > 0 then -3 else 3),
			Size = UDim2.fromOffset(RIVET, RIVET),
			BackgroundColor3 = Theme.Brass.Frame,
			BorderSizePixel = 0,
			ZIndex = 2,
			[Children] = {
				round(scope),
				scope:New("UIStroke")({ Color = Theme.Brass.Dark, Thickness = Theme.Stroke.Thin }),
			},
		})
	end
	return {
		scope:New("UIStroke")({ Color = Theme.Iron.Sunken, Thickness = Theme.Stroke.Thin }),
		scope:New("Frame")({
			Name = "TopEdge",
			Position = UDim2.fromOffset(PanelHeader.STRIP + 2, 0),
			Size = UDim2.new(1, -(PanelHeader.STRIP + 4), 0, 1),
			BackgroundColor3 = Theme.Iron.Hover,
			BorderSizePixel = 0,
			ZIndex = 2,
		}),
		if kindLook
			then scope:New("Frame")({
				Name = "KindStrip",
				Size = UDim2.new(0, PanelHeader.STRIP, 1, 0),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if quiet ~= nil and use(quiet) then Theme.Iron.Rule else kindLook.strip
				end),
				BorderSizePixel = 0,
				ZIndex = 2,
				[Children] = round(scope, UDim.new(0, 2)),
			}) :: any
			else nil,
		rivet(0, 0),
		rivet(1, 0),
		rivet(0, 1),
		rivet(1, 1),
	}
end

-- ------------------------------------------------------------------------------------------------ the caption

export type CaptionProps = {
	Title: UsedAs<string>,
	Value: UsedAs<string>?,
	Live: UsedAs<boolean>?, -- it runs now: the value in the active green
	Open: UsedAs<boolean>,
	OnClick: () -> (),
	Name: string?,
	LayoutOrder: UsedAs<number>?,
}

-- HUD R02 (audit P5, UI-ZASADY §4 "one level of folding"): the line of a group inside a panel: its name, its value and
-- a small fold arrow; the whole line folds the rows. UI review 2, round 4: written like the quest tracker's lines (it
-- was small capitals with a rule).
function PanelHeader.caption(scope: Scope, props: CaptionProps): Instance
	local valueProp = props.Value
	local size = scope:Computed(function(use): number
		return Scale.text(use, Theme.TextSize.Small)
	end)
	return scope:New("TextButton")({
		Name = props.Name or "Caption",
		LayoutOrder = props.LayoutOrder,
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, PanelHeader.captionHeight(use(Device.Touch) == true))
		end),
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Text = "",
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnClick()
		end,
		[Children] = {
			-- the texts start under the texts of Cele (its rows are 9 px in)
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, PanelHeader.ROW_INSET) }),
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("TextLabel")({
				Name = "Title",
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				BackgroundTransparency = 1,
				Text = props.Title,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = size,
				TextColor3 = Theme.Iron.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			}),
			scope:New("TextLabel")({
				Name = "Value",
				LayoutOrder = 3,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return if valueProp then use(valueProp) or "" else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				TextColor3 = scope:Computed(function(use): Color3
					return if props.Live ~= nil and use(props.Live) == true
						then Theme.Iron.Success
						else Theme.Brass.Bright
				end),
			}),
			-- in one column with the header's, on the text's middle line
			Chevron(
				scope,
				{ Name = "Arrow", LayoutOrder = 4, Size = ARROW, Open = props.Open, Color = Theme.Iron.TextMuted }
			),
		},
	})
end

-- ------------------------------------------------------------------------------------------------ the header

function PanelHeader.new(scope: Scope, props: Props): Instance
	local hovered = scope:Value(false)
	local fixed = props.Height
	local height = if fixed
		then scope:Computed(function(use): number
			return use(fixed)
		end)
		else PanelHeader.Height(scope)
	local kind = props.Kind
	local kindLook = look(kind)
	local medallionSide = scope:Computed(function(use): number
		local h: number = use(height)
		return if h <= PanelHeader.HEIGHT_PC then math.min(MEDALLION_PC, h - 4) else math.min(MEDALLION_MAX, h - 8)
	end)
	local openProp, valueProp, infoProp, keepProp = props.Open, props.Value, props.Info, props.KeepValue
	local hasValue = scope:Computed(function(use): boolean
		local text = if valueProp then use(valueProp) else nil
		return PanelHeader.showsValue(text, use(openProp) == true, if keepProp then use(keepProp) else nil)
	end)
	local valueW = scope:Computed(function(use): number
		local text = if valueProp then use(valueProp) else nil
		if not text or text == "" then
			return 0
		end
		return math.min(VALUE, TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small) + 2)
	end)
	-- the "i" next to the value (nothing without `Info`, hidden while its text is empty)
	local hasInfo = scope:Computed(function(use): boolean
		local text = if infoProp then use(infoProp) else nil
		return text ~= nil and text ~= "" and not (props.InfoShown ~= nil and use(props.InfoShown) == false)
	end)
	local info: any = if infoProp
		then InfoTip.new(
			scope,
			{ LayoutOrder = 4, Title = props.Title, Text = infoProp, Surface = "iron", Visible = hasInfo }
		)
		else {}
	local medallion: any = if kind then PanelHeader.medallion(scope, kind, medallionSide, { LayoutOrder = 1 }) else {}
	-- the action button's width (its text measured, so "Tablica" and "Board" both fit), 0 without one
	local actionProp = props.Action
	local actionW = scope:Computed(function(use): number
		if not actionProp then
			return 0
		end
		local text: string = use(actionProp.Text)
		return TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 12
	end)
	local action: any = {}
	if actionProp then
		local button = scope:New("TextButton")({
			Name = "Action",
			LayoutOrder = 6,
			Size = scope:Computed(function(use): UDim2
				local h: number = use(height)
				return UDim2.fromOffset(use(actionW), math.max(18, h - 10))
			end),
			AutoButtonColor = true,
			BackgroundColor3 = Theme.Iron.Raised,
			BackgroundTransparency = 0.2,
			Text = actionProp.Text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Tiny,
			TextColor3 = Theme.Brass.Bright,
			ZIndex = 3,
			[OnEvent("Activated")] = function()
				Sounds.play("click")
				actionProp.OnClick()
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = Theme.Brass.Line,
				}),
			},
		})
		if actionProp.Tip then
			Tooltip.attach(scope, button :: GuiObject, actionProp.Tip)
		end
		action = button
	end
	return scope:New("Frame")({
		Name = props.Name or "Header",
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(height))
		end),
		BackgroundTransparency = 1,
		[Children] = {
			-- the whole line folds and opens (the labels over it let the click through; the "i" does not)
			scope:New("TextButton")({
				Name = "Toggle",
				Size = UDim2.fromScale(1, 1),
				AutoButtonColor = false,
				BackgroundColor3 = Theme.Iron.Hover,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(hovered) then 0.4 else 1
				end),
				Text = "",
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					props.OnClick()
				end,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			scope:New("Frame")({
				Name = "Row",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 2,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, ROW_GAP),
					}),
					medallion,
					scope:New("TextLabel")({
						Name = "Title",
						LayoutOrder = 2,
						-- the name takes what the medallion, the value, the "i" and the arrow leave
						Size = scope:Computed(function(use): UDim2
							local taken = ARROW + ROW_GAP
							if kind then
								taken += use(medallionSide) + ROW_GAP
							end
							if use(hasValue) then
								taken += use(valueW) + ROW_GAP
							end
							if use(hasInfo) then
								taken += INFO + ROW_GAP
							end
							local extra: number = use(actionW)
							if extra > 0 then
								taken += extra + ROW_GAP
							end
							return UDim2.new(1, -taken, 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = props.Title,
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Small,
						TextColor3 = props.Color or (if kind then Theme.Iron.Text else Theme.Brass.Bright),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						Name = "Value",
						LayoutOrder = 3,
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(0, use(valueW), 1, 0)
						end),
						Visible = hasValue,
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return if valueProp then use(valueProp) or "" else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if kindLook then kindLook.value else Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Right,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					info,
					Chevron(
						scope,
						{ Name = "Arrow", LayoutOrder = 5, Size = ARROW, Open = openProp, Color = Theme.Iron.TextMuted }
					),
					action,
				},
			}),
		},
	})
end

return PanelHeader
