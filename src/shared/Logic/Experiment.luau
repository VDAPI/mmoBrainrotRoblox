--!strict
-- alchemia: kociol (2026-12-15): the rules of the Cauldron of Experiments (Data/Experiments), pure. The server
-- (ExperimentService) and the windows (UI/Screens/CauldronWindow) use the same functions.
--   * a brew is 2-3 different ingredients (Data/Experiments.INGREDIENT_TYPES), one of each; the set, in any order,
--     finds the recipe (Experiment.match);
--   * the character's state `character.cauldron` (Experiment.State): found pages (recipe id -> UTC day), the active
--     Strange Potion effects (effect id -> Clock time of the end; "murky" for the fumes of a miss), the UTC day of the
--     first brew (`since`, 0 = never) and the number of brews; Experiment.sanitize brings any saved value to this shape;
--   * the Book of Alchemy: every page shows its first hint, `HINTS_AT_START` + one more page per UTC day since the
--     first brew shows its second hint (the lowest undiscovered pages first, Experiment.deepHints);
--   * effects of one `group` replace each other (giant / shrink); drinking the same potion again starts its time anew
--     (never shorter than what is left).

local Experiments = require("../Data/Experiments")
local Items = require("../Data/Items")

local Experiment = {}

export type State = {
	found: { [string]: number },
	fx: { [string]: number },
	since: number,
	brews: number,
}

export type Page = {
	id: string,
	found: boolean,
	hint: number, -- 1 or 2: the deepest hint shown (found pages: 2)
	fresh: boolean, -- the second hint came today
}

Experiment.MURKY = "murky"

function Experiment.newState(): State
	return { found = {}, fx = {}, since = 0, brews = 0 }
end

-- Any saved value (nil, an old or broken table) as a clean State: unknown recipes and effects dropped, numbers only.
function Experiment.sanitize(raw: any): State
	local out = Experiment.newState()
	if type(raw) ~= "table" then
		return out
	end
	if type(raw.found) == "table" then
		for id, day in raw.found do
			if type(id) == "string" and Experiments.get(id) then
				out.found[id] = if type(day) == "number" and day == day then math.max(0, math.floor(day)) else 0
			end
		end
	end
	if type(raw.fx) == "table" then
		for id, untilTs in raw.fx do
			if
				type(id) == "string"
				and (id == Experiment.MURKY or Experiments.get(id) ~= nil)
				and type(untilTs) == "number"
				and untilTs == untilTs
			then
				out.fx[id] = untilTs
			end
		end
	end
	if type(raw.since) == "number" and raw.since == raw.since and raw.since > 0 then
		out.since = math.floor(raw.since)
	end
	if type(raw.brews) == "number" and raw.brews == raw.brews and raw.brews > 0 then
		out.brews = math.floor(raw.brews)
	end
	return out
end

-- Whether an item id may go into the cauldron.
function Experiment.isIngredient(itemId: string): boolean
	local def = Items.get(itemId)
	return def ~= nil and def.category == "material" and Experiments.INGREDIENT_TYPES[def.type] == true
end

-- The order-free key of a set of item ids.
function Experiment.key(ids: { string }): string
	local sorted = table.clone(ids)
	table.sort(sorted)
	return table.concat(sorted, "+")
end

local byKey: { [string]: Experiments.Recipe } = {}
for _, recipe in Experiments.list do
	local key = Experiment.key(recipe.ingredients)
	assert(byKey[key] == nil, `Experiment: recipes {recipe.id} and {(byKey[key] or recipe).id} share one set`)
	byKey[key] = recipe
end

-- A list the player put in: 2-3 strings, no duplicates, every one an ingredient. nil = fine, else the Locale key why.
function Experiment.check(ids: any): string?
	if type(ids) ~= "table" then
		return "error.badRequest"
	end
	local n = 0
	local seen: { [string]: boolean } = {}
	for i, id in ids do
		if type(i) ~= "number" or type(id) ~= "string" or seen[id] then
			return "error.badRequest"
		end
		seen[id] = true
		n += 1
		if not Experiment.isIngredient(id) then
			return "cauldron.error.notIngredient"
		end
	end
	if n ~= #ids then
		return "error.badRequest"
	end
	if n < Experiments.MIN_INGREDIENTS or n > Experiments.MAX_INGREDIENTS then
		return "cauldron.error.count"
	end
	return nil
end

-- The recipe the set makes, nil for a miss.
function Experiment.match(ids: { string }): Experiments.Recipe?
	return byKey[Experiment.key(ids)]
end

-- Gold a brew costs at `level`.
function Experiment.goldCost(level: number): number
	return Experiments.GOLD_PER_LEVEL * math.max(1, math.floor(level))
end

local function hexToRgb(hex: string): (number, number, number)
	local h = string.gsub(hex, "#", "")
	local r = tonumber(string.sub(h, 1, 2), 16) or 128
	local g = tonumber(string.sub(h, 3, 4), 16) or 128
	local b = tonumber(string.sub(h, 5, 6), 16) or 128
	return r, g, b
end

local function rgbToHex(r: number, g: number, b: number): string
	local function c(v: number): number
		return math.clamp(math.floor(v + 0.5), 0, 255)
	end
	return string.format("#%02X%02X%02X", c(r), c(g), c(b))
end

-- The liquid's colour and the smoke's colour of a brew: the average of the ingredients' colours (their icon colour),
-- and the same a little lighter for the smoke.
function Experiment.mixColors(ids: { string }): (string, string)
	local r, g, b, n = 0, 0, 0, 0
	for _, id in ids do
		local def = Items.get(id)
		if def then
			local cr, cg, cb = hexToRgb(def.icon.color)
			r += cr
			g += cg
			b += cb
			n += 1
		end
	end
	if n == 0 then
		return Experiments.MURKY_COLOR, Experiments.MURKY_COLOR2
	end
	r, g, b = r / n, g / n, b / n
	return rgbToHex(r, g, b), rgbToHex(r + (255 - r) * 0.35, g + (255 - g) * 0.35, b + (255 - b) * 0.35)
end

function Experiment.foundCount(state: State): number
	local n = 0
	for _ in state.found do
		n += 1
	end
	return n
end

-- How many pages show their second hint on UTC day `today` (0 before the first brew).
function Experiment.deepCount(state: State, today: number): number
	if state.since <= 0 then
		return 0
	end
	return math.max(0, today - state.since) + Experiments.HINTS_AT_START
end

-- The recipes in the book's order: by level, then by id.
local ordered: { Experiments.Recipe } = table.clone(Experiments.list)
table.sort(ordered, function(a, b): boolean
	if a.level ~= b.level then
		return a.level < b.level
	end
	return a.id < b.id
end)
Experiment.ORDER = table.freeze(ordered)

-- The undiscovered pages that show their second hint today (the lowest first) and the one that got it today.
function Experiment.deepHints(state: State, today: number): ({ [string]: boolean }, string?)
	local n = Experiment.deepCount(state, today)
	local out: { [string]: boolean } = {}
	local last: string? = nil
	local given = 0
	for _, recipe in ordered do
		if given >= n then
			break
		end
		if state.found[recipe.id] == nil then
			out[recipe.id] = true
			given += 1
			last = recipe.id
		end
	end
	-- the newest hint is the n-th one, only when the day added one (not on the first day's starting hints alone)
	local fresh = if n > Experiments.HINTS_AT_START and given == n then last else nil
	return out, fresh
end

-- Every page of the book, in order.
function Experiment.pages(state: State, today: number): { Page }
	local deep, fresh = Experiment.deepHints(state, today)
	local out: { Page } = {}
	for _, recipe in ordered do
		local found = state.found[recipe.id] ~= nil
		table.insert(out, {
			id = recipe.id,
			found = found,
			hint = if found or deep[recipe.id] then 2 else 1,
			fresh = fresh == recipe.id,
		})
	end
	return out
end

-- Effects ---------------------------------------------------------------------------------------------------------

function Experiment.isActive(state: State?, id: string, now: number): boolean
	local untilTs = if state then state.fx[id] else nil
	return untilTs ~= nil and untilTs > now
end

-- Active effect ids, sorted.
function Experiment.active(state: State?, now: number): { string }
	local out: { string } = {}
	if state then
		for id, untilTs in state.fx do
			if untilTs > now then
				table.insert(out, id)
			end
		end
	end
	table.sort(out)
	return out
end

-- The effects after drinking `recipe` (or the murky fumes, recipe nil) at `now`: a new table, expired ones dropped, the
-- other effect of the same group gone.
function Experiment.drink(fx: { [string]: number }, recipe: Experiments.Recipe?, now: number): { [string]: number }
	local out: { [string]: number } = {}
	for id, untilTs in fx do
		if untilTs > now then
			out[id] = untilTs
		end
	end
	local id = if recipe then recipe.id else Experiment.MURKY
	local seconds = if recipe then recipe.minutes * 60 else Experiments.MURKY_SECONDS
	if recipe and recipe.group then
		for other in out do
			local def = Experiments.get(other)
			if other ~= id and def and def.group == recipe.group then
				out[other] = nil
			end
		end
	end
	out[id] = math.max(out[id] or 0, now + seconds)
	return out
end

-- The look of an active effect id.
function Experiment.lookOf(id: string): Experiments.Look?
	if id == Experiment.MURKY then
		return Experiments.MURKY_LOOK
	end
	local recipe = Experiments.get(id)
	return if recipe then recipe.look else nil
end

-- The drawn size of the active effects (1 = none); `allowed` false (arena, PvP, a duel, riding) = 1.
function Experiment.scaleOf(state: State?, now: number, allowed: boolean): number
	if not allowed then
		return 1
	end
	for _, id in Experiment.active(state, now) do
		local look = Experiment.lookOf(id)
		if look and look.scale then
			return look.scale
		end
	end
	return 1
end

-- Where a size change is never drawn: the arena (the city's ring or a match), PvP switched on or in a PvP fight, a
-- duel, the tournament, a mount.
export type SizeContext = {
	pvp: boolean?,
	arena: boolean?,
	duel: boolean?,
	fight: boolean?,
	riding: boolean?,
}
function Experiment.sizeAllowed(ctx: SizeContext): boolean
	return not (ctx.pvp or ctx.arena or ctx.duel or ctx.fight or ctx.riding)
end

-- The ghost transparency of the active effects (0 = none; the strongest wins).
function Experiment.ghostOf(state: State?, now: number): number
	local best = 0
	for _, id in Experiment.active(state, now) do
		local look = Experiment.lookOf(id)
		if look and look.ghost and look.ghost > best then
			best = look.ghost
		end
	end
	return best
end

-- A key of what the server draws on the character (looks and size): rebuild only when it changes.
function Experiment.lookKey(state: State?, now: number, scale: number): string
	local ids = Experiment.active(state, now)
	local drawn: { string } = {}
	for _, id in ids do
		if Experiment.lookOf(id) then
			table.insert(drawn, id)
		end
	end
	return `{table.concat(drawn, ",")}|{scale}`
end

-- Gatherer's Draught: whether gathering number `n` (counted from 1 while the potion works) gives the bonus.
function Experiment.gatherBonus(n: number): number
	return if n > 0 and n % Experiments.GATHER_EVERY == 0 then Experiments.GATHER_BONUS else 0
end

return Experiment
