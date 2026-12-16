--!strict
-- Audit przedmioty-ekwipunek (owner 2026-12-15): the power bar under the character (Logic/GearPower: the server's own
-- equipment sums, the change an item would make), the slots round the figure and their empty hints
-- (Logic/GearSlots), and the build sets that remember the weapon and the off-hand (Logic/Paths `gear`).
local fs = require("@lune/fs")

local Classes = require("../src/shared/Data/Classes")
local GearPower = require("../src/shared/Logic/GearPower")
local GearSlots = require("../src/shared/Logic/GearSlots")
local ItemScore = require("../src/shared/Logic/ItemScore")
local Items = require("../src/shared/Data/Items")
local Paths = require("../src/shared/Logic/Paths")
local Rarities = require("../src/shared/Data/Rarities")
local StatCalc = require("../src/shared/Logic/StatCalc")
local StatPlan = require("../src/shared/Logic/StatPlan")
local T = require("./Test")

local function made(id: string, uid: string): any
	local def = Items.get(id) :: Items.ItemDef
	return {
		uid = uid,
		id = id,
		rarity = Rarities.COMMON,
		ilvl = def.level or 1,
		bonuses = {},
		up = 0,
		bound = false,
		n = 1,
		rv = Rarities.RV,
	}
end

-- What the server sends as derived.mods for `equipment` (the gear the only source).
local function inputFor(classId: string, equipment: any): GearPower.Input
	return {
		level = 30,
		stats = StatPlan.startOf(classId) :: any,
		classId = classId,
		mods = StatCalc.merge({ GearPower.source(equipment) }, "source.total"),
		worn = equipment,
	}
end

local function context(classId: string): ItemScore.Context
	return { classId = classId, level = 30 }
end

T.describe("GearPower", function()
	T.it("adds the worn gear as the server does (StatService with EquipmentService's source and weapon)", function()
		local eq = { weapon = made("sword1h_30", "w"), helmet = made("helmet_heavy_30", "h") }
		local input = inputFor("Warrior", eq)
		local server = StatCalc.compute({
			level = 30,
			stats = input.stats,
			sources = { GearPower.source(eq) },
			weapon = GearPower.weapon(eq),
		}).values
		local power = GearPower.of(input, eq)
		T.expect(power.attack).toBeNear(server.physAtk, 1e-6)
		T.expect(power.armor).toBeNear(server.armor, 1e-6)
		T.expect(power.hp).toBeNear(server.maxHp, 1e-6)
		-- the worn gear against itself changes nothing
		T.expect(GearPower.change(input, eq)).toEqual({ attack = 0, armor = 0, hp = 0 })
	end)

	T.it("the attack is the class's own: magic for mages and clerics, physical for the rest", function()
		T.expect(GearPower.attackKey("Warrior")).toBe("physAtk")
		T.expect(GearPower.attackKey("Hunter")).toBe("physAtk")
		T.expect(GearPower.attackKey("Mage")).toBe("magAtk")
		T.expect(GearPower.attackKey("Cleric"))
			.toBe(if (Classes.get("Cleric") :: any).basicAttack.kind == "magic" then "magAtk" else "physAtk")
	end)

	T.it("a better helmet raises the armour, a two-hander takes the shield's armour off", function()
		local eq = {
			weapon = made("sword1h_30", "w"),
			offhand = made("shield_30", "s"),
			helmet = made("helmet_heavy_30", "h"),
		}
		local input = inputFor("Warrior", eq)
		local helmet = GearPower.after(made("helmet_heavy_35", "h2"), eq, context("Warrior")) :: any
		T.expect(helmet.helmet.uid).toBe("h2")
		T.expect(GearPower.change(input, helmet).armor > 0).toBe(true)
		local twoHanded = GearPower.after(made("sword2h_30", "w2"), eq, context("Warrior")) :: any
		T.expect(twoHanded.offhand).toBe(nil)
		T.expect(twoHanded.weapon.uid).toBe("w2")
		local d = GearPower.change(input, twoHanded)
		T.expect(d.attack > 0).toBe(true)
		-- the shield's armour goes with it (a sword carries none)
		T.expect(d.armor).toBe(GearPower.change(input, GearPower.without(eq, "offhand")).armor)
		T.expect(GearPower.change(input, GearPower.without(eq, "offhand")).armor < 0).toBe(true)
		-- the weapon taken off: bare hands
		T.expect(GearPower.change(input, GearPower.without(eq, "weapon")).attack < 0).toBe(true)
	end)

	T.it(
		"a ring goes into the free ring slot; worn items, another class's items and backpacks change nothing",
		function()
			local eq = { ring1 = made("ring_30", "r1") }
			local after = GearPower.after(made("ring_35", "r2"), eq, context("Warrior")) :: any
			T.expect(after.ring1.uid).toBe("r1")
			T.expect(after.ring2.uid).toBe("r2")
			T.expect(GearPower.after(eq.ring1, eq, context("Warrior"))).toBe(nil)
			T.expect(GearPower.after(made("staff_30", "st"), eq, context("Warrior"))).toBe(nil)
			T.expect(GearPower.after(made("backpack_20", "b"), eq, context("Warrior"))).toBe(nil)
		end
	)
end)

T.describe("GearSlots", function()
	T.it("every equipment slot stands once round the figure, five rows a side and the backpack under it", function()
		local seen: { [string]: number } = {}
		for _, list in { GearSlots.LEFT, GearSlots.RIGHT, { GearSlots.BOTTOM } } do
			for _, id in list do
				seen[id] = (seen[id] or 0) + 1
			end
		end
		for _, id in Items.equipmentSlots do
			T.expect({ id, seen[id] }).toEqual({ id, 1 })
		end
		T.expect(#GearSlots.LEFT).toBe(GearSlots.ROWS)
		T.expect(#GearSlots.RIGHT).toBe(GearSlots.ROWS)
	end)

	T.it("an empty slot lists the class's own kinds, at most three, never the slot's own name", function()
		local function name(kind: string): string
			return kind
		end
		T.expect(GearSlots.namesLine("weapon", "Warrior", "Broń", name)).toBe("sword1h, axe1h, mace1h…")
		T.expect(GearSlots.namesLine("offhand", "Hunter", "Druga ręka", name)).toBe("quiver")
		T.expect(GearSlots.namesLine("necklace", "Mage", "necklace", name)).toBe("")
		T.expect(#GearSlots.typesFor("armor", "Cleric")).toBe(2) -- heavy and light
		T.expect(#GearSlots.typesFor("backpack", "Cleric")).toBe(0)
		for _, id in Items.equipmentSlots do
			T.expect(string.sub(GearSlots.fromKey(id), 1, 11)).toBe("equip.from.")
		end
	end)

	T.it("the figure in the equipment column turns only by the player's hand", function()
		local source = fs.readFile("src/client/UI/Screens/CharacterWindow/GearPreview.luau")
		T.expect(string.find(source, "PreviewTurn(scope", 1, true) ~= nil).toBe(true)
		T.expect(string.find(source, "PreviewOrbit.step", 1, true)).toBe(nil)
	end)
end)

T.describe("Build sets remember the weapon and the off-hand", function()
	T.it("the set left keeps the worn weapon and off-hand; a switch back brings their uids", function()
		local c: any = {
			class = "Warrior",
			level = 30,
			stats = StatPlan.startOf("Warrior"),
			statPoints = StatPlan.total(30),
			path = { nodes = {}, bp = {} },
			hotbar = {},
			ranks = {},
			bars = {},
			respecFree = false,
			poolsVersion = 1,
			buildSlot = 1,
			equipment = { weapon = made("sword1h_30", "w1"), offhand = made("shield_30", "s1") },
		}
		local api = Paths :: any
		local swap = api.swapSets(c)
		T.expect(swap.other.gear).toEqual({ weapon = "w1", offhand = "s1" })
		T.expect(swap.active.gear).toBe(nil)
		c.buildOther = swap.other
		c.equipment = { weapon = made("sword2h_30", "w2") }
		local back = api.swapSets(c)
		T.expect(back.active.gear).toEqual({ weapon = "w1", offhand = "s1" })
		T.expect(back.other.gear).toEqual({ weapon = "w2" })
		-- a broken saved field is dropped
		c.buildOther = { gear = { weapon = 5 } }
		T.expect(api.swapSets(c).active.gear).toBe(nil)
	end)
end)
