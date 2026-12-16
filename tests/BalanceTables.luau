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
	Warrior = { "berserker.fury", "guardian.defender", "guardian.loner", "standard.commander" },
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
	for _, key in { "guardian.loner", "standard.commander", "healer.solo", "fortune.plunder", "scout.partyHunter" } do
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
			{ "standard.commander", false },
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
	-- Łowca A P6a (2026-12-15): the Hunter's tree in the Drzewka 2.0 model
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|T-SK2"] = {
		before = 1.763306952,
		after = 2.216857897,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|T-SK3"] = {
		before = 1.49893512,
		after = 1.242572411,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|T-SK2"] = {
		before = 2.410609743,
		after = 2.78070682,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|R1"] = {
		before = 1.687719843,
		after = 1.915400178,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|grupa 3 × 8 s"] = {
		before = 559.147444958,
		after = 486.825493296,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|DPS 1 cel 60 s"] = {
		before = 88.412805385,
		after = 99.040629345,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|T-SK3"] = {
		before = 1.400706255,
		after = 1.239127637,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|T-SK2"] = {
		before = 2.437489359,
		after = 2.701497217,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|T-SK3"] = {
		before = 1.373364227,
		after = 1.228174878,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|T-SK2"] = {
		before = 1.708409977,
		after = 1.888556766,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|DPS 1 cel 60 s"] = {
		before = 200.512998694,
		after = 179.558364327,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|grupa 3 × 8 s"] = {
		before = 129.386749523,
		after = 142.039052492,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|R1"] = {
		before = 1.673060604,
		after = 1.812900694,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|DPS 1 cel 60 s"] = {
		before = 91.409953858,
		after = 98.85389096,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|R1"] = {
		before = 2.148387459,
		after = 1.974692167,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|DPS 1 cel 60 s"] = {
		before = 104.690154586,
		after = 112.112043029,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|T-SK2"] = {
		before = 2.340537379,
		after = 2.499106067,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|T-SK2"] = {
		before = 2.140504206,
		after = 2.013774979,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|DPS 1 cel 60 s"] = {
		before = 332.874832387,
		after = 313.216458982,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|grupa 3 × 8 s"] = {
		before = 154.00609575,
		after = 145.013645596,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|T-SK3"] = {
		before = 1.43108015,
		after = 1.353391221,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|T-SK3"] = {
		before = 1.269557279,
		after = 1.202910285,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|T-SK3"] = {
		before = 1.277566028,
		after = 1.343205406,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|DPS 1 cel 60 s"] = {
		before = 382.079137709,
		after = 362.886745092,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|T-SK3"] = {
		before = 1.266473132,
		after = 1.203651004,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|grupa 3 × 8 s"] = {
		before = 314.337288069,
		after = 329.228805057,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|grupa 3 × 8 s"] = {
		before = 133.578903359,
		after = 139.3712359,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|T-SK2"] = {
		before = 2.261320327,
		after = 2.350514053,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|DPS 1 cel 60 s"] = {
		before = 338.15394055,
		after = 324.960765187,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|DPS 1 cel 60 s"] = {
		before = 392.453060559,
		after = 378.539564404,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 15|grupa 3 × 8 s"] = {
		before = 312.434067574,
		after = 301.696985884,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|R1"] = {
		before = 2.151118617,
		after = 2.223044578,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|grupa 3 × 8 s"] = {
		before = 647.422269468,
		after = 628.483709629,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|para HP"] = {
		before = 1.555760279,
		after = 1.597950866,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|para HP"] = {
		before = 1.555760279,
		after = 1.597950866,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|DPS 1 cel 60 s"] = {
		before = 237.851260577,
		after = 231.498080714,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.624389543,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.624389543,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.624389543,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.624389543,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|para HP"] = {
		before = 1.64639965,
		after = 1.690268463,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|para HP"] = {
		before = 1.64639965,
		after = 1.690268463,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.659950654,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.659950654,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.659950654,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.659950654,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|DPS 1 cel 60 s"] = {
		before = 206.659326029,
		after = 201.271168249,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|R1"] = {
		before = 2.111703641,
		after = 2.05766496,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|DPS 1 cel 60 s"] = {
		before = 393.371793234,
		after = 383.42400785,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|grupa 3 × 8 s"] = {
		before = 576.521049305,
		after = 561.94169266,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|grupa 3 × 8 s"] = {
		before = 609.32692833,
		after = 593.917959981,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|grupa 3 × 8 s"] = {
		before = 544.504916923,
		after = 530.993834725,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|grupa 3 × 8 s"] = {
		before = 364.196110284,
		after = 355.486198432,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|DPS 1 cel 60 s"] = {
		before = 229.358844864,
		after = 224.191072204,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|DPS 1 cel 60 s"] = {
		before = 223.584506226,
		after = 218.546837419,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|grupa 3 × 8 s"] = {
		before = 334.223907584,
		after = 326.693379721,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|grupa 3 × 8 s"] = {
		before = 339.372588685,
		after = 331.726053902,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|DPS 1 cel 60 s"] = {
		before = 101.805976662,
		after = 99.524978905,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|DPS 1 cel 60 s"] = {
		before = 115.619089506,
		after = 113.028604228,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|grupa 3 × 8 s"] = {
		before = 149.133920431,
		after = 145.792523893,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|grupa 3 × 8 s"] = {
		before = 149.133920431,
		after = 145.792523893,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|1 na 1 s"] = {
		before = 5.853840953,
		after = 5.976943384,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|1 na 1 s"] = {
		before = 5.853840953,
		after = 5.976943384,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|R1"] = {
		before = 2.121599411,
		after = 2.163149653,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|1 na 1 s"] = {
		before = 5.995233454,
		after = 6.103447061,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|1 na 1 s"] = {
		before = 6.154241243,
		after = 6.264709507,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|1 na 1 s"] = {
		before = 6.154241243,
		after = 6.264709507,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|1 na 1 s"] = {
		before = 6.154241243,
		after = 6.264709507,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 20.890474464,
		after = 21.265457235,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 20.890474464,
		after = 21.265457235,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter trapper.poacher|pojedyncza s"] = {
		before = 20.890474464,
		after = 21.265457235,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|pojedyncza s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|Elita s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|Elita s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|Elita s"] = {
		before = 21.99182591,
		after = 22.386577874,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 22.225143857,
		after = 22.622968627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 22.225143857,
		after = 22.622968627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|pojedyncza s"] = {
		before = 22.225143857,
		after = 22.622968627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 21.89215578,
		after = 22.28291899,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.044698891,
		after = 23.456034376,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 22.894799502,
		after = 23.302305024,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|Elita s"] = {
		before = 23.285087334,
		after = 23.699539606,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|1 na 1 s"] = {
		before = 6.325130461,
		after = 6.437711731,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.138846211,
		after = 24.567274595,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.026806017,
		after = 24.452028627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.448779009,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 25.442531696,
		after = 25.891517549,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 24.988613855,
		after = 25.429589394,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 26.930939968,
		after = 27.403446712,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|pojedyncza s"] = {
		before = 28.754727669,
		after = 29.259233,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|Elita s"] = {
		before = 26.930939968,
		after = 27.403446712,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|1 na 1 s"] = {
		before = 6.75115709,
		after = 6.869606994,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|grupa 3 × 8 s"] = {
		before = 149.701862537,
		after = 147.133938801,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|DPS 1 cel 60 s"] = {
		before = 117.755045601,
		after = 115.735124328,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|R1"] = {
		before = 1.842807607,
		after = 1.873936711,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|para HP"] = {
		before = 1.571480242,
		after = 1.597950866,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.662344782,
		after = 1.690268463,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.630739162,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.630739162,
		after = 0.64103892,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.666383133,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.666383133,
		after = 0.677249314,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|grupa 3 × 8 s"] = {
		before = 314.646624737,
		after = 309.855136668,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|R1"] = {
		before = 2.115553698,
		after = 2.085961965,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 23.009457385,
		after = 23.302305024,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|pojedyncza s"] = {
		before = 23.009457385,
		after = 23.302305024,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|Elita s"] = {
		before = 23.40169979,
		after = 23.699539606,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|Elita s"] = {
		before = 23.40169979,
		after = 23.699539606,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|1 na 1 s"] = {
		before = 6.356806916,
		after = 6.437711731,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|1 na 1 s"] = {
		before = 6.356806916,
		after = 6.437711731,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.259885861,
		after = 24.567274595,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.259885861,
		after = 24.567274595,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|EHP"] = {
		before = 35.47937527,
		after = 35.083145451,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|EHP"] = {
		before = 35.47937527,
		after = 35.083145451,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|maks. HP"] = {
		before = 1123,
		after = 1112,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|maks. HP"] = {
		before = 921,
		after = 912,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|maks. HP"] = {
		before = 921,
		after = 912,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|maks. HP"] = {
		before = 644,
		after = 638,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|maks. HP"] = {
		before = 1183,
		after = 1172,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|maks. HP"] = {
		before = 1183,
		after = 1172,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|maks. HP"] = {
		before = 884,
		after = 876,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|maks. HP"] = {
		before = 668,
		after = 662,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|maks. HP"] = {
		before = 668,
		after = 662,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|grupa 3 × 8 s"] = {
		before = 323.625977415,
		after = 326.082783914,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.269281519,
		after = 24.452028627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.269281519,
		after = 24.452028627,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 24.69551301,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|pojedyncza s"] = {
		before = 24.69551301,
		after = 24.88146963,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 25.699618835,
		after = 25.891517549,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|pojedyncza s"] = {
		before = 25.699618835,
		after = 25.891517549,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|pojedyncza s"] = {
		before = 25.241114327,
		after = 25.429589394,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|pojedyncza s"] = {
		before = 25.241114327,
		after = 25.429589394,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 15|T-SK3"] = {
		before = 1.374831156,
		after = 1.365331012,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|fazy tarczy s"] = {
		before = 36.488900072,
		after = 36.72467089,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|3 graczy HP"] = {
		before = 0.830485532,
		after = 0.835416254,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter base|T-SK2"] = {
		before = 2.639189549,
		after = 2.654817979,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|fazy tarczy s"] = {
		before = 29.855724806,
		after = 30.363805863377323,
		why = "Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień, Leczenie +12 %",
	},
	["Grimrok w modelu S83 / S87 (S91)|2|walka min"] = {
		before = 9.524335693,
		after = 9.772786176,
		why = "2026-12-15 dungeon audit: the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap)",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|walka min"] = {
		before = 9.497986837,
		after = 9.745748466,
		why = "2026-12-15 dungeon audit: the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap)",
	},
	-- lochy-R01 (owner 2026-12-15, Grimrok P6): a shorter shield solo (4 goblins)
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|fazy tarczy s"] = {
		before = 129.9929034,
		after = 64.99645171,
		why = "lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty)",
	},
	-- lochy-R01 (owner 2026-12-15, Grimrok P6): a shorter shield solo (4 goblins)
	["Grimrok w modelu S83 / S87 (S91)|1|fazy tarczy s"] = {
		before = 129.9929034,
		after = 64.99645171,
		why = "lochy-R01 (owner 2026-12-15): Grimrok's shield waves 4 goblins solo, 8 from two (Data/Bosses Summon.byParty)",
	},
	["1 na 1 z potworem na poziomie gracza|10|Kapłan HP"] = {
		before = 0.1156774216,
		after = 0.1107386386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|10|Mag HP"] = {
		before = 0.1743053677,
		after = 0.1852013262,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|10|Wojownik HP"] = {
		before = 0.1466069661,
		after = 0.1400915722,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|10|Łowca HP"] = {
		before = 0.1655336439,
		after = 0.1712317175,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|11|Kapłan HP"] = {
		before = 0.1155945457,
		after = 0.110109322,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|11|Mag HP"] = {
		before = 0.175930551,
		after = 0.1866473073,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|11|Wojownik HP"] = {
		before = 0.1472711909,
		after = 0.1401718287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|11|Łowca HP"] = {
		before = 0.1623656649,
		after = 0.1677523703,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|12|Kapłan HP"] = {
		before = 0.1161617033,
		after = 0.1102970005,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|12|Mag HP"] = {
		before = 0.1775726614,
		after = 0.1886864115,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|12|Wojownik HP"] = {
		before = 0.1480540752,
		after = 0.1404327383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|12|Łowca HP"] = {
		before = 0.1632908644,
		after = 0.1683057319,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|13|Kapłan HP"] = {
		before = 0.1162011706,
		after = 0.1100164646,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|13|Mag HP"] = {
		before = 0.1777872675,
		after = 0.188406303,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|13|Wojownik HP"] = {
		before = 0.1485227821,
		after = 0.1405892544,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|13|Łowca HP"] = {
		before = 0.1600596152,
		after = 0.1646264552,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|14|Kapłan HP"] = {
		before = 0.1162880049,
		after = 0.1098233591,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|14|Mag HP"] = {
		before = 0.178694208,
		after = 0.1896441809,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|14|Wojownik HP"] = {
		before = 0.1486100351,
		after = 0.1402858652,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|14|Łowca HP"] = {
		before = 0.1603489386,
		after = 0.1648097367,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|15|Kapłan HP"] = {
		before = 0.1132445224,
		after = 0.1066071683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|15|Mag HP"] = {
		before = 0.1747568076,
		after = 0.1850262269,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|15|Wojownik HP"] = {
		before = 0.1450886021,
		after = 0.1366279949,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|15|Łowca HP"] = {
		before = 0.1568627864,
		after = 0.1611258975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|16|Kapłan HP"] = {
		before = 0.1132060166,
		after = 0.1063606813,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|16|Mag HP"] = {
		before = 0.1751792072,
		after = 0.1855100142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|16|Wojownik HP"] = {
		before = 0.1449040413,
		after = 0.1361529807,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|16|Łowca HP"] = {
		before = 0.15682539,
		after = 0.1609969854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|17|Kapłan HP"] = {
		before = 0.1128891104,
		after = 0.1058667585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|17|Mag HP"] = {
		before = 0.1749042917,
		after = 0.1850472999,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|17|Wojownik HP"] = {
		before = 0.1445898229,
		after = 0.135693624,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|17|Łowca HP"] = {
		before = 0.1532439827,
		after = 0.1570794738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|18|Kapłan HP"] = {
		before = 0.1129793501,
		after = 0.1058633502,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|18|Mag HP"] = {
		before = 0.174849052,
		after = 0.1850286062,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|18|Wojownik HP"] = {
		before = 0.1446706054,
		after = 0.1356210347,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|18|Łowca HP"] = {
		before = 0.1528293132,
		after = 0.156588826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|19|Kapłan HP"] = {
		before = 0.1124916173,
		after = 0.1051599562,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|19|Mag HP"] = {
		before = 0.174347243,
		after = 0.1843467543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|19|Wojownik HP"] = {
		before = 0.1439972695,
		after = 0.1347566936,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|19|Łowca HP"] = {
		before = 0.1497432447,
		after = 0.1533674571,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|1|Mag HP"] = {
		before = 0.07775308357,
		after = 0.08191862699,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|1|Wojownik HP"] = {
		before = 0.06573229075,
		after = 0.06510784217,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|1|Łowca HP"] = {
		before = 0.07589579592,
		after = 0.07840368828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|20|Kapłan HP"] = {
		before = 0.1102713103,
		after = 0.1029467659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|20|Mag HP"] = {
		before = 0.1712785634,
		after = 0.1811403915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|20|Wojownik HP"] = {
		before = 0.1411948537,
		after = 0.1319283114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|20|Łowca HP"] = {
		before = 0.1488287634,
		after = 0.152241761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|2|Kapłan HP"] = {
		before = 0.09405283318,
		after = 0.09493022845,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|2|Mag HP"] = {
		before = 0.1150500337,
		after = 0.122642054,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|2|Łowca HP"] = {
		before = 0.1140278277,
		after = 0.1194626793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|3|Kapłan HP"] = {
		before = 0.1237767064,
		after = 0.1257262228,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|3|Mag HP"] = {
		before = 0.1586476205,
		after = 0.1706562463,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|3|Wojownik HP"] = {
		before = 0.1418687302,
		after = 0.1432849557,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|3|Łowca HP"] = {
		before = 0.15901382,
		after = 0.1684151748,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|4|Mag HP"] = {
		before = 0.1657714532,
		after = 0.1780691773,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|4|Łowca HP"] = {
		before = 0.1570765734,
		after = 0.1655209296,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|5|Kapłan HP"] = {
		before = 0.1151638887,
		after = 0.1137508665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|5|Mag HP"] = {
		before = 0.1614996389,
		after = 0.1728449969,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|5|Wojownik HP"] = {
		before = 0.1398330633,
		after = 0.137596053,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|5|Łowca HP"] = {
		before = 0.1643162204,
		after = 0.1720592748,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|6|Kapłan HP"] = {
		before = 0.1173527334,
		after = 0.1151145858,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|6|Mag HP"] = {
		before = 0.1673844737,
		after = 0.1786213956,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|6|Wojownik HP"] = {
		before = 0.143982184,
		after = 0.1406627171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|6|Łowca HP"] = {
		before = 0.1627722508,
		after = 0.1699374737,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|7|Kapłan HP"] = {
		before = 0.117628585,
		after = 0.114346771,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|7|Mag HP"] = {
		before = 0.1721578834,
		after = 0.1836560332,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|7|Wojownik HP"] = {
		before = 0.1467158428,
		after = 0.1422646006,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|7|Łowca HP"] = {
		before = 0.1606867733,
		after = 0.1670264113,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|8|Kapłan HP"] = {
		before = 0.1191087311,
		after = 0.1152721429,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|8|Mag HP"] = {
		before = 0.1758387127,
		after = 0.1871727966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|8|Wojownik HP"] = {
		before = 0.1492206408,
		after = 0.144007924,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|8|Łowca HP"] = {
		before = 0.1653997203,
		after = 0.1716031816,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|9|Kapłan HP"] = {
		before = 0.1193797927,
		after = 0.1149331575,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|9|Mag HP"] = {
		before = 0.1782048094,
		after = 0.1896754163,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|9|Wojownik HP"] = {
		before = 0.150923073,
		after = 0.1450663724,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["1 na 1 z potworem na poziomie gracza|9|Łowca HP"] = {
		before = 0.163152721,
		after = 0.1690005442,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Warrior axe2h|moc / domyślny zestaw"] = {
		before = 0.9731912215,
		after = 0.9628387224,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Warrior hammer2h|moc / domyślny zestaw"] = {
		before = 0.9783122793,
		after = 0.967905304,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Warrior spear2h|moc / domyślny zestaw"] = {
		before = 0.9731912215,
		after = 0.9628387224,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Broń dwuręczna vs jednoręczna + druga ręka (moc, poziom 20)|Warrior sword2h|moc / domyślny zestaw"] = {
		before = 0.976739429,
		after = 0.9663491851,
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
	["Drop: poziom przedmiotów i rzadkości|10|Unikatowe do klasy/poziom"] = {
		before = 0.5047823277,
		after = 0.5572850382,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|10|zabicia (grind + questy)"] = {
		before = 9.897692701,
		after = 10.92715761,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|15|Unikatowe do klasy/poziom"] = {
		before = 0.8899157903,
		after = 1.004440955,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|15|zabicia (grind + questy)"] = {
		before = 17.44932922,
		after = 19.69492068,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|18|Unikatowe do klasy/poziom"] = {
		before = 1.161937798,
		after = 1.324613024,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|18|zabicia (grind + questy)"] = {
		before = 22.78309408,
		after = 25.9728044,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|2|Unikatowe do klasy/poziom"] = {
		before = 0.07201092668,
		after = 0.07501740305,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|2|zabicia (grind + questy)"] = {
		before = 1.411978955,
		after = 1.470929472,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|5|Unikatowe do klasy/poziom"] = {
		before = 0.2231985964,
		after = 0.2370076966,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|5|zabicia (grind + questy)"] = {
		before = 4.376443066,
		after = 4.647209736,
		why = "start-R02: the arrival quest's 3 raid goblins (kills 1-20); Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|10|Heroiczne do klasy/h (Elity)"] = {
		before = 0.9382789353,
		after = 0.9588741033,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|15|Heroiczne do klasy/h (Elity)"] = {
		before = 1.051545271,
		after = 1.08935482,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|18|Heroiczne do klasy/h (Elity)"] = {
		before = 1.094544849,
		after = 1.138962458,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|1|Heroiczne do klasy/h (Elity)"] = {
		before = 1.047140357,
		after = 1.027944446,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|2|Heroiczne do klasy/h (Elity)"] = {
		before = 0.7942252261,
		after = 0.7760073398,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Drop: poziom przedmiotów i rzadkości|5|Heroiczne do klasy/h (Elity)"] = {
		before = 0.7815203367,
		after = 0.7775840452,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|bandit 12|2 graczy HP"] = {
		before = 1.352851371,
		after = 1.297432688,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|bandit 12|3 graczy HP"] = {
		before = 0.8975272746,
		after = 0.8607821975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|bandit 12|solo HP"] = {
		before = 2.976319187,
		after = 2.854319363,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|goblinScout 16|2 graczy HP"] = {
		before = 1.282593599,
		after = 1.219198071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|goblinScout 16|3 graczy HP"] = {
		before = 0.8446240311,
		after = 0.8029014484,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II (drużyna Wojownik + Mag + Łowca, obrażenia na Wojownika)|goblinScout 16|solo HP"] = {
		before = 2.841626187,
		after = 2.70108186,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|2 graczy HP"] = {
		before = 1.324751933,
		after = 1.266764577,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|3 graczy HP"] = {
		before = 0.8747315094,
		after = 0.841370447,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|4 graczy HP"] = {
		before = 0.7172019267,
		after = 0.6966521319,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 13 z węzłami|solo HP"] = {
		before = 2.920714246,
		after = 2.792789446,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.191608983,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|3 graczy HP"] = {
		before = 0.8214145065,
		after = 0.785495585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|4 graczy HP"] = {
		before = 0.6776434079,
		after = 0.6544538395,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow goblinScout 16 z węzłami|solo HP"] = {
		before = 2.784651274,
		after = 2.646835962,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.192859022,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|3 graczy HP"] = {
		before = 0.8266900937,
		after = 0.797367838,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|4 graczy HP"] = {
		before = 0.6738562797,
		after = 0.6565353109,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 12 z węzłami|solo HP"] = {
		before = 2.784689047,
		after = 2.670358893,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.085675616,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|3 graczy HP"] = {
		before = 0.7535008429,
		after = 0.721505536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|4 graczy HP"] = {
		before = 0.6196180915,
		after = 0.5990511701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_burrow koboldMiner 15 z węzłami|solo HP"] = {
		before = 2.566150112,
		after = 2.442647865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.179775424,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|3 graczy HP"] = {
		before = 0.8062829721,
		after = 0.777847316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|4 graczy HP"] = {
		before = 0.6653157714,
		after = 0.6481560498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave caveSpider 16 z węzłami|solo HP"] = {
		before = 2.731231687,
		after = 2.620005245,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|2 graczy HP"] = {
		before = 1.327155612,
		after = 1.272756459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|3 graczy HP"] = {
		before = 0.8753602115,
		after = 0.844420749,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|4 graczy HP"] = {
		before = 0.7158109719,
		after = 0.6974011785,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 12 z węzłami|solo HP"] = {
		before = 2.919752018,
		after = 2.799996606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.372969996,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|3 graczy HP"] = {
		before = 0.9420791888,
		after = 0.917875812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|4 graczy HP"] = {
		before = 0.7642189385,
		after = 0.7523195543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout bandit 9 z węzłami|solo HP"] = {
		before = 3.097058585,
		after = 3.000192497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.21645587,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|3 graczy HP"] = {
		before = 0.8291506551,
		after = 0.807707311,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|4 graczy HP"] = {
		before = 0.6778897382,
		after = 0.6669042682,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II jaskiń Łąk (S91)|meadows_hideout carrionCrow 11 z węzłami|solo HP"] = {
		before = 2.75234678,
		after = 2.666230023,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.37292189,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|3 graczy HP"] = {
		before = 0.949233449,
		after = 0.921032974,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|4 graczy HP"] = {
		before = 0.7691883699,
		after = 0.7541335293,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_poacherspen boar 10 z węzłami|solo HP"] = {
		before = 3.147549106,
		after = 3.036577429,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8 z węzłami|2 graczy HP"] = {
		before = 1.400957597,
		after = 1.370655135,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8 z węzłami|3 graczy HP"] = {
		before = 0.9400423952,
		after = 0.924809515,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8 z węzłami|4 graczy HP"] = {
		before = 0.7569214611,
		after = 0.7526407966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elita II kryjówek Łąk (S134i)|meadows_snarecamp swampToad 8 z węzłami|solo HP"] = {
		before = 3.056082042,
		after = 2.990212565,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Elity solo (poziom spawnera = poziom gracza, +2)|Warrior 10|HP"] = {
		before = 0.7284367806,
		after = 0.7087358955,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Warrior 15|HP"] = {
		before = 0.6411702112,
		after = 0.6127636853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity solo (poziom spawnera = poziom gracza, +2)|Warrior 18|HP"] = {
		before = 0.6124065897,
		after = 0.5817427765,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|para HP"] = {
		before = 1.511414558,
		after = 1.4988323506032581,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5945026413,
		after = 0.5889821094269789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.8237306204,
		after = 0.8164446697210488,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|para HP"] = {
		before = 1.55215897,
		after = 1.498832351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.6102571709,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.8457326207,
		after = 0.8164446697,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|para HP"] = {
		before = 1.463843556,
		after = 1.4988323506032581,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5761084932,
		after = 0.5889821094269789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7980422589,
		after = 0.8164446697210488,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|para HP"] = {
		before = 1.555819084,
		after = 1.498832351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|pojedyncza HP"] = {
		before = 0.611672417,
		after = 0.5889821094,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric|spotkanie HP"] = {
		before = 0.8477090837,
		after = 0.8164446697,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|para HP"] = {
		before = 1.918748689,
		after = 2.026023142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7654015066,
		after = 0.808059375,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 1.053738302,
		after = 1.112550316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|para HP"] = {
		before = 1.93717448,
		after = 2.026023142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7725740901,
		after = 0.808059375,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 1.063724188,
		after = 1.112550316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|para HP"] = {
		before = 1.918637322,
		after = 2.026023142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7651345603,
		after = 0.808059375,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter trapper.poacher|spotkanie HP"] = {
		before = 1.053510251,
		after = 1.112550316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|para HP"] = {
		before = 1.951061492,
		after = 2.026023142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|pojedyncza HP"] = {
		before = 0.7779798687,
		after = 0.8080593746,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Hunter|spotkanie HP"] = {
		before = 1.071250274,
		after = 1.112550316,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|para HP"] = {
		before = 2.07460738,
		after = 2.213960855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.8282808506,
		after = 0.884236436,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.139862483,
		after = 1.216667541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|para HP"] = {
		before = 2.07460738,
		after = 2.213960855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.8282808506,
		after = 0.884236436,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.139862483,
		after = 1.216667541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|para HP"] = {
		before = 2.137871364,
		after = 2.281377757,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|pojedyncza HP"] = {
		before = 0.8536836851,
		after = 0.9113068209,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Mage|spotkanie HP"] = {
		before = 1.174730605,
		after = 1.253824555,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior berserker.fury|para HP"] = {
		before = 1.856585887,
		after = 1.786414417,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.7362797433,
		after = 0.7082250498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior berserker.fury|spotkanie HP"] = {
		before = 1.016356279,
		after = 0.9777723915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.defender|para HP"] = {
		before = 1.856585887,
		after = 1.786414417,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.7362797433,
		after = 0.7082250498,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior guardian.defender|spotkanie HP"] = {
		before = 1.016356279,
		after = 0.9777723915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior standard.commander|para HP"] = {
		before = 1.866047313,
		after = 1.78802236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.7400624403,
		after = 0.7088679088,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior standard.commander|spotkanie HP"] = {
		before = 1.021558659,
		after = 0.9786565216,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior|para HP"] = {
		before = 1.894533163,
		after = 1.822972158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior|pojedyncza HP"] = {
		before = 0.7514511396,
		after = 0.7228409077,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Warrior|spotkanie HP"] = {
		before = 1.037221645,
		after = 0.9978737203,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|para HP"] = {
		before = 1.456995675,
		after = 1.4655250890937168,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7941894434,
		after = 0.7982693666158214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|para HP"] = {
		before = 1.522279175,
		after = 1.465525089,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5984927217,
		after = 0.5758507925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.829439335,
		after = 0.7982693666,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|para HP"] = {
		before = 1.435844418,
		after = 1.4655250890937168,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5650769278,
		after = 0.5758507924565229,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7827688002,
		after = 0.7982693666158214,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|para HP"] = {
		before = 1.525867859,
		after = 1.465525089,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|pojedyncza HP"] = {
		before = 0.5998801116,
		after = 0.5758507925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric|spotkanie HP"] = {
		before = 0.8313770484,
		after = 0.7982693666,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|para HP"] = {
		before = 1.865930165,
		after = 1.986160793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7444770161,
		after = 0.792351984,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 1.024840303,
		after = 1.090804187,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|para HP"] = {
		before = 1.892000325,
		after = 1.986160793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.754834735,
		after = 0.792351984,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 1.039126132,
		after = 1.090804187,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|para HP"] = {
		before = 1.874827581,
		after = 1.986160793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7479400923,
		after = 0.792351984,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter trapper.poacher|spotkanie HP"] = {
		before = 1.029661964,
		after = 1.090804187,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|para HP"] = {
		before = 1.914803177,
		after = 1.986160793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|pojedyncza HP"] = {
		before = 0.7637107302,
		after = 0.7923519844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Hunter|spotkanie HP"] = {
		before = 1.051483842,
		after = 1.090804187,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|para HP"] = {
		before = 2.041583507,
		after = 2.180844953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.8153891726,
		after = 0.8713274506,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.121937756,
		after = 1.198706826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|para HP"] = {
		before = 2.041583507,
		after = 2.180844953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.8153891726,
		after = 0.8713274506,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.121937756,
		after = 1.198706826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|para HP"] = {
		before = 2.103993232,
		after = 2.247415005,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|pojedyncza HP"] = {
		before = 0.8404577947,
		after = 0.8980671848,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Mage|spotkanie HP"] = {
		before = 1.156341654,
		after = 1.23540414,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior berserker.fury|para HP"] = {
		before = 1.821739927,
		after = 1.747114083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.722566864,
		after = 0.6927252321,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.9973601297,
		after = 0.9563224448,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.defender|para HP"] = {
		before = 1.812498286,
		after = 1.730876331,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.7188712857,
		after = 0.6862320255,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.9922780357,
		after = 0.9473931018,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.loner|para HP"] = {
		before = 1.821739927,
		after = 1.747114083,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.722566864,
		after = 0.6927252321,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.9973601297,
		after = 0.9563224448,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior standard.commander|para HP"] = {
		before = 1.829873838,
		after = 1.747494119,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.7258194795,
		after = 0.6928772023,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior standard.commander|spotkanie HP"] = {
		before = 1.001833069,
		after = 0.9565314315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior|para HP"] = {
		before = 1.856989881,
		after = 1.780965426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior|pojedyncza HP"] = {
		before = 0.7366627332,
		after = 0.7062618205,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Warrior|spotkanie HP"] = {
		before = 1.01674452,
		after = 0.9749377219,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|para HP"] = {
		before = 1.347890149,
		after = 1.370599132479017,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5305057842,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7348518754,
		after = 0.7465260715464304,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|para HP"] = {
		before = 1.432304591,
		after = 1.370599132,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.563124275,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.780419354,
		after = 0.7465260715,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|para HP"] = {
		before = 1.351057747,
		after = 1.370599132479017,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5317297724,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7365617661,
		after = 0.7465260715464304,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|para HP"] = {
		before = 1.435677878,
		after = 1.370599132,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|pojedyncza HP"] = {
		before = 0.564427743,
		after = 0.5385017179,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric|spotkanie HP"] = {
		before = 0.7822402766,
		after = 0.7465260715,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|para HP"] = {
		before = 1.755948554,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9649571918,
		after = 1.025665139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.772948912,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7081267828,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.974332315,
		after = 1.025665139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|para HP"] = {
		before = 1.755948554,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.9649571918,
		after = 1.025665139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|para HP"] = {
		before = 1.802972617,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|pojedyncza HP"] = {
		before = 0.7198120656,
		after = 0.7453641718,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Hunter|spotkanie HP"] = {
		before = 0.9906022035,
		after = 1.025665139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.925147834,
		after = 2.05111466,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.058657226,
		after = 1.128143888,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.925147834,
		after = 2.05111466,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7698270238,
		after = 0.8204869636,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.058657226,
		after = 1.128143888,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|para HP"] = {
		before = 1.984169536,
		after = 2.113909975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|pojedyncza HP"] = {
		before = 0.7935637165,
		after = 0.8457412865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Mage|spotkanie HP"] = {
		before = 1.091215171,
		after = 1.162783459,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior berserker.fury|para HP"] = {
		before = 1.709511095,
		after = 1.630221576,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.9362922178,
		after = 0.8926696031,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.defender|para HP"] = {
		before = 1.700547579,
		after = 1.614644587,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6749651692,
		after = 0.6405846453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.9313607715,
		after = 0.8840996307,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.loner|para HP"] = {
		before = 1.709511095,
		after = 1.630221576,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.9362922178,
		after = 0.8926696031,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior standard.commander|para HP"] = {
		before = 1.717341264,
		after = 1.630617216,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6816864217,
		after = 0.6469772906,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior standard.commander|spotkanie HP"] = {
		before = 0.9406001323,
		after = 0.892887272,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior|para HP"] = {
		before = 1.743595589,
		after = 1.662775754,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior|pojedyncza HP"] = {
		before = 0.6921940585,
		after = 0.6598479409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Warrior|spotkanie HP"] = {
		before = 0.955044441,
		after = 0.910579894,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|para HP"] = {
		before = 1.3308309,
		after = 1.3238312421145606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5243945555,
		after = 0.5210996235530426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7260036416,
		after = 0.7217825281934221,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|para HP"] = {
		before = 1.366504971,
		after = 1.323831242,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5381735277,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.7452563885,
		after = 0.7217825282,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|para HP"] = {
		before = 1.289179758,
		after = 1.3238312421145606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5083069628,
		after = 0.5210996235530426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.7035251616,
		after = 0.7217825281934221,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|para HP"] = {
		before = 1.369709611,
		after = 1.323831242,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|pojedyncza HP"] = {
		before = 0.5394113073,
		after = 0.5210996236,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric|spotkanie HP"] = {
		before = 0.7469858832,
		after = 0.7217825282,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|para HP"] = {
		before = 1.802325062,
		after = 1.907720514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7198020933,
		after = 0.761773579,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9904328354,
		after = 1.048260312,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|para HP"] = {
		before = 1.819588777,
		after = 1.907720514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7265177167,
		after = 0.761773579,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.9997854817,
		after = 1.048260312,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|para HP"] = {
		before = 1.801103726,
		after = 1.907720514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7190868222,
		after = 0.761773579,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.989591048,
		after = 1.048260312,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|para HP"] = {
		before = 1.832475009,
		after = 1.907720514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|pojedyncza HP"] = {
		before = 0.7315304898,
		after = 0.7617735786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Hunter|spotkanie HP"] = {
		before = 1.00676662,
		after = 1.048260312,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.838781025,
		after = 1.968143521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7361523779,
		after = 0.7882600026,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 1.01180954,
		after = 1.083230882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.838781025,
		after = 1.968143521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7361523779,
		after = 0.7882600026,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 1.01180954,
		after = 1.083230882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|para HP"] = {
		before = 1.895007113,
		after = 2.028227789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|pojedyncza HP"] = {
		before = 0.758800425,
		after = 0.8124621368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Mage|spotkanie HP"] = {
		before = 1.042852097,
		after = 1.11640355,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior berserker.fury|para HP"] = {
		before = 1.693119296,
		after = 1.633374709,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6723853382,
		after = 0.6484513572,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.9275688278,
		after = 0.8946821953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.defender|para HP"] = {
		before = 1.693119296,
		after = 1.633374709,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6723853382,
		after = 0.6484513572,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.9275688278,
		after = 0.8946821953,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior standard.commander|para HP"] = {
		before = 1.702976344,
		after = 1.636079649,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6763341207,
		after = 0.6495349695,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior standard.commander|spotkanie HP"] = {
		before = 0.9329946764,
		after = 0.8961711393,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior|para HP"] = {
		before = 1.727324229,
		after = 1.666413456,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior|pojedyncza HP"] = {
		before = 0.6860880054,
		after = 0.6616868446,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Warrior|spotkanie HP"] = {
		before = 0.9463970612,
		after = 0.9128684975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|para HP"] = {
		before = 1.305689721,
		after = 1.2943899917641224,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5142274923,
		after = 0.5092220852674925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.7120930495,
		after = 0.70551406189165,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|para HP"] = {
		before = 1.340698311,
		after = 1.294389992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.5277438672,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.7309824781,
		after = 0.7055140619,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|para HP"] = {
		before = 1.26481556,
		after = 1.2943899917641224,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.4984464942,
		after = 0.5092220852674925,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.6900387606,
		after = 0.70551406189165,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|para HP"] = {
		before = 1.34384317,
		after = 1.294389992,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|pojedyncza HP"] = {
		before = 0.5289580575,
		after = 0.5092220853,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric|spotkanie HP"] = {
		before = 0.7326793355,
		after = 0.7055140619,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|para HP"] = {
		before = 1.719750273,
		after = 1.815883206,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6874539259,
		after = 0.725744181,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.9455280127,
		after = 0.998278938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|para HP"] = {
		before = 1.736167798,
		after = 1.815883206,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6938398722,
		after = 0.725744181,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.9544218535,
		after = 0.998278938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|para HP"] = {
		before = 1.719514239,
		after = 1.815883206,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6871390092,
		after = 0.725744181,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.9452328166,
		after = 0.998278938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|para HP"] = {
		before = 1.748541234,
		after = 1.815883206,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|pojedyncza HP"] = {
		before = 0.698652784,
		after = 0.7257441814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Hunter|spotkanie HP"] = {
		before = 0.9611248964,
		after = 0.9982789376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.801356447,
		after = 1.922614139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.7213838886,
		after = 0.7702430885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.9913770283,
		after = 1.058335851,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.801356447,
		after = 1.922614139,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.7213838886,
		after = 0.7702430885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.9913770283,
		after = 1.058335851,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|para HP"] = {
		before = 1.856405269,
		after = 1.981276601,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|pojedyncza HP"] = {
		before = 0.743565091,
		after = 0.7938803597,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Mage|spotkanie HP"] = {
		before = 1.021775136,
		after = 1.09072942,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior berserker.fury|para HP"] = {
		before = 1.66130145,
		after = 1.598318569,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6598088275,
		after = 0.6345731887,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.9101819831,
		after = 0.8755095336,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.defender|para HP"] = {
		before = 1.66130145,
		after = 1.598318569,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6598088275,
		after = 0.6345731887,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.9101819831,
		after = 0.8755095336,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior standard.commander|para HP"] = {
		before = 1.669793617,
		after = 1.599761789,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6632114231,
		after = 0.6351514504,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior standard.commander|spotkanie HP"] = {
		before = 0.9148569717,
		after = 0.8763040351,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior|para HP"] = {
		before = 1.695361286,
		after = 1.631131219,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior|pojedyncza HP"] = {
		before = 0.6734557376,
		after = 0.6477203831,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Warrior|spotkanie HP"] = {
		before = 0.9289321246,
		after = 0.893573092,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|para HP"] = {
		before = 1.256303209,
		after = 1.204843158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|pojedyncza HP"] = {
		before = 0.4945605619,
		after = 0.4739734478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric healer.dungeon|spotkanie HP"] = {
		before = 0.6849962236,
		after = 0.6566908754,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|para HP"] = {
		before = 1.185414026,
		after = 1.204843158122194,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.4672067024,
		after = 0.47397344783248685,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.6467585333,
		after = 0.6566908754049137,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|para HP"] = {
		before = 1.259246456,
		after = 1.204843158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|pojedyncza HP"] = {
		before = 0.4956962664,
		after = 0.4739734478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric|spotkanie HP"] = {
		before = 0.6865838137,
		after = 0.6566908754,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|para HP"] = {
		before = 1.599414732,
		after = 1.702463732,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.640036235,
		after = 0.681168283,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.8798808594,
		after = 0.936492145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|para HP"] = {
		before = 1.62331435,
		after = 1.702463732,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6495594266,
		after = 0.681168283,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.8929981574,
		after = 0.936492145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|para HP"] = {
		before = 1.606971227,
		after = 1.702463732,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6429748361,
		after = 0.681168283,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.8839739338,
		after = 0.936492145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|para HP"] = {
		before = 1.642810999,
		after = 1.702463732,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|pojedyncza HP"] = {
		before = 0.6571420081,
		after = 0.6811682826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Hunter|spotkanie HP"] = {
		before = 0.9035592558,
		after = 0.936492145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|para HP"] = {
		before = 1.6946424,
		after = 1.805979712,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|pojedyncza HP"] = {
		before = 0.6796687823,
		after = 0.7245971287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage arcanist.arcanistBoss|spotkanie HP"] = {
		before = 0.9334121866,
		after = 0.9949427747,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|para HP"] = {
		before = 1.6946424,
		after = 1.805979712,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|pojedyncza HP"] = {
		before = 0.6796687823,
		after = 0.7245971287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage destroyer.destroyerExp|spotkanie HP"] = {
		before = 0.9334121866,
		after = 0.9949427747,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|para HP"] = {
		before = 1.746598628,
		after = 1.86126441,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|pojedyncza HP"] = {
		before = 0.7006348659,
		after = 0.7469063617,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Mage|spotkanie HP"] = {
		before = 0.9621258064,
		after = 1.025495874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior berserker.fury|para HP"] = {
		before = 1.556767302,
		after = 1.488353082,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6188478331,
		after = 0.5914084903,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.8533277003,
		after = 0.8156446381,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.defender|para HP"] = {
		before = 1.548706051,
		after = 1.474270776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6156146541,
		after = 0.5857604069,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.8488875034,
		after = 0.8078879991,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.loner|para HP"] = {
		before = 1.556767302,
		after = 1.488353082,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.6188478331,
		after = 0.5914084903,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.8533277003,
		after = 0.8156446381,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior standard.commander|para HP"] = {
		before = 1.564853568,
		after = 1.489669258,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6220910453,
		after = 0.5919363779,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior standard.commander|spotkanie HP"] = {
		before = 0.857781676,
		after = 0.816369598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior|para HP"] = {
		before = 1.5874663,
		after = 1.517749779,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior|pojedyncza HP"] = {
		before = 0.6311604831,
		after = 0.6031988177,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Warrior|spotkanie HP"] = {
		before = 0.8702369374,
		after = 0.8318365581,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|para HP"] = {
		before = 1.347890149,
		after = 1.370599132479017,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5305057842,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5305057842,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric healer.dungeon|para HP"] = {
		before = 1.432304591,
		after = 1.370599132,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.370599132479017,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5317297724,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5317297724,
		after = 0.5385017179022348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric|para HP"] = {
		before = 1.435677878,
		after = 1.370599132,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|para HP"] = {
		before = 1.772948912,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7081267828,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.7081267828,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|para HP"] = {
		before = 1.755948554,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7012934045,
		after = 0.745364172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Hunter|para HP"] = {
		before = 1.802972617,
		after = 1.866568041,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.05111466,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.05111466,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.113909975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.709511095,
		after = 1.630221576,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.defender|para HP"] = {
		before = 1.700547579,
		after = 1.614644587,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6749651692,
		after = 0.6405846453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.6749651692,
		after = 0.6405846453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.loner|para HP"] = {
		before = 1.709511095,
		after = 1.630221576,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.6785525922,
		after = 0.6468189455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior standard.commander|para HP"] = {
		before = 1.717341264,
		after = 1.630617216,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6816864217,
		after = 0.6469772906,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior standard.commander|spotkanie HP"] = {
		before = 0.6816864217,
		after = 0.6469772906,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior|para HP"] = {
		before = 1.743595589,
		after = 1.662775754,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior|pojedyncza HP"] = {
		before = 0.6921940585,
		after = 0.6598479409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Warrior|spotkanie HP"] = {
		before = 0.6921940585,
		after = 0.6598479409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|para HP"] = {
		before = 1.327425992,
		after = 1.346619157587798,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.522278901,
		after = 0.5288838355998585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.522278901,
		after = 0.5288838355998585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric healer.dungeon|para HP"] = {
		before = 1.410414162,
		after = 1.346619158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.346619157587798,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5234840911,
		after = 0.5288838355998585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5234840911,
		after = 0.5288838355998585,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric|para HP"] = {
		before = 1.413736231,
		after = 1.346619158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.785025344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6727049631,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6727049631,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|para HP"] = {
		before = 1.698495023,
		after = 1.785025344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6789575476,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6789575476,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|para HP"] = {
		before = 1.682952835,
		after = 1.785025344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6727049631,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6727049631,
		after = 0.713380966,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Hunter|para HP"] = {
		before = 1.727284174,
		after = 1.785025344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.015251778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.015251778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.076988231,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.680064764,
		after = 1.599398662,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6669466409,
		after = 0.6346561701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.6669466409,
		after = 0.6346561701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.defender|para HP"] = {
		before = 1.671168318,
		after = 1.583989341,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6633854123,
		after = 0.6284878513,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.6633854123,
		after = 0.6284878513,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.loner|para HP"] = {
		before = 1.680064764,
		after = 1.599398662,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.6669466409,
		after = 0.6346561701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.6669466409,
		after = 0.6346561701,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior standard.commander|para HP"] = {
		before = 1.68887241,
		after = 1.600799798,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6704723228,
		after = 0.6352170419,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior standard.commander|spotkanie HP"] = {
		before = 0.6704723228,
		after = 0.6352170419,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior|para HP"] = {
		before = 1.713987168,
		after = 1.631744832,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior|pojedyncza HP"] = {
		before = 0.6805257078,
		after = 0.6476042737,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Warrior|spotkanie HP"] = {
		before = 0.6805257078,
		after = 0.6476042737,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|para HP"] = {
		before = 1.311463752,
		after = 1.3286661704951592,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5160036618,
		after = 0.5218226551356875,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5160036618,
		after = 0.5218226551356875,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric healer.dungeon|para HP"] = {
		before = 1.393436483,
		after = 1.32866617,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.3286661704951592,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5160036618,
		after = 0.5218226551356875,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5160036618,
		after = 0.5218226551356875,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric|para HP"] = {
		before = 1.396717903,
		after = 1.32866617,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.75536854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.6615651875,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.6615651875,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|para HP"] = {
		before = 1.671433967,
		after = 1.75536854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.6682914558,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.6682914558,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|para HP"] = {
		before = 1.65471857,
		after = 1.75536854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.6615651875,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.6615651875,
		after = 0.701681204,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Hunter|para HP"] = {
		before = 1.699827622,
		after = 1.75536854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.97910142,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.988227287,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.049169013,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.658699307,
		after = 1.576589162,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6585345137,
		after = 0.6256612395,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.6585345137,
		after = 0.6256612395,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.defender|para HP"] = {
		before = 1.649837487,
		after = 1.561286254,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.loner|para HP"] = {
		before = 1.649837487,
		after = 1.561286254,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.loner|pojedyncza HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior guardian.loner|spotkanie HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior standard.commander|para HP"] = {
		before = 1.649837487,
		after = 1.561286254,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior standard.commander|spotkanie HP"] = {
		before = 0.6549866327,
		after = 0.6195346315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior|para HP"] = {
		before = 1.692644871,
		after = 1.608908782,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior|pojedyncza HP"] = {
		before = 0.6721248175,
		after = 0.6386005874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Warrior|spotkanie HP"] = {
		before = 0.6721248175,
		after = 0.6386005874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric fortune.plunder|para HP"] = {
		before = 1.502477243,
		after = 1.46913758,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.46913758,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.469137579858202,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5585957643,
		after = 0.5782394808589335,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5585957643,
		after = 0.5782394808589335,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric|para HP"] = {
		before = 1.506007353,
		after = 1.46913758,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.096002105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7860485096,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7860485096,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter scout.partyHunter|para HP"] = {
		before = 2.000114889,
		after = 2.096002105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.096002105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7894892698,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7894892698,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Hunter|para HP"] = {
		before = 2.004377831,
		after = 2.096002105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.142139762,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.142139762,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.207265583,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.800031963,
		after = 1.751725358,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior guardian.defender|para HP"] = {
		before = 1.800031963,
		after = 1.751725358,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior standard.commander|para HP"] = {
		before = 1.810509055,
		after = 1.754880166,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.7186187665,
		after = 0.6963503564,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior standard.commander|spotkanie HP"] = {
		before = 0.7186187665,
		after = 0.6963503564,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior|para HP"] = {
		before = 1.835035513,
		after = 1.785820578,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior|pojedyncza HP"] = {
		before = 0.7284367806,
		after = 0.7087358955,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Warrior|spotkanie HP"] = {
		before = 0.7284367806,
		after = 0.7087358955,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|para HP"] = {
		before = 1.398557408,
		after = 1.391273676014277,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5505536574,
		after = 0.5471351602909315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5505536574,
		after = 0.5471351602909315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric healer.dungeon|para HP"] = {
		before = 1.436119764,
		after = 1.391273676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.391273676014277,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5336145228,
		after = 0.5471351602909315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5336145228,
		after = 0.5471351602909315,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric|para HP"] = {
		before = 1.439494031,
		after = 1.391273676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.940601751,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.7318747095,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.7318747095,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|para HP"] = {
		before = 1.850937198,
		after = 1.940601751,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|pojedyncza HP"] = {
		before = 0.7387123221,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter scout.partyHunter|spotkanie HP"] = {
		before = 0.7387123221,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|para HP"] = {
		before = 1.832133213,
		after = 1.940601751,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.7311563556,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.7311563556,
		after = 0.77456855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Hunter|para HP"] = {
		before = 1.864057509,
		after = 1.940601751,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.066530596,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.066530596,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.129622539,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior berserker.fury|para HP"] = {
		before = 1.722503316,
		after = 1.661720228,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.6837924617,
		after = 0.6594512256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.6837924617,
		after = 0.6594512256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior guardian.defender|para HP"] = {
		before = 1.722503316,
		after = 1.661720228,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.6837924617,
		after = 0.6594512256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.6837924617,
		after = 0.6594512256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior standard.commander|para HP"] = {
		before = 1.732531701,
		after = 1.664472186,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.6878084358,
		after = 0.6605532764,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior standard.commander|spotkanie HP"] = {
		before = 0.6878084358,
		after = 0.6605532764,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior|para HP"] = {
		before = 1.75730281,
		after = 1.695333265,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior|pojedyncza HP"] = {
		before = 0.6977282904,
		after = 0.6729119251,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Warrior|spotkanie HP"] = {
		before = 0.6977282904,
		after = 0.6729119251,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Cleric|para HP"] = {
		before = 1.615954449,
		after = 1.586242145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.137966589,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.358006404,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.967467001,
		after = 1.927168195,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Warrior|pojedyncza HP"] = {
		before = 0.7802263063,
		after = 0.7641118001,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 9 Warrior|spotkanie HP"] = {
		before = 0.7802263063,
		after = 0.7641118001,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric fortune.plunder|para HP"] = {
		before = 1.575229906,
		after = 1.540278892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.540278892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 1.540278892368113,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.585060065,
		after = 0.6057272219668474,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.585060065,
		after = 0.6057272219668474,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric|para HP"] = {
		before = 1.578937289,
		after = 1.540278892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.231187161,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|pojedyncza HP"] = {
		before = 0.8354744194,
		after = 0.888231905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter marksman.kingslayer|spotkanie HP"] = {
		before = 0.8354744194,
		after = 0.888231905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter scout.partyHunter|para HP"] = {
		before = 2.12909427,
		after = 2.231187161,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.231187161,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter trapper.poacher|pojedyncza HP"] = {
		before = 0.8391837611,
		after = 0.888231905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter trapper.poacher|spotkanie HP"] = {
		before = 0.8391837611,
		after = 0.888231905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Hunter|para HP"] = {
		before = 2.133645902,
		after = 2.231187161,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.244182376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.244182376,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.312414386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 1.916694324,
		after = 1.86525226,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior berserker.fury|pojedyncza HP"] = {
		before = 0.7597254023,
		after = 0.7391585329,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior berserker.fury|spotkanie HP"] = {
		before = 0.7597254023,
		after = 0.7391585329,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior guardian.defender|para HP"] = {
		before = 1.916694324,
		after = 1.86525226,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior guardian.defender|pojedyncza HP"] = {
		before = 0.7597254023,
		after = 0.7391585329,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior guardian.defender|spotkanie HP"] = {
		before = 0.7597254023,
		after = 0.7391585329,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior standard.commander|para HP"] = {
		before = 1.927851457,
		after = 1.868611839,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior standard.commander|pojedyncza HP"] = {
		before = 0.7641860962,
		after = 0.7405017143,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior standard.commander|spotkanie HP"] = {
		before = 0.7641860962,
		after = 0.7405017143,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior|para HP"] = {
		before = 1.953969864,
		after = 1.901560514,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior|pojedyncza HP"] = {
		before = 0.7746284042,
		after = 0.7536748073,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Warrior|spotkanie HP"] = {
		before = 0.7746284042,
		after = 0.7536748073,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Cleric|para HP"] = {
		before = 1.809191872,
		after = 1.795886909,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.463048935,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.608586605,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 2.216610967,
		after = 2.194228676,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Warrior|pojedyncza HP"] = {
		before = 0.877660683,
		after = 0.8687256453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 7 Warrior|spotkanie HP"] = {
		before = 0.877660683,
		after = 0.8687256453,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Cleric|para HP"] = {
		before = 1.751387586,
		after = 1.729277461,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.419773912,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		after = 2.537914051,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
		before = 2.153554462,
		after = 2.119764675,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Warrior|pojedyncza HP"] = {
		before = 0.8528450696,
		after = 0.8393524603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 8 Warrior|spotkanie HP"] = {
		before = 0.8528450696,
		after = 0.8393524603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|EXP/h"] = {
		before = 10606.72566,
		after = 11041.32162,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|monety/h"] = {
		before = 2689.029041,
		after = 2799.208299,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|najlepsze/h"] = {
		before = 4.481715069,
		after = 4.665347164,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|przedmioty/h"] = {
		before = 14.93905023,
		after = 15.55115721,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|s / zabicie"] = {
		before = 48.19583501,
		after = 46.2988053,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · brak|złoto/h (z dropem)"] = {
		before = 4028.124494,
		after = 4921.514364,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|EXP/h"] = {
		before = 12058.91456,
		after = 12589.45426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|monety/h"] = {
		before = 2140.032724,
		after = 2234.18484,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|najlepsze/h"] = {
		before = 3.057189606,
		after = 3.191692628,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|przedmioty/h"] = {
		before = 10.19063202,
		after = 10.63897543,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|s / zabicie"] = {
		before = 42.39187512,
		after = 40.60541383,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 3262.061273,
		after = 3903.857299,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|EXP/h"] = {
		before = 9015.716813,
		after = 9385.123379,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|monety/h"] = {
		before = 5109.155178,
		after = 6438.179087,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.585372055,
		after = 3.732277731,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|przedmioty/h"] = {
		before = 11.95124018,
		after = 12.44092577,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|s / zabicie"] = {
		before = 48.19583501,
		after = 46.2988053,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 6409.745962,
		after = 8374.734202,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|EXP/h"] = {
		before = 6576.887459,
		after = 6841.076776,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|monety/h"] = {
		before = 2084.224899,
		after = 2167.946866,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|najlepsze/h"] = {
		before = 9.085082893,
		after = 9.450024798,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|przedmioty/h"] = {
		before = 19.68434627,
		after = 20.47505373,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|s / zabicie"] = {
		before = 62.18138938,
		after = 59.78006291,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|12 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 3821.598553,
		after = 5250.677749,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|EXP/h"] = {
		before = 14574.11552,
		after = 15289.20276,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|monety/h"] = {
		before = 3497.787724,
		after = 3669.408663,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|najlepsze/h"] = {
		before = 4.269286409,
		after = 4.47876137,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|przedmioty/h"] = {
		before = 14.2309547,
		after = 14.92920457,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|s / zabicie"] = {
		before = 50.59393521,
		after = 48.22761968,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · brak|złoto/h (z dropem)"] = {
		before = 5077.507407,
		after = 6282.282919,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|EXP/h"] = {
		before = 16563.99934,
		after = 17428.1866,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|monety/h"] = {
		before = 2782.75189,
		after = 2927.935348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|najlepsze/h"] = {
		before = 2.911317282,
		after = 3.063208334,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|przedmioty/h"] = {
		before = 9.704390941,
		after = 10.21069445,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|s / zabicie"] = {
		before = 44.51593125,
		after = 42.30858168,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 4058.612904,
		after = 4923.965945,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|EXP/h"] = {
		before = 12387.99819,
		after = 12995.82235,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|monety/h"] = {
		before = 6645.796675,
		after = 8439.639926,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.415429128,
		after = 3.583009096,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|przedmioty/h"] = {
		before = 11.38476376,
		after = 11.94336365,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|s / zabicie"] = {
		before = 50.59393521,
		after = 48.22761968,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 8128.017576,
		after = 10759.10262,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|EXP/h"] = {
		before = 9032.791335,
		after = 9469.011855,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|monety/h"] = {
		before = 2709.837401,
		after = 2840.703556,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|najlepsze/h"] = {
		before = 8.650488617,
		after = 9.068246594,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|przedmioty/h"] = {
		before = 18.74272534,
		after = 19.64786762,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|s / zabicie"] = {
		before = 65.3053373,
		after = 62.29683667,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|16 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 4779.806037,
		after = 6682.306198,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · brak|złoto/h (z dropem)"] = {
		before = 5518.676986,
		after = 6691.668977,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 4379.212792,
		after = 5239.382907,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|monety/h"] = {
		before = 7167.158493,
		after = 8676.033966,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 8775.486078,
		after = 11280.52551,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|19 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 5229.499701,
		after = 7212.118576,
		why = "owner 2026-12-11: Legendary / Mythic chest armour is crafted only; Loot.keepDroppable gives an Elite II's Legendary another slot (dearer weapons), so the drop sells for ~2 % more at 19",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · brak|złoto/h (z dropem)"] = {
		before = 1297.790641,
		after = 1474.602347,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 1089.016143,
		after = 1212.204407,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|monety/h"] = {
		before = 1606.257724,
		after = 1948.203923,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 2085.184264,
		after = 2567.4906,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|4 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 1229.45312,
		after = 1536.23474,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|EXP/h"] = {
		before = 6501.16395,
		after = 6680.344683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|monety/h"] = {
		before = 1753.122863,
		after = 1801.441263,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|najlepsze/h"] = {
		before = 4.225327613,
		after = 4.341783267,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|przedmioty/h"] = {
		before = 14.08442538,
		after = 14.47261089,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|s / zabicie"] = {
		before = 51.12029641,
		after = 49.74914377,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · brak|złoto/h (z dropem)"] = {
		before = 2619.57738,
		after = 3123.202113,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|EXP/h"] = {
		before = 7389.197112,
		after = 7611.138052,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|monety/h"] = {
		before = 1394.814736,
		after = 1436.709205,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|najlepsze/h"] = {
		before = 2.881494345,
		after = 2.968042526,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|przedmioty/h"] = {
		before = 9.604981151,
		after = 9.893475085,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|s / zabicie"] = {
		before = 44.97666296,
		after = 43.66514256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⚡ szybki exp|złoto/h (z dropem)"] = {
		before = 2139.059525,
		after = 2498.230585,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|EXP/h"] = {
		before = 5525.989357,
		after = 5678.29298,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|monety/h"] = {
		before = 3330.933439,
		after = 4143.314904,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|najlepsze/h"] = {
		before = 3.380262091,
		after = 3.473426614,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|przedmioty/h"] = {
		before = 11.2675403,
		after = 11.57808871,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|s / zabicie"] = {
		before = 51.12029641,
		after = 49.74914377,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ⛁ więcej złota|złoto/h (z dropem)"] = {
		before = 4192.758047,
		after = 5374.0331,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|EXP/h"] = {
		before = 4035.160927,
		after = 4143.427773,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|monety/h"] = {
		before = 1360.166604,
		after = 1396.661047,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|najlepsze/h"] = {
		before = 8.573846555,
		after = 8.803890249,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|przedmioty/h"] = {
		before = 18.57666753,
		after = 19.07509554,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|s / zabicie"] = {
		before = 65.88910512,
		after = 64.16743745,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Expowiska z profilem: godzina expienia (Wojownik, S33)|8 · ✦ lepszy drop|złoto/h (z dropem)"] = {
		before = 2477.113257,
		after = 3299.560067,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|1 na 1 HP"] = {
		before = 0.1154489299,
		after = 0.1107386386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|grupa 4 HP"] = {
		before = 0.6561186749,
		after = 0.6301459438,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 fortune.plunder|grupa średnio HP"] = {
		before = 0.3335415902,
		after = 0.3202331946,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|1 na 1 HP"] = {
		before = 0.1154489299,
		after = 0.1107386386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|grupa 4 HP"] = {
		before = 0.6561186749,
		after = 0.6301459438,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 healer.dungeon|grupa średnio HP"] = {
		before = 0.3335415902,
		after = 0.3202331946,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|1 na 1 HP"] = {
		before = 0.109925583,
		after = 0.11073863859646989,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|grupa 4 HP"] = {
		before = 0.6206387749,
		after = 0.6301459438322445,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|grupa średnio HP"] = {
		before = 0.3160941175,
		after = 0.3202331945907603,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|1 na 1 HP"] = {
		before = 0.1089105408,
		after = 0.10660716825861756,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|grupa 4 HP"] = {
		before = 0.6208361273,
		after = 0.6116653914087806,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|grupa średnio HP"] = {
		before = 0.3153506811,
		after = 0.31013817040126357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|1 na 1 HP"] = {
		before = 0.1130186941,
		after = 0.1066071683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|grupa 4 HP"] = {
		before = 0.6472923432,
		after = 0.6116653914,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 healer.dungeon|grupa średnio HP"] = {
		before = 0.328352877,
		after = 0.3101381704,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|1 na 1 HP"] = {
		before = 0.1075795366,
		after = 0.10660716825861756,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|1 na 1 HP"] = {
		before = 0.1071043974,
		after = 0.10586335022868418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|grupa średnio HP"] = {
		before = 0.3103630505,
		after = 0.30864417020384805,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|1 na 1 HP"] = {
		before = 0.112753224,
		after = 0.1058633502,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|grupa 4 HP"] = {
		before = 0.6475987991,
		after = 0.6092188146,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 healer.dungeon|grupa średnio HP"] = {
		before = 0.3282524128,
		after = 0.3086441702,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|1 na 1 HP"] = {
		before = 0.1071043974,
		after = 0.10586335022868418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|grupa średnio HP"] = {
		before = 0.3103630505,
		after = 0.30864417020384805,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|1 na 1 HP"] = {
		before = 0.1045470218,
		after = 0.10294676591024123,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|grupa 4 HP"] = {
		before = 0.5963674812,
		after = 0.592311044567598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|grupa średnio HP"] = {
		before = 0.3028724797,
		after = 0.3001010355199675,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|1 na 1 HP"] = {
		before = 0.1076071394,
		after = 0.10294676591024123,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|grupa 4 HP"] = {
		before = 0.6161039914,
		after = 0.592311044567598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|grupa średnio HP"] = {
		before = 0.3125687592,
		after = 0.3001010355199675,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|1 na 1 HP"] = {
		before = 0.1045470218,
		after = 0.10294676591024123,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|grupa 4 HP"] = {
		before = 0.5963674812,
		after = 0.592311044567598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|grupa średnio HP"] = {
		before = 0.3028724797,
		after = 0.3001010355199675,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1633497203,
		after = 0.171231717,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|Elita HP"] = {
		before = 0.7860485096,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.883005589,
		after = 0.927354906,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4552721386,
		after = 0.477868594,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1652507813,
		after = 0.1712317175,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|Elita HP"] = {
		before = 0.7971952275,
		after = 0.8356184256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8950190055,
		after = 0.9273549058,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4612029655,
		after = 0.4778685941,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|1 na 1 HP"] = {
		before = 0.1636423229,
		after = 0.171231717,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|Elita HP"] = {
		before = 0.7894892698,
		after = 0.835618426,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|grupa 4 HP"] = {
		before = 0.8863981077,
		after = 0.927354906,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 10 trapper.poacher|grupa średnio HP"] = {
		before = 0.4567485257,
		after = 0.477868594,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1532190948,
		after = 0.161125897,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|Elita HP"] = {
		before = 0.6500390382,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.8212922412,
		after = 0.865393371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4245087019,
		after = 0.447035084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1553778879,
		after = 0.161125897,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|Elita HP"] = {
		before = 0.6597155952,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8333367434,
		after = 0.865393371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4306604011,
		after = 0.447035084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|1 na 1 HP"] = {
		before = 0.1537944713,
		after = 0.161125897,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|Elita HP"] = {
		before = 0.6530277336,
		after = 0.691830913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|grupa 4 HP"] = {
		before = 0.8249292639,
		after = 0.865393371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 15 trapper.poacher|grupa średnio HP"] = {
		before = 0.4263041179,
		after = 0.447035084,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.149283764,
		after = 0.156588826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|Elita HP"] = {
		before = 0.6041688988,
		after = 0.640801368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.7972756915,
		after = 0.838030192,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.4125424344,
		after = 0.433358135,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1508132892,
		after = 0.156588826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|Elita HP"] = {
		before = 0.610330382,
		after = 0.640801368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|grupa 4 HP"] = {
		before = 0.8053631961,
		after = 0.838030192,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 scout.partyHunter|grupa średnio HP"] = {
		before = 0.4167381488,
		after = 0.433358135,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|1 na 1 HP"] = {
		before = 0.149283764,
		after = 0.156588826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|Elita HP"] = {
		before = 0.6041688988,
		after = 0.640801368,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|grupa 4 HP"] = {
		before = 0.7972756915,
		after = 0.838030192,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 18 trapper.poacher|grupa średnio HP"] = {
		before = 0.4125424344,
		after = 0.433358135,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|1 na 1 HP"] = {
		before = 0.1429593505,
		after = 0.149896323,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|grupa 4 HP"] = {
		before = 0.7582546169,
		after = 0.797125339,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 marksman.kingslayer|grupa średnio HP"] = {
		before = 0.3931566114,
		after = 0.412985644,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|1 na 1 HP"] = {
		before = 0.1443060762,
		after = 0.149896323,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|grupa 4 HP"] = {
		before = 0.7653285534,
		after = 0.797125339,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 scout.partyHunter|grupa średnio HP"] = {
		before = 0.3968337856,
		after = 0.412985644,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|1 na 1 HP"] = {
		before = 0.1454970381,
		after = 0.152241761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|grupa 4 HP"] = {
		before = 0.7742993437,
		after = 0.811945365,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Hunter 20 trapper.poacher|grupa średnio HP"] = {
		before = 0.4010766496,
		after = 0.420302232,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1690940953,
		after = 0.1796757473,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9060711283,
		after = 0.9622512727,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4683617733,
		after = 0.4974719902,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1690940953,
		after = 0.1796757473,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|Elita HP"] = {
		before = 0.7989220983,
		after = 0.8562081145,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9060711283,
		after = 0.9622512727,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 10 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4683617733,
		after = 0.4974719902,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1695037154,
		after = 0.1794750384,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.7123589357,
		after = 0.7594545865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9053970568,
		after = 0.9581855683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4684490216,
		after = 0.4958251989,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1695037154,
		after = 0.1794750384,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|Elita HP"] = {
		before = 0.7123589357,
		after = 0.7594545865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9053970568,
		after = 0.9581855683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 15 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4684490216,
		after = 0.4958251989,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.168964624,
		after = 0.1788116059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|Elita HP"] = {
		before = 0.6798470847,
		after = 0.7238394591,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.9012972299,
		after = 0.9533617877,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4665143289,
		after = 0.4935252377,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1695785228,
		after = 0.1794617103,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|Elita HP"] = {
		before = 0.6828734569,
		after = 0.7270622432,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.9051693454,
		after = 0.9574583779,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 18 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4684267964,
		after = 0.4955490372,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|1 na 1 HP"] = {
		before = 0.1657155899,
		after = 0.1752663608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|grupa 4 HP"] = {
		before = 0.8806599739,
		after = 0.93097783,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistBoss|grupa średnio HP"] = {
		before = 0.4563400425,
		after = 0.4824727659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|1 na 1 HP"] = {
		before = 0.1657155899,
		after = 0.1752663608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|grupa 4 HP"] = {
		before = 0.8806599739,
		after = 0.93097783,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 arcanist.arcanistOverload|grupa średnio HP"] = {
		before = 0.4563400425,
		after = 0.4824727659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|1 na 1 HP"] = {
		before = 0.1663134897,
		after = 0.1758991406,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|grupa 4 HP"] = {
		before = 0.8844311225,
		after = 0.9349652347,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Mage 20 destroyer.destroyerExp|grupa średnio HP"] = {
		before = 0.4582026481,
		after = 0.4844426275,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|1 na 1 HP"] = {
		before = 0.1437588139,
		after = 0.1373636705,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|Elita HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|grupa 4 HP"] = {
		before = 0.7922228419,
		after = 0.7574724886,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 berserker.fury|grupa średnio HP"] = {
		before = 0.4062128754,
		after = 0.388329818,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.defender|1 na 1 HP"] = {
		before = 0.1437588139,
		after = 0.1373636705,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.defender|Elita HP"] = {
		before = 0.7144247554,
		after = 0.6950874772,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.defender|grupa 4 HP"] = {
		before = 0.7922228419,
		after = 0.7574724886,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 guardian.defender|grupa średnio HP"] = {
		before = 0.4062128754,
		after = 0.388329818,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 standard.commander|1 na 1 HP"] = {
		before = 0.1445353125,
		after = 0.1375040218,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 standard.commander|Elita HP"] = {
		before = 0.7186187665,
		after = 0.6963503564,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 standard.commander|grupa 4 HP"] = {
		before = 0.7964422314,
		after = 0.7582351385,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 10 standard.commander|grupa średnio HP"] = {
		before = 0.408384237,
		after = 0.3887222892,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|1 na 1 HP"] = {
		before = 0.1422339749,
		after = 0.1339314114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|Elita HP"] = {
		before = 0.6286616712,
		after = 0.6007857778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|grupa 4 HP"] = {
		before = 0.7841755722,
		after = 0.7390487786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 berserker.fury|grupa średnio HP"] = {
		before = 0.4020360848,
		after = 0.3788149313,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.defender|1 na 1 HP"] = {
		before = 0.1414233306,
		after = 0.1325535886,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.defender|Elita HP"] = {
		before = 0.6253770534,
		after = 0.5950478353,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.defender|grupa 4 HP"] = {
		before = 0.7797694901,
		after = 0.7315599198,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.defender|grupa średnio HP"] = {
		before = 0.3997688218,
		after = 0.3749613462,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|1 na 1 HP"] = {
		before = 0.1422339749,
		after = 0.1339314114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|Elita HP"] = {
		before = 0.6286616712,
		after = 0.6007857778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|grupa 4 HP"] = {
		before = 0.7841755722,
		after = 0.7390487786,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 guardian.loner|grupa średnio HP"] = {
		before = 0.4020360848,
		after = 0.3788149313,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 standard.commander|1 na 1 HP"] = {
		before = 0.1429242356,
		after = 0.1339652384,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 standard.commander|Elita HP"] = {
		before = 0.6319564817,
		after = 0.6013220639,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 standard.commander|grupa 4 HP"] = {
		before = 0.7879273358,
		after = 0.7392326378,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 15 standard.commander|grupa średnio HP"] = {
		before = 0.4039666514,
		after = 0.3789095407,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|1 na 1 HP"] = {
		before = 0.1417105383,
		after = 0.1328366874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|Elita HP"] = {
		before = 0.5999758632,
		after = 0.5699074638,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|grupa 4 HP"] = {
		before = 0.7819049778,
		after = 0.7336427011,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 berserker.fury|grupa średnio HP"] = {
		before = 0.4007821162,
		after = 0.3759521014,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.defender|1 na 1 HP"] = {
		before = 0.1408833544,
		after = 0.1314427171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.defender|Elita HP"] = {
		before = 0.5967307011,
		after = 0.5643036016,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.defender|grupa 4 HP"] = {
		before = 0.7774061666,
		after = 0.7260613046,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.defender|grupa średnio HP"] = {
		before = 0.3984675642,
		after = 0.3720516184,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|1 na 1 HP"] = {
		before = 0.1408833544,
		after = 0.1314427171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|Elita HP"] = {
		before = 0.5967307011,
		after = 0.5643036016,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|grupa 4 HP"] = {
		before = 0.7774061666,
		after = 0.7260613046,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 guardian.loner|grupa średnio HP"] = {
		before = 0.3984675642,
		after = 0.3720516184,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 standard.commander|1 na 1 HP"] = {
		before = 0.1408833544,
		after = 0.1314427171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 standard.commander|Elita HP"] = {
		before = 0.5967307011,
		after = 0.5643036016,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 standard.commander|grupa 4 HP"] = {
		before = 0.7774061666,
		after = 0.7260613046,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 18 standard.commander|grupa średnio HP"] = {
		before = 0.3984675642,
		after = 0.3720516184,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|1 na 1 HP"] = {
		before = 0.1383955301,
		after = 0.129303309,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|grupa 4 HP"] = {
		before = 0.7617748005,
		after = 0.7124412213,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 berserker.fury|grupa średnio HP"] = {
		before = 0.3907382564,
		after = 0.3653395348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.defender|1 na 1 HP"] = {
		before = 0.1279878191,
		after = 0.118978155,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.defender|grupa 4 HP"] = {
		before = 0.7053034906,
		after = 0.656417859,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.defender|grupa średnio HP"] = {
		before = 0.3616647714,
		after = 0.3364966696,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|1 na 1 HP"] = {
		before = 0.1279878191,
		after = 0.118978155,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|grupa 4 HP"] = {
		before = 0.7053034906,
		after = 0.656417859,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 guardian.loner|grupa średnio HP"] = {
		before = 0.3616647714,
		after = 0.3364966696,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 standard.commander|1 na 1 HP"] = {
		before = 0.1279878191,
		after = 0.118978155,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 standard.commander|grupa 4 HP"] = {
		before = 0.7053034906,
		after = 0.656417859,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Warrior 20 standard.commander|grupa średnio HP"] = {
		before = 0.3616647714,
		after = 0.3364966696,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|1|max cios Mag"] = {
		before = 0.6906253291,
		after = 0.7311158573,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok (poziom 20)|1|max cios Wojownik"] = {
		before = 0.5126885133,
		after = 0.4843840506,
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
	["Grimrok (poziom 20)|2|max cios Wojownik"] = {
		before = 0.5126885133,
		after = 0.4843840506,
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
	["Grimrok (poziom 20)|3|max cios Wojownik"] = {
		before = 0.5126885133,
		after = 0.4843840506,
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
	["Grimrok (poziom 20)|4|max cios Wojownik"] = {
		before = 0.5126885133,
		after = 0.4843840506,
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
	["Grimrok (poziom 20)|5|max cios Wojownik"] = {
		before = 0.5126885133,
		after = 0.4843840506,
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
		after = 7.75737611,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok bez wsparcia (S91)|3|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4283138694,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok bez wsparcia (S91)|3|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.0518564137,
		after = 0.04880216056,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|4|limit s"] = {
		before = 480,
		after = 384,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage)",
	},
	["Grimrok bez wsparcia (S91)|4|mikstury (najwięcej)"] = {
		before = 5.759342685,
		after = 7.127557436,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok bez wsparcia (S91)|4|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4283138694,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok bez wsparcia (S91)|4|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.04922122212,
		after = 0.04881018761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|5|limit s"] = {
		before = 480,
		after = 384,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage)",
	},
	["Grimrok bez wsparcia (S91)|5|mikstury (najwięcej)"] = {
		before = 4.401317629,
		after = 6.028536618,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok bez wsparcia (S91)|5|największy cios / HP"] = {
		before = 0.4469362115,
		after = 0.4283138694,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok bez wsparcia (S91)|5|przyjmowane / podtrzymanie (najgorszy)"] = {
		before = 0.04764179566,
		after = 0.04881703303,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|tank obrażenia/s"] = {
		before = 102.0629113,
		after = 91.0003321,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1 z węzłami|walka min"] = {
		before = 22.12014929,
		after = 29.01831545,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1|tank obrażenia/s"] = {
		before = 102.0629113,
		after = 90.8939321,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|1|walka min"] = {
		before = 22.12014929,
		after = 29.01831545,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|cios do uniknięcia Mag"] = {
		before = 0.7636364211,
		after = 0.9700890016,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grimrok w modelu S83 / S87 (S91)|2 z węzłami|tank obrażenia/s"] = {
		before = 56.11480082,
		after = 59.02934708,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|2|tank obrażenia/s"] = {
		before = 56.11480082,
		after = 58.98592456,
		why = "owner 2026-12-09: a boss must be hard solo; a party of 1-2 meets Data/Bosses.FEW (Grimrok x1.4 / x1.15 HP, x1.5 / x1.2 damage); 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|tank obrażenia/s"] = {
		before = 50.35410154,
		after = 45.9550116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|3|tank obrażenia/s"] = {
		before = 50.35410154,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|tank obrażenia/s"] = {
		before = 47.4737519,
		after = 45.9550116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|4|tank obrażenia/s"] = {
		before = 47.4737519,
		after = 45.8486116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo",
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
	["Grimrok w modelu S83 / S87 (S91)|5|wspólny cios Mag"] = {
		before = 0.4028647753,
		after = 0.4,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|1"] = {
		before = 0.1156774216,
		after = 0.1107386386,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|2"] = {
		before = 0.2818081021,
		after = 0.2699408135,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|3"] = {
		before = 0.4655189726,
		after = 0.4460298695,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|4"] = {
		before = 0.6575864194,
		after = 0.6301459438,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 10|średnio"] = {
		before = 0.3342633632,
		after = 0.3202331946,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|1"] = {
		before = 0.1132445224,
		after = 0.1066071683,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|2"] = {
		before = 0.2770582882,
		after = 0.2610630826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|3"] = {
		before = 0.4586591007,
		after = 0.4323491457,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|4"] = {
		before = 0.6487466615,
		after = 0.6116653914,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 15|średnio"] = {
		before = 0.3290676176,
		after = 0.3101381704,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|1"] = {
		before = 0.1129793501,
		after = 0.1058633502,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|2"] = {
		before = 0.2768394877,
		after = 0.2596720578,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|3"] = {
		before = 0.4586578114,
		after = 0.4304029024,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|4"] = {
		before = 0.6490562069,
		after = 0.6092188146,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 18|średnio"] = {
		before = 0.3289685352,
		after = 0.3086441702,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|1"] = {
		before = 0.1102713103,
		after = 0.1029467659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|2"] = {
		before = 0.2701633129,
		after = 0.2524994211,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|3"] = {
		before = 0.4475481413,
		after = 0.4184820909,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|4"] = {
		before = 0.6332868073,
		after = 0.5923110446,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 20|średnio"] = {
		before = 0.3210104434,
		after = 0.3001010355,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|1"] = {
		before = 0.09405283318,
		after = 0.09493022845,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|2"] = {
		before = 0.2235971722,
		after = 0.2256613105,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|3"] = {
		before = 0.3645324391,
		after = 0.3678826047,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|4"] = {
		before = 0.5106955573,
		after = 0.5153773169,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 2|średnio"] = {
		before = 0.263032445,
		after = 0.2654547104,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|1"] = {
		before = 0.1151638887,
		after = 0.1137508665,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|2"] = {
		before = 0.2785143281,
		after = 0.2751380658,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|3"] = {
		before = 0.4583334814,
		after = 0.4528059312,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|4"] = {
		before = 0.6459193405,
		after = 0.6381518184,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Cleric 5|średnio"] = {
		before = 0.3295747365,
		after = 0.3255909352,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|1"] = {
		before = 0.1655336439,
		after = 0.1712317175,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|2"] = {
		before = 0.3928452751,
		after = 0.406283237,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|3"] = {
		before = 0.6402030939,
		after = 0.6620434877,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|4"] = {
		before = 0.8968065054,
		after = 0.9273549058,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 10|średnio"] = {
		before = 0.462085425,
		after = 0.4778685941,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|1"] = {
		before = 0.1568627864,
		after = 0.1611258975,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|2"] = {
		before = 0.3706396461,
		after = 0.380651663,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|3"] = {
		before = 0.6025372597,
		after = 0.6187712416,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|4"] = {
		before = 0.8427211044,
		after = 0.865393371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 15|średnio"] = {
		before = 0.4352932103,
		after = 0.4470350842,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|1"] = {
		before = 0.1528293132,
		after = 0.156588826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|2"] = {
		before = 0.3604356752,
		after = 0.3692491243,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|3"] = {
		before = 0.5853329043,
		after = 0.5996088859,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|4"] = {
		before = 0.8181055748,
		after = 0.8380301917,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 18|średnio"] = {
		before = 0.4230285588,
		after = 0.4333581353,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|1"] = {
		before = 0.07589579592,
		after = 0.07840368828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|2"] = {
		before = 0.1753354306,
		after = 0.181084724,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|3"] = {
		before = 0.2812660639,
		after = 0.2904589854,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|4"] = {
		before = 0.3899544403,
		after = 0.4026769076,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 1|średnio"] = {
		before = 0.20417905,
		after = 0.2108628062,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|1"] = {
		before = 0.1488287634,
		after = 0.152241761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|2"] = {
		before = 0.3503674377,
		after = 0.3583545782,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|3"] = {
		before = 0.5684014452,
		after = 0.5813261039,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|4"] = {
		before = 0.7939183473,
		after = 0.8119453647,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 20|średnio"] = {
		before = 0.4109469737,
		after = 0.4203022324,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|1"] = {
		before = 0.1140278277,
		after = 0.1194626793,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|2"] = {
		before = 0.2683857663,
		after = 0.281082384,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|3"] = {
		before = 0.4352535315,
		after = 0.4557785981,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|4"] = {
		before = 0.6077725069,
		after = 0.6363820167,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 2|średnio"] = {
		before = 0.3147033371,
		after = 0.329565471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|1"] = {
		before = 0.1643162204,
		after = 0.1720592748,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|2"] = {
		before = 0.3915134322,
		after = 0.4098372374,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|3"] = {
		before = 0.6394177015,
		after = 0.6692567263,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|4"] = {
		before = 0.8969346095,
		after = 0.9387226536,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Hunter 5|średnio"] = {
		before = 0.4611435126,
		after = 0.4826915333,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|1"] = {
		before = 0.1743053677,
		after = 0.1852013262,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|2"] = {
		before = 0.4112009152,
		after = 0.4367678221,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|3"] = {
		before = 0.6679412763,
		after = 0.7093760279,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|4"] = {
		before = 0.9337388343,
		after = 0.9915876958,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 10|średnio"] = {
		before = 0.4826980291,
		after = 0.5126729058,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|1"] = {
		before = 0.1747568076,
		after = 0.1850262269,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|2"] = {
		before = 0.4115844317,
		after = 0.4356455927,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|3"] = {
		before = 0.6679516086,
		after = 0.7069133189,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|4"] = {
		before = 0.9332070995,
		after = 0.9875737429,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 15|średnio"] = {
		before = 0.4828713389,
		after = 0.5110659371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|1"] = {
		before = 0.174849052,
		after = 0.1850286062,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|2"] = {
		before = 0.411652608,
		after = 0.4354954761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|3"] = {
		before = 0.6679279423,
		after = 0.7065290404,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|4"] = {
		before = 0.9330541619,
		after = 0.9869111835,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 18|średnio"] = {
		before = 0.4828906079,
		after = 0.5108261623,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|1"] = {
		before = 0.07775308357,
		after = 0.08191862699,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|2"] = {
		before = 0.1784620475,
		after = 0.1879586425,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|3"] = {
		before = 0.2852236673,
		after = 0.3003586172,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|4"] = {
		before = 0.394489999,
		after = 0.4153904722,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 1|średnio"] = {
		before = 0.207343956,
		after = 0.218361406,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|1"] = {
		before = 0.1712785634,
		after = 0.1811403915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|2"] = {
		before = 0.4024689619,
		after = 0.4255251535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|3"] = {
		before = 0.6523158388,
		after = 0.6896041418,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|4"] = {
		before = 0.9106062456,
		after = 0.9625963227,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 20|średnio"] = {
		before = 0.4717941541,
		after = 0.4987901474,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|1"] = {
		before = 0.1150500337,
		after = 0.122642054,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|2"] = {
		before = 0.2690592759,
		after = 0.2866969917,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|3"] = {
		before = 0.4347923342,
		after = 0.4632141186,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|4"] = {
		before = 0.6057439892,
		after = 0.6452785128,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 2|średnio"] = {
		before = 0.3147924748,
		after = 0.3353970203,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|1"] = {
		before = 0.1614996389,
		after = 0.1728449969,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|2"] = {
		before = 0.3811745759,
		after = 0.4077973357,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|3"] = {
		before = 0.6192990424,
		after = 0.6624461999,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|4"] = {
		before = 0.865844842,
		after = 0.9260855915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Mage 5|średnio"] = {
		before = 0.4475037513,
		after = 0.4787170885,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|1"] = {
		before = 0.1466069661,
		after = 0.1400915722,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|2"] = {
		before = 0.3510743397,
		after = 0.3356006535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|3"] = {
		before = 0.5748720608,
		after = 0.5496239444,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|4"] = {
		before = 0.8076993197,
		after = 0.772295541,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 10|średnio"] = {
		before = 0.4141773049,
		after = 0.395957985,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|1"] = {
		before = 0.1450886021,
		after = 0.1366279949,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|2"] = {
		before = 0.3475245859,
		after = 0.3274283883,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|3"] = {
		before = 0.5691297778,
		after = 0.5363367048,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|4"] = {
		before = 0.7996912829,
		after = 0.7537054767,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 15|średnio"] = {
		before = 0.4100200933,
		after = 0.3863569127,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|1"] = {
		before = 0.1446706054,
		after = 0.1356210347,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|2"] = {
		before = 0.3466673716,
		after = 0.325165151,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|3"] = {
		before = 0.5678509213,
		after = 0.5327570569,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|4"] = {
		before = 0.7980039159,
		after = 0.7487859505,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 18|średnio"] = {
		before = 0.4090647108,
		after = 0.3837430125,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|1"] = {
		before = 0.06573229075,
		after = 0.06510784217,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|2"] = {
		before = 0.1522957894,
		after = 0.1508621725,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|3"] = {
		before = 0.2446647208,
		after = 0.242370456,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|4"] = {
		before = 0.3395151933,
		after = 0.3363382758,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 1|średnio"] = {
		before = 0.1775018832,
		after = 0.1758343598,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|1"] = {
		before = 0.1411948537,
		after = 0.1319283114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|2"] = {
		before = 0.337912962,
		after = 0.3159223014,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|3"] = {
		before = 0.5531245897,
		after = 0.5172581716,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|4"] = {
		before = 0.7769636799,
		after = 0.7266842501,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 20|średnio"] = {
		before = 0.3985580441,
		after = 0.3726723643,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|1"] = {
		before = 0.1398330633,
		after = 0.137596053,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|2"] = {
		before = 0.3340263164,
		after = 0.3287263812,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|3"] = {
		before = 0.5462055861,
		after = 0.5375694578,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|4"] = {
		before = 0.766751521,
		after = 0.7546520817,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Grupy na poziomie gracza (strata HP na całe starcie)|Warrior 5|średnio"] = {
		before = 0.3937219386,
		after = 0.3874869069,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric base|DPS 1 cel 60 s"] = {
		before = 238.7859663,
		after = 232.10376825103396,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric base|EHP"] = {
		before = 50.9456543,
		after = 54.24118443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|DPS 1 cel 60 s"] = {
		before = 261.494966,
		after = 249.10739044297398,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|EHP"] = {
		before = 44.6696398,
		after = 46.54695136,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|R1"] = {
		before = 1.978824082,
		after = 2.0062201464495275,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK2"] = {
		before = 2.122411965,
		after = 2.1602497561168352,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|EHP"] = {
		before = 50.9456543,
		after = 54.24118443,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|EHP"] = {
		before = 44.6696398,
		after = 46.54695136,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|DPS 1 cel 60 s"] = {
		before = 220.1115566,
		after = 225.93524275497398,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|EHP"] = {
		before = 57.93178606,
		after = 62.31032778,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK2"] = {
		before = 2.247573312,
		after = 2.2327640675997373,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|DPS 1 cel 60 s"] = {
		before = 230.638631,
		after = 237.44120419157053,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|EHP"] = {
		before = 51.1188327,
		after = 53.85400697,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK2"] = {
		before = 2.247573312,
		after = 2.2327640675997347,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Hunter base|EHP"] = {
		before = 33.58508333,
		after = 33.059374491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.eliteHunter|EHP"] = {
		before = 33.58508333,
		after = 33.059374491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter marksman.kingslayer|EHP"] = {
		before = 33.58508333,
		after = 33.059374491,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter scout.partyHunter|EHP"] = {
		before = 40.50291446,
		after = 40.87585824,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Hunter scout.tracker|EHP"] = {
		before = 40.50291446,
		after = 40.87585824,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|DPS 1 cel 60 s"] = {
		before = 358.9701842,
		after = 346.586632733,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|R1"] = {
		before = 2.17450522,
		after = 2.136880473,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|T-SK2"] = {
		before = 2.513267131,
		after = 2.493292555,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poacher|grupa 3 × 8 s"] = {
		before = 524.8951895,
		after = 511.147173774,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|DPS 1 cel 60 s"] = {
		before = 360.0500059,
		after = 368.17948328,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|R1"] = {
		before = 2.18104637,
		after = 2.130475834,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Kotwica L20 (S91)|Hunter trapper.poisoner|grupa 3 × 8 s"] = {
		before = 549.6307495,
		after = 606.386148339,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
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
		after = 1.71028152,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; 2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); 2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); lochy-R01 (owner 2026-12-15): Grimrok as the school of bosses (phase 1 only the sweep and the leap) and 4 goblins a wave solo; drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	["Kotwica L20 (S91)|Warrior base.loadout|EHP"] = {
		before = 45.87449591,
		after = 49.44198965,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior base|EHP"] = {
		before = 39.56040697,
		after = 41.74143409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior berserker.butcher|EHP"] = {
		before = 38.07910364,
		after = 40.00837192,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior berserker.butcher|T-SK3"] = {
		before = 1.209737443,
		after = 1.217407564,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Kotwica L20 (S91)|Warrior berserker.butcher|grupa 3 × 8 s"] = {
		before = 615.8519613,
		after = 622.5906933,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Kotwica L20 (S91)|Warrior berserker.fury|EHP"] = {
		before = 38.07910364,
		after = 40.00837192,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior berserker.fury|T-SK3"] = {
		before = 1.209737443,
		after = 1.217407564,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Kotwica L20 (S91)|Warrior berserker.fury|grupa 3 × 8 s"] = {
		before = 615.8519613,
		after = 622.5906933,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Kotwica L20 (S91)|Warrior guardian.defender|EHP"] = {
		before = 59.74441231,
		after = 64.8188291,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior guardian.loner|EHP"] = {
		before = 59.74441231,
		after = 64.8188291,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior standard.commander|EHP"] = {
		before = 58.71819304,
		after = 63.66566829,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|Warrior standard.warden|EHP"] = {
		before = 58.71819304,
		after = 63.66566829,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Cleric 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1102713103,
		after = 0.1029467659,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Cleric 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.3210104434,
		after = 0.3001010355,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Hunter 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1488287634,
		after = 0.152241761,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Hunter 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.4109469737,
		after = 0.4203022324,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Mage 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1712785634,
		after = 0.1811403915,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Mage 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.4717941541,
		after = 0.4987901474,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Warrior 20: 1 na 1 s / HP, grupa|T-SK2"] = {
		before = 0.1411948537,
		after = 0.1319283114,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Kotwica L20 (S91)|konwencja Warrior 20: 1 na 1 s / HP, grupa|T-SK3"] = {
		before = 0.3985580441,
		after = 0.3726723643,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=0 HP"] = {
		before = 0.1179608382,
		after = 0.1103299874,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=4 HP"] = {
		before = 0.1964045612,
		after = 0.1920032241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|k=9 HP"] = {
		before = 0.558899507,
		after = 0.5808215663,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|10|start HP"] = {
		before = 0.7415585207,
		after = 0.7930271895,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=0 HP"] = {
		before = 0.1228320918,
		after = 0.114064008,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|k=4 HP"] = {
		before = 0.1791863754,
		after = 0.1719230365,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|14|start HP"] = {
		before = 1.066290048,
		after = 1.141804301,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=0 HP"] = {
		before = 0.1238722795,
		after = 0.1149485678,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|k=4 HP"] = {
		before = 0.177224968,
		after = 0.1696194183,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|15|start HP"] = {
		before = 1.145380495,
		after = 1.226801938,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=0 HP"] = {
		before = 0.1247136513,
		after = 0.1151924076,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=4 HP"] = {
		before = 0.1643847467,
		after = 0.1555470359,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|k=9 HP"] = {
		before = 0.2496459971,
		after = 0.2439388868,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|20|start HP"] = {
		before = 1.524696043,
		after = 1.634642887,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=0 HP"] = {
		before = 0.09871832486,
		after = 0.09402496481,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=4 HP"] = {
		before = 0.2451212867,
		after = 0.2505620843,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|k=9 HP"] = {
		before = 0.2451212867,
		after = 0.2505620843,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Luka sprzętowa (Wojownik, przedmioty o k poziomów za nisko)|5|start HP"] = {
		before = 0.3438363284,
		after = 0.3665647362,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 10|Heroiczny"] = {
		before = 0.2388757873,
		after = 0.2536390512,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 10|Legendarny"] = {
		before = 0.2814320559,
		after = 0.300124167,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 10|Mityczny"] = {
		before = 0.3269547137,
		after = 0.3500566502,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 10|Unikatowy"] = {
		before = 0.1265842278,
		after = 0.1352150544,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 20|Heroiczny"] = {
		before = 0.2373218694,
		after = 0.2523860093,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 20|Legendarny"] = {
		before = 0.2936039924,
		after = 0.3124233348,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 20|Mityczny"] = {
		before = 0.3512942387,
		after = 0.3752364478,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 20|Unikatowy"] = {
		before = 0.1217435692,
		after = 0.1288772924,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 5|Heroiczny"] = {
		before = 0.2140841302,
		after = 0.2270998832,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 5|Legendarny"] = {
		before = 0.227406493,
		after = 0.2416609686,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 5|Mityczny"] = {
		before = 0.3395684628,
		after = 0.3610159899,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Moc przedmiotów (pełny komplet tej rzadkości vs Zwykły, ten sam ilvl)|Warrior 5|Unikatowy"] = {
		before = 0.1247364457,
		after = 0.1302619222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|EXP/h"] = {
		before = 2038.686544,
		after = 2052.005736,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|s/zabicie"] = {
		before = 25.60085914,
		after = 25.43468868,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|złoto/h"] = {
		before = 436.8614024,
		after = 439.7155148,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|EXP/h"] = {
		before = 5657.545977,
		after = 5865.644317,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|godziny"] = {
		before = 0.06929277402,
		after = 0.06614000071,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|odpoczynek"] = {
		before = 0.7728238881,
		after = 0.7648290423,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|s/zabicie"] = {
		before = 47.63796902,
		after = 46.01847391,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|złoto/h"] = {
		before = 2267.099169,
		after = 2346.883563,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|EXP/h"] = {
		before = 6262.045972,
		after = 6511.707245,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|godziny"] = {
		before = 0.07480722665,
		after = 0.07119161065,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|odpoczynek"] = {
		before = 0.7726177533,
		after = 0.763914909,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|s/zabicie"] = {
		before = 47.90459881,
		after = 46.13868356,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|złoto/h"] = {
		before = 2479.92892,
		after = 2574.845896,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|EXP/h"] = {
		before = 6279.181592,
		after = 6547.503722,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|godziny"] = {
		before = 0.08781484679,
		after = 0.08334107859,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|odpoczynek"] = {
		before = 0.7725994039,
		after = 0.763281978,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|s/zabicie"] = {
		before = 48.19583501,
		after = 46.2988053,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|złoto/h"] = {
		before = 2689.029041,
		after = 2799.208299,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|EXP/h"] = {
		before = 6723.827698,
		after = 7021.653012,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|godziny"] = {
		before = 0.09530035672,
		after = 0.09030995331,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|odpoczynek"] = {
		before = 0.771854996,
		after = 0.7621513095,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|s/zabicie"] = {
		before = 47.58005437,
		after = 45.6388962,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|złoto/h"] = {
		before = 2839.454264,
		after = 2960.22471,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|EXP/h"] = {
		before = 7153.507713,
		after = 7491.330512,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|godziny"] = {
		before = 0.1029506977,
		after = 0.09728665371,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|odpoczynek"] = {
		before = 0.7871258671,
		after = 0.7774488648,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|s/zabicie"] = {
		before = 51.86832822,
		after = 49.6129817,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|złoto/h"] = {
		before = 2985.366892,
		after = 3121.078082,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|EXP/h"] = {
		before = 7979.071857,
		after = 8370.876284,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|godziny"] = {
		before = 0.1051092028,
		after = 0.09914848323,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|odpoczynek"] = {
		before = 0.7857867665,
		after = 0.7756470123,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|s/zabicie"] = {
		before = 50.60480212,
		after = 48.31769081,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|złoto/h"] = {
		before = 3278.471819,
		after = 3433.657835,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|EXP/h"] = {
		before = 8933.932811,
		after = 9387.570497,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|godziny"] = {
		before = 0.1060076999,
		after = 0.09983682521,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|odpoczynek"] = {
		before = 0.7852415756,
		after = 0.7747043317,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|s/zabicie"] = {
		before = 50.59393521,
		after = 48.22761968,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|złoto/h"] = {
		before = 3497.787724,
		after = 3669.408663,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|EXP/h"] = {
		before = 9315.696446,
		after = 9802.149608,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|godziny"] = {
		before = 0.1139878476,
		after = 0.107205344,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|odpoczynek"] = {
		before = 0.7949593863,
		after = 0.7846038211,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|s/zabicie"] = {
		before = 49.25647178,
		after = 46.88837682,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|złoto/h"] = {
		before = 3604.844787,
		after = 3786.90728,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|godziny"] = {
		before = 0.02293363939,
		after = 0.02279264828,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|s/zabicie"] = {
		before = 51.61023742,
		after = 52.00920909,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|złoto/h"] = {
		before = 650.1051603,
		after = 645.1180908,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|EXP/h"] = {
		before = 2284.534234,
		after = 2317.246668,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|godziny"] = {
		before = 0.04829409666,
		after = 0.04711761844,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|s/zabicie"] = {
		before = 56.73103517,
		after = 56.0163455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|złoto/h"] = {
		before = 996.2500659,
		after = 1008.960814,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|EXP/h"] = {
		before = 3385.882899,
		after = 3445.506454,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|godziny"] = {
		before = 0.04521145467,
		after = 0.04396744475,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|odpoczynek"] = {
		before = 0.7543135369,
		after = 0.7499871319,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|s/zabicie"] = {
		before = 46.55790506,
		after = 45.75223313,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|złoto/h"] = {
		before = 1456.084962,
		after = 1481.725826,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|EXP/h"] = {
		before = 3514.544987,
		after = 3320.108336,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|godziny"] = {
		before = 0.05765011458,
		after = 0.06039220775,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|odpoczynek"] = {
		before = 0.7742575723,
		after = 0.768882241,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|s/zabicie"] = {
		before = 50.14533775,
		after = 48.97905868,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|złoto/h"] = {
		before = 1563.807202,
		after = 1601.044251,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|EXP/h"] = {
		before = 4030.721649,
		after = 3827.837503,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|godziny"] = {
		before = 0.06426896666,
		after = 0.06697219173,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|odpoczynek"] = {
		before = 0.7755129679,
		after = 0.7693258064,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|s/zabicie"] = {
		before = 51.12029641,
		after = 49.74914377,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|złoto/h"] = {
		before = 1753.122863,
		after = 1801.441263,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|EXP/h"] = {
		before = 4207.829017,
		after = 4004.684061,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|godziny"] = {
		before = 0.0765878946,
		after = 0.07963680641,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|odpoczynek"] = {
		before = 0.8050685177,
		after = 0.7989112284,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|s/zabicie"] = {
		before = 46.56054589,
		after = 45.1348733,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|złoto/h"] = {
		before = 1796.51144,
		after = 1853.257741,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|h"] = {
		before = 0.1495426638,
		after = 0.1444377222,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|m (średnia h z 5 poziomów)"] = {
		before = 0.1285062259,
		after = 0.1251224415,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|11|h"] = {
		before = 0.1613851468,
		after = 0.1554133475,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|11|m (średnia h z 5 poziomów)"] = {
		before = 0.1401307107,
		after = 0.135888228,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|12|h"] = {
		before = 0.1716426666,
		after = 0.1648611976,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|12|m (średnia h z 5 poziomów)"] = {
		before = 0.1510600866,
		after = 0.1459736177,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|13|h"] = {
		before = 0.1823654441,
		after = 0.1748921507,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|13|m (średnia h z 5 poziomów)"] = {
		before = 0.1615292393,
		after = 0.1556519296,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|14|h"] = {
		before = 0.192549714,
		after = 0.1842803409,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|14|m (średnia h z 5 poziomów)"] = {
		before = 0.1714971271,
		after = 0.1647769518,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|h"] = {
		before = 0.1965525686,
		after = 0.1877805944,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|15|m (średnia h z 5 poziomów)"] = {
		before = 0.180899108,
		after = 0.1734455263,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|16|h"] = {
		before = 0.2066082346,
		after = 0.1970667895,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|16|m (średnia h z 5 poziomów)"] = {
		before = 0.1899437256,
		after = 0.1817762146,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|17|h"] = {
		before = 0.2151526808,
		after = 0.2050371834,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|17|m (średnia h z 5 poziomów)"] = {
		before = 0.1986457284,
		after = 0.1898114118,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|18|h"] = {
		before = 0.2241978376,
		after = 0.2134830432,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|18|m (średnia h z 5 poziomów)"] = {
		before = 0.2070122071,
		after = 0.1975295903,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|19|h"] = {
		before = 0.2313562011,
		after = 0.220027606,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|19|m (średnia h z 5 poziomów)"] = {
		before = 0.2147735045,
		after = 0.2046790433,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|h"] = {
		before = 0.04504205797,
		after = 0.04534399985,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|3|m (średnia h z 5 poziomów)"] = {
		before = 0.01501401932,
		after = 0.01511466662,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|h / h − 1"] = {
		before = 1.726292827,
		after = 1.71131059,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|4|m / m − 1"] = {
		before = 2.04471962,
		after = 2.033482942,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|h"] = {
		before = 0.08659581014,
		after = 0.08552962688,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|h / h − 1"] = {
		before = 1.113689663,
		after = 1.102219049,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|5|m / m − 1"] = {
		before = 1.364152011,
		after = 1.356554203,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|h"] = {
		before = 0.1032627227,
		after = 0.1015844147,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|6|m (średnia h z 5 poziomów)"] = {
		before = 0.06253127446,
		after = 0.06201114171,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|h"] = {
		before = 0.1169957872,
		after = 0.1144342494,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|h / h − 1"] = {
		before = 1.132991501,
		after = 1.126494155,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|m (średnia h z 5 poziomów)"] = {
		before = 0.0859304319,
		after = 0.08489799158,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|h"] = {
		before = 0.1300196807,
		after = 0.1265005913,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|m (średnia h z 5 poziomów)"] = {
		before = 0.1029259564,
		after = 0.1011293099,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|m / m − 1"] = {
		before = 1.197782371,
		after = 1.191186128,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|h"] = {
		before = 0.1427102751,
		after = 0.1386552299,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|m (średnia h z 5 poziomów)"] = {
		before = 0.1159168551,
		after = 0.1133408224,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19 z rodzajami Łąk (`kindAt`)|h"] = {
		before = 2.78995164,
		after = 2.711442077,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19 z zadaniem Grimroka|h"] = {
		before = 1.756420319,
		after = 1.701311133,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Tempo: model okna od 1. poziomu (S91)|suma 1–19|h"] = {
		before = 2.633735273,
		after = 2.536925755,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 3|HP"] = {
		before = 0.6652563849,
		after = 0.6755049414,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 5|HP"] = {
		before = 0.6179435397,
		after = 0.6105346687,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Cleric 6|HP"] = {
		before = 0.6322314852,
		after = 0.6204546044,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 3|HP"] = {
		before = 0.8335844038,
		after = 0.8821662738,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 5|HP"] = {
		before = 0.8559125632,
		after = 0.8957182487,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Hunter 6|HP"] = {
		before = 0.8432881949,
		after = 0.8799434035,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 3|HP"] = {
		before = 0.829044861,
		after = 0.8909965042,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 5|HP"] = {
		before = 0.8324758356,
		after = 0.8903047898,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Mage 6|HP"] = {
		before = 0.8640454354,
		after = 0.9214161631,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 3|HP"] = {
		before = 0.7492406651,
		after = 0.7565946579,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 5|HP"] = {
		before = 0.7320561459,
		after = 0.7205288363,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Trzy wilki na poziomie gracza (bez umiejętności)|Warrior 6|HP"] = {
		before = 0.7559144055,
		after = 0.7387608016,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|EHP"] = {
		before = 40.75787348,
		after = 41.62119522,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|EHP"] = {
		before = 43.24106717,
		after = 44.76526882,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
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
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|EHP"] = {
		before = 51.84930258,
		after = 54.47623455,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|EHP"] = {
		before = 55.64712198,
		after = 59.39026788,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|EHP"] = {
		before = 46.05427456,
		after = 47.49258932,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|EHP"] = {
		before = 49.23167349,
		after = 51.50554599,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 10|EHP"] = {
		before = 31.59275616,
		after = 30.693500865,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 15|EHP"] = {
		before = 32.62154915,
		after = 31.973986086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter base 5|EHP"] = {
		before = 30.89777101,
		after = 29.83190999,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 10|EHP"] = {
		before = 31.29841371,
		after = 30.69350086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.eliteHunter 15|EHP"] = {
		before = 32.62154915,
		after = 31.973986086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 10|EHP"] = {
		before = 31.29841371,
		after = 30.69350086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter marksman.kingslayer 15|EHP"] = {
		before = 32.62154915,
		after = 31.973986086,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.partyHunter 10|EHP"] = {
		before = 36.98404523,
		after = 36.72529987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter scout.tracker 10|EHP"] = {
		before = 36.98404523,
		after = 36.72529987,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 10|EHP"] = {
		before = 32.84739397,
		after = 32.013338116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|DPS 1 cel 60 s"] = {
		before = 203.3085803,
		after = 200.074644654,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poacher 15|EHP"] = {
		before = 34.06784968,
		after = 33.470392582,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 10|EHP"] = {
		before = 32.84739397,
		after = 32.013338116,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|DPS 1 cel 60 s"] = {
		before = 204.4441094,
		after = 228.87128008,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|EHP"] = {
		before = 34.06784968,
		after = 33.470392582,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|R1"] = {
		before = 1.960026737,
		after = 2.09304661,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Hunter trapper.poisoner 15|T-SK2"] = {
		before = 2.443872077,
		after = 2.479032572,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed; Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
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
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|EHP"] = {
		before = 37.30029329,
		after = 38.41882174,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|T-SK3"] = {
		before = 1.22021188,
		after = 1.228417592,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 10|grupa 3 × 8 s"] = {
		before = 162.9697976,
		after = 164.8256696,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 15|EHP"] = {
		before = 38.37994662,
		after = 40.04863996,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 5|DPS 1 cel 60 s"] = {
		before = 47.50985116,
		after = 47.78359708,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 5|R1"] = {
		before = 1.790632359,
		after = 1.800949762,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 5|T-SK3"] = {
		before = 1.3920304,
		after = 1.39989497,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base 5|grupa 3 × 8 s"] = {
		before = 72.68438459,
		after = 73.45429499,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 10|EHP"] = {
		before = 42.69247903,
		after = 44.80470063,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 15|EHP"] = {
		before = 44.32259755,
		after = 47.18970089,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior base.loadout 5|EHP"] = {
		before = 36.09829117,
		after = 36.79397558,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 10|EHP"] = {
		before = 33.3837625,
		after = 34.38484546,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 10|T-SK2"] = {
		before = 2.182126966,
		after = 2.194976541,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 10|T-SK3"] = {
		before = 1.229212325,
		after = 1.239578664,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 10|grupa 3 × 8 s"] = {
		before = 167.8758629,
		after = 170.2884965,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 15|EHP"] = {
		before = 37.1351916,
		after = 38.74976515,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 15|T-SK2"] = {
		before = 2.632537196,
		after = 2.649249292,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 15|T-SK3"] = {
		before = 1.213109774,
		after = 1.221639191,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.butcher 15|grupa 3 × 8 s"] = {
		before = 345.3332237,
		after = 349.9689615,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 10|EHP"] = {
		before = 33.3837625,
		after = 34.38484546,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 10|T-SK2"] = {
		before = 2.182126966,
		after = 2.194976541,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 10|T-SK3"] = {
		before = 1.229212325,
		after = 1.239578664,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 10|grupa 3 × 8 s"] = {
		before = 167.8758629,
		after = 170.2884965,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 15|EHP"] = {
		before = 37.1351916,
		after = 38.74976515,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 15|T-SK2"] = {
		before = 2.632537196,
		after = 2.649249292,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 15|T-SK3"] = {
		before = 1.213109774,
		after = 1.221639191,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior berserker.fury 15|grupa 3 × 8 s"] = {
		before = 345.3332237,
		after = 349.9689615,
		why = "2026-12-11: DoT/HoT deliver every tick (owner), totals trimmed",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior guardian.defender 10|EHP"] = {
		before = 50.47613076,
		after = 53.27200936,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior guardian.defender 15|EHP"] = {
		before = 53.35018347,
		after = 57.40238011,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior guardian.loner 10|EHP"] = {
		before = 50.47613076,
		after = 53.27200936,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior guardian.loner 15|EHP"] = {
		before = 53.04283993,
		after = 56.81441857,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior standard.commander 10|EHP"] = {
		before = 44.29066959,
		after = 46.91926256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior standard.commander 15|EHP"] = {
		before = 50.56851317,
		after = 54.38755726,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior standard.warden 10|EHP"] = {
		before = 44.29066959,
		after = 46.91926256,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Warrior standard.warden 15|EHP"] = {
		before = 50.56851317,
		after = 54.38755726,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner)",
	},
	["Złoto 1→20 (Wojownik)|10|ze sprzedaży dropu"] = {
		before = 82.56756972,
		after = 121.437048,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|11|ze sprzedaży dropu"] = {
		before = 94.70936832,
		after = 140.9931453,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|12|ze sprzedaży dropu"] = {
		before = 117.5924621,
		after = 176.8752766,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|13|ze sprzedaży dropu"] = {
		before = 120.7155324,
		after = 192.2451475,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|14|ze sprzedaży dropu"] = {
		before = 143.2060133,
		after = 219.8896662,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|15|mikstury"] = {
		before = 18.27812669,
		after = 9.849657785,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|15|ze sprzedaży dropu"] = {
		before = 157.9288793,
		after = 244.4540214,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|16|mikstury"] = {
		before = 18.4383317,
		after = 9.936562578,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|16|ze sprzedaży dropu"] = {
		before = 167.4624501,
		after = 260.8610704,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|17|mikstury"] = {
		before = 20.3646957,
		after = 10.97469535,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|17|ze sprzedaży dropu"] = {
		before = 201.3197188,
		after = 311.2617273,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|18|ze sprzedaży dropu"] = {
		before = 212.3952404,
		after = 334.726718,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|19|ze sprzedaży dropu"] = {
		before = 229.261811,
		after = 363.6559251,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|1|ze sprzedaży dropu"] = {
		before = 3.776130176,
		after = 4.424493466,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|2|ze sprzedaży dropu"] = {
		before = 5.576021134,
		after = 6.96896299,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|3|ze sprzedaży dropu"] = {
		before = 8.957714907,
		after = 11.50835241,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|4|ze sprzedaży dropu"] = {
		before = 17.60349483,
		after = 24.08173078,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|5|mikstury"] = {
		before = 7.491279674,
		after = 5.383299381,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|5|ze sprzedaży dropu"] = {
		before = 26.39774728,
		after = 36.48570738,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|6|ze sprzedaży dropu"] = {
		before = 33.88955272,
		after = 48.29959037,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|7|mikstury"] = {
		before = 7.357827265,
		after = 2.959250392,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|7|ze sprzedaży dropu"] = {
		before = 46.45088325,
		after = 72.45724584,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|8|mikstury"] = {
		before = 8.046146355,
		after = 3.230874905,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|8|ze sprzedaży dropu"] = {
		before = 55.6861365,
		after = 88.5212211,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|9|ze sprzedaży dropu"] = {
		before = 78.98005002,
		after = 128.1677766,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|suma|mikstury"] = {
		before = 177.8305576,
		after = 139.3477266,
		why = "2026-12-11: armour x2.2 + monster physical hits x1.15 (owner); Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|suma|ze sprzedaży dropu"] = {
		before = 1804.476776,
		after = 2787.314827,
		why = "owner 2026-12-10: items must be worth something (Data/ItemValue perLevel 8, Rarities.sellMul 1/2.5/6/15/40 used once); the gold profile 1.9 -> 2.3 keeps its 1.5x lead",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|walka min"] = {
		before = 4.057716802,
		after = 5.492464336,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145; Łowca A P6a: the Hunter's Drzewka 2.0 tree",
	},
	["Grimrok w modelu S83 / S87 (S91)|5|walka min"] = {
		before = 4.11942388,
		after = 5.4990599455,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3 z węzłami|walka min"] = {
		before = 6.1063346055,
		after = 7.118959772,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4|walka min"] = {
		before = 5.0621943974,
		after = 6.3103607597,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok bez wsparcia (S91)|5|walka s"] = {
		before = 141.7199113,
		after = 189.3337075,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok bez wsparcia (S91)|3|walka s"] = {
		before = 209.0035485012,
		after = 243.706016655,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|3|walka min"] = {
		before = 6.1561537087,
		after = 7.1317310231,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49)",
	},
	["Grimrok bez wsparcia (S91)|4|walka s"] = {
		before = 179.3597051,
		after = 223.8819771,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); Łowca A P6a: the Hunter's Drzewka 2.0 tree (hooks instead of +% nodes, new model builds; P8 rebalances)",
	},
	["Grimrok w modelu S83 / S87 (S91)|4 z węzłami|walka min"] = {
		before = 4.9693301954,
		after = 6.301064992,
		why = "2026-12-15 dungeon audit: one golden circle rule (Data/Bosses.SPLIT, 0.4 of the own HP) and the party HP rows (Data/Bosses.FEW, Grimrok partyHp 0.49); drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień zamiast węzłów S145",
	},
	-- drzewka 2.0 Kapłana (pakiet 0): docs/DECYZJE.md „Kapłan: drzewko 2.0”
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK4 / T-SK5"] = {
		before = 0.1807086882451721,
		after = 0.19773029778022666,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.644128816422985,
		after = 36.98364461647383,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.644128816422985,
		after = 36.98364461647383,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|pojedyncza s"] = {
		before = 32.911459094927636,
		after = 35.133967819661684,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|pojedyncza s"] = {
		before = 32.858983771884205,
		after = 35.073987916748194,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|pojedyncza s"] = {
		before = 32.858983771884205,
		after = 35.073987916748194,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.59131825576544,
		after = 36.92309801635528,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 18 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.59131825576544,
		after = 36.92309801635528,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 fortune.plunder|1 na 1 s"] = {
		before = 9.710096600704553,
		after = 10.36464831681677,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 18 slayer.solo|1 na 1 s"] = {
		before = 9.710096600704553,
		after = 10.36464831681677,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric fortune.plunder|pojedyncza s"] = {
		before = 34.78788664568138,
		after = 37.13291696208377,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 fortune.plunder|1 na 1 s"] = {
		before = 9.634059826042666,
		after = 10.283485949342655,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 slayer.solo|1 na 1 s"] = {
		before = 9.634059826042666,
		after = 10.283485949342655,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 10 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.60791075209955,
		after = 37.92872430205018,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout boar 10 Cleric slayer.solo|pojedyncza s"] = {
		before = 37.396043402132555,
		after = 39.83340191065144,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 10 slayer.solo|1 na 1 s"] = {
		before = 8.97030735908467,
		after = 9.554964263308063,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric slayer.solo|pojedyncza s"] = {
		before = 33.92262289023897,
		after = 36.12948497417644,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.71820146341937,
		after = 38.04187627981281,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.983727444858516,
		after = 38.324676256326995,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.18391176643433,
		after = 36.40777219733617,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.728544334981514,
		after = 36.98364461647383,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.728544334981514,
		after = 36.98364461647383,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric slayer.solo|pojedyncza s"] = {
		before = 35.70902584725679,
		after = 38.027793759416326,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric slayer.solo|pojedyncza s"] = {
		before = 33.153162367437474,
		after = 35.30596511856978,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 slayer.solo|1 na 1 s"] = {
		before = 9.514362403791976,
		after = 10.13217814429795,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|pojedyncza s"] = {
		before = 32.9916527087067,
		after = 35.133967819661684,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinScout 17 Cleric slayer.solo|pojedyncza s"] = {
		before = 34.87265245134824,
		after = 37.13291696208377,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|para HP"] = {
		before = 1.3192864917840343,
		after = 1.4047359525921623,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|para HP"] = {
		before = 1.2870398134607717,
		after = 1.3702424766481354,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|para HP"] = {
		before = 1.2870398134607717,
		after = 1.3702424766481354,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5208431593267241,
		after = 0.5538733871735964,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5208431593267241,
		after = 0.5538733871735964,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|pojedyncza HP"] = {
		before = 0.5079775862430829,
		after = 0.540128335618647,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric fortune.plunder|spotkanie HP"] = {
		before = 0.5079775862430829,
		after = 0.540128335618647,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5079775862430829,
		after = 0.540128335618647,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 18 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5079775862430829,
		after = 0.540128335618647,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|para HP"] = {
		before = 1.3223697197513382,
		after = 1.4047359525921623,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|pojedyncza HP"] = {
		before = 0.5220349716717143,
		after = 0.5538733871735964,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_cave goblinShaman 16 Cleric slayer.solo|spotkanie HP"] = {
		before = 0.5220349716717143,
		after = 0.5538733871735964,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|grupa 3 × 8 s"] = {
		before = 518.4614067244457,
		after = 491.28223525780885,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 15 fortune.plunder|1 na 1 s"] = {
		before = 9.65951993071709,
		after = 10.13217814429795,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 15 Cleric fortune.plunder|pojedyncza s"] = {
		before = 33.65896936266881,
		after = 35.30596511856978,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 14 Cleric fortune.plunder|pojedyncza s"] = {
		before = 36.25382681876771,
		after = 38.027793759416326,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|grupa 3 × 8 s"] = {
		before = 243.56129277294025,
		after = 234.13798294569315,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|DPS 1 cel 60 s"] = {
		before = 159.1437637682241,
		after = 153.1330022862845,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|grupa 3 × 8 s"] = {
		before = 398.5182634120199,
		after = 384.23289891879307,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|grupa 3 × 8 s"] = {
		before = 228.81283881311455,
		after = 221.04460893588364,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|DPS 1 cel 60 s"] = {
		before = 246.3007310695658,
		after = 237.9521602179313,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|DPS 1 cel 60 s"] = {
		before = 216.75419290092896,
		after = 209.4562747629307,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric base|grupa 3 × 8 s"] = {
		before = 457.23085284812305,
		after = 442.394142773664,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|DPS 1 cel 60 s"] = {
		before = 80.45571859030586,
		after = 82.90394316186354,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 12 Cleric fortune.plunder|pojedyncza s"] = {
		before = 35.06404216172836,
		after = 36.12948497417644,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_hideout bandit 12 Cleric fortune.plunder|pojedyncza s"] = {
		before = 36.92003787875795,
		after = 38.04187627981281,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow goblinScout 13 Cleric fortune.plunder|pojedyncza s"] = {
		before = 37.19449820685057,
		after = 38.324676256326995,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elity z prawdziwych spawnerów Łąk (S91)|meadows_burrow koboldMiner 13 Cleric fortune.plunder|pojedyncza s"] = {
		before = 35.33412281560201,
		after = 36.40777219733617,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Gracz z węzłami rzędów 1–3 (S91)|Cleric 20 healer.dungeon|1 na 1 s"] = {
		before = 9.981233153107263,
		after = 10.283485949342655,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|DPS 1 cel 60 s"] = {
		before = 76.95764386898823,
		after = 79.07534187907764,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|DPS 1 cel 60 s"] = {
		before = 138.38724330785877,
		after = 142.13646961098252,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|DPS 1 cel 60 s"] = {
		before = 132.17017913263038,
		after = 135.3561079864303,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|grupa 3 × 8 s"] = {
		before = 117.66187924920006,
		after = 120.11847518409887,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|grupa 3 × 8 s"] = {
		before = 366.41361629844175,
		after = 373.6569584898753,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|grupa 3 × 8 s"] = {
		before = 211.79244236641716,
		after = 215.6147489292164,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|grupa 3 × 8 s"] = {
		before = 112.54614536880008,
		after = 114.57126318625419,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|grupa 3 × 8 s"] = {
		before = 349.6893433553593,
		after = 355.55023362913255,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|grupa 3 × 8 s"] = {
		before = 202.27764046310065,
		after = 205.32923970467778,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.dungeon|T-SK4 / T-SK5"] = {
		before = 0.22077212551589,
		after = 0.22364319849480793,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|T-SK4 / T-SK5"] = {
		before = 0.21379952653486703,
		after = 0.2164898158713703,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|T-SK2"] = {
		before = 1.9630288673595333,
		after = 1.9383667294678621,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|T-SK2"] = {
		before = 1.9630288673595313,
		after = 1.9383667294678628,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|T-SK2"] = {
		before = 1.83837890625,
		after = 1.858955816549877,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Elita II jaskiń Łąk (S91)|meadows_cave goblinShaman 16 z węzłami|4 graczy HP"] = {
		before = 0.6865670518,
		after = 0.6974062632,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|T-SK2"] = {
		before = 1.9629056895478312,
		after = 1.9828604418621922,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Grimrok w modelu S83 / S87 (S91)|5 z węzłami|fazy tarczy s"] = {
		before = 24.27942186,
		after = 24.61436897,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric fortune.plunder|T-SK3"] = {
		before = 1.8485474506180817,
		after = 1.8315512294199172,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 10|T-SK2"] = {
		before = 1.838378906250002,
		after = 1.8223196961445414,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 10|T-SK2"] = {
		before = 1.8383789062500029,
		after = 1.822319696144543,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|R1"] = {
		before = 1.7452256944444449,
		after = 1.7593163989024412,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.bulwark 15|R1"] = {
		before = 1.8473462503029696,
		after = 1.8340745520891366,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric slayer.solo 15|R1"] = {
		before = 1.8473462503029696,
		after = 1.8340745520891384,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 15|R1"] = {
		before = 1.8472477080536085,
		after = 1.8605112209531538,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric base|T-SK4 / T-SK5"] = {
		before = 0.19592929361880773,
		after = 0.19730724370277075,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK4 / T-SK5"] = {
		before = 0.19513820659109993,
		after = 0.19629024866183875,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK4 / T-SK5"] = {
		before = 0.1947880533165407,
		after = 0.19593697670025184,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Warstwa umiejętności na 5 / 10 / 15 / 20 (S91)|Cleric fortune.plunder 10|DPS 1 cel 60 s"] = {
		before = 85.42275750855,
		after = 85.90313309731768,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.bulwark|T-SK3"] = {
		before = 1.477366705149724,
		after = 1.4692987370482966,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric slayer.solo|T-SK3"] = {
		before = 1.477366705149724,
		after = 1.4692987370482968,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric base|T-SK3"] = {
		before = 1.7861947650556838,
		after = 1.7767341903786407,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kotwica L20 (S91)|Cleric healer.solo|T-SK2"] = {
		before = 2.0222847428902107,
		after = 2.012163111772485,
		why = "drzewka 2.0 Kapłana (pakiet 0, 2026-12-15): nowy pień 10/15/20 (Znak, Spokojny Oddech, Opiekun, Kość Losu od 10) zamiast węzłów S145; Leczenie +12 %",
	},
	["Kara złota za różnicę poziomów (gracz 20)|10|EXP"] = {
		before = 35.39125,
		after = 35.10375,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|14|EXP"] = {
		before = 177.8795,
		after = 176.4345,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|15|EXP"] = {
		before = 227.735,
		after = 225.885,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|18|EXP"] = {
		before = 283.13,
		after = 280.83,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Kara złota za różnicę poziomów (gracz 20)|20|EXP"] = {
		before = 322.522,
		after = 319.902,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|20|EXP"] = {
		before = 322.522,
		after = 319.902,
		why = "2026-12-15 Q-fabula: story 14% (SPOJNE §1), MONSTER_EXP_MUL[20] regenerated; Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	["Drop: poziom przedmiotów i rzadkości|1|Unikatowe do klasy/poziom"] = {
		before = 0.04994701876,
		after = 0.05122455511,
		why = "Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Drop: poziom przedmiotów i rzadkości|1|zabicia (grind + questy)"] = {
		before = 0.9793533091,
		after = 1.004403041,
		why = "Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests; Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|h / h − 1"] = {
		before = 1.111319337,
		after = 1.105443449,
		why = "Q-poboczne + Q-fabula 2026-12-15: side arcs reworked (side 8%), story 10% -> 14% with 24 new story quests",
	},
	-- Q-pierwsza-godzina (2026-12-16): the thaw package 1-20 (SPOJNE §9)
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|godziny"] = {
		before = 0.005940498411,
		after = 0.005840615949,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|1 wolf|zabicia"] = {
		before = 0.8353545545,
		after = 0.8266748488,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|10 bandit|zabicia"] = {
		before = 5.236453014,
		after = 5.174096017,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|11 bandit|zabicia"] = {
		before = 5.621715298,
		after = 5.5547705,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|12 bandit|zabicia"] = {
		before = 6.559352035,
		after = 6.480251078,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|13 koboldMiner|zabicia"] = {
		before = 7.210611436,
		after = 7.12365677,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|14 goblinScout|zabicia"] = {
		before = 7.145449341,
		after = 7.059280482,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|15 goblinScout|zabicia"] = {
		before = 7.477415465,
		after = 7.387243339,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|16 goblinScout|zabicia"] = {
		before = 7.542953877,
		after = 7.452421934,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|17 caveSpider|zabicia"] = {
		before = 8.331011878,
		after = 8.231021515,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|godziny"] = {
		before = 0.1269941534,
		after = 0.1254699458,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|18 goblinShaman|zabicia"] = {
		before = 8.718735722,
		after = 8.614091826,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|godziny"] = {
		before = 0.1312701667,
		after = 0.1296946376,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|19 goblinShaman|zabicia"] = {
		before = 9.028006949,
		after = 8.919651121,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|godziny"] = {
		before = 0.01148894855,
		after = 0.01138233998,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|2 wolf|zabicia"] = {
		before = 1.111021557,
		after = 1.099477549,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|3 wolf|zabicia"] = {
		before = 1.599703972,
		after = 1.57767317,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|godziny"] = {
		before = 0.03891205215,
		after = 0.0383737645,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|4 wolf|zabicia"] = {
		before = 2.647220134,
		after = 2.615684009,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|5 lynx|zabicia"] = {
		before = 3.064614412,
		after = 3.028105902,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|6 swampToad|zabicia"] = {
		before = 3.495888326,
		after = 3.459564491,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|EXP/zabicie"] = {
		before = 48.95501261,
		after = 45.17105028,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|7 boar|zabicia"] = {
		before = 4.138777837,
		after = 4.438875588,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|EXP/zabicie"] = {
		before = 57.23657928,
		after = 52.8976773,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|8 boar|zabicia"] = {
		before = 4.525957325,
		after = 4.846312357,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|EXP/zabicie"] = {
		before = 54.42189335,
		after = 50.20858547,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo (Wojownik): zabicia i czas na poziom|9 carrionCrow|zabicia"] = {
		before = 5.921674999,
		after = 6.351906677,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo: model okna od 1. poziomu (S91)|10|h / h − 1"] = {
		before = 1.047875941,
		after = 1.041704106,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo: model okna od 1. poziomu (S91)|7|EXP zadań poziomu"] = {
		before = 1256.222031,
		after = 1287.921607,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo: model okna od 1. poziomu (S91)|8|EXP zadań poziomu"] = {
		before = 1606.423745,
		after = 1646.952969,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Tempo: model okna od 1. poziomu (S91)|9|EXP zadań poziomu"] = {
		before = 1998.980171,
		after = 2049.400117,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|7|EXP"] = {
		before = 47.196,
		after = 43.548,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|8|EXP"] = {
		before = 55.18,
		after = 50.997,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Zwykły potwór (mnożniki rodzaju 1)|9|EXP"] = {
		before = 63.24,
		after = 58.344,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|10|mikstury"] = {
		before = 3.490968676,
		after = 3.449397344,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|10|z questów"] = {
		before = 794.6363837,
		after = 811.3286609,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|10|z zabić"] = {
		before = 157.0935904,
		after = 155.2228805,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|11|mikstury"] = {
		before = 3.747810199,
		after = 3.703180334,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|11|z questów"] = {
		before = 949.5376991,
		after = 969.4838618,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|11|z zabić"] = {
		before = 185.5166048,
		after = 183.3074265,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|12|mikstury"] = {
		before = 4.372901357,
		after = 4.320167385,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|12|z questów"] = {
		before = 1117.695229,
		after = 1141.173739,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|12|z zabić"] = {
		before = 236.1366733,
		after = 233.2890388,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|13|mikstury"] = {
		before = 4.807074291,
		after = 4.749104513,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|13|z questów"] = {
		before = 1298.863487,
		after = 1326.147651,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|13|z zabić"] = {
		before = 270.6010043,
		after = 267.3377553,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|14|mikstury"] = {
		before = 17.46665395,
		after = 17.25601896,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|14|z questów"] = {
		before = 1492.796988,
		after = 1524.154954,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|14|z zabić"] = {
		before = 307.3456044,
		after = 303.6392426,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|15|z questów"] = {
		before = 1699.986703,
		after = 1735.696935,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|15|z zabić"] = {
		before = 344.5975592,
		after = 340.4419663,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|16|z questów"] = {
		before = 1919.696176,
		after = 1960.021665,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|16|z zabić"] = {
		before = 370.7924314,
		after = 366.3421113,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|17|z questów"] = {
		before = 2152.416377,
		after = 2197.630429,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|17|z zabić"] = {
		before = 410.9084983,
		after = 405.9766977,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|18|mikstury"] = {
		before = 21.3124651,
		after = 21.05666891,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|18|z questów"] = {
		before = 2397.656336,
		after = 2448.021944,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|18|z zabić"] = {
		before = 453.043577,
		after = 447.6060632,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|19|mikstury"] = {
		before = 28.08713273,
		after = 27.75002571,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|19|z questów"] = {
		before = 2655.416053,
		after = 2711.196208,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|19|z zabić"] = {
		before = 495.175837,
		after = 489.232644,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|1|z questów"] = {
		before = 24.54854445,
		after = 25.06421566,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|1|z zabić"] = {
		before = 2.595174466,
		after = 2.568209449,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|2|mikstury"] = {
		before = 0.7406810383,
		after = 0.7329850326,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|2|z questów"] = {
		before = 51.30645789,
		after = 52.38421073,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|2|z zabić"] = {
		before = 6.903164081,
		after = 6.831437134,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|3|mikstury"] = {
		before = 2.843918172,
		after = 2.804752303,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|3|z questów"] = {
		before = 94.02092522,
		after = 95.99594598,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|3|z zabić"] = {
		before = 14.90927731,
		after = 14.70394974,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|4|mikstury"] = {
		before = 4.706169127,
		after = 4.650104905,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|4|z questów"] = {
		before = 151.4645192,
		after = 154.6462106,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|4|z zabić"] = {
		before = 32.89620228,
		after = 32.50431241,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|5|z questów"] = {
		before = 223.6372399,
		after = 228.3350047,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|5|z zabić"] = {
		before = 48.11299698,
		after = 47.53983064,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|6|mikstury"] = {
		before = 2.330592218,
		after = 2.306376327,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|6|z questów"] = {
		before = 310.2936018,
		after = 316.811686,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|6|z zabić"] = {
		before = 65.83171926,
		after = 65.1476984,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|7|z questów"] = {
		before = 410.6971486,
		after = 419.324328,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|7|z zabić"] = {
		before = 90.15366439,
		after = 96.69059703,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|8|z questów"] = {
		before = 525.0933657,
		after = 536.123573,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|8|z zabić"] = {
		before = 112.6713948,
		after = 120.6464696,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|9|mikstury"] = {
		before = 3.947783333,
		after = 4.234604452,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|9|z questów"] = {
		before = 653.2367677,
		after = 666.9587787,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|9|z zabić"] = {
		before = 137.5910288,
		after = 147.587528,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
	},
	["Złoto 1→20 (Wojownik)|suma|z questów"] = {
		before = 18923,
		after = 19320.5,
		why = "Q-pierwsza-godzina: the thaw package 1-20 (SPOJNE §9): wolfAlpha (Basior, 7), bandit chief at 12, kill counts -30%, potion on the wolves",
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
