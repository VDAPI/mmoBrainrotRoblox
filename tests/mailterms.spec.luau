--!strict
-- audyt-spolecznosc 2026-12-15: terms of parcels (P2), read marks and the envelope (P4), tabs and short subjects (P5),
-- notices (P8) and the letter rules against spam (P7) of Logic/Mail; the mailboxes of Data/Mailboxes (P3).

local Config = require("../src/shared/Config")
local Mail = require("../src/shared/Logic/Mail")
local Mailboxes = require("../src/shared/Data/Mailboxes")
local Maps = require("../src/shared/Data/Maps")
local Market = require("../src/shared/Data/Market")
local T = require("./Test")

local DAY = 86400

local function parcel(id: string, from: string, gold: number, expiresAt: number): Mail.Parcel
	return {
		id = id,
		from = from,
		subjectKey = "mail.subject.admin",
		gold = gold,
		items = {},
		createdAt = 0,
		expiresAt = expiresAt,
		fromId = if from == "player" then 42 else nil,
	}
end

T.describe("Mail terms", function()
	T.it("only an empty parcel vanishes at its term", function()
		local box = Mail.newBox()
		box.parcels.reward = parcel("reward", "system", 10, 100)
		box.parcels.note = parcel("note", "system", 0, 100)
		box.parcels.letter = parcel("letter", "player", 10, 100)
		T.expect(Mail.prune(box, 100)).toEqual({ "note" })
		T.expect(box.parcels.reward ~= nil).toBe(true)
		T.expect(#Mail.visible(box, nil, 100)).toBe(2)
	end)
	T.it("letters with contents past the term go back", function()
		local box = Mail.newBox()
		box.parcels.b = parcel("b", "player", 10, 100)
		box.parcels.a = parcel("a", "player", 5, 100)
		box.parcels.c = parcel("c", "player", 5, 500)
		box.parcels.d = parcel("d", "auction", 5, 100)
		T.expect(Mail.expiredLetters(box, 100)).toEqual({ "a", "b" })
	end)
	T.it("says what the term means and when it is near", function()
		local now = 0
		T.expect({ Mail.term(parcel("x", "auction", 5, DAY), now) } :: { any })
			.toEqual({ "keeps", 0, false } :: { any })
		T.expect({ Mail.term(parcel("x", "player", 5, 10 * DAY), now) } :: { any })
			.toEqual({ "returns", 10, false } :: { any })
		T.expect({ Mail.term(parcel("x", "player", 5, DAY + 1), now) } :: { any })
			.toEqual({ "returns", 2, true } :: { any })
		T.expect({ Mail.term(parcel("x", "system", 0, 3600), now) } :: { any })
			.toEqual({ "expires", 1, true } :: { any })
		T.expect(Market.Mail.warnDays >= 1).toBe(true)
	end)
end)

T.describe("Mail read marks and envelope", function()
	T.it("counts new and claimable parcels", function()
		local a = parcel("a", "system", 5, 1000)
		local b = parcel("b", "player", 0, 1000)
		b.read = true
		T.expect({ Mail.counts({ a, b }) } :: { any }).toEqual({ 1, 1 } :: { any })
	end)
	T.it("marks a visible parcel read once", function()
		local box = Mail.newBox()
		box.parcels.a = parcel("a", "system", 5, 1000)
		T.expect(Mail.markRead(box, "a", nil, 0)).toBe(true)
		T.expect(Mail.markRead(box, "a", nil, 0)).toBe(false)
		T.expect(Mail.markRead(box, "zz", nil, 0)).toBe(false)
	end)
	T.it("the envelope's number is the new parcels; it stays while something waits", function()
		T.expect((Mail.badge({ count = 5, unread = 2 }))).toBe(2)
		T.expect((Mail.badge({ count = 5, unread = 0 }))).toBe(0)
		T.expect(Mail.waiting({ count = 5, unread = 0, claimable = 1 })).toBe(true)
		T.expect(Mail.waiting({ count = 5, unread = 0, claimable = 0 })).toBe(false)
		T.expect(Mail.waiting(nil)).toBe(false)
	end)
end)

T.describe("Mail tabs, subjects and notices", function()
	T.it("sorts parcels into the three tabs", function()
		T.expect(Mail.tab(parcel("a", "player", 0, 1))).toBe("letters")
		T.expect(Mail.tab(parcel("a", "auction", 0, 1))).toBe("auction")
		T.expect(Mail.tab(parcel("a", "system", 0, 1))).toBe("rewards")
		T.expect(Mail.tab(parcel("a", "admin", 0, 1))).toBe("rewards")
	end)
	T.it("short subjects and notices", function()
		T.expect({ Mail.shortKey("mail.subject.sold") } :: { any }).toEqual({ "mail.short.sold", true } :: { any })
		T.expect({ Mail.shortKey("mail.subject.bought") } :: { any })
			.toEqual({ "mail.subject.bought", false } :: { any })
		T.expect(Mail.notice("mail.subject.worldBossAbsent")).toBe("mail.notice.worldBoss")
		T.expect(Mail.notice("mail.subject.whatever")).toBe("mail.arrived")
	end)
	T.it("a letter that talks like the game", function()
		T.expect(Mail.looksOfficial("Nagroda od ADMINA", "")).toBe(true)
		T.expect(Mail.looksOfficial("hej", "idziemy na bossa?")).toBe(false)
	end)
end)

T.describe("Mail letters against spam", function()
	T.it("postage grows with the level, never below the base", function()
		local r = Config.PlayerMail
		T.expect(Mail.postage(1, 0)).toBe(r.feeBase)
		T.expect(Mail.postage(80, 2)).toBe(math.max(r.feeBase, 80 * r.feePerLevel) + 2 * r.feePerItem)
	end)
	T.it("strangers only from the stranger level", function()
		local r = Config.PlayerMail
		T.expect({ Mail.mayWrite(r.strangerLevel - 1, false) } :: { any })
			.toEqual({ false, "mail.error.stranger" } :: { any })
		T.expect((Mail.mayWrite(r.strangerLevel - 1, true))).toBe(true)
		T.expect((Mail.mayWrite(r.strangerLevel, false))).toBe(true)
	end)
	T.it("one daily limit for the account", function()
		local day = math.floor(5 * DAY / DAY)
		local now = 5 * DAY + 10
		T.expect(Mail.sentToday({ { day = day, n = 3 }, { day = day, n = 4 }, { day = 1, n = 9 }, nil :: any }, now))
			.toBe(7)
	end)
end)

T.describe("Mailboxes", function()
	T.it("every region has a mailbox and every point lies on a known map", function()
		for _, box in Mailboxes.list do
			T.expect(Maps.get(box.map) ~= nil).toBe(true)
		end
		for _, map in { "city", "meadows", "duskwood", "ashen", "frostpeak" } do
			T.expect(#Mailboxes.onMap(map) > 0).toBe(true)
		end
	end)
	T.it("finds the nearest one", function()
		local first = Mailboxes.onMap("meadows")[1]
		local box, d = Mailboxes.nearest("meadows", first.x, first.z)
		T.expect(if box then box.id else nil).toBe(first.id)
		T.expect(d).toBe(0)
		T.expect((Mailboxes.nearest("nowhere", 0, 0))).toBe(nil)
	end)
end)

return nil
