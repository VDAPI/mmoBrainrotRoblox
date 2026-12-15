--!strict
-- Fortune's dice (S70, ROZWOJ 9.4, 14.1): which faces a roll gives and how strong each one is.
-- Pure; the caller passes a Logic/Rng (the server keeps one module-level Rng.new(), tests a fixed seed).
-- Kaplan A (pakiet I1, behaviours of Roll of the Dice, Data/Skills/Types Breakpoint): Streak (rollStreak), Coin
-- (rollPreroll: the next face drawn ahead), Loaded Dice (rollFavorite: weight of the chosen face), Sure Fate
-- (rollSureFate: the skill's roll.worst face is drawn once more), Die in Hand (rollReroll: Roll.reroll) and Roll after
-- Roll (cdCharges: Roll.chargeCast and friends, any skill). Server state of these lives in server/Skills/Dice.

local Rng = require("./Rng")

local Roll = {}

-- One face out of `count`, each with chance 1/count (exactly one draw).
function Roll.face(rng: Rng.Rng, count: number): number
	return rng:int(1, count)
end

-- A die roll: one face; with doublePct % chance also a second, different face (rollDouble).
function Roll.pick(rng: Rng.Rng, count: number, doublePct: number): { number }
	local first = Roll.face(rng, count)
	if count > 1 and doublePct > 0 and rng:chance(doublePct / 100) then
		local second = rng:int(1, count - 1)
		if second >= first then
			second += 1
		end
		return { first, second }
	end
	return { first }
end

-- Strength of a rolled or pointed face: 1 + boost / 100.
function Roll.strength(boost: number): number
	return 1 + boost / 100
end

-- Multiplier per face (0 = face not given). Dice: the picked faces at strength(boost), the rest 0.
-- Wheel (all = true): every face at 1 and the picked (pointed) face at strength(boost).
function Roll.multipliers(count: number, picked: { number }, all: boolean, boost: number): { number }
	local out: { number } = {}
	for i = 1, count do
		out[i] = if all then 1 else 0
	end
	for _, i in picked do
		if i >= 1 and i <= count then
			out[i] = Roll.strength(boost)
		end
	end
	return out
end

-- Kaplan A (I1) -------------------------------------------------------------------------------------------------------

-- What one ally's die remembers between the caster's rolls (Streak): the last face and how many times in a row.
export type Memory = { face: number?, run: number }

export type DrawOpts = {
	favorite: number?, -- Loaded Dice: the chosen face (index)
	favoriteWeight: number?, -- its weight (the others 1); nil / <= 1 = a plain uniform draw
	worst: number?, -- Sure Fate: this face (index) is drawn once more
	sureFate: boolean?,
}

export type PickOpts = {
	double: number?, -- rollDouble %: maybe a second, different face
	forced: number?, -- Coin: the face drawn ahead (index); no Sure Fate on it
	memory: Memory?, -- Streak: the ally's memory (Roll.remember updates it)
	streakAfter: number?, -- Streak: this many equal faces in a row make the next one certain
	streakMul: number?, -- ... at this strength multiplier
	draw: DrawOpts?,
}

export type PickResult = {
	picked: { number },
	mul: number, -- strength multiplier of the first face (Streak), 1 otherwise
	streak: boolean, -- the first face came from a Streak
	rerolled: boolean, -- Sure Fate drew the worst face again
}

function Roll.newMemory(): Memory
	return { run = 0 }
end

-- One face with Loaded Dice weights. Without a weight it is exactly Roll.face (one rng:int), so dice without the node
-- draw the same sequence as before.
function Roll.weighted(rng: Rng.Rng, count: number, favorite: number?, weight: number?): number
	if favorite == nil or weight == nil or weight <= 1 or favorite < 1 or favorite > count or count <= 1 then
		return Roll.face(rng, count)
	end
	local total = count - 1 + weight
	local x = rng:next() * total
	local acc = 0
	for i = 1, count do
		acc += if i == favorite then weight else 1
		if x < acc then
			return i
		end
	end
	return count
end

-- One face with the weights and Sure Fate (the worst face is drawn once more; the second draw stands).
function Roll.draw(rng: Rng.Rng, count: number, opts: DrawOpts?): (number, boolean)
	local o: DrawOpts = opts or {}
	local face = Roll.weighted(rng, count, o.favorite, o.favoriteWeight)
	if o.sureFate and o.worst ~= nil and face == o.worst and count > 1 then
		return Roll.weighted(rng, count, o.favorite, o.favoriteWeight), true
	end
	return face, false
end

-- Streak: the ally's next face is certain (the face that came streakAfter times in a row).
function Roll.streakFace(memory: Memory?, after: number?): number?
	if memory == nil or after == nil or after <= 0 then
		return nil
	end
	if memory.face ~= nil and memory.run >= after then
		return memory.face
	end
	return nil
end

-- Streak memory after a roll: a streak face starts counting again from nothing, an equal face adds one, another face
-- starts a new run of 1.
function Roll.remember(memory: Memory, face: number, streakUsed: boolean)
	if streakUsed then
		memory.face = nil
		memory.run = 0
	elseif memory.face == face then
		memory.run += 1
	else
		memory.face = face
		memory.run = 1
	end
end

-- One ally's roll with every I1 behaviour: Streak first (certain face x streakMul), else the Coin's face drawn ahead,
-- else a draw (Loaded Dice, Sure Fate); then rollDouble may add a second, different face (uniform, as Roll.pick).
-- Updates opts.memory. Without any option it draws exactly as Roll.pick.
function Roll.pickWith(rng: Rng.Rng, count: number, opts: PickOpts): PickResult
	local streakFace = Roll.streakFace(opts.memory, opts.streakAfter)
	local first: number
	local mul = 1
	local rerolled = false
	if streakFace ~= nil and streakFace <= count then
		first = streakFace
		mul = opts.streakMul or 1
	elseif opts.forced ~= nil and opts.forced >= 1 and opts.forced <= count then
		first = opts.forced
	else
		first, rerolled = Roll.draw(rng, count, opts.draw)
	end
	local picked = { first }
	local double = opts.double or 0
	if count > 1 and double > 0 and rng:chance(double / 100) then
		local second = rng:int(1, count - 1)
		if second >= first then
			second += 1
		end
		table.insert(picked, second)
	end
	local streak = streakFace ~= nil and streakFace == first
	if opts.memory then
		Roll.remember(opts.memory, first, streak)
	end
	return { picked = picked, mul = mul, streak = streak, rerolled = rerolled }
end

-- Multipliers of a pickWith result: the dice's strength, the first face x mul (Streak).
function Roll.multipliersWith(count: number, result: PickResult, boost: number): { number }
	local out = Roll.multipliers(count, result.picked, false, boost)
	local first = result.picked[1]
	if first and out[first] and out[first] > 0 then
		out[first] *= result.mul
	end
	return out
end

-- Die in Hand: one new face, different from every face of the old roll when there is one left (else from its first).
function Roll.reroll(rng: Rng.Rng, count: number, old: { number }): number
	local free: { number } = {}
	for i = 1, count do
		if not table.find(old, i) then
			table.insert(free, i)
		end
	end
	if #free == 0 then
		local first = old[1] or 1
		if count <= 1 then
			return first
		end
		local face = rng:int(1, count - 1)
		return if face >= first then face + 1 else face
	end
	return free[rng:int(1, #free)]
end

-- The index of a face name in a face list (Coin, Loaded Dice and Sure Fate keep names).
function Roll.indexOf(names: { string }, name: string?): number?
	if name == nil then
		return nil
	end
	return table.find(names, name)
end

-- Cooldown charges (Roll after Roll; any skill with behaviour cdCharges) -------------------------------------------
-- `stored` charges ready; one charge comes back every `cooldown` s, one at a time; `readyAt` = when the next one does
-- (0 = all full). The skill is castable while stored > 0; SkillService keeps its cooldown sweep at nextReady.
export type Charges = { stored: number, readyAt: number }

function Roll.newCharges(max: number): Charges
	return { stored = math.max(1, max), readyAt = 0 }
end

-- Charges that came back by `now` (mutates), capped at max (a lost node drops the extra).
function Roll.chargesNow(state: Charges, now: number, cooldown: number, max: number): number
	if state.stored >= max then
		state.stored = max
		state.readyAt = 0
		return max
	end
	while state.readyAt > 0 and now >= state.readyAt and state.stored < max do
		state.stored += 1
		state.readyAt = if state.stored < max then state.readyAt + math.max(0.05, cooldown) else 0
	end
	if state.stored < max and state.readyAt == 0 then
		state.readyAt = now + math.max(0.05, cooldown) -- a state that lost its timer starts one
	end
	return state.stored
end

-- Spends one charge at `now`: false when none is ready. Starts the timer when it was full.
function Roll.chargeCast(state: Charges, now: number, cooldown: number, max: number): boolean
	if Roll.chargesNow(state, now, cooldown, max) <= 0 then
		return false
	end
	state.stored -= 1
	if state.readyAt == 0 then
		state.readyAt = now + math.max(0.05, cooldown)
	end
	return true
end

-- One charge back at once (a refunded cast): the timer stops when full.
function Roll.chargeRefund(state: Charges, max: number)
	state.stored = math.min(max, state.stored + 1)
	if state.stored >= max then
		state.readyAt = 0
	end
end

-- A running timer shortened by `seconds` (SkillService.ReduceCooldown), never before `now`.
function Roll.chargeReduce(state: Charges, now: number, seconds: number)
	if state.readyAt > 0 and seconds > 0 then
		state.readyAt = math.max(now, state.readyAt - seconds)
	end
end

-- The time the skill can be cast again: now while a charge is ready, else when the next one comes back.
function Roll.nextReady(state: Charges, now: number): number
	if state.stored > 0 then
		return now
	end
	return state.readyAt
end

-- The client's count of a published charge state (SkillService: n stored at publishing, the next back at `at`, one
-- more every `cd` s) at `now`.
function Roll.chargesShown(n: number, max: number, at: number, cd: number, now: number): number
	if n >= max or at <= 0 or now < at then
		return math.min(n, max)
	end
	return math.min(max, n + 1 + math.floor((now - at) / math.max(0.05, cd)))
end

return Roll
