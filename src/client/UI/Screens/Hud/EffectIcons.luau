--!strict
-- Row of buff / debuff icons with seconds left, read from a model's "Effects" attribute
-- ("kind:expiresAt[:value];..." in server time, written by StatusEffectService, decoded by Logic/EffectStack).
-- The server sends one entry per kind (latest end, strongest value), so one icon per kind. Used under the
-- portrait and in the target frame.
-- S76: stacks above 1 (poison, bleed, armour break) show as a small number in the icon's bottom-right corner.
-- S72: the "Fury" / "FuryMax" attributes (Fury of the Berserker) add a counter "7/10" first in the row, gold when full.
-- S119: the owner's picture of the effect (Logic/UiArt.effect) once its atlas is loaded, the glyph otherwise.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): with `Max` (the effects row under the portrait:
-- Logic/HudZones.EFFECTS_CAP, fewer on a phone) the row shows that many icons, then a '+N' chip whose tooltip lists the
-- rest one per line (the row ran past its frame into the party rows).
-- Final UI review 2026-11-10: `Caption = false` drops the seconds under the icons (a phone's target frame while the
-- dungeon's boss strip shows, Logic/PhoneHud.TARGET_ICONS); a hidden row (`Visible`) reads nothing.
-- walka-C (owner 2026-12-15, audit walka-statusy P1-P4): Logic/EffectOrder orders the icons (control, protection,
-- damage over time, other bad, good, counters) and puts the bad ones (red frame, 2 px) in a row over the good ones
-- (`Caption = false`: one row); under `Max` the most important win the places and a control effect is never behind
-- '+N'. Good kinds many skills give come one icon per skill (EffectStack.decodeSplit) with that skill's picture and
-- "Wzmocnienie: Okrzyk bojowy"; a good effect blinks its frame in its last 3 s. The tooltip: name, one sentence of
-- what it does (effect.<kind>.short); the details key (Alt / a long press) adds the strength, time, stacks, who put it
-- on and what it combines with. Counters with a threshold say "2/4" (chill) and "3/3" in gold (burn: Combustion
-- stuns). `Mine` (the target frame): effects the local player put on (the monster's "EffectBy") full, the others'
-- dimmed.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Players = game:GetService("Players")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local EffectOrder = require(ReplicatedStorage.Shared.Logic.EffectOrder)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Fusion.UsedAs<Model?>,
	Position: Fusion.UsedAs<UDim2>?,
	AnchorPoint: Vector2?,
	Size: number?,
	Max: Fusion.UsedAs<number>?, -- at most this many icons, then '+N' (nil: all, in the frame of 8)
	Caption: boolean?, -- false: no seconds under the icons (the row is as tall as an icon)
	Visible: Fusion.UsedAs<boolean>?,
	Mine: boolean?, -- walka-C: the target frame: others' effects dimmed
}

-- lasting (S65): no seconds counter (markers that live until something breaks them).
type Glyph = { glyph: string, good: boolean, lasting: boolean? }
local UNKNOWN: Glyph = { glyph = "?", good = true }
local GLYPHS: { [string]: Glyph } = {
	stun = { glyph = "💫", good = false },
	root = { glyph = "⛓", good = false },
	slow = { glyph = "🐌", good = false },
	freeze = { glyph = "❄", good = false },
	bleed = { glyph = "✂", good = false }, -- walka-C: a cut, no drop of blood
	poison = { glyph = "☠", good = false },
	burn = { glyph = "🔥", good = false },
	armorBreak = { glyph = "🛡", good = false },
	vulnerability = { glyph = "🎯", good = false },
	taunt = { glyph = "❗", good = false },
	invuln = { glyph = "✨", good = true },
	damageReduction = { glyph = "🛡", good = true },
	shield = { glyph = "◉", good = true },
	statBuff = { glyph = "▲", good = true },
	hot = { glyph = "☘", good = true },
	camouflage = { glyph = "🌫", good = true },
	nextShot = { glyph = "↗", good = true },
	guaranteedCrit = { glyph = "❖", good = true },
	manaShield = { glyph = "🔵", good = true },
	respawnShield = { glyph = "◇", good = true },
	intercept = { glyph = "⇄", good = true }, -- S61: a guard takes part of the blows
	misfortune = { glyph = "×", good = false }, -- S61: misses regular attacks
	attackSlow = { glyph = "⌛", good = false }, -- S63: slower attacks
	weaken = { glyph = "↓", good = false }, -- S63: deals less damage
	guardianAngel = { glyph = "☆", good = true }, -- S70: a lethal monster blow leaves 1 HP
	emberShield = { glyph = "🔥", good = true }, -- S140: melee attackers catch fire
	iceBarrier = { glyph = "🧊", good = true }, -- S141: melee attackers are slowed
	stormArmor = { glyph = "⚡", good = true }, -- S142: melee attackers are struck back
	chill = { glyph = "❄", good = false }, -- S141: the caster's chill counter (count in the corner)
	deepChill = { glyph = "✽", good = false }, -- S141: takes more damage from the source (bosses' freeze)
	nextBasic = { glyph = "⇒", good = true }, -- S65: Full Draw, the next basic attack hits harder
	runeSeal = { glyph = "◈", good = true, lasting = true }, -- S65: glowing Runic Seal
	frostbite = { glyph = "🌨", good = false }, -- S65: takes more damage from the source's ice
	fury = { glyph = "💢", good = true }, -- S72: Fury stacks (counter, not seconds)
	carnage = { glyph = "💀", good = true }, -- S72: Carnage, Fury holds and grows faster
	sighted = { glyph = "◎", good = false }, -- S77: Draw a Bead, the source's hits on the bearer crit more
	arcaneCharge = { glyph = "🔮", good = true }, -- S80: Arcane Charges (count in the corner)
	empowered = { glyph = "★", good = true }, -- S80: Empowering Invocation (uses left in the corner)
}
-- S80 (ROZWOJ 12.5): counters, so the corner shows the count from a single stack
local ALWAYS_COUNT: { [string]: boolean } = { arcaneCharge = true, empowered = true, chill = true } -- S141: chill
-- walka-C: what each kind combines with (the details' last line)
local COMBO: { [string]: string } = {
	freeze = "effect.freeze.combo",
	burn = "effect.burn.combo",
	chill = "effect.chill.combo",
}
local BLINK = 3 -- a good effect's last seconds blink its frame
local DIM = 0.45 -- others' effects on the target

-- S72: count / max / full only for the Fury counter; walka-C: `skill` (one icon per skill), `mine`.
type Entry = {
	kind: string,
	left: number,
	value: number?,
	stacks: number?, -- S76
	skill: string?,
	mine: boolean,
	count: number?,
	max: number?,
	full: boolean?,
}

local function read(model: Model?, mineOnly: boolean): { Entry }
	if not model then
		return {}
	end
	local owners = if mineOnly then EffectStack.decodeOwners(model:GetAttribute("EffectBy")) else nil
	local me = Players.LocalPlayer.UserId
	local list: { Entry } = {}
	for _, shown in EffectStack.decodeSplit(model:GetAttribute("Effects"), Workspace:GetServerTimeNow()) do
		local stacks = if ALWAYS_COUNT[shown.kind] then shown.stacks or 1 else shown.stacks
		local by = if owners then owners[shown.kind] else nil
		table.insert(list, {
			kind = shown.kind,
			left = shown.left,
			value = shown.value,
			stacks = stacks,
			skill = shown.skill,
			mine = by == nil or by[me] == true,
		})
	end
	local stacks = model:GetAttribute("Fury")
	local max = model:GetAttribute("FuryMax")
	if type(stacks) == "number" and stacks > 0 then
		local cap = if type(max) == "number" then max else nil
		table.insert(list, {
			kind = "fury",
			left = 0,
			mine = true,
			count = stacks,
			max = cap,
			full = cap ~= nil and stacks >= cap,
		})
	end
	return list
end

-- The name of an entry: the kind's, with the skill's for a per-skill icon ("Wzmocnienie: Okrzyk bojowy").
local function nameOf(use: Fusion.Use, entry: Entry): string
	local name = Text.get(use, `effect.{entry.kind}`)
	local skill = if entry.skill then SkillData.get(entry.skill) else nil
	if skill then
		return Text.get(use, "effect.fromSkill", { name = name, skill = Text.get(use, skill.nameKey) })
	end
	return name
end

local function seconds(use: Fusion.Use, left: number): string
	if left >= 10 then
		return tostring(math.floor(left))
	end
	return (string.gsub(string.format("%.1f", left), "%.", Text.get(use, "format.decimal")))
end

-- Tooltip: the name and one sentence; details: strength, time, stacks, who put it on, the combination.
local function tipOf(use: Fusion.Use, entry: Entry): string
	local title = nameOf(use, entry)
	local stacks = entry.stacks
	if stacks and stacks > 1 then
		title ..= ` ×{stacks}`
	end
	local short = `effect.{entry.kind}.short`
	if Locale.has(short) then
		return `{title}\n{Text.get(use, short)}`
	end
	return title
end

local function detailsOf(use: Fusion.Use, entry: Entry, owned: boolean): string
	local lines = {}
	if entry.value then
		table.insert(lines, Text.get(use, "effect.detail.value", { value = entry.value }))
	end
	if entry.left > 0 and not entry.count then
		table.insert(lines, Text.get(use, "effect.detail.left", { s = seconds(use, entry.left) }))
	end
	if entry.stacks and entry.stacks > 1 then
		table.insert(lines, Text.get(use, "effect.detail.stacks", { n = entry.stacks }))
	end
	if owned then
		table.insert(lines, Text.get(use, if entry.mine then "effect.detail.mine" else "effect.detail.others"))
	end
	local combo = COMBO[entry.kind]
	if combo then
		table.insert(lines, Text.get(use, combo))
	end
	return table.concat(lines, "\n")
end

local function EffectIcons(scope: Scope, props: Props): Instance
	local size = props.Size or 30
	local caption = props.Caption ~= false
	local rows = caption -- a captionless strip keeps one row
	local mineOnly = props.Mine == true
	local below = if caption then 14 else 0 -- the seconds' line
	local all = scope:Value({} :: { Entry })
	local maxProp = props.Max
	-- the rows and the entries behind '+N' (Logic/EffectOrder)
	local layout = scope:Computed(function(use): EffectOrder.Layout
		local cap = if maxProp then use(maxProp) else nil
		return EffectOrder.layout(use(all), cap)
	end)
	local badRow = scope:Computed(function(use): { Entry }
		local l = use(layout)
		if rows then
			return l.bad
		end
		return table.move(l.good, 1, #l.good, #l.bad + 1, table.clone(l.bad))
	end)
	local goodRow = scope:Computed(function(use): { Entry }
		return if rows then use(layout).good else {}
	end)
	local rest = scope:Computed(function(use): { Entry }
		return use(layout).rest
	end)
	local more = scope:New("TextLabel")({
		Name = "More",
		LayoutOrder = 1000,
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = Theme.HudAlpha,
		Text = scope:Computed(function(use): string
			return `+{#use(rest)}`
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Text,
		Visible = scope:Computed(function(use): boolean
			return #use(rest) > 0
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
		},
	})
	Tooltip.attach(
		scope,
		more :: GuiObject,
		scope:Computed(function(use): string
			local lines = {}
			for _, entry in use(rest) do
				table.insert(lines, nameOf(use, entry))
			end
			return table.concat(lines, "\n")
		end)
	)
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator < 0.25 then
				return
			end
			accumulator = 0
			if props.Visible ~= nil and not Fusion.peek(props.Visible) then
				if #Fusion.peek(all) > 0 then
					all:set({})
				end
				return
			end
			all:set(read(Fusion.peek(props.Model), mineOnly))
		end)
	)

	local function icon(s: Scope, entry: Entry, order: number): Instance
		local info = GLYPHS[entry.kind] or UNKNOWN
		local good = not EffectOrder.bad(entry.kind)
		local count = entry.count
		local corner, thresholdFull = EffectOrder.counter(entry.kind, entry.stacks, ALWAYS_COUNT[entry.kind])
		local full = entry.full == true or thresholdFull
		local dim = if entry.mine then 0 else DIM
		-- the last seconds of a good effect: the frame blinks with the 0.25 s refresh
		local blink = good and entry.left > 0 and entry.left < BLINK and math.floor(entry.left * 4) % 2 == 0
		local caption = if count then (if entry.max then `{count}/{entry.max}` else tostring(count)) else nil
		-- S119: the effect's picture inside the good / bad frame once loaded (glyph otherwise); walka-C: a per-skill
		-- icon shows the skill's picture
		local artKey = if entry.skill then UiArt.skill(entry.skill) else UiArt.effect(entry.kind)
		local artShown = ArtIcon.Shown(s, artKey)
		local frameColor = if full
			then Theme.Brass.Bright
			elseif good then Theme.Iron.Success
			else Theme.Iron.Danger
		local view = s:New("Frame")({
			Name = entry.kind,
			LayoutOrder = order,
			Size = UDim2.fromOffset(size, size + below),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("TextLabel")({
					Size = UDim2.fromOffset(size, size),
					BackgroundColor3 = Theme.Iron.Surface,
					BackgroundTransparency = Theme.HudAlpha,
					Text = s:Computed(function(use): string
						return if use(artShown) then "" else info.glyph
					end),
					TextScaled = true,
					TextTransparency = dim,
					FontFace = Theme.Fonts.BodyBold,
					TextColor3 = if good then Theme.Iron.Success else Theme.Iron.Danger,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						ArtIcon.Image(s, { Key = artKey, Corner = Theme.Corner.Small, Transparency = dim }),
						s:New("UIStroke")({
							Color = frameColor,
							-- walka-C: bad effects (and a full counter) wear a 2 px frame
							Thickness = if full or not good then 2 else 1,
							Transparency = if blink then 0.85 else dim,
						}),
						-- S76: stacks in the corner; walka-C: "2/4" with a threshold, gold when full
						if corner
							then s:New("TextLabel")({
								AnchorPoint = Vector2.new(1, 1),
								Position = UDim2.fromScale(1, 1),
								Size = UDim2.fromOffset(if string.find(corner, "/") then 24 else 14, 12),
								BackgroundTransparency = 1,
								Text = corner,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Caption,
								TextXAlignment = Enum.TextXAlignment.Right,
								TextColor3 = if thresholdFull then Theme.Brass.Bright else Theme.Iron.Text,
								TextStrokeTransparency = 0.3,
								ZIndex = 2,
							}) :: any
							else nil,
					} :: any,
				}),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(0, size),
					Size = UDim2.fromOffset(size, below),
					BackgroundTransparency = 1,
					Visible = caption ~= nil or (not info.lasting and entry.left > 0),
					Text = s:Computed(function(use): string
						if caption then
							return caption
						end
						return if info.lasting then "" else seconds(use, entry.left)
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = if full then Theme.Brass.Bright else Theme.Iron.Text,
					TextTransparency = dim,
					TextStrokeTransparency = 0.3,
				}),
			},
		})
		Tooltip.attach(
			s,
			view :: GuiObject,
			s:Computed(function(use): string
				return tipOf(use, entry)
			end),
			s:Computed(function(use): string
				return detailsOf(use, entry, mineOnly)
			end)
		)
		return view
	end

	local function row(name: string, order: number, list: Fusion.Computed<{ Entry }>, chip: Instance?): Instance
		return scope:New("Frame")({
			Name = name,
			LayoutOrder = order,
			Size = UDim2.new(),
			AutomaticSize = Enum.AutomaticSize.XY,
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return #use(list) > 0 or (chip ~= nil and #use(rest) > 0)
			end),
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 4),
				}),
				scope:ForPairs(list, function(_, s: Scope, i: number, entry: Entry): (number, Instance)
					return i, icon(s, entry, i)
				end) :: any,
				chip :: any,
			},
		})
	end

	-- the chip ends the good row (the only row of a captionless strip)
	local children: { Instance } = if rows
		then { row("Bad", 1, badRow, nil), row("Good", 2, goodRow, more) }
		else { row("Bad", 1, badRow, more) }

	return scope:New("Frame")({
		Name = "EffectIcons",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = UDim2.new(),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundTransparency = 1,
		Visible = props.Visible,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Vertical,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 2),
			}),
			children :: any,
		},
	})
end

return EffectIcons
