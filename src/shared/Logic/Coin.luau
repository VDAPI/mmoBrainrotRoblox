--!strict
-- Kapłan A (package K): the Fortune coin of the Golden Loot road. Pure; the server part is Services/CoinService.
-- Node data turns it on with passive.hooks (values summed over the active nodes, Logic/Paths.passiveTotals):
--   coinDrop    s of Gold Rush Fever per coin (> 0 = an elite you get credit for leaves you a coin)
--   coinLuck    monsterItem luck during the Fever (Logic/Luck.withTimed; Data/Luck caps it like any other luck)
--   coinMove    move speed points during the Fever (an own statBuff)
--   coinPurse   Purse: up to this many picked coins are kept; an action spends them all, Fever = coinDrop x count
--   coinMagnet  Magnet: your coins within this many studs fly to you
--   coinHeal    Golden Touch: a picked coin restores this % of max HP and of max mana
-- Rules around them (life, pickup range, pull speed, Fever cap): Data/Luck.coin.

local LuckData = require("../Data/Luck")

export type Rules = {
	fever: number,
	luck: number,
	move: number,
	purse: number,
	magnet: number,
	heal: number,
}

local Coin = {}

Coin.HOOKS = table.freeze({
	drop = "coinDrop",
	luck = "coinLuck",
	move = "coinMove",
	purse = "coinPurse",
	magnet = "coinMagnet",
	heal = "coinHeal",
})

local function num(hooks: { [string]: number }, key: string): number
	local value = hooks[key]
	return if type(value) == "number" and value == value then math.max(0, value) else 0
end

-- The coin rules of a player from their hook totals; nil when no node drops coins.
function Coin.rules(hooks: { [string]: number }): Rules?
	local fever = num(hooks, Coin.HOOKS.drop)
	if fever <= 0 then
		return nil
	end
	return {
		fever = fever,
		luck = num(hooks, Coin.HOOKS.luck),
		move = num(hooks, Coin.HOOKS.move),
		purse = math.floor(num(hooks, Coin.HOOKS.purse)),
		magnet = num(hooks, Coin.HOOKS.magnet),
		heal = num(hooks, Coin.HOOKS.heal),
	}
end

-- Whether a monster of this variant leaves a coin.
function Coin.dropsFrom(variant: string?): boolean
	return variant ~= nil and LuckData.coin.from[variant] == true
end

-- A coin `distance` studs away: "pick" (touched), "pull" (in the magnet's reach) or nil (stays).
function Coin.reach(distance: number, rules: Rules): ("pick" | "pull")?
	if distance <= LuckData.coin.pickup then
		return "pick"
	end
	if rules.magnet > 0 and distance <= rules.magnet then
		return "pull"
	end
	return nil
end

-- One step of a pulled coin `distance` studs from its owner: the part of the way it travels in `dt` s (0..1).
function Coin.pullFraction(distance: number, dt: number): number
	if distance <= 0 then
		return 1
	end
	return math.clamp(LuckData.coin.pullSpeed * dt / distance, 0, 1)
end

-- Where a picked coin goes: "purse" (kept, count + 1) while the purse has room, else "fever" (spent at once).
function Coin.onPick(rules: Rules, inPurse: number): "purse" | "fever"
	return if rules.purse > 0 and inPurse < rules.purse then "purse" else "fever"
end

-- The new Fever end: `coins` coins of `rules.fever` s each, added to a running Fever (from `now` when none runs), at
-- most Data/Luck.coin.feverMax s from `now`.
function Coin.feverEnd(now: number, currentEnd: number?, rules: Rules, coins: number): number
	local from = math.max(now, currentEnd or now)
	local add = rules.fever * math.max(0, math.floor(coins))
	return math.min(now + LuckData.coin.feverMax, from + add)
end

-- HP and mana restored by a picked coin (Golden Touch): coinHeal % of each maximum, whole points.
function Coin.heal(rules: Rules, maxHp: number, maxMana: number): (number, number)
	if rules.heal <= 0 then
		return 0, 0
	end
	return math.floor(maxHp * rules.heal / 100), math.floor(maxMana * rules.heal / 100)
end

-- Whether a coin dropped at `droppedAt` is gone at `now` (coins in the purse never are; ground coins after `life` s).
function Coin.expired(droppedAt: number, now: number): boolean
	return now - droppedAt >= LuckData.coin.life
end

return Coin
