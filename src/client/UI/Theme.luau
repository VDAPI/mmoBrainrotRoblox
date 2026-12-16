--!strict
-- Visual language (DESIGN §23): serious fantasy. Every component reads colours, fonts, sizes and
-- timings from here; never hardcode them in screens.
-- S135/S136 "Parchment and iron": the colour values live in Shared/Data/UiPalette (hex, contrast-tested). Windows,
-- cards and sheets draw on `paper` (since 2026-12-09 the owner's dark-brown board in a wooden frame, white text), the
-- HUD and overlays on `iron` (Shared/Data/UiWindows); every interface file uses
-- the roles only. A colour from game data (class, element, rarity, title) reaches a TextColor3 through
-- Theme.readable(hex, surface), a graphic (swatch, map marker, icon tint) through Theme.tint. S136 removed the legacy
-- dark colour table.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Contrast = require(ReplicatedStorage.Shared.Logic.Contrast)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Theme = {}

-- "paper" | "iron" (Theme.readable also takes "hud"; a plain string: Fusion props and locals widen literal unions)
export type SurfaceName = string

export type Roles = {
	Surface: Color3,
	Raised: Color3,
	Sunken: Color3,
	Hover: Color3,
	Selected: Color3,
	Text: Color3,
	TextMuted: Color3,
	Label: Color3,
	Heading: Color3,
	Border: Color3,
	Rule: Color3,
	Accent: Color3,
	AccentText: Color3,
	Danger: Color3,
	DangerText: Color3,
	Success: Color3,
	Warning: Color3,
	Link: Color3,
}

local function roles(s: UiPalette.Surface): Roles
	return table.freeze({
		Surface = Color3.fromHex(s.surface),
		Raised = Color3.fromHex(s.raised),
		Sunken = Color3.fromHex(s.sunken),
		Hover = Color3.fromHex(s.hover),
		Selected = Color3.fromHex(s.selected),
		Text = Color3.fromHex(s.text),
		TextMuted = Color3.fromHex(s.textMuted),
		Label = Color3.fromHex(s.label),
		Heading = Color3.fromHex(s.heading),
		Border = Color3.fromHex(s.border),
		Rule = Color3.fromHex(s.rule),
		Accent = Color3.fromHex(s.accent),
		AccentText = Color3.fromHex(s.accentText),
		Danger = Color3.fromHex(s.danger),
		DangerText = Color3.fromHex(s.dangerText),
		Success = Color3.fromHex(s.success),
		Warning = Color3.fromHex(s.warning),
		Link = Color3.fromHex(s.link),
	})
end

-- S135: the two surfaces (Data/UiPalette): parchment inside windows, iron for title bars, tooltips, HUD, overlays.
Theme.Paper = roles(UiPalette.paper)
Theme.Iron = roles(UiPalette.iron)
Theme.Brass = table.freeze({
	Frame = Color3.fromHex(UiPalette.brass.frame),
	Line = Color3.fromHex(UiPalette.brass.line),
	Bright = Color3.fromHex(UiPalette.brass.bright),
	-- R02 F0a: the brass ramp of family A (rims, okucia, rivets)
	Light = Color3.fromHex(UiPalette.brass.light),
	Dark = Color3.fromHex(UiPalette.brass.dark),
})
Theme.Resource = table.freeze({
	Hp = Color3.fromHex(UiPalette.resource.hp),
	Mana = Color3.fromHex(UiPalette.resource.mana),
	Energy = Color3.fromHex(UiPalette.resource.energy),
	Exp = Color3.fromHex(UiPalette.resource.exp),
	Track = Color3.fromHex(UiPalette.resource.track),
	Shield = Color3.fromHex(UiPalette.resource.shield),
	Heal = Color3.fromHex(UiPalette.resource.heal),
})
Theme.Zone = table.freeze({
	Green = Color3.fromHex(UiPalette.zone.green),
	Yellow = Color3.fromHex(UiPalette.zone.yellow),
	Red = Color3.fromHex(UiPalette.zone.red),
})
-- S136: zone colours as text on iron, medals (rankings, arena, tournaments), monster plates, chat channels, and the
-- background transparency of HUD tiles / plates and of their badges (Data/UiPalette, pairs tested on the brightest world).
-- A nested table (itemTip.delta) is skipped: it gets its own role table.
local function hexes(t: { [string]: any }): { [string]: Color3 }
	local out = {}
	for key, hex in t do
		if type(hex) == "string" then
			out[string.upper(string.sub(key, 1, 1)) .. string.sub(key, 2)] = Color3.fromHex(hex)
		end
	end
	return table.freeze(out)
end
Theme.ZoneText = hexes(UiPalette.zoneText :: any)
Theme.FishBoard = hexes(UiPalette.fishBoard :: any) -- lowienie-R02: the angler's order board, the legend gold
Theme.Medal = hexes(UiPalette.medal :: any)
Theme.Plate = hexes(UiPalette.plate :: any)
Theme.Chat = hexes(UiPalette.chat :: any)
Theme.Glyph = hexes(UiPalette.glyph :: any)
Theme.Mark = hexes(UiPalette.mark :: any)
-- Q-fundament: the ink of a quest window's main button (Theme.Mark.Primary fill)
Theme.MarkInk = Color3.fromHex(UiPalette.markInk)
Theme.Announce = hexes(UiPalette.announce :: any)
Theme.Pvp = hexes(UiPalette.pvp :: any)
-- owner 2026-12-08: the item tooltip (navy panel, blue frame; Components/ItemTooltip)
Theme.ItemTip = hexes(UiPalette.itemTip :: any)
-- Owner 2026-12-09 (his plan "w stylu drewnianej tablicy"): the wooden frame of windows and dialogs and the stone of
-- tabs, section bars and plain buttons (Data/UiPalette wood / stone; UI/Wood draws them).
Theme.Wood = hexes(UiPalette.wood :: any)
Theme.Stone = hexes(UiPalette.stone :: any)
-- R02 F0a (family A "Iron and amber"): the amber of the primary button and of every "on" state (Base, Top, Hot, Deep,
-- Text, EdgeLight, EdgeDark, Glow), the item tooltip's comparison (Better, Worse, Same), the "+N" plaque (Low, Mid,
-- Flame, FlameDeep, FlameText), slot and menu marks (Better, New, Waiting, Urgent, Req, Bound and their texts), the
-- glow of readiness (Ready, Lamp, Hot) and the item slot's face and state ring (Data/UiPalette).
Theme.Accent = hexes(UiPalette.accent :: any)
Theme.ItemTipDelta = hexes(UiPalette.itemTip.delta :: any)
Theme.Upgrade = hexes(UiPalette.upgrade :: any)
Theme.Badge = hexes(UiPalette.badge :: any)
Theme.Glow = hexes(UiPalette.glow :: any)
Theme.Slot = hexes(UiPalette.slot :: any)
-- R02 F0a (hud.sloty P1): the state ring of an item slot lies OUTSIDE it (Ring px out, RingWidth thick) so the rarity
-- frame always stays; a hovered / selected slot rises by Lift px; grids keep at least Gap px between slots.
Theme.RarityFrame = table.freeze({
	Ring = 5,
	RingWidth = 2,
	Lift = 2,
	Gap = 6,
})
Theme.HudAlpha = UiPalette.HUD_ALPHA
Theme.BadgeAlpha = UiPalette.BADGE_ALPHA

-- Untinted image colour (ImageColor3) and the black of overlays / text strokes.
Theme.Plain = Color3.fromHex(UiPalette.neutral.plain)
Theme.Shade = Color3.fromHex(UiPalette.neutral.shade)
Theme.Neutral = hexes(UiPalette.neutral :: any)

-- The role table of a surface ("paper" when nil).
function Theme.surface(name: SurfaceName?): Roles
	return if name == "iron" then Theme.Iron else Theme.Paper
end

local readableCache: { [string]: Color3 } = {}

-- The background colours of a surface (UiPalette.BACKGROUNDS: surface, raised, sunken, hover, selected).
local function backgroundsOf(surface: SurfaceName?): { string }
	local s = (if surface == "iron" then UiPalette.iron else UiPalette.paper) :: any
	local out = {}
	for _, role in UiPalette.BACKGROUNDS do
		table.insert(out, s[role] :: string)
	end
	return out
end

-- S136: "hud" = the iron roles plus the translucent HUD tiles over the brightest world (UiPalette.HUD_TILES), for text
-- on tiles with Theme.HudAlpha.
local hudBackgrounds = backgroundsOf("iron")
for _, tile in UiPalette.HUD_TILES do
	table.insert(hudBackgrounds, tile)
end
local BACKGROUNDS = { paper = backgroundsOf("paper"), iron = backgroundsOf("iron"), hud = hudBackgrounds }

-- Hex of a game-data colour corrected to the contrast `min` (default 4.5) on every background role of the surface
-- (rows on Raised / Selected included); `surface` "hud" also covers the translucent HUD tiles.
function Theme.readableHex(hex: string, surface: SurfaceName?, min: number?): string
	local list = if surface == "hud"
		then BACKGROUNDS.hud
		elseif surface == "iron" then BACKGROUNDS.iron
		else BACKGROUNDS.paper
	return Contrast.readableOn(hex, list, min or UiPalette.MIN_TEXT)
end

-- S135: a colour from game data (class, element, rarity, title, TooltipModel `hex`) as text on a surface: the only
-- way from such a hex to TextColor3 in windows on the new look. Cached by key.
function Theme.readable(hex: string, surface: SurfaceName?, min: number?): Color3
	local key = `{hex}|{surface or "paper"}|{min or 0}`
	local cached = readableCache[key]
	if cached then
		return cached
	end
	local color = Color3.fromHex(Theme.readableHex(hex, surface, min))
	readableCache[key] = color
	return color
end

-- S136: a game-data colour drawn as a graphic, never as text: a colour swatch (dye, frame, mount), a map or minimap
-- marker, an icon tint, a ground ring. Text from such a colour goes through Theme.readable.
function Theme.tint(hex: string): Color3
	return Color3.fromHex(hex)
end

-- "#RRGGBB" of a token for RichText `<font color="...">`.
function Theme.hex(color: Color3): string
	return "#" .. string.upper(color:ToHex())
end

-- A token mixed towards another (hover / pressed / disabled states of components).
function Theme.mix(a: Color3, b: Color3, t: number): Color3
	return a:Lerp(b, t)
end

-- Item rarity colours live in Shared.Data.Rarities (S30: `color`, `textColor`, `frame`); see UI/ItemText.

-- S135: Merriweather (the heaviest weight; Roblox picks the nearest it has) for window titles and headings instead
-- of the decorative Fondamento; Builder Sans stays the body face (the Roblox counterpart of the mock-up's sans).
local DISPLAY = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Heavy)

Theme.Fonts = {
	Display = DISPLAY,
	Body = Font.fromEnum(Enum.Font.BuilderSans),
	BodyBold = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Bold),
	BodyMedium = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Medium),
	-- W28: floating combat numbers (the display serif, heavy)
	Numbers = DISPLAY,
}

-- Sizes are in pixels at the base resolution; UIScale adapts them to the screen.
-- S135: Caption only for upper-case section labels; body text >= Small (17).
-- R02 (owner 2026-12-15: smaller than the mock-ups, text >= 12 px at 1080p): Tiny for badges and plaques on slots
-- and buttons (key hint, count, "+N", "Lv 42").
Theme.TextSize = {
	Tiny = 13,
	Caption = 15,
	Small = 17,
	Body = 20,
	Large = 24,
	Title = 30,
	Hero = 64,
}

Theme.Size = {
	ButtonHeight = 52,
	ButtonHeightSmall = 40,
	IconButton = 52,
	MinTouch = 44,
	InputHeight = 52,
	WindowHeader = 52,
	BarHeight = 22,
	-- S135
	RowHeight = 48, -- list row (>= MinTouch)
	SlotSize = 64, -- item slot (ItemSlot default)
	FrameOuter = 3, -- iron window frame
	FrameInner = 1, -- brass line inside it
	HeaderRule = 2, -- brass line under the title bar
	-- Owner 2026-11-10 (UI plan, readable UI): the phone's title bar, tab strips, fold headers, a folded HUD panel's
	-- line, a phone HUD line, the item tooltip, the (i) box and the modal (Logic/WindowFrame, Logic/Popover)
	WindowHeaderCompact = 44,
	TabHeight = 44,
	SectionHeader = 32,
	PanelLine = 32,
	HudLine = 52,
	TooltipWidth = 340,
	InfoTipWidth = 320,
	ModalWidth = 520,
	-- UI plan, package C: a list row with a second line (Components/ListRow `Tall`)
	RowHeightTall = 64,
	-- R02 F0b-2 controls (hud.kontrolki, ~85% of the mock-up): the switch's groove, a select / segmented strip, the
	-- slider's groove and knob, its value box, the key hint plaque of an icon button
	ToggleWidth = 56,
	ToggleHeight = 24,
	ControlHeight = 36,
	SegmentHeight = 30,
	SliderTrack = 8,
	SliderKnob = 20,
	ValueWidth = 44,
	ValueHeight = 24,
	KeyHint = 16,
}

Theme.Corner = {
	Small = UDim.new(0, 6),
	Medium = UDim.new(0, 10),
	Large = UDim.new(0, 16),
	Round = UDim.new(1, 0),
}

Theme.Padding = {
	Tiny = 4,
	Small = 8,
	Medium = 14,
	Large = 22,
	Huge = 36,
}

Theme.Stroke = {
	Thin = 1,
	Normal = 2,
	Thick = 3,
	-- The room a clipping frame (ScrollingFrame, ClipsDescendants) keeps at its edges: a UIStroke is drawn outside its
	-- element, so a selected card or a ring touching the edge lost its outer line (owner 2026-12-09, "ucina").
	Room = 4,
}

Theme.Anim = {
	Fast = TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	Normal = TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	Slow = TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	BarSpeed = 18, -- Spring speed for resource bars
	-- W28: a window opens from this scale and this many pixels lower, on a slightly bouncy spring
	WindowFrom = 0.93,
	WindowRise = 16,
	WindowSpeed = 28,
	WindowDamping = 0.72,
	-- W28 (part 2): closing plays the opening backwards, short and accelerating (UI/Motion); the window is
	-- removed when it ends
	WindowClose = TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
	WindowCloseTime = 0.12,
	-- W28: a pressed button sinks to this scale (HUD icon buttons a little deeper)
	PressScale = 0.96,
	PressScaleIcon = 0.92,
	PressSpeed = 40,
	-- W28: the pale "ghost" of lost HP holds this long, then drains to the new value
	-- R02 F0a: 0.6 s (W28 0.35), long enough to read the size of the hit
	BarGhostHold = 0.6,
	BarGhost = TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	-- W28: a low HP bar breathes (one way of the loop) and toasts fade out over this time
	BarPulse = TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
	ToastOut = TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
	ToastOutTime = 0.25,
	ToastFrom = 0.94,
}

-- Base resolution for UIScale (see UI/Scale).
Theme.BaseResolution = Vector2.new(1920, 1080)
-- Touch devices use a smaller base so everything renders larger.
Theme.BaseResolutionTouch = Vector2.new(1280, 720)

return Theme
