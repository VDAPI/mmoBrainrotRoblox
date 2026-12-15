--!strict
-- S68: item tooltip order (STATY 11), the details panel model (TooltipModel.details, traitNodes, capValue), the
-- details hint; S134g: the head line, the stat groups, the skill effects; without ctx.compare no comparison numbers
-- (2026-10-31: the numbers come with ctx.compare, tests/itemcompare.spec).
local Bonuses = require("../src/shared/Data/Bonuses")
local Combat = require("../src/shared/Data/Combat")
local ItemEffects = require("../src/shared/Logic/ItemEffects")
local ItemName = require("../src/shared/Logic/ItemName")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemTraits = require("../src/shared/Data/ItemTraits")
local Items = require("../src/shared/Data/Items")
local Locale = require("../src/shared/Util/Locale")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local SkillData = require("../src/shared/Data/Skills")
local Stats = require("../src/shared/Data/Stats")
local T = require("./Test")
local TipText = require("../src/shared/Logic/TipText")
local TooltipModel = require("../src/shared/Logic/TooltipModel")

local ALIASES: { [string]: string } = { hp = "maxHp", mana = "maxMana", energy = "maxEnergy" }

local function sample(id: string, rarity: number, up: number?): any
	local def = Items.get(id) :: Items.ItemDef
	local item: any = ItemRoll.rollItem(id, def.level, rarity, Rng.new(7), `{id}:{rarity}`)
	item.up = up or 0
	return item
end

-- Owner 2026-12-09: the compact view's lines besides its statistic rows (those all show, never "+N more").
local STAT_ROWS: { [string]: boolean } = { stat = true, bonus = true, lost = true }
-- Owner 2026-12-15: the main rows (damage, magic damage, attacks per second, DPS; armour) stand in the statistics'
-- columns, one block that counts as the one main line it was.
local function others(lines: { any }): number
	local n = 0
	local main = false
	for _, line in lines do
		if line.main then
			if not main then
				n += 1
			end
			main = true
		elseif not STAT_ROWS[line.role] then
			n += 1
		end
	end
	return n
end

local function made(id: string, rarity: number, bonuses: { any }, up: number?): any
	local def = Items.get(id) :: Items.ItemDef
	return {
		uid = `m{id}{rarity}{up or 0}`,
		id = id,
		rarity = rarity,
		ilvl = def.level,
		bonuses = bonuses,
		up = up or 0,
		bound = false,
		n = 1,
		rv = Rarities.RV,
	}
end

local function rowOf(details: TooltipModel.Details, role: string): TooltipModel.DetailRow?
	for _, row in details.rows do
		if row.role == role then
			return row
		end
	end
	return nil
end

local function clean(text: string): boolean
	return string.find(text, "{", 1, true) == nil
		and string.find(text, "bonusInfo.", 1, true) == nil
		and string.find(text, "tooltip.", 1, true) == nil
		and string.find(text, "trait.", 1, true) == nil
end

-- One generated definition per base type that has a trait.
local function traitTypes(): { [string]: string }
	local out: { [string]: string } = {}
	for id, def in Items.byId do
		if def.trait and def.tier and not def.fixedBonuses then
			local known = out[def.type]
			if not known or id < known then
				out[def.type] = id
			end
		end
	end
	return out
end

-- S134g (F1): every category starts with name, head, rarity; equipment goes main value, statistics in fixed groups,
-- trait, effects, description, replace notes, binding, item level, value. Replaces the S68 order test and the FIX
-- 2026-10-15 readability test (the type line became the head line, the requirements and classes moved into it).
local function firstOf(lines: { TooltipModel.Line }): { [string]: number }
	local first: { [string]: number } = {}
	for index, line in lines do
		first[line.role] = first[line.role] or index
	end
	return first
end

T.describe("TooltipModel order (S134g)", function()
	T.it("every category: name, head, rarity first", function()
		for _, id in { "sword1h_60", "armor_heavy_60", "ring_60", "potion_hp_2", "spider_silk", "stone_return" } do
			local item = sample(id, Rarities.HEROIC)
			local lines = TooltipModel.build(item, nil, { lang = "pl", class = "Warrior", level = 60 }).lines
			T.expect({ id, lines[1].role, lines[2].role, lines[3].role }).toEqual({ id, "name", "head", "rarity" })
			T.expect({ id, lines[2].size, lines[2].font, lines[3].size }).toEqual({ id, "body", "bold", "small" })
			for _, line in lines do
				T.expect({ id, line.role ~= "type" and line.role ~= "requires" and line.role ~= "classes" })
					.toEqual({ id, true })
			end
		end
	end)

	T.it("weapon, armour, jewellery: main value, stats, trait, effects, description, binding, level, value", function()
		for _, id in { "sword1h_60", "shield_60", "armor_heavy_60", "ring_60" } do
			local item = sample(id, Rarities.MYTHIC)
			local first = firstOf(TooltipModel.build(item, nil, { lang = "pl", class = "Warrior" }).lines)
			-- the main value (damage or armour) before the statistics; a ring has none (its base stats are statistics)
			local main = if id == "ring_60" then first.bonus else first.speedDps or first.stat
			T.expect({ id, first.rarity < main, main <= first.bonus }).toEqual({ id, true, true })
			if first.traitName then
				T.expect({ id, first.bonus < first.traitName, first.traitName < first.fxTitle })
					.toEqual({ id, true, true })
			end
			T.expect({ id, first.bonus < first.fxTitle, first.fxTitle < first.fx }).toEqual({ id, true, true })
			T.expect({ id, first.fx < first.bind, first.bind < first.ilvl, first.ilvl < first.value })
				.toEqual({ id, true, true, true })
		end
	end)

	T.it("head: 'Type: kind · grip'; the requirements at the bottom, the unmet one red (owner 2026-12-08)", function()
		local sword = sample("sword1h_60", Rarities.HEROIC)
		local def = Items.get("sword1h_60") :: Items.ItemDef
		local lines = TooltipModel.build(sword, nil, { lang = "pl", class = "Warrior", level = 99 }).lines
		local head = lines[2].text
		T.expect(string.find(head, Locale.T("itemBase.sword1h", nil, "pl"), 1, true) ~= nil).toBe(true)
		T.expect(string.find(head, Locale.T("itemCat.weapon1h", nil, "pl"), 1, true) ~= nil).toBe(true)
		local byRole = firstOf(lines)
		local levelText = Locale.T("tooltip.req.level", { level = def.level }, "pl")
		T.expect(lines[byRole.reqLevel].text).toBe(levelText)
		T.expect(byRole.reqClass < byRole.reqLevel and byRole.reqLevel < byRole.value).toBe(true)
		local low = firstOf(TooltipModel.build(sword, nil, { lang = "pl", class = "Warrior", level = 1 }).lines)
		local lowLines = TooltipModel.build(sword, nil, { lang = "pl", class = "Warrior", level = 1 }).lines
		T.expect(lowLines[low.reqLevel].text).toBe(`<font color="{TooltipModel.BAD_HEX}">{levelText}</font>`)
		local mage = TooltipModel.build(sword, nil, { lang = "pl", class = "Mage", level = 99 }).lines
		local className = Locale.T("class.Warrior.name", nil, "pl")
		T.expect(
			string.find(mage[firstOf(mage).reqClass].text, `<font color="{TooltipModel.BAD_HEX}">`, 1, true) ~= nil
		)
			.toBe(true)
		T.expect(string.find(mage[firstOf(mage).reqClass].text, className, 1, true) ~= nil).toBe(true)
		-- level 1 gear says its level too (POPRAWKI1 #10)
		local starter = ItemRoll.makeStack("potion_hp_1", 1, "lvl1")
		local potion = firstOf(TooltipModel.build(starter, nil, { lang = "pl" }).lines)
		T.expect(potion.reqLevel ~= nil).toBe(true)
		-- every weapon names its grip (owner 2026-10-15), ranged ones too
		local bow = TooltipModel.build(sample("bow_60", Rarities.COMMON), nil, { lang = "pl" }).lines[2].text
		T.expect(string.find(bow, Locale.T("itemCat.weaponRanged1h", nil, "pl"), 1, true) ~= nil).toBe(true)
		local staff = TooltipModel.build(sample("staff_60", Rarities.COMMON), nil, { lang = "en" }).lines[2].text
		T.expect(string.find(staff, Locale.T("itemCat.weaponRanged2h", nil, "en"), 1, true) ~= nil).toBe(true)
		-- owner 2026-12-15: the upgrade "+N" stands in the name only, not again in the rarity line
		local upgraded = sample("sword1h_60", Rarities.LEGENDARY, 3)
		local upLines = TooltipModel.build(upgraded, nil, { lang = "pl" }).lines
		T.expect(string.find(TooltipModel.plain(upLines[1].text), "+3", 1, true) ~= nil).toBe(true)
		T.expect(string.find(TooltipModel.plain(upLines[3].text), "+3", 1, true)).toBeNil()
		local potion = TooltipModel.build(sample("potion_hp_2", Rarities.COMMON), nil, { lang = "pl" }).lines
		T.expect(potion[3].text)
			.toBe(TooltipModel.rarityLine(sample("potion_hp_2", Rarities.COMMON), Items.get("potion_hp_2") :: any, "pl"))
	end)

	T.it(
		"the statistics are small, in the fixed group order whatever the roll order, with gaps between groups",
		function()
			local lines = { { stat = "goldBonus", v = 5 }, { stat = "vit", v = 4 }, { stat = "critChance", v = 2 } }
			local reversed = { lines[3], lines[2], lines[1] }
			local function order(bonuses: { any }): { string }
				local out: { string } = {}
				for _, line in TooltipModel.build(made("ring_60", Rarities.HEROIC, bonuses), nil, { lang = "pl" }).lines do
					if line.role == "bonus" or line.role == "stat" or line.role == "gap" then
						table.insert(out, if line.role == "bonus" then (line.detail :: any).id else line.role)
						if line.role ~= "gap" then
							T.expect(line.size).toBe("small")
						end
					end
				end
				return out
			end
			local a = order(lines)
			T.expect(a).toEqual(order(reversed))
			local at: { [string]: number } = {}
			for index, id in a do
				at[id] = at[id] or index
			end
			T.expect(at.vit < at.critChance and at.critChance < at.goldBonus).toBe(true)
			T.expect(table.find(a, "gap") ~= nil).toBe(true)
			local groups: { string } = {}
			for _, group in TooltipModel.STAT_GROUPS do
				table.insert(groups, group.id)
			end
			T.expect(groups).toEqual({ "attributes", "attack", "defence", "resources" })
		end
	)

	T.it("every published line of Data/Bonuses has a group", function()
		for id, def in Bonuses.byId do
			if def.wiki == true then
				T.expect({ id, (TooltipModel.groupOf(id)) ~= nil }).toEqual({ id, true })
			end
		end
	end)

	T.it("rarity bonus after the stats, no rarity bonus on a Common item, item level in the footer", function()
		local first = firstOf(TooltipModel.build(sample("sword1h_60", Rarities.HEROIC), nil, { lang = "pl" }).lines)
		T.expect(first.rarityBonus > first.bonus and first.rarityBonus < first.traitName).toBe(true)
		T.expect(first.ilvl > first.bind).toBe(true)
		for _, line in TooltipModel.build(sample("sword1h_60", Rarities.COMMON), nil, { lang = "pl" }).lines do
			T.expect(line.role ~= "rarityBonus").toBe(true)
		end
	end)
end)

-- S134j: the locked reroll line carries `rerolled` (ItemTooltip adds the mark), a rerolled item says how many times in a
-- small muted line after the item level; its details say where it changes; the S134g order of the roles stays.
T.describe("TooltipModel reroll mark (S134j)", function()
	T.it("the locked line only, the count after the item level, the details line, the order unchanged", function()
		local bonuses = { { stat = "str", v = 5 }, { stat = "critChance", v = 2 }, { stat = "physAtk", v = 3 } }
		local plain = made("sword1h_60", Rarities.HEROIC, bonuses)
		local rerolled = made("sword1h_60", Rarities.HEROIC, bonuses)
		rerolled.rr = { i = 2, n = 3 }
		local before = TooltipModel.build(plain, nil, { lang = "pl", class = "Warrior" }).lines
		local after = TooltipModel.build(rerolled, nil, { lang = "pl", class = "Warrior" }).lines
		local marked = {}
		for _, line in after do
			if line.rerolled then
				table.insert(marked, line)
			end
		end
		T.expect(#marked).toBe(1)
		T.expect({ marked[1].label, marked[1].value }).toEqual({ Locale.T("tipStat.critChance", nil, "pl"), "+2,0%" })
		local roles: { string } = {}
		for _, line in after do
			if line.role ~= "rerollCount" then
				table.insert(roles, line.role)
			end
		end
		local plainRoles: { string } = {}
		for _, line in before do
			T.expect(line.rerolled).toBeNil()
			table.insert(plainRoles, line.role)
		end
		-- S134j: the S134g order with one more footer line
		T.expect(roles).toEqual(plainRoles)
		local first = firstOf(after)
		T.expect(first.rerollCount).toBe(first.ilvl + 1)
		T.expect(after[first.rerollCount].text).toBe(Locale.T("tooltip.reroll.count", { n = 3 }, "pl"))
		T.expect({ after[first.rerollCount].tone, after[first.rerollCount].size }).toEqual({ "muted", "small" })
		local details = TooltipModel.details(rerolled, marked[1].detail :: TooltipModel.DetailRef, { lang = "en" })
		T.expect((rowOf(details, "reroll") :: TooltipModel.DetailRow).text)
			.toBe(Locale.T("tooltip.details.reroll", nil, "en"))
		-- a count without a locked line (index left outside by a data change): the line, no mark
		rerolled.rr = { i = 9, n = 1 }
		local open = TooltipModel.build(rerolled, nil, { lang = "pl" }).lines
		local any = false
		for _, line in open do
			any = any or line.rerolled == true
		end
		T.expect(any).toBe(false)
		T.expect(firstOf(open).rerollCount ~= nil).toBe(true)
	end)
end)

T.describe("TooltipModel item look (S154)", function()
	T.it("'Appearance: …' after the item level only with a valid look; the name and the order stay", function()
		local bonuses = { { stat = "str", v = 5 }, { stat = "critChance", v = 2 } }
		local plain = made("sword1h_60", Rarities.LEGENDARY, bonuses)
		local looked = made("sword1h_60", Rarities.LEGENDARY, bonuses)
		looked.tm = "sword1h_5"
		local before = TooltipModel.build(plain, nil, { lang = "pl", class = "Warrior" }).lines
		local after = TooltipModel.build(looked, nil, { lang = "pl", class = "Warrior" }).lines
		local roles: { string } = {}
		for _, line in after do
			if line.role ~= "transmog" then
				table.insert(roles, line.role)
			end
		end
		local plainRoles: { string } = {}
		for _, line in before do
			T.expect(line.role ~= "transmog").toBe(true)
			table.insert(plainRoles, line.role)
		end
		T.expect(roles).toEqual(plainRoles)
		T.expect(after[1].text).toBe(before[1].text) -- the item's own name
		local first = firstOf(after)
		T.expect(first.transmog).toBe(first.ilvl + 1)
		local line = after[first.transmog]
		T.expect(line.text).toBe(Locale.T("tooltip.transmog", { name = ItemName.get("pl", "sword1h_5") }, "pl"))
		T.expect({ line.tone, line.size }).toEqual({ "muted", "small" })
		-- a boss look: the full name of the boss item
		local axe = made("axe1h_45", Rarities.HEROIC, bonuses)
		axe.tm = "unique_grimrok_cleaver"
		local axeLines = TooltipModel.build(axe, nil, { lang = "en" }).lines
		T.expect(axeLines[firstOf(axeLines).transmog].text)
			.toBe(Locale.T("tooltip.transmog", { name = ItemName.get("en", "unique_grimrok_cleaver") }, "en"))
		-- another type's look or a key that no longer exists: no line
		for _, bad in { "bow_5", "gone_model" } do
			looked.tm = bad
			T.expect(firstOf(TooltipModel.build(looked, nil, { lang = "pl" }).lines).transmog).toBeNil()
		end
	end)
end)

T.describe("TooltipModel skill effects (S134g)", function()
	T.it("effects after the trait in the tier colour; another class's effect says whom it works for", function()
		local item = made("sword1h_60", Rarities.MYTHIC, {})
		item.fx = { "charge_stagger", "earthquake_rupture" }
		local lines = TooltipModel.build(item, nil, { lang = "pl", class = "Warrior" }).lines
		local titles, fx, notes = 0, 0, 0
		for _, line in lines do
			if line.role == "fxTitle" then
				titles += 1
				local hex = Rarities.get(if line.tier == "mythic" then Rarities.MYTHIC else Rarities.LEGENDARY).textHex
				T.expect(line.hex).toBe(hex)
				T.expect(clean(line.text)).toBe(true)
			elseif line.role == "fx" then
				fx += 1
				T.expect(clean(line.text)).toBe(true)
				T.expect((line.detail :: any).kind).toBe("effect")
			elseif line.role == "fxClass" then
				notes += 1
			end
		end
		T.expect({ titles, fx, notes }).toEqual({ 2, 2, 0 })
		local other = TooltipModel.build(item, nil, { lang = "en", class = "Mage" }).lines
		local note = 0
		for _, line in other do
			if line.role == "fxClass" then
				note += 1
				T.expect(line.text).toBe(Locale.T("tooltip.fx.otherClass", { class = "Warrior" }, "en"))
			end
		end
		T.expect(note).toBe(2)
	end)

	T.it("effect details: what it does, the skill, breakpoints, once, the class", function()
		local item = made("wand_60", Rarities.LEGENDARY, {})
		item.fx = { "meteor_shards" }
		for _, lang in { "pl", "en" } do
			local details = TooltipModel.details(item, { kind = "effect", id = "meteor_shards" }, { lang = lang })
			T.expect(details.tier).toBe("mythic")
			for _, role in { "does", "skill", "works", "once", "class" } do
				local row = rowOf(details, role)
				T.expect({ lang, role, row ~= nil and clean(row.text) }).toEqual({ lang, role, true })
			end
			T.expect(
				string.find((rowOf(details, "skill") :: any).text, Locale.T("skill.meteor.name", nil, lang), 1, true)
					~= nil
			).toBe(true)
		end
	end)
end)

T.describe("TooltipModel Elixir of Wholeness (S122)", function()
	T.it("effect, rules, where it does not work, bound and not for sale", function()
		local stack = ItemRoll.makeStack("potion_full", 3, "s122")
		for _, lang in { "pl", "en" } do
			local lines = TooltipModel.build(stack, nil, { lang = lang }).lines
			local byRole: { [string]: TooltipModel.Line } = {}
			for _, line in lines do
				byRole[line.role] = byRole[line.role] or line
			end
			for _, role in { "effect", "rules", "blocked", "bind", "noSell" } do
				T.expect({ lang, role, byRole[role] ~= nil }).toEqual({ lang, role, true })
			end
			T.expect(byRole.effect.text).toBe(Locale.T("tooltip.fullElixir.effect", nil, lang))
			T.expect(byRole.blocked.tone).toBe("bad")
			T.expect(byRole.bind.text).toBe(Locale.T("tooltip.bound", nil, lang))
			T.expect(clean(byRole.rules.text) and clean(byRole.blocked.text)).toBe(true)
			T.expect(byRole.head.text ~= nil).toBe(true) -- S134g: the head line replaced the type line
		end
	end)
end)

T.describe("TooltipModel.details (S68)", function()
	T.it("every published line has its details in both languages", function()
		local ids: { string } = {}
		for id, def in Bonuses.byId do
			if def.wiki == true then
				table.insert(ids, id)
			end
		end
		table.sort(ids)
		for _, id in ids do
			local def = Bonuses.get(id) :: Bonuses.BonusDef
			local v = ItemRoll.rollBonusValue(id, 50, Rarities.HEROIC, 0.5)
			local item = made("sword1h_50", Rarities.HEROIC, { { stat = id, v = v } })
			for _, lang in { "pl", "en" } do
				local details = TooltipModel.details(item, { kind = "bonus", id = id, v = v }, { lang = lang })
				T.expect({ id, lang, details.title ~= "" }).toEqual({ id, lang, true })
				T.expect({ id, rowOf(details, "does") ~= nil, rowOf(details, "pvp") ~= nil })
					.toEqual({ id, true, true })
				for _, row in details.rows do
					T.expect({ id, lang, row.role, clean(row.text) }).toEqual({ id, lang, row.role, true })
				end
				-- Hooks and parameter lines have their own text, never the generic stat template.
				if def.hook or def.param then
					local param = def.param and Bonuses.params[def.param]
					local key = if param
						then `bonusInfo.{string.gsub(param.prefix, "_", "")}{if param.over == "family"
							then "Family"
							else "Class"}`
						else `bonusInfo.{def.hook}`
					T.expect({ id, key, Locale.has(key, lang) }).toEqual({ id, key, true })
				end
				local stat = def.stat and (ALIASES[def.stat] or def.stat)
				local statDef = stat and Stats.get(stat)
				if def.capRef or (statDef and statDef.cap) then
					T.expect({ id, rowOf(details, "cap") ~= nil }).toEqual({ id, true })
				end
			end
		end
	end)

	T.it("a two-handed line's range is shown with twoHandedBonusMul like its value (S87)", function()
		T.expect(ItemRoll.lineMultiplier(made("sword2h_50", Rarities.HEROIC, {}), "str"))
			.toBe(Rarities.twoHandedBonusMul)
		T.expect(ItemRoll.lineMultiplier(made("sword1h_50", Rarities.HEROIC, {}), "str")).toBe(1)
		T.expect(ItemRoll.lineMultiplier({ id = "unique_azgor_staff", ilvl = 45 } :: any, "str")).toBe(1)
		local ilvl = (Items.get("sword2h_50") :: Items.ItemDef).level
		local low, high = ItemRoll.bonusRange("str", ilvl, Rarities.HEROIC)
		local saved = ItemRoll.rollBonusValue("str", ilvl, Rarities.HEROIC, 1)
		local item = made("sword2h_50", Rarities.HEROIC, { { stat = "str", v = saved } })
		local line = ItemRoll.itemStats(item).bonuses[1]
		T.expect(line.v).toBe(math.floor(saved * Rarities.twoHandedBonusMul + 0.5))
		local details = TooltipModel.details(item, { kind = "bonus", id = "str", v = line.v, quality = line.quality }, {
			lang = "en",
		})
		local mul = Rarities.twoHandedBonusMul
		T.expect((rowOf(details, "range") :: any).text).toBe(Locale.T("tooltip.detail.range", {
			min = tostring(math.floor(low * mul + 0.5)),
			max = tostring(math.floor(high * mul + 0.5)),
			q = math.floor(line.quality * 100 + 0.5),
		}, "en"))
	end)

	T.it("family and class variants say where they work", function()
		local function details(id: string): TooltipModel.Details
			local item = made("sword1h_50", Rarities.HEROIC, { { stat = id, v = 3 } })
			return TooltipModel.details(item, { kind = "bonus", id = id, v = 3 }, { lang = "pl" })
		end
		local none = Locale.T("tooltip.detail.pvp.none", nil, "pl")
		T.expect((rowOf(details("vs_undead"), "pvp") :: any).text).toBe(none)
		local only = Locale.T("tooltip.detail.pvp.only", { pvp = "0,6" }, "pl")
		T.expect(Combat.pvpModifier).toBe(0.6)
		T.expect((rowOf(details("vs_mage"), "pvp") :: any).text).toBe(only)
		local cap = rowOf(details("res_undead"), "cap") :: any
		T.expect(cap ~= nil).toBe(true)
		T.expect(string.find(cap.text, `{Combat.familyResCap}%`, 1, true) ~= nil).toBe(true)
	end)

	T.it("every cap reference resolves to a number", function()
		for id, def in Bonuses.byId do
			if def.capRef then
				T.expect({ id, type(TooltipModel.capValue(def.capRef)) }).toEqual({ id, "number" })
			end
		end
		for _, def in ItemTraits.list do
			if def.capRef then
				T.expect({ def.id, type(TooltipModel.capValue(def.capRef)) }).toEqual({ def.id, "number" })
			end
		end
	end)

	T.it("every trait has its details, growing with rarity and upgrades", function()
		for baseType, id in traitTypes() do
			local low = made(id, Rarities.COMMON, {}, 0)
			local high = made(id, Rarities.MYTHIC, {}, 9)
			local traitId = (Items.get(id) :: Items.ItemDef).trait :: string
			for _, item in { low, high } do
				for _, lang in { "pl", "en" } do
					local details = TooltipModel.details(item, { kind = "trait", id = traitId }, { lang = lang })
					T.expect({ baseType, details.tier }).toEqual({ baseType, "trait" })
					for _, role in { "does", "growth", "pvp" } do
						local row = rowOf(details, role)
						T.expect({ baseType, role, row ~= nil and clean(row.text) }).toEqual({ baseType, role, true })
					end
					local pvpKey = `trait.{traitId}.pvp`
					if Locale.has(pvpKey, lang) then
						local args: any = TooltipModel.traitArgs(traitId, (ItemRoll.trait(item) :: any).power, lang)
						args.dot = if lang == "pl" then "0,6" else "0.6"
						args.frost = if lang == "pl" then "0,5" else "0.5"
						T.expect((rowOf(details, "pvp") :: any).text).toBe(Locale.T(pvpKey, args, lang))
					end
				end
			end
			local lowLine = TooltipModel.traitLine(traitId, ItemRoll.traitPower(Rarities.COMMON, 0), "pl")
			local highLine = TooltipModel.traitLine(traitId, ItemRoll.traitPower(Rarities.MYTHIC, 9), "pl")
			T.expect({ baseType, lowLine ~= highLine }).toEqual({ baseType, true })
		end
		T.expect(Combat.pvp.dot).toBe(0.6)
		T.expect(Combat.pvp.frostbite).toBe(0.5)
	end)

	T.it("traitNodes lists nodes with a matching passive hook", function()
		local nameKey = "trait.swordplay.name"
		local paths = {
			{
				id = "fx",
				nameKey = nameKey,
				rows = {
					{
						choice = false,
						nodes = {
							{
								id = "fx_a",
								kind = "passive",
								passive = { hooks = { riposte = "x" } },
								nameKey = nameKey,
							},
						},
					},
				},
			},
		}
		local owned = TooltipModel.traitNodes("swordplay", paths, { fx_a = 1 }, "pl")
		T.expect(#owned).toBe(1)
		T.expect(owned[1].owned).toBe(true)
		T.expect(owned[1].nodeId).toBe("fx_a")
		local free = TooltipModel.traitNodes("swordplay", paths, nil, "pl")
		T.expect(#free).toBe(1)
		T.expect(free[1].owned).toBe(false)
		T.expect(#TooltipModel.traitNodes("powerLens", paths, { fx_a = 1 }, "pl")).toBe(0)
	end)
end)

T.describe("TooltipModel hint and comparison (S68)", function()
	local function count(lines: { TooltipModel.Line }, role: string): number
		local n = 0
		for _, line in lines do
			if line.role == role then
				n += 1
			end
		end
		return n
	end

	-- owner 2026-12-15: the S68 details panel is gone from the tooltip (2026-12-09), so no line points at it
	T.it("no details hint in any view", function()
		local item = sample("sword1h_30", Rarities.HEROIC)
		for _, ctx: any in
			{
				{ lang = "pl" },
				{ lang = "pl", input = "touch" },
				{ lang = "en", input = "mouse", detailsKey = "Alt" },
				{ lang = "en", input = "mouse", detailsKey = "Alt", view = "compact" },
			}
		do
			T.expect(count(TooltipModel.build(item, nil, ctx).lines, "detailsHint")).toBe(0)
		end
	end)

	-- S134g (F2, owner 2026-10-15): `equipped` alone gives "Zastąpi: <name>" without numbers and the two-hander note
	-- (was: % and ↑↓ lines, S68); 2026-10-31: the changes next to the numbers need ctx.compare (tests/itemcompare.spec).
	T.it("without ctx.compare an upgraded sword shows no comparison numbers, only what it replaces", function()
		local better = made("sword1h_30", Rarities.COMMON, {}, 5)
		local worn = made("sword1h_30", Rarities.COMMON, {}, 0)
		worn.uid = "worn"
		local lines = TooltipModel.build(better, nil, { lang = "pl", class = "Warrior", equipped = worn }).lines
		for _, role in { "compare", "comparePct", "compareTitle", "bonusTitle", "type", "requires", "classes" } do
			T.expect({ role, count(lines, role) }).toEqual({ role, 0 })
		end
		T.expect(count(lines, "replaces")).toBe(1)
		for _, line in lines do
			if line.role == "replaces" then
				local name = require("../src/shared/Logic/ItemName").get("pl", worn.id, worn.up)
				T.expect(line.text).toBe(Locale.T("tooltip.replaces", { item = name }, "pl"))
				T.expect(string.find(line.text, "%%")).toBeNil()
			end
		end
		local self = TooltipModel.build(worn, nil, { lang = "pl", class = "Warrior", equipped = worn }).lines
		T.expect(count(self, "replaces")).toBe(0)
	end)

	T.it("a two-hander next to a shield replaces the shield too; an off-hand under a two-hander is red", function()
		local axe = made("axe2h_50", Rarities.COMMON, {}, 0)
		local shield = made("shield_50", Rarities.COMMON, {}, 0)
		local lines = TooltipModel.build(axe, nil, { lang = "pl", class = "Warrior", offhand = shield }).lines
		T.expect(count(lines, "comparePct")).toBe(0)
		T.expect(count(lines, "replaces")).toBe(1)
		local under = TooltipModel.build(shield, nil, { lang = "pl", class = "Warrior", mainHand = axe }).lines
		T.expect(count(under, "compareNote")).toBe(1)
		for _, line in under do
			if line.role == "compareNote" then
				T.expect({ line.text, line.tone }).toEqual({ Locale.T("equip.error.twoHanded", nil, "pl"), "bad" })
			end
		end
	end)
end)

-- 2026-10-21 (owner: descriptions too long, the game unreadable): the compact item tooltip and the way to the full one.
T.describe("TooltipModel compact view (2026-10-21)", function()
	-- One level-60 definition per equipment type (generated, rolled items).
	local function equipmentTypes(): { string }
		local byType: { [string]: string } = {}
		for id, def in Items.byId do
			if def.category == "equipment" and def.level == 60 and def.tier and not def.fixedBonuses then
				local known = byType[def.type or id]
				if not known or id < known then
					byType[def.type or id] = id
				end
			end
		end
		local out: { string } = {}
		for _, id in byType do
			table.insert(out, id)
		end
		table.sort(out)
		return out
	end

	local function ctxFor(id: string, extra: { [string]: any }?): TooltipModel.Ctx
		local def = Items.get(id) :: Items.ItemDef
		local ctx: any = {
			lang = "pl",
			level = 60,
			class = if def.classes and def.classes[1] then def.classes[1] else "Warrior",
			input = "mouse",
			detailsKey = "Alt",
			view = "compact",
		}
		for k, v in extra or {} do
			ctx[k] = v
		end
		return ctx
	end

	T.it(
		"a legendary item of every type: its other lines fit the cap with the hint (a mythic one +1), shorter than full",
		function()
			local types = equipmentTypes()
			T.expect(#types >= 10).toBe(true)
			for _, id in types do
				for _, rarity in { Rarities.LEGENDARY, Rarities.MYTHIC } do
					local item = sample(id, rarity, 3)
					local lines = TooltipModel.build(item, nil, ctxFor(id)).lines
					local cap = TooltipModel.COMPACT_MAX_OTHER + (if rarity == Rarities.MYTHIC then 1 else 0)
					T.expect({ id, rarity, others(lines) <= cap }).toEqual({ id, rarity, true })
					local full = TooltipModel.build(item, nil, ctxFor(id, { view = "full" })).lines
					T.expect({ id, rarity, #lines < #full }).toEqual({ id, rarity, true })
				end
			end
		end
	)

	T.it("name, head and rarity first, the hint last; no details panels and no gaps in the short view", function()
		for _, id in { "sword1h_60", "armor_heavy_60", "ring_60", "spider_silk" } do
			local lines = TooltipModel.build(sample(id, Rarities.LEGENDARY), nil, ctxFor(id)).lines
			T.expect({ id, lines[1].role, lines[2].role, lines[3].role }).toEqual({ id, "name", "head", "rarity" })
			T.expect({ id, lines[#lines].role, lines[#lines].text })
				.toEqual({ id, "moreHint", Locale.T("tooltip.more.mouse", { key = "Alt" }, "pl") })
			for _, line in lines do
				T.expect({ id, line.role, line.detail == nil, line.role ~= "gap" })
					.toEqual({ id, line.role, true, true })
			end
		end
		-- without an input (admin dump, tests) there is no hint line
		local plain =
			TooltipModel.build(sample("sword1h_60", Rarities.LEGENDARY), nil, { lang = "pl", view = "compact" })
		T.expect(firstOf(plain.lines).moreHint).toBeNil()
	end)

	T.it("owner 2026-12-09: no Alt hint where the more view adds nothing (a potion, a backpack, a blessing)", function()
		for _, id in { "potion_hp_2", "backpack_30", "blessing_warrior_3" } do
			local item: any = ItemRoll.makeStack(id, 1, "nohint")
			for _, input in { "mouse", "touch" } do
				local ctx: any = { lang = "pl", view = "compact", input = input, detailsKey = "Alt" }
				local short = TooltipModel.build(item, nil, ctx).lines
				T.expect({ id, input, firstOf(short).moreHint }).toEqual({ id, input, nil })
				ctx.view = "more"
				local more = TooltipModel.build(item, nil, ctx).lines
				T.expect({ id, input, #more }).toEqual({ id, input, #short })
			end
		end
	end)

	T.it(
		"owner 2026-12-09: the more view is the compact one with only what it lacks, in place, no details panels",
		function()
			local sword = sample("sword1h_60", Rarities.MYTHIC, 3)
			local ctx: any = ctxFor("sword1h_60")
			local short = TooltipModel.build(sword, nil, ctx).lines
			ctx.view = "more"
			local more = TooltipModel.build(sword, nil, ctx).lines
			-- every compact line (but the hint) in the same order, the added lines between them
			local at = 0
			for _, line in short do
				if line.role ~= "moreHint" then
					repeat
						at += 1
					until at > #more or (more[at].role == line.role and more[at].text == line.text)
					T.expect({ line.role, at <= #more }).toEqual({ line.role, true })
				end
			end
			local roles = firstOf(more)
			for _, role in { "dpsBreak", "range", "traitInfo", "fxInfo", "ilvl" } do
				T.expect({ role, roles[role] ~= nil }).toEqual({ role, true })
			end
			T.expect(roles.moreHint).toBeNil()
			T.expect(roles.hint).toBeNil() -- action hints are not about the item
			for _, line in more do
				T.expect({ line.role, line.detail }).toEqual({ line.role, nil })
			end
			-- a range under every rolled line
			for n, line in more do
				if line.role == "bonus" then
					T.expect({ line.text, more[n + 1].role }).toEqual({ line.text, "range" })
				end
			end
			-- the DPS's make-up: the higher damage kind times the speed
			local weapon = ItemRoll.itemStats(sword).weapon :: any
			T.expect(more[roles.dpsBreak].text).toBe(Locale.T("tooltip.more.dps", {
				dps = TooltipModel.decimal(TooltipModel.dps(weapon), 1, "pl"),
				dmg = weapon.dmg,
				speed = TooltipModel.decimal(weapon.speed, 2, "pl"),
				change = "",
			}, "pl"))
		end
	)

	T.it(
		"folds the weapon's main value and the trait into one line each, the skill effects into one of names",
		function()
			local sword = sample("sword1h_60", Rarities.MYTHIC)
			local full = TooltipModel.build(sword, nil, { lang = "pl", class = "Warrior" }).lines
			local short = TooltipModel.build(sword, nil, ctxFor("sword1h_60")).lines
			local first = firstOf(short)
			for _, role in { "speed", "element", "traitName", "trait", "fxTitle", "fx", "fxPool", "rarityBonus" } do
				T.expect({ role, first[role] }).toEqual({ role, nil })
			end
			-- owner 2026-12-15: the damage and the DPS are rows in the statistics' columns
			local stats = ItemRoll.itemStats(sword)
			local weapon = stats.weapon :: any
			T.expect({ short[first.stat].label, short[first.stat].value, short[first.stat].main })
				.toEqual({ Locale.T("tipStat.damage", nil, "pl"), tostring(weapon.dmg), true })
			T.expect(short[first.dps].value).toBe(TooltipModel.decimal(TooltipModel.dps(weapon), 1, "pl"))
			-- the trait line of the full view is inside the short lines; 2026-10-31 (Studio check: a mythic tooltip ran past
			-- 14 lines) the skill effects are one line of their names, what they do is in the full view
			local shortText: { string } = {}
			for _, line in short do
				table.insert(shortText, line.text)
			end
			local joined = table.concat(shortText, "\n")
			local effects = 0
			for _, line in full do
				if line.role == "trait" then
					T.expect(string.find(joined, line.text, 1, true) ~= nil).toBe(true)
				elseif line.role == "fx" then
					T.expect(string.find(joined, line.text, 1, true)).toBeNil()
				elseif line.role == "fxTitle" then
					effects += 1
					local ref = line.detail :: any
					local name = Locale.T((ItemEffects.resolve(ref.id) :: any).nameKey, nil, "pl")
					T.expect({ name, string.find(short[first.fxShort].text, `<b>{name}</b>`, 1, true) ~= nil })
						.toEqual({ name, true })
				end
			end
			T.expect(effects >= 2).toBe(true)
			local fxShort = 0
			for _, line in short do
				if line.role == "fxShort" then
					fxShort += 1
				end
			end
			T.expect(fxShort).toBe(1)
		end
	)

	T.it("owner 2026-12-09: every stat row shows, in the full order, never '+N more'", function()
		local bonuses = {
			{ stat = "str", v = 5 },
			{ stat = "vit", v = 4 },
			{ stat = "critChance", v = 2 },
			{ stat = "physAtk", v = 3 },
			{ stat = "goldBonus", v = 5 },
			{ stat = "dex", v = 3 },
		}
		local ring = made("ring_60", Rarities.HEROIC, bonuses)
		local full = TooltipModel.build(ring, nil, { lang = "pl" }).lines
		local rows: { string } = {}
		for _, line in full do
			if line.role == "bonus" or (line.role == "stat" and not line.main) then
				table.insert(rows, line.text)
			end
		end
		local short = TooltipModel.build(ring, nil, { lang = "pl", view = "compact", input = "mouse" }).lines
		local shown: { string } = {}
		local more: string? = nil
		for _, line in short do
			if line.role == "bonus" or line.role == "stat" then
				table.insert(shown, line.text)
			elseif line.role == "more" then
				more = line.text
			end
		end
		T.expect(shown).toEqual(rows)
		T.expect(more).toBeNil()
		-- few rows: all of them, no "more"
		local plain = made("ring_60", Rarities.HEROIC, { { stat = "str", v = 5 } })
		T.expect(firstOf(TooltipModel.build(plain, nil, { lang = "pl", view = "compact" }).lines).more).toBeNil()
	end)

	T.it("prices only where they matter: a shop price, a merchant's offer, 'cannot be sold' at a merchant", function()
		local sword = sample("sword1h_60", Rarities.LEGENDARY)
		local roles = firstOf(TooltipModel.build(sword, nil, ctxFor("sword1h_60")).lines)
		-- owner 2026-12-08: the value closes every tooltip (his reference), the selling price still only at a merchant
		T.expect(roles.value ~= nil).toBe(true)
		T.expect({ roles.sellFor, roles.bind, roles.ilvl, roles.hint }).toEqual({})
		local merchant = firstOf(TooltipModel.build(sword, nil, ctxFor("sword1h_60", { merchantOpen = true })).lines)
		T.expect(merchant.sellFor ~= nil).toBe(true)
		local elixir = ItemRoll.makeStack("potion_full", 1, "compact")
		local away = firstOf(TooltipModel.build(elixir, nil, { lang = "pl", view = "compact" }).lines)
		T.expect(away.noSell).toBeNil()
		local selling =
			firstOf(TooltipModel.build(elixir, nil, { lang = "pl", view = "compact", merchantOpen = true }).lines)
		T.expect(selling.noSell ~= nil).toBe(true)
	end)

	T.it(
		"touch: 'More ▸' ends the short view, 'Less ▾' the more one; the full view is the same as before",
		function()
			local sword = sample("sword1h_60", Rarities.LEGENDARY)
			for _, lang in { "pl", "en" } do
				local short = TooltipModel.build(sword, nil, { lang = lang, input = "touch", view = "compact" }).lines
				T.expect({ short[#short].role, short[#short].text })
					.toEqual({ "moreHint", Locale.T("ui.details.more", nil, lang) })
				local more = TooltipModel.build(sword, nil, { lang = lang, input = "touch", view = "more" }).lines
				T.expect({ more[#more].role, more[#more].text })
					.toEqual({ "lessHint", Locale.T("ui.details.less", nil, lang) })
				local full = TooltipModel.build(sword, nil, { lang = lang, input = "touch", view = "full" }).lines
				T.expect({ full[#full].role, full[#full].text })
					.toEqual({ "lessHint", Locale.T("ui.details.less", nil, lang) })
				local before = TooltipModel.build(sword, nil, { lang = lang, input = "touch" }).lines
				T.expect(#full).toBe(#before + 1)
				for index, line in before do
					T.expect({ index, full[index].role, full[index].text }).toEqual({ index, line.role, line.text })
				end
			end
		end
	)
end)

-- Owner 2026-11-10 ("bardzo dużo napisów, zbyt szczegółowe opisy"; UI plan, tooltip content): the compact tooltip of
-- every item fits COMPACT_MAX_OTHER lines besides its statistics (owner 2026-12-09: those all show; a mythic piece of
-- equipment one more, as above) of at most COMPACT_LINE
-- characters, a longer line shows its `short` text and the full view keeps the whole one; the skill bar tooltip keeps
-- at most TipText.SKILL_MAX_LINES lines.
T.describe("TooltipModel compact caps (owner 2026-11-10)", function()
	-- every non-equipment item, and every equipment type at the levels 20 to 100 (the red "Level 100" included)
	local function items(): { string }
		local out: { string } = {}
		for id, def in Items.byId do
			if def.category ~= "equipment" or not def.tier or def.fixedBonuses or (def.level or 0) % 20 == 0 then
				table.insert(out, id)
			end
		end
		table.sort(out)
		return out
	end

	T.it(
		"every item: COMPACT_MAX_OTHER lines besides the stats, each of at most COMPACT_LINE characters; full keeps all",
		function()
			local checked = 0
			for _, id in items() do
				local def = Items.get(id) :: Items.ItemDef
				local rolled = def.category == "equipment" and def.tier ~= nil
				for _, rarity in (if rolled then { Rarities.LEGENDARY, Rarities.MYTHIC } else { 0 }) do
					local item: any = if rarity ~= 0 then sample(id, rarity, 3) else ItemRoll.makeStack(id, 1, "caps")
					for _, lang in { "pl", "en" } do
						local ctx: any = {
							lang = lang,
							level = 60,
							class = if def.classes and def.classes[1] then def.classes[1] else "Warrior",
							input = "mouse",
							detailsKey = "Alt",
							view = "compact",
						}
						local short = TooltipModel.build(item, nil, ctx).lines
						local cap = TooltipModel.COMPACT_MAX_OTHER + (if rarity == Rarities.MYTHIC then 1 else 0)
						T.expect({ id, lang, others(short) <= cap }).toEqual({ id, lang, true })
						ctx.view = "full"
						local full = TooltipModel.build(item, nil, ctx).lines
						for _, line in short do
							local n = TooltipModel.visible(line.text)
							T.expect({ id, lang, line.role, n <= TooltipModel.COMPACT_LINE })
								.toEqual({ id, lang, line.role, true })
							if line.role == "effect" or line.role == "use" or line.role == "head" then
								-- the same line, or the short text of a longer one the full view shows whole
								local found = false
								for _, whole in full do
									if
										whole.role == line.role
										and (whole.text == line.text or whole.short == line.text)
									then
										found = true
										T.expect(whole.text ~= "" and TooltipModel.visible(whole.text) >= n).toBe(true)
									end
								end
								T.expect({ id, lang, line.role, found }).toEqual({ id, lang, line.role, true })
							end
						end
						checked += 1
					end
				end
			end
			T.expect(checked > 500).toBe(true)
		end
	)

	T.it(
		"the everlasting dungeon stones and the Scroll of Protection: a short line here, the whole text in full",
		function()
			for _, id in { "stone_dungeon_ashen_perm", "stone_dungeon_duskwood_perm", "scroll_protection" } do
				for _, lang in { "pl", "en" } do
					local item: any = ItemRoll.makeStack(id, 1, "short")
					local short =
						TooltipModel.build(item, nil, { lang = lang, view = "compact", input = "touch" }).lines
					local full = TooltipModel.build(item, nil, { lang = lang }).lines
					local compactEffect, fullEffect
					for _, line in short do
						if line.role == "effect" then
							compactEffect = line.text
						end
					end
					for _, line in full do
						if line.role == "effect" then
							fullEffect = line.text
						end
					end
					T.expect(compactEffect ~= nil and fullEffect ~= nil).toBe(true)
					T.expect({ id, lang, TooltipModel.visible(fullEffect) > TooltipModel.COMPACT_LINE })
						.toEqual({ id, lang, true })
					T.expect({ id, lang, TooltipModel.visible(compactEffect) <= TooltipModel.COMPACT_LINE })
						.toEqual({ id, lang, true })
					-- the details are a tap away: "More ▸" ends the short view on touch
					T.expect(short[#short].role).toBe("moreHint")
					T.expect(short[#short].text).toBe(Locale.T("ui.details.more", nil, lang))
				end
			end
		end
	)

	T.it('the more view: under the details key on PC (Left Alt by default), under "More ▸" on touch', function()
		local KeybindData = require("../src/shared/Data/Keybinds")
		local action = assert(KeybindData.get("item_details"))
		T.expect(action.default).toBe("LeftAlt")
		T.expect(KeybindData.allowed[action.default]).toBe("Alt")
		local item = sample("sword1h_60", Rarities.LEGENDARY, 3)
		for _, lang in { "pl", "en" } do
			local mouse = TooltipModel.build(item, nil, { lang = lang, view = "compact", input = "mouse" }).lines
			T.expect(mouse[#mouse].text).toBe(Locale.T("tooltip.more.mouse", { key = "Alt" }, lang))
			local touch = TooltipModel.build(item, nil, { lang = lang, view = "compact", input = "touch" }).lines
			T.expect(touch[#touch].text).toBe(Locale.T("ui.details.more", nil, lang))
			-- the more view on touch ends with "Less ▾", the way back
			local more = TooltipModel.build(item, nil, { lang = lang, view = "more", input = "touch" }).lines
			T.expect(more[#more].role).toBe("lessHint")
			T.expect(#more > #touch).toBe(true)
		end
	end)

	T.it("the skill bar tooltip: one line per compact part, at most SKILL_MAX_LINES", function()
		local compact = 0
		for _ in TipText.SKILL_COMPACT do
			compact += 1
		end
		T.expect(compact <= TipText.SKILL_MAX_LINES).toBe(true)
		local skills = 0
		for id in SkillData.byId do
			skills += 1
			for _, lang in { "pl", "en" } do
				for _, key in { `skill.{id}.name`, `skill.{id}.short` } do
					if Locale.has(key, lang) then
						local text = Locale.T(key, nil, lang)
						T.expect({ key, lang, string.find(text, "\n", 1, true) == nil }).toEqual({ key, lang, true })
					end
				end
			end
		end
		T.expect(skills > 50).toBe(true)
	end)
end)

-- Owner 2026-12-09: a rolled line of a base stat joins the base row (one "Armour" row), the change is the joined change.
T.describe("TooltipModel joins a rolled line into its base stat", function()
	T.it("armour line summed into the main armour, no own row, the more view writes the split", function()
		local plain = made("armor_heavy_60", Rarities.HEROIC, { { stat = "str", v = 3 } })
		plain.uid = "worn"
		local base = ItemRoll.itemStats(plain).base.armor
		local item = made("armor_heavy_60", Rarities.HEROIC, { { stat = "armor", v = -10 }, { stat = "str", v = 3 } })
		local lines = TooltipModel.build(item, nil, { lang = "pl" }).lines
		local main
		local armorRows = 0
		for _, line in lines do
			if line.main then
				main = line
			end
			if line.label == Locale.T("tipStat.armor", nil, "pl") then
				armorRows += 1
			end
		end
		T.expect(armorRows).toBe(1)
		T.expect(main.value).toBe(tostring(base - 10))
		local more = TooltipModel.build(item, nil, { lang = "pl", view = "more" }).lines
		local split = false
		for _, line in more do
			split = split or line.role == "split"
		end
		T.expect(split).toBe(true)
		-- compared with the plain one: the change is -10 on the joined number
		local compared = TooltipModel.build(item, nil, { lang = "pl", compare = { plain } }).lines
		for _, line in compared do
			if line.main then
				T.expect(TooltipModel.plain(line.delta :: string)).toBe(`({TooltipModel.MINUS}10)`)
			end
		end
	end)
end)

-- Owner 2026-12-15 (audit przedmioty-opisy P1-P6): one row per stat in fixed columns, "After equipping" in the more view.
T.describe("TooltipModel rows in columns (owner 2026-12-15)", function()
	local function rowsOf(lines: { TooltipModel.Line }, label: string): { TooltipModel.Line }
		local out: { TooltipModel.Line } = {}
		for _, line in lines do
			if line.kind == "row" and line.label == label then
				table.insert(out, line)
			end
		end
		return out
	end

	T.it("flat life and % life are one row; a legendary line joins the regular line of its stat", function()
		local item = made("ring_60", Rarities.LEGENDARY, {
			{ stat = "hp", v = 100 },
			{ stat = "hpPct", v = 1.4 },
			{ stat = "dropBonus", v = 4 },
			{ stat = "leg_dropBonus", v = 12 },
		})
		local lines = TooltipModel.build(item, nil, { lang = "pl" }).lines
		local life = rowsOf(lines, Locale.T("tipStat.maxHp", nil, "pl"))
		T.expect(#life).toBe(1)
		T.expect(life[1].value).toBe("+100 +1,4%")
		local loot = rowsOf(lines, Locale.T("tipStat.dropBonus", nil, "pl"))
		T.expect(#loot).toBe(1)
		T.expect({ loot[1].value, loot[1].tier }).toEqual({ "+16%", "legendary" })
		-- the more view writes the range of each line under the joined row
		local more = TooltipModel.build(item, nil, { lang = "pl", view = "more" }).lines
		local ranges = 0
		for n, line in more do
			if line.kind == "row" and line.label == loot[1].label then
				local k = n + 1
				while more[k] and more[k].role == "range" do
					ranges += 1
					k += 1
				end
			end
		end
		T.expect(ranges).toBe(2)
	end)

	T.it("a row's change has both parts when both change, each in its colour", function()
		local item = made("ring_60", Rarities.HEROIC, { { stat = "hp", v = 100 }, { stat = "hpPct", v = 1 } })
		local worn = made("ring_60", Rarities.HEROIC, { { stat = "hp", v = 80 }, { stat = "hpPct", v = 2 } })
		worn.uid = "worn"
		local lines = TooltipModel.build(item, nil, { lang = "pl", compare = { worn } }).lines
		local life = rowsOf(lines, Locale.T("tipStat.maxHp", nil, "pl"))[1]
		T.expect(life.deltaTone).toBe("mixed")
		T.expect(TooltipModel.plain(life.delta :: string)).toBe(`(+20 · {TooltipModel.MINUS}1,0%)`)
	end)

	T.it("every short row name fits its column (20 characters, pl and en)", function()
		for _, lang in { "pl", "en" } do
			local data: { [string]: string } = require(`../src/shared/Data/Localization/{lang}`) :: any
			local n = 0
			for key, text in data do
				if string.sub(key, 1, 8) == "tipStat." then
					n += 1
					T.expect({ key, lang, TooltipModel.visible(text) <= 20 }).toEqual({ key, lang, true })
				end
			end
			T.expect(n > 60).toBe(true)
		end
	end)

	T.it("After equipping: only in the more view, 1-4 totals that change, computed like the server", function()
		local worn = made("armor_heavy_60", Rarities.COMMON, {})
		worn.uid = "worn"
		local better = made("armor_heavy_60", Rarities.COMMON, { { stat = "hp", v = 150 } }, 5)
		local wornStats = ItemRoll.itemStats(worn)
		local derived: TooltipModel.Derived = {
			level = 60,
			stats = { str = 10, dex = 10, int = 10, vit = 10 } :: any,
			mods = { flat = table.clone(wornStats.flat), pct = table.clone(wornStats.pct) },
		}
		local ctx: any = { lang = "pl", class = "Warrior", level = 60, compare = { worn }, derived = derived }
		ctx.view = "compact"
		local compact = TooltipModel.build(better, nil, ctx).lines
		for _, line in compact do
			T.expect(line.role == "after" or line.role == "afterTitle").toBe(false)
		end
		ctx.view = "more"
		local more = TooltipModel.build(better, nil, ctx).lines
		local after: { TooltipModel.Line } = {}
		for _, line in more do
			if line.role == "after" then
				table.insert(after, line)
			end
		end
		T.expect(#after >= 1 and #after <= TooltipModel.AFTER_MAX).toBe(true)
		local life = rowsOf(after, Locale.T("tipStat.maxHp", nil, "pl"))[1]
		T.expect(life ~= nil).toBe(true)
		T.expect(string.find(life.value :: string, TooltipModel.ARROW, 1, true) ~= nil).toBe(true)
		T.expect(life.deltaTone).toBe("good")
		-- an identical copy changes nothing: no box
		local copy = made("armor_heavy_60", Rarities.COMMON, {})
		local same = TooltipModel.build(copy, nil, ctx).lines
		for _, line in same do
			T.expect(line.role == "after" or line.role == "afterTitle").toBe(false)
		end
	end)

	T.it("one price: at a merchant the offer replaces the value", function()
		local item = sample("sword1h_30", Rarities.HEROIC)
		local lines = TooltipModel.build(item, nil, { lang = "pl", merchantOpen = true }).lines
		local roles: { [string]: number } = {}
		for _, line in lines do
			roles[line.role] = (roles[line.role] or 0) + 1
		end
		T.expect({ roles.sellFor, roles.value }).toEqual({ 1, nil })
	end)
end)
