--!strict
-- The looks of the champions for their statues on the Champions' Square (2026-12-15 plac_czempionow, audit arena_wyglad
-- P7, owner: the real champions in their outfit, frozen at the end of the season). One DataStore (Config.Arena.
-- statueStore, Market/KeyStore: in memory without DataStore access) keyed by Logic/StatueLook.arenaKey (a character's
-- last look in a ranked 1 vs 1 match of a season: the season's record names the winner when it closes) and
-- StatueLook.tourneyKey (a tournament champion's look on the final's day). ArenaService and TourneyService write and
-- read it; World/FameStatues builds the statue from the plinth's `Statue` attribute.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local KeyStore = require(script.Parent.Parent.Market.KeyStore)
local StatueLook = require(ReplicatedStorage.Shared.Logic.StatueLook)

local StatueLooks = {}

local store: KeyStore.KeyStore? = nil
-- what this server last wrote or read per key (a look never changes once its season or tournament is over); a key
-- without a look is read again next time (another server may still write it)
local known: { [string]: StatueLook.Look } = {}
local written: { [string]: string } = {}

-- ArenaService and TourneyService hand in the DataStore access check (DataService.HasDataStoreAccess); the first wins.
function StatueLooks.init(hasAccess: () -> boolean)
	if not store then
		store = KeyStore.new(Config.Arena.statueStore, hasAccess)
	end
end

-- A short text of a look for "has it changed" (the same table gives the same text).
local function textOf(look: StatueLook.Look): string
	local parts = { look.c, look.o or "", look.d or "", look.w or "", look.h or "" }
	local keys = {}
	for key in look.l do
		table.insert(keys, key)
	end
	table.sort(keys)
	for _, key in keys do
		table.insert(parts, `{key}={look.l[key]}`)
	end
	return table.concat(parts, ";")
end

-- Stores `look` under `key` unless this server wrote the same one already. Yields; true when stored or unchanged.
function StatueLooks.remember(key: string, look: StatueLook.Look?): boolean
	local s = store
	if not s or not look then
		return false
	end
	local text = textOf(look)
	if written[key] == text then
		return true
	end
	local ok = s:update(key, function(): (any?, string?)
		return look, nil
	end)
	if ok then
		written[key] = text
		known[key] = look
	end
	return ok
end

-- The look stored under `key` (nil when there is none or the store failed). Yields on the first read of a key.
function StatueLooks.get(key: string): StatueLook.Look?
	local cached = known[key]
	if cached then
		return cached
	end
	local s = store
	if not s then
		return nil
	end
	local ok, value = s:get(key)
	if not ok then
		return nil -- try again next time
	end
	local look = StatueLook.clean(value)
	if look then
		known[key] = look
	end
	return look
end

return StatueLooks
