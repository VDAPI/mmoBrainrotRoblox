--!strict
-- Skill tooltip text (S28, DESIGN §14): name and rank, the area's shape with its size, cost / cooldown / range at the
-- current rank, the description, the next rank's numbers with the level it comes at, the breakpoints of ranks 5 and
-- 10 (reached ones marked, each with its character level; the option that works). Plain text for
-- Components/Tooltip (HUD R02 dymki: the bar tooltip's name and cost lines as rich text, SkillInfo.tooltip); the skill
-- window draws the same pieces itself.
-- S57: `rank` comes from Logic/Paths.skillRank (0 = not available yet); numbers and descriptions through
-- Paths.effectiveFor / Paths.skillMods with the chosen breakpoints (path.bp) and the modify nodes.
-- S54: cost and descriptions at the character level (Skills.cost, heal curve); damage skills show the weapon speed
-- factor (Skills.speedFactor) when it is not x1.
-- S59: breakpoints with the player's choice: the line shows the option that works (chosen, else A);
-- breakpointCards gives the skills window both options of ranks 5 and 10 with their state.
-- S69: healLine shows the heal / shield of the skill on the player (Skills.healAmount: it depends on the target's HP).
-- S73: a buff with party copies (Skills.hasAllyPass) shows "◉ Allies within N studs, you included".
-- S76: the aim time in the cost line, a ring of snares (trap with ringRadius), a debuff with a radius; costs and
-- descriptions take the character's hooks (trapCost).
-- S80: the cost counts our Arcane Charges (Skills.cost); a beam shows its mana per tick (Skills.drain, % of max mana).
-- S139 (DESIGN-18 §12): `short` = the one sentence `skill.<id>.short` with the numbers of the rank; the bar tooltip
-- shows it above the numbers (shape, cost, heal) instead of the full description (that one only in the skills
-- window's details). Descriptions also count the equipped item effects (Logic/ItemEffects.mods, as effectiveFor).
-- 2026-10-21 (owner: descriptions too long): the bar tooltip is short (name and rank, the one sentence, cost · cooldown ·
-- range, the element it needs); the area, aiming, kind of blow, weapon speed factor, heal on you, the reached
-- breakpoints and the full description are its details (Tooltip details: the details key held, or a long press).
-- The split is Logic/TipText.SKILL_COMPACT.
-- Owner 2026-11-10 via the UI plan ("koszt · odnowienie"; review 2026-11-10: the folded line with the range ran past
-- the 326-px details panel for every skill with a range): costSummary is the folded "Koszt i odnowienie" section's
-- line, the cost and the cooldown after the reductions only, "25 many · 6.4 s"; the open section keeps costLine.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Crossbow = require(ReplicatedStorage.Shared.Logic.Crossbow)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemEffects = require(ReplicatedStorage.Shared.Logic.ItemEffects)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local State = require(script.Parent.State)
local Text = require(script.Parent.Text)
local TipText = require(ReplicatedStorage.Shared.Logic.TipText)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local SkillInfo = {}

local characterLevel = State.Value({ "character", "level" })
local characterClass = State.Value({ "character", "class" })
local characterPath = State.Value({ "character", "path" })
local equipment = State.Value({ "character", "equipment" })
local weapon = State.Value({ "derived", "weapon" })
local costReduce = State.Value({ "derived", "values", "costReduce" }) -- S62: the bar shows the cost after saving
local cooldownReduction = State.Value({ "skills", "cdr" }) -- S64: % item cooldown reduction (SkillService)
local maxHpValue = State.Value({ "derived", "values", "maxHp" }) -- S69: healLine
local magAtkValue = State.Value({ "derived", "values", "magAtk" })
local maxManaValue = State.Value({ "derived", "values", "maxMana" }) -- S80: a beam's drain

-- S80: Arcane Charges of our own character (SkillController.ArcaneCharges reads the same attribute), as a Fusion
-- Value fed by the "Effects" attribute, so the cost lines (bar tooltip, skill window) follow the charges (S80 G6).
local chargesScope = Fusion.scoped(Fusion)
local chargesValue = chargesScope:Value(0)
local function chargesOf(character: Model): number
	return EffectStack.stacksOf(character:GetAttribute("Effects"), "arcaneCharge", Workspace:GetServerTimeNow())
end
local function watchCharges(character: Model)
	chargesValue:set(chargesOf(character))
	character:GetAttributeChangedSignal("Effects"):Connect(function()
		chargesValue:set(chargesOf(character))
	end)
end
local localPlayer = Players.LocalPlayer
if localPlayer then
	if localPlayer.Character then
		watchCharges(localPlayer.Character)
	end
	localPlayer.CharacterAdded:Connect(watchCharges)
end

-- The character as Logic/Paths reads it, tracked by `use`.
local function charOf(use: any): Paths.Char
	local level = use(characterLevel)
	return {
		class = use(characterClass) or "",
		level = if type(level) == "number" then level else 1,
		path = use(characterPath),
		equipment = use(equipment),
	}
end

-- The skill as it works for the character at `rank` (chosen breakpoints, modify nodes) and its behaviours.
local function effective(use: any, skill: SkillData.SkillDef, rank: number): (SkillData.SkillDef, Skills.Behaviour)
	local c = charOf(use)
	return Paths.effectiveFor(c, skill.id, Paths.weaponTypesOf(c.equipment), rank)
end

-- S64: % item cooldown reduction the server publishes (0 before it arrives).
function SkillInfo.cdr(use: any): number
	local value = use(cooldownReduction)
	return if type(value) == "number" then value else 0
end

-- S76: the character's hooks (path nodes, passives) as the server counts them for costs (trapCost).
function SkillInfo.hooks(use: any): { [string]: number }
	local c = charOf(use)
	return Paths.passiveTotals(c, Paths.weaponTypesOf(c.equipment)).hooks
end

-- Description options: the character level, path.bp, the modify nodes, the cooldown reduction and the hooks.
local function descOpts(use: any, skill: SkillData.SkillDef): Skills.DescOpts
	local c = charOf(use)
	local state = c.path
	local mods = Paths.skillMods(c, skill.id, Paths.weaponTypesOf(c.equipment))
	for _, mod in ItemEffects.mods(c, skill.id) do
		table.insert(mods, mod :: any)
	end
	return {
		level = c.level,
		choices = if state then state.bp else nil,
		mods = mods,
		cdr = SkillInfo.cdr(use),
		hooks = SkillInfo.hooks(use),
	}
end

-- A number as the player reads it: 148.8 -> "148,8" in Polish (format.decimal); a whole number as it is.
function SkillInfo.decimal(use: any, value: number): string
	return (string.gsub(tostring(value), "%.", Text.get(use, "format.decimal")))
end

-- The arguments of a description with its numbers in the language's decimal mark.
function SkillInfo.localArgs(use: any, args: { [string]: any }): { [string]: any }
	local out: { [string]: any } = {}
	for name, value in args do
		out[name] = if type(value) == "number" then SkillInfo.decimal(use, value) else value
	end
	return out
end

-- S139: the one sentence of the skill (`skill.<id>.short`) with the numbers of `rank` (at least 1).
function SkillInfo.short(use: any, skill: SkillData.SkillDef, rank: number): string
	return Text.get(
		use,
		`skill.{skill.id}.short`,
		SkillInfo.localArgs(use, Skills.descriptionArgs(skill, math.max(1, rank), descOpts(use, skill)))
	)
end

-- S139: the full description at `rank` (at least 1), as the window's "Full description" shows it.
function SkillInfo.full(use: any, skill: SkillData.SkillDef, rank: number): string
	return Text.get(
		use,
		skill.descKey,
		SkillInfo.localArgs(use, Skills.descriptionArgs(skill, math.max(1, rank), descOpts(use, skill)))
	)
end

local function levelOf(use: any): number
	local level = use(characterLevel)
	return if type(level) == "number" then level else 1
end

local SHAPE_GLYPH: { [string]: string } = {
	circle = "◯",
	self = "◉",
	cone = "▽",
	line = "━",
	target = "◎",
	none = "",
}

-- "▽ Cone 90° · 10 studs" (empty for skills without an area).
function SkillInfo.shapeLine(use: any, skill: SkillData.SkillDef, shownRank: number): string
	local rank = math.max(1, shownRank)
	local def, behaviour = effective(use, skill, rank)
	-- S79 Broad Rings: circle spells grow with the areaRadius hook (as the server casts them); the clone is only
	-- for this text, so the grown radius is rounded like a description argument
	local grown = Skills.areaRadius(def, SkillInfo.hooks(use)["areaRadius"] or 0)
	if grown ~= def.radius then
		def = table.clone(def)
		def.radius = if grown then Skills.roundArg(grown) else nil
	end
	local shape = Skills.shape(skill)
	-- S74: guard, shout and banner have their own line (the target, two radii, the banner's time)
	if skill.type == "guard" then
		return `◎ {Text.get(use, "skills.shape.guard", { range = def.range or 25 })}`
	elseif skill.type == "shout" then
		local radius = def.radius or 15
		return `◉ {Text.get(use, "skills.shape.shout", { radius = radius, hitRadius = def.hitRadius or radius })}`
	elseif skill.type == "banner" then
		return `◯ {Text.get(use, "skills.shape.banner", {
			range = def.range or 12,
			radius = def.radius or 15,
			duration = Skills.roundArg(Skills.scaled(def, def.duration, rank)),
		})}`
	end
	-- S76: a snare ring (Snare Field) and a debuff spreading around its target (Hunter's Mark 5B)
	if skill.type == "trap" and (def.ringRadius or 0) > 0 and (def.hits or 1) > 1 then
		return `{SHAPE_GLYPH.circle} {Text.get(use, "skills.shape.ring", {
			hits = def.hits,
			radius = def.radius or 6,
			ring = def.ringRadius,
		})}`
	elseif skill.type == "debuff" and (def.radius or 0) > 0 then
		return `{SHAPE_GLYPH.circle} {Text.get(use, "skills.shape.circle", { radius = def.radius })}`
	end
	if shape == "none" and Skills.hasAllyPass(def, behaviour) then
		return `{SHAPE_GLYPH.self} {Text.get(use, "skills.shape.allies", { radius = Skills.allyRadius(def) })}`
	end
	if shape == "none" or shape == "target" then
		return ""
	end
	local size = if shape == "cone"
		then Text.get(use, "skills.shape.cone", { angle = def.angle or 90, radius = def.radius or 10 })
		elseif shape == "line" then Text.get(
			use,
			"skills.shape.line",
			{ length = def.length or 20, width = def.width or 4 }
		)
		else Text.get(use, `skills.shape.{shape}`, { radius = def.radius or 6 })
	return `{SHAPE_GLYPH[shape]} {size}`
end

-- What a cast takes at `rank`, as a text ("15 energii", a beam's mana per tick; nil without a cost), and the cooldown
-- after the item reduction and Quick Reload (Skills.cooldown, as the server counts it) with the one before them.
local function costAndCooldown(use: any, skill: SkillData.SkillDef, rank: number): (string?, number, number)
	local def, behaviour = effective(use, skill, rank)
	local text: string? = nil
	local saving = use(costReduce)
	local mods: Skills.CostMods = {
		costReduce = if type(saving) == "number" then saving else 0,
		hooks = SkillInfo.hooks(use), -- S76: trapCost
		charges = use(chargesValue), -- S80
	}
	local cost = Skills.cost(def, rank, levelOf(use), skill.class, mods)
	if def.type == "beam" then
		-- S80: mana per tick as the server drains it; without the character's pool (preview) the data's percent
		local maxMana = use(maxManaValue)
		local drain = if type(maxMana) == "number" and maxMana > 0
			then Skills.drain(def, rank, maxMana, mods, levelOf(use)) / maxMana * 100
			else Skills.valueAt(def, "drain", rank)
		text = Text.get(use, "skills.cost.drain", { drain = SkillInfo.decimal(use, math.floor(drain * 10 + 0.5) / 10) })
	elseif cost > 0 and skill.resource then
		-- The bar needs the full amount, so a fractional cost (Mage above level 20) shows rounded up.
		local shownCost = math.ceil(cost - 1e-6)
		text = Text.get(use, `skills.cost.{skill.resource}`, { cost = shownCost })
	end
	-- S64: the cooldown after the item reduction (Skills.cooldown, as the server counts it).
	local base = Skills.cooldown(def, rank, 0, behaviour)
	-- S144: Quick Reload on the Crossbow's skills (Logic/Crossbow.cdrFor, as SkillService)
	local cdr = Crossbow.cdrFor(skill.pool, SkillInfo.cdr(use), SkillInfo.hooks(use).quickReload)
	return text, Skills.cooldown(def, rank, cdr, behaviour), base
end

-- The folded "Koszt i odnowienie" line: "25 many · 6.4 s" (the cooldown after the reductions; none for a skill without
-- one). The section's title names both, so the line needs no words for them; the range, the reduction's percent and
-- the rest stay in the open section (costLine). nil: nothing to show.
function SkillInfo.costSummary(use: any, skill: SkillData.SkillDef, shownRank: number): string?
	local cost, reduced = costAndCooldown(use, skill, math.max(1, shownRank))
	local parts: { string } = {}
	if cost then
		table.insert(parts, cost)
	end
	local cooldown = math.floor(reduced * 10 + 0.5) / 10
	if cooldown > 0 then
		table.insert(parts, Text.get(use, "skills.cooldown.short", { cooldown = SkillInfo.decimal(use, cooldown) }))
	end
	return if #parts > 0 then table.concat(parts, " · ") else nil
end

-- "15 energy · Cooldown 4 s · Range 8 studs". 2026-10-21: `part` "main" = cost, cooldown and range (the bar tooltip's
-- short part), "extra" = aiming, kind of blow and the weapon speed factor (its details); nil = all (the skills window).
function SkillInfo.costLine(use: any, skill: SkillData.SkillDef, shownRank: number, part: ("main" | "extra")?): string
	local rank = math.max(1, shownRank)
	local def = effective(use, skill, rank)
	local parts: { { text: string, extra: boolean } } = {}
	local function insert(text: string, isExtra: boolean?)
		table.insert(parts, { text = text, extra = isExtra == true })
	end
	local cost, reduced, base = costAndCooldown(use, skill, rank)
	if cost then
		insert(cost)
	end
	local cooldown = SkillInfo.decimal(use, math.floor(reduced * 10 + 0.5) / 10)
	if base > 0 and reduced < base - 1e-6 then
		local pct = math.floor((1 - reduced / base) * 100 + 1e-6)
		insert(Text.get(use, "skills.cooldownReduced", { cooldown = cooldown, pct = pct }))
	else
		insert(Text.get(use, "skills.cooldown", { cooldown = cooldown }))
	end
	-- S76: aiming before the shot
	if (def.castTime or 0) > 0 then
		insert(
			Text.get(
				use,
				"skills.castTime",
				{ castTime = SkillInfo.decimal(use, Skills.roundArg(def.castTime :: number)) }
			),
			true
		)
	end

	-- S64: the kind of blow only where it means something (the skill deals damage, Skills.deliveryRule)
	if def.delivery and Skills.deliveryRule(def) ~= nil then
		insert(Text.get(use, `skills.delivery.{def.delivery}`), true)
	end
	if def.range then
		insert(Text.get(use, "skills.range", { range = def.range }))
	end
	if skill.values.dmg ~= nil then
		local equipped = use(weapon)
		local speed = if type(equipped) == "table" and type(equipped.speed) == "number" then equipped.speed else nil
		local factor = Skills.speedFactor(speed)
		if math.abs(factor - 1) > 0.005 then
			local mul = math.floor(factor * 100 + 0.5) / 100
			insert(Text.get(use, "skills.weaponSpeed", { mul = SkillInfo.decimal(use, mul) }), true)
		end
	end
	local kept: { string } = {}
	for _, entry in parts do
		if part == nil or entry.extra == (part == "extra") then
			table.insert(kept, entry.text)
		end
	end
	return table.concat(kept, " · ")
end

local function choicesOf(use: any, choices: Skills.Choices?): Skills.Choices?
	if choices then
		return choices
	end
	local state = charOf(use).path
	return if state then state.bp else nil
end

-- Lines of the breakpoints: { text, reached }; `choices` default: path.bp of the character.
function SkillInfo.breakpoints(
	use: any,
	skill: SkillData.SkillDef,
	rank: number,
	choices: Skills.Choices?
): { { text: string, reached: boolean } }
	local out = {}
	choices = choicesOf(use, choices)
	for _, bp in Skills.breakpointKeys(skill) do
		-- the option that works (A without a choice)
		if bp.option == Skills.chosen(skill, bp.rank, choices) then
			local label =
				Text.get(use, "skills.breakpoint", { rank = bp.rank, level = Skills.rankLevel(skill, bp.rank) })
			table.insert(out, { text = `{label}: {Text.get(use, bp.key)}`, reached = rank >= bp.rank })
		end
	end
	return out
end

export type BpOption = { option: SkillData.BreakpointOption, text: string }
export type BpCard = {
	at: number,
	level: number, -- character level of the rank
	reached: boolean,
	chosen: SkillData.BreakpointOption?, -- saved in path.bp
	working: SkillData.BreakpointOption, -- chosen, else A
	options: { BpOption }, -- A, and B when the breakpoint has it
}

-- Both options of the breakpoints at ranks 5 and 10 (S59; passives have none).
function SkillInfo.breakpointCards(
	use: any,
	skill: SkillData.SkillDef,
	rank: number,
	choices: Skills.Choices?
): { BpCard }
	local out: { BpCard } = {}
	if skill.type == "passive" or not skill.breakpoints then
		return out
	end
	choices = choicesOf(use, choices)
	for _, at in Skills.BREAKPOINT_LEVELS do
		local pair = skill.breakpoints[at]
		if pair then
			local options: { BpOption } =
				{ { option = "a", text = Text.get(use, Skills.breakpointKey(skill.id, at, "a")) } }
			if pair.b then
				table.insert(options, { option = "b", text = Text.get(use, Skills.breakpointKey(skill.id, at, "b")) })
			end
			table.insert(out, {
				at = at,
				level = Skills.rankLevel(skill, at),
				reached = rank >= at,
				chosen = if choices then choices[Skills.choiceKey(skill.id, at)] else nil,
				working = Skills.chosen(skill, at, choices),
				options = options,
			})
		end
	end
	return out
end

local function numberOf(use: any, value: any, default: number): number
	local v = use(value)
	return if type(v) == "number" then v else default
end

-- S69: "On you: about 540 health" for heals / shields from the target's HP (Skills.healAmount, as the server counts
-- it, before heal bonuses); "" for other skills. `skill` is the base skill, worked out like the description.
function SkillInfo.healLine(use: any, skill: SkillData.SkillDef, rank: number): string
	local shown = math.max(1, rank)
	local def = effective(use, skill, shown)
	local values = def.values
	local prefix: "heal" | "shield"
	if values.shieldHp ~= nil or values.shieldMag ~= nil then
		prefix = "shield"
	elseif values.healHp ~= nil or values.healMag ~= nil then
		prefix = "heal"
	else
		return ""
	end
	local amount =
		Skills.healAmount(def, shown, prefix, numberOf(use, maxHpValue, 0), numberOf(use, magAtkValue, 0), levelOf(use))
	local key = if prefix == "shield" then "skills.shieldOnSelf" else "skills.healOnSelf"
	return Text.get(use, key, { amount = math.floor(amount + 0.5) })
end

-- The lines of the skill bar tooltip, each with its kind (Logic/TipText.SKILL_COMPACT picks the short ones); `choices`
-- default: path.bp of the character. S139: name and rank, the short sentence, then the numbers (shape, cost, heal) and
-- the working breakpoints reached; 2026-10-21: the full description too (details only).
function SkillInfo.tooltipParts(
	use: any,
	skill: SkillData.SkillDef,
	rank: number,
	choices: Skills.Choices?
): { TipText.Part }
	local shown = math.max(1, rank)
	local parts: { TipText.Part } = {}
	local function add(kind: string, text: string)
		table.insert(parts, { kind = kind, text = text })
	end
	local rankText = Text.get(use, "skills.rank", { rank = rank, max = skill.maxLevel })
	add("name", `{Text.get(use, skill.nameKey)} · {rankText}`)
	if rank <= 0 then
		add("unlock", Text.get(use, "skills.unlockAt", { level = skill.unlock }))
	end
	add("short", SkillInfo.short(use, skill, shown))
	add("shape", SkillInfo.shapeLine(use, skill, shown))
	if skill.type ~= "passive" then
		add("cost", SkillInfo.costLine(use, skill, shown, "main"))
		add("costExtra", SkillInfo.costLine(use, skill, shown, "extra"))
	end
	add("heal", SkillInfo.healLine(use, skill, shown))
	for _, bp in SkillInfo.breakpoints(use, skill, rank, choices) do
		if bp.reached then
			add("breakpoint", `✓ {bp.text}`)
		end
	end
	local element = Skills.requiredElement(skill)
	if element then
		add("element", Text.get(use, "skill.requiresElement", { element = Text.get(use, `element.{element}`) }))
	end
	add("full", SkillInfo.full(use, skill, shown))
	return parts
end

-- The skill bar tooltip: the short text and the details (Components/Tooltip `details`).
export type TooltipText = { short: string, details: string }

-- HUD R02 dymki (R01 audit P4: one family of popovers): the skill bar tooltip reads like the item tooltip on the
-- same navy panel: the name bold in the caption colour with the rank muted after it, the numbers of cost · cooldown ·
-- range yellow (UiPalette.itemTip.value), the one sentence plain. Rich text (Components/Tooltip draws it as rich text
-- whenever details come with it, which the skill bar always passes).
local function decorate(use: any, skill: SkillData.SkillDef, rank: number, part: TipText.Part): TipText.Part
	local tip = UiPalette.itemTip
	if part.kind == "name" then
		local rankText = Text.get(use, "skills.rank", { rank = rank, max = skill.maxLevel })
		return {
			kind = part.kind,
			text = `<b><font color="{tip.caption}">{Text.get(use, skill.nameKey)}</font></b>  <font color="{tip.muted}">{rankText}</font>`,
		}
	elseif part.kind == "cost" and part.text ~= "" then
		return { kind = part.kind, text = TipText.colorValues(part.text, tip.value) }
	end
	return part
end

function SkillInfo.tooltip(use: any, skill: SkillData.SkillDef, rank: number, choices: Skills.Choices?): TooltipText
	local parts = SkillInfo.tooltipParts(use, skill, rank, choices)
	for index, part in parts do
		parts[index] = decorate(use, skill, rank, part)
	end
	local short, details = TipText.split(parts, TipText.SKILL_COMPACT)
	return { short = short, details = details }
end

return SkillInfo
