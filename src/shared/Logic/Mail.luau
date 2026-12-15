--!strict
-- Mail rules (DESIGN §18), pure so they run inside DataStore UpdateAsync callbacks. A mailbox belongs to
-- an account ("Mail_<userId>"); a parcel addressed to a character (`charId`) is only visible to it, one
-- without `charId` to every character of the account. Parcels expire after Market.Mail.lifetimeDays.

local Config = require("../Config")
local Cosmetics = require("../Data/Cosmetics")
local ItemEffects = require("./ItemEffects")
local Items = require("../Data/Items")
local Market = require("../Data/Market")
local Rarities = require("../Data/Rarities")
local TitleData = require("../Data/Titles")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

local Rules = Market.Mail

export type Parcel = {
	id: string,
	from: string, -- "system" | "auction" | "admin" | "player"
	fromName: string?,
	subjectKey: string,
	args: { [string]: any }?,
	gold: number,
	items: { ItemInstance },
	createdAt: number,
	expiresAt: number,
	charId: string?,
	shards: number?, -- S125: Dragon Shards for the account, system/admin parcels only
	timedTitle: { id: string, untilTs: number }?, -- S125: timed title (Data/Titles req.kind "timed") for `charId`
	once: string?, -- S128: an idempotency key: a second parcel with the same key is never added (Mail.add)
	tokens: number?, -- S129: Arena Tokens for `charId` (outside the weekly cap), system/admin parcels only
	cosmetics: { string }?, -- S129: Data/Cosmetics ids earned in the game (obtain ~= nil), system/admin parcels only
	-- S133: a letter from a player: the subject and the body after the Roblox text filter (never the raw text), the
	-- sender's account and character (for "Send back")
	subject: string?,
	body: string?,
	fromId: number?,
	fromChar: string?,
	-- S149c: the world boss reward of an absent winner (system only, with `charId`): the EXP and whether the named
	-- item came, applied once (`applied`) when that character's mailbox is next read (WorldBossService.ApplyPending)
	worldBoss: WorldBossPart?,
	-- owner 2026-10-31: the binding version (Data/Binding.VERSION) the parcel was sent under; without it the stacks go
	-- through Logic/Binding.migrateItem when claimed (sent before the binding rules)
	bv: number?,
}
export type WorldBossPart = { occ: string, exp: number, named: boolean, applied: boolean? }

-- S128: `sent` = the once keys of parcels added (key -> os.time it is forgotten), kept after the parcel is claimed
export type Box = { parcels: { [string]: Parcel }, sent: { [string]: number }? }

local Mail = {}

Mail.LIFETIME = Rules.lifetimeDays * 86400
-- S128: how long a once key is remembered (a season reward retried after a long absence still finds it)
Mail.ONCE_KEEP = 400 * 86400

function Mail.newBox(): Box
	return { parcels = {} }
end

-- Accepts nil/garbage from the store and returns a usable box.
-- Normalises a stored mailbox. S30: items of parcels sent before the new rarity ladder are upgraded
-- (Rarities.upgradeItem, idempotent; parcels live up to 30 days). S134g: Legendary and Mythic items get their skill
-- effects instead of the legendary / mythic lines (Logic/ItemEffects.migrateItem, idempotent, seeded by the uid) for
-- the class `classOf(parcel.charId)` gives (the addressee; nil = the item's own classes).
function Mail.box(value: any, classOf: ((charId: string?) -> string?)?): Box
	if type(value) == "table" and type(value.parcels) == "table" then
		if value.sent ~= nil and type(value.sent) ~= "table" then
			value.sent = nil
		end
		for _, parcel in value.parcels do
			if type(parcel) == "table" and type(parcel.items) == "table" then
				local charId = if type(parcel.charId) == "string" then parcel.charId else nil
				local classHint = if classOf then classOf(charId) else nil
				for _, item in parcel.items do
					if type(item) == "table" and type(item.id) == "string" then
						local def = Items.get(item.id)
						Rarities.upgradeItem(item, def)
						ItemEffects.migrateItem(item, def, classHint)
					end
				end
			end
		end
		return value
	end
	return Mail.newBox()
end

function Mail.count(box: Box): number
	local n = 0
	for _ in box.parcels do
		n += 1
	end
	return n
end

-- Removes expired parcels. Returns their ids.
function Mail.prune(box: Box, now: number): { string }
	local removed = {}
	for id, parcel in box.parcels do
		if parcel.expiresAt <= now then
			box.parcels[id] = nil
			table.insert(removed, id)
		end
	end
	if box.sent then
		for once, untilTs in box.sent do
			if type(untilTs) ~= "number" or untilTs <= now then
				box.sent[once] = nil
			end
		end
	end
	return removed
end

-- S128: a parcel with a `once` key already sent returns (true, nil) and adds nothing (the sender may retry safely).
function Mail.add(box: Box, parcel: Parcel, now: number): (boolean, string?)
	Mail.prune(box, now)
	if parcel.once ~= nil and box.sent and box.sent[parcel.once] then
		return true, nil
	end
	if #parcel.items > Rules.maxItemsPerParcel then
		return false, "mail.error.tooManyItems"
	end
	if parcel.gold < 0 or parcel.gold ~= math.floor(parcel.gold) then
		return false, "error.badRequest"
	end
	-- S125: shards and a timed title come only from the game (rankings, events) or an admin, never from a player
	if parcel.shards ~= nil then
		local n = parcel.shards
		if
			type(n) ~= "number"
			or n < 0
			or n ~= math.floor(n)
			or (parcel.from ~= "system" and parcel.from ~= "admin")
		then
			return false, "error.badRequest"
		end
	end
	if parcel.timedTitle ~= nil then
		local t = parcel.timedTitle
		local def = if type(t) == "table" and type(t.id) == "string" then TitleData.get(t.id) else nil
		if
			not def
			or def.req.kind ~= "timed"
			or type(t.untilTs) ~= "number"
			or parcel.charId == nil
			or (parcel.from ~= "system" and parcel.from ~= "admin")
		then
			return false, "error.badRequest"
		end
	end
	-- S129: Arena Tokens and cosmetics earned in events (Blood Moon, S130 tournament); a cosmetic must be one that is
	-- never sold (obtain), so mail can never hand out a shop item
	if parcel.tokens ~= nil then
		local n = parcel.tokens
		if
			type(n) ~= "number"
			or n < 0
			or n ~= math.floor(n)
			or parcel.charId == nil
			or (parcel.from ~= "system" and parcel.from ~= "admin")
		then
			return false, "error.badRequest"
		end
	end
	if parcel.cosmetics ~= nil then
		local list = parcel.cosmetics
		if type(list) ~= "table" or (parcel.from ~= "system" and parcel.from ~= "admin") then
			return false, "error.badRequest"
		end
		for _, id in list do
			local def = if type(id) == "string" then Cosmetics.get(id) else nil
			if not def or def.obtain == nil then
				return false, "error.badRequest"
			end
		end
	end
	-- S133: text only in a letter from a player, within the letter limits (the server filtered it before)
	if parcel.subject ~= nil or parcel.body ~= nil or parcel.from == "player" then
		local subject, body = parcel.subject or "", parcel.body or ""
		local subjectLength = if type(subject) == "string" then utf8.len(subject) else nil
		local bodyLength = if type(body) == "string" then utf8.len(body) else nil
		if
			parcel.from ~= "player"
			or type(parcel.fromId) ~= "number"
			or subjectLength == nil
			or bodyLength == nil
			or subjectLength > Config.PlayerMail.subjectMax
			or bodyLength > Config.PlayerMail.bodyMax
			or #parcel.items > Config.PlayerMail.maxItems
		then
			return false, "error.badRequest"
		end
	end
<<<<<<< HEAD
	-- 2026-12-15: the 100-parcel limit stops only letters from players; parcels from the game, the auction and an
	-- admin always fit up to the hard cap, so a sale's gold or an unsold item is never lost to a full box
	local cap = if parcel.from == "player" then Rules.maxParcels else Rules.maxParcelsGame
	if Mail.count(box) >= cap then
=======
	if Mail.count(box) >= Rules.maxParcels then
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		return false, "mail.error.full"
	end
	box.parcels[parcel.id] = parcel
	if parcel.once ~= nil then
		local sent = box.sent or {}
		sent[parcel.once] = now + Mail.ONCE_KEEP
		box.sent = sent
	end
	return true, nil
end

-- S125: nothing to take: no gold, items, shards or title (S129: tokens, cosmetics).
function Mail.isEmpty(parcel: Parcel): boolean
	return parcel.gold <= 0
		and #parcel.items == 0
		and (parcel.shards or 0) <= 0
		and parcel.timedTitle == nil
		and (parcel.tokens or 0) <= 0
		and (parcel.cosmetics == nil or #parcel.cosmetics == 0)
end

-- S133: a letter from a player with gold or items may be sent back to its sender (free of postage).
function Mail.returnable(parcel: Parcel): boolean
	return parcel.from == "player" and type(parcel.fromId) == "number" and (parcel.gold > 0 or #parcel.items > 0)
end

-- `live` (optional): the ids of the account's characters. A parcel addressed to a character that is no longer among
-- them (deleted with mail waiting, or paid later for its auction listing) belongs to the whole account, so nothing
-- sent to a deleted character is lost or blocks the mailbox until it expires.
local function visibleTo(parcel: Parcel, charId: string?, now: number, live: { [string]: boolean }?): boolean
	if parcel.expiresAt <= now then
		return false
	end
	local to = parcel.charId
	return to == nil or to == charId or (live ~= nil and live[to] ~= true)
end

-- Parcels a character can see, newest first.
function Mail.visible(box: Box, charId: string?, now: number, live: { [string]: boolean }?): { Parcel }
	local list = {}
	for _, parcel in box.parcels do
		if visibleTo(parcel, charId, now, live) then
			table.insert(list, parcel)
		end
	end
	table.sort(list, function(a, b)
		if a.createdAt ~= b.createdAt then
			return a.createdAt > b.createdAt
		end
		return a.id < b.id
	end)
	return list
end

-- Owner 2026-10-21: the mail icon of the HUD (Hud/MailButton). The state branch `mail` ({ list, count }, MailService
-- publish) gives the number of parcels waiting and the badge text ("9+" above 9); nil text: no icon.
function Mail.badge(state: any): (number, string?)
	local n = if type(state) == "table" and type(state.count) == "number"
		then math.max(0, math.floor(state.count))
		else 0
	if n <= 0 then
		return 0, nil
	end
	return n, if n > 9 then "9+" else tostring(n)
end

-- Removes and returns the parcel if the character may take it.
function Mail.take(box: Box, id: string, charId: string?, now: number, live: { [string]: boolean }?): Parcel?
	local parcel = box.parcels[id]
	if not parcel or not visibleTo(parcel, charId, now, live) then
		return nil
	end
	box.parcels[id] = nil
	return parcel
end

-- S149c: the world boss parts of `charId` not applied yet: parcel id -> part (WorldBossService.ApplyPending).
function Mail.pendingWorldBoss(box: Box, charId: string): { [string]: WorldBossPart }
	local out: { [string]: WorldBossPart } = {}
	for id, parcel in box.parcels do
		local part = parcel.worldBoss
		if
			type(part) == "table"
			and part.applied ~= true
			and parcel.charId == charId
			and type(part.occ) == "string"
		then
			out[id] = part
		end
	end
	return out
end

return Mail
