--!strict
-- Audit R01 P1 (guild skills and feasts, owner 2026-12-15): what the guild gives a member and where it comes from,
-- for the HUD guild badge (Hud/GuildBadge), the Timers panel and the guild Overview. Reads the client's guild branch
-- (Guild/Runtime stateFor: skills, feasts id -> end, rally = last week of a running rally); the server's stat sources
-- (GuildService: "guild", "guildFeast", "guildRally") split the same three kinds. Pure (Lune): tests/guildbonus.spec.

local Guild = require("./Guild")
local GuildProgressData = require("../Data/GuildProgress")
local GuildSkills = require("../Data/GuildSkills")
local Time = require("./Time")

local GuildBonus = {}

export type Feast = { def: GuildSkills.FeastDef, left: number }

export type Part = {
	kind: "skill" | "feast" | "rally",
	id: string, -- skill or feast id ("rally" for the rally)
	level: number?, -- a skill's level
	stats: { [string]: number }, -- derived stat id -> value
	left: number?, -- seconds left (feast)
	week: number?, -- the rally's last week
}

-- The running feasts of a guild branch at `now`, in GuildSkills.feasts order.
function GuildBonus.feasts(guild: any?, now: number): { Feast }
	local out: { Feast } = {}
	for _, def in GuildSkills.feasts do
		local left = Guild.feastLeft(guild, def.id, now)
		if left > 0 then
			table.insert(out, { def = def, left = left })
		end
	end
	return out
end

-- Seconds until the first running feast ends (0: none runs).
function GuildBonus.soonest(guild: any?, now: number): number
	local best = 0
	for _, feast in GuildBonus.feasts(guild, now) do
		if best == 0 or feast.left < best then
			best = feast.left
		end
	end
	return best
end

-- Whether the rally of the client branch (`rally` = its last week, nil when none) still runs at `now`.
function GuildBonus.rallyOn(guild: any?, now: number): boolean
	local rally = if type(guild) == "table" then guild.rally else nil
	return type(rally) == "number" and Time.weekNumber(now) <= rally
end

-- Every source of the guild's bonus: skills (stat ones, level > 0), running feasts, the rally.
function GuildBonus.parts(guild: any?, now: number): { Part }
	local out: { Part } = {}
	if type(guild) ~= "table" then
		return out
	end
	for _, def in GuildSkills.list do
		local level = Guild.skillLevel(guild.skills, def.id)
		if level > 0 and def.stat ~= "members" then
			table.insert(out, {
				kind = "skill",
				id = def.id,
				level = level,
				stats = { [def.stat] = Guild.skillEffect(def.id, level) },
			})
		end
	end
	for _, feast in GuildBonus.feasts(guild, now) do
		table.insert(out, {
			kind = "feast",
			id = feast.def.id,
			stats = { [feast.def.stat] = feast.def.value },
			left = feast.left,
		})
	end
	if GuildBonus.rallyOn(guild, now) then
		local rules = GuildProgressData.Rules
		table.insert(out, {
			kind = "rally",
			id = "rally",
			stats = { expBonus = rules.rallyExp, goldBonus = rules.rallyGold },
			week = guild.rally,
		})
	end
	return out
end

-- "1 h 12 min" parts of a feast's time left: hours and minutes, rounded up to the minute.
function GuildBonus.hm(left: number): (number, number)
	local minutes = math.ceil(math.max(0, left) / 60)
	return math.floor(minutes / 60), minutes % 60
end

return GuildBonus
