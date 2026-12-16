--!strict
-- walka-C (owner 2026-12-15, audit walka-statusy P2): the texts of an effect icon (Hud/EffectIcons): its name (with the
-- skill's for a per-skill icon, "Wzmocnienie: Okrzyk bojowy"), the tooltip (name and one sentence of what it does,
-- effect.<kind>.short) and the details under the details key (strength, time left, stacks, who put it on, what it
-- combines with). Also works for effects monsters put on the player: the kinds are the same.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Text = require(script.Parent.Text)

local EffectTip = {}

-- What the texts read of an icon.
export type Entry = {
	kind: string,
	left: number,
	value: number?,
	stacks: number?,
	skill: string?,
	mine: boolean,
	count: number?,
}

-- walka-C: what each kind combines with (the details' last line)
local COMBO: { [string]: string } = {
	freeze = "effect.freeze.combo",
	burn = "effect.burn.combo",
	chill = "effect.chill.combo",
}

-- The name of an entry: the kind's, with the skill's for a per-skill icon ("Wzmocnienie: Okrzyk bojowy").
function EffectTip.name(use: Fusion.Use, entry: Entry): string
	local name = Text.get(use, `effect.{entry.kind}`)
	local skill = if entry.skill then SkillData.get(entry.skill) else nil
	if skill then
		return Text.get(use, "effect.fromSkill", { name = name, skill = Text.get(use, skill.nameKey) })
	end
	return name
end

function EffectTip.seconds(use: Fusion.Use, left: number): string
	if left >= 10 then
		return tostring(math.floor(left))
	end
	return (string.gsub(string.format("%.1f", left), "%.", Text.get(use, "format.decimal")))
end

-- The one sentence of what a kind does (effect.<kind>.short), nil when it has none.
function EffectTip.short(use: Fusion.Use, kind: string): string?
	local key = `effect.{kind}.short`
	return if Locale.has(key) then Text.get(use, key) else nil
end

-- Tooltip: the name and one sentence; details: strength, time, stacks, who put it on, the combination.
function EffectTip.text(use: Fusion.Use, entry: Entry): string
	local title = EffectTip.name(use, entry)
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

function EffectTip.details(use: Fusion.Use, entry: Entry, owned: boolean): string
	local lines = {}
	if entry.value then
		table.insert(lines, Text.get(use, "effect.detail.value", { value = entry.value }))
	end
	if entry.left > 0 and not entry.count then
		table.insert(lines, Text.get(use, "effect.detail.left", { s = EffectTip.seconds(use, entry.left) }))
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

return EffectTip
