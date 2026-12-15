--!strict
-- The world boss gathering across servers (audit lochy R01 P1, Data/WorldBoss.gather), pure. WorldBossService runs it:
--   * from `before` s ahead of a real occurrence's start to the boss's leave (`open`) every public world server sends
--     `message` (its JobId, the occurrence, how many characters of the reward's level it holds, its free places) on
--     the topic every `every` s; every server keeps the others' last messages in a book (`accept`, keyed by JobId);
--   * "Join the fight": `pick` = the other server of the same occurrence with the most such characters, while it has
--     fewer than `cap` and a free place and more of them than this server; nil = stay here (go to the barrow);
--   * `worth` tells the client whether the button leads anywhere (the public branch's `gather`).
-- Times are os.time seconds of the sending server (the book forgets a message older than `stale` s).

local Data = require("../Data/WorldBoss")

export type Entry = {
	j: string, -- the server's JobId
	o: string, -- the occurrence id
	n: number, -- characters of the reward's level there
	f: number, -- free places there
	t: number, -- os.time of the message
}
export type Book = { [string]: Entry }
export type Occurrence = { id: string, startsAt: number, endsAt: number }

local G = Data.gather

local Gather = {}

Gather.Data = G

-- Whether the gathering of `occ` runs at `now` (from `before` s ahead of the start to the leave).
function Gather.open(occ: Occurrence, now: number): boolean
	return now >= occ.startsAt - G.before and now < occ.endsAt
end

-- The message of this server.
function Gather.message(jobId: string, occId: string, ready: number, free: number, t: number): Entry
	return { j = jobId, o = occId, n = math.max(0, math.floor(ready)), f = math.max(0, math.floor(free)), t = t }
end

-- Keeps a message from another server in `book` (anything malformed, this server's own and old ones are dropped).
-- Returns whether it was kept.
function Gather.accept(book: Book, data: any, selfJob: string, now: number): boolean
	if type(data) ~= "table" then
		return false
	end
	local j, o, n, f, t = data.j, data.o, data.n, data.f, data.t
	if type(j) ~= "string" or j == "" or j == selfJob or #j > 64 then
		return false
	end
	if type(o) ~= "string" or #o > 32 or type(n) ~= "number" or type(f) ~= "number" or type(t) ~= "number" then
		return false
	end
	if n ~= n or f ~= f or now - t > G.stale then
		return false
	end
	local old = book[j]
	if old and old.t > t then
		return false
	end
	book[j] = Gather.message(j, o, n, f, t)
	return true
end

-- Forgets the messages older than `stale` s.
function Gather.prune(book: Book, now: number)
	for j, entry in book do
		if now - entry.t > G.stale then
			book[j] = nil
		end
	end
end

-- The best other server of occurrence `occId`: fresh, under `cap`, with a free place; the most characters, then the
-- most free places, then the JobId (the same answer on every server). nil when none.
function Gather.best(book: Book, occId: string, now: number): Entry?
	local best: Entry? = nil
	for _, e in book do
		if e.o ~= occId or now - e.t > G.stale or e.n >= G.cap or e.f < 1 then
			continue
		end
		local b = best
		if b == nil or e.n > b.n or (e.n == b.n and e.f > b.f) or (e.n == b.n and e.f == b.f and e.j < b.j) then
			best = e
		end
	end
	return best
end

-- Whether moving from a server with `here` characters to one with `there` gathers more of them; a tie goes to the
-- server with the lower JobId (`selfJob` / `thereJob`), so two equal servers never trade players both ways.
function Gather.worth(here: number, there: number?, selfJob: string?, thereJob: string?): boolean
	if there == nil or there < 1 then
		return false
	end
	if there ~= here then
		return there > here
	end
	return selfJob ~= nil and thereJob ~= nil and thereJob < selfJob
end

-- The server "Join the fight" sends a player of this server (`selfJob`, `here` characters) to, or nil (stay here).
function Gather.pick(book: Book, occId: string, here: number, now: number, selfJob: string?): Entry?
	local best = Gather.best(book, occId, now)
	if best and Gather.worth(here, best.n, selfJob, best.j) then
		return best
	end
	return nil
end

-- After sending a player to `entry`'s server: counts him there at once (the next servers' choice spreads before
-- that server's own message comes back).
function Gather.sent(entry: Entry)
	entry.n += 1
	entry.f = math.max(0, entry.f - 1)
end

return Gather
