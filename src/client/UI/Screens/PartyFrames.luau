--!strict
-- Party member frames (DESIGN §17). A click (or tap) targets the member (heals), a right click opens the player menu,
-- F2-F5 pick them in this order (TargetController.SelectPartyMember, Data/Keybinds target_party1..4). The rows step out of sight while an open
-- window covers them (UI/HudCover.bind); the player may move, scale or hide them (UI/HudSlots "party").
-- HUD R02 grupa (audit hud.grupa P1-P5, owner 2026-12-15: smaller than the mock-ups, readable, a free screen):
--   * PC: a row of HudZones.PARTY_PC (312 x 72, one every 78 from HudStack.PARTY_TOP; ~80% of the mock-up's 393 x 90):
--     a forged medallion (Components/PortraitFrame `Ring`) with the class emblem, the level plate under it and the
--     leader's crown over it; then the name, up to 3 effects (harmful first, a violet rim: Purify takes them) and '+N',
--     the life bar (17 px, its percent on a pill, the numbers while the mouse is on the row) with the absorb shield and
--     the heal on the way (Components/Bar Shield / Heal), and the mana strip (7 px).
--   * States by shape, never by a word in the name line (P2): the target = an amber rim and an arrow; under 35% life
--     (Logic/PartyState.LOW) = a reddish plate, the reddened ring and a red glow breathing round the life bar; fallen =
--     a grey emblem with the skull and "Fallen · 0:14" (the countdown of the death branch) instead of the bars; far or
--     on another map = the row dimmed with an arrow and the studs, or the map's name, where the effects stand.
--   * P4: during the dungeon gate's ready check (state branch `readyCheck`) each row's medallion carries ✓ / × / …,
--     so the prompt itself keeps only "Ready?" and the time (Screens/ReadyCheck).
--   * Phone (P5): one line of the stack ("party", Logic/PhoneHud): the members' tiles fill PARTY_WIDTH (4 tiles, no
--     '+N'; a party has at most 4 others), each a bright class emblem, the life strip (7 px) and mana (3 px), the crown,
--     the skull, the dimming, a red rim when low and the amber rim of the target.
--   * A tablet draws the PC row at HudStack.PARTY_ROW / PARTY_PC.row (its column's step).
-- Each member's row is built once and follows the state (ForValues by user id): the bars glide and the hover stays.

-- Merged with main 2026-12-16 (audyt-spolecznosc druzyna P2 drew the same frames in parallel; HUD R02's rows and tiles
-- stay): Cleric A (package G1/G2, Soothing Hand) with the reliefHeal hook a living member below HEALER.reliefBelow %
-- gets a red veil breathing over the life bar (a phone's tile: over the tile), Logic/HealerTrunk.dying.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Components.Bar)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Device = require(script.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HealerTrunk = require(ReplicatedStorage.Shared.Logic.HealerTrunk)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local PartyState = require(ReplicatedStorage.Shared.Logic.PartyState)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local SkillInfo = require(script.Parent.Parent.SkillInfo)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>

export type Options = {
	Target: Fusion.UsedAs<Model?>?, -- the local player's target (the amber rim)
	OpenMenu: ((userId: number, at: Vector2) -> ())?, -- a right click on a row: the player menu
}

-- PC row (Logic/HudZones.PARTY_PC) and its inside (px).
local ROW = HudZones.PARTY_PC
local MAX_ROWS = HudZones.PARTY_MAX
local R = table.freeze({
	plate = { x = 24, y = 4, h = 64 },
	medallion = { x = 32, y = 33, tile = 34 }, -- the ring is tile x 128 / 70 = 62
	level = { y = 63, h = 16, min = 28 },
	crown = 18,
	ready = { x = 56, y = 9, side = 18 },
	content = { x = 72, right = 296 }, -- the name, effects and bars run between these
	name = { y = 7, h = 18 },
	hp = { y = 28, h = 17 },
	mana = { y = 49, h = 7 },
	dead = { y = 28, h = 24 },
	chip = 20,
	chipGap = 3,
	arrow = 10,
})
local SHOWN_EFFECTS = 3

-- A phone's strip: the tiles of one stack line fill PhoneHud.PARTY_WIDTH (Logic/PhoneHud).
local STRIP = PhoneHud.PARTY_WIDTH
local LINE = PhoneHud.LINE
local GAP = PhoneHud.PARTY_GAP
local TILE_MAX = 92 -- a small party's tiles widen up to this, so a name shows whole
local function tileW(count: number): number
	local n = math.clamp(count, 1, MAX_ROWS)
	return math.min(TILE_MAX, math.floor((STRIP - (n - 1) * GAP) / n))
end

local LEADER_ART = UiArt.hud("party_leader") -- S119
local DEAD_ART = UiArt.hud("dead")

local LOW_PLATE = Theme.mix(Theme.Iron.Surface, Theme.Zone.Red, 0.28)
local REMOVABLE = Theme.Plate.Elite2 -- a harmful effect's rim: Purify takes it (Logic/PartyState.HARMFUL)
local TARGET = Theme.Accent.Base
local DIM = 0.45 -- far or on another map: how much the row's texts fade

-- What every row reads four times a second: the server time and where the local player stands and looks.
type Clock = { now: number, x: number?, z: number?, lookX: number, lookZ: number }

local function classOf(member: any): any
	return if type(member) == "table" then Classes.get(member.class) else nil
end

local function classColor(member: any): Color3
	local class = classOf(member)
	return if class then Theme.tint(class.color) else Theme.Brass.Bright
end

local function findMember(party: any, id: number): any
	if type(party) ~= "table" or type(party.members) ~= "table" then
		return nil
	end
	for _, member in party.members do
		if type(member) == "table" and member.id == id then
			return member
		end
	end
	return nil
end

-- The ready mark (P4) on a medallion's corner: ✓ / × / …, nothing outside a ready check.
local function readyMark(s: Scope, answer: Fusion.UsedAs<any>, at: UDim2, side: number): Instance
	return s:New("TextLabel")({
		Name = "Ready",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = at,
		Size = UDim2.fromOffset(side, side),
		BackgroundColor3 = s:Computed(function(use): Color3
			local a = use(answer)
			return if a == true then Theme.Iron.Success elseif a == false then Theme.Iron.Danger else Theme.Iron.Sunken
		end),
		Text = s:Computed(function(use): string
			local a = use(answer)
			return if a == true then "✓" elseif a == false then "×" else "…"
		end),
		TextColor3 = s:Computed(function(use): Color3
			local a = use(answer)
			return if a == "waiting" then Theme.Iron.Text else Theme.Iron.Surface
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Tiny,
		Visible = s:Computed(function(use): boolean
			return use(answer) ~= nil
		end),
		ZIndex = 6,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Iron.Surface,
				Thickness = Theme.Stroke.Normal,
			}),
		},
	})
end

-- The class emblem, or the skull while fallen (greyed).
local function emblem(s: Scope, member: Fusion.Computed<any>, dead: Fusion.Computed<boolean>, size: UDim2): Instance
	return ArtIcon(s, {
		Key = s:Computed(function(use): string?
			if use(dead) then
				return DEAD_ART
			end
			local class = classOf(use(member))
			return if class then UiArt.classEmblem(class.id) else nil
		end),
		Glyph = s:Computed(function(use): string
			if use(dead) then
				return "×"
			end
			local class = classOf(use(member))
			return if class then class.icon else "◆"
		end),
		GlyphColor = s:Computed(function(use): Color3
			return if use(dead) then Theme.Iron.TextMuted else classColor(use(member))
		end),
		GlyphStroke = 0.2,
		Disabled = dead,
		ImageScale = 0.86,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = size,
		Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true, TextStrokeColor3 = Theme.Iron.Surface },
	})
end

-- The leader's crown (the picture once loaded, a star otherwise).
local function crown(s: Scope, leader: Fusion.Computed<boolean>, at: UDim2, side: number): Instance
	return ArtIcon(s, {
		Name = "Crown",
		Key = LEADER_ART,
		Glyph = "★",
		GlyphColor = Theme.Brass.Bright,
		GlyphStroke = 0.2,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = at,
		Size = UDim2.fromOffset(side, side),
		Visible = leader,
		ZIndex = 6,
		Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true, TextStrokeColor3 = Theme.Iron.Surface },
	})
end

-- A red glow breathing round the life bar while `on` (an engine tween, no per-frame work).
local function lowGlow(s: Scope, on: Fusion.Computed<boolean>, position: UDim2, size: UDim2): Instance
	local glow = s:New("Frame")({
		Name = "LowGlow",
		Position = position,
		Size = size,
		BackgroundColor3 = Theme.Zone.Red,
		BackgroundTransparency = 0.55,
		BorderSizePixel = 0,
		Visible = on,
		ZIndex = 1,
		[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
	}) :: Frame
	local tween: Tween? = nil
	local function stop()
		if tween then
			tween:Cancel()
			tween = nil
		end
	end
	table.insert(s, stop)
	s:Observer(on):onBind(function()
		stop()
		glow.BackgroundTransparency = 0.55
		if peek(on) then
			local breath = TweenService:Create(glow, Theme.Anim.BarPulse, { BackgroundTransparency = 0.85 })
			breath:Play()
			tween = breath
		end
	end)
	return glow
end

-- One effect chip: the effect's picture (the glyph ▼ harmful / ▲ helpful until it loads) in a small iron cell, a violet
-- rim on a harmful one.
local function effectChip(s: Scope, fx: any, order: number): Instance
	local bad = fx.b == true
	return s:New("Frame")({
		Name = tostring(fx.k),
		LayoutOrder = order,
		Size = UDim2.fromOffset(R.chip, R.chip),
		BackgroundColor3 = Theme.Iron.Sunken,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if bad then REMOVABLE else Theme.Brass.Line,
				Thickness = if bad then Theme.Stroke.Normal else Theme.Stroke.Thin,
			}),
			ArtIcon(s, {
				Key = UiArt.effect(tostring(fx.k)),
				Glyph = if bad then "▼" else "▲",
				GlyphColor = if bad then Theme.Iron.Danger else Theme.Iron.Success,
				ImageScale = 0.9,
				Size = UDim2.fromScale(1, 1),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
			}),
		},
	})
end

-- The '+N' chip after the shown effects.
local function moreChip(s: Scope, count: number, order: number): Instance
	local label = `+{count}`
	return s:New("TextLabel")({
		Name = "More",
		LayoutOrder = order,
		Size = s:Computed(function(use): UDim2
			return UDim2.fromOffset(
				math.max(R.chip, TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 4),
				R.chip
			)
		end),
		BackgroundColor3 = Theme.Iron.Sunken,
		Text = label,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Tiny,
		TextColor3 = Theme.Iron.Text,
		[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
	})
end

-- The shared reactive pieces of one member (PC row and phone tile).
type Member = {
	id: number,
	member: Fusion.Computed<any>,
	dead: Fusion.Computed<boolean>,
	low: Fusion.Computed<boolean>,
	leader: Fusion.Computed<boolean>,
	targeted: Fusion.Computed<boolean>,
	place: Fusion.Computed<string>, -- Logic/PartyState.Place
	ready: Fusion.Computed<any>,
	dying: Fusion.Computed<boolean>, -- G1: the Soothing Hand's veil
	number: (field: string) -> Fusion.Computed<number>,
}

local PULSE_PEAK = 0.35 -- G1: transparency of the red veil at the top of a breath

-- G1 (Soothing Hand): a red veil that breathes while `on` (the tween ends with the frame's scope).
local function dyingVeil(s: Scope, on: Fusion.Computed<boolean>, position: UDim2, size: UDim2): Instance
	local veil = s:New("Frame")({
		Name = "Dying",
		Position = position,
		Size = size,
		BackgroundColor3 = Theme.Iron.Danger,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Visible = on,
		ZIndex = 4,
		[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
	})
	local breath = TweenService:Create(veil, Theme.Anim.BarPulse, { BackgroundTransparency = PULSE_PEAK })
	breath:Play()
	table.insert(s, function()
		breath:Cancel()
	end)
	return veil
end

local function memberState(
	s: Scope,
	id: number,
	party: Fusion.Value<any>,
	check: Fusion.Value<any>,
	myMap: Fusion.Value<any>,
	clock: Fusion.Value<Clock>,
	target: Fusion.UsedAs<Model?>?
): Member
	local member = s:Computed(function(use): any
		return findMember(use(party), id)
	end)
	local function number(field: string): Fusion.Computed<number>
		return s:Computed(function(use): number
			local m = use(member)
			local value = if type(m) == "table" then m[field] else nil
			return if type(value) == "number" then value else 0
		end)
	end
	local dead = s:Computed(function(use): boolean
		local m = use(member)
		return type(m) == "table" and m.dead == true
	end)
	return {
		id = id,
		member = member,
		dead = dead,
		low = s:Computed(function(use): boolean
			local m = use(member)
			return type(m) == "table" and PartyState.low(m.hp, m.maxHp, m.dead)
		end),
		leader = s:Computed(function(use): boolean
			local p = use(party)
			return type(p) == "table" and p.leader == id
		end),
		targeted = s:Computed(function(use): boolean
			if target == nil then
				return false
			end
			local model = use(target)
			local player = if model then Players:GetPlayerFromCharacter(model) else nil
			return player ~= nil and player.UserId == id
		end),
		place = s:Computed(function(use): string
			local m = use(member)
			if type(m) ~= "table" then
				return "near"
			end
			local c = use(clock)
			return PartyState.place(m, use(myMap), c.x, c.z)
		end),
		ready = s:Computed(function(use): any
			return PartyState.readyOf(use(check), id)
		end),
		dying = s:Computed(function(use): boolean
			if (SkillInfo.hooks(use)[HealerTrunk.HOOKS.relief] or 0) <= 0 then
				return false
			end
			local m = use(member)
			return type(m) == "table" and HealerTrunk.dying(m.hp, m.maxHp, m.dead == true)
		end),
		number = number,
	}
end

-- The forged plate of a row (behind the medallion's right half and the contents): the atlas plate (hudframes/plate,
-- 9-slice) once its sheet has an id, else iron drawn in code with a rivet in each corner. Reddish when low, sunken when
-- fallen, fainter when far; the rim turns amber on the target and red when low.
local function plate(s: Scope, m: Member, dim: Fusion.Computed<number>): Instance
	local id, region = UiArt.regionArt(UiArt.hudFrame("plate"))
	local art = id ~= nil and region ~= nil and region.slice ~= nil
	local fill = s:Computed(function(use): Color3
		return if use(m.dead) then Theme.Iron.Sunken elseif use(m.low) then LOW_PLATE else Theme.Iron.Surface
	end)
	local fade = s:Computed(function(use): number
		return if use(dim) > 0 then math.min(0.7, Theme.HudAlpha + 0.25) else Theme.HudAlpha
	end)
	local inside: { Instance } = {}
	if art and region and region.slice then
		local slice = region.slice
		table.insert(
			inside,
			s:New("ImageLabel")({
				Name = "Face",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Image = id,
				ImageRectOffset = Vector2.new(region.x, region.y),
				ImageRectSize = Vector2.new(region.w, region.h),
				ScaleType = Enum.ScaleType.Slice,
				SliceCenter = Rect.new(slice[1], slice[2], slice[3], slice[4]),
				SliceScale = 0.5,
				ImageColor3 = s:Computed(function(use): Color3
					return if use(m.dead)
						then Theme.mix(Theme.Plain, Theme.Shade, 0.45)
						elseif use(m.low) then Theme.mix(Theme.Plain, Theme.Zone.Red, 0.35)
						else Theme.Plain
				end),
				ImageTransparency = s:Computed(function(use): number
					return if use(dim) > 0 then 0.35 else 0
				end),
			})
		)
	else
		for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
			table.insert(
				inside,
				s:New("Frame")({
					Name = "Rivet",
					AnchorPoint = corner,
					Position = UDim2.new(
						corner.X,
						if corner.X == 0 then 4 else -4,
						corner.Y,
						if corner.Y == 0 then 4 else -4
					),
					Size = UDim2.fromOffset(4, 4),
					BackgroundColor3 = Theme.Brass.Frame,
					BorderSizePixel = 0,
					ZIndex = 2,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				})
			)
		end
		table.insert(
			inside,
			s:New("UIGradient")({
				Rotation = 90,
				Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.25)),
			})
		)
	end
	return s:New("Frame")({
		Name = "Plate",
		Position = UDim2.fromOffset(R.plate.x, R.plate.y),
		Size = UDim2.fromOffset(ROW.w - R.plate.x, R.plate.h),
		BackgroundColor3 = fill,
		BackgroundTransparency = if art then 1 else fade,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = s:Computed(function(use): Color3
					return if use(m.targeted) then TARGET elseif use(m.low) then Theme.Zone.Red else Theme.Brass.Line
				end),
				Thickness = s:Computed(function(use): number
					return if use(m.targeted) or use(m.low) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				-- the atlas plate has its own rim: the line shows only for the target or low life
				Transparency = s:Computed(function(use): number
					return if art and not use(m.targeted) and not use(m.low) then 1 else 0
				end),
			}),
			inside :: any,
		},
	})
end

-- PC (and tablet) row ----------------------------------------------------------------------------------------------

local function pcRow(
	s: Scope,
	m: Member,
	order: Fusion.Computed<number>,
	clock: Fusion.Value<Clock>,
	onSelect: (userId: number) -> (),
	options: Options
): Instance
	local hovered = s:Value(false)
	local dim = s:Computed(function(use): number
		return if use(m.place) ~= "near" then DIM else 0
	end)
	local hp, maxHp = m.number("hp"), m.number("maxHp")
	local mana, maxMana = m.number("mana"), m.number("maxMana")
	local level = m.number("level")
	local width = R.content.right - R.content.x

	-- the right of the name line: the effects, or where a far member is
	-- (a string first: the member's table changes with every hit, the chips only when the list does)
	local effectsKey = s:Computed(function(use): string
		local member = use(m.member)
		if type(member) ~= "table" or type(member.effects) ~= "table" or use(m.dead) or use(m.place) ~= "near" then
			return ""
		end
		local parts = {}
		for _, fx in member.effects do
			if type(fx) == "table" and type(fx.k) == "string" then
				table.insert(parts, if fx.b == true then `{fx.k}!` else fx.k)
			end
		end
		return table.concat(parts, ";")
	end)
	local effects = s:Computed(function(use): { any }
		local key = use(effectsKey)
		local list = {}
		if key == "" then
			return list
		end
		for _, part in string.split(key, ";") do
			local bad = string.sub(part, -1) == "!"
			table.insert(list, { k = if bad then string.sub(part, 1, -2) else part, b = bad })
		end
		return list
	end)
	local whereText = s:Computed(function(use): string
		local member = use(m.member)
		local place = use(m.place)
		if type(member) ~= "table" or use(m.dead) or place == "near" then
			return ""
		end
		if place == "map" then
			local map = Maps.get(member.map or "")
			return if map then Text.get(use, map.nameKey) else Text.get(use, "party.row.away")
		end
		local c = use(clock)
		return Text.get(use, "party.row.studs", { n = PartyState.distance(member, c.x or 0, c.z or 0) })
	end)
	local arrowAngle = s:Computed(function(use): number
		local member = use(m.member)
		local c = use(clock)
		if type(member) ~= "table" or c.x == nil or c.z == nil then
			return 0
		end
		return PartyState.bearing((member.x or 0) - c.x, (member.z or 0) - c.z, c.lookX, c.lookZ)
	end)
	local showArrow = s:Computed(function(use): boolean
		return use(m.place) == "far" and not use(m.dead)
	end)
	local whereWidth = s:Computed(function(use): number
		local text = use(whereText)
		if text == "" then
			return 0
		end
		local w = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 6
		return math.min(width - 40, w + (if use(showArrow) then R.arrow + 3 else 0))
	end)
	local fxWidth = s:Computed(function(use): number
		local n = #use(effects)
		if n == 0 then
			return 0
		end
		local shown = math.min(n, SHOWN_EFFECTS)
		local w = shown * R.chip + (shown - 1) * R.chipGap
		if n > SHOWN_EFFECTS then
			local label = `+{n - SHOWN_EFFECTS}`
			w += R.chipGap + math.max(
				R.chip,
				TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 4
			)
		end
		return w
	end)
	local nameText = s:Computed(function(use): string
		local member = use(m.member)
		return if type(member) == "table" and type(member.name) == "string" then member.name else ""
	end)
	-- the name's room: what the effects or the place leave, 6 px apart
	local nameRoom = s:Computed(function(use): number
		local right = math.max(use(fxWidth), use(whereWidth))
		return width - (if right > 0 then right + 6 else 0)
	end)
	local nameSize = s:Computed(function(use): number
		return TextMeasure.fitSize(
			use,
			use(nameText),
			Theme.Fonts.BodyBold,
			Theme.TextSize.Small,
			Theme.TextSize.Tiny,
			use(nameRoom)
		)
	end)

	local chips = s:Computed(function(use, inner: Scope): { Instance }
		local list = use(effects)
		local out: { Instance } = {}
		for i, fx in list do
			if i > SHOWN_EFFECTS then
				break
			end
			table.insert(out, effectChip(inner, fx, i))
		end
		if #list > SHOWN_EFFECTS then
			table.insert(out, moreChip(inner, #list - SHOWN_EFFECTS, SHOWN_EFFECTS + 1))
		end
		return out
	end)
	local chipRow = s:New("Frame")({
		Name = "Effects",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromOffset(R.content.right, R.name.y - 1),
		Size = s:Computed(function(use): UDim2
			return UDim2.fromOffset(use(fxWidth), R.chip)
		end),
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, R.chipGap),
			}),
			chips :: any,
		},
	}) :: Frame
	-- the effects' names, one per line (the chips are small)
	Tooltip.attach(
		s,
		chipRow,
		s:Computed(function(use): string
			local lines = {}
			for _, fx in use(effects) do
				table.insert(lines, Text.get(use, `effect.{fx.k}`))
			end
			return table.concat(lines, "\n")
		end)
	)

	local deadText = s:Computed(function(use): string
		local member = use(m.member)
		local left = if type(member) == "table" then PartyState.respawnLeft(member.respawnAt, use(clock).now) else nil
		return if left
			then Text.get(use, "party.row.deadIn", { time = PartyState.clock(left) })
			else Text.get(use, "party.row.dead")
	end)

	local alive = s:Computed(function(use): boolean
		return not use(m.dead)
	end)

	return s:New("TextButton")({
		Name = `Member{m.id}`,
		LayoutOrder = order,
		Size = UDim2.fromOffset(ROW.w, ROW.h),
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Text = "",
		[OnEvent("Activated")] = function()
			onSelect(m.id)
		end,
		[OnEvent("MouseButton2Click")] = function(x: number, y: number)
			local open = options.OpenMenu
			if open then
				open(m.id, Vector2.new(x, y))
			end
		end,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[Children] = {
			-- the iron plate behind the medallion's right half and the contents
			plate(s, m, dim),
			-- the target's arrow on the right edge
			s:New("TextLabel")({
				Name = "TargetArrow",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, 0, 0, R.plate.y + R.plate.h / 2),
				Size = UDim2.fromOffset(R.arrow, 20),
				BackgroundTransparency = 1,
				Text = "◀",
				TextColor3 = TARGET,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				Visible = m.targeted,
				ZIndex = 5,
			}),
			-- the medallion: the class emblem in the iron ring (reddened when low)
			s:New("Frame")({
				Name = "Medallion",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 4,
				[Children] = {
					PortraitFrame(s, {
						Name = "Emblem",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromOffset(R.medallion.x, R.medallion.y),
						Size = R.medallion.tile,
						FrameId = nil :: string?, -- other players' frame cosmetics are not in the party state
						Ring = true,
						Warn = m.low,
						ClassColor = s:Computed(function(use): Color3
							return if use(m.dead) then Theme.Iron.TextMuted else classColor(use(m.member))
						end),
						-- round 3: on a ground of the class's own colour (the Hunter's dark green drowned in the iron)
						Content = s:New("Frame")({
							Name = "Ground",
							Size = UDim2.fromScale(1, 1),
							BackgroundColor3 = s:Computed(function(use): Color3
								local color = if use(m.dead) then Theme.Iron.TextMuted else classColor(use(m.member))
								return Theme.mix(Theme.Iron.Sunken, color, 0.75)
							end),
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Round }) :: any,
								emblem(s, m.member, m.dead, UDim2.fromScale(1, 1)),
							},
						}),
					}),
					crown(s, m.leader, UDim2.fromOffset(R.medallion.x, -3), R.crown),
					readyMark(s, m.ready, UDim2.fromOffset(R.ready.x, R.ready.y), R.ready.side),
					-- the level plate under the medallion
					s:New("TextLabel")({
						Name = "Level",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromOffset(R.medallion.x, R.level.y),
						Size = s:Computed(function(use): UDim2
							local text = tostring(use(level))
							local w = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
							return UDim2.fromOffset(math.max(R.level.min, w + 8), R.level.h)
						end),
						BackgroundColor3 = Theme.Iron.Sunken,
						Text = s:Computed(function(use): string
							return tostring(use(level))
						end),
						TextColor3 = Theme.Iron.Text,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						ZIndex = 5,
						[Children] = {
							s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
							s:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = Theme.Brass.Frame,
								Thickness = Theme.Stroke.Thin,
							}),
						},
					}),
				},
			}),
			-- the name (shrinks a little before it ends in "…")
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(R.content.x, R.name.y),
				Size = s:Computed(function(use): UDim2
					return UDim2.fromOffset(math.max(0, use(nameRoom)), R.name.h)
				end),
				BackgroundTransparency = 1,
				Text = nameText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = nameSize,
				TextColor3 = s:Computed(function(use): Color3
					return if use(m.dead) then Theme.Iron.TextMuted else Theme.Iron.Text
				end),
				TextTransparency = dim,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 3,
			}),
			chipRow,
			-- far: an arrow towards the member and the studs; another map: its name
			s:New("Frame")({
				Name = "Where",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromOffset(R.content.right, R.name.y),
				Size = s:Computed(function(use): UDim2
					return UDim2.fromOffset(use(whereWidth), R.name.h)
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = 0.25,
				Visible = s:Computed(function(use): boolean
					return use(whereWidth) > 0
				end),
				ZIndex = 3,
				[Children] = {
					s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					s:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 3),
					}),
					s:New("TextLabel")({
						Name = "Arrow",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(R.arrow, R.name.h),
						BackgroundTransparency = 1,
						Text = "↑",
						Rotation = arrowAngle,
						TextColor3 = Theme.Brass.Bright,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						Visible = showArrow,
					}),
					s:New("TextLabel")({
						Name = "Label",
						LayoutOrder = 2,
						Size = s:Computed(function(use): UDim2
							return UDim2.new(1, -(if use(showArrow) then R.arrow + 3 else 0), 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = whereText,
						TextColor3 = Theme.Iron.Text,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			}),
			-- life: a red glow when low, the bar with the shield and the heal on the way, the percent (numbers on hover)
			lowGlow(s, m.low, UDim2.fromOffset(R.content.x - 3, R.hp.y - 3), UDim2.fromOffset(width + 6, R.hp.h + 6)),
			s:New("Frame")({
				Name = "Bars",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = alive,
				ZIndex = 2,
				[Children] = {
					Bar(s, {
						Name = "Hp",
						Position = UDim2.fromOffset(R.content.x, R.hp.y),
						Size = UDim2.fromOffset(width, R.hp.h),
						Value = hp,
						Max = maxHp,
						Color = Theme.Resource.Hp,
						Shield = m.number("shield"),
						Heal = m.number("incomingHeal"),
						Pill = true,
						ShowNumbers = false,
						Label = s:Computed(function(use): string
							if use(hovered) then
								return `{Format.number(use(hp))} / {Format.number(use(maxHp))}`
							end
							return `{PartyState.percent(use(hp), use(maxHp))}%`
						end),
					}),
					Bar(s, {
						Name = "Mana",
						Position = UDim2.fromOffset(R.content.x, R.mana.y),
						Size = s:Computed(function(use): UDim2
							return UDim2.fromOffset(if use(maxMana) > 0 then width else 0, R.mana.h)
						end),
						Value = mana,
						Max = maxMana,
						Color = Theme.Resource.Mana,
						ShowNumbers = false,
					}),
				},
			}),
			dyingVeil(s, m.dying, UDim2.fromOffset(R.content.x, R.hp.y), UDim2.fromOffset(width, R.hp.h)),
			-- fallen: the plaque instead of the bars
			s:New("TextLabel")({
				Name = "Fallen",
				Position = UDim2.fromOffset(R.content.x, R.dead.y),
				Size = UDim2.fromOffset(width, R.dead.h),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = 0.15,
				Text = deadText,
				TextColor3 = Theme.Iron.Danger,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				Visible = m.dead,
				ZIndex = 3,
				[Children] = {
					s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Iron.Border,
						Thickness = Theme.Stroke.Thin,
					}),
				},
			}),
		},
	})
end

-- Phone tile ------------------------------------------------------------------------------------------------------

local function phoneTile(
	s: Scope,
	m: Member,
	order: Fusion.Computed<number>,
	onSelect: (userId: number) -> (),
	count: Fusion.Computed<number>
): Instance
	local dim = s:Computed(function(use): number
		return if use(m.place) ~= "near" then DIM else 0
	end)
	local memberName = s:Computed(function(use): string
		local member = use(m.member)
		return if type(member) == "table" then tostring(member.name or "") else ""
	end)
	local alive = s:Computed(function(use): boolean
		return not use(m.dead)
	end)
	local mana, maxMana = m.number("mana"), m.number("maxMana")
	return s:New("TextButton")({
		Name = `Member{m.id}`,
		LayoutOrder = order,
		Size = s:Computed(function(use): UDim2
			return UDim2.fromOffset(tileW(use(count)), LINE)
		end),
		BackgroundColor3 = s:Computed(function(use): Color3
			return if use(m.dead) then Theme.Iron.Sunken else Theme.Iron.Surface
		end),
		BackgroundTransparency = s:Computed(function(use): number
			return if use(dim) > 0 then math.min(0.7, Theme.HudAlpha + 0.25) else Theme.HudAlpha
		end),
		AutoButtonColor = true,
		Text = "",
		[OnEvent("Activated")] = function()
			onSelect(m.id)
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = s:Computed(function(use): Color3
					return if use(m.targeted) then TARGET elseif use(m.low) then Theme.Zone.Red else Theme.Brass.Line -- the crown names the leader, the emblem the class
				end),
				Thickness = s:Computed(function(use): number
					return if use(m.targeted) or use(m.low) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
			}),
			-- the class emblem (bright, outlined), the skull while fallen
			s:New("Frame")({
				Name = "Emblem",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 1),
				Size = UDim2.fromOffset(16, 16),
				BackgroundTransparency = 1,
				[Children] = emblem(s, m.member, m.dead, UDim2.fromScale(1, 1)),
			}),
			-- UI review 2: who it is (cut to the tile)
			s:New("TextLabel")({
				Name = "MemberName",
				Position = UDim2.fromOffset(3, 17),
				Size = UDim2.new(1, -6, 0, 14),
				BackgroundTransparency = 1,
				Text = memberName,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Text,
				TextTransparency = dim,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.5,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			crown(s, m.leader, UDim2.fromOffset(9, -4), 14),
			readyMark(s, m.ready, UDim2.new(1, -7, 0, 7), 15),
			Bar(s, {
				Name = "Hp",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 32),
				Size = UDim2.new(1, -6, 0, 14),
				Value = m.number("hp"),
				Max = m.number("maxHp"),
				Color = Theme.Resource.Hp,
				Shield = m.number("shield"),
				Heal = m.number("incomingHeal"),
				ShowNumbers = false,
			}),
			Bar(s, {
				Name = "Mana",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 47),
				Size = s:Computed(function(use): UDim2
					return UDim2.new(1, -6, 0, if use(maxMana) > 0 and use(alive) then 3 else 0)
				end),
				Value = mana,
				Max = maxMana,
				Color = Theme.Resource.Mana,
				ShowNumbers = false,
			}),
			dyingVeil(s, m.dying, UDim2.new(), UDim2.fromScale(1, 1)),
		},
	})
end

local function PartyFrames(scope: Scope, onSelect: (userId: number) -> (), options: Options?): Instance
	local opts: Options = options or {}
	local party = State.Value({ "party" })
	local check = State.Value({ "readyCheck" })
	local myMap = State.Value({ "character", "location", "map" })
	local me = Players.LocalPlayer

	-- the clock every row reads (4x a second while in a party: countdowns, distances, the arrows)
	local clock = scope:Value({ now = Workspace:GetServerTimeNow(), lookX = 0, lookZ = -1 } :: Clock)
	local running = true
	table.insert(scope, function()
		running = false
	end)
	task.spawn(function()
		while running do
			if type(peek(party)) == "table" then
				local root = me.Character and me.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
				local camera = Workspace.CurrentCamera
				local look = if camera then camera.CFrame.LookVector else Vector3.new(0, 0, -1)
				local flat = Vector2.new(look.X, look.Z)
				if flat.Magnitude < 1e-3 then
					flat = Vector2.new(0, -1)
				end
				clock:set({
					now = Workspace:GetServerTimeNow(),
					x = if root then root.Position.X else nil,
					z = if root then root.Position.Z else nil,
					lookX = flat.X,
					lookZ = flat.Y,
				})
			end
			task.wait(0.25)
		end
	end)

	-- the other members' ids in the party's order (one row each, kept while the member stays)
	local ids = scope:Computed(function(use): { number }
		local out = {}
		for i, member in PartyState.others(use(party), me.UserId) do
			if i > MAX_ROWS then
				break
			end
			table.insert(out, member.id)
		end
		return out
	end)
	local function orderOf(s: Scope, id: number): Fusion.Computed<number>
		return s:Computed(function(use): number
			return table.find(use(ids), id) or MAX_ROWS + 1
		end)
	end
	local pcIds = scope:Computed(function(use): { number }
		return if use(PhoneLayout.Compact) then {} else use(ids)
	end)
	local phoneIds = scope:Computed(function(use): { number }
		return if use(PhoneLayout.Compact) then use(ids) else {}
	end)
	local tileCount = scope:Computed(function(use): number
		return #use(phoneIds)
	end)
	local rows = scope:ForValues(pcIds, function(_use, s: Scope, id: number): Instance
		local m = memberState(s, id, party, check, myMap, clock, opts.Target)
		return pcRow(s, m, orderOf(s, id), clock, onSelect, opts)
	end)
	local tiles = scope:ForValues(phoneIds, function(_use, s: Scope, id: number): Instance
		local m = memberState(s, id, party, check, myMap, clock, opts.Target)
		return phoneTile(s, m, orderOf(s, id), onSelect, tileCount)
	end)

	-- package A: a phone's strip is the first line of the stack
	local others = PhoneLayout.Others
	local slot = HudSlots.join(
		scope,
		"party",
		scope:Computed(function(use): HudSlots.Box
			return { shown = use(PhoneLayout.Compact) and use(others) > 0, w = STRIP, h = LINE, line = LINE }
		end)
	)
	local stripAt = HudSlots.position(scope, slot)
	-- a tablet: the PC row at its column's step (HudStack.PARTY_ROW)
	local tablet = scope:Computed(function(use): boolean
		return use(Device.Touch) == true and not use(PhoneLayout.Compact)
	end)
	local rowsHeight = MAX_ROWS * ROW.row - (ROW.row - ROW.h)
	local root = scope:New("Frame")({
		Name = "PartyFrames",
		Position = PhoneLayout.Pick(
			scope,
			stripAt,
			-- under the HUD's top (HUD R02 uklad: HudZones.PARTY_PC rows from HudStack.PARTY_TOP)
			UDim2.fromOffset(HudStack.MARGIN, HudStack.PARTY_TOP)
		),
		Size = PhoneLayout.Pick(scope, UDim2.fromOffset(STRIP, LINE), UDim2.fromOffset(ROW.w, rowsHeight)),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Tiles",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = PhoneLayout.Compact,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						FillDirection = Enum.FillDirection.Horizontal,
						Padding = UDim.new(0, GAP),
					}),
					tiles :: any,
				},
			}),
			scope:New("Frame")({
				Name = "Rows",
				Size = UDim2.fromOffset(ROW.w, rowsHeight),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(PhoneLayout.Compact)
				end),
				[Children] = {
					scope:New("UIScale")({
						Scale = scope:Computed(function(use): number
							return if use(tablet) then HudStack.PARTY_ROW / ROW.row else 1
						end),
					}),
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						FillDirection = Enum.FillDirection.Vertical,
						Padding = UDim.new(0, ROW.row - ROW.h),
					}),
					rows :: any,
				},
			}),
		},
	}) :: Frame
	HudCover.bind(
		scope,
		root,
		scope:Computed(function(use): boolean
			return not use(PhoneLayout.Compact) or use(slot) ~= nil
		end)
	)
	-- HUD R02 dostosowanie: the player may move, scale or hide the party (Logic/HudLayout "party")
	HudSlots.bind(scope, "party", root)
	return root
end

return PartyFrames
