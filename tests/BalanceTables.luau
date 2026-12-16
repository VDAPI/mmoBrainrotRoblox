--!strict
-- Tables of the balance report (S83): the same code builds docs/BALANS.md (tools/balance_report.luau), the 1-20
-- fixture (tests/fixtures/balance_1_20.json) and checks it (tests/balance1_20.spec.luau), so the numbers can never
-- drift between them.
--
--   tables1_20()           the S32 report tables of levels 1-20, in report order (band "1-20")
--   tablesBand(lo, hi)     the S83 world model tables of a band 20-45 / 45-70 / 70-100 (levels lo, lo + 5, ..., hi)
--   tablesItems()          S84: items, upgrades and materials, loot and luck, monster defence 20-100 (bands
--                          "S84-items", "S84-upgrades", "S84-loot", "S84-defence"; tests/fixtures/balance_items.json)
--   tablesSkills()         S85: T-SK1..6 of the class bases and reference builds (band "S85-skills"; tests/SkillModel)
--   tablesPaths()          S86: classes and paths (band "S86-paths"; tests/SkillModel; tests/fixtures/balance_paths.json)
--   values(tables, fixtureOnly?)  flat map "title|label|column" -> number (NaN cells skipped: JSON stores them as
--                          null); fixtureOnly skips tables and rows marked fixture = false
--
-- A cell's fmt: "i" integer, "1" one decimal, "2" two decimals, "%" percent, "s" seconds (one decimal).

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local B = require("./Balance")
local Bosses = require("../src/shared/Data/Bosses")
local Exp = require("../src/shared/Logic/Exp")
local Items = require("../src/shared/Data/Items")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local PartyLoot = require("../src/shared/Logic/PartyLoot")
local Potions = require("../src/shared/Logic/Potions")
local Rarities = require("../src/shared/Data/Rarities")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local Spawns = require("../src/shared/Data/Spawns")

local BalanceTables = {}

-- S84: low / high = the cell's target band (the report prints a value outside it in bold)
export type Cell = { key: string, value: number, fmt: string, low: number?, high: number? }
export type Row = { label: string, cells: { Cell }, fixture: boolean? }
export type Table = {
	title: string,
	note: string?,
	columns: { string },
	rows: { Row },
	band: string,
	fixture: boolean?,
}

export type Builder = {
	tables: { Table },
	section: (title: string, columns: { string }, note: string?, fixture: boolean?) -> (),
	row: (label: string, cells: { { any } }, fixture: boolean?) -> (),
}

-- Collects tables of one band; a cell's key is "title|label|column" (the column name, or its index past the end).
function BalanceTables.builder(band: string): Builder
	local tables: { Table } = {}
	local current: Table? = nil
	local self: Builder
	self = {
		tables = tables,
		section = function(title: string, columns: { string }, note: string?, fixture: boolean?)
			local t: Table =
				{ title = title, note = note, columns = columns, rows = {}, band = band, fixture = fixture }
			current = t
			table.insert(tables, t)
		end,
		row = function(label: string, cells: { { any } }, fixture: boolean?)
			local t = current :: Table
			local out: { Cell } = {}
			for i, c in cells do
				local key = `{t.title}|{label}|{t.columns[i + 1] or i}`
				table.insert(out, {
					key = key,
					value = c[1] :: number,
					fmt = (c[2] or "i") :: string,
					low = c[3] :: number?,
					high = c[4] :: number?,
				})
			end
			table.insert(t.rows, { label = label, cells = out, fixture = fixture })
		end,
	}
	return self
end

function BalanceTables.values(tables: { Table }, fixtureOnly: boolean?): { [string]: number }
	local out: { [string]: number } = {}
	for _, t in tables do
		if not (fixtureOnly and t.fixture == false) then
			for _, r in t.rows do
				if not (fixtureOnly and r.fixture == false) then
					for _, c in r.cells do
						if c.value == c.value then
							out[c.key] = c.value
						end
					end
				end
			end
		end
	end
	return out
end

-- The report tables of levels 1-20 (S32, S33), unchanged titles, labels, columns and formats.
function BalanceTables.tables1_20(): { Table }
	local tb = BalanceTables.builder("1-20")
	local section, row = tb.section, tb.row
	local LEVELS = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 }
	local KEY_LEVELS = { 1, 2, 5, 10, 15, 18, 20 }

	section("Gracz z ekwipunkiem na poziomie (Zwykły, ilvl = poziom − 2)", {
		"poziom",
		"Wojownik HP",
		"Wojownik DPS",
		"Łowca HP",
		"Łowca DPS",
		"Mag HP",
		"Mag DPS",
		"Kapłan HP",
		"Kapłan DPS",
	}, "DPS z 1–2 umiejętnościami (×1,2) przeciw zwykłemu potworowi tego samego poziomu.")
	for _, L in LEVELS do
		local cells = {}
		for _, c in B.CLASSES do
			local p = B.player(c, L)
			local m = B.monster(B.GENERIC, L)
			table.insert(cells, { p.values.maxHp, "i" })
			table.insert(cells, { B.dps(p, m), "i" })
		end
		row(tostring(L), cells)
	end

	section(
		"Zwykły potwór (mnożniki rodzaju 1)",
		{ "poziom", "HP", "atak", "pancerz", "EXP", "złoto", "EXP do poziomu" }
	)
	for _, L in LEVELS do
		local m = B.monster(B.GENERIC, L)
		row(tostring(L), {
			{ m.maxHp, "i" },
			{ m.attack, "1" },
			{ m.armor, "i" },
			{ B.killExp(L, B.GENERIC, L), "i" },
			{ B.killGold(L, B.GENERIC, L), "1" },
			{ Exp.expToNext(L), "i" },
		})
	end

	section("1 na 1 z potworem na poziomie gracza", {
		"poziom",
		"Wojownik s",
		"Wojownik HP",
		"Łowca s",
		"Łowca HP",
		"Mag s",
		"Mag HP",
		"Kapłan s",
		"Kapłan HP",
	}, "Cel: 6–10 s, 12–25% HP.")
	for _, L in LEVELS do
		local cells = {}
		for _, c in B.CLASSES do
			local f = B.duel(B.player(c, L), B.monster(B.GENERIC, L))
			table.insert(cells, { f.seconds, "s" })
			table.insert(cells, { f.hpLost, "%" })
		end
		row(tostring(L), cells)
	end

	section("Grupy na poziomie gracza (strata HP na całe starcie)", {
		"klasa · poziom",
		"1",
		"2",
		"3",
		"4",
		"średnio",
		"czas średnio s",
	}, "Wagi rozmiarów z `AreaSpawns`. Cel: średnio 35–60% (Mag ≤ 70%), grupa 4 ≤ 110%.")
	for _, c in B.CLASSES do
		for _, L in KEY_LEVELS do
			local g = B.expectedGroup(B.player(c, L), B.GENERIC, L)
			row(`{c} {L}`, {
				{ g.bySize[1].hpLost, "%" },
				{ g.bySize[2].hpLost, "%" },
				{ g.bySize[3].hpLost, "%" },
				{ g.bySize[4].hpLost, "%" },
				{ g.hpLost, "%" },
				{ g.seconds, "s" },
			})
		end
	end

	section("Trzy wilki na poziomie gracza (bez umiejętności)", { "klasa · poziom", "s", "HP" })
	do
		local skill = B.SKILL_DPS
		B.SKILL_DPS = 1
		for _, c in B.CLASSES do
			for _, L in { 3, 5, 6 } do
				local f = B.groupFight(B.player(c, L), B.group("wolf", L, 3))
				row(`{c} {L}`, { { f.seconds, "s" }, { f.hpLost, "%" } })
			end
		end
		B.SKILL_DPS = skill
	end

	section("Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)", {
		"poziom",
		"k=0 s",
		"k=0 HP",
		"k=4 s",
		"k=4 HP",
		"k=9 s",
		"k=9 HP",
		"start s",
		"start HP",
	}, "Cel dla k ≤ 9: ≤ 15 s, ≤ 35% HP. „start” = tylko broń i napierśnik z poziomu 1.")
	for _, L in { 5, 10, 14, 15, 20 } do
		local cells = {}
		for _, k in { 0, 4, 9 } do
			local f = B.duel(B.player("Warrior", L, { ilvl = math.max(1, L - k) }), B.monster(B.GENERIC, L))
			table.insert(cells, { f.seconds, "s" })
			table.insert(cells, { f.hpLost, "%" })
		end
		local items = {
			{ uid = "s", id = "sword1h_1", rarity = 1, ilvl = 1, bonuses = {}, up = 0, bound = false, n = 1 },
			{ uid = "a", id = "armor_heavy_1", rarity = 1, ilvl = 1, bonuses = {}, up = 0, bound = false, n = 1 },
		}
		local f = B.duel(B.playerFromItems("Warrior", L, items), B.monster(B.GENERIC, L))
		table.insert(cells, { f.seconds, "s" })
		table.insert(cells, { f.hpLost, "%" })
		row(tostring(L), cells)
	end

	section("Elity solo (poziom spawnera = poziom gracza, +2)", {
		"klasa · poziom",
		"s",
		"HP",
	}, "Cel: 20–35 s, 60–90% HP (z miksturą wygrywa).")
	for _, c in B.CLASSES do
		for _, L in { 10, 15, 18, 20 } do
			local f = B.elite(B.player(c, L), B.GENERIC, L)
			-- S91: Elita na 20. ma poziom 22 (krzywe 20-45 S87 / S92), asertowane w balance.spec
			row(`{c} {L}`, { { f.seconds, "s" }, { f.hpLost, "%" } }, if L == 20 then false else nil)
		end
	end

	section("Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)", {
		"rodzaj · poziom spawnera",
		"solo s",
		"solo HP",
		"2 graczy s",
		"2 graczy HP",
		"3 graczy s",
		"3 graczy HP",
	}, "Cel: 2–3 graczy na poziomie. Połowa ciosów specjalnych trafia.")
	for _, spec in { { "bandit", 12 }, { "goblinScout", 16 }, { "caveSpider", 18 }, { "goblinShaman", 18 } } do
		local kind, L = spec[1] :: string, spec[2] :: number
		local pl = math.min(20, L + 2)
		local w, m, h = B.player("Warrior", pl), B.player("Mage", pl), B.player("Hunter", pl)
		local solo = B.elite2({ w }, kind, L)
		local duo = B.elite2({ w, m }, kind, L)
		local trio = B.elite2({ w, m, h }, kind, L)
		-- S91: Elita II spawnera 18 ma poziom 22 (krzywe S87 / S92), asertowane w balance.spec
		row(`{kind} {L}`, {
			{ solo.seconds, "s" },
			{ solo.hpLost, "%" },
			{ duo.seconds, "s" },
			{ duo.hpLost, "%" },
			{ trio.seconds, "s" },
			{ trio.hpLost, "%" },
		}, if L + 4 > 20 then false else nil)
	end

	section(
		"Grimrok (poziom 20)",
		{
			"drużyna",
			"HP bossa",
			"walka min",
			"max cios Mag",
			"max cios Wojownik",
			"zwykły cios Mag",
			"tank HP/min",
		},
		"S134: HP bossa bez skalowania z drużyną (`Bosses.HP_BASE`); cele bossów 2.0 w `Balance.targetsS134` (5 graczy 3–4,5 min, 3 graczy 5–7,5 min). Największy cios = atak, którego nie da się uniknąć (bez wielkich ciosów i mechanik). 75% czasu na biciu."
	)
	do
		local order = { "Warrior", "Mage", "Hunter", "Cleric", "Warrior" }
		for _, n in { 1, 2, 3, 4, 5 } do
			local team = {}
			for i = 1, n do
				table.insert(team, B.player(order[i], 19))
			end
			local r = B.boss("grimrok", team)
			local mageShare, warriorShare, mageBasic = 0 / 0, r.biggest[1].share, 0 / 0
			for _, b in r.biggest do
				if b.classId == "Mage" then
					mageShare, mageBasic = b.share, b.basic
				end
			end
			if n == 1 then
				local mage = B.boss("grimrok", { B.player("Mage", 19) })
				mageShare, mageBasic = mage.biggest[1].share, mage.biggest[1].basic
			end
			row(`{n}`, {
				{ r.hp, "i" },
				{ r.seconds / 60, "1" },
				{ mageShare, "%" },
				{ warriorShare, "%" },
				{ mageBasic, "%" },
				{ r.tankHpPerMinute, "%" },
			})
		end
	end

	section("Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)", {
		"klasa · poziom",
		"Unikatowy",
		"Heroiczny",
		"Legendarny",
		"Mityczny",
	}, "Moc = √(DPS × efektywne HP). Cel: Unikatowy +8–15%, Heroiczny +15–25%, Legendarny +25–40%.")
	for _, c in B.CLASSES do
		for _, L in { 5, 10, 20 } do
			row(`{c} {L}`, {
				{ B.rarityGain(c, L, Rarities.UNIQUE), "%" },
				{ B.rarityGain(c, L, Rarities.HEROIC), "%" },
				{ B.rarityGain(c, L, Rarities.LEGENDARY), "%" },
				{ B.rarityGain(c, L, Rarities.MYTHIC), "%" },
			})
		end
	end

	section("Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)", {
		"broń",
		"moc / domyślny zestaw",
	}, "Cel: ±3%.")
	do
		local pairs = {
			{ "Warrior", "sword1h", "shield" },
			{ "Warrior", "sword2h", false },
			{ "Warrior", "axe2h", false },
			{ "Warrior", "hammer2h", false },
			{ "Warrior", "spear2h", false },
			{ "Mage", "wand", "orb" },
			{ "Mage", "wand", "tome" },
			{ "Mage", "staff", false },
			{ "Mage", "runestaff", false },
			{ "Cleric", "mace1h", "shield" },
			{ "Cleric", "mace1h", "relic" },
			{ "Cleric", "holystaff", false },
		}
		local base: { [string]: number } = {}
		for _, c in B.CLASSES do
			base[c] = B.power(B.player(c, 20))
		end
		for _, spec in pairs do
			local c, w, o = spec[1] :: string, spec[2] :: string, spec[3] :: any
			local p = B.player(c, 20, { weapon = w, offhand = o })
			row(`{c} {w}{if o then " + " .. o else ""}`, { { B.power(p) / base[c], "2" } })
		end
	end

	section("Tempo (Wojownik): zabicia i czas na poziom", {
		"poziom · rodzaj",
		"EXP/zabicie",
		"zabicia",
		"s/zabicie",
		"godziny",
		"EXP/h",
		"złoto/h",
		"odpoczynek",
	}, "Grupy rodzaju z poziomu, odpoczynek z regeneracji 0,5%/s, 1 s przerwy i 6 s marszu; EXP z questów odjęty.")
	for _, L in { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19 } do
		local pace = B.pace("Warrior", L)
		row(`{L} {pace.kind}`, {
			{ pace.expPerKill, "i" },
			{ pace.kills, "i" },
			{ pace.secondsPerKill, "s" },
			{ pace.hours, "2" },
			{ pace.expPerHour, "i" },
			{ pace.goldPerHour, "i" },
			{ pace.restShare, "%" },
		})
	end

	section("Złoto 1→20 (Wojownik)", {
		"poziom",
		"z zabić",
		"ze sprzedaży dropu",
		"z questów",
		"mikstury",
		"+1 broni",
		"+1…+3 broni",
		"+1…+9 broni",
	}, "Ulepszanie broni ilvl = poziom − 2, oczekiwana liczba prób (bez spadków).")
	do
		local eco = B.economy("Warrior", 20)
		for _, r in eco.rows do
			row(tostring(r.level), {
				{ r.kills, "i" },
				{ r.drops, "i" },
				{ r.pace.questGold, "i" },
				{ r.potions, "i" },
				{ r.up1, "i" },
				{ r.up3, "i" },
				{ r.up9, "i" },
			})
		end
		row("suma", {
			{ eco.killGold, "i" },
			{ eco.dropGold, "i" },
			{ eco.questGold, "i" },
			{ eco.potionGold, "i" },
			{ 0 / 0, "i" },
			{ eco.upgradeGold, "i" },
			{ 0 / 0, "i" },
		})
	end

	section("Kara złota za różnicę poziomów (gracz 20)", { "poziom potwora", "złoto", "EXP" })
	for _, L in { 10, 14, 15, 18, 20 } do
		row(tostring(L), { { B.killGold(20, B.GENERIC, L), "1" }, { B.killExp(20, B.GENERIC, L), "1" } })
	end

	section("Rodzaje Łąk: nagroda względem wytrzymałości", {
		"rodzaj",
		"mnożnik HP",
		"mnożnik ataku",
		"szybkość",
		"mnożnik nagrody",
		"EXP/s ÷ zwykły",
	}, "EXP na sekundę walki 1 na 1 (Wojownik) na środkowym poziomie rodzaju względem potwora z mnożnikami 1.")
	for _, def in Monsters.list do
		if def.region == 1 then
			local L = math.floor((def.levels.min + def.levels.max) / 2)
			local p = B.player("Warrior", L)
			local f = B.duel(p, B.monster(def, L))
			local g = B.duel(p, B.monster(B.GENERIC, L))
			row(def.id, {
				{ def.hpMul, "2" },
				{ def.atkMul, "2" },
				{ def.speed, "2" },
				{ B.kindReward(def), "2" },
				{ (B.killExp(L, def, L) / f.seconds) / (B.killExp(L, B.GENERIC, L) / g.seconds), "2" },
			})
		end
	end

	section("Drop: poziom przedmiotów i rzadkości", {
		"poziom",
		"śr. ilvl zwykłego",
		"da się założyć",
		"śr. ilvl Elity",
		"śr. ilvl Elity II",
		"zabicia (grind + questy)",
		"Unikatowe do klasy/poziom",
		"Heroiczne do klasy/h (Elity)",
	}, "Wojownik. Elity: walka + odpoczynek do pełna + marsz; Unikatowe ze zwykłych potworów z poziomu.")
	for _, L in KEY_LEVELS do
		local pace = B.pace("Warrior", L)
		local kills = pace.kills + B.questKills(L)
		-- S91: na 20. Heroiki z Elit poziomu 22 (krzywe S87 / S92), asertowane w balance.spec (wiersz 20 poza fixture)
		row(tostring(L), {
			{ B.dropIlvl(L, "normal"), "1" },
			{ B.wearableShare(L), "%" },
			{ B.dropIlvl(L, "elite"), "1" },
			{ B.dropIlvl(L, "elite2"), "1" },
			{ kills, "1" },
			{ kills * B.itemsPerKill("normal", Rarities.UNIQUE), "2" },
			{ 3600 / B.eliteCadence("Warrior", L) * B.itemsPerKill("elite", Rarities.HEROIC), "2" },
		}, if L == 20 then false else nil)
	end

	section("Elita II: przedmioty na zabicie", { "rzadkość", "na zabicie (do klasy)" })
	for _, r in { Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY } do
		row(Rarities.get(r).key, { { B.itemsPerKill("elite2", r), "2" } })
	end

	section("Ceny", { "przedmiot", "cena kupna", "wartość" })
	for _, id in
		{
			"potion_hp_1",
			"potion_hp_2",
			"potion_hp_3",
			"backpack_30",
			"backpack_45",
			"backpack_60",
			"stone_return",
			"scroll_protection",
		}
	do
		local def = Items.get(id) :: any
		if def then
			local item = {
				uid = "x",
				id = id,
				rarity = def.rarity or 1,
				ilvl = def.level,
				bonuses = {},
				up = 0,
				bound = false,
				n = 1,
			}
			row(id, { { def.buyPrice or 0, "i" }, { ItemValue.value(item :: any), "i" } })
		end
	end
	for _, L in { 5, 10, 15, 20 } do
		local def = Items.get(`sword1h_{Items.generate.tierFor(L)}`) :: any
		row(`miecz ilvl {L}`, {
			{ ItemValue.equipment(def, L, 1, 0) * ItemValue.BUY_MUL, "i" },
			{ ItemValue.equipment(def, L, 1, 0), "i" },
		})
	end

	-- S33: hunting ground profiles --------------------------------------------------------------------------------

	local PROFILE_LABELS =
		{ none = "brak", exp = "⚡ szybki exp", loot = "✦ lepszy drop", gold = "⛁ więcej złota" }

	section(
		"Expowiska z profilem: godzina expienia (Wojownik, S33)",
		{
			"poziom · profil",
			"s / zabicie",
			"EXP/h",
			"złoto/h (z dropem)",
			"monety/h",
			"przedmioty/h",
			"najlepsze/h",
		},
		"Cele (DESIGN §3.6): ⚡ ≥ 1,25× EXP/h ✦; ✦ ≥ 1,6× przedmiotów najwyższej rzadkości/h pozostałych; ⛁ ≥ 1,5× złota/h pozostałych (licząc sprzedaż dropu). Model: Logic/AreaRates (walka S32 + rozmiary grup, HP i atak profilu, odpoczynek, dojście do grupy krótsze przy szybszym respawnie)."
	)
	for _, L in { 4, 8, 12, 16, 19 } do
		for _, id in { "none", "exp", "loot", "gold" } do
			local r = B.areaRates("Warrior", L, if id == "none" then nil else id)
			row(`{L} · {PROFILE_LABELS[id]}`, {
				{ r.secondsPerKill, "s" },
				{ r.expPerHour, "i" },
				{ r.goldPerHour, "i" },
				{ r.coinGoldPerHour, "i" },
				{ r.itemsPerHour, "1" },
				{ r.topPerHour, "2" },
			})
		end
	end
	for _, L in { 30, 55, 85 } do
		for _, id in { "none", "exp", "loot", "gold" } do
			local r = B.areaRates("Warrior", L, if id == "none" then nil else id, B.GENERIC)
			row(`{L} (rodzaj 1) · {PROFILE_LABELS[id]}`, {
				{ r.secondsPerKill, "s" },
				{ r.expPerHour, "i" },
				{ r.goldPerHour, "i" },
				{ r.coinGoldPerHour, "i" },
				{ r.itemsPerHour, "1" },
				{ r.topPerHour, "2" },
			}, false)
		end
	end

	section(
		"Potwory na mapach regionów (wszystkie grupy żywe naraz, S33)",
		{ "mapa", "bez profili", "z profilami" },
		nil,
		false
	)
	for _, mapId in { "meadows", "duskwood", "ashen", "frostpeak" } do
		local data = Areas.byMap[mapId]
		local plain = table.clone(data) :: any
		plain.areas = {}
		for _, area in data.areas do
			local copy = table.clone(area) :: any
			copy.profile = nil
			table.insert(plain.areas, copy)
		end
		local function count(list: { any }): number
			local n = 0
			for _, spawner in list do
				n += spawner.count
			end
			return n
		end
		row(mapId, {
			{ count(AreaSpawns.region(plain, (Maps.get(mapId) :: any).size)), "i" },
			{ count(Spawns.byMap[mapId]), "i" },
		})
	end

	-- S91 (H3): the tables of the 1-20 retune. `fixture = false` (-- S91: <why>, asserted in balance.spec) marks the
	-- rows that depend on S92's data: fights with a monster above level 20 and the window pace at 20 and 21.
	local SkillModel = (require :: any)("./SkillModel")

	section(
		"Gracz z węzłami rzędów 1–3 (S91)",
		{
			"klasa · poziom · build",
			"1 na 1 s",
			"1 na 1 HP",
			"grupa średnio HP",
			"grupa 4 HP",
			"Elita s",
			"Elita HP",
		},
		"Gracz konwencji S32 (Zwykły, ilvl = poziom − 2, `Balance.statsFor`) z pasywkami węzłów buildu wzorcowego przyciętego do poziomu (`Balance.buildsAt`; buildy z tym samym zestawem węzłów raz). Elita tylko Wojownik, Łowca, Mag."
	)
	for _, c in B.CLASSES do
		for _, L in { 10, 15, 18, 20 } do
			for _, v in B.buildsAt(c, L) do
				if v.nodes then
					local p = B.player(c, L, { nodes = v.nodes })
					local m = B.monster(B.GENERIC, L)
					local f = B.duel(p, m)
					local g = B.expectedGroup(p, B.GENERIC, L)
					local cells: { { any } } = {
						{ f.seconds, "s" },
						{ f.hpLost, "%" },
						{ g.hpLost, "%" },
						{ g.bySize[4].hpLost, "%" },
					}
					local elite = c ~= "Cleric"
					if elite and L < 20 then
						local e = B.elite(p, B.GENERIC, L)
						table.insert(cells, { e.seconds, "s" })
						table.insert(cells, { e.hpLost, "%" })
					end
					row(`{c} {L} {v.key}`, cells)
					if elite and L == 20 then
						-- S91: Elita na 20. ma poziom 22 (krzywe 20-45 S87 / S92), asertowane w balance.spec
						local e = B.elite(p, B.GENERIC, L)
						local nan = 0 / 0
						row(`{c} {L} {v.key} (Elita, poziom 22)`, {
							{ nan, "s" },
							{ nan, "%" },
							{ nan, "%" },
							{ nan, "%" },
							{ e.seconds, "s" },
							{ e.hpLost, "%" },
						}, false)
					end
				end
			end
		end
	end

	section(
		"Tempo: model okna od 1. poziomu (S91)",
		{
			"poziom",
			"h",
			"m (średnia h z 5 poziomów)",
			"m / m − 1",
			"EXP zadań poziomu",
			"EXP przeniesione",
			"h / h − 1",
		},
		"`Balance.paceWindowAt` (Wojownik, rodzaj zwykły, odpoczynek, bez zadań z bossem): zadanie główne płaci na poziomach od swojego do poziomu przed następnym zadaniem głównym (proporcjonalnie do `Exp.expToNext`), poboczne × `SIDE_SHARE` w swoim paśmie, nadmiar EXP przechodzi dalej. Wiersze 20 i 21 zależą od zadań Boru (S92), poza fixture."
	)
	for L = 1, 21 do
		local w = B.paceWindowAt("Warrior", L)
		local m = B.paceWindowMean("Warrior", L)
		local prev = if L > 1 then B.paceWindowMean("Warrior", L - 1) else 0
		local ratio = if prev > 1e-6 then m / prev else 0 / 0 -- no ratio after levels paid in full by the tutorial
		local prevH = if L > 1 then B.paceWindowAt("Warrior", L - 1).hours else 0
		local raw = if prevH > 1e-6 then w.hours / prevH else 0 / 0
		-- S91: h(20), m(20) i krok 19 -> 20 zależą od `toDuskwood` (S92), asertowane w balance.spec
		row(
			tostring(L),
			{ { w.hours, "2" }, { m, "2" }, { ratio, "2" }, { w.questExp, "i" }, { w.carryIn, "i" }, { raw, "2" } },
			if L >= 20 then false else nil
		)
	end
	do
		local sum, sumBoss, sumKind = 0, 0, 0
		for L = 1, 19 do
			sum += B.paceWindowAt("Warrior", L).hours
			sumBoss += B.paceWindowAt("Warrior", L, { withBossQuests = true }).hours
			sumKind += B.paceWindowAt("Warrior", L, { kind = "kindAt" }).hours
		end
		row("suma 1–19", { { sum, "2" }, { 0 / 0, "2" }, { 0 / 0, "2" }, { 0 / 0, "i" }, { 0 / 0, "i" } })
		row("suma 1–19 z zadaniem Grimroka", { { sumBoss, "2" }, { 0 / 0, "2" } })
		row("suma 1–19 z rodzajami Łąk (`kindAt`)", { { sumKind, "2" }, { 0 / 0, "2" } })
	end

	section(
		"Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)",
		{ "klasa · build · poziom", "R1", "T-SK2", "T-SK3", "DPS 1 cel 60 s", "grupa 3 × 8 s", "maks. HP", "EHP" },
		"`tests/SkillModel.luau`: podstawa klasy na rangach z poziomu, buildy wzorcowe przycięte do poziomu (10 punktów na 20.), ekwipunek konwencji. Kotwica L20 w tabeli niżej."
	)
	for _, c in B.CLASSES do
		for _, build in SkillModel.builds(c) do
			local levels = if build.base then { 5, 10, 15 } else { 10, 15 }
			for _, L in levels do
				local m = SkillModel.metrics(build, L)
				row(`{c} {build.key} {L}`, {
					{ m.r1, "2" },
					{ m.tsk2, "2" },
					{ m.tsk3, "2" },
					{ m.single60, "i" },
					{ m.aoe3burst, "i" },
					{ m.maxHp, "i" },
					{ m.ehp, "1" },
				})
			end
		end
	end

	section(
		"Kotwica L20 (S91)",
		{
			"klasa · build",
			"R1",
			"T-SK2",
			"T-SK3",
			"DPS 1 cel 60 s",
			"grupa 3 × 8 s",
			"maks. HP",
			"EHP",
			"T-SK4 / T-SK5",
		},
		"Stan po przestrojeniu 1–20 (S91): podstawa klasy bez ścieżki głównej i każdy build wzorcowy przycięty do L20 (ścieżka główna świeżo wybrana, 10 punktów). T-SK4 dla Maga, T-SK5 (Leczenie na Obrońcy) dla Kapłana. Od S91 każda zmiana tej tabeli to wpis w `ALLOWED_1_20_DIFFS`; S92–S94 asertują strażniki T-SK względem tych liczb (`SkillModel.guards`)."
	)
	for _, c in B.CLASSES do
		for _, build in SkillModel.builds(c) do
			local m = SkillModel.metrics(build, 20)
			local extra = if c == "Mage"
				then m.tsk4
				elseif c == "Cleric" then SkillModel.oneHeal(build, 20, SkillModel.defenderTank(20))
				else 0 / 0
			row(`{c} {build.key}`, {
				{ m.r1, "2" },
				{ m.tsk2, "2" },
				{ m.tsk3, "2" },
				{ m.single60, "i" },
				{ m.aoe3burst, "i" },
				{ m.maxHp, "i" },
				{ m.ehp, "1" },
				{ extra, "2" },
			})
		end
	end
	do
		local healer = SkillModel.build("healer.dungeon", "Cleric")
		local r = SkillModel.healerVsBoss(healer, "grimrok", { team = "s92" })
		row("T-SK6 Grimrok (Uzdrowiciel lochowy na Obrońcy)", { { r.tsk6, "2" } })
		for _, c in B.CLASSES do
			local p = B.player(c, 20)
			local f = B.duel(p, B.monster(B.GENERIC, 20))
			local g = B.expectedGroup(p, B.GENERIC, 20)
			row(`konwencja {c} 20: 1 na 1 s / HP, grupa`, { { f.seconds, "s" }, { f.hpLost, "%" }, { g.hpLost, "%" } })
		end
	end

	section(
		"Elity z prawdziwych spawnerów Łąk (S91)",
		{
			"jaskinia · rodzaj · poziom · klasa · wariant",
			"pojedyncza s",
			"pojedyncza HP",
			"para HP",
			"spotkanie HP",
		},
		'`Balance.caveElites("meadows")` (q par z prawdziwych spawnerów po `elitePairChance.meadows`), gracz bez węzłów i z węzłami (`buildsAt`). Wiersze z Elitą powyżej 20. poziomu (spawner 19–20) poza fixture.'
	)
	for _, withNodes in { false, true } do
		for _, cave in B.caveElites("meadows", withNodes) do
			for _, kind in cave.kinds do
				for _, f in kind.fights do
					local label =
						`{cave.id} {kind.kind} {f.level} {f.classId}{if f.variant then " " .. f.variant else ""}`
					-- S91: Elita spawnera 19-20 ma poziom 21-22 (krzywe S87 / S92), asertowane w balance.spec
					row(label, {
						{ f.single.seconds, "s" },
						{ f.single.hpLost, "%" },
						{ f.pair.hpLost, "%" },
						{ f.encounter, "%" },
					}, if f.level + 2 > 20 then false else nil)
				end
			end
		end
	end
	section(
		"Elita II jaskiń Łąk (S91)",
		{ "jaskinia · rodzaj · spawner · wariant", "solo HP", "2 graczy HP", "3 graczy HP", "4 graczy HP" },
		'`Balance.caveElites("meadows")`: drużyna `Balance.team` (W, M, Ł, K) na poziomie spawnera + 2, Elita II na spawnerze + 4. Cel `REGION_TARGETS.elite2`. Spawner 17–20 poza fixture.'
	)
	for _, withNodes in { false, true } do
		for _, cave in B.caveElites("meadows", withNodes) do
			for _, e in cave.elite2 do
				local label = `{cave.id} {e.kind} {e.spawner}{if withNodes then " z węzłami" else ""}`
				-- S91: Elita II spawnera 17-20 ma poziom 21-24 (krzywe S87 / S92), asertowane w balance.spec
				row(label, {
					{ e.byTeam[1].hpLost, "%" },
					{ e.byTeam[2].hpLost, "%" },
					{ e.byTeam[3].hpLost, "%" },
					{ e.byTeam[4].hpLost, "%" },
				}, if e.spawner + 4 > 20 then false else nil)
			end
		end
	end

	-- S134i: the Elite IIs of the Meadows' hideouts (one level each), the same teams and target as the caves'
	section(
		"Elita II kryjówek Łąk (S134i)",
		{ "kryjówka · rodzaj · spawner · wariant", "solo HP", "2 graczy HP", "3 graczy HP", "4 graczy HP" },
		'`Balance.lairElites("meadows")`: drużyna `Balance.team` (W, M, Ł, K) na poziomie spawnera + 2. Cel `REGION_TARGETS.elite2`.'
	)
	for _, withNodes in { false, true } do
		for _, lair in B.lairElites("meadows", withNodes) do
			for _, e in lair.elite2 do
				local label = `{lair.id} {e.kind} {e.spawner}{if withNodes then " z węzłami" else ""}`
				row(label, {
					{ e.byTeam[1].hpLost, "%" },
					{ e.byTeam[2].hpLost, "%" },
					{ e.byTeam[3].hpLost, "%" },
					{ e.byTeam[4].hpLost, "%" },
				}, if e.spawner + 4 > 20 then false else nil)
			end
		end
	end

	section(
		"Grimrok w modelu S83 / S87 (S91)",
		{
			"drużyna",
			"walka min",
			"tank obrażenia/s",
			"największy cios Mag",
			"fazy tarczy s",
			"cios do uniknięcia Mag",
			"wspólny cios Mag",
		},
		"`Balance.bossFight` z harmonogramem `Logic/BossSchedule` (S87), drużyna L19 (W, M, Ł, K, W), bez i z węzłami (`Balance.COMBAT_BUILD`). S134: wielkie ciosy uniknięte, wspólny cios dzielony przez stojących razem (cała drużyna), największy cios tylko z ataków, których nie da się uniknąć. Bez wsparcia: buildy bojowe przycięte do 19 (Furia, Królobójca, Arkanista boss, Inkwizytor solo, Niszczyciel boss), obrażenia graczy z `tests/SkillModel.luau`."
	)
	for _, withNodes in { false, true } do
		for n = 1, 5 do
			local f = B.bossFight("grimrok", B.team(n, 19, withNodes))
			row(`{n}{if withNodes then " z węzłami" else ""}`, {
				{ f.seconds / 60, "2" },
				{ f.tankDps, "1" },
				{ f.biggestHit.Mage or 0, "%" },
				{ f.shieldSeconds, "s" },
				{ f.biggestAvoidable.Mage or 0, "%" },
				{ f.mechanics.split.Mage or 0, "%" },
			})
		end
	end
	section(
		"S91: tylko raport (tempo, mikstury, rangi)",
		{ "pozycja", "wartość" },
		"Pozycje „tylko raport” z S91 (bez fixture): EXP na godzinę z miksturami łańcuchowymi wobec odpoczynku i udział mikstur w złocie z walki (Wojownik, rodzaj zwykły), tempo 1 → 20 innych klas (model okna), suma rang podstawy klasy na 10 / 15 / 20 (rangi z poziomu, ROZWOJ 2.5). Wartości cech na 20 (lista S88) i Kusza na 20 (S90): tabele przedmiotów i S88.",
		false
	)
	for _, L in { 5, 10, 15, 19 } do
		local rest = B.paceAt("Warrior", L, { kind = B.GENERIC })
		local chain = B.paceAt("Warrior", L, { kind = B.GENERIC, potions = "chain" })
		row(`EXP/h łańcuch / odpoczynek L{L}`, { { chain.expPerHour / math.max(1e-9, rest.expPerHour), "2" } }, false)
		local income = chain.goldPerKill + chain.dropPerKill
		row(`mikstury / złoto z walki L{L}`, { { chain.potionGoldPerKill / math.max(1e-9, income), "%" } }, false)
	end
	for _, c in B.CLASSES do
		local sum = 0
		for L = 1, 19 do
			sum += B.paceWindowAt(c, L).hours
		end
		row(`tempo 1 → 20 {c} (h)`, { { sum, "2" } }, false)
		for _, L in { 10, 15, 20 } do
			local ranks = 0
			for _, def in SkillData.byClass[c] do
				-- S148: the rank limit of the base skills (ranks are bought since S137; Skills.rankFor is gone)
				if def.path == nil then
					ranks += Skills.rankAt(def, L)
				end
			end
			row(`rangi podstawy {c} L{L}`, { { ranks, "i" } }, false)
		end
	end

	section(
		"Grimrok bez wsparcia (S91)",
		{
			"drużyna",
			"walka s",
			"limit s",
			"przyjmowane / podtrzymanie (najgorszy)",
			"największy cios / HP",
			"mikstury (najwięcej)",
		},
		"Odpowiedź 26, ROZWOJ 7.5: bez przechwytu, leczenia innych i prowokacji; mikstury co `Potions.interval(19)`, regeneracja w walce i kradzież życia. Cel: walka ≤ 80% `enrageAfter`, stosunek ≤ 1,0, żaden cios ≥ 100% HP."
	)
	for n = 3, 5 do
		local r = B.bossNoSupport("grimrok", n)
		local worst, hit, potions = 0, 0, 0
		for _, mem in r.members do
			worst = math.max(worst, mem.ratio)
			hit = math.max(hit, mem.biggest)
			potions = math.max(potions, mem.potions)
		end
		row(tostring(n), {
			{ r.seconds, "s" },
			{ r.limit, "s" },
			{ worst, "2" },
			{ hit, "%" },
			{ potions, "1" },
		})
	end
	return tb.tables
end

-- Bands 20-100 (S83 world model) --------------------------------------------------------------------------------

local CLASS_PL = { Warrior = "Wojownik", Hunter = "Łowca", Mage = "Mag", Cleric = "Kapłan" }
BalanceTables.CLASS_PL = CLASS_PL

local function bandName(lo: number, hi: number): string
	return `{lo}-{hi}`
end

local function stepLevels(lo: number, hi: number): { number }
	local out = {}
	for L = lo, hi, 5 do
		table.insert(out, L)
	end
	return out
end

-- Tables of the regions' kinds, caves and boss (also for the Meadows in band 1-20; never in the fixture).
function BalanceTables.regionTables(mapId: string, band: string): { Table }
	local tb = BalanceTables.builder(band)
	local section, row = tb.section, tb.row
	local suffix = ` ({band}, {mapId})`

	section(
		`Rodzaje regionu{suffix}`,
		{
			"rodzaj",
			"poziom",
			"EXP/s ÷ zwykły",
			"HP/EXP ÷ średnia regionu",
			"rzucający",
		},
		"Wojownik 1 na 1 na środkowym poziomie rodzaju, bez odpoczynku. HP/EXP: strata HP na EXP względem zwykłego potwora tego poziomu, potem względem średniej rodzajów regionu. Cel: 0,85–1,20 EXP/s, rzucający (dystans + magia) HP/EXP ≤ 1,25."
	)
	for _, k in B.kindRates(mapId, mapId == "meadows") do
		row(k.kind, {
			{ k.level, "i" },
			{ k.expPerSecond, "2" },
			{ k.hpPerExp, "2" },
			{ if k.caster then 1 else 0, "i" },
		})
	end

	local caves = B.caveElites(mapId)
	section(
		`Jaskinie: Elity solo i w parze{suffix}`,
		{
			"jaskinia · rodzaj · poziom",
			"q par",
			"Wojownik s",
			"Wojownik HP",
			"Łowca s",
			"Łowca HP",
			"Mag s",
			"Mag HP",
			"Kapłan s",
			"Kapłan HP",
			"Wojownik para HP",
			"Mag para HP",
			"Wojownik spotkanie",
			"Mag spotkanie",
		},
		'Prawdziwe spawnery (`Data/Spawns`); q = udział spawnerów Elit z dwoma członkami w jaskini. Para: `FightSim.group(…, 2, "elite")` (×0,85 obrażeń każdej). Spotkanie = (1 − q)·pojedyncza + q·para. Cel: 20–36 s, 55–95% HP (≥ 26/36 walk w paśmie, żadna poza 45–110%); spotkanie Wojownik ≤ 110%, Mag ≤ 125%.'
	)
	for _, cave in caves do
		for _, kind in cave.kinds do
			local byLevel: { [number]: { [string]: any } } = {}
			local order: { number } = {}
			for _, f in kind.fights do
				if not byLevel[f.level] then
					byLevel[f.level] = {}
					table.insert(order, f.level)
				end
				byLevel[f.level][f.classId] = f
			end
			for _, L in order do
				local f = byLevel[L]
				local cells: { { any } } = { { cave.pairShare, "%" } }
				for _, c in B.CLASSES do
					table.insert(cells, { f[c].single.seconds, "s" })
					table.insert(cells, { f[c].single.hpLost, "%" })
				end
				table.insert(cells, { f.Warrior.pair.hpLost, "%" })
				table.insert(cells, { f.Mage.pair.hpLost, "%" })
				table.insert(cells, { f.Warrior.encounter, "%" })
				table.insert(cells, { f.Mage.encounter, "%" })
				row(`{cave.id} · {kind.kind} · {L}`, cells)
			end
		end
	end

	section(
		`Jaskinie: Elita II{suffix}`,
		{
			"jaskinia · rodzaj · poziom spawnera",
			"poziom graczy",
			"solo HP",
			"2 graczy HP",
			"3 graczy HP",
			"4 graczy HP",
			"3 graczy s",
		},
		"Drużyna w kolejności Wojownik, Mag, Łowca, Kapłan na min(100, spawner + 2), obrażenia na Wojownika; połowa ciosów specjalnych trafia. Cel: solo ≥ 180%, 2 graczy ≤ 150%, 3 graczy 60–100%."
	)
	for _, cave in caves do
		for _, e in cave.elite2 do
			row(`{cave.id} · {e.kind} · {e.spawner}`, {
				{ e.playerLevel, "i" },
				{ e.byTeam[1].hpLost, "%" },
				{ e.byTeam[2].hpLost, "%" },
				{ e.byTeam[3].hpLost, "%" },
				{ e.byTeam[4].hpLost, "%" },
				{ e.byTeam[3].seconds, "s" },
			})
		end
	end

	local def = Bosses.forRegion(mapId) :: any
	if def then
		local phaseCount = #def.phases + 1
		local columns = { "atak" }
		for phase = 1, phaseCount do
			table.insert(columns, `faza {phase} /min`)
			table.insert(columns, `faza {phase} tempo`)
		end
		section(
			`Boss {def.id}: harmonogram ataków{suffix}`,
			columns,
			"`Boss.Step` co 0,05 s, 600 s w jednej fazie, kolejność listy, pierwsze użycie 5 s, odstęp 2,2 s po zamachu. Tempo = rzuty / (60 / odnowienie); cel G11: każdy atak ≥ 50%."
		)
		local cads = {}
		for phase = 1, phaseCount do
			cads[phase] = B.bossCadence(def, phase)
		end
		for _, attack in def.attacks do
			local cells: { { any } } = {}
			for phase = 1, phaseCount do
				table.insert(cells, { cads[phase].perMinute[attack.id] or 0 / 0, "1" })
				table.insert(cells, { cads[phase].rateShare[attack.id] or 0 / 0, "%" })
			end
			row(attack.id, cells)
		end
		local casting: { { any } } = {}
		for phase = 1, phaseCount do
			table.insert(casting, { cads[phase].casting, "%" })
			table.insert(casting, { 0 / 0, "%" })
		end
		row("udział rzucania", casting)

		section(
			`Boss {def.id}: walka{suffix}`,
			{
				"drużyna · wariant",
				"walka min",
				"tarcze s",
				"pomocnicy na tanku HP",
				"wściekłość",
				"tank HP/s",
				"tank HP/s ÷ HP",
				"mikstura HP/s",
				"max cios Wojownik",
				"max cios Łowca",
				"max cios Mag",
				"max cios Kapłan",
			},
			"Gracze na poziomie bossa (najwyżej 100), kolejność Wojownik (tank), Mag, Łowca, Kapłan, Wojownik; 75% czasu na biciu. Ciosy: threat / nearest w tanka, krąg wokół bossa w walczących wręcz, pierścień w walczących z dystansu, random min(count, n)/n, all wszyscy. „połowa” = połowa ciosów specjalnych trafia, „wszystkie” = nikt nie schodzi ze strefy i stoi w zagrożeniu skryptu. Fale tarczy: count + 2·(n − 1) pomocników bije tanka. Max cios = największy cios × `Combat.randomMax` / maks. HP (S32: Mag ≤ 70%)."
		)
		local L = math.min(100, def.level)
		for _, n in { 3, 5 } do
			for _, variant in { "połowa", "wszystkie" } do
				local opts = if variant == "wszystkie" then { specialHit = 1, hazardShare = 1 } else nil
				local team = {}
				for i = 1, n do
					table.insert(team, B.cachedPlayer(B.ORDER[i], L))
				end
				local f = B.bossFight(def.id, team, opts)
				local shield = 0
				for _, p in f.phases do
					shield += p.shieldSeconds
				end
				local single: { [string]: number } = {}
				for _, c in B.CLASSES do
					single[c] = f.biggestHit[c] or 0 / 0
				end
				row(`{n} · {variant}`, {
					{ f.seconds / 60, "1" },
					{ shield, "s" },
					{ f.shieldTankHp, "%" },
					{ if f.enraged then 1 else 0, "i" },
					{ f.tankDps, "i" },
					{ f.tankDps / team[1].values.maxHp, "%" },
					{ f.potionHps, "i" },
					{ single.Warrior, "%" },
					{ single.Hunter, "%" },
					{ single.Mage, "%" },
					{ single.Cleric, "%" },
				})
			end
		end

		local hazard = B.HAZARDS[def.id]
		if hazard then
			section(
				`Boss {def.id}: zagrożenie skryptu{suffix}`,
				{ "klasa", "jedno trafienie HP", "HP/s", "HP/s ÷ mikstura HP/s" },
				`Faza {hazard.phase}: ×{hazard.damage} ataku bossa ({hazard.damageKind}) co {hazard.every} s na każdego poza bezpiecznym miejscem.`
					.. (
						if def.id == "azgor"
							then " Lawa: bezpieczny krąg kurczy się z 50 do 20 st. w 120 s; dane nie mają promienia walki wręcz, więc walczący wręcz przy bossie w środku areny mieszczą się w kręgu przez całą fazę (sprawdzić w S87, gdy boss nie stoi w środku)."
							else ""
					)
			)
			local team = {}
			for i = 1, 4 do
				table.insert(team, B.cachedPlayer(B.ORDER[i], L))
			end
			local f = B.bossFight(def.id, team)
			for _, c in B.CLASSES do
				local hz = f.hazards :: any
				row(CLASS_PL[c], {
					{ hz.perTick[c], "%" },
					{ hz.hps[c], "i" },
					{ hz.hps[c] / math.max(1e-9, f.potionHps), "2" },
				})
			end
		end
	end
	return tb.tables
end

-- Tables of a band 20-45 / 45-70 / 70-100 at L = lo, lo + 5, ..., hi, plus its region (regionTables).
function BalanceTables.tablesBand(lo: number, hi: number): { Table }
	local band = bandName(lo, hi)
	local tb = BalanceTables.builder(band)
	local section, row = tb.section, tb.row
	local suffix = ` ({band})`
	local levels = stepLevels(lo, hi)
	local mapId = B.REGION_IDS[B.regionAt(lo)]

	section(
		`Gracz z ekwipunkiem na poziomie{suffix}`,
		{
			"poziom",
			"Wojownik HP",
			"Wojownik DPS",
			"Łowca HP",
			"Łowca DPS",
			"Mag HP",
			"Mag DPS",
			"Kapłan HP",
			"Kapłan DPS",
		},
		"Zwykłe, ilvl = poziom − 2, oczekiwane bonusy; DPS z 1–2 umiejętnościami (×1,2) przeciw zwykłemu potworowi poziomu."
	)
	for _, L in levels do
		local cells = {}
		for _, c in B.CLASSES do
			local p = B.cachedPlayer(c, L)
			table.insert(cells, { p.values.maxHp, "i" })
			table.insert(cells, { B.dps(p, B.monster(B.GENERIC, L)), "i" })
		end
		row(tostring(L), cells)
	end

	section(`Zwykły potwór{suffix}`, { "poziom", "HP", "atak", "pancerz", "EXP", "złoto", "EXP do poziomu" })
	for _, L in levels do
		local m = B.monster(B.GENERIC, L)
		row(tostring(L), {
			{ m.maxHp, "i" },
			{ m.attack, "1" },
			{ m.armor, "i" },
			{ B.killExp(L, B.GENERIC, L), "i" },
			{ B.killGold(L, B.GENERIC, L), "1" },
			{ Exp.expToNext(L), "i" },
		})
	end

	section(`1 na 1 z potworem poziomu (G1){suffix}`, {
		"poziom",
		"Wojownik s",
		"Wojownik HP",
		"Łowca s",
		"Łowca HP",
		"Mag s",
		"Mag HP",
		"Kapłan s",
		"Kapłan HP",
	}, "Cel G1: 6–10 s (test 5,5–10), Kapłan do 12 s; 12–25% HP (test od 10%), Kapłan od 9%.")
	for _, L in levels do
		local cells = {}
		for _, c in B.CLASSES do
			local f = B.duel(B.cachedPlayer(c, L), B.monster(B.GENERIC, L))
			table.insert(cells, { f.seconds, "s" })
			table.insert(cells, { f.hpLost, "%" })
		end
		row(tostring(L), cells)
	end

	section(`Grupy (G2) i trzy potwory bez umiejętności (G3){suffix}`, {
		"klasa · poziom",
		"grupa średnio HP",
		"grupa 4 HP",
		"czas średnio s",
		"trzy bez umiejętności HP",
	}, "Cel G2: średnio 35–60% (Mag ≤ 70%, Kapłan od 30%), grupa 4 ≤ 110%. G3: 40–95%.")
	for _, c in B.CLASSES do
		for _, L in levels do
			local p = B.cachedPlayer(c, L)
			local g = B.expectedGroup(p, B.GENERIC, L)
			local skill = B.SKILL_DPS
			B.SKILL_DPS = 1
			local three = B.groupFight(p, B.group(B.GENERIC, L, 3))
			B.SKILL_DPS = skill
			row(`{c} {L}`, {
				{ g.hpLost, "%" },
				{ g.bySize[4].hpLost, "%" },
				{ g.seconds, "s" },
				{ three.hpLost, "%" },
			})
		end
	end

	section(
		`Sprzęt ze sklepu (G4) i klasy (G5, G6){suffix}`,
		{
			"poziom",
			"Wojownik sklep s",
			"Wojownik sklep HP",
			"Kapłan sklep s",
			"Kapłan sklep HP",
			"DPS Łowca / Wojownik",
			"moc Łowca / Wojownik",
			"rozrzut 1 na 1",
		},
		"Sklep: zbroja z progu `tierFor`, broń z progu kowala. Cel G4: ≤ 15,5 s (Kapłan 20), ≤ 36% HP; G5: DPS 1,15–1,35, moc 0,95–1,10; G6: ≤ 2,2."
	)
	for _, L in levels do
		local m = B.monster(B.GENERIC, L)
		local cells: { { any } } = {}
		for _, c in { "Warrior", "Cleric" } do
			local p = B.player(c, L, { ilvl = Items.generate.tierFor(L), weaponIlvl = B.shopTier(L) })
			local f = B.duel(p, m)
			table.insert(cells, { f.seconds, "s" })
			table.insert(cells, { f.hpLost, "%" })
		end
		local w, h = B.cachedPlayer("Warrior", L), B.cachedPlayer("Hunter", L)
		local lo2, hi2 = math.huge, 0
		for _, c in B.CLASSES do
			local s = B.duel(B.cachedPlayer(c, L), m).seconds
			lo2, hi2 = math.min(lo2, s), math.max(hi2, s)
		end
		table.insert(cells, { B.dps(h, m) / B.dps(w, m), "2" })
		table.insert(cells, { B.power(h) / B.power(w), "2" })
		table.insert(cells, { hi2 / lo2, "2" })
		row(tostring(L), cells)
	end

	-- Pace: the whole band level by level with carried quest EXP; rows every 5 levels
	local plain = B.paceBand("Warrior", lo, hi)
	local best = B.paceBand("Warrior", lo, hi, { area = "best" })
	local chain = B.paceBand("Warrior", lo, hi, { potions = "chain" })
	local bosses = B.paceBand("Warrior", lo, hi, { bosses = true })
	local generic = B.paceBand("Warrior", lo, hi, { kind = B.GENERIC })
	section(
		`Tempo (Wojownik){suffix}`,
		{
			"poziom · rodzaj",
			"EXP/zabicie",
			"s/zabicie",
			"h/poziom",
			"udział zadań",
			"odpoczynek",
			"h najlepsze łowisko",
			"h mikstury",
			"h rodzaj ogólny",
		},
		"Średnia grupa rodzaju `kindAtRegion`, odpoczynek z regeneracji, 1 s przerwy i 6 s marszu; zadania na swoim poziomie (główne bez bossów + połowa pobocznych), nadmiar EXP zadania przechodzi na następny poziom. Najlepsze łowisko: profil S33 z regionu z najwyższym EXP/h. Mikstury: zamiast odpoczynku łańcuch mikstur co `Potions.interval`."
	)
	for _, L in levels do
		local i = L - lo + 1
		local pace = plain.levels[i]
		if pace then
			row(`{L} {pace.kind}`, {
				{ pace.expPerKill, "i" },
				{ pace.secondsPerKill, "s" },
				{ pace.hours, "2" },
				{ math.min(1, pace.questExp / math.max(1, Exp.expToNext(L))), "%" },
				{ pace.restShare, "%" },
				{ best.levels[i].hours, "2" },
				{ chain.levels[i].hours, "2" },
				{ generic.levels[i].hours, "2" },
			})
		end
	end
	local target = 0 / 0
	for _, b in B.BAND_HOURS do
		if b[1] == lo then
			target = b[3]
		end
	end
	row("suma pasma", {
		{ 0 / 0, "i" },
		{ 0 / 0, "s" },
		{ plain.hours, "1" },
		{ 0 / 0, "%" },
		{ 0 / 0, "%" },
		{ best.hours, "1" },
		{ chain.hours, "1" },
		{ generic.hours, "1" },
	})
	row("suma z bossami w zadaniach", {
		{ 0 / 0, "i" },
		{ 0 / 0, "s" },
		{ bosses.hours, "1" },
		{ 0 / 0, "%" },
		{ 0 / 0, "%" },
		{ 0 / 0, "1" },
		{ 0 / 0, "1" },
		{ 0 / 0, "1" },
	})
	row("cel D4 (wstępny)", {
		{ 0 / 0, "i" },
		{ 0 / 0, "s" },
		{ target, "1" },
		{ 0 / 0, "%" },
		{ 0 / 0, "%" },
		{ 0 / 0, "1" },
		{ 0 / 0, "1" },
		{ 0 / 0, "1" },
	})

	section(
		`Zadania na swoim poziomie{suffix}`,
		{
			"poziom",
			"główne EXP",
			"poboczne EXP (×0,5)",
			"boss EXP",
			"dzienne EXP/dzień",
			"dzienne ÷ poziom",
			"główne złoto",
		},
		"Zadania liczą się na poziomie zadania (bez rozkładania); boss tylko z opcją `bosses`. Dzienne: 4 kontrakty × `Daily.reward` (9% poziomu) i premia za komplet przy pełnej serii (S159), tylko raport."
	)
	for L = lo, hi - 1 do
		local q = B.questsAt(L, { bosses = true })
		if q.main + q.side + q.boss > 0 or L % 5 == 0 then
			row(tostring(L), {
				{ q.main, "i" },
				{ q.side, "i" },
				{ q.boss, "i" },
				{ q.daily, "i" },
				{ q.daily / math.max(1, Exp.expToNext(L)), "%" },
				{ q.gold, "i" },
			})
		end
	end

	local mid = levels[math.ceil(#levels / 2)]
	section(
		`Premia za różne klasy (poziom {mid}){suffix}`,
		{
			"drużyna",
			"pula",
			"mnożnik EXP",
			"EXP/h członka",
			"h pasma",
		},
		"Założenie modelu: drużyna bije na tym samym łowisku osobno i dzieli zaliczenie, bez synergii (S85–S86); S134b: każde zabicie daje pulę `PartyLoot.poolMul(n)` (+50% za członka) dzieloną równo, więc EXP/h członka = średnia solowych EXP/h × pula × `PartyBonus.expMul` (mnożnik EXP = pula × klasy); wszyscy walczą na poziomie potworów (bez wożonych i biernych); `floor` z `PartyLoot.expShares` pominięty."
	)
	for _, spec in
		{
			{ "solo (Wojownik)", nil },
			{ "2 × Wojownik", { "Warrior", "Warrior" } },
			{ "3 × Wojownik", { "Warrior", "Warrior", "Warrior" } },
			{ "Wojownik + Łowca + Mag", { "Warrior", "Hunter", "Mage" } },
			{ "cztery klasy", { "Warrior", "Hunter", "Mage", "Cleric" } },
			{ "5 graczy (cztery klasy + Wojownik)", { "Warrior", "Hunter", "Mage", "Cleric", "Warrior" } },
		}
	do
		local party = spec[2] :: { string }?
		local pace = B.paceAt("Warrior", mid, { party = party })
		local hours = B.paceBand("Warrior", lo, hi, { party = party }).hours
		row(spec[1] :: string, {
			{ PartyLoot.poolMul(if party then #party else 1), "2" },
			{ pace.expMul, "2" },
			{ pace.expPerHour, "i" },
			{ hours, "1" },
		})
	end

	section(
		`Ekonomia (Wojownik){suffix}`,
		{
			"poziom",
			"złoto z zabić/h",
			"sprzedaż dropu/h",
			"mikstury/h",
			"mikstury ÷ dochód",
			"drop ÷ zabicia",
			"złoto zadań poziomu",
			"łańcuch: mikstury ÷ dochód",
		},
		"Na godzinę expienia w tempie z tabeli „Tempo” (bez ulepszeń i materiałów: S84). Mikstury: część straty HP ponad 60% z najtańszej pasującej mikstury; łańcuch: mikstury zamiast odpoczynku."
	)
	for _, L in levels do
		local e = B.economyAt("Warrior", L)
		local c = B.economyAt("Warrior", L, { potions = "chain" })
		row(tostring(L), {
			{ e.killGold, "i" },
			{ e.dropGold, "i" },
			{ e.potionGold, "i" },
			{ e.potionShare, "%" },
			{ e.dropToKill, "2" },
			{ e.questGold, "i" },
			{ c.potionShare, "%" },
		})
	end

	section(
		`Mikstury (Wojownik, łańcuch zamiast odpoczynku){suffix}`,
		{
			"poziom",
			"odstęp s",
			"jakość",
			"łyki na walkę",
			"czekanie s",
			"złoto na walkę",
			"mikstura HP/s",
		},
		"Odstęp `Potions.interval` (S54: 1,5 s do 20., 6 s na 45., 10 s od 70.); w 7 s przerwy mieści się floor(7 / odstęp) + 1 łyków; najtańsza jakość, której łyki się mieszczą, inaczej największa z czekaniem."
	)
	for _, L in levels do
		local pace = B.paceAt("Warrior", L, { potions = "chain" })
		local use = pace.potions :: any
		row(tostring(L), {
			{ Potions.interval(L), "1" },
			{ use.quality, "i" },
			{ use.drinks, "2" },
			{ use.wait, "s" },
			{ use.gold, "i" },
			{ B.potionHps(L), "i" },
		})
	end

	for _, t in BalanceTables.regionTables(mapId, band) do
		table.insert(tb.tables, t)
	end
	return tb.tables
end

-- Every table of the report 1-100 (1-20, the Meadows' region tables, the three bands, the S84 item tables, the S85
-- skill tables).
function BalanceTables.tablesAll(): { Table }
	local out = BalanceTables.tables1_20()
	for _, t in BalanceTables.regionTables("meadows", "1-20") do
		table.insert(out, t)
	end
	for _, band in B.BANDS do
		if band[1] >= 20 then
			for _, t in BalanceTables.tablesBand(band[1], band[2]) do
				table.insert(out, t)
			end
		end
	end
	for _, t in BalanceTables.tablesItems() do
		table.insert(out, t)
	end
	for _, t in BalanceTables.tablesSkills() do
		table.insert(out, t)
	end
	for _, t in BalanceTables.tablesPaths() do
		table.insert(out, t)
	end
	return out
end

-- Skills on the reference builds (S85) ----------------------------------------------------------------------------

local SkillModel = require("./SkillModel")

-- S85 (H2, H3): reference numbers the model is compared with (diagnosis 3f935c1 = balance plan D1, ROZWOJ 2.5 / 9.6 /
-- 11.6 / 12.7) and the cause of a difference above 10 % in one word (docs/SESJE.md S85 explains each).
BalanceTables.SKILL_REFERENCES = {
	d1 = {
		tsk1 = { Warrior = 1.90, Hunter = 2.12, Mage = 2.37, Cleric = 1.83 },
		tsk2 = { Warrior = 2.31, Hunter = 2.58, Mage = 2.62, Cleric = 1.96 },
		tsk3 = { Warrior = 1.54, Hunter = 1.29, Mage = 1.21, Cleric = 1.48 },
		tsk4 = 2.8,
		tsk5 = 0.28,
		tsk6 = 1.11,
	},
	rozwoj25 = { Warrior = 1.84, Hunter = 1.97, Mage = 2.22, Cleric = 1.74 },
	healer96 = { [20] = 0.21, [45] = 0.30, [70] = 0.33, [100] = 0.38 },
	fortune96 = { [20] = 0.20, [45] = 0.26, [70] = 0.28, [100] = 0.30 },
	hunter116 = { [20] = 1.52, [45] = 1.40, [70] = 1.40, [100] = 1.30 },
	mageExp127 = { [45] = 1.28, [70] = 1.13, [100] = 1.05 },
	mageBoss127 = { [45] = 1.38, [70] = 1.27, [100] = 1.18 },
} :: any
BalanceTables.SKILL_CAUSES = {
	["d1.tsk1.Warrior"] = "węzły",
	["d1.tsk2.Warrior"] = "węzły",
	["d1.tsk2.Hunter"] = "węzły",
	["d1.tsk3.Hunter"] = "węzły",
	["d1.tsk1.Mage"] = "rangi",
	["d1.tsk2.Mage"] = "rangi",
	["d1.tsk3.Mage"] = "rangi",
	["d1.tsk1.Cleric"] = "normalizacja",
	["d1.tsk2.Cleric"] = "normalizacja",
	["d1.tsk3.Cleric"] = "rotacja",
	["d1.tsk4"] = "rotacja",
	["d1.tsk5"] = "wzór",
	["d1.tsk6"] = "rotacja",
	["rozwoj25.Warrior"] = "węzły",
	["rozwoj25.Hunter"] = "węzły",
	["rozwoj25.Mage"] = "rangi",
	["rozwoj25.Cleric"] = "normalizacja",
	["healer96"] = "węzły",
	["fortune96"] = "węzły",
	["hunter116"] = "węzły",
	["mageExp127"] = "żywioły",
	["mageBoss127"] = "żywioły",
} :: { [string]: string }

local SKILL_NOTE =
	"S86: z mechanikami klas (Furia, Ładunki, pułapki, typy drużynowe, cechy na zdarzeniu); tabele S85 zostają pod swoimi kluczami."

local function weaponLabel(build: SkillModel.Build): string
	return if build.weapon.offhand then `{build.weapon.main} + {build.weapon.offhand}` else build.weapon.main
end

-- The S85 tables (band "S85-skills"): T-SK1..3, resources and T-SK4, unmodelled counts, damage shares, T-SK5 / T-SK6
-- and the comparisons, in report order. Every number comes from tests/SkillModel.luau.
function BalanceTables.tablesSkills(): { Table }
	local started = os.clock()
	local tb = BalanceTables.builder("S85-skills")
	local section, row = tb.section, tb.row
	local LEVELS = SkillModel.LEVELS
	for _, c in B.CLASSES do
		section(
			`T-SK1–3: {CLASS_PL[c]}`,
			{
				"build · broń · poziom",
				"atak podst.",
				"na odnowieniu",
				"wybuch 8 s",
				"60 s",
				"obszar 3 · 8 s",
				"obszar 3 · 60 s",
				"T-SK1",
				"T-SK1 / L20",
				"T-SK2",
				"T-SK2 / L20",
				"T-SK3",
				"areaCap",
			},
			"DPS na manekinach poziomu L (`SkillModel.metrics`, ekwipunek konwencji z bronią buildu; Mag: średnia ogień / lód / błyskawica); cele T-SK1 / L20 ≤ 1,15 i T-SK2 / L20 ≤ 1,25 asertują S89–S94, T-SK3 ≤ areaCap S86 / S90 / S92–S94. "
				.. SKILL_NOTE
		)
		for _, build in SkillModel.builds(c) do
			for _, L in LEVELS do
				local m = SkillModel.metrics(build, L)
				row(`{build.key} · {weaponLabel(build)} · {L}`, {
					{ m.basic },
					{ m.onCooldown },
					{ m.burst8 },
					{ m.sustained60 },
					{ m.aoe3burst },
					{ m.aoe3sus },
					{ m.tsk1, "2" },
					{ m.tsk1rel, "2", nil, 1.15 },
					{ m.tsk2, "2" },
					{ m.tsk2rel, "2", nil, 1.25 },
					{ m.tsk3, "2", nil, build.areaCap },
					{ build.areaCap, "1" },
				})
			end
		end
	end
	section(
		"Mag: żywioły broni",
		{ "build · poziom · żywioł", "60 s", "wybuch 8 s", "obszar 3 · 8 s", "T-SK1", "T-SK2", "T-SK3", "T-SK4" },
		"Rozbicie średniej Maga na żywioł broni (`GearOpts.element`, pula `SkillPools.activePool`, efekt adaptacyjny); raport. "
			.. SKILL_NOTE
	)
	for _, build in SkillModel.builds("Mage") do
		for _, L in LEVELS do
			local byElement: any = SkillModel.metrics(build, L).byElement or {}
			for _, element in SkillModel.ASSUMPTIONS.elements do
				local m = byElement[element]
				if m then
					row(`{build.key} · {L} · {element}`, {
						{ m.sustained60 },
						{ m.burst8 },
						{ m.aoe3burst },
						{ m.tsk1, "2" },
						{ m.tsk2, "2" },
						{ m.tsk3, "2" },
						{ m.tsk4, "2" },
					})
				end
			end
		end
	end
	for _, c in B.CLASSES do
		section(
			`Zasoby: {CLASS_PL[c]}`,
			{
				"build · poziom",
				"pula",
				"regeneracja / s",
				"na odnowieniu / s",
				if c == "Mage" then "T-SK4" else "zapotrzebowanie / regeneracja",
				"60 s",
				"60 s z miksturami",
				"mikstury / min",
				"punkty wydane",
				"punkty wolne",
			},
			"Pula i regeneracja z `StatCalc`, koszt `Skills.cost` (mana Maga z krzywą `manaCost`, energia i Kapłan płasko), mikstury co `Potions.interval` (poza T-SK); T-SK4 Maga od 45. w 2,0–3,0 (warianty od 1,6, baza 1,1–1,4) asertują S87 (G10) i S90, u innych klas stosunek to raport. "
				.. SKILL_NOTE
		)
		for _, build in SkillModel.builds(c) do
			for _, L in LEVELS do
				local m = SkillModel.metrics(build, L)
				local band = if c == "Mage" and L >= 45 then SkillModel.TSK4_BANDS[build.key] or { 2.0, 3.0 } else nil
				row(`{build.key} · {L}`, {
					{ m.pool },
					{ m.regen, "1" },
					{ m.demand, "1" },
					{ m.tsk4, "2", if band then band[1] else nil, if band then band[2] else nil },
					{ m.sustained60 },
					{ m.sustained60p },
					{ m.potionsPerMinute, "1" },
					{ m.spent },
					{ m.free },
				})
			end
		end
	end
	section(
		"Brak do S86 (liczby)",
		{ "klasa · build · poziom", "pozycje unmodelled", "pominięte rzuty (60 s)", "aktywne poza rotacją" },
		"Ile mechanik model jeszcze nie liczy (lista w sekcji „Brak do S86”); pominięte rzuty: wpisy rotacji z typem, warunkiem lub mechaniką S86, liczone raz na odnowienie. "
			.. SKILL_NOTE
	)
	for _, c in B.CLASSES do
		for _, build in SkillModel.builds(c) do
			for _, L in { 45, 100 } do
				local m = SkillModel.metrics(build, L)
				local skipped = 0
				for _, s in m.skipped do
					skipped += s.count
				end
				row(`{c} · {build.key} · {L}`, { { #m.unmodelled }, { skipped }, { #m.offRotation } })
			end
		end
	end
	section(
		"Udziały w obrażeniach 60 s",
		{ "build · poziom · umiejętność", "udział" },
		"Pięć największych udziałów umiejętności (i ataku podstawowego, `basic`) w obrażeniach ciągłej walki 60 s na 1 manekinie, wiersz na umiejętność; raport dla S89–S90. "
			.. SKILL_NOTE
	)
	for _, c in B.CLASSES do
		for _, build in SkillModel.builds(c) do
			for _, L in { 45, 70, 100 } do
				local list: { { any } } = {}
				for id, v in SkillModel.metrics(build, L).shares do
					table.insert(list, { id, v })
				end
				table.sort(list, function(a: { any }, b: { any }): boolean
					if a[2] ~= b[2] then
						return a[2] > b[2]
					end
					return a[1] < b[1]
				end)
				-- one row per skill: the snapshot key follows the skill, not its rank
				for i = 1, math.min(5, #list) do
					row(`{c} {build.key} · {L} · {list[i][1]}`, { { list[i][2], "%" } })
				end
			end
		end
	end
	local band5 = SkillModel.TSK5_BAND
	section(
		"T-SK5: jedno Leczenie / maks. HP tanka",
		{ "build · poziom", "tank Wojownik (konwencja)", "tank Strażnik „Obrońca”" },
		"`Skills.healAmount` (część od maks. HP tanka i od ataku magicznego na krzywej `heal`) × `healPower`, premie leczenia innego gracza i oczekiwany krytyk leczenia; cel 25–35% asertują S87 (G10) i S89. "
			.. SKILL_NOTE
	)
	for _, build in SkillModel.builds("Cleric") do
		for _, L in LEVELS do
			row(`{build.key} · {L}`, {
				{ SkillModel.oneHeal(build, L), "%", band5[1], band5[2] },
				{ SkillModel.oneHeal(build, L, SkillModel.defenderTank(L)), "%", band5[1], band5[2] },
			})
		end
	end
	section(
		"T-SK6: leczenie na tanku / obrażenia tanka na bossie",
		{
			"build · boss (poziom drużyny)",
			"drużyna domyślna",
			"drużyna S92",
			"leczenie / s (domyślna)",
			"obrażenia tanka / s",
			"czas walki s",
			"mana: zapotrzebowanie / regeneracja",
		},
		"Rotacja buildu Kapłana z ograniczeniem many przez czas `Balance.bossFight`, leczenie tylko na tanku (bez drugiego celu, innych członków i nadmiaru w tarczę) / `tankDps`; drużyna domyślna W, M, Ł, K, W, drużyna S92: Obrońca, Kapłan buildu, Furia, Królobójca; cel 1,0–2,0 asertują S86 (Grimrok, Łąki) i S92–S94. "
			.. SKILL_NOTE
	)
	for _, build in SkillModel.builds("Cleric") do
		for _, L in LEVELS do
			local bossId = SkillModel.BOSS_AT[L]
			local h = SkillModel.healerVsBoss(build, bossId)
			local h2 = SkillModel.healerVsBoss(build, bossId, { team = "s92" })
			row(`{build.key} · {bossId} ({h.level})`, {
				{ h.tsk6, "2", 1.0, 2.0 },
				{ h2.tsk6, "2", 1.0, 2.0 },
				{ h.hps },
				{ h.tankDps },
				{ h.seconds, "s" },
				{ h.mana, "2" },
			})
		end
	end
	-- Comparisons (H2, H3)
	section(
		"Porównanie z diagnozą i ROZWOJ",
		{ "miara (przyczyna różnicy)", "model", "odniesienie", "różnica" },
		"L20: baza z bronią `Balance.LOADOUT` wobec diagnozy `3f935c1` (plan balansu D1), baza z bronią ROZWOJ wobec ROZWOJ 2.5; P2: ROZWOJ 9.6, 11.6, 12.7. Różnica ponad 10% pogrubiona; przyczyna w etykiecie jest stała (klucz migawki), „–” = bez opisanej przyczyny. Model nie jest strojony pod te liczby (SESJE S85). "
			.. SKILL_NOTE
	)
	local refs = BalanceTables.SKILL_REFERENCES
	local causes = BalanceTables.SKILL_CAUSES
	local function compare(id: string, label: string, model: number, reference: number)
		local diff = model / reference - 1
		-- a fixed label (snapshot key); the 10% verdict is the cell's band
		row(`{label} ({causes[id] or "–"})`, { { model, "2" }, { reference, "2" }, { diff, "%", -0.1, 0.1 } })
	end
	for _, c in B.CLASSES do
		local loadout = SkillModel.build("base.loadout", c) or SkillModel.build("base", c)
		local m = SkillModel.metrics(loadout :: SkillModel.Build, 20)
		compare(`d1.tsk1.{c}`, `D1 T-SK1 {CLASS_PL[c]} L20`, m.tsk1, refs.d1.tsk1[c])
		compare(`d1.tsk2.{c}`, `D1 T-SK2 {CLASS_PL[c]} L20`, m.tsk2, refs.d1.tsk2[c])
		compare(`d1.tsk3.{c}`, `D1 T-SK3 {CLASS_PL[c]} L20`, m.tsk3, refs.d1.tsk3[c])
	end
	local mageLoadout = SkillModel.build("base.loadout", "Mage") :: SkillModel.Build
	compare("d1.tsk4", "D1 T-SK4 Mag L20", SkillModel.metrics(mageLoadout, 20).tsk4, refs.d1.tsk4)
	local clericBase = SkillModel.build("base", "Cleric") :: SkillModel.Build
	compare("d1.tsk5", "D1 T-SK5 Kapłan L20 (tank Wojownik)", SkillModel.oneHeal(clericBase, 20), refs.d1.tsk5)
	compare("d1.tsk6", "D1 T-SK6 Kapłan Grimrok", SkillModel.healerVsBoss(clericBase, "grimrok").tsk6, refs.d1.tsk6)
	for _, c in B.CLASSES do
		local base = SkillModel.build("base", c) :: SkillModel.Build
		compare(
			`rozwoj25.{c}`,
			`ROZWOJ 2.5 T-SK1 {CLASS_PL[c]} L20`,
			SkillModel.metrics(base, 20).tsk1,
			refs.rozwoj25[c]
		)
	end
	local healer = SkillModel.build("healer.dungeon", "Cleric") :: SkillModel.Build
	local fortune = SkillModel.build("fortune.plunder", "Cleric") :: SkillModel.Build
	local hunter = SkillModel.build("base", "Hunter") :: SkillModel.Build
	local mage = SkillModel.build("base", "Mage") :: SkillModel.Build
	for _, L in LEVELS do
		compare(
			"healer96",
			`ROZWOJ 9.6 T-SK5 Uzdrowiciel „Lochowy” L{L}`,
			SkillModel.oneHeal(healer, L),
			refs.healer96[L]
		)
		compare(
			"fortune96",
			`ROZWOJ 9.6 T-SK5 Fortuna „Łupieżczy” L{L}`,
			SkillModel.oneHeal(fortune, L),
			refs.fortune96[L]
		)
		compare(
			"hunter116",
			`ROZWOJ 11.6 obszar / jeden cel baza Łowcy L{L}`,
			SkillModel.metrics(hunter, L).tsk3,
			refs.hunter116[L]
		)
		if L >= 45 then
			local t4 = SkillModel.metrics(mage, L).tsk4
			compare("mageExp127", `ROZWOJ 12.7 T-SK4 baza Maga (exp) L{L}`, t4, refs.mageExp127[L])
			compare("mageBoss127", `ROZWOJ 12.7 T-SK4 baza Maga (boss) L{L}`, t4, refs.mageBoss127[L])
		end
	end
	BalanceTables.skillSeconds = os.clock() - started
	return tb.tables
end

-- Classes and paths (S86) -------------------------------------------------------------------------------------------

local ItemTraits = require("../src/shared/Data/ItemTraits")

-- S86 (G): builds "do celów" of docs/archiwum/sesje/S86.md (the guards, situations and the model / ROZWOJ table read them).
BalanceTables.TARGET_BUILDS = {
	Warrior = { "berserker.fury", "guardian.defender", "guardian.loner", "guardian.commander" },
	Hunter = { "marksman.kingslayer", "trapper.poacher", "scout.partyHunter" },
	Mage = { "destroyer.destroyerExp", "destroyer.destroyerBoss", "arcanist.arcanistBoss" },
	Cleric = { "slayer.solo", "healer.dungeon", "healer.solo", "fortune.plunder" },
} :: { [string]: { string } }

-- S86 (D10): the cause of a model / ROZWOJ difference above ~10% per target id, one phrase (docs/SESJE.md S86 has the
-- full lines); a fixed part of the label (the snapshot key).
BalanceTables.PATH_CAUSES = {
	["berserker.base"] = "Furia krok po kroku, baza z przełomami buildu",
	["guardian.dps"] = "rotacja z danych: okrzyki i ochrona zjadają energię",
	["guardian.ehp"] = "węzły i Furia Strażnika w EHP",
	["guardian.group"] = "Furia Berserkera w grupie, rotacja z danych",
	["standard.support"] = "sztandar raz (opener), Rozkaz bez energii",
	["standard.S"] = "Furia Berserkera",
	["warrior.solo"] = "grupa Furii po S86",
	["inquisitor.ratio"] = "normalizacja broni, Piętno jako podpalenie",
	["healer.dps"] = "rotacja z danych (Sanktuarium tylko w drużynie)",
	["fortune.dps"] = "kości w rotacji, normalizacja",
	["fortune.healLess"] = "węzły leczenia tej kolejności",
	["cleric.solo"] = "walka, w której potwory oddają, i Leczenie między walkami",
	["marksman.base"] = "baza z przełomami Strzelca, cechy broni",
	["marksman.r7"] = "Furia krok po kroku",
	["trapper.aoe"] = "pułapki z danymi S76 (obrażenia, pierścień)",
	["trapper.single"] = "pułapki z obrażeniami na jednym celu",
	["scout.support"] = "Znak i Oznaczenie w modelu",
	["scout.S"] = "Królobójca z cechami",
	["scout.solo"] = "Traper z pułapkami w grupie",
	["destroyer.aoe"] = "próg obszaru i Kaskada w modelu",
	["destroyer.single"] = "baza z przełomami buildu",
	["arcanist.single"] = "Ładunki, Strumień, Wzmocnienie w modelu",
	["arcanist.vsDestroyer"] = "Ładunki, Strumień, Wzmocnienie w modelu",
	["mage.tsk4"] = "koszt z Ładunkami, bierne zwroty, Kaskada z walki z grupą",
} :: { [string]: string }

local PATHS_INTRO =
	"S86: mechaniki klas w `tests/SkillModel.luau` (każda z `mirrors`), ekwipunek konwencji S32 z cechami na zdarzeniu; raport, asertują S87 (G10), S89 (Kapłan, Wojownik), S90 (Łowca, Mag), S91 (cele 1–20 na L20), S92–S94 (regiony i bossy). „Boss bez wsparcia” (ROZWOJ 7.5): metryka `Balance.bossNoSupport` od S91 (Grimrok), S92–S94 stosują ją do swoich bossów."

-- S86 (G): the tables of the section "Klasy i ścieżki" (band "S86-paths"), in report order; every number comes from
-- tests/SkillModel.luau. The values are the fixture tests/fixtures/balance_paths.json.
function BalanceTables.tablesPaths(): { Table }
	local started = os.clock()
	local tb = BalanceTables.builder("S86-paths")
	local section, row = tb.section, tb.row
	local LEVELS = SkillModel.METRIC_LEVELS
	local byKey = SkillModel.byKey

	-- D2: the "Furia" reference
	section(
		"Odniesienie Berserkera „Furia”",
		{
			"poziom",
			"1 cel 60 s",
			"atak podst.",
			"R1",
			"wybuch 8 s",
			"grupa 3 · 8 s",
			"maks. HP",
			"EHP",
			"EHP czerwone",
			"Furia 1 cel",
			"Furia grupa",
			"Furia ROZWOJ",
			"kradzież / obrażenia w grupie",
			"× baza (topór)",
		},
		"Od S89 to liczby zamrożone: dane Berserkera i wspólnej podstawy Wojownika się nie zmieniają (mianownik R7 w S90 i wszystkich klas). Berserker `berserker.fury` z toporem dwuręcznym (ROZWOJ 7.5, 10.4, 10.6): mianownik każdego stosunku „× Berserker”. Furia krok po kroku (`Logic/Fury`, `HOOK_RULES.fury`), średnia stosów obok 7,5 z ROZWOJ 10.6; bilans kradzieży życia w walce z 3 potworami, które oddają (leczenie z kradzieży / przyjęte obrażenia); × baza = 1 cel 60 s / baza Wojownika z toporem. "
			.. PATHS_INTRO
	)
	for _, L in LEVELS do
		local f = SkillModel.furyReference(L)
		row(`L{L}`, {
			{ f.single60 },
			{ f.basic },
			{ f.r1, "2" },
			{ f.burst8 },
			{ f.group },
			{ f.maxHp },
			{ f.ehp },
			{ f.ehpRed },
			{ f.furyMean, "2" },
			{ f.furyMeanGroup, "2" },
			{ 7.5, "1" },
			{ f.lifesteal, "2" },
			{ f.vsBase, "2", 1.25, 1.35 },
		})
	end

	-- E: path targets
	local results = SkillModel.evaluateTargets()
	section(
		"Cele ścieżek: podsumowanie",
		{ "klasa · poziom", "w paśmie", "wierszy" },
		"Wiersze `SkillModel.PATH_TARGETS` (bez R4–R6) na 20 / 45 / 70 / 100; na 20 cele tabeli 1–20 (T-SK3, tempo solo wsparcia i tanka) asertuje blok „Balance 1-20: S91”, reszta to druk (pasma 45–100). Blok „Balance 20-100: paths” w `balance.spec` czyta tę samą `SkillModel.evaluateTargets`. "
			.. PATHS_INTRO
	)
	for _, c in B.CLASSES do
		for _, L in LEVELS do
			local ok, all = 0, 0
			for _, r in results do
				if r.classId == c and r.L == L then
					all += 1
					ok += if r.pass then 1 else 0
				end
			end
			row(`{CLASS_PL[c]} · {L}`, { { ok }, { all } })
		end
	end
	for _, c in B.CLASSES do
		section(
			`Cele ścieżek: {CLASS_PL[c]}`,
			{
				"cel · build · poziom",
				"wartość",
				"mieści się",
				"asertowany",
				"projekt (ROZWOJ)",
				"różnica",
				"źródło",
			},
			"Wartość z pasmem (poza pasmem pogrubiona), 1 = mieści się; asertowany = 1, gdy blok ścieżek w `balance.spec` sprawdza ten wiersz (S89: Wojownik i Kapłan; wiersz z polem `report` albo poziom z `reportAt` tylko drukowany, kto asertuje w etykiecie); projekt = liczba z tabeli ROZWOJ dla tego buildu i poziomu, różnica ponad 10% pogrubiona (przyczyna w SESJE S86, „model a ROZWOJ”). Źródło: sekcja ROZWOJ (kolumna = numer sekcji). R4 (S89): zysk opcji przełomu na buildzie z `SkillModel.R4_*_BUILDS`, opcje z `R4_UTILITY` i `R4_REPORT` tylko drukowane; R5: największe |broń / średnia − 1|; R6: trzecia część punktów rzędów 4–11 na punkt / średnia (moc z metryki i EHP, L100). "
				.. PATHS_INTRO
		)
		for _, r in results do
			if r.classId == c then
				local note = if r.note then ` ({r.note})` else ""
				local who = if r.report then ` [raport: {r.report}]` else ""
				local label = `{r.id} · {r.build}{note} · {r.L}{who}`
				local src = tonumber(string.match(r.source, "(%d+%.?%d*)")) or 0
				row(label, {
					{ r.value, "2", r.low, r.high },
					{ if r.pass then 1 else 0 },
					{ if r.asserted then 1 else 0 },
					{ r.project or 0 / 0, "2" },
					{ if r.project then r.value / r.project - 1 else 0 / 0, "%", -0.1, 0.1 },
					{ src, "1" },
				})
			end
		end
	end

	-- B: mechanics control cases
	section(
		"Mechaniki: przypadki kontrolne",
		{ "przypadek", "wartość" },
		"Liczby kontrolne mechanik B (testy w bloku „SkillModel: class mechanics (S86)”): kwota Leczenia na „Obrońcy”, kości i koło (`Roll`), podpalenie (Piętno Światła), średnia Furia, pułapki i kontrola, sokół, koszt z Ładunkami, kumulowanie. "
			.. PATHS_INTRO
	)
	do
		local healer = byKey("healer.dungeon")
		row(
			"B1 Leczenie Uzdrowiciela L45 / maks. HP „Obrońcy”",
			{ { SkillModel.oneHeal(healer, 45, SkillModel.defenderTank(45)), "%" } }
		)
		local dice = SkillModel.diceExpected(3, 0, false, 0)
		local double = SkillModel.diceExpected(3, 30, false, 0)
		local wheel = SkillModel.diceExpected(3, 0, true, 50)
		row("B2 kości: ściana (bez rollDouble)", { { dice[1], "2" } })
		row("B2 kości: ściana (rollDouble 30)", { { double[1], "2" } })
		row("B2 koło: ściana (boost 50)", { { wheel[1], "2" } })
		local inq = SkillModel.metrics(byKey("slayer.solo"), 45)
		row("B3 Piętno Światła: udział w 1 cel 60 s L45", { { inq.shares.brandOfLight or 0, "%" } })
		for _, L in { 45, 70, 100 } do
			row(`B5 średnia Furia „Furia” L{L} (ROZWOJ 7,5)`, { { SkillModel.fury(L).furyMean, "2" } })
		end
		local poacher = SkillModel.metrics(byKey("trapper.poacher"), 70)
		row("B8 Kłusownik L70: pułapki na minutę", { { poacher.trapsPerMinute, "1" } })
		row("B8 Kłusownik L70: kontrola celu", { { poacher.controlled, "%" } })
		local scout = SkillModel.metrics(byKey("scout.partyHunter"), 70)
		row("B9 Łowczy drużyny L70: uderzenia sokoła na minutę", { { scout.falconPerMinute, "1" } })
		local arc = SkillModel.metrics(byKey("arcanist.arcanistBoss"), 70)
		row("B12 Arkanista L70: średnio Ładunków", { { arc.chargesMean, "2" } })
		local discharge = SkillData.get("arcaneDischarge") :: any
		row(
			"B12 koszt czaru przy 4 Ładunkach / bez (Skills.chargeCostFactor)",
			{ { Skills.chargeCostFactor(4, 0), "2" } }
		)
		row("B12 Wyładowanie przy 4 Ładunkach (Skills.dischargeFactor)", {
			{ Skills.dischargeFactor(Skills.valueAt(discharge, "perCharge", 10), 4), "2" },
		})
		row("B13 kumulowanie: 100 i 100 po 1 s (suma)", { { SkillModel.accumulateCase(100, 100, 1, 4), "i" } })
	end

	-- C3: measured situations
	section(
		"Sytuacje zmierzone (C3)",
		{
			"build · poziom",
			"atak podst. 1 cel",
			"atak podst. grupa",
			"odstęp rzutów s",
			"żywioł broni",
			"lód: kontrola",
			"obszar w grupie",
			"kontrola 1 cel",
			"kontrola boss",
			"bez ruchu",
			"bez ruchu boss",
			"mana (boss 180 s)",
			"leczenie / s tanka",
		},
		`Założenia S84 (Balance.SITUATIONS) w kolumnach obok: atak podst. {B.SITUATIONS.basicShare.Warrior} (Mag {B.SITUATIONS.basicShare.Mage}), odstęp {B.SITUATIONS.skillInterval} s, żywioł {B.SITUATIONS.elementShare}, lód {B.SITUATIONS.iceUptime}, kontrola {B.SITUATIONS.controlled}, bez ruchu {B.SITUATIONS.still}, obszar {B.SITUATIONS.areaShare}. Zmierzone na buildach „do celów” (\`SkillModel.situations\`); \`Balance.traitTerms\` przyjmuje je czwartym argumentem, przełączenie domyślnych sytuacji to decyzja S88. `
			.. PATHS_INTRO
	)
	for _, c in B.CLASSES do
		for _, key in BalanceTables.TARGET_BUILDS[c] do
			for _, L in { 45, 70, 100 } do
				local s = SkillModel.situations(byKey(key), L)
				row(`{key} · {L}`, {
					{ s.basicShare, "%" },
					{ s.basicShareGroup, "%" },
					{ s.skillInterval, "1" },
					{ s.elementShare, "%" },
					{ s.iceUptime, "%" },
					{ s.areaShare, "%" },
					{ s.controlled, "%" },
					{ s.controlledBoss, "%" },
					{ s.still, "%" },
					{ s.stillBoss, "%" },
					{ s.mana or 0 / 0, "%" },
					{ s.dungeon or 0 / 0 },
				})
			end
		end
	end

	-- C6: traits in the skill model
	section(
		"Cechy w modelu umiejętności (C6)",
		{
			"cecha · build · sytuacja · poziom · rzadkość",
			"S84",
			"S84 z sytuacją zmierzoną",
			"model umiejętności",
			"STATY 14",
			"model − STATY",
		},
		"Wartość cechy = M(z) / M(bez) − 1 (definicja S84 / S88): S84 `Balance.traitValue`, ta sama z sytuacją zmierzoną (`traitTerms`, czwarty argument), model umiejętności na zdarzeniu (Fechtunek, Zastawa, Łamanie kości, Nękanie, Wstrząs, Żniwo przez `traitTerms` z sytuacją zmierzoną), szacunek STATY 14. Różnica ponad 1,5 pkt pogrubiona (lista „Dla S88”). Zwykły +0 i Mityczny +9. "
			.. PATHS_INTRO
	)
	for _, L in { 45, 70, 100 } do
		for _, rr in { { 1, 0, "Zwykły +0" }, { 5, 9, "Mityczny +9" } } do
			for _, def in ItemTraits.list do
				local t = SkillModel.traitRow(def.id, L, rr[1], rr[2])
				row(`{def.id} · {t.build} · {t.situation} · {L} · {rr[3]}`, {
					{ t.s84, "%" },
					{ t.measured, "%" },
					{ t.model, "%" },
					{ t.staty, "%" },
					{ t.model - t.staty, "%", -0.015, 0.015 },
				})
			end
		end
	end

	-- F2: guards
	local d1 = SkillModel.GUARD_D1
	section(
		"Strażniki T-SK (F2)",
		{ "build · poziom", "T-SK1 / własne L20", "T-SK2 / własne L20", "T-SK3 / areaCap", "T-SK1 L20", "T-SK2 L20" },
		`\`SkillModel.guards\`: progi ≤ 1,15, ≤ 1,25, ≤ 1,0 (pogrubione ponad); „własne L20” = ten sam build przycięty do L20. Odniesienia L20 planu (D1, sprzed przebudowy): T-SK1 W / Ł / M / K {d1.tsk1.Warrior} / {d1.tsk1.Hunter} / {d1.tsk1.Mage} / {d1.tsk1.Cleric}, T-SK2 {d1.tsk2.Warrior} / {d1.tsk2.Hunter} / {d1.tsk2.Mage} / {d1.tsk2.Cleric}, T-SK3 {d1.tsk3.Warrior} / {d1.tsk3.Hunter} / {d1.tsk3.Mage} / {d1.tsk3.Cleric}. Asertują S92 (25–44), S93 (45–69), S94 (70–100) po kotwicy S91. `
			.. PATHS_INTRO
	)
	for _, c in B.CLASSES do
		local keys = { "base" }
		for _, k in BalanceTables.TARGET_BUILDS[c] do
			table.insert(keys, k)
		end
		for _, key in keys do
			local build = SkillModel.build(key, c) :: SkillModel.Build
			local at20 = SkillModel.metrics(build, 20)
			for _, L in SkillModel.GUARD_LEVELS do
				local g = SkillModel.guards(build, L)
				row(`{c} {key} · {L}`, {
					{ g.tsk1rel, "2", nil, SkillModel.GUARD_LIMITS.tsk1rel },
					{ g.tsk2rel, "2", nil, SkillModel.GUARD_LIMITS.tsk2rel },
					{ g.tsk3cap, "2", nil, SkillModel.GUARD_LIMITS.tsk3cap },
					{ at20.tsk1, "2" },
					{ at20.tsk2, "2" },
				})
			end
		end
	end

	-- F3 / F4
	section(
		"G10 w modelu S86 (F3)",
		{ "wiersz", "wartość", "asertuje S87" },
		"`SkillModel.targetsG10`: T-SK4 z Ładunkami i biernymi zwrotami, T-SK5 z premiami B1; bez pola `report` tylko T-SK4 `destroyer.destroyerExp` i `arcanist.arcanistBoss` oraz T-SK5 `healer.dungeon` na `guardian.defender` (1 w ostatniej kolumnie). "
			.. PATHS_INTRO
	)
	for _, r in SkillModel.targetsG10() do
		row(r.label, { { r.value, "2", r.low, r.high }, { if (r :: any).report == nil then 1 else 0 } })
	end
	section(
		"Łąki na L20 w modelu S86 (F4)",
		{ "wiersz", "wartość", "asertowany" },
		"`SkillModel.targetsMeadows`: wiersze w paśmie asertuje blok regionów (1), reszta drukowana z powodem w kodzie (`MEADOWS_REPORT`, S91: buildy, które nie leczą tanka). "
			.. PATHS_INTRO
	)
	for _, r in SkillModel.targetsMeadows() do
		row(r.label, { { r.value, "2", r.low, r.high }, { if (r :: any).report == nil then 1 else 0 } })
	end

	-- D7: R4 / R5 / R6
	section(
		"R4: wartość opcji przełomu",
		{ "build · umiejętność · ranga · opcja · poziom", "zysk", "w buildzie" },
		"`SkillModel.optionGain`: wartość umiejętności w roli (60 s na odnowieniu, 1 cel albo 3 cele z obrażeniami w czasie; leczenie na „Obrońcy”) z opcją / bez tego przełomu − 1, na pierwszym z 45 / 70 / 100, na którym ranga go ma. Pasma testu (S89): przełom 5 0,08–0,17, przełom 10 0,17–0,28 (ROZWOJ 0: ok. +10–15% / +20–25%); 0 = opcja bez wartości w tej roli (użytkowa, `SkillModel.R4_UTILITY`). Wojownik i Kapłan na wszystkich poziomach: wiersze `r4.*` w „Cele ścieżek”. "
			.. PATHS_INTRO
	)
	for _, r in SkillModel.r4Rows() do
		local band = SkillModel.R4_BANDS[r.at]
		row(`{r.build} · {r.skill} · {r.at} · {r.choice} · {r.L}`, {
			{ r.value, "%", band[1], band[2] },
			{ if r.chosen then 1 else 0 },
		})
	end
	section(
		"R5: rozrzut ścieżek i broni",
		{ "rodzaj · build · broń · poziom", "zysk" },
		"`SkillModel.r5Rows`: (a) ścieżka bojowa w swojej metryce / średnia pary klasy w tej metryce − 1 (Łowca: Strzelec 1 cel, Traper obszar 8 s; Mag: Niszczyciel obszar 60 s, Arkanista boss 180 s); (b) każda broń ścieżki / średnia broni − 1. Pasmo R5 ±10% (ROZWOJ 0; ustalają S89–S90). "
			.. PATHS_INTRO
	)
	for _, r in SkillModel.r5Rows() do
		row(`{r.kind} · {r.build} · {r.weapon} · {r.L}`, { { r.value, "%", -0.1, 0.1 } })
	end
	section(
		"R6: wartość punktu (L100)",
		{ "build · węzeł", "rangi", "zysk na punkt", "× średnia ścieżki" },
		"`SkillModel.r6Rows` (P2): zysk metryki ścieżki z węzła rzędów 4–11 ścieżki głównej (pasywka albo modyfikacja; build bez jego rang) na punkt, wobec średniej węzłów buildu; ROZWOJ 0: „mniej więcej stała” (0 = węzeł bez wartości w tej metryce: obronny albo użytkowy). "
			.. PATHS_INTRO
	)
	for _, r in SkillModel.r6Rows() do
		row(`{r.build} · {r.node}`, { { r.ranks }, { r.perPoint, "%" }, { r.value, "2" } })
	end

	-- E3 Elites
	section(
		"Elity i Elity II (E3)",
		{
			"build · poziom",
			"Elita wygrana",
			"Elita czas s",
			"Elita HP na końcu",
			"Elita II wygrana",
			"Elita II czas s",
			"Elita II HP na końcu",
		},
		"`SkillModel.duel`: pojedynek z miksturami z Elitą i Elitą II regionu poziomu L (jaskinie `Balance.caveElites`, zdolność Elity II), potwór oddaje. Cel ROZWOJ 7.5: Elity wygrane, Elity II przegrane; wynik zależy od kotwic Elit S87 i potworów S92–S94, więc raport. "
			.. PATHS_INTRO
	)
	for _, key in { "guardian.loner", "guardian.commander", "healer.solo", "fortune.plunder", "scout.partyHunter" } do
		for _, L in LEVELS do
			local elite, elite2 = SkillModel.eliteKinds(L)
			if elite and elite2 then
				local a = SkillModel.duel(byKey(key), L, elite, "elite")
				local b = SkillModel.duel(byKey(key), L, elite2, "elite2")
				row(`{key} · {L}`, {
					{ if a.won then 1 else 0 },
					{ a.seconds, "s" },
					{ a.hpEnd, "%" },
					{ if b.won then 1 else 0 },
					{ b.seconds, "s" },
					{ b.hpEnd, "%" },
				})
			end
		end
	end

	-- B7 intercept
	section(
		"Przechwyt w modelu bossa (B7)",
		{
			"boss pasma (poziom)",
			"cios w Maga / HP",
			"z Przechwyceniem",
			"z Przechwyceniem i Osłoną",
			"część Strażnika / jego HP",
			"Mur Tarcz bez limitu",
			"Mur Tarcz z limitem",
		},
		"`SkillModel.interceptReport` (`Logic/Intercept`: `resolve`, `part`, `take` z `caps.interceptPerSecond`, `split` z Męczennikiem): największy cios bossa pasma w Maga drużyny domyślnej (S134: zwykły albo nieuniknięty cios do unikania) i czerwona strefa na całą drużynę z Murem Tarcz „Obrońcy” (S134: bez mechanik; podział, znamię i zaklęcie nie są strefą na każdego). Przykład ROZWOJ 10.6 (115% → 80%, Mur 116% / 74%) liczono przed S134; od S134 na L100 ok. 85% → 60% (z Osłoną 54%), Mur ok. 66% / 54%. "
			.. PATHS_INTRO
	)
	for _, L in LEVELS do
		local r = SkillModel.interceptReport(L)
		row(`{SkillModel.BOSS_AT[L]} ({L})`, {
			{ r.mageHit, "%" },
			{ r.mageKept, "%" },
			{ r.mageCovered, "%" },
			{ r.guardTook, "%" },
			{ r.wallNoCap, "%" },
			{ r.wallCap, "%" },
		})
	end

	-- B2 Fortune
	section(
		"Premia Fortuny dla drużyny (B2)",
		{ "poziom", "kości", "koło", "pech wroga: udział czasu", "pech wroga: średnio %" },
		"`SkillModel.fortuneBonus`: średnie w czasie 180 s ścian kości i koła (krytyk, szybkość ataku) na sojuszniku przeliczone na obrażenia „Furii” i pech (`misfortune`) na bossie. Projekt ROZWOJ 9.6: kości ok. +2%, koło ok. +12% na 10 s co 90 s, wróg chybia do 15%. "
			.. PATHS_INTRO
	)
	for _, L in LEVELS do
		local f = SkillModel.fortuneBonus(byKey("fortune.plunder"), L)
		row(`L{L}`, { { f.dice, "%" }, { f.wheel, "%" }, { f.missUptime, "%" }, { f.missMean, "1" } })
	end

	-- B8.4 traps
	section(
		"Pułapki: model a natychmiastowe koła (B8)",
		{ "build · poziom", "obszar 8 s", "obszar 8 s: koła", "1 cel 60 s", "1 cel 60 s: koła" },
		"„Kłusownik” z pułapkami według `Movement.trap` (sprawdzenie co `TRAP_CHECK`, czekanie na ściągnięcie) i z wyzwoleniem w chwili postawienia (ROZWOJ 11.6, „dla Trapera optymistycznie”). "
			.. PATHS_INTRO
	)
	for _, L in { 45, 70, 100 } do
		local a, b, c, d = SkillModel.trapTiming(byKey("trapper.poacher"), L)
		row(`trapper.poacher · {L}`, { { a }, { b }, { c }, { d } })
	end

	-- B of the support paths
	section(
		"Wsparcie: B na źródła",
		{ "build · poziom · źródło", "B" },
		"Chorąży (`SkillModel.standardSupport`): średnie w czasie premii drużynowych × `ASSUMPTIONS.bannerUptime`, każda przeliczona na obrażenia „Furii”; Zwiadowca (`SkillModel.scoutSupport`): średnia `enemyWeak` na bossie (najsilniejszy wpis). Projekt: Chorąży na 100. Głos 2%, Sztandar 1,8%, Natchnienie 0,7%, Miażdżący Cios 1,5%, Rozkaz 3,5% (× 0,9); Zwiadowca 6 / 6,8 / 9,5% na 45 / 70 / 100. "
			.. PATHS_INTRO
	)
	for _, entry in
		{
			{ "guardian.commander", false },
			{ "scout.partyHunter", true },
		}
	do
		for _, L in { 45, 70, 100 } do
			local build = byKey(entry[1])
			local s = if entry[2] then SkillModel.scoutSupport(build, L) else SkillModel.standardSupport(build, L)
			local names = {}
			for name in s.sources do
				table.insert(names, name)
			end
			table.sort(names)
			for _, name in names do
				row(`{entry[1]} · {L} · {name}`, { { s.sources[name], "%" } })
			end
			row(`{entry[1]} · {L} · razem`, { { s.B, "%" } })
		end
	end

	-- S90 (C4, I1): the Hunter's caps after the falling Dexterity
	section(
		"Łowca: Zręczność a limity (S90)",
		{ "build · poziom", "krytyk", "krytyk z Namierzeniem", "obrażenia kryt.", "szybkość ataku", "unik" },
		"`SkillModel.dexCaps`: wartości `StatCalc` przed obcięciem limitem `Data/Stats` (krytyk 60, szybkość 2,5, unik 30), Zręczność z oceną `DEX × min(1, 20/L)`, węzły, pasywki i przedmioty; krytyk z `sighted` Namierzenia na randze buildu. Asercja: wiersze `hunter.dexCaps` w „Cele ścieżek” (nadwyżka ≤ 0,5 pkt, szybkość ≤ 0,01; ROZWOJ 8, 11.6, 15.4). Projekt na 100.: Strzelec krytyk 26 (46 z Namierzeniem), obrażenia krytyczne 195%; Zwiadowca krytyk 23, unik 25, szybkość ×1,35 z Łukiem i ×1,76 z Łukiem Krótkim. "
			.. PATHS_INTRO
	)
	for _, key in
		{
			"marksman.kingslayer",
			"marksman.eliteHunter",
			"trapper.poacher",
			"trapper.poisoner",
			"scout.partyHunter",
			"scout.tracker",
		}
	do
		for _, L in { 20, 45, 70, 100 } do
			local c = SkillModel.dexCaps(byKey(key), L)
			row(`{key} · {L}`, {
				{ c.crit, "1", nil, c.critCap },
				{ c.critSighted, "1", nil, c.critCap },
				{ c.critDmg, "i" },
				{ c.speed, "2", nil, c.speedCap },
				{ c.dodge, "1", nil, c.dodgeCap },
			})
		end
	end

	-- S90 (F4, I1): the Mage's mana
	section(
		"Mag: mana (S90)",
		{
			"build · poziom",
			"zapotrzebowanie / s",
			"regeneracja / s",
			"bierne zwroty / s",
			"T-SK4",
			"Inwokacja / s",
			"T-SK4 z Inwokacją",
		},
		"`SkillModel.manaRow`: zapotrzebowanie = każdy czar z obrażeniami na odnowieniu przez 60 s bez limitu many (koszt przez `Skills.cost` z krzywą `manaCost` i Ładunkami), dochód = regeneracja z węzłami i bierne zwroty (Odzysk, Kaskada z walki z grupą); Inwokacja na każdym odnowieniu osobno (jej % puli / odnowienie). Pasma ROZWOJ 12.0, 12.7 (asertowane w „Cele ścieżek”, `mage.tsk4`, i w G10): Niszczyciel exp 2,0–2,8, boss z Oszczędnym Splotem 1,6–2,8, Arkanista 2,0–2,4, z Przeciążeniem 2,6–2,8; baza 1,1–1,4 tylko druk. "
			.. PATHS_INTRO
	)
	for _, key in
		{
			"base",
			"destroyer.destroyerExp",
			"destroyer.destroyerBoss",
			"arcanist.arcanistBoss",
			"arcanist.arcanistOverload",
		}
	do
		for _, L in { 45, 70, 100 } do
			local m = SkillModel.manaRow(SkillModel.build(key, "Mage") :: SkillModel.Build, L)
			local band = SkillModel.TSK4_BANDS[key] or { 2.0, 3.0 }
			row(`{key} · {L}`, {
				{ m.demand, "1" },
				{ m.regen, "1" },
				{ m.returns, "2" },
				{ m.ratio, "2", band[1], band[2] },
				{ m.evocation, "1" },
				{ m.ratioEvocation, "2" },
			})
		end
	end

	-- S90 (I2): the class base at L20, the input of S91 (ROZWOJ 2.5); S91: the anchor after the retune is "Kotwica L20 (S91)"
	section(
		"Baza na L20 dla S91 (S90)",
		{ "klasa · build", "R1 (T-SK1) na L20", "dziś (2.5)", "projekt przebudowy (2.5)" },
		"Łowca i Mag bez ścieżki głównej na L20 (podstawa na rangach z L20; Salwa i Meteor od 30., Instynkt Drapieżnika i Burza Piorunów od 45.) i każdy build wzorcowy przycięty do L20 (rzędy 1–2 ścieżki, 10 punktów): obrażenia z umiejętności × atak podstawowy (R1) obok „dziś” i projektu z ROZWOJ 2.5. Liczone na bieżących danych (S91 przestroiło rangi ≤ 20; kotwica L20 w tabeli „Kotwica L20 (S91)”). "
			.. PATHS_INTRO
	)
	for _, spec in { { "Hunter", 2.12, 1.97 }, { "Mage", 2.37, 2.22 } } :: { { any } } do
		local c = spec[1]
		for _, build in SkillModel.builds(c) do
			local m = SkillModel.metrics(build, 20)
			row(`{CLASS_PL[c]} · {build.key}`, { { m.r1, "2" }, { spec[2], "2" }, { spec[3], "2" } })
		end
	end

	-- S90 (I1): report-only rows of docs/archiwum/sesje/S90.md "Tylko raport"
	section(
		"Łowca i Mag: tylko raport (S90)",
		{ "wiersz · poziom", "wartość", "projekt / pasmo" },
		"Pozycje „Tylko raport” S90 (kto asertuje w etykiecie): moc √(1 cel 60 s × EHP) Strzelca wobec „Furii” (G5 0,95–1,10), Traper wobec „Furii” (zwolniony z R7, projekt 1,01–1,10), „Truciciel” na celu bossa 60 s i 180 s wobec bazy z tą samą bronią (stosy trucizny, 11.7 ryzyko 3), EHP Zwiadowcy wobec bazy (projekt 1,17–1,26), Arkanista z Przeciążeniem wobec bazy i Niszczyciela (boss 180 s; projekt na 100. 1,52 i 1,28), udział Strumienia Arkanów (boss 180 s z nim / bez; projekt ×1,03 na 70., ×1,08 na 100.), czas na potwora z odpoczynkiem (baza, Niszczyciel exp, Arkanista; s), rozrzut żywiołów (max / min − 1, 1 cel 60 s i obszar 60 s; lista „Dla właściciela” ponad 15%). T-SK6 z drużyną S92 (Królobójca) w tabeli T-SK6, Elity i Elity II Zwiadowcy w E3, B Zwiadowcy na źródła wyżej, premia za różne klasy w tabelach regionów: asercje w S92–S94. "
			.. PATHS_INTRO
	)
	do
		local fury = SkillModel.FURY
		for _, L in { 20, 45, 70, 100 } do
			local f = SkillModel.metrics(byKey(fury), L)
			local function power(m: any): number
				return math.sqrt(m.single60 * m.ehp)
			end
			for _, w in { "longbow", "heavycrossbow" } do
				local b = SkillModel.withWeapon(byKey("marksman.kingslayer"), w, "quiver")
				local m = SkillModel.metrics(b, L)
				row(`moc Strzelca ({w}) / Furia · {L} [raport: S92–S94]`, {
					{ power(m) / power(f), "2", 0.95, 1.10 },
					{ 0 / 0, "2" },
				})
			end
			for _, w in { "crossbow", "bow" } do
				local b = SkillModel.withWeapon(byKey("trapper.poacher"), w, "quiver")
				row(`Traper ({w}) / Furia, 1 cel 60 s · {L} [zwolniony z R7]`, {
					{ SkillModel.metrics(b, L).single60 / f.single60, "2", 1.01, 1.10 },
					{ 0 / 0, "2" },
				})
			end
			local poisoner = byKey("trapper.poisoner")
			local pBase = SkillModel.baseFor(poisoner)
			local function onBoss(build: SkillModel.Build, seconds: number): number
				local sp = SkillModel.player(build, L)
				return SkillModel.fight(sp, { seconds = seconds, targets = { B.monster(B.GENERIC, L, "boss") } }).dps
			end
			row(`Truciciel / baza, boss 60 s · {L} [raport]`, {
				{ onBoss(poisoner, 60) / onBoss(pBase, 60), "2" },
				{ 0 / 0, "2" },
			})
			row(`Truciciel / baza, boss 180 s · {L} [raport]`, {
				{ onBoss(poisoner, 180) / onBoss(pBase, 180), "2" },
				{ 0 / 0, "2" },
			})
			local scout = byKey("scout.partyHunter")
			row(`EHP Zwiadowcy / bazy · {L} [raport]`, {
				{ SkillModel.metrics(scout, L).ehp / SkillModel.metrics(SkillModel.baseFor(scout), L).ehp, "2" },
				{ 1.2, "2" },
			})
			local over = SkillModel.metrics(byKey("arcanist.arcanistOverload"), L)
			local overBase = SkillModel.metrics(SkillModel.baseFor(byKey("arcanist.arcanistOverload")), L)
			local dBoss = SkillModel.metrics(byKey("destroyer.destroyerBoss"), L)
			row(`Przeciążenie / baza, boss 180 s · {L} [raport]`, {
				{ over.boss180 / overBase.boss180, "2" },
				{ if L == 100 then 1.52 else 0 / 0, "2" },
			})
			row(`Przeciążenie / Niszczyciel (boss) · {L} [raport]`, {
				{ over.boss180 / dBoss.boss180, "2" },
				{ if L == 100 then 1.28 else 0 / 0, "2" },
			})
			if L >= 60 then
				local arc = byKey("arcanist.arcanistBoss")
				row(`udział Strumienia (z / bez), boss 180 s · {L} [raport]`, {
					{
						SkillModel.metrics(arc, L).boss180
							/ SkillModel.metrics(SkillModel.withoutSkill(arc, "arcaneTorrent"), L).boss180,
						"2",
					},
					{ if L == 70 then 1.03 elseif L == 100 then 1.08 else 0 / 0, "2" },
				})
			end
			if L >= 45 then
				for _, key in { "destroyer.destroyerExp", "arcanist.arcanistBoss" } do
					row(`czas na potwora z odpoczynkiem: {key} · {L} [raport]`, {
						{ SkillModel.restPerMonster(byKey(key), L), "1" },
						{ 0 / 0, "2" },
					})
				end
				row(`czas na potwora z odpoczynkiem: baza · {L} [raport]`, {
					{ SkillModel.restPerMonster(SkillModel.baseFor(byKey("destroyer.destroyerExp")), L), "1" },
					{ 0 / 0, "2" },
				})
				for _, key in { "destroyer.destroyerExp", "arcanist.arcanistBoss" } do
					local m = SkillModel.metrics(byKey(key), L)
					for _, field in { "single60", "aoe3sus" } do
						local lo, hi = math.huge, 0
						for _, e in m.byElement or {} do
							local v = (e :: any)[field]
							lo, hi = math.min(lo, v), math.max(hi, v)
						end
						row(`rozrzut żywiołów {key} {field} · {L} [właściciel]`, {
							{ hi / math.max(1e-9, lo) - 1, "%", nil, 0.15 },
							{ 0 / 0, "2" },
						})
					end
				end
			end
		end
	end

	-- D10: model and ROZWOJ
	section(
		"Model a ROZWOJ (D10)",
		{ "cel · build · poziom (przyczyna)", "model", "projekt", "różnica" },
		"Wiersze celów z liczbą z tabeli ROZWOJ (9.6, 10.6, 11.6, 12.7) dla tego samego buildu i poziomu; różnica ponad 10% pogrubiona, przyczyna w etykiecie (stała, klucz migawki) i w SESJE S86. Model jest prawdą, chyba że różnica wskazała błąd odwzorowania serwera. "
			.. PATHS_INTRO
	)
	for _, r in results do
		if r.project then
			row(
				`{r.id} · {r.build} · {r.L}{if r.note then ` ({r.note})` else ""} ({BalanceTables.PATH_CAUSES[r.id] or "–"})`,
				{
					{ r.value, "2" },
					{ r.project, "2" },
					{ r.value / r.project - 1, "%", -0.1, 0.1 },
				}
			)
		end
	end
	BalanceTables.pathSeconds = os.clock() - started
	return tb.tables
end

-- Paths fixture (S86 H1) --------------------------------------------------------------------------------------------

BalanceTables.PATHS_FIXTURE_PATH = "tests/fixtures/balance_paths.json"
-- Modules the S86 skill model reads (dataHash): a change in any of them may change the tables (S87 and later).
BalanceTables.PATH_MODEL_MODULES = {
	"Skills/Cleric",
	"Skills/Hunter",
	"Skills/Mage",
	"Skills/Warrior",
	"Skills/init",
	"Paths/Cleric",
	"Paths/Hunter",
	"Paths/Mage",
	"Paths/Warrior",
	"Paths/init",
	"SkillCurves",
	"LevelCurves",
	"Classes",
	"Combat",
	"BuffCategories",
	"Stats",
	"ItemTraits",
	"Items/Bases",
	"Items/Consumables",
	"Bonuses",
	"Rarities",
	"Monsters",
	"MonsterAbilities",
	"Bosses",
	"Families",
	-- read too: hit delays (SkillMotions.hitDelay), the Elite caves and the region kinds (Balance.caveElites,
	-- kindAtRegion; the Areas modules hash their picked numbers), STATY 14 of the trait table (ItemWeights)
	"SkillMotions",
	"Areas/Caves",
	"Areas/meadows",
	"Areas/duskwood",
	"Areas/frostpeak",
	"Areas/ashen",
	"AreaProfiles",
	"ItemWeights",
	"Config",
}

-- dataHash of a fixture: per module, FNV-1a of the sorted "key=%.10g" lines of its Balance.dataDump part (the
-- entries of tools/balance_reasons.luau; Config with CONFIG_KEYS and `configExtra`).
function BalanceTables.dataHashOf(modules: { string }, configExtra: { string }): { [string]: string }
	local Reasons = (require :: any)("../tools/balance_reasons")
	local entries = {}
	for _, name in modules do
		if name ~= "Config" then
			local path = `Data/{name}`
			local found: any = { path = path }
			for _, entry in Reasons.BALANCE_MODULES do
				if entry.path == path then
					found = entry
				end
			end
			table.insert(entries, found)
		end
	end
	local config = table.clone(Reasons.CONFIG_KEYS)
	for _, key in configExtra do
		table.insert(config, key)
	end
	local skipped = B.skippedFunctions
	local dump = B.dataDump({ BALANCE_MODULES = entries, CONFIG_KEYS = config, NOT_BALANCE = {}, reasons = {} })
	B.skippedFunctions = skipped
	local lines: { [string]: { string } } = {}
	for key, v in dump do
		local module = string.match(key, "^([^:]+):") :: string
		lines[module] = lines[module] or {}
		table.insert(lines[module], `{key}={string.format("%.10g", v)}`)
	end
	local out: { [string]: string } = {}
	for _, name in modules do
		local list = lines[name] or {}
		table.sort(list)
		out[name] = string.format("%08x", BalanceTables.fnv1a(table.concat(list, "\n")))
	end
	return out
end

function BalanceTables.pathDataHash(): { [string]: string }
	return BalanceTables.dataHashOf(BalanceTables.PATH_MODEL_MODULES, { "Skills" })
end

function BalanceTables.readPathsFixture(): any?
	if not fs.isFile(BalanceTables.PATHS_FIXTURE_PATH) then
		return nil
	end
	return serde.decode("json", fs.readFile(BalanceTables.PATHS_FIXTURE_PATH))
end

-- The S86 tables against tests/fixtures/balance_paths.json (the shape of itemsFixtureDiff).
function BalanceTables.pathsFixtureDiff(now: { [string]: number }?, tolerance: number?): ItemsFixtureReport
	local file = BalanceTables.readPathsFixture()
	local before: { [string]: number } = if file then file.values or {} else {}
	local values = now or BalanceTables.values(BalanceTables.tablesPaths())
	local tol = tolerance
		or (if file and file.meta then file.meta.tolerance else nil)
		or BalanceTables.FIXTURE_TOLERANCE
	local hash = BalanceTables.pathDataHash()
	local changed: { string } = {}
	for _, name in BalanceTables.PATH_MODEL_MODULES do
		if not file or not file.dataHash or file.dataHash[name] ~= hash[name] then
			table.insert(changed, name)
		end
	end
	local diffs: { FixtureDiff } = {}
	local missing: { string } = {}
	local added: { string } = {}
	local count = 0
	for key, b in before do
		count += 1
		local a = values[key]
		if a == nil then
			table.insert(missing, key)
		else
			local rel = BalanceTables.relative(a, b)
			if rel > tol then
				table.insert(diffs, { key = key, before = b, after = a, rel = rel, allowed = false })
			end
		end
	end
	for key in values do
		if before[key] == nil then
			table.insert(added, key)
		end
	end
	table.sort(diffs, function(x, y)
		if x.rel ~= y.rel then
			return x.rel > y.rel
		end
		return x.key < y.key
	end)
	table.sort(missing)
	table.sort(added)
	return {
		found = file ~= nil,
		sameData = file ~= nil and #changed == 0,
		changedModules = changed,
		count = count,
		diffs = diffs,
		missing = missing,
		added = added,
	}
end

-- 1-20 fixture (S83) --------------------------------------------------------------------------------------------

BalanceTables.FIXTURE_PATH = "tests/fixtures/balance_1_20.json"
BalanceTables.FIXTURE_TOLERANCE = 0.005
-- S91: levels 1-20 are frozen. Every future difference is an entry here (key -> before = fixture, after = now, why)
-- and a DECYZJE line; read by balance1_20.spec and by G12 (Balance.targetsGlobal, tools/balance_report).
export type AllowedDiff = { before: number, after: number, why: string }
-- S109: new 1-20 baseline (quests S95-S109). Every future difference is an entry here (key, before, after, why)
-- and a line in DECYZJE.
BalanceTables.ALLOWED_1_20_DIFFS = {
	-- Łowca A P8 (2026-12-16): the Hunter model learns the Drzewka 2.0 mechanics, P8 retune
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|grupa 3 × 8 s"] = {
		before = 148.606473,
		after = 187.90531,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|T-SK3"] = {
		before = 1.26513252,
		after = 1.44945988,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|T-SK3"] = {
		before = 1.25007279,
		after = 1.42532191,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|T-SK3"] = {
		before = 1.25054943,
		after = 1.41440348,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|T-SK2"] = {
		before = 2.09255355,
		after = 2.32543809,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|T-SK2"] = {
		before = 2.41217942,
		after = 2.65047527,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|R1"] = {
		before = 1.83147297,
		after = 1.9737913,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|DPS 1 cel 60 s"] = {
		before = 104.046232,
		after = 111.898055,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|T-SK2"] = {
		before = 2.606092,
		after = 2.73314347,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|T-SK3"] = {
		before = 1.51073626,
		after = 1.43810502,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|R1"] = {
		before = 1.9491403,
		after = 2.02577791,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|T-SK2"] = {
		before = 2.52109099,
		after = 2.4423363,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|T-SK2"] = {
		before = 2.61160628,
		after = 2.53274385,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|T-SK2"] = {
		before = 1.98236544,
		after = 1.92341711,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|T-SK2"] = {
		before = 2.24825162,
		after = 2.18511894,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|T-SK2"] = {
		before = 2.24423805,
		after = 2.18318885,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|R1"] = {
		before = 2.17411674,
		after = 2.12460348,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|R1"] = {
		before = 2.07262102,
		after = 2.02751959,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|R1"] = {
		before = 1.89603683,
		after = 1.8574862,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|T-SK2"] = {
		before = 1.69921398,
		after = 1.66853901,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|R1"] = {
		before = 2.02044071,
		after = 1.98724304,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|R1"] = {
		before = 1.66951567,
		after = 1.6509042,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|T-SK3"] = {
		before = 1.43928098,
		after = 1.42853308,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|T-SK3"] = {
		before = 1.3433742,
		after = 1.35189171,
		why = "Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["1 na 1 z potworem na poziomie gracza|10|Kapłan HP"] = {
		before = 0.1156774216,
		after = 0.08379705761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Kapłan s"] = {
		before = 9.554964263,
		after = 6.692053623,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Mag HP"] = {
		before = 0.1743053677,
		after = 0.1434540072,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Mag s"] = {
		before = 6.35207622,
		after = 4.448832409,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Wojownik HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Wojownik s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Łowca HP"] = {
		before = 0.1655336439,
		after = 0.1319592668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|10|Łowca s"] = {
		before = 6.869606994,
		after = 4.811297782,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Kapłan HP"] = {
		before = 0.1155945457,
		after = 0.08316398723,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Kapłan s"] = {
		before = 9.820691498,
		after = 6.874484048,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Mag HP"] = {
		before = 0.175930551,
		after = 0.1444895866,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Mag s"] = {
		before = 6.369933381,
		after = 4.458953367,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Wojownik HP"] = {
		before = 0.1401718287,
		after = 0.1071957412,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Wojownik s"] = {
		before = 7.781544194,
		after = 5.447080936,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Łowca HP"] = {
		before = 0.1623656649,
		after = 0.1294765909,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|11|Łowca s"] = {
		before = 6.685765578,
		after = 4.680035904,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Kapłan HP"] = {
		before = 0.1161617033,
		after = 0.08324753409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Kapłan s"] = {
		before = 9.945326347,
		after = 6.961728443,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Mag HP"] = {
		before = 0.1775726614,
		after = 0.1460268949,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Mag s"] = {
		before = 6.392659414,
		after = 4.47486159,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Wojownik HP"] = {
		before = 0.1404327383,
		after = 0.1073365233,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Wojownik s"] = {
		before = 7.848650499,
		after = 5.494055349,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Łowca HP"] = {
		before = 0.1632908644,
		after = 0.1298309971,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|12|Łowca s"] = {
		before = 6.739911761,
		after = 4.717938233,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Kapłan HP"] = {
		before = 0.1162011706,
		after = 0.0829568289,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Kapłan s"] = {
		before = 10.17778391,
		after = 7.127078654,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Mag HP"] = {
		before = 0.1777872675,
		after = 0.1458249096,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Mag s"] = {
		before = 6.406911633,
		after = 4.486493676,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Wojownik HP"] = {
		before = 0.1405892544,
		after = 0.1074385764,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Wojownik s"] = {
		before = 7.902155766,
		after = 5.533550937,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Łowca HP"] = {
		before = 0.1600596152,
		after = 0.1272416878,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|13|Łowca s"] = {
		before = 6.581160871,
		after = 4.608513168,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Kapłan HP"] = {
		before = 0.1162880049,
		after = 0.08271785352,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Kapłan s"] = {
		before = 10.24485307,
		after = 7.166643156,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Mag HP"] = {
		before = 0.178694208,
		after = 0.1466903867,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Mag s"] = {
		before = 6.398344391,
		after = 4.475872005,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Wojownik HP"] = {
		before = 0.1402858652,
		after = 0.1071042368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Wojownik s"] = {
		before = 7.930314285,
		after = 5.54754004,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Łowca HP"] = {
		before = 0.1603489386,
		after = 0.127276325,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|14|Łowca s"] = {
		before = 6.593450458,
		after = 4.612355715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Kapłan HP"] = {
		before = 0.1132445224,
		after = 0.08038922516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Kapłan s"] = {
		before = 10.13217814,
		after = 7.091461513,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Mag HP"] = {
		before = 0.1747568076,
		after = 0.1434760683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Mag s"] = {
		before = 6.212218507,
		after = 4.347901096,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Wojownik HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Wojownik s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Łowca HP"] = {
		before = 0.1568627864,
		after = 0.1246907241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|15|Łowca s"] = {
		before = 6.437711731,
		after = 4.505722691,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Kapłan HP"] = {
		before = 0.1132060166,
		after = 0.08019843139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Kapłan s"] = {
		before = 10.18781811,
		after = 7.132445726,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Mag HP"] = {
		before = 0.1751792072,
		after = 0.1438891482,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Mag s"] = {
		before = 6.205303431,
		after = 4.344305076,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Wojownik HP"] = {
		before = 0.1361529807,
		after = 0.1041691481,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Wojownik s"] = {
		before = 7.754362697,
		after = 5.428794515,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Łowca HP"] = {
		before = 0.15682539,
		after = 0.1246133792,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|16|Łowca s"] = {
		before = 6.439403424,
		after = 4.508197431,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Kapłan HP"] = {
		before = 0.1128891104,
		after = 0.07979794468,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Kapłan s"] = {
		before = 10.33275949,
		after = 7.237443763,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Mag HP"] = {
		before = 0.1749042917,
		after = 0.1436011505,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Mag s"] = {
		before = 6.191487493,
		after = 4.336744951,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Wojownik HP"] = {
		before = 0.135693624,
		after = 0.1038498191,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Wojownik s"] = {
		before = 7.761196582,
		after = 5.436226776,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Łowca HP"] = {
		before = 0.1532439827,
		after = 0.121851719,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|17|Łowca s"] = {
		before = 6.274777898,
		after = 4.395084606,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Kapłan HP"] = {
		before = 0.1129793501,
		after = 0.07973038508,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Kapłan s"] = {
		before = 10.36464832,
		after = 7.253590154,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Mag HP"] = {
		before = 0.174849052,
		after = 0.1435193543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Mag s"] = {
		before = 6.182165889,
		after = 4.326523801,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Wojownik HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Wojownik s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Łowca HP"] = {
		before = 0.1528293132,
		after = 0.1214161831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|18|Łowca s"] = {
		before = 6.264709507,
		after = 4.384291083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Kapłan HP"] = {
		before = 0.1124916173,
		after = 0.07916521692,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Kapłan s"] = {
		before = 10.49603875,
		after = 7.347227123,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Mag HP"] = {
		before = 0.174347243,
		after = 0.1430458179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Mag s"] = {
		before = 6.162897755,
		after = 4.314028428,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Wojownik HP"] = {
		before = 0.1347566936,
		after = 0.1030768002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Wojownik s"] = {
		before = 7.776960158,
		after = 5.44387211,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Łowca HP"] = {
		before = 0.1497432447,
		after = 0.1191412315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|19|Łowca s"] = {
		before = 6.12056339,
		after = 4.284394373,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Kapłan HP"] = {
		before = 0.06581311618,
		after = 0.05182485102,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Kapłan s"] = {
		before = 4.980785653,
		after = 3.464894367,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Mag HP"] = {
		before = 0.07775308357,
		after = 0.06532751328,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Mag s"] = {
		before = 4.29157479,
		after = 2.985443332,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Wojownik HP"] = {
		before = 0.06510784217,
		after = 0.05164476493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Wojownik s"] = {
		before = 4.687980656,
		after = 3.261203934,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Łowca HP"] = {
		before = 0.07589579592,
		after = 0.06219531672,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|1|Łowca s"] = {
		before = 4.601432054,
		after = 3.200996211,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Kapłan HP"] = {
		before = 0.1102713103,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Kapłan s"] = {
		before = 10.28348595,
		after = 7.194208277,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Mag HP"] = {
		before = 0.1712785634,
		after = 0.1407517522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Mag s"] = {
		before = 6.015944354,
		after = 4.20868535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Wojownik HP"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Wojownik s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Łowca HP"] = {
		before = 0.1488287634,
		after = 0.1182469497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|20|Łowca s"] = {
		before = 6.103447061,
		after = 4.269901236,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Kapłan HP"] = {
		before = 0.09405283318,
		after = 0.07315097854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Kapłan s"] = {
		before = 6.610865843,
		after = 4.592812059,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Mag HP"] = {
		before = 0.1150500337,
		after = 0.09564131847,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Mag s"] = {
		before = 5.495304415,
		after = 3.817790436,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Wojownik HP"] = {
		before = 0.1002371996,
		after = 0.07774497949,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Wojownik s"] = {
		before = 6.128196404,
		after = 4.257483818,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Łowca HP"] = {
		before = 0.1140278277,
		after = 0.09262694233,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|2|Łowca s"] = {
		before = 5.949422446,
		after = 4.133282962,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Kapłan HP"] = {
		before = 0.1237767064,
		after = 0.09525374435,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Kapłan s"] = {
		before = 8.790403634,
		after = 6.132839745,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Mag HP"] = {
		before = 0.1586476205,
		after = 0.1310540424,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Mag s"] = {
		before = 6.955751916,
		after = 4.852850174,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Wojownik HP"] = {
		before = 0.1432849557,
		after = 0.1092104415,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Wojownik s"] = {
		before = 7.888037017,
		after = 5.503281639,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Łowca HP"] = {
		before = 0.15901382,
		after = 0.1286124587,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|3|Łowca s"] = {
		before = 7.575086228,
		after = 5.28494388,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Kapłan HP"] = {
		before = 0.1244992851,
		after = 0.09497252612,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Kapłan s"] = {
		before = 8.928699419,
		after = 6.265753978,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Mag HP"] = {
		before = 0.1657714532,
		after = 0.1373857147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Mag s"] = {
		before = 6.878947579,
		after = 4.827331635,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Wojownik HP"] = {
		before = 0.14634764,
		after = 0.1117012642,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Wojownik s"] = {
		before = 7.916450864,
		after = 5.555404115,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Łowca HP"] = {
		before = 0.1570765734,
		after = 0.1275345536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|4|Łowca s"] = {
		before = 7.04558862,
		after = 4.944272716,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Kapłan HP"] = {
		before = 0.1151638887,
		after = 0.08643611636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Kapłan s"] = {
		before = 8.584693971,
		after = 5.997525925,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Mag HP"] = {
		before = 0.1614996389,
		after = 0.1336795013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Mag s"] = {
		before = 6.35698355,
		after = 4.441180288,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Wojownik HP"] = {
		before = 0.137596053,
		after = 0.1054234019,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Wojownik s"] = {
		before = 7.402893149,
		after = 5.171884255,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Łowca HP"] = {
		before = 0.1643162204,
		after = 0.1318737025,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|5|Łowca s"] = {
		before = 7.263436432,
		after = 5.074455589,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Kapłan HP"] = {
		before = 0.1173527334,
		after = 0.08729035318,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Kapłan s"] = {
		before = 8.866178751,
		after = 6.193286628,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Mag HP"] = {
		before = 0.1673844737,
		after = 0.1380021953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Mag s"] = {
		before = 6.433728138,
		after = 4.494148332,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Wojownik HP"] = {
		before = 0.1406627171,
		after = 0.1075911246,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Wojownik s"] = {
		before = 7.575551066,
		after = 5.29174523,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Łowca HP"] = {
		before = 0.1627722508,
		after = 0.1305744817,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|6|Łowca s"] = {
		before = 6.988412559,
		after = 4.881611714,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Kapłan HP"] = {
		before = 0.117628585,
		after = 0.08642945556,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Kapłan s"] = {
		before = 9.268224322,
		after = 6.468156551,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Mag HP"] = {
		before = 0.1721578834,
		after = 0.1416739893,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Mag s"] = {
		before = 6.509382483,
		after = 4.542801672,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Wojownik HP"] = {
		before = 0.1422646006,
		after = 0.1085972631,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Wojownik s"] = {
		before = 7.731908431,
		after = 5.395984434,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Łowca HP"] = {
		before = 0.1606867733,
		after = 0.1285079716,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|7|Łowca s"] = {
		before = 6.794284991,
		after = 4.741630915,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Kapłan HP"] = {
		before = 0.1191087311,
		after = 0.08725652292,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Kapłan s"] = {
		before = 9.483119156,
		after = 6.642997175,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Mag HP"] = {
		before = 0.1758387127,
		after = 0.1446688155,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Mag s"] = {
		before = 6.562364539,
		after = 4.596986327,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Wojownik HP"] = {
		before = 0.144007924,
		after = 0.1101080602,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Wojownik s"] = {
		before = 7.855893899,
		after = 5.503113493,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Łowca HP"] = {
		before = 0.1653997203,
		after = 0.1321702344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|8|Łowca s"] = {
		before = 6.941250618,
		after = 4.86239891,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Kapłan HP"] = {
		before = 0.1193797927,
		after = 0.0867061091,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Kapłan s"] = {
		before = 9.816948829,
		after = 6.863364658,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Mag HP"] = {
		before = 0.1782048094,
		after = 0.146339011,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Mag s"] = {
		before = 6.60177701,
		after = 4.615528083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Wojownik HP"] = {
		before = 0.1450663724,
		after = 0.1106617303,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Wojownik s"] = {
		before = 7.964833424,
		after = 5.568487437,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Łowca HP"] = {
		before = 0.163152721,
		after = 0.130208236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["1 na 1 z potworem na poziomie gracza|9|Łowca s"] = {
		before = 6.774502856,
		after = 4.736286629,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Cleric holystaff|moc / domyślny zestaw"] = {
		before = 0.9709052389,
		after = 0.9605173856,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Cleric mace1h + relic|moc / domyślny zestaw"] = {
		before = 0.9599281025,
		after = 0.9496576951,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Ceny|miecz ilvl 10|cena kupna"] = {
		before = 240,
		after = 400,
		why = "owner 2026-12-11: NPC shop prices too low (Data/ItemValue buyMul 3 -> 5, teleport stones x4-5)",
	},
	["Ceny|miecz ilvl 10|wartość"] = {
		before = 60,
		after = 80,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Ceny|miecz ilvl 15|cena kupna"] = {
		before = 360,
		after = 600,
		why = "owner 2026-12-11: NPC shop prices too low (Data/ItemValue buyMul 3 -> 5, teleport stones x4-5)",
	},
	["Ceny|miecz ilvl 15|wartość"] = {
		before = 90,
		after = 120,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Ceny|miecz ilvl 20|cena kupna"] = {
		before = 480,
		after = 800,
		why = "owner 2026-12-11: NPC shop prices too low (Data/ItemValue buyMul 3 -> 5, teleport stones x4-5)",
	},
	["Ceny|miecz ilvl 20|wartość"] = {
		before = 120,
		after = 160,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Ceny|miecz ilvl 5|cena kupna"] = {
		before = 120,
		after = 200,
		why = "owner 2026-12-11: NPC shop prices too low (Data/ItemValue buyMul 3 -> 5, teleport stones x4-5)",
	},
	["Ceny|miecz ilvl 5|wartość"] = {
		before = 30,
		after = 40,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Ceny|stone_return|cena kupna"] = {
		before = 20,
		after = 100,
		why = "owner 2026-12-11: NPC shop prices too low (Data/ItemValue buyMul 3 -> 5, teleport stones x4-5)",
	},
	["Drop: poziom przedmiotów i rzadkości|10|Heroiczne do klasy/h (Elity)"] = {
		before = 0.9382789353,
		after = 0.9123833148,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Drop: poziom przedmiotów i rzadkości|10|Unikatowe do klasy/poziom"] = {
		before = 0.5047823277,
		after = 0.4460395449,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|10|zabicia (grind + questy)"] = {
		before = 9.897692701,
		after = 30.68727519,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|15|Heroiczne do klasy/h (Elity)"] = {
		before = 1.051545271,
		after = 0.9999287481,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Drop: poziom przedmiotów i rzadkości|15|Unikatowe do klasy/poziom"] = {
		before = 0.8899157903,
		after = 0.6932293894,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|15|zabicia (grind + questy)"] = {
		before = 17.44932922,
		after = 47.69380044,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|18|Heroiczne do klasy/h (Elity)"] = {
		before = 1.094544849,
		after = 1.030677736,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Drop: poziom przedmiotów i rzadkości|18|Unikatowe do klasy/poziom"] = {
		before = 1.161937798,
		after = 0.8481658123,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|18|zabicia (grind + questy)"] = {
		before = 22.78309408,
		after = 58.35334106,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|1|Heroiczne do klasy/h (Elity)"] = {
		before = 1.047140357,
		after = 0.9740246356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Drop: poziom przedmiotów i rzadkości|1|Unikatowe do klasy/poziom"] = {
		before = 0.04994701876,
		after = 0.06135778186,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Drop: poziom przedmiotów i rzadkości|1|zabicia (grind + questy)"] = {
		before = 0.9793533091,
		after = 4.221381621,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Drop: poziom przedmiotów i rzadkości|2|Heroiczne do klasy/h (Elity)"] = {
		before = 0.7942252261,
		after = 0.7789228365,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|2|Unikatowe do klasy/poziom"] = {
		before = 0.07201092668,
		after = 0.08364255631,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Drop: poziom przedmiotów i rzadkości|2|zabicia (grind + questy)"] = {
		before = 1.411978955,
		after = 5.754561837,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Drop: poziom przedmiotów i rzadkości|5|Unikatowe do klasy/poziom"] = {
		before = 0.2231985964,
		after = 0.2373898263,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Drop: poziom przedmiotów i rzadkości|5|zabicia (grind + questy)"] = {
		before = 4.376443066,
		after = 16.33228939,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; start-R02: the arrival quest's 3 raid goblins (kills 1-20); start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; walka/scalenie 2026-12-16: main (quests Q-fabula/Q-poboczne, Drzewka 2.0) + walka-E pace; start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace; 2026-12-16 zasadzki: banditRoad = escort with an ambush (was kill 12 bandits)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|2 graczy HP"] = {
		before = 1.324751933,
		after = 1.291680987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|3 graczy HP"] = {
		before = 0.8747315094,
		after = 0.8579097939,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|4 graczy HP"] = {
		before = 0.7172019267,
		after = 0.7103416169,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|solo HP"] = {
		before = 2.920714246,
		after = 2.847757063,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13|2 graczy HP"] = {
		before = 1.350772164,
		after = 1.291680987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13|3 graczy HP"] = {
		before = 0.8971341228,
		after = 0.8579097939,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13|4 graczy HP"] = {
		before = 0.7428072801,
		after = 0.7103416169,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13|solo HP"] = {
		before = 2.978116979,
		after = 2.847757063,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|2 graczy HP"] = {
		before = 1.253610969,
		after = 1.216013771,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|3 graczy HP"] = {
		before = 0.8214145065,
		after = 0.8015725481,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|4 graczy HP"] = {
		before = 0.6776434079,
		after = 0.6678436403,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|solo HP"] = {
		before = 2.784651274,
		after = 2.70108186,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16|2 graczy HP"] = {
		before = 1.282593599,
		after = 1.219198071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16|3 graczy HP"] = {
		before = 0.8446240311,
		after = 0.8029014484,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16|4 graczy HP"] = {
		before = 0.7034825897,
		after = 0.6687443978,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16|solo HP"] = {
		before = 2.841626187,
		after = 2.70108186,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|2 graczy HP"] = {
		before = 1.243892588,
		after = 1.216008573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|3 graczy HP"] = {
		before = 0.8266900937,
		after = 0.8128318147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|4 graczy HP"] = {
		before = 0.6738562797,
		after = 0.6692624912,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|solo HP"] = {
		before = 2.784689047,
		after = 2.722220676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12|2 graczy HP"] = {
		before = 1.267998591,
		after = 1.216008573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12|3 graczy HP"] = {
		before = 0.847561319,
		after = 0.8128318147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12|4 graczy HP"] = {
		before = 0.6978456087,
		after = 0.6692624912,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12|solo HP"] = {
		before = 2.838693564,
		after = 2.722220676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|2 graczy HP"] = {
		before = 1.140523038,
		after = 1.107668795,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|3 graczy HP"] = {
		before = 0.7535008429,
		after = 0.7361105572,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|4 graczy HP"] = {
		before = 0.6196180915,
		after = 0.6111718794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|solo HP"] = {
		before = 2.566150112,
		after = 2.492170831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15|2 graczy HP"] = {
		before = 1.163587948,
		after = 1.107668795,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15|3 graczy HP"] = {
		before = 0.7732448174,
		after = 0.7361105572,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15|4 graczy HP"] = {
		before = 0.6419896071,
		after = 0.6111718794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15|solo HP"] = {
		before = 2.61808634,
		after = 2.492170831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|2 graczy HP"] = {
		before = 1.230050518,
		after = 1.203865005,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|3 graczy HP"] = {
		before = 0.8062829721,
		after = 0.7937205544,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|4 graczy HP"] = {
		before = 0.6653157714,
		after = 0.6613780982,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|solo HP"] = {
		before = 2.731231687,
		after = 2.67353646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16|2 graczy HP"] = {
		before = 1.258420212,
		after = 1.207016292,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16|3 graczy HP"] = {
		before = 0.8290152833,
		after = 0.7950356772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16|4 graczy HP"] = {
		before = 0.6906339091,
		after = 0.662269517,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16|solo HP"] = {
		before = 2.786965407,
		after = 2.67353646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|2 graczy HP"] = {
		before = 1.263125045,
		after = 1.288905553,
		why = "drzewka-2.0: przebudowa drzewka Wojownika (wariant A): Wojownik w drużynie z węzłami",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|3 graczy HP"] = {
		before = 0.830485532,
		after = 0.8524556087,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: przebudowa drzewka Wojownika (wariant A): Wojownik w drużynie z węzłami",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|4 graczy HP"] = {
		before = 0.6865670518,
		after = 0.7116250852,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|solo HP"] = {
		before = 2.795734839,
		after = 2.852837539,
		why = "drzewka-2.0: przebudowa drzewka Wojownika (wariant A): Wojownik w drużynie z węzłami",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|2 graczy HP"] = {
		before = 1.327155612,
		after = 1.297432688,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|3 graczy HP"] = {
		before = 0.8753602115,
		after = 0.8607821975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|4 graczy HP"] = {
		before = 0.7158109719,
		after = 0.7109087084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|solo HP"] = {
		before = 2.919752018,
		after = 2.854319363,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12|2 graczy HP"] = {
		before = 1.352851371,
		after = 1.297432688,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12|3 graczy HP"] = {
		before = 0.8975272746,
		after = 0.8607821975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12|4 graczy HP"] = {
		before = 0.7412443607,
		after = 0.7109087084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12|solo HP"] = {
		before = 2.976319187,
		after = 2.854319363,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|2 graczy HP"] = {
		before = 1.417271211,
		after = 1.400161834,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|3 graczy HP"] = {
		before = 0.9420791888,
		after = 0.9360441948,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|solo HP"] = {
		before = 3.097058585,
		after = 3.059648359,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9|2 graczy HP"] = {
		before = 1.445312274,
		after = 1.400161834,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9|3 graczy HP"] = {
		before = 0.9662117199,
		after = 0.9360441948,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9|4 graczy HP"] = {
		before = 0.7919223138,
		after = 0.7672053424,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9|solo HP"] = {
		before = 3.158371306,
		after = 3.059648359,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|2 graczy HP"] = {
		before = 1.255890734,
		after = 1.241204811,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|3 graczy HP"] = {
		before = 0.8291506551,
		after = 0.8241315415,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|solo HP"] = {
		before = 2.75234678,
		after = 2.720505552,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11|2 graczy HP"] = {
		before = 1.281420564,
		after = 1.241204811,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11|3 graczy HP"] = {
		before = 0.8509252022,
		after = 0.8241315415,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11|4 graczy HP"] = {
		before = 0.7026309628,
		after = 0.6804608568,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11|solo HP"] = {
		before = 2.808327592,
		after = 2.720505552,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 7|2 graczy HP"] = {
		before = 1.47404436,
		after = 1.448959054,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 7|3 graczy HP"] = {
		before = 0.9802454842,
		after = 0.9635141175,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 7|4 graczy HP"] = {
		before = 0.7999330931,
		after = 0.7862521964,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 7|solo HP"] = {
		before = 3.200237709,
		after = 3.14594919,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|2 graczy HP"] = {
		before = 1.423063145,
		after = 1.400649996,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|3 graczy HP"] = {
		before = 0.949233449,
		after = 0.9396238586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|solo HP"] = {
		before = 3.147549106,
		after = 3.097944748,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10|2 graczy HP"] = {
		before = 1.451769984,
		after = 1.400649996,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10|3 graczy HP"] = {
		before = 0.9738983179,
		after = 0.9396238586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10|4 graczy HP"] = {
		before = 0.7974024744,
		after = 0.7693496977,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10|solo HP"] = {
		before = 3.211082539,
		after = 3.097944748,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8 z węzłami|4 graczy HP"] = {
		before = 0.7569214611,
		after = 0.7673037188,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8|2 graczy HP"] = {
		before = 1.428255899,
		after = 1.397383647,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8|3 graczy HP"] = {
		before = 0.9637306656,
		after = 0.9428337133,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8|4 graczy HP"] = {
		before = 0.7843485875,
		after = 0.7673037188,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8|solo HP"] = {
		before = 3.115667996,
		after = 3.048559946,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II: przedmioty na zabicie|heroic|na zabicie (do klasy)"] = {
		before = 0.6375,
		after = 0.17,
		why = "owner 2026-12-09: Elite II Heroic ~20 % and Legendary ~2.5 % a kill, Unique takes the rest",
	},
	["Elita II: przedmioty na zabicie|legendary|na zabicie (do klasy)"] = {
		before = 0.06375,
		after = 0.02125,
		why = "owner 2026-12-09: Elite II Heroic ~20 % and Legendary ~2.5 % a kill, Unique takes the rest",
	},
	["Elita II: przedmioty na zabicie|unique|na zabicie (do klasy)"] = {
		before = 0.57375,
		after = 1.08375,
		why = "owner 2026-12-09: Elite II Heroic ~20 % and Legendary ~2.5 % a kill, Unique takes the rest",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Cleric 10|HP"] = {
		before = 0.5929437237,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Cleric 15|HP"] = {
		before = 0.5203173945,
		after = 0.4975112372,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Cleric 18|HP"] = {
		before = 0.4981735696,
		after = 0.4734114694,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Hunter 10|HP"] = {
		before = 0.7988537696,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Hunter 15|HP"] = {
		before = 0.6674274371,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Hunter 18|HP"] = {
		before = 0.6203396082,
		after = 0.6408013683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Mage 10|HP"] = {
		before = 0.8234014109,
		after = 0.882388992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Mage 15|HP"] = {
		before = 0.734336405,
		after = 0.7828399975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Mage 18|HP"] = {
		before = 0.704011172,
		after = 0.7495250458,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|para HP"] = {
		before = 1.511414558,
		after = 0.6347711142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5945026413,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|pojedyncza s"] = {
		before = 37.19449821,
		after = 38.32467626,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.8237306204,
		after = 0.6004293606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|para HP"] = {
		before = 1.55215897,
		after = 0.6347711142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.6102571709,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.8457326207,
		after = 0.6004293606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|para HP"] = {
		before = 1.463843556,
		after = 0.6347711142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5761084932,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.98372744,
		after = 38.32467626,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7980422589,
		after = 0.6004293606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|para HP"] = {
		before = 1.555819084,
		after = 0.6347711142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|pojedyncza HP"] = {
		before = 0.611672417,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|spotkanie HP"] = {
		before = 0.8477090837,
		after = 0.6004293606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|para HP"] = {
		before = 1.918748689,
		after = 0.8763363816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7654015066,
		after = 0.8080593746,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.44877901,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 1.053738302,
		after = 0.8251286264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|para HP"] = {
		before = 1.93717448,
		after = 0.8763363816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7725740901,
		after = 0.8080593746,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.69551301,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 1.063724188,
		after = 0.8251286264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|para HP"] = {
		before = 1.918637322,
		after = 0.8763363816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7651345603,
		after = 0.8080593746,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.69551301,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|spotkanie HP"] = {
		before = 1.053510251,
		after = 0.8251286264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|para HP"] = {
		before = 1.951061492,
		after = 0.8763363816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|pojedyncza HP"] = {
		before = 0.7779798687,
		after = 0.8080593746,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|spotkanie HP"] = {
		before = 1.071250274,
		after = 0.8251286264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|para HP"] = {
		before = 2.07460738,
		after = 0.959513532,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.8282808506,
		after = 0.884236436,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.139862483,
		after = 0.90305571,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|para HP"] = {
		before = 2.07460738,
		after = 0.959513532,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.8282808506,
		after = 0.884236436,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.139862483,
		after = 0.90305571,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|para HP"] = {
		before = 2.137871364,
		after = 0.9889708666,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|pojedyncza HP"] = {
		before = 0.8536836851,
		after = 0.9113068209,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|spotkanie HP"] = {
		before = 1.174730605,
		after = 0.9307228323,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior champion.slayer|para HP"] = {
		before = 1.822972158,
		after = 0.7820944779,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.9978737203,
		after = 0.7376543002,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.loner|para HP"] = {
		before = 1.822972158,
		after = 0.7820944779,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.9978737203,
		after = 0.7376543002,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.parry|para HP"] = {
		before = 1.822972158,
		after = 0.7820944779,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.9978737203,
		after = 0.7376543002,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior|para HP"] = {
		before = 1.822972158,
		after = 0.7820944779,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior|spotkanie HP"] = {
		before = 0.9978737203,
		after = 0.7376543002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|para HP"] = {
		before = 1.456995675,
		after = 0.6206546071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|pojedyncza s"] = {
		before = 36.25382682,
		after = 38.02779376,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7941894434,
		after = 0.5870517461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|para HP"] = {
		before = 1.522279175,
		after = 0.6206546071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5984927217,
		after = 0.5758507925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.829439335,
		after = 0.5870517461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|para HP"] = {
		before = 1.435844418,
		after = 0.6206546071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5650769278,
		after = 0.5758507925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.70902585,
		after = 38.02779376,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7827688002,
		after = 0.5870517461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|para HP"] = {
		before = 1.525867859,
		after = 0.6206546071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|pojedyncza HP"] = {
		before = 0.5998801116,
		after = 0.5758507925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|spotkanie HP"] = {
		before = 0.8313770484,
		after = 0.5870517461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|para HP"] = {
		before = 1.865930165,
		after = 0.8594631678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7444770161,
		after = 0.7923519844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.13884621,
		after = 24.56727459,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 1.024840303,
		after = 0.8091297802,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|para HP"] = {
		before = 1.892000325,
		after = 0.8594631678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.754834735,
		after = 0.7923519844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.25988586,
		after = 24.56727459,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 1.039126132,
		after = 0.8091297802,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|para HP"] = {
		before = 1.874827581,
		after = 0.8594631678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7479400923,
		after = 0.7923519844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.25988586,
		after = 24.56727459,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|spotkanie HP"] = {
		before = 1.029661964,
		after = 0.8091297802,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|para HP"] = {
		before = 1.914803177,
		after = 0.8594631678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|pojedyncza HP"] = {
		before = 0.7637107302,
		after = 0.7923519844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|spotkanie HP"] = {
		before = 1.051483842,
		after = 0.8091297802,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|para HP"] = {
		before = 2.041583507,
		after = 0.9457294158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.8153891726,
		after = 0.8713274506,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.121937756,
		after = 0.8899279419,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|para HP"] = {
		before = 2.041583507,
		after = 0.9457294158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.8153891726,
		after = 0.8713274506,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.121937756,
		after = 0.8899279419,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|para HP"] = {
		before = 2.103993232,
		after = 0.9748336622,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|pojedyncza HP"] = {
		before = 0.8404577947,
		after = 0.8980671848,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|spotkanie HP"] = {
		before = 1.156341654,
		after = 0.9172588041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior champion.slayer|para HP"] = {
		before = 1.780965426,
		after = 0.7642594867,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.9749377219,
		after = 0.720761237,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.loner|para HP"] = {
		before = 1.780965426,
		after = 0.7642594867,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.9749377219,
		after = 0.720761237,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.parry|para HP"] = {
		before = 1.780965426,
		after = 0.7642594867,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.9749377219,
		after = 0.720761237,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior|para HP"] = {
		before = 1.780965426,
		after = 0.7642594867,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior|spotkanie HP"] = {
		before = 0.9749377219,
		after = 0.720761237,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|para HP"] = {
		before = 1.347890149,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5305057842,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.64412882,
		after = 36.98364462,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7348518754,
		after = 0.5489468002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|para HP"] = {
		before = 1.432304591,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.563124275,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.780419354,
		after = 0.5489468002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|para HP"] = {
		before = 1.351057747,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5317297724,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.72854433,
		after = 36.98364462,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7365617661,
		after = 0.5489468002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|para HP"] = {
		before = 1.435677878,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|pojedyncza HP"] = {
		before = 0.564427743,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|spotkanie HP"] = {
		before = 0.7822402766,
		after = 0.5489468002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|para HP"] = {
		before = 1.755948554,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9649571918,
		after = 0.7611939059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.772948912,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7081267828,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.974332315,
		after = 0.7611939059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|para HP"] = {
		before = 1.755948554,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.9649571918,
		after = 0.7611939059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|para HP"] = {
		before = 1.802972617,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|pojedyncza HP"] = {
		before = 0.7198120656,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|spotkanie HP"] = {
		before = 0.9906022035,
		after = 0.7611939059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.925147834,
		after = 0.8908326493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.058657226,
		after = 0.838073385,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.925147834,
		after = 0.8908326493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.058657226,
		after = 0.838073385,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|para HP"] = {
		before = 1.984169536,
		after = 0.9183291534,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|pojedyncza HP"] = {
		before = 0.7935637165,
		after = 0.8457412865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|spotkanie HP"] = {
		before = 1.091215171,
		after = 0.8638882532,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior berserker.fury|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior champion.gladiator|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior champion.gladiator|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior champion.slayer|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.loner|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.parry|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior|spotkanie HP"] = {
		before = 0.910579894,
		after = 0.6734163258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|para HP"] = {
		before = 1.3308309,
		after = 0.5621024655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5243945555,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|pojedyncza s"] = {
		before = 35.06404216,
		after = 36.12948497,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7260036416,
		after = 0.531350334,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|para HP"] = {
		before = 1.366504971,
		after = 0.5621024655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5381735277,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.7452563885,
		after = 0.531350334,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|para HP"] = {
		before = 1.289179758,
		after = 0.5621024655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5083069628,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|pojedyncza s"] = {
		before = 33.92262289,
		after = 36.12948497,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7035251616,
		after = 0.531350334,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|para HP"] = {
		before = 1.369709611,
		after = 0.5621024655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|pojedyncza HP"] = {
		before = 0.5394113073,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|spotkanie HP"] = {
		before = 0.7469858832,
		after = 0.531350334,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|para HP"] = {
		before = 1.802325062,
		after = 0.8267573523,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7198020933,
		after = 0.7617735786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.98861386,
		after = 25.42958939,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9904328354,
		after = 0.778019522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|para HP"] = {
		before = 1.819588777,
		after = 0.8267573523,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7265177167,
		after = 0.7617735786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 25.24111433,
		after = 25.42958939,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.9997854817,
		after = 0.778019522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|para HP"] = {
		before = 1.801103726,
		after = 0.8267573523,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7190868222,
		after = 0.7617735786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|pojedyncza s"] = {
		before = 25.24111433,
		after = 25.42958939,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.989591048,
		after = 0.778019522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|para HP"] = {
		before = 1.832475009,
		after = 0.8267573523,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|pojedyncza HP"] = {
		before = 0.7315304898,
		after = 0.7617735786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|spotkanie HP"] = {
		before = 1.00676662,
		after = 0.778019522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.838781025,
		after = 0.8564667385,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7361523779,
		after = 0.7882600026,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.01180954,
		after = 0.8053116866,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.838781025,
		after = 0.8564667385,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7361523779,
		after = 0.7882600026,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.01180954,
		after = 0.8053116866,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|para HP"] = {
		before = 1.895007113,
		after = 0.8828418593,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|pojedyncza HP"] = {
		before = 0.758800425,
		after = 0.8124621368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|spotkanie HP"] = {
		before = 1.042852097,
		after = 0.8300570674,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior champion.slayer|para HP"] = {
		before = 1.666413456,
		after = 0.7164966888,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.9128684975,
		after = 0.6753893057,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.loner|para HP"] = {
		before = 1.666413456,
		after = 0.7164966888,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.9128684975,
		after = 0.6753893057,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.parry|para HP"] = {
		before = 1.666413456,
		after = 0.7164966888,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.9128684975,
		after = 0.6753893057,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior|para HP"] = {
		before = 1.666413456,
		after = 0.7164966888,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior|spotkanie HP"] = {
		before = 0.9128684975,
		after = 0.6753893057,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|para HP"] = {
		before = 1.305689721,
		after = 0.5491268041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5142274923,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|pojedyncza s"] = {
		before = 35.33412282,
		after = 36.4077722,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7120930495,
		after = 0.519198265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|para HP"] = {
		before = 1.340698311,
		after = 0.5491268041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5277438672,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.7309824781,
		after = 0.519198265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|para HP"] = {
		before = 1.26481556,
		after = 0.5491268041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.4984464942,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.18391177,
		after = 36.4077722,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.6900387606,
		after = 0.519198265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|para HP"] = {
		before = 1.34384317,
		after = 0.5491268041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|pojedyncza HP"] = {
		before = 0.5289580575,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|spotkanie HP"] = {
		before = 0.7326793355,
		after = 0.519198265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|para HP"] = {
		before = 1.719750273,
		after = 0.7878526586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6874539259,
		after = 0.7257441814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.02680602,
		after = 24.45202863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9455280127,
		after = 0.7412713007,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|para HP"] = {
		before = 1.736167798,
		after = 0.7878526586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6938398722,
		after = 0.7257441814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.26928152,
		after = 24.45202863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.9544218535,
		after = 0.7412713007,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|para HP"] = {
		before = 1.719514239,
		after = 0.7878526586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6871390092,
		after = 0.7257441814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.26928152,
		after = 24.45202863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.9452328166,
		after = 0.7412713007,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|para HP"] = {
		before = 1.748541234,
		after = 0.7878526586,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|pojedyncza HP"] = {
		before = 0.698652784,
		after = 0.7257441814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|spotkanie HP"] = {
		before = 0.9611248964,
		after = 0.7412713007,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.801356447,
		after = 0.8369381325,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7213838886,
		after = 0.7702430885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.9913770283,
		after = 0.7869168495,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.801356447,
		after = 0.8369381325,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7213838886,
		after = 0.7702430885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.9913770283,
		after = 0.7869168495,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|para HP"] = {
		before = 1.856405269,
		after = 0.862699807,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|pojedyncza HP"] = {
		before = 0.743565091,
		after = 0.7938803597,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|spotkanie HP"] = {
		before = 1.021775136,
		after = 0.8110852215,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior champion.slayer|para HP"] = {
		before = 1.631131219,
		after = 0.7013559113,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.893573092,
		after = 0.6611292651,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.loner|para HP"] = {
		before = 1.631131219,
		after = 0.7013559113,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.893573092,
		after = 0.6611292651,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.parry|para HP"] = {
		before = 1.631131219,
		after = 0.7013559113,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.893573092,
		after = 0.6611292651,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior|para HP"] = {
		before = 1.631131219,
		after = 0.7013559113,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior|spotkanie HP"] = {
		before = 0.893573092,
		after = 0.6611292651,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric fortune.plunder|para HP"] = {
		before = 1.202761161,
		after = 0.5108332838,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric fortune.plunder|pojedyncza s"] = {
		before = 33.65896936,
		after = 35.30596512,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.6561155937,
		after = 0.4831884068,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|para HP"] = {
		before = 1.256303209,
		after = 0.5108332838,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.4945605619,
		after = 0.4739734478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.6849962236,
		after = 0.4831884068,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|para HP"] = {
		before = 1.185414026,
		after = 0.5108332838,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.4672067024,
		after = 0.4739734478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|pojedyncza s"] = {
		before = 33.15316237,
		after = 35.30596512,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.6467585333,
		after = 0.4831884068,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|para HP"] = {
		before = 1.259246456,
		after = 0.5108332838,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|pojedyncza HP"] = {
		before = 0.4956962664,
		after = 0.4739734478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|spotkanie HP"] = {
		before = 0.6865838137,
		after = 0.4831884068,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|para HP"] = {
		before = 1.599414732,
		after = 0.7394101815,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.640036235,
		after = 0.6811682826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 22.8947995,
		after = 23.30230502,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.8798808594,
		after = 0.6957287573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|para HP"] = {
		before = 1.62331435,
		after = 0.7394101815,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6495594266,
		after = 0.6811682826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.00945739,
		after = 23.30230502,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.8929981574,
		after = 0.6957287573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|para HP"] = {
		before = 1.606971227,
		after = 0.7394101815,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6429748361,
		after = 0.6811682826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.00945739,
		after = 23.30230502,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.8839739338,
		after = 0.6957287573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|para HP"] = {
		before = 1.642810999,
		after = 0.7394101815,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|pojedyncza HP"] = {
		before = 0.6571420081,
		after = 0.6811682826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|spotkanie HP"] = {
		before = 0.9035592558,
		after = 0.6957287573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.6946424,
		after = 0.7873958372,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.6796687823,
		after = 0.7245971287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.9334121866,
		after = 0.7402968059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.6946424,
		after = 0.7873958372,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.6796687823,
		after = 0.7245971287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.9334121866,
		after = 0.7402968059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|para HP"] = {
		before = 1.746598628,
		after = 0.8117117293,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|pojedyncza HP"] = {
		before = 0.7006348659,
		after = 0.7469063617,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|spotkanie HP"] = {
		before = 0.9621258064,
		after = 0.7631077036,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior berserker.fury|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior champion.gladiator|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior champion.gladiator|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior champion.slayer|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior champion.slayer|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.loner|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.parry|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.parry|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior|para HP"] = {
		before = 1.517749779,
		after = 0.6530277608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior|spotkanie HP"] = {
		before = 0.8318365581,
		after = 0.6156560535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|para HP"] = {
		before = 1.347890149,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5305057842,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.64412882,
		after = 36.98364462,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5305057842,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric healer.dungeon|para HP"] = {
		before = 1.432304591,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.563124275,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.563124275,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|para HP"] = {
		before = 1.351057747,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5317297724,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.72854433,
		after = 36.98364462,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5317297724,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric|para HP"] = {
		before = 1.435677878,
		after = 0.5802820471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric|pojedyncza HP"] = {
		before = 0.564427743,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric|spotkanie HP"] = {
		before = 0.564427743,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|para HP"] = {
		before = 1.755948554,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.772948912,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7081267828,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.7081267828,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|para HP"] = {
		before = 1.755948554,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.04469889,
		after = 23.45603438,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7012934045,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter|para HP"] = {
		before = 1.802972617,
		after = 0.8086831083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter|pojedyncza HP"] = {
		before = 0.7198120656,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter|spotkanie HP"] = {
		before = 0.7198120656,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.925147834,
		after = 0.8908326493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.925147834,
		after = 0.8908326493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage|para HP"] = {
		before = 1.984169536,
		after = 0.9183291534,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage|pojedyncza HP"] = {
		before = 0.7935637165,
		after = 0.8457412865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Mage|spotkanie HP"] = {
		before = 0.7935637165,
		after = 0.8457412865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior berserker.fury|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior champion.gladiator|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior champion.slayer|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.loner|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.parry|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior|para HP"] = {
		before = 1.662775754,
		after = 0.7141214808,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|para HP"] = {
		before = 1.327425992,
		after = 0.5699976665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.522278901,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.78788665,
		after = 37.13291696,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.522278901,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric healer.dungeon|para HP"] = {
		before = 1.410414162,
		after = 0.5699976665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5543369583,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.5543369583,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|para HP"] = {
		before = 1.330545848,
		after = 0.5699976665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5234840911,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.87265245,
		after = 37.13291696,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5234840911,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric|para HP"] = {
		before = 1.413736231,
		after = 0.5699976665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric|pojedyncza HP"] = {
		before = 0.5556202626,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric|spotkanie HP"] = {
		before = 0.5556202626,
		after = 0.5288838356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|para HP"] = {
		before = 1.682952835,
		after = 0.7744234776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6727049631,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 22.22514386,
		after = 22.62296863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6727049631,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|para HP"] = {
		before = 1.698495023,
		after = 0.7744234776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6789575476,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 22.22514386,
		after = 22.62296863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6789575476,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|para HP"] = {
		before = 1.682952835,
		after = 0.7744234776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6727049631,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|pojedyncza s"] = {
		before = 22.22514386,
		after = 22.62296863,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6727049631,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter|para HP"] = {
		before = 1.727284174,
		after = 0.7744234776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter|pojedyncza HP"] = {
		before = 0.6901616055,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter|spotkanie HP"] = {
		before = 0.6901616055,
		after = 0.7133809659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.893629782,
		after = 0.8758425291,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7574337028,
		after = 0.8063606105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.7574337028,
		after = 0.8063606105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.893629782,
		after = 0.8758425291,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7574337028,
		after = 0.8063606105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.7574337028,
		after = 0.8063606105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage|para HP"] = {
		before = 1.95172089,
		after = 0.9028943585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage|pojedyncza HP"] = {
		before = 0.7808029809,
		after = 0.8311963627,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Mage|spotkanie HP"] = {
		before = 0.7808029809,
		after = 0.8311963627,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior berserker.fury|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior champion.gladiator|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior champion.slayer|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.loner|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.parry|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior|para HP"] = {
		before = 1.631744832,
		after = 0.7011082774,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|para HP"] = {
		before = 1.311463752,
		after = 0.5623248828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5160036618,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.59131826,
		after = 36.92309802,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5160036618,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric healer.dungeon|para HP"] = {
		before = 1.393436483,
		after = 0.5623248828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5476662556,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.5476662556,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|para HP"] = {
		before = 1.311463752,
		after = 0.5623248828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5160036618,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.59131826,
		after = 36.92309802,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5160036618,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric|para HP"] = {
		before = 1.396717903,
		after = 0.5623248828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric|pojedyncza HP"] = {
		before = 0.5489337293,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric|spotkanie HP"] = {
		before = 0.5489337293,
		after = 0.5218226551,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|para HP"] = {
		before = 1.65471857,
		after = 0.7617091441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6615651875,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6615651875,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|para HP"] = {
		before = 1.671433967,
		after = 0.7617091441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6682914558,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6682914558,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|para HP"] = {
		before = 1.65471857,
		after = 0.7617091441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6615651875,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6615651875,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter|para HP"] = {
		before = 1.699827622,
		after = 0.7617091441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter|pojedyncza HP"] = {
		before = 0.6793410798,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter|spotkanie HP"] = {
		before = 0.6793410798,
		after = 0.7016812043,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.859767898,
		after = 0.8604665146,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7441550339,
		after = 0.7921787643,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.7441550339,
		after = 0.7921787643,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.86834283,
		after = 0.8642941926,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7474947212,
		after = 0.7957345049,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.7474947212,
		after = 0.7957345049,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage|para HP"] = {
		before = 1.925689585,
		after = 0.8910043078,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage|pojedyncza HP"] = {
		before = 0.7705702318,
		after = 0.82025658,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Mage|spotkanie HP"] = {
		before = 0.7705702318,
		after = 0.82025658,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior berserker.fury|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior champion.gladiator|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior champion.slayer|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.loner|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.parry|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior|para HP"] = {
		before = 1.608908782,
		after = 0.6913173418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|para HP"] = {
		before = 1.319286492,
		after = 0.5977214618,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5208431593,
		after = 0.5538733872,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 32.91145909,
		after = 35.13396782,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5208431593,
		after = 0.5538733872,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric healer.dungeon|para HP"] = {
		before = 1.401452515,
		after = 0.5977214618,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|para HP"] = {
		before = 1.32236972,
		after = 0.5977214618,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5220349717,
		after = 0.5538733872,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 32.99165271,
		after = 35.13396782,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5220349717,
		after = 0.5538733872,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric|para HP"] = {
		before = 1.404735953,
		after = 0.5977214618,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|para HP"] = {
		before = 1.64639965,
		after = 0.7356065792,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6599506537,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6599506537,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.662344782,
		after = 0.7356065792,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6663831331,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6663831331,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|para HP"] = {
		before = 1.64639965,
		after = 0.7356065792,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6599506537,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6599506537,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter|para HP"] = {
		before = 1.690268463,
		after = 0.7356065792,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.586547472,
		after = 0.6913208427,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.586547472,
		after = 0.6913208427,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Mage|para HP"] = {
		before = 1.635358152,
		after = 0.7128001026,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior berserker.fury|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior champion.gladiator|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior champion.slayer|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior guardian.loner|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior guardian.parry|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Warrior|para HP"] = {
		before = 1.7885749,
		after = 0.7725999758,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|para HP"] = {
		before = 1.287039813,
		after = 0.5827657551,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5079775862,
		after = 0.5401283356,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|pojedyncza s"] = {
		before = 32.85898377,
		after = 35.07398792,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5079775862,
		after = 0.5401283356,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric healer.dungeon|para HP"] = {
		before = 1.367040018,
		after = 0.5827657551,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|para HP"] = {
		before = 1.287039813,
		after = 0.5827657551,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5079775862,
		after = 0.5401283356,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|pojedyncza s"] = {
		before = 32.85898377,
		after = 35.07398792,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5079775862,
		after = 0.5401283356,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric|para HP"] = {
		before = 1.370242477,
		after = 0.5827657551,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|para HP"] = {
		before = 1.555760279,
		after = 0.6965014959,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6243895433,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 20.89047446,
		after = 21.26545724,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6243895433,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|para HP"] = {
		before = 1.571480242,
		after = 0.6965014959,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6307391622,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 20.89047446,
		after = 21.26545724,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6307391622,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|para HP"] = {
		before = 1.555760279,
		after = 0.6965014959,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6243895433,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|pojedyncza s"] = {
		before = 20.89047446,
		after = 21.26545724,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6243895433,
		after = 0.6410389204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter|para HP"] = {
		before = 1.597950866,
		after = 0.6965014959,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.530891887,
		after = 0.6676579268,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.537889414,
		after = 0.6705853159,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Mage|para HP"] = {
		before = 1.585260728,
		after = 0.6914468209,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior berserker.fury|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior champion.gladiator|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior champion.slayer|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior guardian.loner|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior guardian.parry|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Warrior|para HP"] = {
		before = 1.74304826,
		after = 0.7531997799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric fortune.plunder|para HP"] = {
		before = 1.502477243,
		after = 0.6238396357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5915792517,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5915792517,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric healer.dungeon|para HP"] = {
		before = 1.502477243,
		after = 0.6238396357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5915792517,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.5915792517,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|para HP"] = {
		before = 1.417143609,
		after = 0.6238396357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5585957643,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.60791075,
		after = 37.9287243,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5585957643,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric|para HP"] = {
		before = 1.506007353,
		after = 0.6238396357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric|pojedyncza HP"] = {
		before = 0.5929437237,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric|spotkanie HP"] = {
		before = 0.5929437237,
		after = 0.5782394809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|para HP"] = {
		before = 1.971464539,
		after = 0.9064927794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7860485096,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 26.93093997,
		after = 27.40344671,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7860485096,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter scout.partyHunter|para HP"] = {
		before = 2.000114889,
		after = 0.9064927794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7971952275,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.7971952275,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter trapper.poacher|para HP"] = {
		before = 1.980911156,
		after = 0.9064927794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7894892698,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7894892698,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter|para HP"] = {
		before = 2.004377831,
		after = 0.9064927794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter|pojedyncza HP"] = {
		before = 0.7988537696,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter|spotkanie HP"] = {
		before = 0.7988537696,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.999638855,
		after = 0.9297262084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.999638855,
		after = 0.9297262084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage|para HP"] = {
		before = 2.060531975,
		after = 0.9582408716,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage|pojedyncza HP"] = {
		before = 0.8234014109,
		after = 0.882388992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Mage|spotkanie HP"] = {
		before = 0.8234014109,
		after = 0.882388992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior berserker.fury|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior champion.gladiator|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior champion.slayer|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior guardian.loner|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior guardian.parry|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior|para HP"] = {
		before = 1.785820578,
		after = 0.7673905715,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|para HP"] = {
		before = 1.398557408,
		after = 0.5896338083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5505536574,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|pojedyncza s"] = {
		before = 36.92003788,
		after = 38.04187628,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5505536574,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric healer.dungeon|para HP"] = {
		before = 1.436119764,
		after = 0.5896338083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5650619726,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.5650619726,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|para HP"] = {
		before = 1.354701604,
		after = 0.5896338083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5336145228,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.71820146,
		after = 38.04187628,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5336145228,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric|para HP"] = {
		before = 1.439494031,
		after = 0.5896338083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric|pojedyncza HP"] = {
		before = 0.5663652699,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric|spotkanie HP"] = {
		before = 0.5663652699,
		after = 0.5471351603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|para HP"] = {
		before = 1.833359888,
		after = 0.8400165109,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7318747095,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 25.4425317,
		after = 25.89151755,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7318747095,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|para HP"] = {
		before = 1.850937198,
		after = 0.8400165109,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7387123221,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 25.69961883,
		after = 25.89151755,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.7387123221,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|para HP"] = {
		before = 1.832133213,
		after = 0.8400165109,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7311563556,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|pojedyncza s"] = {
		before = 25.69961883,
		after = 25.89151755,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7311563556,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter|para HP"] = {
		before = 1.864057509,
		after = 0.8400165109,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter|pojedyncza HP"] = {
		before = 0.7438161522,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter|spotkanie HP"] = {
		before = 0.7438161522,
		after = 0.7745685498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.930692523,
		after = 0.8971740403,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7719309707,
		after = 0.8265780376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.7719309707,
		after = 0.8265780376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.930692523,
		after = 0.8971740403,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7719309707,
		after = 0.8265780376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.7719309707,
		after = 0.8265780376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage|para HP"] = {
		before = 1.989733155,
		after = 0.9248066686,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage|pojedyncza HP"] = {
		before = 0.7956827604,
		after = 0.8519596521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Mage|spotkanie HP"] = {
		before = 0.7956827604,
		after = 0.8519596521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior champion.slayer|para HP"] = {
		before = 1.695333265,
		after = 0.7281136657,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior guardian.loner|para HP"] = {
		before = 1.695333265,
		after = 0.7281136657,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior guardian.parry|para HP"] = {
		before = 1.695333265,
		after = 0.7281136657,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior|para HP"] = {
		before = 1.695333265,
		after = 0.7281136657,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Cleric|para HP"] = {
		before = 1.615954449,
		after = 0.6726084194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Cleric|pojedyncza HP"] = {
		before = 0.6358575149,
		after = 0.6240172028,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Cleric|spotkanie HP"] = {
		before = 0.6358575149,
		after = 0.6240172028,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Hunter|para HP"] = {
		before = 2.040554225,
		after = 0.9237232993,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Hunter|pojedyncza HP"] = {
		before = 0.8131377133,
		after = 0.852216575,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Hunter|spotkanie HP"] = {
		before = 0.8131377133,
		after = 0.852216575,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Mage|para HP"] = {
		before = 2.196685467,
		after = 1.020944565,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Mage|pojedyncza HP"] = {
		before = 0.876551411,
		after = 0.9413122351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Mage|spotkanie HP"] = {
		before = 0.876551411,
		after = 0.9413122351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Warrior|para HP"] = {
		before = 1.927168195,
		after = 0.8264507665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric fortune.plunder|para HP"] = {
		before = 1.575229906,
		after = 0.6531090002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.6196998936,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.6196998936,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric healer.dungeon|para HP"] = {
		before = 1.575229906,
		after = 0.6531090002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.6196998936,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.6196998936,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|para HP"] = {
		before = 1.485611049,
		after = 0.6531090002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.585060065,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|pojedyncza s"] = {
		before = 37.3960434,
		after = 39.83340191,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.585060065,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric|para HP"] = {
		before = 1.578937289,
		after = 0.6531090002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric|pojedyncza HP"] = {
		before = 0.6211328858,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric|spotkanie HP"] = {
		before = 0.6211328858,
		after = 0.605727222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|para HP"] = {
		before = 2.098503692,
		after = 0.9628236003,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.8354744194,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 28.75472767,
		after = 29.259233,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.8354744194,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter scout.partyHunter|para HP"] = {
		before = 2.12909427,
		after = 0.9628236003,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.8473760031,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.8473760031,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter trapper.poacher|para HP"] = {
		before = 2.108650512,
		after = 0.9628236003,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.8391837611,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.8391837611,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter|para HP"] = {
		before = 2.133645902,
		after = 0.9628236003,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter|pojedyncza HP"] = {
		before = 0.8491468633,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter|spotkanie HP"] = {
		before = 0.8491468633,
		after = 0.8882319052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage arcanist.arcanistBoss|para HP"] = {
		before = 2.094884858,
		after = 0.9722231825,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.8360003665,
		after = 0.8959517201,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.8360003665,
		after = 0.8959517201,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage destroyer.destroyerExp|para HP"] = {
		before = 2.094884858,
		after = 0.9722231825,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.8360003665,
		after = 0.8959517201,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.8360003665,
		after = 0.8959517201,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage|para HP"] = {
		before = 2.158682289,
		after = 1.002044975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage|pojedyncza HP"] = {
		before = 0.8616186243,
		after = 0.9233507112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Mage|spotkanie HP"] = {
		before = 0.8616186243,
		after = 0.9233507112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior berserker.fury|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior champion.gladiator|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior champion.slayer|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior guardian.loner|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior guardian.parry|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior|para HP"] = {
		before = 1.901560514,
		after = 0.8154451088,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Cleric|para HP"] = {
		before = 1.809191872,
		after = 0.7621500009,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Cleric|pojedyncza HP"] = {
		before = 0.7118701947,
		after = 0.7065722114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Cleric|spotkanie HP"] = {
		before = 0.7118701947,
		after = 0.7065722114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Hunter|para HP"] = {
		before = 2.339667458,
		after = 1.061091732,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Hunter|pojedyncza HP"] = {
		before = 0.9299002763,
		after = 0.9792693761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Hunter|spotkanie HP"] = {
		before = 0.9299002763,
		after = 0.9792693761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Mage|para HP"] = {
		before = 2.422180956,
		after = 1.127016735,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Mage|pojedyncza HP"] = {
		before = 0.9645785501,
		after = 1.039260998,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Mage|spotkanie HP"] = {
		before = 0.9645785501,
		after = 1.039260998,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Warrior|para HP"] = {
		before = 2.194228676,
		after = 0.9396760905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Cleric|para HP"] = {
		before = 1.751387586,
		after = 0.7334781171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Cleric|pojedyncza HP"] = {
		before = 0.6890209204,
		after = 0.6802156239,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Cleric|spotkanie HP"] = {
		before = 0.6890209204,
		after = 0.6802156239,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Hunter|para HP"] = {
		before = 2.304418495,
		after = 1.042469022,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Hunter|pojedyncza HP"] = {
		before = 0.9160513928,
		after = 0.9622182627,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Hunter|spotkanie HP"] = {
		before = 0.9160513928,
		after = 0.9622182627,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Mage|para HP"] = {
		before = 2.362678786,
		after = 1.096966798,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Mage|pojedyncza HP"] = {
		before = 0.9413430356,
		after = 1.011583978,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Mage|spotkanie HP"] = {
		before = 0.9413430356,
		after = 1.011583978,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Warrior|para HP"] = {
		before = 2.119764675,
		after = 0.9077464833,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|EXP/h"] = {
		before = 11041.32162,
		after = 37518.77343,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|monety/h"] = {
		before = 2799.208299,
		after = 2906.383858,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|najlepsze/h"] = {
		before = 4.665347164,
		after = 4.518105815,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|przedmioty/h"] = {
		before = 15.55115721,
		after = 15.06035272,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|s / zabicie"] = {
		before = 46.2988053,
		after = 13.6251789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|złoto/h (z dropem)"] = {
		before = 4921.514364,
		after = 4986.042941,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|EXP/h"] = {
		before = 12589.45426,
		after = 45908.25989,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|monety/h"] = {
		before = 2234.18484,
		after = 2489.391558,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|najlepsze/h"] = {
		before = 3.191692628,
		after = 3.317033426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|przedmioty/h"] = {
		before = 10.63897543,
		after = 11.05677809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|s / zabicie"] = {
		before = 40.60541383,
		after = 11.13525107,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 3903.857299,
		after = 4254.409348,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|EXP/h"] = {
		before = 9385.123379,
		after = 31890.95742,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|monety/h"] = {
		before = 6438.179087,
		after = 6684.682872,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.732277731,
		after = 3.614484652,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|przedmioty/h"] = {
		before = 12.44092577,
		after = 12.04828217,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|s / zabicie"] = {
		before = 46.2988053,
		after = 13.6251789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 8374.734202,
		after = 8591.753733,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|EXP/h"] = {
		before = 6841.076776,
		after = 23282.93901,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|monety/h"] = {
		before = 2167.946866,
		after = 2254.509939,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|najlepsze/h"] = {
		before = 9.450024798,
		after = 9.166238311,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|przedmioty/h"] = {
		before = 20.47505373,
		after = 19.86018301,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|s / zabicie"] = {
		before = 59.78006291,
		after = 17.56479283,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|EXP/h"] = {
		before = 15289.20276,
		after = 53463.65762,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|monety/h"] = {
		before = 3669.408663,
		after = 3742.456033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|s / zabicie"] = {
		before = 48.22761968,
		after = 13.79183335,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|złoto/h (z dropem)"] = {
		before = 6282.282919,
		after = 6370.473662,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|EXP/h"] = {
		before = 17428.1866,
		after = 65381.27914,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|monety/h"] = {
		before = 2927.935348,
		after = 3203.682678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|najlepsze/h"] = {
		before = 3.063208334,
		after = 3.275085233,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|przedmioty/h"] = {
		before = 10.21069445,
		after = 10.91695078,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|s / zabicie"] = {
		before = 42.30858168,
		after = 11.27787443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 4923.965945,
		after = 5367.174466,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|EXP/h"] = {
		before = 12995.82235,
		after = 45444.10897,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|monety/h"] = {
		before = 8439.639926,
		after = 8607.648876,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|s / zabicie"] = {
		before = 48.22761968,
		after = 13.79183335,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 10759.10262,
		after = 10950.46612,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|EXP/h"] = {
		before = 9469.011855,
		after = 33153.04749,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|monety/h"] = {
		before = 2840.703556,
		after = 2900.891655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|s / zabicie"] = {
		before = 62.29683667,
		after = 17.79291889,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 6682.306198,
		after = 6762.172243,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|EXP/h"] = {
		before = 16279.9722,
		after = 60364.68719,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|monety/h"] = {
		before = 3772.188681,
		after = 4171.543424,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|najlepsze/h"] = {
		before = 4.126454857,
		after = 4.360650237,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|przedmioty/h"] = {
		before = 13.75484952,
		after = 14.53550079,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|s / zabicie"] = {
		before = 52.34517461,
		after = 14.11716067,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|złoto/h (z dropem)"] = {
		before = 6691.668977,
		after = 7286.630247,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|EXP/h"] = {
		before = 18482.57144,
		after = 73559.60584,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|monety/h"] = {
		before = 2997.782928,
		after = 3558.371177,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|najlepsze/h"] = {
		before = 2.8108462,
		after = 3.188298267,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|przedmioty/h"] = {
		before = 9.369487334,
		after = 10.62766089,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|s / zabicie"] = {
		before = 46.1071118,
		after = 11.58486343,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 5239.382907,
		after = 6127.581326,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|EXP/h"] = {
		before = 13837.97637,
		after = 51309.98411,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|monety/h"] = {
		before = 8676.033966,
		after = 9594.549874,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.301163885,
		after = 3.48852019,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|przedmioty/h"] = {
		before = 11.00387962,
		after = 11.62840063,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|s / zabicie"] = {
		before = 52.34517461,
		after = 14.11716067,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 11280.52551,
		after = 12385.74464,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|EXP/h"] = {
		before = 10101.9381,
		after = 37456.02368,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|monety/h"] = {
		before = 2925.866218,
		after = 3235.530501,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|najlepsze/h"] = {
		before = 8.37093019,
		after = 8.845768064,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|przedmioty/h"] = {
		before = 18.13701541,
		after = 19.16583081,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|s / zabicie"] = {
		before = 67.48629652,
		after = 18.20114158,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 7212.118576,
		after = 7804.929603,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|EXP/h"] = {
		before = 2958.895807,
		after = 10830.72518,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|monety/h"] = {
		before = 845.398802,
		after = 1031.497636,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|najlepsze/h"] = {
		before = 4.081851232,
		after = 4.258237656,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|przedmioty/h"] = {
		before = 13.60617077,
		after = 14.19412552,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|s / zabicie"] = {
		before = 52.91716618,
		after = 14.45668489,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|złoto/h (z dropem)"] = {
		before = 1474.602347,
		after = 1697.749967,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|EXP/h"] = {
		before = 3367.686092,
		after = 13190.6306,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|monety/h"] = {
		before = 673.5372184,
		after = 879.3753733,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|najlepsze/h"] = {
		before = 2.787470973,
		after = 3.11163873,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|przedmioty/h"] = {
		before = 9.29156991,
		after = 10.3721291,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|s / zabicie"] = {
		before = 46.49375769,
		after = 11.87027261,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 1212.204407,
		after = 1491.421974,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|EXP/h"] = {
		before = 2515.061436,
		after = 9206.116406,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|monety/h"] = {
		before = 1948.203923,
		after = 2372.444564,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.265480986,
		after = 3.406590125,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|przedmioty/h"] = {
		before = 10.88493662,
		after = 11.35530042,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|s / zabicie"] = {
		before = 52.91716618,
		after = 14.45668489,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 2567.4906,
		after = 3033.940617,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|EXP/h"] = {
		before = 1838.818407,
		after = 6750.63073,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|monety/h"] = {
		before = 656.7208597,
		after = 803.6465154,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|najlepsze/h"] = {
		before = 8.293004865,
		after = 8.676853995,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|przedmioty/h"] = {
		before = 17.96817721,
		after = 18.79985032,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|s / zabicie"] = {
		before = 68.12043236,
		after = 18.55546688,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 1536.23474,
		after = 1736.850072,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|EXP/h"] = {
		before = 6680.344683,
		after = 23174.37207,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|monety/h"] = {
		before = 1801.441263,
		after = 1822.703422,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|najlepsze/h"] = {
		before = 4.341783267,
		after = 4.292616642,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|przedmioty/h"] = {
		before = 14.47261089,
		after = 14.30872214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|s / zabicie"] = {
		before = 49.74914377,
		after = 14.34090326,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|złoto/h (z dropem)"] = {
		before = 3123.202113,
		after = 3147.53309,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|EXP/h"] = {
		before = 7611.138052,
		after = 28319.90701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|monety/h"] = {
		before = 1436.709205,
		after = 1559.185892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|najlepsze/h"] = {
		before = 2.968042526,
		after = 3.147438138,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|przedmioty/h"] = {
		before = 9.893475085,
		after = 10.49146046,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|s / zabicie"] = {
		before = 43.66514256,
		after = 11.73525845,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 2498.230585,
		after = 2706.90944,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|EXP/h"] = {
		before = 5678.29298,
		after = 19698.21626,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|monety/h"] = {
		before = 4143.314904,
		after = 4192.21787,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.473426614,
		after = 3.434093313,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|przedmioty/h"] = {
		before = 11.57808871,
		after = 11.44697771,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|s / zabicie"] = {
		before = 49.74914377,
		after = 14.34090326,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 5374.0331,
		after = 5432.446813,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|EXP/h"] = {
		before = 4143.427773,
		after = 14406.22773,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|monety/h"] = {
		before = 1396.661047,
		after = 1416.342614,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|najlepsze/h"] = {
		before = 8.803890249,
		after = 8.723886022,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|przedmioty/h"] = {
		before = 19.07509554,
		after = 18.90175305,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|s / zabicie"] = {
		before = 64.16743745,
		after = 18.45543105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 3299.560067,
		after = 3322.972362,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|1 na 1 HP"] = {
		before = 0.1154489299,
		after = 0.08379705761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|1 na 1 s"] = {
		before = 9.531738779,
		after = 6.692053623,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|grupa 4 HP"] = {
		before = 0.6561186749,
		after = 0.4568097383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|grupa średnio HP"] = {
		before = 0.3335415902,
		after = 0.2350259318,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|1 na 1 HP"] = {
		before = 0.1154489299,
		after = 0.08379705761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|1 na 1 s"] = {
		before = 9.531738779,
		after = 6.692053623,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|grupa 4 HP"] = {
		before = 0.6561186749,
		after = 0.4568097383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|grupa średnio HP"] = {
		before = 0.3335415902,
		after = 0.2350259318,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|1 na 1 HP"] = {
		before = 0.109925583,
		after = 0.08379705761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|1 na 1 s"] = {
		before = 8.970307359,
		after = 6.692053623,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|grupa 4 HP"] = {
		before = 0.6206387749,
		after = 0.4568097383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|grupa średnio HP"] = {
		before = 0.3160941175,
		after = 0.2350259318,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|1 na 1 HP"] = {
		before = 0.1089105408,
		after = 0.08038922516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|1 na 1 s"] = {
		before = 9.659519931,
		after = 7.091461513,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|grupa 4 HP"] = {
		before = 0.6208361273,
		after = 0.4424245676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|grupa średnio HP"] = {
		before = 0.3153506811,
		after = 0.2270094042,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|1 na 1 HP"] = {
		before = 0.1130186941,
		after = 0.08038922516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|1 na 1 s"] = {
		before = 10.10754961,
		after = 7.091461513,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|grupa 4 HP"] = {
		before = 0.6472923432,
		after = 0.4424245676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|grupa średnio HP"] = {
		before = 0.328352877,
		after = 0.2270094042,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|1 na 1 HP"] = {
		before = 0.1075795366,
		after = 0.08038922516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|1 na 1 s"] = {
		before = 9.514362404,
		after = 7.091461513,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|grupa 4 HP"] = {
		before = 0.6122645549,
		after = 0.4424245676,
		why = "walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|grupa średnio HP"] = {
		before = 0.3111380883,
		after = 0.2270094042,
		why = "walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|1 na 1 HP"] = {
		before = 0.1071043974,
		after = 0.07973038508,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|1 na 1 s"] = {
		before = 9.710096601,
		after = 7.253590154,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|grupa 4 HP"] = {
		before = 0.6111914863,
		after = 0.4403501027,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|grupa średnio HP"] = {
		before = 0.3103630505,
		after = 0.2257186794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|1 na 1 HP"] = {
		before = 0.112753224,
		after = 0.07973038508,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|1 na 1 s"] = {
		before = 10.33945471,
		after = 7.253590154,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|grupa 4 HP"] = {
		before = 0.6475987991,
		after = 0.4403501027,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|grupa średnio HP"] = {
		before = 0.3282524128,
		after = 0.2257186794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|1 na 1 HP"] = {
		before = 0.1071043974,
		after = 0.07973038508,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|1 na 1 s"] = {
		before = 9.710096601,
		after = 7.253590154,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|grupa 4 HP"] = {
		before = 0.6111914863,
		after = 0.4403501027,
		why = "walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|grupa średnio HP"] = {
		before = 0.3103630505,
		after = 0.2257186794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|1 na 1 HP"] = {
		before = 0.1045470218,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|1 na 1 s"] = {
		before = 9.634059826,
		after = 7.194208277,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|grupa 4 HP"] = {
		before = 0.5963674812,
		after = 0.4281093119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|grupa średnio HP"] = {
		before = 0.3028724797,
		after = 0.2194844194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|1 na 1 HP"] = {
		before = 0.1076071394,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|1 na 1 s"] = {
		before = 9.981233153,
		after = 7.194208277,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|grupa 4 HP"] = {
		before = 0.6161039914,
		after = 0.4281093119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|grupa średnio HP"] = {
		before = 0.3125687592,
		after = 0.2194844194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|1 na 1 HP"] = {
		before = 0.1045470218,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|1 na 1 s"] = {
		before = 9.634059826,
		after = 7.194208277,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|grupa 4 HP"] = {
		before = 0.5963674812,
		after = 0.4281093119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|grupa średnio HP"] = {
		before = 0.3028724797,
		after = 0.2194844194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1633497203,
		after = 0.1319592668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|1 na 1 s"] = {
		before = 6.75115709,
		after = 4.811297782,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|Elita HP"] = {
		before = 0.7860485096,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|Elita s"] = {
		before = 26.93093997,
		after = 27.40344671,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.883005589,
		after = 0.6793374315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4552721386,
		after = 0.3554077033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1652507813,
		after = 0.1319592668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|1 na 1 s"] = {
		before = 6.854265317,
		after = 4.811297782,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|Elita HP"] = {
		before = 0.7971952275,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8950190055,
		after = 0.6793374315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4612029655,
		after = 0.3554077033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|1 na 1 HP"] = {
		before = 0.1636423229,
		after = 0.1319592668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|1 na 1 s"] = {
		before = 6.854265317,
		after = 4.811297782,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|Elita HP"] = {
		before = 0.7894892698,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|grupa 4 HP"] = {
		before = 0.8863981077,
		after = 0.6793374315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|grupa średnio HP"] = {
		before = 0.4567485257,
		after = 0.3554077033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1532190948,
		after = 0.1246907241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|1 na 1 s"] = {
		before = 6.325130461,
		after = 4.505722691,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|Elita HP"] = {
		before = 0.6500390382,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|Elita s"] = {
		before = 23.28508733,
		after = 23.69953961,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.8212922412,
		after = 0.63524492,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4245087019,
		after = 0.3334030351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1553778879,
		after = 0.1246907241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|1 na 1 s"] = {
		before = 6.356806916,
		after = 4.505722691,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|Elita HP"] = {
		before = 0.6597155952,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|Elita s"] = {
		before = 23.40169979,
		after = 23.69953961,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8333367434,
		after = 0.63524492,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4306604011,
		after = 0.3334030351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|1 na 1 HP"] = {
		before = 0.1537944713,
		after = 0.1246907241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|1 na 1 s"] = {
		before = 6.356806916,
		after = 4.505722691,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|Elita HP"] = {
		before = 0.6530277336,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|Elita s"] = {
		before = 23.40169979,
		after = 23.69953961,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|grupa 4 HP"] = {
		before = 0.8249292639,
		after = 0.63524492,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|grupa średnio HP"] = {
		before = 0.4263041179,
		after = 0.3334030351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.149283764,
		after = 0.1214161831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|1 na 1 s"] = {
		before = 6.154241243,
		after = 4.384291083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|Elita HP"] = {
		before = 0.6041688988,
		after = 0.6408013683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|Elita s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.7972756915,
		after = 0.6158228849,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4125424344,
		after = 0.3236509131,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1508132892,
		after = 0.1214161831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|1 na 1 s"] = {
		before = 6.154241243,
		after = 4.384291083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|Elita HP"] = {
		before = 0.610330382,
		after = 0.6408013683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|Elita s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8053631961,
		after = 0.6158228849,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4167381488,
		after = 0.3236509131,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|1 na 1 HP"] = {
		before = 0.149283764,
		after = 0.1214161831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|1 na 1 s"] = {
		before = 6.154241243,
		after = 4.384291083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|Elita HP"] = {
		before = 0.6041688988,
		after = 0.6408013683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|Elita s"] = {
		before = 21.99182591,
		after = 22.38657787,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|grupa 4 HP"] = {
		before = 0.7972756915,
		after = 0.6158228849,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|grupa średnio HP"] = {
		before = 0.4125424344,
		after = 0.3236509131,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1429593505,
		after = 0.1166061081,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|1 na 1 s"] = {
		before = 5.853840953,
		after = 4.181400722,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.7582546169,
		after = 0.5867758147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.3931566114,
		after = 0.3091369115,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1443060762,
		after = 0.1166061081,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|1 na 1 s"] = {
		before = 5.853840953,
		after = 4.181400722,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|grupa 4 HP"] = {
		before = 0.7653285534,
		after = 0.5867758147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|grupa średnio HP"] = {
		before = 0.3968337856,
		after = 0.3091369115,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|1 na 1 HP"] = {
		before = 0.1454970381,
		after = 0.1182469497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|1 na 1 s"] = {
		before = 5.995233454,
		after = 4.269901236,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|grupa 4 HP"] = {
		before = 0.7742993437,
		after = 0.5971437339,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|grupa średnio HP"] = {
		before = 0.4010766496,
		after = 0.3142555124,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1690940953,
		after = 0.1391875791,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|1 na 1 s"] = {
		before = 6.35207622,
		after = 4.448832409,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9060711283,
		after = 0.7070374938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4683617733,
		after = 0.3714006969,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1690940953,
		after = 0.1391875791,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|1 na 1 s"] = {
		before = 6.35207622,
		after = 4.448832409,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|Elita HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9060711283,
		after = 0.7070374938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4683617733,
		after = 0.3714006969,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1695037154,
		after = 0.1391850968,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|1 na 1 s"] = {
		before = 6.212218507,
		after = 4.347901096,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.7123589357,
		after = 0.7594545865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9053970568,
		after = 0.704286432,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4684490216,
		after = 0.3703955666,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1695037154,
		after = 0.1391850968,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|1 na 1 s"] = {
		before = 6.212218507,
		after = 4.347901096,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|Elita HP"] = {
		before = 0.7123589357,
		after = 0.7594545865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9053970568,
		after = 0.704286432,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4684490216,
		after = 0.3703955666,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.168964624,
		after = 0.1387600119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|1 na 1 s"] = {
		before = 6.152191752,
		after = 4.305546715,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.6798470847,
		after = 0.7238394591,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9012972299,
		after = 0.7009792857,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4665143289,
		after = 0.3688431039,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1695785228,
		after = 0.1392149806,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|1 na 1 s"] = {
		before = 6.182165889,
		after = 4.326523801,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|Elita HP"] = {
		before = 0.6828734569,
		after = 0.7270622432,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9051693454,
		after = 0.7038462412,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4684267964,
		after = 0.3702594387,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1657155899,
		after = 0.1362494979,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|1 na 1 s"] = {
		before = 5.986776139,
		after = 4.188279603,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.8806599739,
		after = 0.6851165877,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4563400425,
		after = 0.3610121528,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|1 na 1 HP"] = {
		before = 0.1657155899,
		after = 0.1362494979,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|1 na 1 s"] = {
		before = 5.986776139,
		after = 4.188279603,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|grupa 4 HP"] = {
		before = 0.8806599739,
		after = 0.6851165877,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|grupa średnio HP"] = {
		before = 0.4563400425,
		after = 0.3610121528,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1663134897,
		after = 0.1366921833,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|1 na 1 s"] = {
		before = 6.015944354,
		after = 4.20868535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.8844311225,
		after = 0.6879061301,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4582026481,
		after = 0.3623902453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|1 na 1 HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|1 na 1 s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|grupa 4 HP"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|grupa średnio HP"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.gladiator|1 na 1 HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.gladiator|1 na 1 s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.gladiator|grupa 4 HP"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.gladiator|grupa średnio HP"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.slayer|1 na 1 HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.slayer|1 na 1 s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.slayer|grupa 4 HP"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 champion.slayer|grupa średnio HP"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.loner|1 na 1 HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.loner|1 na 1 s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.loner|grupa 4 HP"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.loner|grupa średnio HP"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.parry|1 na 1 HP"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.parry|1 na 1 s"] = {
		before = 7.711097472,
		after = 5.400656282,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.parry|grupa 4 HP"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.parry|grupa średnio HP"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|1 na 1 HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|1 na 1 s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|grupa 4 HP"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|grupa średnio HP"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.gladiator|1 na 1 HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.gladiator|1 na 1 s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.gladiator|grupa 4 HP"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.gladiator|grupa średnio HP"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.slayer|1 na 1 HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.slayer|1 na 1 s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.slayer|grupa 4 HP"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 champion.slayer|grupa średnio HP"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|1 na 1 HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|1 na 1 s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|grupa 4 HP"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|grupa średnio HP"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.parry|1 na 1 HP"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.parry|1 na 1 s"] = {
		before = 7.729107181,
		after = 5.409563997,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.parry|grupa 4 HP"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.parry|grupa średnio HP"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|1 na 1 HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|1 na 1 s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|grupa 4 HP"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|grupa średnio HP"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.gladiator|1 na 1 HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.gladiator|1 na 1 s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.gladiator|grupa 4 HP"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.gladiator|grupa średnio HP"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.slayer|1 na 1 HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.slayer|1 na 1 s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.slayer|grupa 4 HP"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 champion.slayer|grupa średnio HP"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|1 na 1 HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|1 na 1 s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|grupa 4 HP"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|grupa średnio HP"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.parry|1 na 1 HP"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.parry|1 na 1 s"] = {
		before = 7.772849413,
		after = 5.439746941,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.parry|grupa 4 HP"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.parry|grupa średnio HP"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.butcher|1 na 1 HP"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.butcher|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.butcher|grupa 4 HP"] = {
		before = 0.7266842501,
		after = 0.5300127873,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.butcher|grupa średnio HP"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|1 na 1 HP"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|grupa 4 HP"] = {
		before = 0.7266842501,
		after = 0.5300127873,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|grupa średnio HP"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.gladiator|1 na 1 HP"] = {
		before = 0.122699019,
		after = 0.09398480366,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.gladiator|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.gladiator|grupa 4 HP"] = {
		before = 0.6766069342,
		after = 0.4935484546,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.gladiator|grupa średnio HP"] = {
		before = 0.3468907401,
		after = 0.2567081487,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.slayer|1 na 1 HP"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.slayer|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.slayer|grupa 4 HP"] = {
		before = 0.7266842501,
		after = 0.5300127873,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 champion.slayer|grupa średnio HP"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.commander|1 na 1 HP"] = {
		before = 0.122699019,
		after = 0.09398480366,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.commander|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.commander|grupa 4 HP"] = {
		before = 0.6766069342,
		after = 0.4935484546,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.commander|grupa średnio HP"] = {
		before = 0.3468907401,
		after = 0.2567081487,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|1 na 1 HP"] = {
		before = 0.122699019,
		after = 0.09398480366,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|grupa 4 HP"] = {
		before = 0.6766069342,
		after = 0.4935484546,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|grupa średnio HP"] = {
		before = 0.3468907401,
		after = 0.2567081487,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.parry|1 na 1 HP"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.parry|1 na 1 s"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.parry|grupa 4 HP"] = {
		before = 0.7266842501,
		after = 0.5300127873,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.parry|grupa średnio HP"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka-2.0: wiersz nowego drzewka Wojownika (fixture 1-20 tej gałęzi)",
	},
	["Grimrok (poziom 20)|1|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|1|tank HP/min"] = {
		before = 3.468658223,
		after = 3.277160842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|1|zwykły cios Mag"] = {
		before = 0.08868176327,
		after = 0.09388106784,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|2|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|2|tank HP/min"] = {
		before = 3.468658223,
		after = 3.277160842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|2|zwykły cios Mag"] = {
		before = 0.08868176327,
		after = 0.09388106784,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|3|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|3|tank HP/min"] = {
		before = 3.468658223,
		after = 3.277160842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|3|zwykły cios Mag"] = {
		before = 0.08868176327,
		after = 0.09388106784,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|4|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|4|tank HP/min"] = {
		before = 3.468658223,
		after = 3.277160842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|4|zwykły cios Mag"] = {
		before = 0.08868176327,
		after = 0.09388106784,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|5|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|5|tank HP/min"] = {
		before = 3.468658223,
		after = 3.277160842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|5|zwykły cios Mag"] = {
		before = 0.08868176327,
		after = 0.09388106784,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok bez wsparcia (S91)|3|limit s"] = {
		before = 480,
		after = 384,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage)",
	},
	["Grimrok bez wsparcia (S91)|3|mikstury (najwięcej)"] = {
		before = 7.078807274,
		after = 25.317720034,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok bez wsparcia (S91)|3|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4365733655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Grimrok bez wsparcia (S91)|3|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.0518564137,
		after = 0.6619680728,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|3|walka s"] = {
		before = 209.0035485,
		after = 231.248039225,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok bez wsparcia (S91)|4|limit s"] = {
		before = 480,
		after = 384,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage)",
	},
	["Grimrok bez wsparcia (S91)|4|mikstury (najwięcej)"] = {
		before = 5.759342685,
		after = 23.391135079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok bez wsparcia (S91)|4|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4365733655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Grimrok bez wsparcia (S91)|4|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.04922122212,
		after = 0.66204148,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|4|walka s"] = {
		before = 179.3597051,
		after = 213.626688635,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok bez wsparcia (S91)|5|limit s"] = {
		before = 480,
		after = 384,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage)",
	},
	["Grimrok bez wsparcia (S91)|5|mikstury (najwięcej)"] = {
		before = 4.401317629,
		after = 19.906486694,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok bez wsparcia (S91)|5|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4365733655,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Grimrok bez wsparcia (S91)|5|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.04764179566,
		after = 0.6621039812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|5|walka s"] = {
		before = 141.7199113,
		after = 181.784522986,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); drzewka-2.0: Wojownik w drużynie na nowym drzewku; Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|fazy tarczy s"] = {
		before = 129.9929034,
		after = 45.48357027,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty); lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty)",
	},
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|tank obrażenia/s"] = {
		before = 102.0629113,
		after = 90.8939321,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|walka min"] = {
		before = 22.12014929,
		after = 28.69310076,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1|fazy tarczy s"] = {
		before = 129.9929034,
		after = 45.48357027,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty); lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty)",
	},
	["Grimrok w modelu S83 / S87 (S91)|1|tank obrażenia/s"] = {
		before = 102.0629113,
		after = 90.8939321,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1|walka min"] = {
		before = 22.12014929,
		after = 28.69310076,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|cios do uniknięcia Mag"] = {
		before = 0.7636364211,
		after = 0.9700890016,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|fazy tarczy s"] = {
		before = 57.28999622,
		after = 40.09070986,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|tank obrażenia/s"] = {
		before = 56.11480082,
		after = 58.10690872,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|wspólny cios Mag"] = {
		before = 0.9778271246,
		after = 0.4,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|2|cios do uniknięcia Mag"] = {
		before = 0.7865455138,
		after = 0.9991916717,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|2|fazy tarczy s"] = {
		before = 57.44577066,
		after = 40.19971854,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grimrok w modelu S83 / S87 (S91)|2|tank obrażenia/s"] = {
		before = 56.11480082,
		after = 58.16993604,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|2|wspólny cios Mag"] = {
		before = 1.007161938,
		after = 0.4,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|cios do uniknięcia Mag"] = {
		before = 0.7636364211,
		after = 0.8084075013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|fazy tarczy s"] = {
		before = 36.48890007,
		after = 25.69939183,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|tank obrażenia/s"] = {
		before = 50.35410154,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|walka min"] = {
		before = 6.106334606,
		after = 6.935205121,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|wspólny cios Mag"] = {
		before = 0.6518847497,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|cios do uniknięcia Mag"] = {
		before = 0.7865455138,
		after = 0.8326597264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|fazy tarczy s"] = {
		before = 36.78861945,
		after = 25.7441421,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|tank obrażenia/s"] = {
		before = 50.35410154,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|walka min"] = {
		before = 6.156153709,
		after = 6.9476564,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|wspólny cios Mag"] = {
		before = 0.6714412922,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|cios do uniknięcia Mag"] = {
		before = 0.7636364211,
		after = 0.8084075013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|fazy tarczy s"] = {
		before = 29.85572481,
		after = 21.24815129,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień, Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień, Leczenie +12 %",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|tank obrażenia/s"] = {
		before = 47.4737519,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|walka min"] = {
		before = 4.969330195,
		after = 6.149137415,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|wspólny cios Mag"] = {
		before = 0.4889135623,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|cios do uniknięcia Mag"] = {
		before = 0.7865455138,
		after = 0.8326597264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|fazy tarczy s"] = {
		before = 30.40750737,
		after = 21.27873297,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|tank obrażenia/s"] = {
		before = 47.4737519,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|walka min"] = {
		before = 5.062194397,
		after = 6.15821452,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|wspólny cios Mag"] = {
		before = 0.5035809692,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|cios do uniknięcia Mag"] = {
		before = 0.7636364211,
		after = 0.8084075013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|fazy tarczy s"] = {
		before = 24.27942186,
		after = 17.22477834,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|walka min"] = {
		before = 4.057716802,
		after = 5.369304492,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; Łowca A P6a: the Hunter's Drzewka 2.0 tree; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; Łowca A P6a: the Hunter's Drzewka 2.0 tree",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|wspólny cios Mag"] = {
		before = 0.3911308498,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|5|cios do uniknięcia Mag"] = {
		before = 0.7865455138,
		after = 0.8326597264,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|5|fazy tarczy s"] = {
		before = 24.64307962,
		after = 17.24486964,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grimrok w modelu S83 / S87 (S91)|5|walka min"] = {
		before = 4.11942388,
		after = 5.375756446,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok)",
	},
	["Grimrok w modelu S83 / S87 (S91)|5|wspólny cios Mag"] = {
		before = 0.4028647753,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|1"] = {
		before = 0.1156774216,
		after = 0.08379705761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|2"] = {
		before = 0.2818081021,
		after = 0.1996651812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|3"] = {
		before = 0.4655189726,
		after = 0.3258631976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|4"] = {
		before = 0.6575864194,
		after = 0.4568097383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|czas średnio s"] = {
		before = 21.49866959,
		after = 15.05712065,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|średnio"] = {
		before = 0.3342633632,
		after = 0.2350259318,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|1"] = {
		before = 0.1132445224,
		after = 0.08038922516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|2"] = {
		before = 0.2770582882,
		after = 0.1925349336,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|3"] = {
		before = 0.4586591007,
		after = 0.3150738855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|4"] = {
		before = 0.6487466615,
		after = 0.4424245676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|czas średnio s"] = {
		before = 22.79740082,
		after = 15.95578841,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|średnio"] = {
		before = 0.3290676176,
		after = 0.2270094042,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|1"] = {
		before = 0.1129793501,
		after = 0.07973038508,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|2"] = {
		before = 0.2768394877,
		after = 0.1913219147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|3"] = {
		before = 0.4586578114,
		after = 0.3134018962,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|4"] = {
		before = 0.6490562069,
		after = 0.4403501027,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|czas średnio s"] = {
		before = 23.32045871,
		after = 16.32057785,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|średnio"] = {
		before = 0.3289685352,
		after = 0.2257186794,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|1"] = {
		before = 0.06581311618,
		after = 0.05182485102,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|2"] = {
		before = 0.1533227511,
		after = 0.1168597237,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|3"] = {
		before = 0.2470770932,
		after = 0.1847504631,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|4"] = {
		before = 0.3435481388,
		after = 0.2536644456,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|czas średnio s"] = {
		before = 11.20676772,
		after = 7.796012327,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 1|średnio"] = {
		before = 0.1790422543,
		after = 0.134842655,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|1"] = {
		before = 0.1102713103,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|2"] = {
		before = 0.2701633129,
		after = 0.1860610328,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|3"] = {
		before = 0.4475481413,
		after = 0.3047282783,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|4"] = {
		before = 0.6332868073,
		after = 0.4281093119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|czas średnio s"] = {
		before = 23.13784339,
		after = 16.18696862,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|średnio"] = {
		before = 0.3210104434,
		after = 0.2194844194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|1"] = {
		before = 0.09405283318,
		after = 0.07315097854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|2"] = {
		before = 0.2235971722,
		after = 0.1690142936,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|3"] = {
		before = 0.3645324391,
		after = 0.2711324141,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|4"] = {
		before = 0.5106955573,
		after = 0.3759062491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|czas średnio s"] = {
		before = 14.87444815,
		after = 10.33382713,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|średnio"] = {
		before = 0.263032445,
		after = 0.1968186225,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|1"] = {
		before = 0.1151638887,
		after = 0.08643611636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|2"] = {
		before = 0.2785143281,
		after = 0.2040625106,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|3"] = {
		before = 0.4583334814,
		after = 0.3313911489,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|4"] = {
		before = 0.6459193405,
		after = 0.463108598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|czas średnio s"] = {
		before = 19.31556143,
		after = 13.49443333,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|średnio"] = {
		before = 0.3295747365,
		after = 0.239463665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|1"] = {
		before = 0.1655336439,
		after = 0.1319592668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|2"] = {
		before = 0.3928452751,
		after = 0.3050064178,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|3"] = {
		before = 0.6402030939,
		after = 0.4896695327,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|4"] = {
		before = 0.8968065054,
		after = 0.6793374315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|czas średnio s"] = {
		before = 15.45661574,
		after = 10.82542001,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|średnio"] = {
		before = 0.462085425,
		after = 0.3554077033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|1"] = {
		before = 0.1568627864,
		after = 0.1246907241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|2"] = {
		before = 0.3706396461,
		after = 0.2866793769,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|3"] = {
		before = 0.6025372597,
		after = 0.458821067,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|4"] = {
		before = 0.8427211044,
		after = 0.63524492,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|czas średnio s"] = {
		before = 14.48485139,
		after = 10.13787605,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|średnio"] = {
		before = 0.4352932103,
		after = 0.3334030351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|1"] = {
		before = 0.1528293132,
		after = 0.1214161831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|2"] = {
		before = 0.3604356752,
		after = 0.2785246547,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|3"] = {
		before = 0.5853329043,
		after = 0.4451809161,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|4"] = {
		before = 0.8181055748,
		after = 0.6158228849,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|czas średnio s"] = {
		before = 14.09559639,
		after = 9.864654938,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|średnio"] = {
		before = 0.4230285588,
		after = 0.3236509131,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|1"] = {
		before = 0.07589579592,
		after = 0.06219531672,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|2"] = {
		before = 0.1753354306,
		after = 0.1389831368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|3"] = {
		before = 0.2812660639,
		after = 0.218590245,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|4"] = {
		before = 0.3899544403,
		after = 0.299104045,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|czas średnio s"] = {
		before = 10.35322212,
		after = 7.202241476,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|średnio"] = {
		before = 0.20417905,
		after = 0.1598667041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|1"] = {
		before = 0.1488287634,
		after = 0.1182469497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|2"] = {
		before = 0.3503674377,
		after = 0.2706593592,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|3"] = {
		before = 0.5684014452,
		after = 0.4320482386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|4"] = {
		before = 0.7939183473,
		after = 0.5971437339,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|czas średnio s"] = {
		before = 13.73275589,
		after = 9.607277781,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|średnio"] = {
		before = 0.4109469737,
		after = 0.3142555124,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|1"] = {
		before = 0.1140278277,
		after = 0.09262694233,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|2"] = {
		before = 0.2683857663,
		after = 0.211652378,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|3"] = {
		before = 0.4352535315,
		after = 0.3374509103,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|4"] = {
		before = 0.6077725069,
		after = 0.4660049408,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|czas średnio s"] = {
		before = 13.3862005,
		after = 9.299886665,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|średnio"] = {
		before = 0.3147033371,
		after = 0.2455472648,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|1"] = {
		before = 0.1643162204,
		after = 0.1318737025,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|2"] = {
		before = 0.3915134322,
		after = 0.3061600885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|3"] = {
		before = 0.6394177015,
		after = 0.4927655992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|4"] = {
		before = 0.8969346095,
		after = 0.6847563473,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|czas średnio s"] = {
		before = 16.34273197,
		after = 11.41752508,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|średnio"] = {
		before = 0.4611435126,
		after = 0.3573149892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|1"] = {
		before = 0.1743053677,
		after = 0.1434540072,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|2"] = {
		before = 0.4112009152,
		after = 0.3292653745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|3"] = {
		before = 0.6679412763,
		after = 0.526515328,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|4"] = {
		before = 0.9337388343,
		after = 0.7285671816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|czas średnio s"] = {
		before = 14.29217149,
		after = 10.00987292,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|średnio"] = {
		before = 0.4826980291,
		after = 0.3827297238,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|1"] = {
		before = 0.1747568076,
		after = 0.1434760683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|2"] = {
		before = 0.4115844317,
		after = 0.3286673136,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|3"] = {
		before = 0.6679516086,
		after = 0.5249557347,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|4"] = {
		before = 0.9332070995,
		after = 0.7258612612,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|czas średnio s"] = {
		before = 13.97749164,
		after = 9.782777465,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|średnio"] = {
		before = 0.4828713389,
		after = 0.3817611374,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|1"] = {
		before = 0.174849052,
		after = 0.1435193543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|2"] = {
		before = 0.411652608,
		after = 0.3286262805,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|3"] = {
		before = 0.6679279423,
		after = 0.5247596246,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|4"] = {
		before = 0.9330541619,
		after = 0.7254714091,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|czas średnio s"] = {
		before = 13.90987325,
		after = 9.734678551,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|średnio"] = {
		before = 0.4828906079,
		after = 0.381654308,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|1"] = {
		before = 0.07775308357,
		after = 0.06532751328,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|2"] = {
		before = 0.1784620475,
		after = 0.1449329302,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|3"] = {
		before = 0.2852236673,
		after = 0.2269609124,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|4"] = {
		before = 0.394489999,
		after = 0.309652078,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|czas średnio s"] = {
		before = 9.656043276,
		after = 6.717247497,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|średnio"] = {
		before = 0.207343956,
		after = 0.1662661729,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|1"] = {
		before = 0.1712785634,
		after = 0.1407517522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|2"] = {
		before = 0.4024689619,
		after = 0.3215401308,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|3"] = {
		before = 0.6523158388,
		after = 0.5127396379,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|4"] = {
		before = 0.9106062456,
		after = 0.708210789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|czas średnio s"] = {
		before = 13.5358748,
		after = 9.469542039,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|średnio"] = {
		before = 0.4717941541,
		after = 0.3731040927,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|1"] = {
		before = 0.1150500337,
		after = 0.09564131847,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|2"] = {
		before = 0.2690592759,
		after = 0.2169224834,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|3"] = {
		before = 0.4347923342,
		after = 0.3443566228,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|4"] = {
		before = 0.6057439892,
		after = 0.4741834219,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|czas średnio s"] = {
		before = 12.36443493,
		after = 8.590028481,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|średnio"] = {
		before = 0.3147924748,
		after = 0.2509858096,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|1"] = {
		before = 0.1614996389,
		after = 0.1336795013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|2"] = {
		before = 0.3811745759,
		after = 0.3068716302,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|3"] = {
		before = 0.6192990424,
		after = 0.4907223987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|4"] = {
		before = 0.865844842,
		after = 0.6790447518,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|czas średnio s"] = {
		before = 14.30321299,
		after = 9.992655649,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|średnio"] = {
		before = 0.4475037513,
		after = 0.3567026519,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|1"] = {
		before = 0.1400915722,
		after = 0.1072371541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|2"] = {
		before = 0.3356006535,
		after = 0.2505511448,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|3"] = {
		before = 0.5496239444,
		after = 0.404643076,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|4"] = {
		before = 0.772295541,
		after = 0.5635151783,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|czas średnio s"] = {
		before = 17.34996931,
		after = 12.15147663,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|średnio"] = {
		before = 0.395957985,
		after = 0.2930245354,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|1"] = {
		before = 0.1366279949,
		after = 0.1045309646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|2"] = {
		before = 0.3274283883,
		after = 0.2443052123,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|3"] = {
		before = 0.5363367048,
		after = 0.394615737,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|4"] = {
		before = 0.7537054767,
		after = 0.549600894,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|czas średnio s"] = {
		before = 17.39049116,
		after = 12.17151899,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|średnio"] = {
		before = 0.3863569127,
		after = 0.2857449214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|1"] = {
		before = 0.1356210347,
		after = 0.1037212731,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|2"] = {
		before = 0.325165151,
		after = 0.2425375526,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|3"] = {
		before = 0.5327570569,
		after = 0.3918703916,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|4"] = {
		before = 0.7487859505,
		after = 0.5458746033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|czas średnio s"] = {
		before = 17.48891118,
		after = 12.23943062,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|średnio"] = {
		before = 0.3837430125,
		after = 0.2837264361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|1"] = {
		before = 0.06510784217,
		after = 0.05164476493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|2"] = {
		before = 0.1508621725,
		after = 0.1157465983,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|3"] = {
		before = 0.242370456,
		after = 0.1823266171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|4"] = {
		before = 0.3363382758,
		after = 0.2497282882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|czas średnio s"] = {
		before = 10.54795648,
		after = 7.337708853,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|średnio"] = {
		before = 0.1758343598,
		after = 0.1332583065,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|1"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|2"] = {
		before = 0.3159223014,
		after = 0.2358445779,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|3"] = {
		before = 0.5172581716,
		after = 0.3807093792,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|4"] = {
		before = 0.7266842501,
		after = 0.5300127873,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|czas średnio s"] = {
		before = 17.12540974,
		after = 11.98073932,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|średnio"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|1"] = {
		before = 0.1002371996,
		after = 0.07774497949,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|2"] = {
		before = 0.2367292051,
		after = 0.1783133197,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|3"] = {
		before = 0.3845824984,
		after = 0.2848658756,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|4"] = {
		before = 0.5375929964,
		after = 0.3938863513,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|czas średnio s"] = {
		before = 13.78844191,
		after = 9.57933859,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 2|średnio"] = {
		before = 0.2778744955,
		after = 0.2071169114,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|1"] = {
		before = 0.137596053,
		after = 0.1054234019,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|2"] = {
		before = 0.3287263812,
		after = 0.2454590661,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|3"] = {
		before = 0.5375694578,
		after = 0.3956386735,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|4"] = {
		before = 0.7546520817,
		after = 0.5502734256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|czas średnio s"] = {
		before = 16.65650959,
		after = 11.63673957,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|średnio"] = {
		before = 0.3874869069,
		after = 0.2867154226,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kara złota za różnicę poziomów (gracz 20)|10|EXP"] = {
		before = 35.39125,
		after = 35.10375,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|10|złoto"] = {
		before = 18.75,
		after = 5.625,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kara złota za różnicę poziomów (gracz 20)|14|EXP"] = {
		before = 177.8795,
		after = 176.4345,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|14|złoto"] = {
		before = 38.85,
		after = 12.025,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kara złota za różnicę poziomów (gracz 20)|15|EXP"] = {
		before = 227.735,
		after = 225.885,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|15|złoto"] = {
		before = 45,
		after = 14,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kara złota za różnicę poziomów (gracz 20)|18|EXP"] = {
		before = 283.13,
		after = 280.83,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|18|złoto"] = {
		before = 54,
		after = 16,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kara złota za różnicę poziomów (gracz 20)|20|EXP"] = {
		before = 322.522,
		after = 319.902,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|20|złoto"] = {
		before = 60,
		after = 18,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|Cleric base|DPS 1 cel 60 s"] = {
		before = 238.7859663,
		after = 232.1037683,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric base|EHP"] = {
		before = 50.9456543,
		after = 54.24118443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric base|T-SK3"] = {
		before = 1.786194765,
		after = 1.77673419,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric base|T-SK4 / T-SK5"] = {
		before = 0.1959292936,
		after = 0.1974617723,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric base|grupa 3 × 8 s"] = {
		before = 457.2308528,
		after = 442.3941428,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|DPS 1 cel 60 s"] = {
		before = 261.494966,
		after = 249.1073904,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|EHP"] = {
		before = 44.6696398,
		after = 46.54695136,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|R1"] = {
		before = 1.978824082,
		after = 2.006220146,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK2"] = {
		before = 2.122411965,
		after = 2.160249756,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK3"] = {
		before = 1.848547451,
		after = 1.831551229,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK4 / T-SK5"] = {
		before = 0.1807086882,
		after = 0.1978926959,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|grupa 3 × 8 s"] = {
		before = 518.4614067,
		after = 491.2822353,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|DPS 1 cel 60 s"] = {
		before = 216.7541929,
		after = 209.4562748,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|EHP"] = {
		before = 50.9456543,
		after = 54.24118443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|T-SK4 / T-SK5"] = {
		before = 0.2207721255,
		after = 0.2238328894,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|grupa 3 × 8 s"] = {
		before = 228.8128388,
		after = 221.0446089,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|DPS 1 cel 60 s"] = {
		before = 246.3007311,
		after = 237.9521602,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|EHP"] = {
		before = 44.6696398,
		after = 46.54695136,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|T-SK2"] = {
		before = 2.022284743,
		after = 2.012163112,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|T-SK4 / T-SK5"] = {
		before = 0.2137995265,
		after = 0.2167355108,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|grupa 3 × 8 s"] = {
		before = 398.5182634,
		after = 384.2328989,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|DPS 1 cel 60 s"] = {
		before = 220.1115566,
		after = 225.9352428,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|EHP"] = {
		before = 57.93178606,
		after = 62.31032778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK2"] = {
		before = 2.247573312,
		after = 2.232764068,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK3"] = {
		before = 1.477366705,
		after = 1.469298737,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK4 / T-SK5"] = {
		before = 0.1947880533,
		after = 0.196066016,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|grupa 3 × 8 s"] = {
		before = 349.6893434,
		after = 355.5502336,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|DPS 1 cel 60 s"] = {
		before = 230.638631,
		after = 237.4412042,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|EHP"] = {
		before = 51.1188327,
		after = 53.85400697,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK2"] = {
		before = 2.247573312,
		after = 2.232764068,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK3"] = {
		before = 1.477366705,
		after = 1.469298737,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK4 / T-SK5"] = {
		before = 0.1951382066,
		after = 0.1964258594,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|grupa 3 × 8 s"] = {
		before = 366.4136163,
		after = 373.6569585,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Hunter base|DPS 1 cel 60 s"] = {
		before = 392.4530606,
		after = 378.5395644,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|EHP"] = {
		before = 33.58508333,
		after = 33.05937449,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|T-SK2"] = {
		before = 2.639189549,
		after = 2.654817979,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|grupa 3 × 8 s"] = {
		before = 647.4222695,
		after = 628.4837096,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|DPS 1 cel 60 s"] = {
		before = 382.0791377,
		after = 374.532151181,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|EHP"] = {
		before = 33.58508333,
		after = 33.05937449,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|R1"] = {
		before = 2.111703641,
		after = 2.024591133,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|EHP"] = {
		before = 33.58508333,
		after = 33.05937449,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|grupa 3 × 8 s"] = {
		before = 576.5210493,
		after = 572.934888551,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|DPS 1 cel 60 s"] = {
		before = 338.1539406,
		after = 356.297161011,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|EHP"] = {
		before = 40.50291446,
		after = 40.87585824,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|R1"] = {
		before = 2.121599411,
		after = 1.94781805,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|grupa 3 × 8 s"] = {
		before = 544.5049169,
		after = 596.822063783,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|DPS 1 cel 60 s"] = {
		before = 332.8748324,
		after = 339.656351588,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|EHP"] = {
		before = 40.50291446,
		after = 40.87585824,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|R1"] = {
		before = 2.151118617,
		after = 1.965127603,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|T-SK2"] = {
		before = 2.410609743,
		after = 2.505040717,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|T-SK3"] = {
		before = 1.49893512,
		after = 1.219497328,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|grupa 3 × 8 s"] = {
		before = 559.147445,
		after = 528.013013814,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|EHP"] = {
		before = 35.47937527,
		after = 35.08314545,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|R1"] = {
		before = 2.17450522,
		after = 2.2206751,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|T-SK2"] = {
		before = 2.513267131,
		after = 2.860538538,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|grupa 3 × 8 s"] = {
		before = 524.8951895,
		after = 672.489612581,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|maks. HP"] = {
		before = 1183,
		after = 1172,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|DPS 1 cel 60 s"] = {
		before = 360.0500059,
		after = 363.784372606,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|EHP"] = {
		before = 35.47937527,
		after = 35.08314545,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|R1"] = {
		before = 2.18104637,
		after = 2.105043464,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|T-SK3"] = {
		before = 1.277566028,
		after = 1.473767322,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|grupa 3 × 8 s"] = {
		before = 549.6307495,
		after = 696.104311665,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|maks. HP"] = {
		before = 1183,
		after = 1172,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Mage arcanist.arcanistBoss|EHP"] = {
		before = 23.25761818,
		after = 22.03210459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage arcanist.arcanistFire|EHP"] = {
		before = 23.25761818,
		after = 22.03210459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage arcanist.arcanistIce|EHP"] = {
		before = 23.25761818,
		after = 22.03210459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage arcanist.arcanistLightning|EHP"] = {
		before = 23.25761818,
		after = 22.03210459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage arcanist.arcanistOverload|EHP"] = {
		before = 23.25761818,
		after = 22.03210459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage base.loadout|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage base|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage destroyer.destroyerBoss|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage destroyer.destroyerExp|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage destroyer.destroyerFire|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage destroyer.destroyerIce|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Mage destroyer.destroyerLightning|EHP"] = {
		before = 30.15626252,
		after = 29.07050112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|T-SK6 Grimrok (Uzdrowiciel lochowy na Obrońcy)|R1"] = {
		before = 1.789726389,
		after = 1.671479711,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka/scalenie 2026-12-15: the combat lanes (walka-E pace) merged on main's dungeon audit (lochy-R01 Grimrok); 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; walka/scalenie 2026-12-16: main (Hunter and Cleric Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; drzewka-2.0: Wojownik w drużynie na nowym drzewku",
	},
	["Kotwica L20 (S91)|Warrior base.loadout|DPS 1 cel 60 s"] = {
		before = 269.1185243,
		after = 258.4312813,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base.loadout|R1"] = {
		before = 1.808239274,
		after = 1.845100581,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base.loadout|T-SK2"] = {
		before = 2.570854162,
		after = 2.653848421,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base.loadout|grupa 3 × 8 s"] = {
		before = 449.4772989,
		after = 437.5788073,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base|DPS 1 cel 60 s"] = {
		before = 352.4825503,
		after = 336.0881641,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base|R1"] = {
		before = 2.019858257,
		after = 2.043991022,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base|T-SK2"] = {
		before = 2.44814502,
		after = 2.529403184,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base|T-SK3"] = {
		before = 1.214493363,
		after = 1,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|Warrior base|grupa 3 × 8 s"] = {
		before = 518.8585934,
		after = 415.9032321,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Kotwica L20 (S91)|konwencja Cleric 20: 1 na 1 s / HP, grupa|R1"] = {
		before = 10.28348595,
		after = 7.194208277,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Cleric 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1102713103,
		after = 0.07755881079,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Cleric 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.3210104434,
		after = 0.2194844194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Hunter 20: 1 na 1 s / HP, grupa|R1"] = {
		before = 6.103447061,
		after = 4.269901236,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Hunter 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1488287634,
		after = 0.1182469497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Hunter 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.4109469737,
		after = 0.3142555124,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Mage 20: 1 na 1 s / HP, grupa|R1"] = {
		before = 6.015944354,
		after = 4.20868535,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Mage 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1712785634,
		after = 0.1407517522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Mage 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.4717941541,
		after = 0.3731040927,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Warrior 20: 1 na 1 s / HP, grupa|R1"] = {
		before = 7.611293217,
		after = 5.324773033,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Warrior 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1319283114,
		after = 0.1010184536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Kotwica L20 (S91)|konwencja Warrior 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.3726723643,
		after = 0.2757381724,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=0 HP"] = {
		before = 0.1103299874,
		after = 0.08542246963,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=0 s"] = {
		before = 6.59722678,
		after = 4.620529618,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=4 HP"] = {
		before = 0.1920032241,
		after = 0.1447715771,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=4 s"] = {
		before = 9.740333649,
		after = 6.821881619,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=9 HP"] = {
		before = 0.5808215663,
		after = 0.421145353,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=9 s"] = {
		before = 23.21977201,
		after = 16.26253695,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|start HP"] = {
		before = 0.7930271895,
		after = 0.5736730002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|start s"] = {
		before = 24.84515605,
		after = 17.40091454,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=0 HP"] = {
		before = 0.114064008,
		after = 0.08799468516,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=0 s"] = {
		before = 6.858650193,
		after = 4.797872467,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=4 HP"] = {
		before = 0.1719230365,
		after = 0.1300830644,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=4 s"] = {
		before = 9.080062453,
		after = 6.351830231,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=9 HP"] = {
		before = 0.3400742958,
		after = 0.2515843016,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=9 s"] = {
		before = 14.98324688,
		after = 10.48132004,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|start HP"] = {
		before = 1.141804301,
		after = 0.8182574491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|start s"] = {
		before = 34.1955152,
		after = 23.92099265,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=0 HP"] = {
		before = 0.1149485678,
		after = 0.08864923116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=0 s"] = {
		before = 6.923533094,
		after = 4.845746667,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=4 HP"] = {
		before = 0.1696194183,
		after = 0.1284338536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=4 s"] = {
		before = 9.034052476,
		after = 6.322888774,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=9 HP"] = {
		before = 0.3205460532,
		after = 0.236509415,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=9 s"] = {
		before = 14.29085631,
		after = 10.00209985,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|start HP"] = {
		before = 1.226801938,
		after = 0.8783509709,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|start s"] = {
		before = 36.45240174,
		after = 25.5128562,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=0 HP"] = {
		before = 0.1151924076,
		after = 0.08875348734,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=0 s"] = {
		before = 6.989446341,
		after = 4.889736123,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=4 HP"] = {
		before = 0.1555470359,
		after = 0.1181729607,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=4 s"] = {
		before = 8.539499707,
		after = 5.974135598,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=9 HP"] = {
		before = 0.2439388868,
		after = 0.1818571972,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=9 s"] = {
		before = 11.71403491,
		after = 8.19500385,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|start HP"] = {
		before = 1.634642887,
		after = 1.16408898,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|start s"] = {
		before = 47.26613088,
		after = 33.06684053,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=0 HP"] = {
		before = 0.09402496481,
		after = 0.0735415472,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=0 s"] = {
		before = 5.650493971,
		after = 3.947605377,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=4 HP"] = {
		before = 0.2505620843,
		after = 0.1863145237,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=4 s"] = {
		before = 12.05218679,
		after = 8.420020908,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=9 HP"] = {
		before = 0.2505620843,
		after = 0.1863145237,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=9 s"] = {
		before = 12.05218679,
		after = 8.420020908,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|start HP"] = {
		before = 0.3665647362,
		after = 0.2714475236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|start s"] = {
		before = 12.89583987,
		after = 9.009422372,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 10|Heroiczny"] = {
		before = 0.2136817926,
		after = 0.2276398085,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 10|Legendarny"] = {
		before = 0.2522857732,
		after = 0.2700742568,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 10|Mityczny"] = {
		before = 0.2936082689,
		after = 0.3157528045,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 10|Unikatowy"] = {
		before = 0.1100700853,
		after = 0.11825392,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 20|Heroiczny"] = {
		before = 0.21225321,
		after = 0.2269287872,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 20|Legendarny"] = {
		before = 0.2630553389,
		after = 0.2813623951,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 20|Mityczny"] = {
		before = 0.3211971381,
		after = 0.3444095926,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 20|Unikatowy"] = {
		before = 0.1065481835,
		after = 0.1135202927,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 5|Heroiczny"] = {
		before = 0.2028518283,
		after = 0.2157029898,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 5|Legendarny"] = {
		before = 0.2142206337,
		after = 0.2282916166,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 5|Mityczny"] = {
		before = 0.3083319673,
		after = 0.3281677971,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Cleric 5|Unikatowy"] = {
		before = 0.1084713108,
		after = 0.1136823284,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 10|Heroiczny"] = {
		before = 0.2213017877,
		after = 0.2333690266,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 10|Legendarny"] = {
		before = 0.2821263814,
		after = 0.2974732478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 10|Mityczny"] = {
		before = 0.3252656164,
		after = 0.3449107767,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 10|Unikatowy"] = {
		before = 0.1133435892,
		after = 0.1196795856,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 20|Heroiczny"] = {
		before = 0.2232340895,
		after = 0.2362162441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 20|Legendarny"] = {
		before = 0.287184785,
		after = 0.3039501257,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 20|Mityczny"] = {
		before = 0.3574711509,
		after = 0.3789997397,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 20|Unikatowy"] = {
		before = 0.123641151,
		after = 0.1305816313,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 5|Heroiczny"] = {
		before = 0.2066686266,
		after = 0.2167497489,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 5|Legendarny"] = {
		before = 0.2229410874,
		after = 0.2358275233,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 5|Mityczny"] = {
		before = 0.3149024288,
		after = 0.3315962455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Hunter 5|Unikatowy"] = {
		before = 0.1033506601,
		after = 0.1062397742,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 10|Heroiczny"] = {
		before = 0.2266119874,
		after = 0.2396351362,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 10|Legendarny"] = {
		before = 0.2673998988,
		after = 0.2827648316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 10|Mityczny"] = {
		before = 0.3081233473,
		after = 0.3252902591,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 10|Unikatowy"] = {
		before = 0.1129361472,
		after = 0.1194511582,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 20|Heroiczny"] = {
		before = 0.2270346199,
		after = 0.2396535095,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 20|Legendarny"] = {
		before = 0.2800693066,
		after = 0.2960861654,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 20|Mityczny"] = {
		before = 0.3447379489,
		after = 0.3653137339,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 20|Unikatowy"] = {
		before = 0.1156738514,
		after = 0.1228787864,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 5|Heroiczny"] = {
		before = 0.2104280718,
		after = 0.220562543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 5|Legendarny"] = {
		before = 0.2268116983,
		after = 0.2399383726,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 5|Mityczny"] = {
		before = 0.3191116179,
		after = 0.3347476514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Mage 5|Unikatowy"] = {
		before = 0.1056451469,
		after = 0.1092200482,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Rodzaje Łąk: nagroda względem wytrzymałości|rabbit|EXP/s ÷ zwykły"] = {
		before = 0.9554427922,
		after = 0.9458883643,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|EXP/h"] = {
		before = 2052.005736,
		after = 5644.989307,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|godziny"] = {
		before = 0.00590193973,
		after = 0.01038516907,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|odpoczynek"] = {
		before = 0.6953582016,
		after = 0.3107839759,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|s/zabicie"] = {
		before = 25.43468868,
		after = 9.245744183,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|zabicia"] = {
		before = 0.8353545545,
		after = 4.043655969,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|złoto/h"] = {
		before = 439.7155148,
		after = 403.2135219,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|EXP/h"] = {
		before = 5856.64793,
		after = 19965.77059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|godziny"] = {
		before = 0.06693710456,
		after = 0.09505607163,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|odpoczynek"] = {
		before = 0.7648290423,
		after = 0.3704099051,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|s/zabicie"] = {
		before = 46.01847391,
		after = 13.51953829,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|zabicia"] = {
		before = 5.236453014,
		after = 25.3116527,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|złoto/h"] = {
		before = 2346.883563,
		after = 2396.531546,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|EXP/h"] = {
		before = 6501.719964,
		after = 22142.71008,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|godziny"] = {
		before = 0.07204959533,
		after = 0.1024119693,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|odpoczynek"] = {
		before = 0.763914909,
		after = 0.36925657,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|s/zabicie"] = {
		before = 46.13868356,
		after = 13.56842044,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|zabicia"] = {
		before = 5.621715298,
		after = 27.17214514,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|złoto/h"] = {
		before = 2574.845896,
		after = 2653.21967,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|EXP/h"] = {
		before = 6536.4624,
		after = 22248.63265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|godziny"] = {
		before = 0.08435837854,
		after = 0.1199604056,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|odpoczynek"] = {
		before = 0.763281978,
		after = 0.3684364421,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|s/zabicie"] = {
		before = 46.2988053,
		after = 13.6251789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|zabicia"] = {
		before = 6.559352035,
		after = 31.69554421,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|złoto/h"] = {
		before = 2799.208299,
		after = 2906.383858,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|EXP/h"] = {
		before = 7009.812113,
		after = 23768.14129,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|godziny"] = {
		before = 0.09141231858,
		after = 0.1304930575,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|odpoczynek"] = {
		before = 0.7621513095,
		after = 0.3673531316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|s/zabicie"] = {
		before = 45.6388962,
		after = 13.48277465,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|zabicia"] = {
		before = 7.210611436,
		after = 34.84260616,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|złoto/h"] = {
		before = 2960.22471,
		after = 3083.167894,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|EXP/h"] = {
		before = 7478.697577,
		after = 26406.38668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|godziny"] = {
		before = 0.09847417983,
		after = 0.1350122971,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|odpoczynek"] = {
		before = 0.7774488648,
		after = 0.3837769758,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|s/zabicie"] = {
		before = 49.6129817,
		after = 14.05116461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|zabicia"] = {
		before = 7.145449341,
		after = 34.59103093,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|złoto/h"] = {
		before = 3121.078082,
		after = 3410.999869,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|EXP/h"] = {
		before = 8356.760135,
		after = 29288.55035,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|godziny"] = {
		before = 0.1003587357,
		after = 0.1386092445,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|odpoczynek"] = {
		before = 0.7756470123,
		after = 0.381944073,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|s/zabicie"] = {
		before = 48.31769081,
		after = 13.78625256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|zabicia"] = {
		before = 7.477415465,
		after = 36.19499048,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|złoto/h"] = {
		before = 3433.657835,
		after = 3743.971009,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|EXP/h"] = {
		before = 9372.281294,
		after = 32826.68578,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|godziny"] = {
		before = 0.1010496419,
		after = 0.1396622638,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|odpoczynek"] = {
		before = 0.7747043317,
		after = 0.3807998249,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|s/zabicie"] = {
		before = 48.22761968,
		after = 13.79183335,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|zabicia"] = {
		before = 7.542953877,
		after = 36.45520772,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|złoto/h"] = {
		before = 3669.408663,
		after = 3742.456033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|EXP/h"] = {
		before = 9786.185195,
		after = 34844.35202,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|godziny"] = {
		before = 0.1085076734,
		after = 0.1475172548,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|odpoczynek"] = {
		before = 0.7846038211,
		after = 0.3931085086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|s/zabicie"] = {
		before = 46.88837682,
		after = 13.19028359,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|zabicia"] = {
		before = 8.331011878,
		after = 40.26161482,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|złoto/h"] = {
		before = 3786.90728,
		after = 3959.285511,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|EXP/h"] = {
		before = 9314.312422,
		after = 34624.12366,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|godziny"] = {
		before = 0.1269941534,
		after = 0.1653698643,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|odpoczynek"] = {
		before = 0.7998109474,
		after = 0.4137878952,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|s/zabicie"] = {
		before = 52.43638147,
		after = 14.12903893,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|zabicia"] = {
		before = 8.718735722,
		after = 42.13531539,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|złoto/h"] = {
		before = 3567.43649,
		after = 3922.8578,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|EXP/h"] = {
		before = 9979.622959,
		after = 37063.91793,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|godziny"] = {
		before = 0.1312701667,
		after = 0.1710920149,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|odpoczynek"] = {
		before = 0.7993682571,
		after = 0.413180172,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|s/zabicie"] = {
		before = 52.34517461,
		after = 14.11716067,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|zabicia"] = {
		before = 9.028006949,
		after = 43.62996697,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|złoto/h"] = {
		before = 3772.188681,
		after = 4171.543424,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|EXP/h"] = {
		before = 2203.126032,
		after = 7141.212191,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|godziny"] = {
		before = 0.01148894855,
		after = 0.01717246115,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|odpoczynek"] = {
		before = 0.7518129468,
		after = 0.3584108973,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|s/zabicie"] = {
		before = 37.22719374,
		after = 11.48491285,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|zabicia"] = {
		before = 1.111021557,
		after = 5.38278879,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|złoto/h"] = {
		before = 600.8525543,
		after = 649.2011083,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|EXP/h"] = {
		before = 2007.03406,
		after = 7215.147466,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|EXP/zabicie"] = {
		before = 28.99562614,
		after = 28.63110969,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|godziny"] = {
		before = 0.02311092732,
		after = 0.03107456012,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|odpoczynek"] = {
		before = 0.7868804974,
		after = 0.396983496,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|s/zabicie"] = {
		before = 52.00920909,
		after = 14.2855008,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|zabicia"] = {
		before = 1.599703972,
		after = 7.830906174,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|złoto/h"] = {
		before = 645.1180908,
		after = 782.8936052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|EXP/h"] = {
		before = 1920.323379,
		after = 7039.971369,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|godziny"] = {
		before = 0.03891205215,
		after = 0.05139152542,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|odpoczynek"] = {
		before = 0.7916070952,
		after = 0.4005184944,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|s/zabicie"] = {
		before = 52.91716618,
		after = 14.45668489,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|zabicia"] = {
		before = 2.647220134,
		after = 12.79750461,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|złoto/h"] = {
		before = 845.398802,
		after = 1031.497636,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|EXP/h"] = {
		before = 2313.681673,
		after = 8674.470386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|godziny"] = {
		before = 0.04768569437,
		after = 0.06159654669,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|odpoczynek"] = {
		before = 0.8001702611,
		after = 0.4080644746,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|s/zabicie"] = {
		before = 56.0163455,
		after = 14.96387493,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|zabicia"] = {
		before = 3.064614412,
		after = 14.81886003,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|złoto/h"] = {
		before = 1008.960814,
		after = 1258.994251,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|EXP/h"] = {
		before = 3445.506454,
		after = 11379.82475,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|godziny"] = {
		before = 0.0444290827,
		after = 0.06510976396,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|odpoczynek"] = {
		before = 0.7499871319,
		after = 0.3532289426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|s/zabicie"] = {
		before = 45.75223313,
		after = 13.8101895,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|zabicia"] = {
		before = 3.495888326,
		after = 16.97262375,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|złoto/h"] = {
		before = 1481.725826,
		after = 1363.571792,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|EXP/h"] = {
		before = 3598.232594,
		after = 11446.19605,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|EXP/zabicie"] = {
		before = 48.95501261,
		after = 45.01338518,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|godziny"] = {
		before = 0.05630928959,
		after = 0.08571035361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|odpoczynek"] = {
		before = 0.768882241,
		after = 0.3742028525,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|s/zabicie"] = {
		before = 48.97905868,
		after = 14.15738346,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|zabicia"] = {
		before = 4.138777837,
		after = 21.7947952,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|złoto/h"] = {
		before = 1601.044251,
		after = 1582.569277,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|EXP/h"] = {
		before = 4141.813703,
		after = 13255.74083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|EXP/zabicie"] = {
		before = 57.23657928,
		after = 52.80536024,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|godziny"] = {
		before = 0.06254513935,
		after = 0.09461547987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|odpoczynek"] = {
		before = 0.7693258064,
		after = 0.3744839752,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|s/zabicie"] = {
		before = 49.74914377,
		after = 14.34090326,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|zabicia"] = {
		before = 4.525957325,
		after = 23.75134406,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|złoto/h"] = {
		before = 1801.441263,
		after = 1822.703422,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|EXP/h"] = {
		before = 4340.741465,
		after = 14564.43507,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|EXP/zabicie"] = {
		before = 54.42189335,
		after = 50.12080823,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|godziny"] = {
		before = 0.07424279189,
		after = 0.1071020905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|odpoczynek"] = {
		before = 0.7989112284,
		after = 0.4121137149,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|s/zabicie"] = {
		before = 45.1348733,
		after = 12.38873384,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|zabicia"] = {
		before = 5.921674999,
		after = 31.12243194,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|złoto/h"] = {
		before = 1853.257741,
		after = 2000.540513,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|EXP zadań poziomu"] = {
		before = 2390.955504,
		after = 11715.09123,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|h"] = {
		before = 0.1495426638,
		after = 0.2077509982,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|m (średnia h z 5 poziomów)"] = {
		before = 0.1285062259,
		after = 0.178825858,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|11|EXP zadań poziomu"] = {
		before = 2857.398792,
		after = 13998.03563,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|11|h"] = {
		before = 0.1613851468,
		after = 0.2238192323,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|11|m (średnia h z 5 poziomów)"] = {
		before = 0.1401307107,
		after = 0.1945624874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|12|EXP zadań poziomu"] = {
		before = 3475.224527,
		after = 17022.55082,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|12|h"] = {
		before = 0.1716426666,
		after = 0.2375628768,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|12|m (średnia h z 5 poziomów)"] = {
		before = 0.1510600866,
		after = 0.2094016807,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|13|EXP zadań poziomu"] = {
		before = 4038.025252,
		after = 19782.04517,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|13|h"] = {
		before = 0.1823654441,
		after = 0.252152792,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|13|m (średnia h z 5 poziomów)"] = {
		before = 0.1615292393,
		after = 0.2237456975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|14|EXP zadań poziomu"] = {
		before = 4641.172669,
		after = 22738.82768,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|14|h"] = {
		before = 0.192549714,
		after = 0.2664627764,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|14|m (średnia h z 5 poziomów)"] = {
		before = 0.1714971271,
		after = 0.2375497351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|EXP zadań poziomu"] = {
		before = 5286.154701,
		after = 25892.77257,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|h"] = {
		before = 0.1965525686,
		after = 0.2736467581,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|h / h − 1"] = {
		before = 1.020788681,
		after = 1.026960545,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|m (średnia h z 5 poziomów)"] = {
		before = 0.180899108,
		after = 0.2507288871,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|16|EXP zadań poziomu"] = {
		before = 5891.177165,
		after = 28859.68073,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|16|h"] = {
		before = 0.2066082346,
		after = 0.2873313301,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|16|m (średnia h z 5 poziomów)"] = {
		before = 0.1899437256,
		after = 0.2634313067,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|17|EXP zadań poziomu"] = {
		before = 6605.639051,
		after = 32356.32018,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|17|h"] = {
		before = 0.2151526808,
		after = 0.2995673443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|17|m (średnia h z 5 poziomów)"] = {
		before = 0.1986457284,
		after = 0.2758322002,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|18|EXP zadań poziomu"] = {
		before = 7358.404267,
		after = 36042.5093,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|18|h"] = {
		before = 0.2241978376,
		after = 0.3119133953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|18|m (średnia h z 5 poziomów)"] = {
		before = 0.2070122071,
		after = 0.2877843208,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|19|EXP zadań poziomu"] = {
		before = 8149.472812,
		after = 39917.98183,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|19|h"] = {
		before = 0.2313562011,
		after = 0.3224452448,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|19|m (średnia h z 5 poziomów)"] = {
		before = 0.2147735045,
		after = 0.2989808145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|1|EXP zadań poziomu"] = {
		before = 306.7924602,
		after = 1556.637337,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|2|EXP przeniesione"] = {
		before = 206.7924602,
		after = 1066.637337,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|2|EXP zadań poziomu"] = {
		before = 128.5462418,
		after = 581.0678987,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|EXP przeniesione"] = {
		before = 126.3387019,
		after = 622.7052357,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|EXP zadań poziomu"] = {
		before = 159.4651225,
		after = 781.833407,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|h"] = {
		before = 0.04504205797,
		after = 0.06466793862,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|m (średnia h z 5 poziomów)"] = {
		before = 0.01501401932,
		after = 0.02155597954,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|EXP zadań poziomu"] = {
		before = 457.601495,
		after = 2241.009381,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|h"] = {
		before = 0.07775578156,
		after = 0.1104817599,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|h / h − 1"] = {
		before = 1.726292827,
		after = 1.708447219,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|m (średnia h z 5 poziomów)"] = {
		before = 0.03069945988,
		after = 0.04378742462,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|m / m − 1"] = {
		before = 2.04471962,
		after = 2.031335414,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|EXP zadań poziomu"] = {
		before = 675.3872965,
		after = 3310.018484,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|h"] = {
		before = 0.08659581014,
		after = 0.1230110665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|m (średnia h z 5 poziomów)"] = {
		before = 0.04187872993,
		after = 0.05963215299,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|EXP zadań poziomu"] = {
		before = 931.4566966,
		after = 4567.765363,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|h"] = {
		before = 0.1032627227,
		after = 0.1451360857,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|h / h − 1"] = {
		before = 1.192467886,
		after = 1.179862023,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|m (średnia h z 5 poziomów)"] = {
		before = 0.06253127446,
		after = 0.08865937012,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|EXP zadań poziomu"] = {
		before = 1256.222031,
		after = 6319.093299,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|h"] = {
		before = 0.1169957872,
		after = 0.16336691,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|h / h − 1"] = {
		before = 1.132991501,
		after = 1.125611934,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|m (średnia h z 5 poziomów)"] = {
		before = 0.0859304319,
		after = 0.1213327521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|EXP zadań poziomu"] = {
		before = 1606.423745,
		after = 8077.461347,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|h"] = {
		before = 0.1300196807,
		after = 0.1804327078,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|h / h − 1"] = {
		before = 1.111319337,
		after = 1.104463001,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|m (średnia h z 5 poziomów)"] = {
		before = 0.1029259564,
		after = 0.144485706,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|m / m − 1"] = {
		before = 1.197782371,
		after = 1.190821962,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|EXP zadań poziomu"] = {
		before = 1998.980171,
		after = 10046.79834,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|h"] = {
		before = 0.1427102751,
		after = 0.1974425884,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|m (średnia h z 5 poziomów)"] = {
		before = 0.1159168551,
		after = 0.1618778717,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|m / m − 1"] = {
		before = 1.126215963,
		after = 1.120372916,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19 z rodzajami Łąk (`kindAt`)|h"] = {
		before = 2.78995164,
		after = 3.759816128,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19 z zadaniem Grimroka|h"] = {
		before = 1.756420319,
		after = 2.445934491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19|h"] = {
		before = 2.633735273,
		after = 3.667191805,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 3|HP"] = {
		before = 0.6652563849,
		after = 0.4875641112,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 3|s"] = {
		before = 31.64545308,
		after = 22.07822308,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 5|HP"] = {
		before = 0.6179435397,
		after = 0.4415851984,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 5|s"] = {
		before = 30.90489829,
		after = 21.59109333,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 6|HP"] = {
		before = 0.6322314852,
		after = 0.4482653571,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 6|s"] = {
		before = 31.9182435,
		after = 22.29583186,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 3|HP"] = {
		before = 0.8335844038,
		after = 0.6394700011,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 3|s"] = {
		before = 27.27031042,
		after = 19.02579797,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 5|HP"] = {
		before = 0.8559125632,
		after = 0.6509784435,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 5|s"] = {
		before = 26.14837115,
		after = 18.26804012,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 6|HP"] = {
		before = 0.8432881949,
		after = 0.6403015697,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 6|s"] = {
		before = 25.15828521,
		after = 17.57380217,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 3|HP"] = {
		before = 0.829044861,
		after = 0.6475272051,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 3|s"] = {
		before = 25.29111397,
		after = 17.64496323,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 5|HP"] = {
		before = 0.8324758356,
		after = 0.6499112765,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 5|s"] = {
		before = 23.11399219,
		after = 16.14813153,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 6|HP"] = {
		before = 0.8640454354,
		after = 0.6722128678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 6|s"] = {
		before = 23.39303551,
		after = 16.34072333,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 3|HP"] = {
		before = 0.7565946579,
		after = 0.5478241956,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 3|s"] = {
		before = 28.39693326,
		after = 19.8118139,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 5|HP"] = {
		before = 0.7205288363,
		after = 0.5234596092,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 5|s"] = {
		before = 26.65041534,
		after = 18.61878332,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 6|HP"] = {
		before = 0.7387608016,
		after = 0.5362077601,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 6|s"] = {
		before = 27.27198384,
		after = 19.05028283,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric base 10|EHP"] = {
		before = 46.13408977,
		after = 48.02817435,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric base 15|EHP"] = {
		before = 49.16721752,
		after = 51.96267804,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric base 5|EHP"] = {
		before = 42.76693009,
		after = 43.2609044,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|DPS 1 cel 60 s"] = {
		before = 85.42275751,
		after = 85.9031331,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|EHP"] = {
		before = 40.75787348,
		after = 41.62119522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|R1"] = {
		before = 1.745225694,
		after = 1.759316399,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|T-SK2"] = {
		before = 1.838378906,
		after = 1.858955817,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|DPS 1 cel 60 s"] = {
		before = 159.1437638,
		after = 153.1330023,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|EHP"] = {
		before = 43.24106717,
		after = 44.76526882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|R1"] = {
		before = 1.847247708,
		after = 1.860511221,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|T-SK2"] = {
		before = 1.96290569,
		after = 1.982860442,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|grupa 3 × 8 s"] = {
		before = 243.5612928,
		after = 234.1379829,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric healer.dungeon 10|EHP"] = {
		before = 46.13408977,
		after = 48.02817435,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric healer.dungeon 15|EHP"] = {
		before = 49.16721752,
		after = 51.96267804,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric healer.solo 10|EHP"] = {
		before = 40.75787348,
		after = 41.62119522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric healer.solo 15|EHP"] = {
		before = 43.24106717,
		after = 44.76526882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|DPS 1 cel 60 s"] = {
		before = 76.95764387,
		after = 79.07534188,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|EHP"] = {
		before = 51.84930258,
		after = 54.47623455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|T-SK2"] = {
		before = 1.838378906,
		after = 1.822319696,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|grupa 3 × 8 s"] = {
		before = 112.5461454,
		after = 114.5712632,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|DPS 1 cel 60 s"] = {
		before = 132.1701791,
		after = 135.356108,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|EHP"] = {
		before = 55.64712198,
		after = 59.39026788,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|R1"] = {
		before = 1.84734625,
		after = 1.834074552,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|T-SK2"] = {
		before = 1.963028867,
		after = 1.938366729,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|grupa 3 × 8 s"] = {
		before = 202.2776405,
		after = 205.3292397,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|DPS 1 cel 60 s"] = {
		before = 80.45571859,
		after = 82.90394316,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|EHP"] = {
		before = 46.05427456,
		after = 47.49258932,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|T-SK2"] = {
		before = 1.838378906,
		after = 1.822319696,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|grupa 3 × 8 s"] = {
		before = 117.6618792,
		after = 120.1184752,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|DPS 1 cel 60 s"] = {
		before = 138.3872433,
		after = 142.1364696,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|EHP"] = {
		before = 49.23167349,
		after = 51.50554599,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|R1"] = {
		before = 1.84734625,
		after = 1.834074552,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|T-SK2"] = {
		before = 1.963028867,
		after = 1.938366729,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|grupa 3 × 8 s"] = {
		before = 211.7924424,
		after = 215.6147489,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|DPS 1 cel 60 s"] = {
		before = 117.7550456,
		after = 115.7351243,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|EHP"] = {
		before = 31.59275616,
		after = 30.69350086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|grupa 3 × 8 s"] = {
		before = 149.7018625,
		after = 147.1339388,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|maks. HP"] = {
		before = 644,
		after = 638,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|DPS 1 cel 60 s"] = {
		before = 237.8512606,
		after = 231.4980807,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|EHP"] = {
		before = 32.62154915,
		after = 31.97398609,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|grupa 3 × 8 s"] = {
		before = 364.1961103,
		after = 355.4861984,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 5|EHP"] = {
		before = 30.89777101,
		after = 29.83190999,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|DPS 1 cel 60 s"] = {
		before = 101.8059767,
		after = 103.229811923,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|EHP"] = {
		before = 31.29841371,
		after = 30.69350086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|DPS 1 cel 60 s"] = {
		before = 223.5845062,
		after = 225.496291836,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|EHP"] = {
		before = 32.62154915,
		after = 31.97398609,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|EHP"] = {
		before = 31.29841371,
		after = 30.69350086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|EHP"] = {
		before = 32.62154915,
		after = 31.97398609,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|DPS 1 cel 60 s"] = {
		before = 91.40995386,
		after = 106.660306396,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|EHP"] = {
		before = 36.98404523,
		after = 36.72529987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|R1"] = {
		before = 1.673060604,
		after = 1.686215062,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|T-SK2"] = {
		before = 1.708409977,
		after = 1.675431308,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|T-SK3"] = {
		before = 1.43108015,
		after = 1.343140869,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|grupa 3 × 8 s"] = {
		before = 133.5789034,
		after = 142.343635365,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|DPS 1 cel 60 s"] = {
		before = 206.659326,
		after = 215.438823849,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|R1"] = {
		before = 2.115553698,
		after = 1.932000098,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|T-SK2"] = {
		before = 2.340537379,
		after = 2.228916147,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|T-SK3"] = {
		before = 1.374831156,
		after = 1.342760141,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|grupa 3 × 8 s"] = {
		before = 314.3372881,
		after = 333.740564937,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|DPS 1 cel 60 s"] = {
		before = 88.41280538,
		after = 107.766878354,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|EHP"] = {
		before = 36.98404523,
		after = 36.72529987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|R1"] = {
		before = 1.687719843,
		after = 1.7832223,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|T-SK2"] = {
		before = 1.763306952,
		after = 2.008787398,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|T-SK3"] = {
		before = 1.400706255,
		after = 1.22579156,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|grupa 3 × 8 s"] = {
		before = 129.3867495,
		after = 148.809418102,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|DPS 1 cel 60 s"] = {
		before = 200.5129987,
		after = 194.91924091,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|R1"] = {
		before = 2.148387459,
		after = 1.841322819,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|T-SK3"] = {
		before = 1.373364227,
		after = 1.217313582,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|EHP"] = {
		before = 32.84739397,
		after = 32.01333812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|maks. HP"] = {
		before = 668,
		after = 662,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|DPS 1 cel 60 s"] = {
		before = 203.3085803,
		after = 208.686676929,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|EHP"] = {
		before = 34.06784968,
		after = 33.47039258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|grupa 3 × 8 s"] = {
		before = 314.6466247,
		after = 386.189059105,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|maks. HP"] = {
		before = 921,
		after = 912,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|DPS 1 cel 60 s"] = {
		before = 104.6901546,
		after = 117.393113429,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|EHP"] = {
		before = 32.84739397,
		after = 32.01333812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|R1"] = {
		before = 1.842807607,
		after = 1.962209045,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|T-SK2"] = {
		before = 2.140504206,
		after = 2.124115397,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|T-SK3"] = {
		before = 1.266473132,
		after = 1.296965095,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|grupa 3 × 8 s"] = {
		before = 154.0060957,
		after = 164.817659596,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|maks. HP"] = {
		before = 668,
		after = 662,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|DPS 1 cel 60 s"] = {
		before = 204.4441094,
		after = 232.02262408,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|EHP"] = {
		before = 34.06784968,
		after = 33.47039258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|R1"] = {
		before = 1.960026737,
		after = 2.121865909,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|T-SK2"] = {
		before = 2.443872077,
		after = 2.587104944,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); walka/scalenie 2026-12-16: main (Hunter Drzewka 2.0, Grimrok shield) + walka-E pace; 2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|T-SK3"] = {
		before = 1.269557279,
		after = 1.277980973,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|grupa 3 × 8 s"] = {
		before = 323.6259774,
		after = 361.535403914,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); Łowca A P8: the Hunter model learns the tree's mechanics (Focus, Momentum, Hunter's Snare, falcon, Trophies, Marksman/Trapper/Falconer hooks) and the P8 retune",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|maks. HP"] = {
		before = 921,
		after = 912,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistBoss 10|EHP"] = {
		before = 23.8023895,
		after = 22.44845976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistBoss 15|EHP"] = {
		before = 23.36788225,
		after = 22.11303738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistFire 10|EHP"] = {
		before = 23.8023895,
		after = 22.44845976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistFire 15|EHP"] = {
		before = 23.36788225,
		after = 22.11303738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistIce 10|EHP"] = {
		before = 23.8023895,
		after = 22.44845976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistIce 15|EHP"] = {
		before = 23.36788225,
		after = 22.11303738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistLightning 10|EHP"] = {
		before = 23.8023895,
		after = 22.44845976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistLightning 15|EHP"] = {
		before = 23.36788225,
		after = 22.11303738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistOverload 10|EHP"] = {
		before = 23.8023895,
		after = 22.44845976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage arcanist.arcanistOverload 15|EHP"] = {
		before = 23.36788225,
		after = 22.11303738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base 10|EHP"] = {
		before = 28.45057793,
		after = 27.21170632,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base 5|EHP"] = {
		before = 28.66295586,
		after = 27.10771361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base.loadout 10|EHP"] = {
		before = 28.45057793,
		after = 27.21170632,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base.loadout 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage base.loadout 5|EHP"] = {
		before = 28.66295586,
		after = 27.10771361,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerBoss 10|EHP"] = {
		before = 29.28599457,
		after = 28.010745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerBoss 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerExp 10|EHP"] = {
		before = 29.28599457,
		after = 28.010745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerExp 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerFire 10|EHP"] = {
		before = 29.28599457,
		after = 28.010745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerFire 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerIce 10|EHP"] = {
		before = 29.28599457,
		after = 28.010745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerIce 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerLightning 10|EHP"] = {
		before = 29.28599457,
		after = 28.010745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Mage destroyer.destroyerLightning 15|EHP"] = {
		before = 29.70928382,
		after = 28.57213918,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|DPS 1 cel 60 s"] = {
		before = 115.1361029,
		after = 112.0883927,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|T-SK2"] = {
		before = 2.140643165,
		after = 2.175644904,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|grupa 3 × 8 s"] = {
		before = 167.5661627,
		after = 164.8256696,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 15|DPS 1 cel 60 s"] = {
		before = 209.133066,
		after = 197.7788777,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 15|T-SK2"] = {
		before = 2.240962104,
		after = 2.347416415,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 15|T-SK3"] = {
		before = 1.224338275,
		after = 1,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 15|grupa 3 × 8 s"] = {
		before = 310.2784756,
		after = 250.128601,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 10|DPS 1 cel 60 s"] = {
		before = 94.8952549,
		after = 92.48319657,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 10|R1"] = {
		before = 1.734782805,
		after = 1.752819032,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 10|T-SK2"] = {
		before = 1.955040859,
		after = 1.987262789,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 10|grupa 3 × 8 s"] = {
		before = 128.0278278,
		after = 125.7491045,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 15|DPS 1 cel 60 s"] = {
		before = 167.1042779,
		after = 160.2443903,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 15|R1"] = {
		before = 1.715252047,
		after = 1.74777641,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 15|T-SK2"] = {
		before = 2.458517251,
		after = 2.53641198,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 15|grupa 3 × 8 s"] = {
		before = 280.9774629,
		after = 273.3998492,
		why = "drzewka-2.0: drzewko Wojownika jako TreeDef, podstawa klasy wg reguły drzewek z Łowcy A P6a (SkillModel.builds: jeden kierunek, pierwszy węzeł rzędu)",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|10|EXP do poziomu"] = {
		before = 3237,
		after = 15863,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|10|HP"] = {
		before = 534,
		after = 374,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|10|złoto"] = {
		before = 30,
		after = 9,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|11|EXP do poziomu"] = {
		before = 3868,
		after = 18954,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|11|HP"] = {
		before = 610,
		after = 427,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|11|złoto"] = {
		before = 33,
		after = 10,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|12|EXP do poziomu"] = {
		before = 4553,
		after = 22308,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|12|HP"] = {
		before = 690,
		after = 483,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|12|złoto"] = {
		before = 36,
		after = 11,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|13|EXP do poziomu"] = {
		before = 5291,
		after = 25924,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|13|HP"] = {
		before = 774,
		after = 542,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|13|złoto"] = {
		before = 39,
		after = 12,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|14|EXP do poziomu"] = {
		before = 6081,
		after = 29799,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|14|HP"] = {
		before = 862,
		after = 603,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|14|złoto"] = {
		before = 42,
		after = 13,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|15|EXP do poziomu"] = {
		before = 6925,
		after = 33932,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|15|HP"] = {
		before = 953,
		after = 667,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|15|złoto"] = {
		before = 45,
		after = 14,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|16|EXP do poziomu"] = {
		before = 7820,
		after = 38320,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|16|HP"] = {
		before = 1047,
		after = 733,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|16|złoto"] = {
		before = 48,
		after = 14,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|17|EXP do poziomu"] = {
		before = 8768,
		after = 42963,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|17|HP"] = {
		before = 1145,
		after = 802,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|17|złoto"] = {
		before = 51,
		after = 15,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|18|EXP do poziomu"] = {
		before = 9767,
		after = 47858,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|18|HP"] = {
		before = 1246,
		after = 872,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|18|złoto"] = {
		before = 54,
		after = 16,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|19|EXP do poziomu"] = {
		before = 10817,
		after = 53003,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|19|HP"] = {
		before = 1350,
		after = 945,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|19|złoto"] = {
		before = 57,
		after = 17,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|1|EXP do poziomu"] = {
		before = 100,
		after = 490,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|1|HP"] = {
		before = 69,
		after = 48,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|1|złoto"] = {
		before = 3,
		after = 1,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|20|EXP"] = {
		before = 322.522,
		after = 319.902,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|20|EXP do poziomu"] = {
		before = 11918,
		after = 58399,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|20|HP"] = {
		before = 1458,
		after = 1020,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|20|złoto"] = {
		before = 60,
		after = 18,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|2|EXP do poziomu"] = {
		before = 209,
		after = 1025,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|2|HP"] = {
		before = 95,
		after = 66,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|2|złoto"] = {
		before = 6,
		after = 2,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|3|EXP"] = {
		before = 28,
		after = 27.648,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|3|EXP do poziomu"] = {
		before = 383,
		after = 1874,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|3|HP"] = {
		before = 129,
		after = 90,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|3|złoto"] = {
		before = 9,
		after = 3,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|4|EXP do poziomu"] = {
		before = 617,
		after = 3024,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|4|HP"] = {
		before = 171,
		after = 120,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|4|złoto"] = {
		before = 12,
		after = 4,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|5|EXP do poziomu"] = {
		before = 911,
		after = 4466,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|5|HP"] = {
		before = 219,
		after = 153,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|5|złoto"] = {
		before = 15,
		after = 5,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|6|EXP do poziomu"] = {
		before = 1264,
		after = 6193,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|6|HP"] = {
		before = 272,
		after = 190,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|6|złoto"] = {
		before = 18,
		after = 5,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|7|EXP"] = {
		before = 47.196,
		after = 43.396,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|7|EXP do poziomu"] = {
		before = 1673,
		after = 8200,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|7|HP"] = {
		before = 331,
		after = 231,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|7|złoto"] = {
		before = 21,
		after = 6,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|8|EXP"] = {
		before = 55.18,
		after = 50.908,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|8|EXP do poziomu"] = {
		before = 2139,
		after = 10483,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|8|HP"] = {
		before = 394,
		after = 276,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|8|złoto"] = {
		before = 24,
		after = 7,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|9|EXP"] = {
		before = 63.24,
		after = 58.242,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|9|EXP do poziomu"] = {
		before = 2661,
		after = 13038,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|9|HP"] = {
		before = 462,
		after = 323,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|9|złoto"] = {
		before = 27,
		after = 8,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|10|mikstury"] = {
		before = 3.490968676,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|10|z questów"] = {
		before = 794.6363837,
		after = 811.4040181,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|10|z zabić"] = {
		before = 157.0935904,
		after = 227.8048743,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|10|ze sprzedaży dropu"] = {
		before = 122.900579,
		after = 171.640997,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|11|mikstury"] = {
		before = 3.747810199,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|11|z questów"] = {
		before = 949.5376991,
		after = 969.5109222,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|11|z zabić"] = {
		before = 185.5166048,
		after = 271.7214514,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|11|ze sprzedaży dropu"] = {
		before = 142.6923618,
		after = 199.0650534,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|12|mikstury"] = {
		before = 4.372901357,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|12|z questów"] = {
		before = 1117.695229,
		after = 1141.070468,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|12|z zabić"] = {
		before = 236.1366733,
		after = 348.6509863,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|12|ze sprzedaży dropu"] = {
		before = 179.0342984,
		after = 249.4767471,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|13|mikstury"] = {
		before = 4.807074291,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|13|z questów"] = {
		before = 1298.863487,
		after = 1326.031505,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|13|z zabić"] = {
		before = 270.6010043,
		after = 402.3320054,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|13|ze sprzedaży dropu"] = {
		before = 194.5917811,
		after = 270.0164657,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|14|mikstury"] = {
		before = 17.46665395,
		after = 23.06068729,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|14|z questów"] = {
		before = 1492.796988,
		after = 1524.240581,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|14|z zabić"] = {
		before = 307.3456044,
		after = 460.5269278,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|14|ze sprzedaży dropu"] = {
		before = 222.5737416,
		after = 310.2666936,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|15|mikstury"] = {
		before = 9.969887287,
		after = 0,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|15|z questów"] = {
		before = 1699.986703,
		after = 1735.646545,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|15|z zabić"] = {
		before = 344.5975592,
		after = 518.9489932,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|15|ze sprzedaży dropu"] = {
		before = 247.4379409,
		after = 344.6900042,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|16|mikstury"] = {
		before = 10.05727184,
		after = 0,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|16|z questów"] = {
		before = 1919.696176,
		after = 1960.095945,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|16|z zabić"] = {
		before = 370.7924314,
		after = 522.6798817,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|16|ze sprzedaży dropu"] = {
		before = 264.0300079,
		after = 367.0348913,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|17|mikstury"] = {
		before = 11.10801584,
		after = 0,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|17|z questów"] = {
		before = 2152.416377,
		after = 2197.588781,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|17|z zabić"] = {
		before = 410.9084983,
		after = 584.0629293,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|17|ze sprzedaży dropu"] = {
		before = 315.0429315,
		after = 438.1699961,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|18|mikstury"] = {
		before = 21.3124651,
		after = 28.09021026,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|18|z questów"] = {
		before = 2397.656336,
		after = 2447.9716,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|18|z zabić"] = {
		before = 453.043577,
		after = 648.7224621,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|18|ze sprzedaży dropu"] = {
		before = 338.7929746,
		after = 470.5099479,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|19|mikstury"] = {
		before = 28.08713273,
		after = 29.08664465,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|19|z questów"] = {
		before = 2655.416053,
		after = 2711.142102,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|19|z zabić"] = {
		before = 495.175837,
		after = 713.7177695,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|19|ze sprzedaży dropu"] = {
		before = 368.0736135,
		after = 510.9769779,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|1|z questów"] = {
		before = 24.54854445,
		after = 25.06385733,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|1|z zabić"] = {
		before = 2.595174466,
		after = 4.187440597,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|1|ze sprzedaży dropu"] = {
		before = 4.470948611,
		after = 6.376702746,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|2|mikstury"] = {
		before = 0.7406810383,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|2|z questów"] = {
		before = 51.30645789,
		after = 52.42949748,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|2|z zabić"] = {
		before = 6.903164081,
		after = 11.14838081,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|2|ze sprzedaży dropu"] = {
		before = 7.042133895,
		after = 10.00150654,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|3|mikstury"] = {
		before = 2.843918172,
		after = 5.220604116,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|3|z questów"] = {
		before = 94.02092522,
		after = 95.85646661,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|3|z zabić"] = {
		before = 14.90927731,
		after = 24.3280744,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|3|ze sprzedaży dropu"] = {
		before = 11.66905631,
		after = 16.68402199,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|4|mikstury"] = {
		before = 4.706169127,
		after = 8.531669738,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|4|z questów"] = {
		before = 151.4645192,
		after = 154.6798053,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|4|z zabić"] = {
		before = 32.89620228,
		after = 53.01023701,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|4|ze sprzedaży dropu"] = {
		before = 24.37207337,
		after = 34.23972357,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|5|mikstury"] = {
		before = 5.448203399,
		after = 9.879240017,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|5|z questów"] = {
		before = 223.6372399,
		after = 228.4391568,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|5|z zabić"] = {
		before = 48.11299698,
		after = 77.54969814,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|5|ze sprzedaży dropu"] = {
		before = 36.92559914,
		after = 51.85223727,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|6|mikstury"] = {
		before = 2.330592218,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|6|z questów"] = {
		before = 310.2936018,
		after = 316.7764662,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|6|z zabić"] = {
		before = 65.83171926,
		after = 88.78183754,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|6|ze sprzedaży dropu"] = {
		before = 48.80671385,
		after = 68.63788949,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|7|mikstury"] = {
		before = 2.759185224,
		after = 14.52986347,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|7|z questów"] = {
		before = 410.6971486,
		after = 419.4359798,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|7|z zabić"] = {
		before = 90.15366439,
		after = 135.6425723,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|7|ze sprzedaży dropu"] = {
		before = 67.55865022,
		after = 102.9586125,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|8|mikstury"] = {
		before = 3.017304883,
		after = 15.83422937,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|8|z questów"] = {
		before = 525.0933657,
		after = 536.2130947,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|8|z zabić"] = {
		before = 112.6713948,
		after = 172.4559589,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|8|ze sprzedaży dropu"] = {
		before = 82.66971659,
		after = 125.3493949,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|9|mikstury"] = {
		before = 3.947783333,
		after = 0,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|9|z questów"] = {
		before = 653.2367677,
		after = 666.903208,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|9|z zabić"] = {
		before = 137.5910288,
		after = 214.2620711,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|9|ze sprzedaży dropu"] = {
		before = 119.4866292,
		after = 181.2114584,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|suma|mikstury"] = {
		before = 140.2140187,
		after = 134.2331489,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3",
	},
	["Złoto 1→20 (Wojownik)|suma|z questów"] = {
		before = 18923,
		after = 19320.5,
		why = "Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|suma|z zabić"] = {
		before = 3742.876002,
		after = 5480.534552,
		why = "walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
	["Złoto 1→20 (Wojownik)|suma|ze sprzedaży dropu"] = {
		before = 2798.171752,
		after = 3929.159322,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; walka-E 2026-12-15 (owner): short rest 3 %/s, potions as a share of the pool every 6 s, ordinary monsters HP x0.7, level advantage from 3 levels, expToNext x4.9, ordinary loot x0.3; Q-integracja 3 2026-12-16: Q-pierwsza-godzina (wolfAlpha 7, bandit chief 12, kill counts -30%) on top of walka-E pace",
	},
} :: { [string]: AllowedDiff }

-- The fixture file ({ meta, values }) or nil.
function BalanceTables.readFixture(): any?
	if not fs.isFile(BalanceTables.FIXTURE_PATH) then
		return nil
	end
	return serde.decode("json", fs.readFile(BalanceTables.FIXTURE_PATH))
end

function BalanceTables.relative(a: number, b: number): number
	return math.abs(a - b) / math.max(math.abs(b), 1e-9)
end

-- Current 1-20 values (fixtureOnly) against the fixture; `allowed` keys count as allowed differences.
function BalanceTables.fixtureDiff(allowed: { [string]: any }?, tolerance: number?): FixtureReport
	local file = BalanceTables.readFixture()
	local before: { [string]: number } = if file then file.values or {} else {}
	local now = BalanceTables.values(BalanceTables.tables1_20(), true)
	local tol = tolerance or BalanceTables.FIXTURE_TOLERANCE
	local diffs: { FixtureDiff } = {}
	local missing: { string } = {}
	local count, added, unexpected = 0, 0, 0
	for key, b in before do
		count += 1
		local a = now[key]
		if a == nil then
			table.insert(missing, key)
		else
			local rel = BalanceTables.relative(a, b)
			if rel > tol then
				local ok = allowed ~= nil and allowed[key] ~= nil
				unexpected += if ok then 0 else 1
				table.insert(diffs, { key = key, before = b, after = a, rel = rel, allowed = ok })
			end
		end
	end
	for key in now do
		if before[key] == nil then
			added += 1
		end
	end
	table.sort(diffs, function(x, y)
		if x.rel ~= y.rel then
			return x.rel > y.rel
		end
		return x.key < y.key
	end)
	table.sort(missing)
	return {
		found = file ~= nil,
		count = count,
		diffs = diffs,
		missing = missing,
		added = added,
		unexpected = unexpected,
	}
end

-- Items, loot and monster defence 20-100 (S84) ------------------------------------------------------------------

local RARITY_PL = { "Zwykły", "Unikatowy", "Heroiczny", "Legendarny", "Mityczny" }
BalanceTables.RARITY_PL = RARITY_PL
-- Section titles of the four S84 bands (the report prints them after the S83 bands).
BalanceTables.ITEM_BANDS = {
	{
		band = "S84-items",
		title = "Przedmioty 20–100 (S84)",
		intro = "Zysk mocy z rzadkości (G7), parytet broni dwuręcznej (G8), wartość cech broni i ranking broni Łowcy w konwencji S32 (pełny zestaw, ilvl = poziom − 2, oczekiwane linie), z cechami jako wartościami oczekiwanymi w sytuacjach ze STATY 14 (`Balance.SITUATIONS`); G7 asertuje S87 na kolumnie „z cechami”, G8 S87 na „bez cech” (z cechami nie ponad pasmo), wartości cech S88.",
	},
	{
		band = "S84-upgrades",
		title = "Ulepszenia i materiały (S84)",
		intro = "Koszt ulepszeń z `Upgrade.cost` i `Upgrade.chance` wobec dochodu poziomu z modelu S83 (G9, asertuje S87: +1…+3 / dochód i +1…+9 z ochroną samym złotem), popyt i podaż materiałów, godziny na +9 i Rdzenie Legendy (raport dla S87).",
	},
	{
		band = "S84-loot",
		title = "Łup i szczęście (S84)",
		intro = "Drop na godzinę przez `AreaRates.itemsPerKill`, `Logic/Luck` i udział przedmiotów dla klasy (`Balance.usableShare`, odwzorowanie `Loot.pickItem`) w tempie S83, z profilami szczęścia K0–K3 z Fortuną i bez (D5: K0 bez Fortuny, asertują S92–S94 w bloku regionów; szczęście S88), boss z Fortuną, luki poziomu przedmiotów i trwałość.",
	},
	{
		band = "S84-defence",
		title = "Rodziny i obrona potworów (S84)",
		intro = "Udział pancerza i odporności magicznej (`Damage.reduction`) potworów z cechami obrony rodzin (`Data/Families`) i bossów, walka 1 na 1 gracza ze zwykłym zestawem, wpływ uniku i kompensaty życia (S66) oraz zysk z Niszczenia pancerza, Bełtu i linii przebicia (asertuje S88).",
	},
}

-- The S84 tables (bands "S84-items", "S84-upgrades", "S84-loot", "S84-defence"), in report order.
function BalanceTables.tablesItems(): { Table }
	local out: { Table } = {}
	local function band(name: string): (any, any)
		local tb = BalanceTables.builder(name)
		return tb, function()
			for _, t in tb.tables do
				table.insert(out, t)
			end
		end
	end

	-- Items ------------------------------------------------------------------------------------------------------
	local tb, flush = band("S84-items")
	for _, c in B.CLASSES do
		tb.section(
			`G7: zysk mocy z rzadkości, {CLASS_PL[c]}`,
			{ "poziom · rzadkość", "S32", "bez cech", "z cechami", "sama baza", "same linie" },
			"Pełny domyślny zestaw rzadkości R wobec Zwykłego, ten sam ilvl. S32: `power` bez opcji; bez cech / z cechami: model cech w sytuacji `single` (wszystkie cechy wyłączone / jak w grze); sama baza: bez losowych linii; same linie: z cechami − sama baza. Cel G7: Unikatowy 8–15%, Heroiczny 15–25%, Legendarny 25–40% (Łowca do 43%), Mityczny ponad Legendarny tej klasy i poziomu."
		)
		for _, L in B.GLOBAL_LEVELS do
			for rarity = 2, 5 do
				local g = B.rarityGainAt(c, L, rarity)
				local low, high = B.g7Band(c, L, rarity)
				tb.row(`{L} · {RARITY_PL[rarity]}`, {
					{ g.s32, "%", low, high },
					{ g.noTraits, "%", low, high },
					{ g.traits, "%", low, high },
					{ g.baseOnly, "%" },
					{ g.linesOnly, "%" },
				})
			end
		end
	end
	for _, pair in B.G8_PAIRS do
		tb.section(
			`G8: {CLASS_PL[pair.classId]} {pair.weapon} wobec zestawu domyślnego`,
			{
				"rzadkość · ulepszenie · poziom",
				"S32",
				"bez cech (MIX)",
				"z cechami (MIX)",
				"single",
				"group",
				"elite",
				"boss",
				"najgorsza",
			},
			"moc² zestawu z bronią dwuręczną (bez drugiej ręki) / moc² zestawu domyślnego klasy, cały zestaw tej samej rzadkości i ulepszenia. S32: `power` bez opcji (jak `weaponScore` i diagnoza); MIX: `Balance.powerMix` (group 0,5, elite 0,3, boss 0,2); sytuacje i najgorsza z nich z cechami. Cel G8: 0,97–1,035 (Kostur Święty na +9 do 1,06)."
		)
		for _, rarity in B.GEAR_RARITIES do
			for _, up in { 0, 9 } do
				for _, L in B.ITEM_LEVELS do
					local low, high = B.g8Band(pair.weapon, up)
					local nt = B.twoHandedParity(pair.classId, L, pair.weapon, rarity, up, { traits = false })
					local t = B.twoHandedParity(pair.classId, L, pair.weapon, rarity, up)
					tb.row(`{RARITY_PL[rarity]} · +{up} · {L}`, {
						{ B.twoHandedS32(pair.classId, L, pair.weapon, rarity, up), "2", low, high },
						{ nt.mix, "2", low, high },
						{ t.mix, "2", low, high },
						{ t.single, "2" },
						{ t.group, "2" },
						{ t.elite, "2" },
						{ t.boss, "2" },
						{ t.worst, "2" },
					})
				end
			end
		end
	end
	tb.section(
		"G8: broń dwuręczna wobec zestawu jednoręcznego tej samej ścieżki (raport)",
		{ "broń · zestaw ścieżki · rzadkość · poziom", "bez cech (MIX)", "z cechami (MIX)" },
		"Dla S89–S90: moc² w MIX wobec jednoręcznej z drugą ręką tej samej ścieżki (Niszczyciel: różdżka + kula, Arkanista: różdżka + księga, Uzdrowiciel: berło + tarcza)."
	)
	for _, pair in B.G8_PAIRS do
		local path = pair.path
		if path then
			for _, spec in { { 1, 0 }, { 5, 9 } } do
				for _, L in B.ITEM_LEVELS do
					local rarity, up = spec[1], spec[2]
					local nt =
						B.twoHandedParity(pair.classId, L, pair.weapon, rarity, up, { traits = false, ref = path })
					local t = B.twoHandedParity(pair.classId, L, pair.weapon, rarity, up, { ref = path })
					tb.row(
						`{pair.weapon} · {path.weapon} + {path.offhand} · {RARITY_PL[rarity]} +{up} · {L}`,
						{ { nt.mix, "2" }, { t.mix, "2" } }
					)
				end
			end
		end
	end
	local hunterColumns = { "rzadkość · poziom" }
	for _, w in B.HUNTER_WEAPONS do
		table.insert(hunterColumns, w)
	end
	tb.section(
		"Bronie Łowcy z kołczanem (MIX, moc² / Łuk)",
		hunterColumns,
		"Łowca nie ma broni dwuręcznej (poza G8): ranking pięciu broni z kołczanem z cechami w MIX wobec Łuku, cały zestaw tej samej rzadkości i ulepszenia (dla S90)."
	)
	for _, spec in { { 1, 0 }, { 5, 9 } } do
		for _, L in B.ITEM_LEVELS do
			local rarity, up = spec[1], spec[2]
			local bow = B.powerMix(B.itemPlayer("Hunter", L, { weapon = "bow", rarity = rarity, up = up }))
			local cells: { { any } } = {}
			for _, w in B.HUNTER_WEAPONS do
				local p = B.itemPlayer("Hunter", L, { weapon = w, rarity = rarity, up = up })
				table.insert(cells, { (B.powerMix(p) / bow) ^ 2, "2" })
			end
			tb.row(`{RARITY_PL[rarity]} +{up} · {L}`, cells)
		end
	end
	local traitColumns = { "cecha · poziom (klasa, zestaw)" }
	for _, name in B.SITUATION_LIST do
		table.insert(traitColumns, name)
	end
	table.insert(traitColumns, "MIX")
	table.insert(traitColumns, "zestaw bez cech (MIX)")
	table.insert(traitColumns, "STATY 14")
	for _, spec in { { 1, 0 }, { 5, 9 } } do
		local rarity, up = spec[1], spec[2]
		tb.section(
			`Cechy broni: {RARITY_PL[rarity]} +{up}`,
			traitColumns,
			"Wartość cechy = M(z cechą) / M(bez niej) − 1 (`Balance.traitValue`; druga cecha zestawu zostaje): moc² w sytuacjach mocy i w MIX, EHP w `tank`, utrata HP na zabicie w `solo` (bez / z − 1); puste = sytuacja spoza wiersza STATY 14. Zestaw: klasa i ścieżka z kolumny STATY 3. „Zestaw bez cech”: obie cechy zestawu razem (wobec `NO_TRAITS`). Iskra i Moc żywiołu: średnia żywiołów i każdy osobno. STATY 14: szacunek startowy z `Data/ItemWeights` (bez węzłów)."
		)
		for _, L in B.ITEM_LEVELS do
			for _, r in B.traitTable(L, rarity, up) do
				local cells: { { any } } = {}
				for _, name in B.SITUATION_LIST do
					table.insert(cells, { r.values[name], "%" })
				end
				table.insert(cells, { r.values.mix, "%" })
				table.insert(cells, { r.setNoTraits, "%" })
				table.insert(cells, { r.staty, "%" })
				local element = if r.element then ` ({r.element})` else ""
				tb.row(`{r.traitId}{element} · {L} ({CLASS_PL[r.classId]}, {r.set})`, cells)
			end
		end
	end
	local behinds = table.clone(B.SITUATIONS.behindReport)
	table.insert(behinds, 2, B.SITUATIONS.behindShare)
	local runColumns = { "rzadkość · poziom" }
	for _, situation in { "group", "boss" } do
		for _, behind in behinds do
			table.insert(runColumns, `{situation} {behind}`)
		end
	end
	tb.section(
		"Przeszycie: udział trafień z wrogiem w pasie za celem",
		runColumns,
		"Wartość Przeszycia (`Balance.runThroughValue`, moc² jak w tabeli cech) przy `behindShare` 0,15, 0,3 (model) i 0,5: wymiary pasa czekają na pomiar właściciela. Na bossie udział mnoży się przez czas fal tarczy."
	)
	for _, spec in { { 1, 0 }, { 5, 9 } } do
		local rarity, up = spec[1], spec[2]
		for _, L in B.ITEM_LEVELS do
			local cells: { { any } } = {}
			for _, situation in { "group", "boss" } do
				for _, behind in behinds do
					table.insert(cells, { B.runThroughValue(L, rarity, up, behind, situation), "%" })
				end
			end
			tb.row(`{RARITY_PL[rarity]} +{up} · {L}`, cells)
		end
	end
	flush()

	-- Upgrades and materials ------------------------------------------------------------------------------------
	tb, flush = band("S84-upgrades")
	tb.section(
		"G9: ulepszenia broni wobec dochodu poziomu",
		{
			"klasa · poziom",
			"dochód poziomu",
			"+1…+3 / dochód",
			"+1…+6 / dochód",
			"+1…+9 z ochroną (poziomy)",
			"+1…+9 bez ochrony (poziomy)",
			"zestaw +9 bez ochrony (poziomy)",
			"goldEq +9 z ochroną (poziomy)",
			"zwoje +9",
		},
		"Broń domyślna klasy z ilvl poziom − 2, Zwykła. Dochód poziomu (`Balance.levelIncome`) = (złoto z zabić + sprzedaż dropu na godzinę, `economyAt`) × godziny poziomu (S103: zabicia poziomu z modelu okien, te same, które trzyma kompensacja S98), ze złotem zadań pasma rozłożonym na jego poziomy według potrzebnego EXP (jak dochód S32 i diagnoza). Złoto: porażka powtarza krok (jak `upgradeGold`); bez ochrony: łańcuch Markowa z cofnięciem o poziom; goldEq: złoto + zwoje + materiały (pył ze sklepu, odłamek i kryształ z przetopienia). Cel G9: +1…+3 0,45–1,05; +1…+9 z ochroną 12–25 poziomów."
	)
	for _, L in B.GLOBAL_LEVELS do
		for _, u in B.upgradeVsIncome(L) do
			tb.row(`{CLASS_PL[u.classId]} · {L}`, {
				{ u.income, "i" },
				{ u.up3, "2", 0.45, 1.05 },
				{ u.up6, "2" },
				{ u.up9, "1", 12, 25 },
				{ u.up9Unprotected, "1" },
				{ u.set9Unprotected, "i" },
				{ u.goldEq9, "1" },
				{ u.scrolls9, "1" },
			})
		end
	end
	tb.section(
		"Koszt +1…+9 jednej broni (Legendarnej, ilvl = poziom − 2)",
		{
			"poziom · wariant",
			"złoto",
			"próby",
			"pył",
			"odłamki",
			"kryształy",
			"Rdzenie",
			"Rdzenie od +8 (S87)",
			"zwoje",
			"złoto zwojów",
			"złoto materiałów",
			"goldEq",
			"udział materiałów",
		},
		"`Balance.upgradePlan`. Rdzeń Legendy na każdą próbę od progu `Upgrade.cost` (dziś +7); „od +8” podmienia tylko wynik `Upgrade.cost` w modelu (bez zmiany danych). Zwój na każdą próbę kroku z szansą poniżej 100% (`BlacksmithService.upgrade`). Udział materiałów = złoto materiałów / (złoto + złoto materiałów)."
	)
	for _, L in B.ITEM_LEVELS do
		local ilvl = math.max(1, L - B.GEAR_GAP)
		local item = B.makeItem(B.tierId("sword1h", ilvl), ilvl, 4, 0, {})
		for _, protect in { true, false } do
			local plan = B.upgradePlan(item, 9, protect)
			local core8 = B.upgradePlan(item, 9, protect, { coreFrom = 8 })
			tb.row(`{L} · {if protect then "z ochroną" else "bez ochrony"}`, {
				{ plan.gold, "i" },
				{ plan.attempts, "1" },
				{ plan.materials.essence_dust or 0, "1" },
				{ plan.materials.essence_shard or 0, "1" },
				{ plan.materials.essence_crystal or 0, "1" },
				{ plan.cores, "1" },
				{ core8.cores, "1" },
				{ plan.scrolls, "1" },
				{ plan.scrollGold, "i" },
				{ plan.materialGold, "i" },
				{ plan.goldEq, "i" },
				{ plan.materialGold / (plan.gold + plan.materialGold), "%" },
			})
		end
	end
	tb.section(
		"Popyt na materiały (+6 i +9)",
		{
			"rzadkość · przedmioty · cel · wariant",
			"pył",
			"odłamki",
			"kryształy",
			"Rdzenie",
			"zwoje",
			"odłamki na zwoje",
		},
		"Z `Balance.upgradePlan` (materiały nie zależą od ilvl). Zestaw z jednoręczną: 10 przedmiotów, z dwuręczną: 9. Zwój ochrony z receptury `scroll_protection` (2 odłamki, 2 księżycowe płatki, 2000 złota)."
	)
	for _, need in B.materialDemand() do
		tb.row(need.label, {
			{ need.dust, "1" },
			{ need.shards, "1" },
			{ need.crystals, "1" },
			{ need.cores, "1" },
			{ need.scrolls, "1" },
			{ need.scrollShards, "1" },
		})
	end
	tb.section(
		"Podaż materiałów (Wojownik)",
		{ "poziom · źródło", "pył", "odłamki", "kryształy", "zwoje", "Rdzenie" },
		"Wartości oczekiwane z tabel łupu (szansa × średnia ilość, jak `Loot.rollMonsterLoot`) w tempie S83: expienie (`paceAt`, materiały zabić i rozbiórka wszystkich przedmiotów), Elity w jaskini poziomu (`elitesPerHour`), Elita II na zabicie i na godzinę jednego odrodzenia (`AreaSpawns.elite2Respawn`), boss regionu (`Config.Boss.dailyRuns` × 7 zabić, same materiały)."
	)
	local supplies: { [number]: any } = {}
	for _, L in B.ITEM_LEVELS do
		local s = B.materialSupply("Warrior", L)
		supplies[L] = s
		for _, source in
			{
				{ "expienie / h", s.normal, 1 },
				{ "Elity / h", s.elite, 1 },
				{ "Elita II / zabicie", s.elite2, 1 },
				{ "Elita II / h odrodzeń", s.elite2, s.elite2PerHour },
				{ "boss / tydzień", s.bossWeek, 1 },
			}
		do
			local t = source[2] :: { [string]: number }
			local mul = source[3] :: number
			tb.row(`{L} · {source[1]}`, {
				{ (t.essence_dust or 0) * mul, "1" },
				{ (t.essence_shard or 0) * mul, "2" },
				{ (t.essence_crystal or 0) * mul, "2" },
				{ (t.scroll_protection or 0) * mul, "2" },
				{ (t.legend_core or 0) * mul, "2" },
			})
		end
	end
	tb.section(
		"Godziny na +9 broni, Rdzenie i zwoje (Wojownik)",
		{
			"poziom",
			"h expienia +9 z ochroną",
			"h expienia +9 bez ochrony",
			"h Elit +9 z ochroną",
			"h Elit +9 bez ochrony",
			"Rdzenie / tydzień (boss)",
			"Rdzenie na Legendę +9 z ochroną",
			"zwoje / Elita II",
			"zwoje na +9 z ochroną",
			"udział materiałów w goldEq +9 bez ochrony",
		},
		"Godziny: materiały +9 jednej broni (odłamki zwojów z receptury przy ochronie) z podaży źródła z przetopieniem `Data/Recipes` (10 pyłu → odłamek od 20., 8 odłamków → kryształ od 45.; poniżej 45. kryształy tylko z łupu; „–” = źródło nie daje potrzebnego materiału). Udział materiałów jak diagnoza (75% na ilvl 18, 5% na 98)."
	)
	local demand: { [string]: any } = {}
	for _, need in B.materialDemand() do
		demand[need.label] = need
	end
	for _, L in B.ITEM_LEVELS do
		local s = supplies[L]
		local prot = demand["legendary · broń · +9 · z ochroną"]
		local unprot = demand["legendary · broń · +9 · bez ochrony"]
		local ilvl = math.max(1, L - B.GEAR_GAP)
		local item = B.makeItem(B.tierId("sword1h", ilvl), ilvl, 1, 0, {})
		local plan = B.upgradePlan(item, 9, false)
		tb.row(tostring(L), {
			{ B.materialHours(prot, s.normal, L), "1" },
			{ B.materialHours(unprot, s.normal, L), "1" },
			{ B.materialHours(prot, s.elite, L), "1" },
			{ B.materialHours(unprot, s.elite, L), "1" },
			{ s.bossWeek.legend_core or 0, "2" },
			{ prot.cores, "1" },
			{ s.elite2.scroll_protection or 0, "2" },
			{ prot.scrolls, "1" },
			{ plan.materialGold / (plan.gold + plan.materialGold), "%" },
		})
	end
	flush()

	-- Loot and luck ---------------------------------------------------------------------------------------------
	tb, flush = band("S84-loot")
	tb.section(
		"Profile szczęścia (Kapłan Fortuny: berło + relikwia)",
		{
			"profil · poziom",
			"linie dropBonus",
			"leg_dropBonus",
			"błogosławieństwo",
			"gildia",
			"relikwia",
			"osobiste (dropBonus)",
			"Fortuna (monsterItem)",
			"suma przed limitem",
			"itemBonus",
			"ucięte przez limit",
		},
		"`Balance.LUCK_PROFILES`; liczby z `Bonuses`, `Blessings`, `GuildSkills` i `ItemRoll.trait`. Fortuna = `Paths.luckOfNodes` węzłów szczęścia ścieżki Fortuny na randze maks. jako drugi `Member` z `luck`; `Luck.monster` przycina do `Data/Luck.monsterItemCap` (model niczego nie przycina sam). Cel (S88): K1 i K2 z Fortuną ≤ 100."
	)
	for _, profile in B.LUCK_PROFILES do
		for _, L in { 25, 45, 70, 100 } do
			local lp = B.luckProfile(profile.id, L)
			local luck = B.monsterLuck(profile.id, L, "full")
			tb.row(`{profile.id} ({profile.label}) · {L}`, {
				{ lp.lines, "1" },
				{ lp.legendary, "1" },
				{ lp.blessing, "1" },
				{ lp.guild, "1" },
				{ lp.relic, "1" },
				{ luck.personal, "1" },
				{ luck.fortune, "1" },
				{
					luck.personal + luck.fortune,
					"1",
					nil,
					if profile.id == "K1" or profile.id == "K2" then 100 else nil,
				},
				{ luck.itemBonus, "1" },
				{ luck.personal + luck.fortune - luck.itemBonus, "1" },
			})
		end
	end
	tb.section(
		"Pola szczęścia Fortuny (`Paths.luckOfNodes`)",
		{
			"wariant",
			"monsterItem",
			"elite2",
			"gold",
			"bossLegendary",
			"bossUpgrade",
			"bossExtra",
		},
		"Pełna Fortuna: wszystkie węzły szczęścia ścieżki `fortune` na randze maks.; początek: tylko rzędy otwarte poza ścieżką główną (`DIP_ROWS`). ROZWOJ 6.3: +30 / +20 / +15 / ×1,13 / 35% / 15%; początek ×1,06."
	)
	for _, kind in { "full", "start" } do
		local luck = B.fortuneLuck(kind :: any)
		local cells: { { any } } = {}
		for _, field in { "monsterItem", "elite2", "gold", "bossLegendary", "bossUpgrade", "bossExtra" } do
			table.insert(cells, { luck[field] or 0, "1" })
		end
		tb.row(if kind == "full" then "pełna" else "początek (rzędy 1–2)", cells)
	end
	for _, c in B.CLASSES do
		tb.section(
			`D5: drop na godzinę, {CLASS_PL[c]}`,
			{
				"poziom · profil",
				"Unikaty / h expienia",
				"Unikaty z Fortuną",
				"Fortuna / bez (Unikaty)",
				"Heroiki / h Elit",
				"Heroiki z Fortuną",
				"Legendy / Elita II",
				"Legendy / Elita II z Fortuną",
				"premia ucięta na Elitach (pkt, z Fortuną)",
				"zabicia / h",
				"Elity / h",
			},
			"Przedmioty dla klasy: zabicia na godzinę (`paceAt`) × `AreaRates.itemsPerKill` z `itemBonus` × udział najwyższej rzadkości × `usableShare`; Elity na godzinę = 3600 (1 + q) / ((1 − q) t₁ + q t₂) w jaskini poziomu; Elita II: `topTierMul × elite2Mul`. Premia ucięta: szansa Elity 0,75 przy min(1, …) w `Loot.rollMonsterLoot` nie korzysta z premii ponad +33%. Cel D5 (K0 bez Fortuny): Unikaty 2–4 na godzinę, Heroiki 0,5–1,5 na godzinę Elit; K1 Fortuna / bez 1,20–1,35 (S88)."
		)
		for L = 25, 100, 5 do
			for _, profile in B.LUCK_PROFILES do
				local d0 = B.dropsPerHour(c, L, profile.id, false)
				local d1 = B.dropsPerHour(c, L, profile.id, "full")
				local k0 = profile.id == "K0"
				local k1 = profile.id == "K1"
				tb.row(`{L} · {profile.id}`, {
					{ d0.unique, "2", if k0 then 2 else nil, if k0 then 4 else nil },
					{ d1.unique, "2" },
					{ d1.unique / math.max(1e-9, d0.unique), "2", if k1 then 1.2 else nil, if k1 then 1.35 else nil },
					{ d0.heroic, "2", if k0 then 0.5 else nil, if k0 then 1.5 else nil },
					{ d1.heroic, "2" },
					{ d0.legendaryPerElite2, "2" },
					{ d1.legendaryPerElite2, "2" },
					{ d1.eliteCut, "1" },
					{ d0.killsPerHour, "1" },
					{ d0.elitesPerHour, "1" },
				})
			end
		end
	end
	tb.section(
		"Boss z Fortuną: przedmioty dla klasy na dzień",
		{
			"boss · klasa · Fortuna",
			"Legendy",
			"Mityki",
			"Heroiki",
			"drugi przedmiot (Heroik)",
			"Legendy na tydzień",
		},
		"`Config.Boss.dailyRuns` zabić dziennie, `Loot.bossChances` z `Luck.boss` (szczęście z przedmiotów na bossy nie działa, ROZWOJ 6.2, więc profile K nie zmieniają wyniku); Legenda dla klasy z `legendaryClassShare`, Mityk z nazwanych (`mythicNamedShare`) albo losowany dla klasy."
	)
	for _, def in Bosses.list do
		for _, c in B.CLASSES do
			for _, fortune in { "bez", "początek", "pełna" } do
				local kind: any = if fortune == "pełna" then "full" elseif fortune == "początek" then "start" else nil
				local d = B.bossDrops(c, def.id, kind)
				tb.row(`{def.id} · {CLASS_PL[c]} · {fortune}`, {
					{ d.legendary, "2" },
					{ d.mythic, "2" },
					{ d.heroic, "2" },
					{ d.extra, "2" },
					{ d.legendary * 7, "2" },
				})
			end
		end
	end
	tb.section(
		"Luki poziomu przedmiotów",
		{
			"poziom",
			"zwykły potwór",
			"Elita: spawner",
			"Elita: luka",
			"Elita II: spawner",
			"Elita II: luka",
			"boss: luka",
		},
		"Luka = poziom gracza − średni ilvl dropu (`Loot.dropBaseLevel`, `ItemRoll.dropLevelRange`). Elita i Elita II: najwyższy poziom spawnera ≤ poziom gracza we wszystkich jaskiniach do tego regionu (`Data/Spawns`); boss: poziom − poziom ostatniego bossa (Legenda i Mityk na poziomie bossa). Dla S92–S94: dziury po każdym bossie i krótkie zakresy Elit."
	)
	for r = 2, #B.BANDS do
		for _, g in B.ilvlGaps(r) do
			tb.row(tostring(g.level), {
				{ g.normal, "1" },
				{ g.eliteSpawner, "i" },
				{ g.elite, "1" },
				{ g.elite2Spawner, "i" },
				{ g.elite2, "1" },
				{ g.boss, "i" },
			})
		end
	end
	tb.section(
		"Trwałość przedmiotów (P2)",
		{ "klasa · rzadkość · ilvl", "do poziomu", "poziomów" },
		"Do którego poziomu pełny zestaw rzadkości R z ilvl X ma moc (S32) co najmniej taką jak zestaw rzadkości R − 1 z poziomu − 2 (jak `diag_longevity`)."
	)
	for _, c in { "Warrior", "Mage" } do
		for rarity = 3, 5 do
			for _, ilvl in { 20, 45, 70 } do
				local until_ = B.longevity(c, rarity, ilvl)
				tb.row(`{CLASS_PL[c]} · {RARITY_PL[rarity]} · {ilvl}`, { { until_, "i" }, { until_ - ilvl, "i" } })
			end
		end
	end
	flush()

	-- Defence ---------------------------------------------------------------------------------------------------
	tb, flush = band("S84-defence")
	local defenceColumns = { "rodzaj" }
	for _, L in B.ITEM_LEVELS do
		table.insert(defenceColumns, `pancerz {L}`)
	end
	for _, L in B.ITEM_LEVELS do
		table.insert(defenceColumns, `odporność {L}`)
	end
	table.insert(defenceColumns, "unik %")
	tb.section(
		"Udział pancerza i odporności magicznej",
		defenceColumns,
		"`Balance.armorShare` = `Damage.reduction(pancerz albo odporność potwora poziomu L, L)` dla gracza poziomu L, potwory z `MonsterStats.compute` (rodzaj zwykły z cechą obrony rodziny; bossy na swoim poziomie, kolumna ich poziomu). Cel (S88): pancerz zwykły 15–21%, opancerzony 25–33%; odporność magiczna zwykła 12–17%, `mresMul` 1,8 21–27% (raport)."
	)
	for _, entry in B.defenceKinds() do
		local cells: { { any } } = {}
		local kind = entry.kind
		-- the 25-33 % band is the `armored` trait's only (dragon `scaled` x1.4 has no band, like its resistance)
		local armoredBand = entry.defence == "armored"
		local wardedBand = (kind.mresMul or 1) >= 1.8
		for _, L in B.ITEM_LEVELS do
			local m = B.monster(kind, L)
			if armoredBand then
				table.insert(cells, { B.armorShare(m, L, false), "%", 0.25, 0.33 })
			elseif (kind.defMul or 1) == 1 then
				table.insert(cells, { B.armorShare(m, L, false), "%", 0.15, 0.21 })
			else
				table.insert(cells, { B.armorShare(m, L, false), "%" })
			end
		end
		for _, L in B.ITEM_LEVELS do
			local m = B.monster(kind, L)
			if wardedBand then
				table.insert(cells, { B.armorShare(m, L, true), "%", 0.21, 0.27 })
			elseif (kind.mresMul or 1) == 1 then
				table.insert(cells, { B.armorShare(m, L, true), "%", 0.12, 0.17 })
			else
				table.insert(cells, { B.armorShare(m, L, true), "%" })
			end
		end
		table.insert(cells, { kind.dodge or 0, "1" })
		tb.row(entry.id, cells)
	end
	for _, def in Bosses.list do
		local m = B.monster(B.bossKind(def), def.level, "boss")
		local cells: { { any } } = {}
		for _, L in B.ITEM_LEVELS do
			table.insert(cells, { if L == def.level then B.armorShare(m, L, false) else 0 / 0, "%" })
		end
		for _, L in B.ITEM_LEVELS do
			table.insert(cells, { if L == def.level then B.armorShare(m, L, true) else 0 / 0, "%" })
		end
		table.insert(cells, { m.dodge or 0, "1" })
		tb.row(`boss {def.id} (L{def.level})`, cells)
	end
	for _, c in B.CLASSES do
		tb.section(
			`Walka 1 na 1 z obroną rodzin, {CLASS_PL[c]}`,
			{
				"poziom · rodzaj",
				"s",
				"HP",
				"udział obrony",
				"udział uniku",
				"s bez kompensaty",
				"HP bez kompensaty",
			},
			"Zwykły zestaw, potwór poziomu gracza z cechą obrony (to samo życie i atak). Udział obrony: `Damage.reduction` obrony liczonej przeciw graczowi (pancerz albo odporność według rodzaju ataku, po przebiciu z linii); udział uniku: część DPS utracona przez unik potwora (tylko ataki podstawowe, `FightSim`); bez kompensaty: życie bez `Combat.monsterHpComp` (ile oddaje kompensata S66)."
		)
		for _, L in B.ITEM_LEVELS do
			for _, r in B.defenceAt(c, L) do
				tb.row(`{L} · {r.id}`, {
					{ r.seconds, "s" },
					{ r.hpLost, "%" },
					{ r.defenceShare, "%" },
					{ r.dodgeShare, "%" },
					{ r.secondsNoComp, "s" },
					{ r.hpLostNoComp, "%" },
				})
			end
		end
	end
	tb.section(
		"Przeciw obronie: zysk DPS",
		{ "poziom · źródło", "zwykły", "opancerzony / odporny" },
		"Zysk obrażeń przy stałym niszczeniu albo przebiciu (`Damage.reduction`): Niszczenie pancerza na pełnych stosach (`Traits.armorBreakCap`), Bełt przeciwpancerny (limit `pierce` z `Data/Stats`), linie `pierce` / `magicPierce` ze środka rzutu Legendarnego; opancerzony = nieumarły `armored`, odporny = nieumarły `warded`. STATY 7: niszczenie 50% na opancerzonym ok. +17%, przebicie 20% ok. +6%."
	)
	for _, L in B.ITEM_LEVELS do
		for _, r in B.vsDefence(L) do
			tb.row(`{L} · {r.label}`, { { r.generic, "%" }, { r.defended, "%" } })
		end
	end
	flush()
	return out
end

-- Items fixture (S84 K1) ------------------------------------------------------------------------------------------

BalanceTables.ITEMS_FIXTURE_PATH = "tests/fixtures/balance_items.json"
-- Modules the S84 model reads (dataHash): a change in any of them may change the tables (S87 and later).
BalanceTables.ITEM_MODEL_MODULES = {
	"ItemTraits",
	"Families",
	"Luck",
	"Recipes",
	"LootTables",
	"Rarities",
	"Bonuses",
	"Combat",
	"BuffCategories",
	"Stats",
	"Items/Bases",
	"Blessings",
	"GuildSkills",
	"Shops",
	"Paths/Cleric",
	"Monsters",
	"Bosses",
	"Areas/Caves",
	"AreaProfiles",
	"QuestBudget", -- S98: the monster EXP multiplier moves the kills of a level (Balance.levelIncome)
	"Quests/Boss", -- S98: the boss quests pay EXP and gold in the band (Balance.levelIncome)
	"Quests/Contracts", -- S99: the hunting contracts pay EXP and gold in the band (Balance.levelIncome)
	"Config",
}

-- FNV-1a 32 bit of a text (exact in doubles: the product is split into a shift and a small multiple).
function BalanceTables.fnv1a(text: string): number
	local hash = 2166136261
	for i = 1, #text do
		hash = bit32.bxor(hash, string.byte(text, i))
		hash = (bit32.lshift(hash, 24) + hash * 403) % 4294967296
	end
	return hash
end

-- dataHash of the items fixture: per module, FNV-1a of the sorted "key=%.10g" lines of its Balance.dataDump part
-- (the entries of tools/balance_reasons.luau, Config with its CONFIG_KEYS and Boss).
function BalanceTables.itemDataHash(): { [string]: string }
	local Reasons = (require :: any)("../tools/balance_reasons")
	local entries = {}
	for _, name in BalanceTables.ITEM_MODEL_MODULES do
		if name ~= "Config" then
			local path = `Data/{name}`
			local found: any = { path = path }
			for _, entry in Reasons.BALANCE_MODULES do
				if entry.path == path then
					found = entry
				end
			end
			table.insert(entries, found)
		end
	end
	local config = table.clone(Reasons.CONFIG_KEYS)
	table.insert(config, "Boss")
	local skipped = B.skippedFunctions
	local dump = B.dataDump({ BALANCE_MODULES = entries, CONFIG_KEYS = config, NOT_BALANCE = {}, reasons = {} })
	B.skippedFunctions = skipped
	local lines: { [string]: { string } } = {}
	for key, v in dump do
		local module = string.match(key, "^([^:]+):") :: string
		lines[module] = lines[module] or {}
		table.insert(lines[module], `{key}={string.format("%.10g", v)}`)
	end
	local out: { [string]: string } = {}
	for _, name in BalanceTables.ITEM_MODEL_MODULES do
		local list = lines[name] or {}
		table.sort(list)
		out[name] = string.format("%08x", BalanceTables.fnv1a(table.concat(list, "\n")))
	end
	return out
end

export type ItemsFixtureReport = {
	found: boolean,
	sameData: boolean, -- every dataHash equal to the fixture's
	changedModules: { string },
	count: number,
	diffs: { FixtureDiff }, -- relative difference above the tolerance, biggest first
	missing: { string },
	added: { string },
}

function BalanceTables.readItemsFixture(): any?
	if not fs.isFile(BalanceTables.ITEMS_FIXTURE_PATH) then
		return nil
	end
	return serde.decode("json", fs.readFile(BalanceTables.ITEMS_FIXTURE_PATH))
end

-- The S84 tables against tests/fixtures/balance_items.json.
function BalanceTables.itemsFixtureDiff(now: { [string]: number }?, tolerance: number?): ItemsFixtureReport
	local file = BalanceTables.readItemsFixture()
	local before: { [string]: number } = if file then file.values or {} else {}
	local values = now or BalanceTables.values(BalanceTables.tablesItems())
	local tol = tolerance
		or (if file and file.meta then file.meta.tolerance else nil)
		or BalanceTables.FIXTURE_TOLERANCE
	local hash = BalanceTables.itemDataHash()
	local changed: { string } = {}
	for _, name in BalanceTables.ITEM_MODEL_MODULES do
		if not file or not file.dataHash or file.dataHash[name] ~= hash[name] then
			table.insert(changed, name)
		end
	end
	local diffs: { FixtureDiff } = {}
	local missing: { string } = {}
	local added: { string } = {}
	local count = 0
	for key, b in before do
		count += 1
		local a = values[key]
		if a == nil then
			table.insert(missing, key)
		else
			local rel = BalanceTables.relative(a, b)
			if rel > tol then
				table.insert(diffs, { key = key, before = b, after = a, rel = rel, allowed = false })
			end
		end
	end
	for key in values do
		if before[key] == nil then
			table.insert(added, key)
		end
	end
	table.sort(diffs, function(x, y)
		if x.rel ~= y.rel then
			return x.rel > y.rel
		end
		return x.key < y.key
	end)
	table.sort(missing)
	table.sort(added)
	return {
		found = file ~= nil,
		sameData = file ~= nil and #changed == 0,
		changedModules = changed,
		count = count,
		diffs = diffs,
		missing = missing,
		added = added,
	}
end

return BalanceTables
