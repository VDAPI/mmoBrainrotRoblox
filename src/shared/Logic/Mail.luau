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
local StoneRenames = require("./StoneRenames")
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
	-- audyt-spolecznosc 2026-12-15: opened in the mail window (MailRead); the envelope of the HUD counts the unread
	read: boolean?,
}
-- audit R01: `namedId` = the named item in the parcel (character.worldBossGot once applied)
-- audit lochy R01 P3: `fail` = the consolation of a fight the boss left (EXP only: no pity, no quest event)
export type WorldBossPart = {
	occ: string,
	exp: number,
	named: boolean,
	namedId: string?,
	applied: boolean?,
	fail: boolean?,
}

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
						StoneRenames.apply(item) -- owner 2026-12-15: old dungeon stones (Logic/StoneRenames)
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

-- audyt-spolecznosc 2026-12-15 (owner: "nothing is lost while away"): a parcel with something in it never just
-- vanishes at the end of its term. A letter from a player goes back to its sender (MailService.bounceExpired, the
-- ids of Mail.expiredLetters); a parcel from the game, the auction or an admin waits for good. Only a parcel with
-- nothing to take (a text-only letter, a notice) expires.
function Mail.expires(parcel: Parcel): boolean
	return Mail.isEmpty(parcel)
end

-- Whether the parcel is past its term and gone (hidden, pruned).
function Mail.expired(parcel: Parcel, now: number): boolean
	return parcel.expiresAt <= now and Mail.expires(parcel)
end

-- Removes expired parcels (only those with nothing in them). Returns their ids.
function Mail.prune(box: Box, now: number): { string }
	local removed = {}
	for id, parcel in box.parcels do
		if Mail.expired(parcel, now) then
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

-- audyt-spolecznosc 2026-12-15: letters from players with gold or items past their term, to go back to the sender.
function Mail.expiredLetters(box: Box, now: number): { string }
	local ids = {}
	for id, parcel in box.parcels do
		if parcel.expiresAt <= now and Mail.returnable(parcel) then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	return ids
end

-- What the term of a parcel means for the player: "keeps" (waits for good), "expires" (vanishes, nothing in it) or
-- "returns" (a letter with contents goes back to its sender), with the whole days left rounded up (1 on the last
-- day, 0 once past) and whether it is soon (Rules.warnDays: the red line and the notice at login).
function Mail.term(parcel: Parcel, now: number): (string, number, boolean)
	if not Mail.expires(parcel) and not Mail.returnable(parcel) then
		return "keeps", 0, false
	end
	local days = math.max(0, math.ceil((parcel.expiresAt - now) / 86400))
	return if Mail.expires(parcel) then "expires" else "returns", days, days <= Rules.warnDays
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
	-- 2026-12-15: the 100-parcel limit stops only letters from players; parcels from the game, the auction and an
	-- admin always fit up to the hard cap, so a sale's gold or an unsold item is never lost to a full box
	local cap = if parcel.from == "player" then Rules.maxParcels else Rules.maxParcelsGame
	if Mail.count(box) >= cap then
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
	if Mail.expired(parcel, now) then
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

-- Owner 2026-10-21: the mail icon of the HUD (Hud/MailButton). audyt-spolecznosc 2026-12-15: the state branch
-- `mail` ({ list, count, unread, claimable }, MailService publish) gives the number of NEW parcels (not opened yet)
-- and the badge text ("9+" above 9); nil text: no number. An old state without `unread` counts `count`.
function Mail.badge(state: any): (number, string?)
	local raw = if type(state) == "table" then (if state.unread ~= nil then state.unread else state.count) else nil
	local n = if type(raw) == "number" then math.max(0, math.floor(raw)) else 0
	if n <= 0 then
		return 0, nil
	end
	return n, if n > 9 then "9+" else tostring(n)
end

-- audyt-spolecznosc 2026-12-15: whether the envelope shows at all: something new, or something still to collect.
function Mail.waiting(state: any): boolean
	if (Mail.badge(state)) > 0 then
		return true
	end
	return type(state) == "table" and type(state.claimable) == "number" and state.claimable > 0
end

-- The numbers of the state branch for a visible list: new (unread) and with something to collect.
function Mail.counts(list: { Parcel }): (number, number)
	local unread, claimable = 0, 0
	for _, parcel in list do
		if parcel.read ~= true then
			unread += 1
		end
		if not Mail.isEmpty(parcel) then
			claimable += 1
		end
	end
	return unread, claimable
end

-- Marks a visible parcel read. Returns whether anything changed (false: gone, not visible or already read).
function Mail.markRead(box: Box, id: string, charId: string?, now: number, live: { [string]: boolean }?): boolean
	local parcel = box.parcels[id]
	if not parcel or parcel.read == true or not visibleTo(parcel, charId, now, live) then
		return false
	end
	parcel.read = true
	return true
end

-- audyt-spolecznosc 2026-12-15 (P5): the tab of the mail window: "letters" (from players), "auction" (the auction
-- house) or "rewards" (the game and admins: rankings, events, refunds, returned items).
export type Tab = "rewards" | "auction" | "letters"
Mail.TABS = table.freeze({ "rewards", "auction", "letters" } :: { Tab })

function Mail.tab(parcel: Parcel): Tab
	if parcel.from == "player" then
		return "letters"
	elseif parcel.from == "auction" then
		return "auction"
	end
	return "rewards"
end

-- P5: a short subject for the list and the preview's title; the full one (prices, fees, shares) goes under
-- "More". Subjects without an entry are short already.
local SHORT: { [string]: string } = {
	["mail.subject.sold"] = "mail.short.sold",
	["mail.subject.worldBossShare"] = "mail.short.worldBoss",
	["mail.subject.worldBossAbsent"] = "mail.short.worldBoss",
	["mail.subject.season"] = "mail.short.season",
}

function Mail.shortKey(subjectKey: string): (string, boolean)
	local short = SHORT[subjectKey]
	return short or subjectKey, short ~= nil
end

-- P8: the notice when a parcel arrives says what came. A player's letter names its sender elsewhere.
local NOTICE: { [string]: string } = {
	["mail.subject.worldBoss"] = "mail.notice.worldBoss",
	["mail.subject.worldBossShare"] = "mail.notice.worldBoss",
	["mail.subject.worldBossAbsent"] = "mail.notice.worldBoss",
	["mail.subject.sold"] = "mail.notice.sold",
	["mail.subject.bought"] = "mail.notice.bought",
	["mail.subject.expired"] = "mail.notice.unsold",
	["mail.subject.cancelled"] = "mail.notice.unsold",
	["mail.subject.returned"] = "mail.notice.returned",
	["mail.subject.bounced"] = "mail.notice.returned",
	["mail.subject.expiredBack"] = "mail.notice.returned",
	-- rewards that go to the mail only when the backpack is full
	["mail.subject.login"] = "mail.notice.overflow",
	["mail.subject.levelGift"] = "mail.notice.overflow",
	["mail.subject.tutorial"] = "mail.notice.overflow",
	["mail.subject.contract"] = "mail.notice.overflow",
	["mail.subject.worldEvent"] = "mail.notice.overflow",
}

function Mail.notice(subjectKey: string): string
	return NOTICE[subjectKey] or "mail.arrived"
end

-- P7: a letter from a player whose text looks like the game or a Game Master talking ("admin", "reward", "code"):
-- the window warns that it is only a player. Lower-case ASCII stems, matched anywhere in the subject and the body.
local OFFICIAL_WORDS = {
	"admin",
	"moderat",
	"mistrz gry",
	"game master",
	"nagrod",
	"reward",
	"kod",
	"code",
	"robux",
	"darmow",
	"free",
	"haslo",
	"hasło",
	"password",
	"support",
	"vaelthorn team",
}

function Mail.looksOfficial(subject: string?, body: string?): boolean
	local text = string.lower(`{subject or ""} {body or ""}`)
	for _, word in OFFICIAL_WORDS do
		if string.find(text, word, 1, true) then
			return true
		end
	end
	return false
end

-- P7 (audyt-spolecznosc 2026-12-15): postage grows with the sender's level (Config.PlayerMail.feePerLevel gold a
-- level, never under feeBase) plus feePerItem for each attached item.
function Mail.postage(level: number, itemCount: number): number
	local r = Config.PlayerMail
	return math.max(r.feeBase, math.floor(math.max(0, level) * r.feePerLevel)) + r.feePerItem * math.max(0, itemCount)
end

-- P7: a letter to a stranger (neither a friend nor a guild mate) needs Config.PlayerMail.strangerLevel.
function Mail.mayWrite(level: number, known: boolean): (boolean, string?)
	if not known and level < Config.PlayerMail.strangerLevel then
		return false, "mail.error.stranger"
	end
	return true, nil
end

-- P7: the letters the account sent today: the counters of all its characters (Logic/Social.sentToday each), so the
-- daily limit is one for the account, not one per character.
function Mail.sentToday(counters: { any }, now: number): number
	local day = math.floor(now / 86400)
	local n = 0
	for _, counter in counters do
		if type(counter) == "table" and counter.day == day and type(counter.n) == "number" then
			n += counter.n
		end
	end
	return n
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
