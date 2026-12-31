--!strict
-- Toast notifications: Toast.push(text, kind, duration, info) from anywhere; Toast.mount(scope, root) once (UIController).
-- UI plan phase 2 (one band of messages at the top, Logic/TopBand): two at once instead of four, under the banner.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): a toast goes
-- through UI/Notify, the one queue of the client's messages (Logic/NoticeQueue): at most 2 on PC in the band under the
-- target, one line in a phone's M zone, the same text within 10 s once with ×N, the same error at most once per 10 s,
-- and in combat an info or success toast waits up to 10 s (then drops). This file keeps the toast's look and its
-- callers' signature; mount builds the whole message host.
-- UI plan package B, texts: a toast is one short line (at most 60 characters, Logic/TextCaps). When there is more to
-- say (`info`, NotificationController: the key's ".info" text) the toast ends with a drawn "i" (a circle with the
-- letter, owner S68: not the sign) and a click or tap on it opens the whole text (UI/Notify.details) and closes it.
-- HUD R02 komunikaty P1 ("four volumes": a toast is the SPEECH volume): a pill as wide as its line (at most
-- Logic/TopBand.TOAST_WIDTH, was 520 for every toast) with the kind's round sign at its left (success a drawn tick,
-- warning "!", error a drawn cross, info "i"), so the kind does not hang on the edge's colour alone (colour-blind
-- players). UI review 2: only the sign keeps the kind's colour; the plate is dark with a thin quiet brass edge.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local RequestGuard = require(ReplicatedStorage.Shared.Logic.RequestGuard)
local SoftRequire = require(script.Parent.Parent.SoftRequire)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local Theme = require(script.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
-- Studio check 2026-10-31 (UI/SoftRequire): about 25 controllers require the toasts, so the new message door is soft
-- here; without it (not synced yet) the toasts show nothing instead of taking those controllers down.
local Notify = SoftRequire(
	function()
		return require(script.Parent.Parent.Notify)
	end,
	{
		push = function(_spec: any): any
			return nil
		end,
		mount = function(_scope: any, _parent: any) end,
		details = function(_build: any, _seconds: any) end,
	} :: any,
	"UI/Notify"
)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

export type Kind = "info" | "success" | "warning" | "error"

type Scope = Fusion.Scope<typeof(Fusion)>
-- UI/Notify.Live (a soft require carries no types)
type Live = { id: number, count: Fusion.Value<number>, phone: boolean, close: () -> (), relayout: () -> () }

local Toast = {}

local HINT_WAIT = 1.5 -- seconds a hint looks for its place (the window opens with a motion)

-- S135: an iron toast with a brass edge; the kind colours its sign (roles of the iron surface).
local ACCENT: { [Kind]: Color3 } = {
	info = Theme.Brass.Line,
	success = Theme.Iron.Success,
	warning = Theme.Iron.Warning,
	error = Theme.Iron.Danger,
}

-- A toast with more to say (`info`): the drawn "i", its gap to the text, a little longer on the screen (to be
-- clicked) and the width of the whole text's panel on PC (a phone's sheet fills the screen's width).
local ICON = 18
local ICON_GAP = 6
local INFO_SECONDS = 6
local INFO_WIDTH = 460
-- HUD R02: the kind's round sign at the pill's left, its gap to the text, the pill's ends.
local SIGN = 26
local SIGN_GAP = 10
local PILL_PAD = 10

-- W28: callers toast a failed request as Text.now(err); "too fast" / "already done" answers
-- (RequestGuard.SILENT: a merged double click, a rate limit, a slot the click before already emptied) show nothing.
local function silent(text: string): boolean
	for key in RequestGuard.SILENT do
		if text == key or text == Text.now(key) then
			return true
		end
	end
	return false
end

-- The whole text behind a toast's "i" (UI/Notify.details): the toast's line, then the text; centred on PC, a phone's
-- sheet fills its width from the top. A tap beside it closes it.
local function infoView(text: string, info: string): (Scope, () -> (), boolean) -> Instance
	return function(s: Scope, _close: () -> (), sheet: boolean): Instance
		local function line(order: number, value: string, color: Color3, font: Font): Instance
			return s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = value,
				RichText = true,
				TextWrapped = true,
				FontFace = font,
				TextSize = Theme.TextSize.Body,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		end
		return s:New("Frame")({
			Name = "ToastInfo",
			AnchorPoint = if sheet then Vector2.zero else Vector2.new(0.5, 0.5),
			Position = if sheet then UDim2.new() else UDim2.fromScale(0.5, 0.5),
			Size = if sheet then UDim2.fromScale(1, 0) else UDim2.fromOffset(INFO_WIDTH, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = Theme.Iron.Surface,
			Active = true, -- a tap inside never reaches the dimmed backdrop
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thick,
					Color = Theme.Iron.Rule,
				}),
				s:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Padding.Medium),
					PaddingBottom = UDim.new(0, Theme.Padding.Medium),
					PaddingLeft = UDim.new(0, Theme.Padding.Medium),
					PaddingRight = UDim.new(0, Theme.Padding.Medium),
				}),
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				line(1, text, Theme.Brass.Bright, Theme.Fonts.BodyBold),
				line(2, info, Theme.Iron.Text, Theme.Fonts.Body),
			},
		})
	end
end

-- The drawn "i" at a toast's right end (owner S68: a circle with the letter, not the sign).
local function infoIcon(s: Scope): Instance
	return s:New("Frame")({
		Name = "Info",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.fromScale(1, 0.5),
		Size = UDim2.fromOffset(ICON, ICON),
		BackgroundColor3 = Theme.Brass.Line,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			s:New("TextLabel")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = "i",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = ICON - 4,
				TextColor3 = Theme.Iron.Surface,
			}),
		},
	})
end

-- A drawn stroke of a sign (the tick's and the cross's arms), `length` x 3 turned `angle` degrees round its centre.
local function arm(s: Scope, x: number, y: number, length: number, angle: number): Instance
	return s:New("Frame")({
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(x, y),
		Size = UDim2.fromOffset(length, 3),
		Rotation = angle,
		BorderSizePixel = 0,
		BackgroundColor3 = Theme.Iron.Surface,
		[Children] = s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
	})
end

-- The kind's round sign (HUD R02 P1): a filled circle in the kind's colour with a tick, "!", a cross or "i".
local function sign(s: Scope, kind: Kind): Instance
	local mark: { Instance }
	if kind == "success" then
		mark = { arm(s, 0.38, 0.58, 8, 45), arm(s, 0.58, 0.5, 13, -50) }
	elseif kind == "error" then
		mark = { arm(s, 0.5, 0.5, 13, 45), arm(s, 0.5, 0.5, 13, -45) }
	else
		mark = {
			s:New("TextLabel")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = if kind == "warning" then "!" else "i",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Surface,
			}),
		}
	end
	return s:New("Frame")({
		Name = "Sign",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromScale(0, 0.5),
		Size = UDim2.fromOffset(SIGN, SIGN),
		BackgroundColor3 = ACCENT[kind],
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			mark :: any,
		},
	})
end

-- HUD R02 P1: the pill's width for `text` (Logic/TextCaps' generous model of the drawn line, the sign, the "i" and
-- UI/Notify's padding), between TopBand.TOAST_MIN and TopBand.TOAST_WIDTH: a short line gets a short pill.
-- A small news (`note`) is said in Small.
function Toast.widthOf(text: string, info: boolean?, note: boolean?): number
	local size = if note then Theme.TextSize.Small else Theme.TextSize.Body
	local line = TextCaps.width(TextCaps.plain(text), size)
	local inset = SIGN + SIGN_GAP + (if info then ICON + ICON_GAP else 0)
	local width = math.ceil(line + inset + 2 * Theme.Padding.Large)
	return math.clamp(width, TopBand.TOAST_MIN, TopBand.TOAST_WIDTH)
end

-- The toast's look in the place UI/Notify gives it: the kind's sign, the text, "×N" when it came again, the "i" when
-- it has `info`.
local function view(text: string, kind: Kind, info: string?, note: boolean?): (Scope, Live) -> Instance
	return function(s: Scope, live: Live): Instance
		local padL = if live.phone then Theme.Padding.Small else PILL_PAD
		local padR = if live.phone then Theme.Padding.Small else Theme.Padding.Medium
		local lead = SIGN + SIGN_GAP
		local inset = if info then ICON + ICON_GAP else 0
		local children: { Instance } = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
				Transparency = 0.35,
			}),
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, padL),
				PaddingRight = UDim.new(0, padR),
			}),
			sign(s, kind),
			s:New("TextLabel")({
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(lead, 0),
				Size = UDim2.new(1, -(lead + inset), 1, 0),
				Text = s:Computed(function(use): string
					local n = use(live.count)
					return if n > 1 then `{text}  ×{n}` else text
				end),
				RichText = true,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = if live.phone or note then Theme.TextSize.Small else Theme.TextSize.Body,
				TextColor3 = Theme.Iron.Text,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				-- review 2026-11-10: a phone's toast is at most M tall (Logic/TopBand.slots): its end shows cut
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		}
		if info then
			table.insert(children, infoIcon(s))
		end
		local props: { [any]: any } = {
			Name = "Toast",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = 0,
			[Children] = children,
		}
		if info == nil then
			return s:New("Frame")(props)
		end
		props.Text = ""
		props.AutoButtonColor = false
		props[OnEvent("Activated")] = function()
			live.close()
			Notify.details(infoView(text, info))
		end
		return s:New("TextButton")(props)
	end
end

-- `info`: the whole text behind the toast's "i" (rich text allowed), nil for a plain toast.
-- A window's first-opening sentence (UnlockController): only where it covers no open window, dropped at once when there
-- is no such place; `shown` once it is on the screen.
function Toast.hint(text: string, seconds: number, shown: () -> ()): { close: () -> () }?
	if silent(text) then
		return nil
	end
	return Notify.push({
		class = "toast",
		text = text,
		tone = "info",
		seconds = seconds,
		wait = HINT_WAIT,
		clear = true,
		w = Toast.widthOf(text, false),
		inset = SIGN + SIGN_GAP,
		build = view(text, "info", nil),
		shown = shown,
	})
end

function Toast.push(text: string, kind: Kind?, duration: number?, info: string?)
	if silent(text) then
		return
	end
	local tone: Kind = kind or "info"
	local note = tone == "info" or tone == "success"
	local handle = Notify.push({
		-- owner 2026-12-31: what only informs stands at the side on PC; a warning and an error at the top
		class = if note then "note" else "toast",
		text = text,
		tone = tone,
		seconds = duration or (if info then INFO_SECONDS else nil),
		w = Toast.widthOf(text, info ~= nil, note),
		inset = SIGN + SIGN_GAP + (if info then ICON + ICON_GAP else 0),
		build = view(text, tone, info, note),
	})
	if handle and tone == "error" then
		Sounds.play("error")
	end
end

-- Builds the message host of the Toasts layer (UI/Notify): the band, the cards, the barks and the cards' full views.
function Toast.mount(scope: Fusion.Scope<typeof(Fusion)>, parent: Instance)
	Notify.mount(scope, parent)
end

return Toast
