--!strict
-- The guild board (2026-12-15, audyt-spolecznosc members P1): the guilds that take new members, for players without a
-- guild. One MemoryStore SortedMap Config.GuildRecruit.boardMap, guildId -> a small entry (name, tag, banner, level,
-- members, online, mode, minimum level, the ad line), sorted by guild level and size and kept Config.GuildRecruit
-- .boardTtl (a guild nobody plays drops off by itself; every change and the presence loop rewrite it). Reads are cached
-- per server Config.GuildRecruit.boardRead. Best effort (pcall): without MemoryStore (Studio) the board is this server's
-- memory.

local MemoryStoreService = game:GetService("MemoryStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Log = require(ReplicatedStorage.Shared.Util.Log)

local log = Log.new("GuildBoard")

local R = Config.GuildRecruit

-- What a row of the board shows (short keys: the MemoryStore entry and the client payload are the same table).
export type Entry = {
	id: string,
	n: string, -- name
	g: string, -- tag
	e: string, -- banner emblem id
	c: string, -- banner colour id
	lv: number, -- guild level
	m: number, -- members
	x: number, -- member limit
	on: number?, -- online now (when the writing server knew)
	r: string, -- "open" | "ask"
	ml: number, -- minimum character level
	ad: string,
}

local Board = {}

local map: MemoryStoreSortedMap? = nil
local memory: { [string]: Entry } = {} -- Studio / no MemoryStore
local cached: { Entry }? = nil
local cachedAt = -math.huge
local warned = false

local function warnOnce(err: any)
	if not warned then
		warned = true
		log:warn("MemoryStore unavailable (%s): the guild board stays on this server", tostring(err))
	end
end

function Board.init()
	if RunService:IsStudio() then
		return
	end
	local ok, result = pcall(function()
		return MemoryStoreService:GetSortedMap(R.boardMap)
	end)
	if ok then
		map = result
	else
		warnOnce(result)
	end
end

local function sortKey(entry: Entry): number
	return entry.lv * 1000 + entry.m
end

-- Writes (or refreshes) a guild's entry. Yields.
function Board.write(entry: Entry)
	memory[entry.id] = entry
	local m = map
	if not m then
		return
	end
	local ok, err = pcall(function()
		m:SetAsync(entry.id, entry, R.boardTtl, sortKey(entry))
	end)
	if not ok then
		warnOnce(err)
	end
end

-- Takes a guild off the board (closed, disbanded). Yields.
function Board.remove(guildId: string)
	memory[guildId] = nil
	if cached then
		for i, entry in cached do
			if entry.id == guildId then
				table.remove(cached, i)
				break
			end
		end
	end
	local m = map
	if not m then
		return
	end
	local ok, err = pcall(function()
		m:RemoveAsync(guildId)
	end)
	if not ok then
		warnOnce(err)
	end
end

-- The board, best guilds first (cached per server). Yields at most once per Config.GuildRecruit.boardRead.
function Board.read(): { Entry }
	local now = os.clock()
	if cached and now - cachedAt < R.boardRead then
		return cached
	end
	cachedAt = now
	local list: { Entry } = {}
	local m = map
	local ok, result = false, nil
	if m then
		ok, result = pcall(function()
			return m:GetRangeAsync(Enum.SortDirection.Descending, R.boardSize)
		end)
		if not ok then
			warnOnce(result)
		end
	end
	if ok and type(result) == "table" then
		for _, item in result do
			local value = type(item) == "table" and item.value
			if type(value) == "table" and type(value.id) == "string" then
				table.insert(list, value :: Entry)
			end
		end
	else
		for _, entry in memory do
			table.insert(list, entry)
		end
		table.sort(list, function(a, b)
			return sortKey(a) > sortKey(b)
		end)
	end
	cached = list
	return list
end

return Board
