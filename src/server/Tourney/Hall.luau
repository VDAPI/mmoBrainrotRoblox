--!strict
-- The Champion's Tournament Hall of Fame (S130, DESIGN-17 §8): the champions of every bracket, newest first, in the
-- DataStore Config.Tourney.hallStore under the key "champions" ({ [bracket] = { Entry } }). 2026-12-15 turniej_wdr
-- (audit P6, the full history): up to Data/Arena.TOURNEY.hallKeep a bracket (was hallWeeks = 4), with the finalist,
-- the final's score, the players at the start, the level range of a merged group (the same entry stands in each of
-- its brackets), the character key and the champion's title count (Logic/Tourney.titleCount); the city board and
-- the window's short list show the last hallWeeks (`Hall.recent`). Market/KeyStore keeps it in memory without DataStore
-- access (Studio: the mock, this server only); every DataStore call goes through KeyStore (Retry.call, pcall). `add` is
-- idempotent: a tournament id already in a bracket's list is not added again. The city board and the statues
-- (TourneyService -> parts tagged "TourneyFameBoard" / "TourneyFamePlinth") and the arena window read `read()`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Config = require(ReplicatedStorage.Shared.Config)
local KeyStore = require(script.Parent.Parent.Market.KeyStore)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)

export type Entry = {
	id: string,
	name: string,
	class: string,
	userId: number,
	guild: string?,
	key: string?, -- the character key "<userId>_<slot>" (older rows: none)
	range: string?, -- a merged group's level range ("20–59"); nil = the bracket's own
	fin: string?, -- the finalist's name
	finClass: string?,
	score: string?, -- the final's rounds, the champion's first ("2:1")
	n: number?, -- players at the start
	wins: number?, -- the champion's titles with this one
}
export type Champions = { [string]: { Entry } }

local KEY = "champions"

local Hall = {}

local store: KeyStore.KeyStore? = nil
local cache: Champions? = nil
local cachedAt = -math.huge

-- TourneyService.Init hands in the DataStore access check (DataService.HasDataStoreAccess).
function Hall.init(hasAccess: () -> boolean)
	store = KeyStore.new(Config.Tourney.hallStore, hasAccess)
end

local function need(): KeyStore.KeyStore
	local s = store
	if not s then
		error("Tourney/Hall: init first")
	end
	return s
end

-- A clean copy of a stored value (unknown brackets and malformed rows dropped).
local function clean(value: any): Champions
	local out: Champions = {}
	if type(value) ~= "table" then
		return out
	end
	for _, b in Arena.BRACKETS do
		local list = value[b.id]
		local rows: { Entry } = {}
		if type(list) == "table" then
			for _, row in list do
				if type(row) == "table" and type(row.id) == "string" and type(row.name) == "string" then
					local function str(v: any): string?
						return if type(v) == "string" and #v <= 40 then v else nil
					end
					table.insert(rows, {
						id = row.id,
						name = row.name,
						class = if type(row.class) == "string" then row.class else "warrior",
						userId = tonumber(row.userId) or 0,
						guild = str(row.guild),
						key = str(row.key),
						range = str(row.range),
						fin = str(row.fin),
						finClass = str(row.finClass),
						score = str(row.score),
						n = tonumber(row.n),
						wins = tonumber(row.wins),
					})
				end
			end
		end
		out[b.id] = rows
	end
	return out
end

-- The champions (read at most every Config.Tourney.hallRefresh s unless `force`); the last good read when the store
-- fails, an empty table before the first one. Yields.
function Hall.read(now: number, force: boolean?): Champions
	if cache and not force and now - cachedAt < Config.Tourney.hallRefresh then
		return cache
	end
	local ok, value = need():get(KEY)
	cachedAt = now
	if ok then
		cache = clean(value)
	end
	return cache or clean(nil)
end

-- The cached champions without a store read (nil before the first read).
function Hall.peek(): Champions?
	return cache
end

-- The last `n` champions of every bracket (default Data/Arena.TOURNEY.hallWeeks): the city board, the window.
function Hall.recent(champions: Champions, n: number?): Champions
	local keep = n or Arena.TOURNEY.hallWeeks
	local out: Champions = {}
	for bracket, list in champions do
		out[bracket] = table.move(list, 1, math.min(#list, keep), 1, {})
	end
	return out
end

-- Adds a champion to each bracket of `brackets` (a merged group stands in all of them; newest first, at most
-- hallKeep a bracket) with its title count. Yields. True when stored (or already there).
function Hall.add(brackets: { string }, entry: Entry): boolean
	local ok, stored, err = need():update(KEY, function(current: any?): (any?, string?)
		local all = clean(current)
		local row = table.clone(entry)
		row.wins = Tourney.titleCount(all :: any, row :: any)
		local added = false
		for _, bracket in brackets do
			local list = all[bracket]
			if list ~= nil then
				local exists = false
				for _, old in list do
					if old.id == entry.id then
						exists = true
					end
				end
				if not exists then
					table.insert(list, 1, table.clone(row))
					while #list > Arena.TOURNEY.hallKeep do
						table.remove(list)
					end
					added = true
				end
			end
		end
		if not added then
			return nil, "exists"
		end
		return all, nil
	end)
	if ok then
		cache = clean(stored)
		return true
	end
	return err == "exists"
end

return Hall
