--!strict
local AccountSchema = require("../src/shared/Logic/AccountSchema")
local DamageNumbers = require("../src/shared/Data/DamageNumbers")
local DamageText = require("../src/shared/Logic/DamageText")
local Locale = require("../src/shared/Util/Locale")
local T = require("./Test")

local ME = "p1"
local MOB = "m7"

T.describe("DamageText.format", function()
	-- walka-C: no word, a sign and an exclamation mark ("✽1 234!"); size, colour and the pop say "crit"
	T.it("a critical hit says ✽1 234! with the grouped amount", function()
		local pl = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 1234, c = true }, ME, "pl")
		T.expect(pl.text).toBe("✽1 234!")
		T.expect(pl.style).toBe("mineCrit")
		T.expect(pl.crit).toBe(true)
		local en = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 1234, c = true }, ME, "en")
		T.expect(en.text).toBe("✽1 234!")
	end)

	T.it("absorbed, immune and dodge use their Locale texts in both languages", function()
		for _, lang in { "pl", "en" } do
			local ab = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 0, ab = true }, ME, lang)
			T.expect(ab.style).toBe("guard") -- walka-C: a shield that saved me is my light blue
			T.expect(ab.text).toBe(`{DamageText.SHIELD_ICON} {Locale.T("combat.absorbed", nil, lang)}`)
			local im = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, im = true }, ME, lang)
			T.expect(im.style).toBe("immune")
			T.expect(im.text).toBe(Locale.T("combat.immune", nil, lang))
			local d = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, d = true }, ME, lang)
			T.expect(d.style).toBe("dodge") -- my blow dodged: grey
			T.expect(d.text).toBe(Locale.T("combat.dodge", nil, lang))
			T.expect(Locale.has("combat.absorbed", lang)).toBe(true)
			T.expect(Locale.has("combat.immune", lang)).toBe(true)
			T.expect(Locale.has("combat.crit", lang)).toBe(true)
		end
		T.expect(Locale.T("combat.absorbed", nil, "pl")).toBe("0")
		T.expect(Locale.T("combat.immune", nil, "pl")).toBe("Odporny")
		T.expect(Locale.T("combat.dodge", nil, "pl")).toBe("Unik")
	end)

	-- S162e: a monster that cannot reach its target goes home immune and says so (not "Unik", the dodge's word)
	T.it("an evading monster says « Wraca / « Returns, quiet like Immune (R02b: no colour emoji)", function()
		local pl = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, ev = true }, ME, "pl")
		T.expect(pl.text).toBe("« Wraca")
		T.expect(pl.style).toBe("immune")
		T.expect(pl.amount).toBe(0)
		local en = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, ev = true, im = true }, ME, "en")
		T.expect(en.text).toBe("« Returns")
		T.expect(Locale.T("combat.evade", nil, "pl") ~= Locale.T("combat.dodge", nil, "pl")).toBe(true)
		-- the announcement has the given-up target as its source: the setting "mine" still shows it to that player
		T.expect(DamageText.visible({ k = "dmg", e = MOB, s = ME, a = 0, ev = true }, ME, "mine")).toBe(true)
	end)

	T.it("a blocked hit says Blocked (S64)", function()
		local pl = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 0, d = true, bl = true }, ME, "pl")
		T.expect(pl.text).toBe("Zablokowano")
		T.expect(pl.style).toBe("guard")
		local en = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 0, d = true, bl = true }, ME, "en")
		T.expect(en.text).toBe("Blocked")
	end)

	-- walka-C (SPOJNE 7): the colour says good or bad for me
	T.it("what saved me is light blue (guard), what failed me grey (dodge)", function()
		T.expect(DamageText.format({ k = "dmg", e = ME, s = MOB, a = 0, d = true }, ME, "en").style).toBe("guard")
		T.expect(DamageText.format({ k = "dmg", e = ME, s = MOB, a = 0, mi = true }, ME, "en").style).toBe("guard")
		T.expect(DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, d = true }, ME, "en").style).toBe("dodge")
		T.expect(DamageText.format({ k = "dmg", e = MOB, s = ME, a = 0, mi = true }, ME, "en").style).toBe("dodge")
		T.expect(DamageNumbers.styles.guard ~= nil).toBe(true)
	end)

	T.it("a party member's damage taken is the dim ally style, crit or not", function()
		local allies = { p2 = true }
		local hit = DamageText.format({ k = "dmg", e = "p2", s = MOB, a = 64 }, ME, "en", allies)
		T.expect(hit.style).toBe("ally")
		T.expect(hit.text).toBe("64")
		local crit = DamageText.format({ k = "dmg", e = "p2", s = MOB, a = 64, c = true }, ME, "en", allies)
		T.expect(crit.style).toBe("ally")
		-- a stranger stays "other"; my own damage taken stays "received" even if listed
		T.expect(DamageText.format({ k = "dmg", e = "p3", s = MOB, a = 5 }, ME, "en", allies).style).toBe("other")
		T.expect(DamageText.format({ k = "dmg", e = ME, s = MOB, a = 5 }, ME, "en", { p1 = true }).style)
			.toBe("received")
	end)

	T.it("a crit heal, a partly soaked blow and thorns show what was hidden", function()
		local heal = DamageText.format({ k = "heal", e = ME, a = 1240, c = true }, ME, "pl")
		T.expect(heal.text).toBe("+1 240!")
		T.expect(heal.style).toBe("healCrit")
		T.expect(heal.crit).toBe(true)
		-- a heal over time never crits visibly
		T.expect(DamageText.format({ k = "heal", e = ME, a = 9, hot = true, c = true }, ME, "en").style).toBe("hot")
		local soaked = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 80, sh = 120 }, ME, "en")
		T.expect(soaked.text).toBe(`80 ({DamageText.SHIELD_ICON}120)`)
		local thorns = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 7, th = true }, ME, "en")
		T.expect(thorns.text).toBe(`{DamageText.THORNS_ICON}7`)
		T.expect(thorns.style).toBe("mine")
	end)

	T.it("my hits, others' hits and hits on me have different styles", function()
		local mine = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 50 }, ME, "en")
		local other = DamageText.format({ k = "dmg", e = MOB, s = "p2", a = 50 }, ME, "en")
		local received = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 50 }, ME, "en")
		T.expect(mine.style).toBe("mine")
		T.expect(other.style).toBe("other")
		T.expect(received.style).toBe("received")
		T.expect(mine.text).toBe("50")
		-- Others' numbers are smaller and dimmer.
		local styles = DamageNumbers.styles
		T.expect(styles.other.size < styles.mine.size).toBe(true)
		T.expect((styles.other.dim or 0) > 0).toBe(true)
		T.expect(styles.mineCrit.size > styles.mine.size).toBe(true)
		T.expect(styles.mineCrit.pop).toBe(1.4)
		-- A crit on me is red and says KRYT! too.
		local rc = DamageText.format({ k = "dmg", e = ME, s = MOB, a = 80, c = true }, ME, "pl")
		T.expect(rc.style).toBe("receivedCrit")
		T.expect(rc.text).toBe("✽80!")
		-- The S28 attacker field still counts as the attacker.
		T.expect(DamageText.format({ k = "dmg", e = MOB, by = ME, a = 5 }, ME, "en").style).toBe("mine")
	end)

	T.it("heals and DoT ticks", function()
		local heal = DamageText.format({ k = "heal", e = ME, a = 123 }, ME, "en")
		T.expect(heal.text).toBe("+123")
		T.expect(heal.style).toBe("heal")
		T.expect(DamageText.format({ k = "heal", e = ME, a = 9, hot = true }, ME, "en").style).toBe("hot")
		local dot = DamageText.format({ k = "dmg", e = MOB, s = ME, a = 12, dot = true, el = "fire" }, ME, "en")
		T.expect(dot.style).toBe("dot")
		T.expect(dot.element).toBe("fire")
		T.expect(DamageText.dotElement("burn")).toBe("fire")
		T.expect(DamageText.dotElement("poison")).toBe("poison")
		T.expect(DamageText.sumText("heal", 40)).toBe("+40")
		T.expect(DamageText.sumText("mine", 1500)).toBe("1 500")
		-- walka-C (P9): a merged number counts its blows
		T.expect(DamageText.sumText("mine", 1500, 5)).toBe("1 500 ×5")
		T.expect(DamageText.sumText("heal", 40, 1)).toBe("+40")
	end)

	T.it("a = 0 without flags (or junk) does not throw and draws nothing", function()
		T.expect(DamageText.format({ k = "dmg", e = MOB, a = 0 }, ME, "en").style).toBe("none")
		T.expect(DamageText.format({ k = "dmg" }, nil, "en").style).toBe("none")
		T.expect(DamageText.format({ k = "dmg", e = MOB, a = "x" :: any }, ME).style).toBe("none")
		T.expect(DamageText.format({ k = "heal", e = ME, a = 0 }, ME).style).toBe("none")
	end)
end)

T.describe("DamageText settings", function()
	T.it("mode falls back to the old switch", function()
		T.expect(DamageText.mode(nil)).toBe("all")
		T.expect(DamageText.mode({ dmgNumbers = false })).toBe("off")
		T.expect(DamageText.mode({ dmgNumbers = true })).toBe("all")
		T.expect(DamageText.mode({ dmgMode = "mine", dmgNumbers = false })).toBe("mine")
		T.expect(DamageText.mode({ dmgMode = "weird" })).toBe("all")
	end)

	T.it("visible filters by mode", function()
		local mine = { k = "dmg", e = MOB, s = ME, a = 1 }
		local onMe = { k = "dmg", e = ME, s = MOB, a = 1 }
		local others = { k = "dmg", e = MOB, s = "p2", a = 1 }
		T.expect(DamageText.visible(others, ME, "all")).toBe(true)
		T.expect(DamageText.visible(others, ME, "mine")).toBe(false)
		T.expect(DamageText.visible(mine, ME, "mine")).toBe(true)
		T.expect(DamageText.visible(onMe, ME, "mine")).toBe(true)
		T.expect(DamageText.visible(mine, ME, "off")).toBe(false)
	end)

	T.it("the crowd turns all into mine by itself, never off or mine into all", function()
		local n = DamageNumbers.crowdPlayers
		T.expect(DamageText.effective("all", n - 1)).toBe("all")
		T.expect(DamageText.effective("all", n)).toBe("mine")
		T.expect(DamageText.effective("off", n)).toBe("off")
		T.expect(DamageText.effective("mine", 0)).toBe("mine")
	end)

	T.it("an old save with dmgNumbers = false reads as off, a new account as all", function()
		local old: any = { schema = 1, characters = {}, settings = { dmgNumbers = false } }
		AccountSchema.migrate(old)
		T.expect(DamageText.mode(old.settings)).toBe("off")
		T.expect(DamageText.mode(AccountSchema.accountTemplate().settings :: any)).toBe("all")
	end)
end)

T.describe("DamageText stacking", function()
	T.it("numbers of one target take rising slots and free them after their lifetime", function()
		local stack = DamageText.newStack()
		local a = stack:add(MOB, 0, "mine", 10)
		local b = stack:add(MOB, 0.1, "mine", 10)
		local c = stack:add("m8", 0.1, "mine", 10)
		T.expect(a.action).toBe("new")
		T.expect(a.slot).toBe(0)
		T.expect(b.slot).toBe(1)
		T.expect(c.slot).toBe(0)
		local later = stack:add(MOB, DamageNumbers.lifetime + 0.2, "mine", 10)
		T.expect(later.slot).toBe(0)
	end)

	T.it("at most maxPerTarget fly at once (the oldest gives way)", function()
		local stack = DamageText.newStack()
		local first = stack:add(MOB, 0, "mineCrit", 1)
		for i = 2, DamageNumbers.maxPerTarget do
			stack:add(MOB, i * 0.1, "mineCrit", 1)
		end
		T.expect(stack:count(MOB, 1.1)).toBe(DamageNumbers.maxPerTarget)
		local extra = stack:add(MOB, 1.15, "mineCrit", 1)
		T.expect(extra.evict).toBe(first.id)
		T.expect(extra.slot).toBe(first.slot)
		T.expect(stack:count(MOB, 1.15)).toBe(DamageNumbers.maxPerTarget)
	end)

	T.it("more than mergeRate hits per second merge into a sum", function()
		local stack = DamageText.newStack()
		local merged = 0
		local last
		for i = 1, 14 do
			last = stack:add(MOB, i * 0.05, "mine", 5)
			if last.action == "merge" then
				merged += 1
			end
		end
		T.expect(merged > 0).toBe(true)
		T.expect(stack:count(MOB, 0.75) <= DamageNumbers.maxPerTarget).toBe(true)
		-- Crits never merge.
		T.expect(stack:add(MOB, 0.75, "mineCrit", 5).action).toBe("new")
		-- The sum of everything shown equals the damage dealt: the merged one carries its hits.
		T.expect(last.sum >= 10).toBe(true)
	end)

	T.it("merged numbers count their hits; a lower limit evicts down to it", function()
		local stack = DamageText.newStack()
		local last
		for i = 1, 20 do
			last = stack:add(MOB, i * 0.02, "mine", 5)
		end
		T.expect(last.action).toBe("merge")
		T.expect(last.hits > 1).toBe(true)
		local fresh = DamageText.newStack()
		for i = 1, 6 do
			fresh:add(MOB, i * 0.2, "mineCrit", 1)
		end
		fresh:setLimit(DamageNumbers.phoneMaxPerTarget)
		fresh:add(MOB, 1.3, "mineCrit", 1)
		T.expect(fresh:count(MOB, 1.3)).toBe(DamageNumbers.phoneMaxPerTarget)
	end)

	T.it("release frees the slot", function()
		local stack = DamageText.newStack()
		local a = stack:add(MOB, 0, "mine", 1)
		stack:release(MOB, a.id)
		T.expect(stack:count(MOB, 0)).toBe(0)
		T.expect(stack:add(MOB, 0.01, "mine", 1).slot).toBe(0)
	end)
end)
