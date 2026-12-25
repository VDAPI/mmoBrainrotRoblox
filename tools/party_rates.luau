--!nocheck
-- What a party hunting ground pays an hour against an ordinary one (2026-12-25): EXP, gold (coins and the drop sold),
-- items and items of the top rarity per player, for 1-4 players of the ground's level and one 5 and 8 levels above.
--   lune run tools/party_rates.luau [level] [guard shooter healer]
-- Single-target fights (Logic/FightSim), 1 s of loot and 6 s of walking per group, the healer killed first; the ordinary
-- ground: 20 groups of 1-4 by AreaSpawns.GROUP_SIZE_WEIGHTS; the party ground: 8 groups and its Elite.

local A = require("../src/shared/Logic/AreaRates")
local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local B = require("../tests/Balance")
local Exp = require("../src/shared/Logic/Exp")
local F = require("../src/shared/Logic/FightSim")
local M = require("../src/shared/Data/Monsters")
local MS = require("../src/shared/Logic/MonsterStats")
local PL = require("../src/shared/Logic/PartyLoot")
local PartyGrounds = require("../src/shared/Data/PartyGrounds")
local args = require("@lune/process").args

local CLASSES = { "Warrior", "Mage", "Hunter", "Cleric" }
local LEVEL = tonumber(args[1]) or 37
local ROLES =
	{ guard = args[2] or "skeletonGuard", shooter = args[3] or "darkCultist", healer = args[4] or "necromancer" }

-- seconds and the share of its HP each player loses
local function fight(team, kinds, mods, variant)
	local ms = {}
	for _, id in kinds do
		local def = M.get(id)
		local m = table.clone(MS.compute(def, LEVEL, variant, #kinds, mods))
		m.delivery, m.kind = def.attack, def
		table.insert(ms, m)
	end
	local seconds, lost = 0, 0
	for k, m in ms do
		local dps = 0
		for _, p in team do
			dps += F.dps(p, m, 1.2)
		end
		local t = m.maxHp / dps
		seconds += t
		for j = k, #ms do
			for _, p in team do
				lost += F.hit(ms[j], p) * t / ms[j].attackInterval / p.values.maxHp / #team / #team
			end
		end
	end
	return seconds, lost
end

local function hour(team, groups, mods, own)
	local n, level = #team, team[1].level
	local pool = PL.poolMul(n) / n
	local r = { exp = 0, gold = 0, items = 0, top = 0, hp = 0, cycle = 0 }
	for _, g in groups do
		local seconds, lost = fight(team, g.kinds, mods, g.variant)
		r.hp = math.max(r.hp, lost)
		r.cycle += seconds + F.restSeconds(lost) + 7
		for _, id in g.kinds do
			local def = M.get(id)
			local m = MS.compute(def, LEVEL, g.variant)
			local kind, share = MS.kindReward(def), if own then 1 else 1 / n
			r.exp += Exp.monsterExp(m.level, g.variant) * kind * mods.expMul * Exp.levelDiffMultiplier(level, m.level) * pool
			r.gold += MS.gold(m.level, g.variant, 0.5) * kind * mods.goldMul * MS.goldLevelMultiplier(level, m.level) * pool
			r.gold += A.dropValue(m.level, g.variant, mods, def.lootTable, 0.85) * share
			local items, top = A.itemsPerKill(g.variant, mods, nil, 0.85)
			r.items += items * share
			r.top += items * top * share
		end
	end
	for _, key in { "exp", "gold", "items", "top" } do
		r[key] *= 3600 / r.cycle
	end
	return r
end

local normal, party = {}, {}
for n, weight in { 6, 6, 5, 3 } do
	for _ = 1, weight do
		local kinds = {}
		for i = 1, n do
			kinds[i] = if (#normal + i) % 2 == 0 then ROLES.shooter else ROLES.guard
		end
		table.insert(normal, { kinds = kinds, variant = "normal" })
	end
end
for i = 1, 8 do
	local kinds = {}
	for _, role in PartyGrounds.GROUPS[i % #PartyGrounds.GROUPS + 1] do
		table.insert(kinds, if role == "healer" then 1 else #kinds + 1, ROLES[role])
	end
	table.insert(party, { kinds = kinds, variant = "normal" })
end
table.insert(party, { kinds = { ROLES.healer }, variant = "elite" })

print(
	"players | exp/h | gold/h | items/h | top rarity/h | HP lost in the worst fight | seconds a round (ordinary -> party)"
)
for _, case in { { 1, LEVEL }, { 2, LEVEL }, { 3, LEVEL }, { 4, LEVEL }, { 1, LEVEL + 5 }, { 1, LEVEL + 8 } } do
	local n, level = case[1], case[2]
	local sum = {
		{ exp = 0, gold = 0, items = 0, top = 0, hp = 0, cycle = 0 },
		{ exp = 0, gold = 0, items = 0, top = 0, hp = 0, cycle = 0 },
	}
	for lead = 1, 4 do -- the mean of the teams starting with each class
		local team = {}
		for i = 1, n do
			team[i] = B.player(CLASSES[(lead + i - 2) % 4 + 1], level)
		end
		for k, r in { hour(team, normal, AreaProfiles.NEUTRAL, false), hour(team, party, AreaProfiles.PARTY, true) } do
			for key, v in r do
				sum[k][key] += v / 4
			end
		end
	end
	local line = `{n} x L{level}`
	for _, key in { "exp", "gold", "items", "top", "hp", "cycle" } do
		local a, b = sum[1][key], sum[2][key]
		line ..= string.format(
			if key == "exp"
					or key == "gold"
					or key == "cycle"
				then " | %.0f -> %.0f (x%.2f)"
				else " | %.2f -> %.2f (x%.2f)",
			a,
			b,
			b / a
		)
	end
	print(line)
end
