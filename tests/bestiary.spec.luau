--!strict
-- S151c (docs/DESIGN.md §20c): the bestiary: the entries of every monster kind and boss, the tiers and what they reveal,
-- the drops seen, the points inside the achievement summary, the family bonus and its cap, the complete regions (the
-- deed master_<region> with the title best_<region>, also from the catch-up of old progress) and the save without migration.
-- powroty/bestiariusz 2026-12-15: four tiers 1/10/50/200 (bosses 1/3/10/25) from the raw kills, the filters, the
-- named variants, how often the drops fall, the lore and the ability hints, the region titles, the map target.
local AccountSchema = require("../src/shared/Logic/AccountSchema")
local AchData = require("../src/shared/Data/Achievements")
local AchievementView = require("../src/shared/Logic/AchievementView")
local Achievements = require("../src/shared/Logic/Achievements")
local Bestiary = require("../src/shared/Logic/Bestiary")
local BestiaryData = require("../src/shared/Data/Bestiary")
local Bosses = require("../src/shared/Data/Bosses")
local Items = require("../src/shared/Data/Items")
local Monsters = require("../src/shared/Data/Monsters")
local T = require("./Test")
local TitleData = require("../src/shared/Data/Titles")
local Titles = require("../src/shared/Logic/Titles")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function fresh(): (any, any, Achievements.State)
	local account: any = AccountSchema.accountTemplate()
	local character: any = AccountSchema.characterTemplate()
	character.id = "c1"
	account.characters["1"] = character
	return account, character, Achievements.state(account, character)
end

-- Every entry of `region` at its last tier.
local function master(branch: any, region: string)
	for _, entry in BestiaryData.forRegion(region) do
		Bestiary.addKill(branch, entry.id, entry.tiers[#entry.tiers])
	end
end

T.describe("Bestiary data (S151c)", function()
	T.it("every monster kind and every boss is one entry of a known region with tiers, points and drops", function()
		T.expect(#BestiaryData.list).toBe(#Monsters.list + #Bosses.all)
		for _, def in Monsters.list do
			local entry = BestiaryData.get(def.id) :: any
			T.expect({ def.id, entry ~= nil and not entry.boss }).toEqual({ def.id, true })
			T.expect({ def.id, entry.region }).toEqual({ def.id, BestiaryData.REGIONS[def.region] })
		end
		for _, def in Bosses.all do
			local entry = BestiaryData.get(def.id) :: any
			T.expect({ def.id, entry ~= nil and entry.boss }).toEqual({ def.id, true })
			T.expect({ def.id, entry.tiers }).toEqual({ def.id, { 1, 3, 10, 25 } })
		end
		for _, entry in BestiaryData.list do
			T.expect({ entry.id, table.find(BestiaryData.REGIONS, entry.region) ~= nil }).toEqual({ entry.id, true })
			T.expect({ entry.id, #entry.tiers, #entry.points }).toEqual({ entry.id, 4, 4 })
			for i = 2, #entry.tiers do
				T.expect({ entry.id, entry.tiers[i] > entry.tiers[i - 1] }).toEqual({ entry.id, true })
			end
			T.expect({ entry.id, #entry.drops > 0 }).toEqual({ entry.id, true })
			for _, itemId in entry.drops do
				T.expect({ entry.id, itemId, Items.get(itemId) ~= nil }).toEqual({ entry.id, itemId, true })
			end
			T.expect({ entry.nameKey, pl[entry.nameKey] ~= nil, en[entry.nameKey] ~= nil })
				.toEqual({ entry.nameKey, true, true })
		end
		T.expect(BestiaryData.get("wolf") and (BestiaryData.get("wolf") :: any).tiers).toEqual({ 1, 10, 50, 200 })
		-- the tiers' names and what they reveal: one tier each, in order
		T.expect(BestiaryData.REVEAL).toEqual({ look = 1, combat = 2, weak = 3, master = 4 })
	end)

	T.it("every drop has a chance, every named variant a name, every ability a hint, every entry its lore", function()
		for _, entry in BestiaryData.list do
			for _, itemId in entry.drops do
				local chance = entry.chance[itemId]
				T.expect({ entry.id, itemId, type(chance) == "number" and chance > 0 and chance <= 1 })
					.toEqual({ entry.id, itemId, true })
			end
			local def = Monsters.get(entry.id)
			T.expect({ entry.id, #entry.variants })
				.toEqual({ entry.id, if def and def.king then 1 elseif def and def.elites then 2 else 0 })
			for _, variant in entry.variants do
				local key = ((def :: any).nameKeys :: any)[variant]
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
			if entry.ability then
				for _, key in { `ability.{entry.ability}.name`, `best.ability.{entry.ability}` } do
					T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
				end
			end
			T.expect({ entry.loreKey, pl[entry.loreKey] ~= nil, en[entry.loreKey] ~= nil })
				.toEqual({ entry.loreKey, true, true })
		end
		T.expect(Bestiary.freq(0.5)).toBe("often")
		T.expect(Bestiary.freq(BestiaryData.FREQ.sometimes)).toBe("sometimes")
		T.expect(Bestiary.freq(0.001)).toBe("rarely")
	end)

	T.it("every region has entries and a title achievement of its own", function()
		for _, region in BestiaryData.REGIONS do
			T.expect({ region, #BestiaryData.forRegion(region) > 0 }).toEqual({ region, true })
			-- merge powroty/kronika: the deed master_<region> gives the bestiary's title best_<region>
			local def = AchData.get(`master_{region}`) :: any
			T.expect({ region, def ~= nil and def.counter == "bestiaryRegions" and def.key == region })
				.toEqual({ region, true })
			local title = TitleData.get(def.reward.title) :: any
			T.expect({ region, title ~= nil and title.id == `best_{region}` and title.req.region == region })
				.toEqual({ region, true })
			-- the S151 title of the region stays only for whoever earned it (legacy: no deed gives it)
			local legacy = TitleData.get(`ach_lore_{region}`) :: any
			T.expect({ region, legacy ~= nil and legacy.legacy == true and AchData.get(legacy.req.id) == nil })
				.toEqual({ region, true })
		end
	end)

	T.it("the texts of the tab exist in both languages", function()
		local keys = {
			"best.toast.new",
			"best.toast.tier",
			"best.toast.next",
			"best.showOnMap",
			"best.drag",
			"best.known",
			"best.mastered",
			"title.src.bestiary",
		}
		for i = 1, 4 do
			table.insert(keys, `best.tier.{i}`)
			table.insert(keys, `best.toast.reveal{i}`)
		end
		for _, id in Bestiary.FILTERS do
			table.insert(keys, `best.filter.{id}`)
			table.insert(keys, `best.none.{id}`)
		end
		for _, word in { "often", "sometimes", "rarely" } do
			table.insert(keys, `best.freq.{word}`)
		end
		for _, sec in { "combat", "weak", "drops", "variants", "lore" } do
			table.insert(keys, `best.section.{sec}`)
		end
		for _, key in keys do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		for _, key in
			{
				"best.attack.melee",
				"best.attack.ranged",
				"best.damage.phys",
				"best.damage.magic",
			}
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		for _, entry in BestiaryData.list do
			for _, line in Bestiary.weaknesses(entry) do
				T.expect({ line.key, pl[line.key] ~= nil, en[line.key] ~= nil }).toEqual({ line.key, true, true })
			end
		end
	end)
end)

T.describe("Bestiary rules (S151c)", function()
	T.it("kills cross the tiers one by one and an unknown id or a bad count changes nothing", function()
		local _, character = fresh()
		local branch = character.ach
		T.expect(Bestiary.addKill(branch, "nobody", 1)).toBeNil()
		T.expect(Bestiary.addKill(branch, "wolf", -3)).toBeNil()
		local kill = Bestiary.addKill(branch, "wolf") :: any
		T.expect({ kill.kills, kill.from, kill.to }).toEqual({ 1, 0, 1 })
		kill = Bestiary.addKill(branch, "wolf", 8) :: any
		T.expect({ kill.kills, kill.from, kill.to }).toEqual({ 9, 1, 1 })
		kill = Bestiary.addKill(branch, "wolf") :: any
		T.expect({ kill.kills, kill.from, kill.to }).toEqual({ 10, 1, 2 })
		kill = Bestiary.addKill(branch, "wolf", 190) :: any
		T.expect({ kill.from, kill.to }).toEqual({ 2, 4 })
		T.expect(Bestiary.tier(branch, "wolf")).toBe(4)
		-- a boss: the first win is tier I, the third tier II
		kill = Bestiary.addKill(branch, "grimrok") :: any
		T.expect(kill.to).toBe(1)
		kill = Bestiary.addKill(branch, "grimrok", 2) :: any
		T.expect(kill.to).toBe(2)
	end)

	T.it("an old save keeps its kills: the new tiers follow from them at once (no migration)", function()
		-- kills from the old 10/100/1000 tiers: 120 wolves = tier 3 now (was 2), 1000 = master (was master)
		local branch: any = { b = { wolf = 120, boar = 1000, grimrok = 10 }, bd = {} }
		T.expect(Bestiary.tier(branch, "wolf")).toBe(3)
		T.expect(Bestiary.tier(branch, "boar")).toBe(4)
		T.expect(Bestiary.tier(branch, "grimrok")).toBe(3)
		local row = Bestiary.row(branch, BestiaryData.get("wolf") :: any)
		T.expect({ row.goal, row.mastered }).toEqual({ 200, false })
		T.expect(math.abs(row.pct - 70 / 150) < 1e-9).toBe(true)
	end)

	T.it("the filters: unknown ones, and close to the next tier (at most NEAR of the step missing)", function()
		local branch: any = { b = { wolf = 9, boar = 5, lynx = 200 }, bd = {} }
		local function row(id: string): any
			return Bestiary.row(branch, BestiaryData.get(id) :: any)
		end
		T.expect({ row("wolf").near, row("boar").near, row("lynx").near, row("rabbit").near })
			.toEqual({ true, false, false, false })
		T.expect(Bestiary.passes(row("rabbit"), "unknown")).toBe(true)
		T.expect(Bestiary.passes(row("wolf"), "unknown")).toBe(false)
		T.expect(Bestiary.passes(row("wolf"), "near")).toBe(true)
		T.expect(Bestiary.passes(row("boar"), "all")).toBe(true)
		T.expect(row("rabbit").levels).toEqual({ min = 1, max = 3 })
		local sum = Bestiary.summary(branch)
		T.expect({ sum.known, sum.mastered, sum.total }).toEqual({ 3, 1, #BestiaryData.list })
	end)

	T.it("named variants count apart; their names show once slain", function()
		local branch: any = { b = {}, bd = {} }
		T.expect(Bestiary.addVariant(branch, "wolf", "elite")).toBe(1)
		T.expect(Bestiary.addVariant(branch, "wolf", "elite")).toBe(2)
		T.expect(Bestiary.addVariant(branch, "wolf", "boss")).toBeNil()
		T.expect(Bestiary.addVariant(branch, "rabbit", "elite2")).toBeNil()
		T.expect(Bestiary.addVariant(branch, "grimrok", "elite2")).toBeNil()
		Bestiary.addKill(branch, "wolf", 2)
		local view = Bestiary.view(branch, "wolf") :: Bestiary.View
		T.expect(view.variants).toEqual({
			{ variant = "elite", kills = 2, nameKey = "monster.wolf.elite" },
			{ variant = "elite2", kills = 0, nameKey = nil },
		})
		T.expect(view.variantsSeen).toBe(1)
		-- garbage is repaired
		local bad: any = { b = {}, bd = {}, bv = { wolf = 5, boar = { elite = -2 } } }
		Bestiary.repair(bad)
		T.expect(bad.bv).toEqual({ wolf = {}, boar = { elite = 0 } })
	end)

	T.it("the view reveals more with every tier", function()
		local _, character = fresh()
		local branch = character.ach
		local view = Bestiary.view(branch, "wolf") :: any
		T.expect({ view.known, view.nameKey, view.family, view.attack, view.weak, view.loreKey })
			.toEqual({ false, nil, nil, nil, nil, nil })
		-- the levels show before the first kill (the silhouette's hint), the next tier is the look
		T.expect({ view.levels.min, view.nextKey, view.left }).toEqual({ 2, "best.tier.1", 1 })
		Bestiary.addKill(branch, "wolf", 1)
		view = Bestiary.view(branch, "wolf") :: any
		T.expect({ view.known, view.nameKey, view.family, view.attack })
			.toEqual({ true, "monster.wolf.normal", "animal", nil })
		T.expect({ view.nextKey, view.left }).toEqual({ "best.tier.2", 9 })
		Bestiary.addKill(branch, "wolf", 9)
		view = Bestiary.view(branch, "wolf") :: any
		T.expect({ view.attack ~= nil, view.ability, view.weak })
			.toEqual({ true, { id = "leap", nameKey = "ability.leap.name", hintKey = "best.ability.leap" }, nil })
		Bestiary.addKill(branch, "wolf", 40)
		view = Bestiary.view(branch, "wolf") :: any
		T.expect({ view.weak ~= nil, view.loreKey }).toEqual({ true, nil })
		Bestiary.addKill(branch, "wolf", 150)
		view = Bestiary.view(branch, "wolf") :: any
		T.expect({ view.mastered, view.pct, view.loreKey, view.nextKey, view.left })
			.toEqual({ true, 1, "monster.wolf.lore", nil, 0 })
		T.expect(#view.steps).toBe(4)
	end)

	T.it("only the entry's own drops count as seen, once", function()
		local _, character = fresh()
		local branch = character.ach
		local own = (BestiaryData.get("wolf") :: any).drops[1]
		T.expect(Bestiary.addDrops(branch, "wolf", { own, "sword1h_1", own, 5 })).toEqual({ own })
		T.expect(Bestiary.addDrops(branch, "wolf", { own })).toEqual({})
		-- the drops show from their first drop, before any tier
		local view = Bestiary.view(branch, "wolf") :: any
		T.expect(view.drops[1]).toEqual({ id = own, seen = true })
		T.expect(view.dropsSeen).toBe(1)
		for i = 2, #view.drops do
			T.expect(view.drops[i].seen).toBe(false)
		end
		-- how often: from the master tier, only for the seen ones
		Bestiary.addKill(branch, "wolf", 200)
		view = Bestiary.view(branch, "wolf") :: any
		T.expect(view.drops[1].freq).toBe(Bestiary.freq((BestiaryData.get("wolf") :: any).chance[own]))
		T.expect(view.drops[2].freq).toBeNil()
		T.expect(Bestiary.addDrops(branch, "nobody", { own })).toEqual({})
	end)

	T.it("weaknesses follow the numbers: armour, magic resistance, dodge and the element of the blows", function()
		local function keys(id: string): { [string]: boolean }
			local out: { [string]: boolean } = {}
			for _, line in Bestiary.weaknesses(BestiaryData.get(id) :: any) do
				out[line.key] = true
			end
			return out
		end
		-- armored (defMul only) -> magic; warded (mresMul only) -> weapons; agile -> skills
		local armored, warded, agile
		for _, def in Monsters.list do
			if def.defence == "armored" then
				armored = def.id
			elseif def.defence == "warded" then
				warded = def.id
			elseif def.defence == "agile" then
				agile = def.id
			end
		end
		T.expect(keys(armored)["best.weak.magic"]).toBe(true)
		T.expect(keys(warded)["best.weak.phys"]).toBe(true)
		T.expect(keys(agile)["best.weak.skills"]).toBe(true)
		T.expect(keys("rabbit")["best.weak.none"]).toBe(true)
	end)

	T.it("the family bonus: +FAMILY_PCT per mastered entry, never above FAMILY_CAP", function()
		local _, character = fresh()
		local branch = character.ach
		T.expect(Bestiary.familyBonus(branch)).toEqual({})
		Bestiary.addKill(branch, "wolf", 199)
		T.expect(Bestiary.familyBonus(branch)).toEqual({})
		Bestiary.addKill(branch, "wolf", 1)
		T.expect(Bestiary.familyBonus(branch)).toEqual({ animal = BestiaryData.FAMILY_PCT })
		for _, entry in BestiaryData.list do
			if entry.family == "animal" then
				Bestiary.addKill(branch, entry.id, 200)
			end
		end
		T.expect(Bestiary.familyBonus(branch)).toEqual({ animal = BestiaryData.FAMILY_CAP })
	end)

	T.it("points: each reached tier (the bestiary's own, apart from the Kronika's Glory)", function()
		local _, character, st = fresh()
		Bestiary.addKill(st.chr, "wolf", 10)
		local wolf = BestiaryData.get("wolf") :: any
		T.expect(Bestiary.points(st.chr)).toBe(wolf.points[1] + wolf.points[2])
		T.expect(AchievementView.summary(st).glory).toBe(0)
		-- the client's read-only state sees the same
		local view = AchievementView.read(nil, character)
		T.expect(Bestiary.points(view.chr)).toBe(wolf.points[1] + wolf.points[2])
	end)

	T.it("regions: progress in tiers, complete with every entry mastered", function()
		local _, _, st = fresh()
		local done, max = Bestiary.regionProgress(st.chr, "meadows")
		T.expect(done).toBe(0)
		T.expect(max).toBe(#BestiaryData.forRegion("meadows") * 4)
		master(st.chr, "meadows")
		T.expect(Bestiary.regionComplete(st.chr, "meadows")).toBe(true)
		T.expect(Bestiary.completeRegions(st.chr)).toEqual({ "meadows" })
		local rows = Bestiary.regions(st.chr)
		T.expect({ rows[1].complete, rows[1].pct, rows[2].complete }).toEqual({ true, 1, false })
	end)

	T.it("a mastered region unlocks its bestiary title without the achievements; every region the master's", function()
		local _, character = fresh()
		for _, region in BestiaryData.REGIONS do
			local def = TitleData.get(`best_{region}`) :: any
			T.expect({ region, def ~= nil and def.req.kind == "bestiary" and def.rarity ~= nil })
				.toEqual({ region, true })
			T.expect({ def.nameKey, pl[def.nameKey] ~= nil, en[def.nameKey] ~= nil })
				.toEqual({ def.nameKey, true, true })
		end
		T.expect(Titles.isUnlocked(character, "best_meadows")).toBe(false)
		master(character.ach, "meadows")
		T.expect(Titles.isUnlocked(character, "best_meadows")).toBe(true)
		T.expect(Titles.isUnlocked(character, "best_all")).toBe(false)
		for _, region in BestiaryData.REGIONS do
			master(character.ach, region)
		end
		T.expect(Titles.isUnlocked(character, "best_all")).toBe(true)
		T.expect((TitleData.get("best_all") :: any).rarity).toBe("legendary")
	end)

	T.it("the map target: a monster's home area or cave, a dungeon boss's gate, the world boss's barrow", function()
		for _, entry in BestiaryData.list do
			local where = Bestiary.where(entry.id)
			T.expect({ entry.id, where ~= nil }).toEqual({ entry.id, true })
			if where then
				local card = where.card :: any
				local kind = if entry.boss
					then (if (Bosses.get(entry.id) :: any).world then "worldboss" else "dungeon")
					else "monster"
				T.expect({ entry.id, card.kind }).toEqual({ entry.id, kind })
			end
		end
		T.expect(Bestiary.where("nobody")).toBeNil()
	end)

	T.it("a complete region grants its achievement (event and catch-up), the title follows", function()
		local account, character, st = fresh()
		local entries = Achievements.entriesFor("bestiary", { region = "meadows" })
		T.expect(#entries).toBe(1)
		Achievements.applyAll(st, entries)
		T.expect(table.find(Achievements.allPending(st), "master_meadows") ~= nil).toBe(true)
		-- the catch-up proves it from the save
		local account2, character2, st2 = fresh()
		master(st2.chr, "duskwood")
		local pending = Achievements.applyAll(st2, Achievements.backfill(account2, character2))
		T.expect(table.find(pending, "master_duskwood") ~= nil).toBe(true)
		T.expect(table.find(pending, "master_meadows")).toBeNil()
		local _ = account
		local _ = character
	end)

	T.it("the drop event feeds no counter; garbage branches are repaired", function()
		T.expect(Achievements.entriesFor("drop", { monsterId = "wolf", ids = { "wolf_pelt" } })).toEqual({})
		T.expect(Achievements.entriesFor("bestiary", { region = "" })).toEqual({})
		local account: any = AccountSchema.accountTemplate()
		local character: any = AccountSchema.characterTemplate()
		character.ach = { b = { wolf = -4, boar = "x" }, bd = { wolf = 3 } }
		local st = Achievements.state(account, character)
		T.expect(st.chr.b).toEqual({ wolf = 0, boar = 0 })
		T.expect(st.chr.bd).toEqual({ wolf = {} })
	end)

	T.it("the save template has the bestiary tables (no migration)", function()
		local character: any = AccountSchema.characterTemplate()
		T.expect(character.ach.b).toEqual({})
		T.expect(character.ach.bd).toEqual({})
		T.expect(character.ach.bv).toEqual({})
		T.expect(character.ach.rec).toEqual({})
	end)
end)
