--!strict
-- The end of an arena match (audit arena_mecz P1, P2, P4; owner 2026-12-15 "akceptuję wszystkie zmiany"), pure:
--   * view(match): the "Match over" card (Hud/ArenaResult) from the match branch arenaLive.match: the outcome, the
--     score with one dot per round, the rating before -> after with the tier and the way to the next one, the tokens
--     with the day's bonus, whether "Again" is offered (not after a tournament match);
--   * canSurrender: "Surrender" opens at Data/Arena.SURRENDER.after s of a round's fight (a loss without tokens, like
--     leaving: ArenaService); the server and the panel's flag use the same rule.

local Arena = require("../Data/Arena")
local ArenaRules = require("./ArenaRules")

export type Outcome = "win" | "loss" | "draw"

export type Rating = {
	before: number,
	after: number,
	delta: number,
	rated: boolean,
	tier: string,
	nextTier: string?,
	missing: number, -- points to the next tier (0 at the top)
	share: number, -- 0..1 of the way from this tier's floor to the next one's
}

export type View = {
	outcome: Outcome,
	mine: number, -- own round wins
	theirs: number, -- the best other side's round wins
	dots: { Outcome }, -- one per decided round, from the own side
	rival: string, -- the other side's names
	rating: Rating?,
	tokens: number?,
	bonus: number?, -- the day's multiplier when the tokens carry it
	reason: string?, -- the tokens' reason key (left, capped, same opponent)
	again: boolean,
}

local ArenaEnd = {}

local function tierFloor(id: string): number
	for _, tier in Arena.TIERS do
		if tier.id == id then
			return tier.min
		end
	end
	return 0
end

-- The tier of a rating, the next one, the points missing to it and the share of the way there (1 at the top).
function ArenaEnd.tierWay(rating: number): (string, string?, number, number)
	local tier = ArenaRules.tierOf(rating)
	local nextTier, missing = ArenaRules.tierProgress(rating)
	if not nextTier then
		return tier, nil, 0, 1
	end
	local from, to = tierFloor(tier), tierFloor(nextTier)
	local share = if to > from then math.clamp((rating - from) / (to - from), 0, 1) else 1
	return tier, nextTier, missing, share
end

-- The outcome for the own side: the decided winner (0 = a draw), else the score; a surrender is always a loss.
function ArenaEnd.outcome(m: { [string]: any }): Outcome
	if m.quit == true then
		return "loss"
	end
	local side = tonumber(m.side) or 0
	local winner = tonumber(m.winner)
	if winner then
		return if winner == 0 then "draw" elseif winner == side then "win" else "loss"
	end
	local score = if type(m.score) == "table" then m.score else {}
	local mine = tonumber(score[side]) or 0
	local other = 0
	for s, n in score do
		if s ~= side then
			other = math.max(other, tonumber(n) or 0)
		end
	end
	return if mine > other then "win" elseif mine < other then "loss" else "draw"
end

-- The card of a finished match; nil while it runs, for a spectator (side 0) and after a tournament match (`again`
-- false: the bracket goes on, no card).
function ArenaEnd.view(m: any): View?
	if type(m) ~= "table" or m.phase ~= "done" or m.again ~= true then
		return nil
	end
	local side = tonumber(m.side) or 0
	if side == 0 then
		return nil
	end
	local score = if type(m.score) == "table" then m.score else {}
	local mine, theirs = tonumber(score[side]) or 0, 0
	for s, n in score do
		if s ~= side then
			theirs = math.max(theirs, tonumber(n) or 0)
		end
	end
	local dots: { Outcome } = {}
	if type(m.roundWins) == "table" then
		for _, w in m.roundWins do
			local n = tonumber(w) or 0
			table.insert(dots, if n == 0 then "draw" elseif n == side then "win" else "loss")
		end
	end
	local rivals: { string } = {}
	if type(m.names) == "table" then
		for s, list in m.names do
			if s ~= side and type(list) == "table" then
				for _, name in list do
					table.insert(rivals, tostring(name))
				end
			end
		end
	end
	local rating: Rating? = nil
	local r = m.rating
	if type(r) == "table" and type(r.before) == "number" and type(r.after) == "number" then
		local tier, nextTier, missing, share = ArenaEnd.tierWay(r.after)
		rating = {
			before = r.before,
			after = r.after,
			delta = tonumber(r.delta) or (r.after - r.before),
			rated = r.rated == true,
			tier = tier,
			nextTier = nextTier,
			missing = missing,
			share = share,
		}
	end
	local tokens = tonumber(m.tokens)
	local reason = if type(m.tokensReason) == "string" then m.tokensReason else nil
	local bonus: number? = nil
	if reason == "arena.tokens.bonus" then
		bonus = Arena.TOKENS.firstMul
		reason = nil -- the card says "daily bonus xN" itself
	end
	return {
		outcome = ArenaEnd.outcome(m),
		mine = mine,
		theirs = theirs,
		dots = dots,
		rival = table.concat(rivals, ", "),
		rating = rating,
		tokens = tokens,
		bonus = bonus,
		reason = reason,
		again = m.again == true,
	}
end

-- Why `Surrender` is closed now (nil = open): only in a round's fight, from SURRENDER.after s of it, once.
function ArenaEnd.canSurrender(phase: string?, fightAt: number?, now: number, quit: boolean?): string?
	if quit then
		return "arena.surrender.notNow"
	end
	if phase ~= "fight" or type(fightAt) ~= "number" then
		return "arena.surrender.notNow"
	end
	if now - fightAt < Arena.SURRENDER.after then
		return "arena.surrender.early"
	end
	return nil
end

-- The server time from which the flag shows (nil outside a fight).
function ArenaEnd.surrenderAt(fightAt: number?): number?
	return if type(fightAt) == "number" then fightAt + Arena.SURRENDER.after else nil
end

return ArenaEnd
