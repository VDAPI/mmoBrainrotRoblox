--!strict
-- Owner 2026-10-20: a character that out-levels an Elite, an Elite II or a dungeon boss by Config.LevelLock.gap or more
-- cannot hurt it, so the players of its level band get to fight it (no farming of low elites and bosses by high
-- characters). Ordinary monsters and the world boss are never locked. Pure.
-- S157 (the Margonem rule, the rest of it): a dungeon boss's helpers share its lock, world event monsters are never
-- locked; the server keeps the highest allowed level on the monster (`capLevel`, model attribute `CapLevel`, from
-- LevelLock.capOf), so damage of every kind, threat, kill credit, the dungeon gate and the client's grey target read
-- the same number. Healing and buffs on allies stay free.

local Config = require("../Config")

local LevelLock = {}

local LOCKED: { [string]: boolean } = { elite = true, elite2 = true, boss = true }

-- Owner 2026-12-11: the gap of a monster variant (Config.LevelLock.byVariant, else Config.LevelLock.gap): an Elite II
-- 25, the rest 10.
function LevelLock.gapOf(variant: string?): number
	local by = (Config.LevelLock :: any).byVariant
	local own = if variant and by then by[variant] else nil
	return if type(own) == "number" then own else Config.LevelLock.gap
end

-- Whether a character of `playerLevel` is locked out of a monster of `variant` and `monsterLevel` (`worldBoss`: the
-- world boss, never locked).
function LevelLock.blocked(playerLevel: number, monsterLevel: number, variant: string?, worldBoss: boolean?): boolean
	if worldBoss or not variant or not LOCKED[variant] then
		return false
	end
	return playerLevel - monsterLevel >= LevelLock.gapOf(variant)
end

-- S157: what the rule needs to know about a monster.
export type Kind = {
	variant: string, -- "normal" | "elite" | "elite2" | "boss"
	dungeonBoss: boolean?, -- a dungeon boss or a helper it summoned
	worldEvent: boolean?, -- a world event monster (never locked)
	worldBoss: boolean?, -- the world boss or its helpers (never locked)
}

-- S157: whether the lock covers this monster.
function LevelLock.applies(kind: Kind): boolean
	if kind.worldEvent or kind.worldBoss then
		return false
	end
	return kind.dungeonBoss == true or (kind.variant ~= "boss" and LOCKED[kind.variant] == true)
end

-- S157: the highest character level that may still fight a monster of `monsterLevel` (one below the gap of `variant`;
-- nil = the default gap, dungeon bosses).
function LevelLock.maxLevel(monsterLevel: number, variant: string?): number
	return monsterLevel + LevelLock.gapOf(variant) - 1
end

-- S157: the highest allowed level of a monster (nil = no lock).
function LevelLock.capOf(kind: Kind, monsterLevel: number): number?
	if not LevelLock.applies(kind) then
		return nil
	end
	-- a dungeon boss and its helpers keep the default gap; an Elite / Elite II its variant's
	return LevelLock.maxLevel(monsterLevel, if kind.dungeonBoss then nil else kind.variant)
end

-- S157: whether a character of `playerLevel` is over `cap` (nil = no lock). Exactly the cap is still allowed.
function LevelLock.over(playerLevel: number, cap: number?): boolean
	return cap ~= nil and playerLevel > cap
end

-- S157: the targets a character of `playerLevel` may hit, in their order (an area attack drops the locked ones).
function LevelLock.filter<T>(targets: { T }, playerLevel: number, capOf: (T) -> number?): { T }
	local out: { T } = {}
	for _, target in targets do
		if not LevelLock.over(playerLevel, capOf(target)) then
			table.insert(out, target)
		end
	end
	return out
end

-- S157 (no "support from above"): whether a character of `healerLevel` may not heal, shield or buff an ally who is
-- fighting monsters with these caps (the capLevel of every living monster with the ally on its threat list).
function LevelLock.supportLocked(healerLevel: number, fightCaps: { number }): boolean
	for _, cap in fightCaps do
		if LevelLock.over(healerLevel, cap) then
			return true
		end
	end
	return false
end

-- S157: why a character of `playerLevel` cannot enter the dungeon of a boss of `bossLevel` (nil = may enter).
function LevelLock.bossEntry(playerLevel: number, bossLevel: number): string?
	return if LevelLock.over(playerLevel, LevelLock.maxLevel(bossLevel)) then "dungeon.reason.overLevel" else nil
end

return LevelLock
