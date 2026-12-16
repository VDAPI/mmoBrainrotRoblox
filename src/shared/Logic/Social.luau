--!strict
-- Player interactions (S133), pure: the player menu (which actions, in which order, which are greyed out and why),
-- friends and ignored players (account.social, limits in Config.Social), whisper rules, the friend row (S150) and the
-- rules of letters between players (Config.PlayerMail: lengths, items, fee, daily limit reset at 00:00 UTC).
-- The server (SocialService, MailService) and the client (PartyController, FriendsWindow, MailCompose) both use it.

local Binding = require("./Binding")
local Config = require("../Config")
local FriendJoin = require("./FriendJoin")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

export type SocialEntry = Types.SocialEntry
export type SocialData = Types.SocialData
export type RecentEntry = Types.RecentEntry

-- 2026-12-15 (P2, P4): the other side of a request lives in the target's record (DataStore "Social_<userId>"):
--   ignored: the target's ignore mirror (S133), drop: friendships the other side ended (S133),
--   req: requests waiting for the target (sender key -> name, class, os.time), add: requests the other side accepted
--   while the sender was elsewhere (accepter key -> name, class, os.time), no: refusals (sender key -> os.time).
export type Request = { n: string, c: string?, t: number }
export type Record = {
	ignored: { [string]: boolean },
	drop: { [string]: number },
	req: { [string]: Request },
	add: { [string]: Request },
	no: { [string]: number },
}

-- What the client knows about the player it opens the menu for.
export type MenuContext = {
	sameMap: boolean, -- "Follow player" needs the same map
	isFriend: boolean,
	isIgnored: boolean, -- the local player ignores the target
	friendsFull: boolean?,
	ignoredFull: boolean?,
	guildRank: string?, -- the local player's guild rank ("leader" | "officer" | ...)
	-- 2026-12-15: the rank's "invite" right after the leader's changes (Logic/Guild.can); nil = leader and officer only
	guildCanInvite: boolean?,
	targetInGuild: boolean?,
	inMyParty: boolean?, -- the target is already in the local player's party
	notPartyLeader: boolean?, -- the local player is in a party and does not lead it
	duelAllowed: boolean, -- false on arena / tournament servers
	-- 2026-12-15 pvp_pojedynek: why a duel cannot start where we stand (Logic/DuelSpot.placeReason: the city, a dungeon)
	duelBlocked: string?,
	arenaChallenge: boolean?, -- an arena invitation by name exists (S126-S127 have none: always false in the game)
	canReport: boolean?, -- a client API opens the Roblox report dialog (none yet: "Report" is a guide, P5)
	following: boolean?, -- "Follow player" is running for this target
}

export type MenuEntry = {
	id: string, -- "whisper" | "mail" | "trade" | "duel" | "arena" | "party" | "guild" | "profile" | "friend" | "ignore" | "follow" | "report"
	labelKey: string,
	enabled: boolean,
	reasonKey: string?, -- why it is greyed out (Locale key)
}

-- 2026-12-15 (audyt-spolecznosc P1): the player menu in three zones. `icons`: the big icon row (the most used
-- actions), `more`: the list under "More", `bottom`: after a line, Ignore and Report. `banner`: the local player
-- ignores the target, one bar "You ignore this player · Stop" instead of a reason under every contact.
export type MenuLayout = {
	banner: MenuEntry?,
	icons: { MenuEntry },
	more: { MenuEntry },
	bottom: { MenuEntry },
}

export type LetterDraft = {
	subject: string,
	body: string,
	gold: number,
	itemCount: number,
}

export type MailCounter = { day: number, n: number }

-- S150: a row of the friends window (Logic/FriendJoin view plus the local player's party).
export type FriendRowContext = {
	view: FriendJoin.View,
	now: number,
	inMyParty: boolean?, -- the friend is already in the local player's party
	notPartyLeader: boolean?, -- the local player is in a party and does not lead it
}

export type FriendRow = { primary: { MenuEntry }, more: { MenuEntry } }

local Social = {}

-- The icon of each entry of the icon row (glyphs a Roblox font draws, tests/glyphs.spec).
Social.MENU_ICONS = { whisper = "✉", party = "▲", trade = "⇄", profile = "○" } :: { [string]: string }

local function entry(id: string, labelKey: string, reasonKey: string?): MenuEntry
	return { id = id, labelKey = labelKey, enabled = reasonKey == nil, reasonKey = reasonKey }
end

-- The player menu (P1). Entries that do not exist by a fixed rule (the guild invite without the invite right, the
-- arena challenge) are left out; anything else unavailable right now stays in, greyed out with a short reason. A
-- player the local player ignores gets the banner (with "Stop"), the profile and the report: every contact is gone.
-- "Report" is always there (P5): a short guide to Roblox's own report (no API opens it, DECYZJE S133).
function Social.menuLayout(ctx: MenuContext): MenuLayout
	local report = entry("report", "social.menu.report")
	local profile = entry("profile", "social.menu.profile")
	if ctx.isIgnored then
		return {
			banner = entry("ignore", "social.menu.unignore"),
			icons = { profile },
			more = {},
			bottom = { report },
		}
	end
	local partyReason = (if ctx.inMyParty then "social.reason.inMyParty" else nil)
		or (if ctx.notPartyLeader then "social.reason.notLeader" else nil)
	local icons = {
		entry("whisper", "social.menu.whisper"),
		entry("party", "social.menu.party", partyReason),
		entry("trade", "social.menu.trade"),
		profile,
	}
	local more: { MenuEntry } = {}
	table.insert(more, entry("mail", "social.menu.mail"))
	-- 2026-12-15 pvp_pojedynek: greyed out where a duel cannot start, with the server's reason
	table.insert(
		more,
		entry("duel", "social.menu.duel", if ctx.duelAllowed then ctx.duelBlocked else "social.reason.noDuelHere")
	)
	if ctx.arenaChallenge then
		table.insert(more, entry("arena", "social.menu.arena"))
	end
	local canInvite = if ctx.guildCanInvite ~= nil
		then ctx.guildCanInvite
		else ctx.guildRank == "leader" or ctx.guildRank == "officer"
	if canInvite then
		table.insert(
			more,
			entry("guild", "social.menu.guild", if ctx.targetInGuild then "social.reason.hasGuild" else nil)
		)
	end
	if ctx.isFriend then
		table.insert(more, entry("friend", "social.menu.unfriend"))
	else
		table.insert(
			more,
			entry("friend", "social.menu.friend", if ctx.friendsFull then "social.reason.friendsFull" else nil)
		)
	end
	if ctx.following then
		table.insert(more, entry("follow", "social.menu.followStop"))
	else
		table.insert(more, entry("follow", "social.menu.follow", if ctx.sameMap then nil else "social.reason.otherMap"))
	end
	return {
		banner = nil,
		icons = icons,
		more = more,
		bottom = {
			entry("ignore", "social.menu.ignore", if ctx.ignoredFull then "social.reason.ignoredFull" else nil),
			report,
		},
	}
end

-- Every entry of a layout in zone order (the banner first).
function Social.menuEntries(ctx: MenuContext): { MenuEntry }
	local layout = Social.menuLayout(ctx)
	local list: { MenuEntry } = {}
	if layout.banner then
		table.insert(list, layout.banner)
	end
	for _, zone in { layout.icons, layout.more, layout.bottom } do
		for _, e in zone do
			table.insert(list, e)
		end
	end
	return list
end

-- Friends and ignored ------------------------------------------------------------------------------------------------

function Social.empty(): SocialData
	return { friends = {}, ignored = {} }
end

local function number(value: any): number?
	return if type(value) == "number" and value == value then value else nil
end

local function cleanList(value: any): { [string]: SocialEntry }
	local out: { [string]: SocialEntry } = {}
	if type(value) ~= "table" then
		return out
	end
	for key, e in value do
		if type(key) == "string" and tonumber(key) ~= nil and type(e) == "table" and type(e.name) == "string" then
			out[key] = {
				name = e.name,
				class = if type(e.class) == "string" then e.class else nil,
				since = number(e.since) or 0,
				lvl = number(e.lvl),
				seen = number(e.seen),
			}
		end
	end
	return out
end

local function cleanRecent(value: any): { RecentEntry }?
	if type(value) ~= "table" then
		return nil
	end
	local out: { RecentEntry } = {}
	for _, e in value do
		if
			type(e) == "table"
			and number(e.id) ~= nil
			and type(e.name) == "string"
			and number(e.at) ~= nil
			and type(e.why) == "string"
		then
			table.insert(out, {
				id = e.id,
				name = e.name,
				class = if type(e.class) == "string" then e.class else nil,
				at = e.at,
				why = e.why,
			})
		end
	end
	return out
end

-- Accepts anything stored and returns usable lists (keys are tostring(userId)).
function Social.normalize(value: any): SocialData
	if type(value) ~= "table" then
		return Social.empty()
	end
	return { friends = cleanList(value.friends), ignored = cleanList(value.ignored), recent = cleanRecent(value.recent) }
end

function Social.count(list: { [string]: any }): number
	local n = 0
	for _ in list do
		n += 1
	end
	return n
end

function Social.key(userId: number): string
	return tostring(math.floor(userId))
end

function Social.isFriend(data: SocialData?, userId: number): boolean
	return data ~= nil and data.friends[Social.key(userId)] ~= nil
end

function Social.isIgnored(data: SocialData?, userId: number): boolean
	return data ~= nil and data.ignored[Social.key(userId)] ~= nil
end

-- Adds a friend (one side; the server writes both accounts). Returns (ok, errorKey?).
function Social.addFriend(data: SocialData, userId: number, e: SocialEntry, max: number?): (boolean, string?)
	local key = Social.key(userId)
	if data.friends[key] then
		return false, "social.error.alreadyFriend"
	end
	if data.ignored[key] then
		return false, "social.error.unavailable"
	end
	if Social.count(data.friends) >= (max or Config.Social.maxFriends) then
		return false, "social.error.friendsFull"
	end
	data.friends[key] = { name = e.name, class = e.class, since = e.since, lvl = e.lvl, seen = e.seen }
	return true, nil
end

function Social.removeFriend(data: SocialData, userId: number): boolean
	local key = Social.key(userId)
	local had = data.friends[key] ~= nil
	data.friends[key] = nil
	return had
end

-- Ignores a player: also ends the friendship (this side). Returns (ok, errorKey?).
function Social.ignore(data: SocialData, userId: number, e: SocialEntry, max: number?): (boolean, string?)
	local key = Social.key(userId)
	if data.ignored[key] then
		return false, "social.error.alreadyIgnored"
	end
	if Social.count(data.ignored) >= (max or Config.Social.maxIgnored) then
		return false, "social.error.ignoredFull"
	end
	data.friends[key] = nil
	data.ignored[key] = { name = e.name, class = e.class, since = e.since }
	return true, nil
end

function Social.unignore(data: SocialData, userId: number): boolean
	local key = Social.key(userId)
	local had = data.ignored[key] ~= nil
	data.ignored[key] = nil
	return had
end

-- Records and requests (P2, P4) -------------------------------------------------------------------------------

local function cleanRequests(value: any): { [string]: Request }
	local out: { [string]: Request } = {}
	if type(value) ~= "table" then
		return out
	end
	for key, r in value do
		if type(key) == "string" and tonumber(key) ~= nil and type(r) == "table" and type(r.n) == "string" then
			local t = number(r.t)
			if t then
				out[key] = { n = r.n, c = if type(r.c) == "string" then r.c else nil, t = t }
			end
		end
	end
	return out
end

local function cleanTimes(value: any): { [string]: number }
	local out: { [string]: number } = {}
	if type(value) == "table" then
		for key, at in value do
			if type(key) == "string" and number(at) ~= nil then
				out[key] = at
			end
		end
	end
	return out
end

-- Accepts anything stored under "Social_<userId>" and returns a usable record.
function Social.normalizeRecord(value: any): Record
	local record: Record = { ignored = {}, drop = {}, req = {}, add = {}, no = {} }
	if type(value) ~= "table" then
		return record
	end
	if type(value.ignored) == "table" then
		for key, flag in value.ignored do
			if type(key) == "string" and flag == true then
				record.ignored[key] = true
			end
		end
	end
	record.drop = cleanTimes(value.drop)
	record.req = cleanRequests(value.req)
	record.add = cleanRequests(value.add)
	record.no = cleanTimes(value.no)
	return record
end

-- Drops requests older than Config.Social.requestDays and refusals older than Config.Social.declineWait. Returns
-- whether anything went.
function Social.pruneRecord(record: Record, now: number): boolean
	local changed = false
	local life = Config.Social.requestDays * 86400
	for _, list in { record.req, record.add } do
		for key, r in list do
			if now - r.t > life then
				list[key] = nil
				changed = true
			end
		end
	end
	for key, at in record.no do
		if now - at >= Config.Social.declineWait then
			record.no[key] = nil
			changed = true
		end
	end
	return changed
end

-- Whether the target of `record` refused `fromKey` less than Config.Social.declineWait ago (P4).
function Social.declined(record: Record, fromKey: string, now: number): boolean
	local at = record.no[fromKey]
	return at ~= nil and now - at < Config.Social.declineWait
end

-- Puts a request from `fromKey` into the target's record (P2): refused when the target ignores the sender (the
-- answer of an unavailable player, the ignore stays secret), refused it lately, or one is already waiting. A full
-- record drops its oldest request. Returns (ok, errorKey?).
function Social.putRequest(record: Record, fromKey: string, req: Request, now: number): (boolean, string?)
	Social.pruneRecord(record, now)
	if record.ignored[fromKey] then
		return false, "social.error.unavailable"
	end
	if Social.declined(record, fromKey, now) then
		return false, "social.error.declinedWait"
	end
	if record.req[fromKey] then
		return false, "social.error.requestPending"
	end
	local n = 0
	local oldestKey: string?, oldest = nil, math.huge
	for key, r in record.req do
		n += 1
		if r.t < oldest then
			oldestKey, oldest = key, r.t
		end
	end
	if n >= Config.Social.requestMax and oldestKey then
		record.req[oldestKey] = nil
	end
	record.req[fromKey] = { n = req.n, c = req.c, t = req.t }
	return true, nil
end

-- Waiting requests, newest first (for the friends window).
function Social.requestList(reqs: { [string]: Request }): { { id: number, name: string, class: string?, at: number } }
	local out = {}
	for key, r in reqs do
		local id = tonumber(key)
		if id then
			table.insert(out, { id = id, name = r.n, class = r.c, at = r.t })
		end
	end
	table.sort(out, function(a, b)
		if a.at ~= b.at then
			return a.at > b.at
		end
		return a.id < b.id
	end)
	return out
end

-- The sending limit (P4): at most Config.Social.invitesMax requests in Config.Social.invitesWindow seconds. Returns
-- (allowed, the times kept, with `now` when allowed).
function Social.rateAllow(times: { number }?, now: number): (boolean, { number })
	local kept: { number } = {}
	if times then
		for _, at in times do
			if now - at < Config.Social.invitesWindow then
				table.insert(kept, at)
			end
		end
	end
	if #kept >= Config.Social.invitesMax then
		return false, kept
	end
	table.insert(kept, now)
	return true, kept
end

-- Recently met (P7) and last seen (P6) ---------------------------------------------------------------------------

-- Puts `e` at the top of the recently met list (one entry per player, at most Config.Social.recentMax). The same
-- player met again within Config.Social.recentGap changes nothing. Returns (list, changed).
function Social.addRecent(list: { RecentEntry }?, e: RecentEntry, now: number): ({ RecentEntry }, boolean)
	local out: { RecentEntry } = {}
	if list then
		for _, old in list do
			if old.id == e.id then
				if now - old.at < Config.Social.recentGap and old.why == e.why then
					return list, false
				end
			else
				table.insert(out, old)
			end
		end
	end
	table.insert(out, 1, { id = e.id, name = e.name, class = e.class, at = now, why = e.why })
	while #out > Config.Social.recentMax do
		table.remove(out)
	end
	return out, true
end

-- "x min / h / days ago" of a time (Locale key and its arguments); "just now" under a minute.
function Social.agoLabel(now: number, at: number): (string, { [string]: any })
	local seconds = math.max(0, now - at)
	if seconds < 60 then
		return "social.ago.now", {}
	elseif seconds < 3600 then
		return "social.ago.min", { n = math.floor(seconds / 60) }
	elseif seconds < 86400 then
		return "social.ago.hours", { n = math.floor(seconds / 3600) }
	end
	local days = math.floor(seconds / 86400)
	return if days == 1 then "social.ago.day" else "social.ago.days", { n = days }
end

-- Whether a friend's "last seen" (and level) is worth writing again (at most every Config.Social.seenStep).
function Social.seenDue(e: SocialEntry, now: number, level: number?): boolean
	if level ~= nil and e.lvl ~= level then
		return true
	end
	return e.seen == nil or now - e.seen >= Config.Social.seenStep
end

-- Whispers: "all" lets anyone write, "friends" only friends and guild mates.
function Social.whisperAllowed(setting: string?, isFriend: boolean, sameGuild: boolean): boolean
	if setting == "friends" then
		return isFriend or sameGuild
	end
	return true
end

-- The private chat channel of two players (the same name whoever opens it).
function Social.channelName(a: number, b: number): string
	return `Whisper_{math.min(a, b)}_{math.max(a, b)}`
end

-- S150: the buttons of a friend's row in the friends window. Primary: Join (Logic/FriendJoin.canJoin), Invite to
-- party (this server: the S133 invitation; another server: an invitation through the topic, FriendJoin.canInvite),
-- Whisper (this server only) and Write a letter; "more" (the "..." sheet): Remove and Ignore. Unavailable entries stay
-- greyed out with a reason. (Presence statuses moved to Logic/Presence.)
-- 2026-12-15 (P3, P6): a friend on this server has "Go to" (the guide to them, any map) in place of Join, and their
-- profile in the "..." sheet.
function Social.friendRowEntries(ctx: FriendRowContext): FriendRow
	local view = ctx.view
	local here = view.status == "here"
	local primary: { MenuEntry } = {}
	if here then
		table.insert(primary, entry("go", "friends.go"))
	else
		local _, joinReason = FriendJoin.canJoin(view, ctx.now)
		table.insert(primary, entry("join", "friends.join", joinReason))
	end
	local partyReason: string?
	if here then
		partyReason = (if ctx.inMyParty then "social.reason.inMyParty" else nil)
			or (if ctx.notPartyLeader then "social.reason.notLeader" else nil)
	else
		local _, inviteReason = FriendJoin.canInvite(view)
		partyReason = inviteReason or (if ctx.notPartyLeader then "social.reason.notLeader" else nil)
	end
	table.insert(primary, entry("party", "friends.party.invite", partyReason))
	table.insert(primary, entry("whisper", "social.menu.whisper", if here then nil else "friends.reason.notHere"))
	table.insert(primary, entry("mail", "social.menu.mail"))
	-- AUD-postac2 (audyt postac-okno P6): on another server or offline the profile is the last saved state
	local more: { MenuEntry } = { entry("profile", "social.menu.profile") }
	table.insert(more, entry("remove", "social.friends.remove"))
	table.insert(more, entry("ignore", "social.menu.ignore"))
	return { primary = primary, more = more }
end

-- Letters --------------------------------------------------------------------------------------------------------

-- Characters of a UTF-8 string, nil when it is not valid UTF-8.
function Social.textLength(text: string): number?
	return utf8.len(text)
end

-- Drops control characters (keeps line breaks in a body), trims and squeezes blank lines. A subject is one line.
function Social.cleanText(text: string, multiline: boolean): string
	local out = string.gsub(text, "\r\n?", "\n")
	if multiline then
		out = string.gsub(out, "[%z\1-\9\11-\31\127]", "")
		out = string.gsub(out, "\n\n\n+", "\n\n")
	else
		out = string.gsub(out, "[%z\1-\31\127]", " ")
	end
	out = string.gsub(out, "^%s+", "")
	out = string.gsub(out, "%s+$", "")
	return out
end

-- Shape of a letter before the items are looked at. Returns (ok, errorKey?).
function Social.validateLetter(draft: LetterDraft, rules: typeof(Config.PlayerMail)?): (boolean, string?)
	local r = rules or Config.PlayerMail
	local subjectLength = Social.textLength(draft.subject)
	local bodyLength = Social.textLength(draft.body)
	if subjectLength == nil or bodyLength == nil then
		return false, "error.badRequest"
	end
	if subjectLength == 0 and bodyLength == 0 then
		return false, "mail.error.emptyLetter"
	end
	if subjectLength > r.subjectMax then
		return false, "mail.error.subjectLong"
	end
	if bodyLength > r.bodyMax then
		return false, "mail.error.bodyLong"
	end
	if draft.gold < 0 or draft.gold ~= math.floor(draft.gold) or draft.gold ~= draft.gold then
		return false, "error.badRequest"
	end
	if draft.itemCount < 0 or draft.itemCount > r.maxItems then
		return false, "mail.error.tooManyItems"
	end
	return true, nil
end

-- Postage in gold: a fixed part and a part per attached item.
function Social.letterFee(itemCount: number, rules: typeof(Config.PlayerMail)?): number
	local r = rules or Config.PlayerMail
	return r.feeBase + r.feePerItem * math.max(0, itemCount)
end

-- Gold or items leave only at a mailbox (the same rule as collecting); a plain letter goes from anywhere.
function Social.needsMailbox(gold: number, itemCount: number): boolean
	return gold > 0 or itemCount > 0
end

-- Whether a backpack item may go into a letter (whole stack). Returns (ok, errorKey?).
function Social.mailableItem(item: ItemInstance?): (boolean, string?)
	if not item then
		return false, "error.badRequest"
	end
	if item.locked then
		return false, "item.error.locked"
	end
	return Binding.canTransfer(item, "mail.error.bound")
end

local function dayOf(now: number): number
	return math.floor(now / 86400)
end

-- Letters sent today (UTC) by the counter's owner.
function Social.sentToday(counter: MailCounter?, now: number): number
	if type(counter) ~= "table" or counter.day ~= dayOf(now) then
		return 0
	end
	return counter.n
end

function Social.canSendToday(counter: MailCounter?, now: number, perDay: number?): (boolean, string?)
	if Social.sentToday(counter, now) >= (perDay or Config.PlayerMail.perDay) then
		return false, "mail.error.dailyLimit"
	end
	return true, nil
end

-- The counter after one more letter.
function Social.countSent(counter: MailCounter?, now: number): MailCounter
	return { day = dayOf(now), n = Social.sentToday(counter, now) + 1 }
end

return Social
