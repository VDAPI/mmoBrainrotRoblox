--!strict
-- Row of buff / debuff icons read from a model's "Effects" attribute ("kind:expiresAt[:value];..." in server time,
-- written by StatusEffectService, decoded by Logic/EffectStack) and its "EffectFrom" (each kind's start and who applied
-- it). The server sends one entry per kind, so one icon per kind. Used over the portrait (Hud/EffectsRow) and by the
-- target frame (Hud/TargetFrame).
-- S72: the "Fury" / "FuryMax" attributes (Fury of the Berserker) add a counter "7/10", gold when full.
-- S119: the owner's picture of the effect (Logic/UiArt.effect) once its atlas is loaded, the glyph otherwise.
-- HUD R02 efekty (art/zespol/hud/efekty, audit P1-P3, P5, P6; Logic/EffectRow decides what shows):
--   * good: rounded frame with a green rim; bad: cut corners, a thick red rim, a dark red face (the HUD frames sheet's
--     "buff" / "debuff" once uploaded, drawn in code until then), so they differ without colour too;
--   * bad first (shortest first), then good; bad `Size` px, good about 80 % of it; '+N' when the row is full;
--   * time as a dark wipe (Hud/CooldownDial), the seconds only in the last 10 s on a plaque, the rim flashes in the
--     last 3 s; lasting markers have a thin outer rim and no wipe; stacks on a gold pill in the corner;
--   * a target (`Target`): the local player's own bad ones first and big with an amber bar over them, everyone else's
--     small and dimmed;
--   * a phone (`FoldGood`): all good ones fold into one green counter "7 ▲"; a tap on it (or on '+N') opens the list
--     under the row (over it with `ListUp`; name and time, closes after LIST_CLOSE s or by its x), PC opens it on hover.
-- Built once: a fixed pool of SLOTS icons whose few primitive values the 0.25 s clock sets, nothing is rebuilt.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local CooldownDial = require(script.Parent.CooldownDial)
local EffectTip = require(script.Parent.Parent.Parent.EffectTip)
local EffectRow = require(ReplicatedStorage.Shared.Logic.EffectRow)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children = Fusion.Children
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type Entry = EffectRow.Entry

export type Props = {
	Model: Fusion.UsedAs<Model?>,
	Position: Fusion.UsedAs<UDim2>?,
	AnchorPoint: Vector2?,
	Size: number?, -- a bad icon's side (default 30)
	Good: number?, -- a good icon's side (default 80 % of Size)
	Max: Fusion.UsedAs<number>?, -- at most this many icons' room, then '+N' (nil: the room of 8)
	Width: Fusion.UsedAs<number>?, -- the row's width (wins over Max)
	Times: boolean?, -- the time on every icon that has one, not only in its last seconds (the own row on PC)
	Caption: boolean?, -- false: no seconds on the icons (the tiny icons in a phone's target frame)
	Under: boolean?, -- the time stands under the icon, off its picture
	Visible: Fusion.UsedAs<boolean>?,
	Target: boolean?, -- a target's row: my bad ones first and big, everyone else's small and dimmed
	FoldGood: Fusion.UsedAs<boolean>?, -- a phone: the good ones fold into one counter
	ListUp: boolean?, -- the list opens over the row (for a row with its owner under it)
}

local TICK = 0.25
local SLOTS = 12 -- the most icons one row draws
local GAP = 4
local LIST_W = 220
local LIST_ROW = 22
local LIST_MAX = 8
local LIST_CLOSE = 4 -- s, a list opened by touch closes by itself
local CLOSE = 44 -- the list's x on touch (the 44-pt touch target)
local MINE_BAR = 3
local OTHER_ALPHA = 0.45 -- everyone else's effects on a target

local BUFF = Theme.Iron.Success
local DEBUFF = Theme.Iron.Danger
local DEBUFF_FACE = Theme.Iron.Sunken:Lerp(Theme.Iron.Danger, 0.28)

-- The model's entries: effects, then the Fury counter; each with its whole time and sources.
local function read(model: Model?, me: number): { Entry }
	if not model then
		return {}
	end
	local now = Workspace:GetServerTimeNow()
	local from = EffectStack.decodeFrom(model:GetAttribute("EffectFrom"))
	local list: { Entry } = {}
	-- walka-C (merged): good kinds many skills give come one icon per skill, with that skill's picture and name
	for _, shown in EffectStack.decodeSplit(model:GetAttribute("Effects"), now) do
		local origin = from[shown.kind]
		local total = if origin then shown.left + (now - origin.startedAt) else nil
		local sources = if origin then origin.from else nil
		table.insert(list, {
			kind = shown.kind,
			left = shown.left,
			value = shown.value,
			stacks = shown.stacks,
			skill = shown.skill,
			total = total,
			from = sources,
			mine = EffectRow.mine(sources, me),
		})
	end
	local stacks = model:GetAttribute("Fury")
	local max = model:GetAttribute("FuryMax")
	if type(stacks) == "number" and stacks > 0 then
		local cap = if type(max) == "number" then max else nil
		table.insert(list, {
			kind = "fury",
			left = 0,
			count = stacks,
			max = cap,
			full = cap ~= nil and stacks >= cap,
			mine = true,
		})
	end
	return list
end

-- "12 s" / "3 min" for the tooltip and the list ("" for counters and lasting ones).
local function timeText(use: Fusion.Use, entry: Entry): string
	if entry.count or EffectRow.kind(entry.kind).lasting or entry.left <= 0 then
		return ""
	end
	if entry.left >= 60 then
		return Text.get(use, "hud.fx.min", { n = math.ceil(entry.left / 60) })
	end
	return Text.get(use, "hud.fx.sec", { n = math.ceil(entry.left) })
end

-- walka-C's texts (UI/EffectTip) read an entry with a plain `mine`
local function tipEntry(entry: Entry): EffectTip.Entry
	return {
		kind = entry.kind,
		left = entry.left,
		value = entry.value,
		stacks = entry.stacks,
		skill = entry.skill,
		mine = entry.mine == true,
		count = entry.count,
	}
end

local function nameText(use: Fusion.Use, entry: Entry): string
	-- walka-C: a per-skill icon names its skill ("Wzmocnienie: Okrzyk bojowy")
	local name = EffectTip.name(use, tipEntry(entry))
	if entry.count then
		return `{name} {EffectRow.seconds(entry)}`
	end
	if entry.value then
		return Text.get(use, "effect.withValue", { name = name, value = entry.value })
	end
	return name
end

-- "From you" / "From: Ann, Bob" / "From an enemy or the world".
local function fromText(use: Fusion.Use, entry: Entry, me: number): string?
	local from = entry.from
	if not from or #from == 0 then
		return nil
	end
	if #from == 1 and EffectRow.mine(from, me) then
		return Text.get(use, "hud.fx.fromYou")
	end
	local names = {}
	local world = false
	for _, key in from do
		local id = tonumber(string.match(key, "^p(%d+)$"))
		if id == nil then
			world = true
		elseif id == me then
			table.insert(names, Text.get(use, "hud.fx.you"))
		else
			local player = Players:GetPlayerByUserId(id)
			if player then
				table.insert(names, player.DisplayName)
			end
		end
		if #names >= 2 then
			break
		end
	end
	if #names == 0 then
		return if world then Text.get(use, "hud.fx.fromWorld") else nil
	end
	return Text.get(use, "hud.fx.from", { names = table.concat(names, ", ") })
end

local function EffectIcons(scope: Scope, props: Props): Instance
	local bad = props.Size or 30
	local good = props.Good or math.max(16, math.floor(bad * 0.8 + 0.5))
	local caption = props.Caption ~= false
	local onTarget = props.Target == true
	local localPlayer = Players.LocalPlayer
	local me = if localPlayer then localPlayer.UserId else 0
	local chip = good
	local counterW = good + 18
	local touch = UserInputService.TouchEnabled and not UserInputService.MouseEnabled

	local width = scope:Computed(function(use): number
		if props.Width then
			return use(props.Width)
		end
		local cap: number = if props.Max then use(props.Max) else 8
		return (cap + 1) * (bad + GAP) - GAP
	end)
	local fold = scope:Computed(function(use): boolean
		return if props.FoldGood ~= nil then use(props.FoldGood) == true else false
	end)

	local all = scope:Value({} :: { Entry })
	local fit = scope:Computed(function(use): EffectRow.Fit
		local isFold = use(fold)
		return EffectRow.fit(EffectRow.order(use(all), onTarget), {
			width = use(width),
			bad = bad,
			good = good,
			gap = GAP,
			chip = if isFold then counterW else chip,
			foldGood = isFold,
			target = onTarget,
			max = SLOTS,
		})
	end)

	-- The open list: "rest" (behind '+N'), "good" (the phone's counter) or nil.
	local listOpen = scope:Value(nil :: string?)
	local openedAt = 0

	local buffArt, buffRegion = UiArt.regionArt(UiArt.hudFrame("buff"))
	local debuffArt, debuffRegion = UiArt.regionArt(UiArt.hudFrame("debuff"))
	local framed = buffArt ~= nil and debuffArt ~= nil

	-- one icon of the pool
	local function slot(index: number): Instance
		local entry = scope:Computed(function(use): Entry?
			return use(fit).shown[index]
		end)
		-- primitives, so the clock touches only what changes
		local kind = scope:Computed(function(use): string?
			local e = use(entry)
			return if e then e.kind else nil
		end)
		local side = scope:Computed(function(use): number
			return use(fit).sizes[index] or good
		end)
		local isGood = scope:Computed(function(use): boolean
			local k = use(kind)
			return k == nil or EffectRow.kind(k).good
		end)
		local lasting = scope:Computed(function(use): boolean
			local k = use(kind)
			return k ~= nil and EffectRow.kind(k).lasting == true
		end)
		local dim = scope:Computed(function(use): boolean
			local e = use(entry)
			return onTarget and e ~= nil and not e.mine
		end)
		local mineBar = scope:Computed(function(use): boolean
			local e = use(entry)
			return onTarget and e ~= nil and e.mine == true and not EffectRow.kind(e.kind).good
		end)
		local wipe = scope:Computed(function(use): number
			local e = use(entry)
			return if e then EffectRow.wipe(e) else 0
		end)
		local seconds = scope:Computed(function(use): string
			local e = use(entry)
			return if e and caption then EffectRow.seconds(e, props.Times) else ""
		end)
		local stacks = scope:Computed(function(use): string
			local e = use(entry)
			return if e then EffectRow.stacks(e) else ""
		end)
		local flash = scope:Computed(function(use): boolean
			local e = use(entry)
			return e ~= nil and EffectRow.flashing(e)
		end)
		local full = scope:Computed(function(use): boolean
			local e = use(entry)
			return e ~= nil and e.full == true
		end)
		-- walka-C: a per-skill icon shows the skill's picture
		local artKey = scope:Computed(function(use): string?
			local e = use(entry)
			if e and e.skill then
				return UiArt.skill(e.skill)
			end
			local k = use(kind)
			return if k then UiArt.effect(k) else nil
		end)
		local artShown = ArtIcon.Shown(scope, artKey)
		local rim = scope:Computed(function(use): Color3
			if use(full) then
				return Theme.Brass.Bright
			end
			if use(flash) then
				return Theme.Glow.Hot
			end
			return if use(isGood) then BUFF else DEBUFF
		end)
		local alpha = scope:Computed(function(use): number
			return if use(dim) then OTHER_ALPHA else 0
		end)

		local function frameImage(goodFrame: boolean): Instance?
			local art = if goodFrame then buffArt else debuffArt
			local region = if goodFrame then buffRegion else debuffRegion
			if not art or not region then
				return nil
			end
			return scope:New("ImageLabel")({
				Name = if goodFrame then "BuffFrame" else "DebuffFrame",
				Position = UDim2.fromOffset(-3, -3),
				Size = UDim2.new(1, 6, 1, 6),
				BackgroundTransparency = 1,
				Image = art,
				ImageRectOffset = Vector2.new(region.x, region.y),
				ImageRectSize = Vector2.new(region.w, region.h),
				ImageColor3 = scope:Computed(function(use): Color3
					return if use(flash) or use(full) then use(rim) else Theme.Plain
				end),
				ImageTransparency = alpha,
				Visible = scope:Computed(function(use): boolean
					return use(isGood) == goodFrame
				end),
				ZIndex = 4,
			})
		end

		-- the cut corners of a bad icon drawn in code: four red wedges clipped to the rim's box
		local function wedge(x: number, y: number): Instance
			return scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(x, y),
				Size = UDim2.fromScale(0.42, 0.42),
				Rotation = 45,
				BackgroundColor3 = rim,
				BackgroundTransparency = alpha,
				BorderSizePixel = 0,
				ZIndex = 4,
			})
		end

		local icon = scope:New("TextButton")({
			Name = "Effect",
			LayoutOrder = index,
			AutoButtonColor = false,
			Selectable = false,
			Size = scope:Computed(function(use): UDim2
				local s = use(side)
				return UDim2.fromOffset(s, s)
			end),
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(isGood) then Theme.Iron.Surface else DEBUFF_FACE
			end),
			BackgroundTransparency = scope:Computed(function(use): number
				-- the painted bad frame has cut corners: a square ground would look out of them
				if framed and not use(isGood) then
					return 1
				end
				return if use(dim) then 0.5 else Theme.HudAlpha
			end),
			Text = scope:Computed(function(use): string
				local k = use(kind)
				return if k == nil
						or use(artShown)
						or UiArtState.waiting(use, use(artKey))
					then ""
					else EffectRow.kind(k).glyph
			end),
			TextScaled = true,
			FontFace = Theme.Fonts.BodyBold,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(isGood) then BUFF else DEBUFF
			end),
			TextTransparency = alpha,
			Visible = scope:Computed(function(use): boolean
				return use(entry) ~= nil
			end),
			[Children] = {
				scope:New("UICorner")({
					CornerRadius = scope:Computed(function(use): UDim
						return if use(isGood) then Theme.Corner.Small else UDim.new(0, 2)
					end),
				}),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, 3),
					PaddingBottom = UDim.new(0, 3),
					PaddingLeft = UDim.new(0, 3),
					PaddingRight = UDim.new(0, 3),
				}),
				ArtIcon.Image(scope, { Key = artKey, Corner = Theme.Corner.Small }),
				-- the time: a dark wipe over the picture (lasting ones and counters have none)
				scope:New("Frame")({
					Name = "Wipe",
					Position = UDim2.fromOffset(-3, -3),
					Size = UDim2.new(1, 6, 1, 6),
					BackgroundTransparency = 1,
					ZIndex = 3,
					[Children] = CooldownDial(scope, { Fraction = wipe, Corner = Theme.Corner.Small, ZIndex = 3 }),
				}),
				-- the rim drawn in code: 2 px green rounded / 3 px red with cut corners
				-- round 4: a good one always has it (the drawn frame's green was too dark to read as good)
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Enabled = scope:Computed(function(use): boolean
						return not framed or use(isGood)
					end),
					Color = rim,
					Thickness = scope:Computed(function(use): number
						return if use(isGood) then Theme.Stroke.Normal else Theme.Stroke.Thick
					end),
					Transparency = alpha,
				}) :: any,
				if framed
					then nil
					else scope:New("Frame")({
						Name = "Corners",
						Position = UDim2.fromOffset(-6, -6),
						Size = UDim2.new(1, 12, 1, 12),
						BackgroundTransparency = 1,
						ClipsDescendants = true,
						Visible = scope:Computed(function(use): boolean
							return not use(isGood)
						end),
						ZIndex = 4,
						[Children] = { wedge(0, 0), wedge(1, 0), wedge(0, 1), wedge(1, 1) },
					}) :: any,
				frameImage(false) :: any,
				-- a lasting marker (no time): a thin light ring outside the rim
				scope:New("Frame")({
					Name = "Lasting",
					Position = UDim2.fromOffset(-6, -6),
					Size = UDim2.new(1, 12, 1, 12),
					BackgroundTransparency = 1,
					Visible = lasting,
					ZIndex = 4,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = Theme.Iron.Text,
							Thickness = Theme.Stroke.Thin,
							Transparency = 0.35,
						}),
					},
				}),
				-- my effect on a target: an amber bar over the icon
				scope:New("Frame")({
					Name = "Mine",
					AnchorPoint = Vector2.new(0.5, 1),
					Position = UDim2.new(0.5, 0, 0, -7),
					Size = UDim2.new(1, -2, 0, MINE_BAR),
					BackgroundColor3 = Theme.Glow.Lamp,
					BorderSizePixel = 0,
					Visible = mineBar,
					ZIndex = 5,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
				}),
				-- the last seconds on a dark plaque, low on the icon (`Under`: under it)
				scope:New("TextLabel")({
					Name = "Seconds",
					AnchorPoint = Vector2.new(0.5, if props.Under then 0 else 1),
					Position = UDim2.new(0.5, 0, 1, if props.Under then 4 else 5),
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(0, Scale.text(use, Theme.TextSize.Tiny) + 1)
					end),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = Theme.Shade,
					BackgroundTransparency = 0.15,
					Text = seconds,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = scope:Computed(function(use): number
						return Scale.text(use, Theme.TextSize.Tiny)
					end),
					TextColor3 = scope:Computed(function(use): Color3
						return if use(full) then Theme.Brass.Bright else Theme.Iron.Text
					end),
					Visible = scope:Computed(function(use): boolean
						return use(seconds) ~= ""
					end),
					ZIndex = 6,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
					},
				}),
				-- stacks on a gold pill in the top-right corner (inside the row's height, never over a neighbour)
				scope:New("TextLabel")({
					Name = "Stacks",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, 5, 0, -5),
					Size = UDim2.fromOffset(0, 14),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = Theme.Brass.Bright,
					Text = stacks,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					TextColor3 = Theme.Shade,
					Visible = scope:Computed(function(use): boolean
						return use(stacks) ~= ""
					end),
					ZIndex = 6,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 7) }),
						scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
					},
				}),
			} :: any,
		})
		Tooltip.attach(
			scope,
			icon :: GuiObject,
			scope:Computed(function(use): string
				local e = use(entry)
				if not e then
					return ""
				end
				local line = nameText(use, e)
				local t = timeText(use, e)
				if t ~= "" then
					line = `{line} · {t}`
				end
				local who = fromText(use, e, me)
				if who then
					line = `{line}\n{who}`
				end
				-- walka-C (audit walka-statusy P2): one sentence of what it does (effect.<kind>.short)
				local short = EffectTip.short(use, e.kind)
				return if short then `{line}\n{short}` else line
			end),
			-- walka-C: the details key adds the strength, time, stacks and what it combines with
			scope:Computed(function(use): string
				local e = use(entry)
				return if e then EffectTip.details(use, tipEntry(e), false) else ""
			end)
		)
		return icon
	end

	local slots = table.create(SLOTS)
	for i = 1, SLOTS do
		table.insert(slots, slot(i))
	end

	-- '+N' (the rest) and the phone's counter of good ones
	local restCount = scope:Computed(function(use): number
		return #use(fit).rest
	end)
	local goodCount = scope:Computed(function(use): number
		return #use(fit).good
	end)
	local function chipButton(name: string, which: string, order: number): Instance
		local count = if which == "rest" then restCount else goodCount
		return scope:New("TextButton")({
			Name = name,
			LayoutOrder = order,
			AutoButtonColor = false,
			Selectable = false,
			Size = UDim2.fromOffset(if which == "rest" then chip else counterW, good),
			BackgroundColor3 = Theme.Iron.Raised,
			BackgroundTransparency = Theme.HudAlpha,
			Text = scope:Computed(function(use): string
				local n = use(count)
				return if which == "rest" then `+{n}` else Text.get(use, "hud.fx.goodCount", { n = n })
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Tiny,
			TextColor3 = if which == "rest" then Theme.Iron.Text else BUFF,
			Visible = scope:Computed(function(use): boolean
				return use(count) > 0
			end),
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = scope:Computed(function(use): Color3
						if use(listOpen) == which then
							return Theme.Glow.Lamp
						end
						return if which == "rest" then Theme.Brass.Line else BUFF
					end),
					Thickness = Theme.Stroke.Normal,
				}),
			},
			[Fusion.OnEvent("Activated")] = function()
				if peek(listOpen) == which then
					listOpen:set(nil)
				else
					listOpen:set(which)
					openedAt = if touch then os.clock() else 0
				end
			end,
			[Fusion.OnEvent("MouseEnter")] = function()
				if not touch then
					listOpen:set(which)
					openedAt = 0
				end
			end,
			[Fusion.OnEvent("MouseLeave")] = function()
				if not touch and peek(listOpen) == which then
					listOpen:set(nil)
				end
			end,
		})
	end

	-- the list under the row: a header and one line per effect (glyph, name, time)
	local listEntries = scope:Computed(function(use): { Entry }
		local which = use(listOpen)
		local f = use(fit)
		local chosen = if which == "rest" then f.rest elseif which == "good" then f.good else {}
		return if #chosen > LIST_MAX then table.move(chosen, 1, LIST_MAX, 1, {}) else chosen
	end)
	local function listRow(index: number): Instance
		local entry = scope:Computed(function(use): Entry?
			return use(listEntries)[index]
		end)
		return scope:New("Frame")({
			Name = `Row{index}`,
			LayoutOrder = index + 1,
			Size = UDim2.new(1, 0, 0, LIST_ROW),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(entry) ~= nil
			end),
			[Children] = {
				ArtIcon(scope, {
					Name = "Icon",
					Size = UDim2.fromOffset(18, LIST_ROW),
					Key = scope:Computed(function(use): string?
						local e = use(entry)
						if not e then
							return nil
						end
						return if e.skill then UiArt.skill(e.skill) else UiArt.effect(e.kind)
					end),
					Glyph = scope:Computed(function(use): string
						local e = use(entry)
						return if e then EffectRow.kind(e.kind).glyph else ""
					end),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Caption },
					GlyphColor = scope:Computed(function(use): Color3
						local e = use(entry)
						return if e and not EffectRow.kind(e.kind).good then DEBUFF else BUFF
					end),
				}) :: any,
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(22, 0),
					Size = UDim2.new(1, -72, 1, 0),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local e = use(entry)
						return if e then nameText(use, e) else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					TextColor3 = Theme.Iron.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				scope:New("TextLabel")({
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(48, LIST_ROW),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local e = use(entry)
						return if e then timeText(use, e) else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					TextColor3 = Theme.Iron.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
			},
		})
	end
	local rows = table.create(LIST_MAX)
	for i = 1, LIST_MAX do
		table.insert(rows, listRow(i))
	end
	local list = scope:New("Frame")({
		Name = "List",
		AnchorPoint = if props.ListUp then Vector2.new(0, 1) else Vector2.zero,
		Position = UDim2.fromOffset(0, if props.ListUp then -8 else bad + 8),
		Size = UDim2.fromOffset(LIST_W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.08,
		Visible = scope:Computed(function(use): boolean
			return use(listOpen) ~= nil and #use(listEntries) > 0
		end),
		ZIndex = 20,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Iron.Border,
				Thickness = Theme.Stroke.Normal,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:New("Frame")({
				Name = "Head",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, if touch then CLOSE else LIST_ROW),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Size = UDim2.new(1, if touch then -CLOSE else 0, 1, 0),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local which = use(listOpen)
							local n = if which == "good" then use(goodCount) else use(restCount)
							local key = if which == "good" then "hud.fx.listGood" else "hud.fx.listMore"
							return Text.get(use, key, { n = n })
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Iron.Label,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					if touch
						then scope:New("TextButton")({
							Name = "Close",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, 6, 0, 0),
							Size = UDim2.fromOffset(CLOSE, CLOSE),
							BackgroundTransparency = 1,
							Text = "×",
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Iron.Text,
							[Fusion.OnEvent("Activated")] = function()
								listOpen:set(nil)
							end,
						}) :: any
						else nil,
				} :: any,
			}),
			rows :: any,
		} :: any,
	})

	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator < TICK then
				return
			end
			accumulator = 0
			if props.Visible ~= nil and not peek(props.Visible) then
				if #peek(all) > 0 then
					all:set({})
					listOpen:set(nil)
				end
				return
			end
			local entries = read(peek(props.Model), me)
			-- 2026-12-24 (lagi): nothing before and nothing now: the row's graph rests
			if #entries > 0 or #peek(all) > 0 then
				all:set(entries)
			end
			if openedAt > 0 and os.clock() - openedAt >= LIST_CLOSE then
				openedAt = 0
				listOpen:set(nil)
			end
		end)
	)

	return scope:New("Frame")({
		Name = "EffectIcons",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(width), bad)
		end),
		BackgroundTransparency = 1,
		Visible = props.Visible,
		[Children] = {
			scope:New("Frame")({
				Name = "Row",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, GAP),
					}),
					slots :: any,
					chipButton("More", "rest", SLOTS + 1),
					chipButton("Good", "good", SLOTS + 2),
				} :: any,
			}),
			list,
		} :: any,
	})
end

return EffectIcons
