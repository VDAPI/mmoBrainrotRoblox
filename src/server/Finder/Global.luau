--!strict
-- Audit 2026-12-15 (owner: the board spans every server): the party finder board's shared store. One MemoryStore
-- sorted map (Config.PartyFinder.globalMap), one entry per leader `{jobId}|{userId}` = { j = jobId, d = the encoded
-- listing (Logic/PartyFinder.encode) }, sort key = when it ends. Each world server writes its own listings (SetAsync
-- with Config.PartyFinder.globalTtl, so a crashed server's entries vanish) and reads the newest globalCount entries
-- every globalEvery s (PartyFinderService). Best effort, like Friends/Presence: a failed call leaves the board on this
-- server only. In Studio, on an arena / tournament server and on a private server nothing is shared ("this server").

local MemoryStoreService = game:GetService("MemoryStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local Presence = require(script.Parent.Parent.Friends.Presence)
local Retry = require(script.Parent.Parent.Market.Retry)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)

local log = Log.new("FinderGlobal")

local CFG = Config.PartyFinder

local Global = {}

-- This server in the entries (the same id the friends' presence uses).
Global.JobId = Presence.JobId

export type Item = { job: string, data: any }

local map: MemoryStoreSortedMap? = nil
local tried = false
local warned: { [string]: boolean } = {}

local function warnOnce(what: string, err: any)
	if not warned[what] then
		warned[what] = true
		log:warn("%s failed (%s): the party finder stays on this server", what, tostring(err))
	end
end

-- Whether this server shares its board (a public world server outside Studio).
function Global.shared(): boolean
	return not RunService:IsStudio() and game.PrivateServerId == "" and ServerMode.isWorld()
end

local function open(): MemoryStoreSortedMap?
	if tried then
		return map
	end
	tried = true
	if not Global.shared() then
		return nil
	end
	local ok, result = pcall(function()
		return MemoryStoreService:GetSortedMap(CFG.globalMap)
	end)
	if ok then
		map = result
	else
		warnOnce("GetSortedMap", result)
	end
	return map
end

local function key(userId: number): string
	return `{Global.JobId}|{userId}`
end

-- Writes (or refreshes) a leader's listing. Yields. Returns ok.
function Global.write(userId: number, encoded: { [string]: any }, endsAt: number): boolean
	local m = open()
	if not m then
		return false
	end
	local ok, err = Retry.call("Finder.Set", function()
		m:SetAsync(key(userId), { j = Global.JobId, d = encoded }, CFG.globalTtl, math.floor(endsAt))
	end)
	if not ok then
		warnOnce("SetAsync", err)
	end
	return ok
end

-- Drops a leader's listing. Yields.
function Global.remove(userId: number): boolean
	local m = open()
	if not m then
		return false
	end
	local ok, err = Retry.call("Finder.Remove", function()
		m:RemoveAsync(key(userId))
	end)
	if not ok then
		warnOnce("RemoveAsync", err)
	end
	return ok
end

-- The newest entries of every server (this one's too: the caller skips them). Yields. nil on a failure.
function Global.read(): { Item }?
	local m = open()
	if not m then
		return nil
	end
	local ok, result = pcall(function()
		return m:GetRangeAsync(Enum.SortDirection.Descending, CFG.globalCount)
	end)
	if not ok or type(result) ~= "table" then
		warnOnce("GetRangeAsync", result)
		return nil
	end
	local out: { Item } = {}
	for _, entry in result :: { any } do
		local value = if type(entry) == "table" then entry.value else nil
		if type(value) == "table" and type(value.j) == "string" then
			table.insert(out, { job = value.j, data = value.d })
		end
	end
	return out
end

return Global
