--!strict
-- Audit R01 P1: the lines of a member's guild bonus in the player's language, one per source (Logic/GuildBonus): the
-- HUD guild badge's tooltip (Hud/GuildBadge) and the running feasts of the guild Overview (GuildWindow/Overview).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBonus = require(ReplicatedStorage.Shared.Logic.GuildBonus)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local Text = require(script.Parent.Text)

local GuildText = {}

-- "1 h 12 min" / "12 min" of a feast's time left.
function GuildText.time(use: Fusion.Use, left: number): string
	local h, m = GuildBonus.hm(left)
	return if h > 0
		then Text.get(use, "guild.hud.time", { h = h, m = m })
		else Text.get(use, "guild.hud.timeMin", { m = m })
end

-- One line of a running feast: "Uczta Łowców: +10% EXP (1 h 12 min)" (also the guild Overview's).
function GuildText.feastLine(use: Fusion.Use, feast: GuildBonus.Feast): string
	return Text.get(use, "guild.hud.feast", {
		feast = Text.get(use, feast.def.nameKey),
		effect = Text.get(use, feast.def.descKey, { value = feast.def.value }),
		time = GuildText.time(use, feast.left),
	})
end

-- The tooltip's lines: one per source of the bonus (Logic/GuildBonus.parts).
function GuildText.lines(use: Fusion.Use, guild: any, now: number): { string }
	local lines = {}
	for _, part in GuildBonus.parts(guild, now) do
		if part.kind == "skill" then
			local def = GuildSkills.get(part.id)
			if def then
				local line = Text.get(use, "guild.hud.skill", {
					skill = Text.get(use, def.nameKey),
					level = part.level or 0,
					effect = Text.get(use, def.descKey, { value = part.stats[def.stat] or 0 }),
				})
				table.insert(lines, line)
			end
		elseif part.kind == "feast" then
			local def = GuildSkills.feastById[part.id]
			if def then
				table.insert(lines, GuildText.feastLine(use, { def = def, left = part.left or 0 }))
			end
		else
			local line = Text.get(use, "guild.hud.rally", {
				exp = part.stats.expBonus or 0,
				gold = part.stats.goldBonus or 0,
			})
			table.insert(lines, line)
		end
	end
	return lines
end

return GuildText
