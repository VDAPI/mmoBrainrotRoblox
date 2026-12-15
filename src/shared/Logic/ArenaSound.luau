--!strict
-- 2026-12-15 arena_bryla (audit arena_wyglad P5): the sounds of an arena match from the match snapshot the player gets
-- (state arenaLive.match, Arena/Match snapshot): a horn when a round's fight begins, the crowd's cheer when the match is
-- decided (for the winners and for the spectators; the losers hear the crowd only), and how loud the crowd round the
-- sand is in each phase. Controllers/ArenaSoundController plays them (Data/Sfx ui.arena.*, the Ambience crowd loop).
-- Pure.

export type Snapshot = {
	id: string?,
	phase: string?,
	round: number?,
	side: number?, -- 0 = a spectator
	winner: number?, -- nil = not decided, 0 = no winner
}

local ArenaSound = {}

-- The crowd loop's share of its full volume per phase of the match (none: no match).
ArenaSound.CROWD = table.freeze({
	waiting = 0.35,
	countdown = 0.6,
	fight = 1,
	between = 0.75,
	done = 0.85,
})

local function same(a: Snapshot?, b: Snapshot): boolean
	return a ~= nil and a.id == b.id
end

-- The one-shot cues between two snapshots of the same player: "horn" (a round's fight begins), "cheer" (the match is
-- decided with a winner and this player won it or watches it). In the order they play.
function ArenaSound.cues(prev: Snapshot?, now: Snapshot?): { string }
	local out: { string } = {}
	if not now then
		return out
	end
	local before = if same(prev, now) then prev else nil
	if now.phase == "fight" and (before == nil or before.phase ~= "fight" or before.round ~= now.round) then
		table.insert(out, "horn")
	end
	local winner = now.winner
	if winner ~= nil and winner ~= 0 and (before == nil or before.winner == nil) then
		local side = now.side or 0
		if side == 0 or side == winner then
			table.insert(out, "cheer")
		end
	end
	return out
end

-- The crowd's level (0..1) for a snapshot (0 without a match).
function ArenaSound.crowd(now: Snapshot?): number
	if not now or type(now.phase) ~= "string" then
		return 0
	end
	return ArenaSound.CROWD[now.phase] or 0
end

-- The Sfx key of a cue.
function ArenaSound.key(cue: string): string
	return `ui.arena.{cue}`
end

return ArenaSound
