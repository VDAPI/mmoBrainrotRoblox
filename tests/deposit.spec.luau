--!strict
-- Account vault rules (audyt-plecak2, Logic/Deposit): put / take a whole stack or a part, a chosen empty slot, a full
-- vault or backpack, overflow above the size, "Add to stacks", gold between a character and the vault, the gold
-- upgrades and the "Skarbiec" pass.

local Config = require("../src/shared/Config")
local Deposit = require("../src/shared/Logic/Deposit")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Products = require("../src/shared/Data/Products")
local T = require("./Test")

local counter = 0
local function uid(): string
	counter += 1
	return `d{counter}`
end

local function stack(id: string, n: number?): any
	return ItemRoll.makeStack(id, n or 1, uid())
end

local function total(slots: { [string]: any }, id: string): number
	local n = 0
	for _, item in slots do
		if item.id == id then
			n += item.n
		end
	end
	return n
end

T.describe("Deposit (audyt-plecak2)", function()
	T.it("size: base, gold upgrades and the Skarbiec pass", function()
		local cfg = Config.Deposit
		T.expect(Deposit.size(nil, false)).toBe(cfg.baseSize)
		T.expect(Deposit.size(70, true)).toBe(70 + Products.VAULT_PASS_SLOTS)
		T.expect(Deposit.upgrades(cfg.baseSize)).toBe(0)
		T.expect(Deposit.nextPrice(cfg.baseSize)).toBe(cfg.upgradePrices[1])
		local max = cfg.baseSize + #cfg.upgradePrices * cfg.upgradeSlots
		T.expect(Deposit.upgrades(max)).toBe(#cfg.upgradePrices)
		T.expect(Deposit.nextPrice(max)).toBe(nil)
		T.expect(Deposit.upgrades(max + 500)).toBe(#cfg.upgradePrices)
		T.expect(Deposit.upgrades(cfg.baseSize - 5)).toBe(0)
		-- 60 -> 100 in 4 steps, every step dearer
		T.expect(max).toBe(100)
		for i = 2, #cfg.upgradePrices do
			T.expect(cfg.upgradePrices[i] > cfg.upgradePrices[i - 1]).toBe(true)
		end
	end)

	T.it("put a whole item: stacks first, then a free slot; the backpack slot empties", function()
		local inv = { ["3"] = stack("ore_iron", 10) }
		local dep = { ["1"] = stack("ore_iron", 5) }
		local err, a, b = Deposit.transfer(inv, 3, dep, 60, nil, nil, "deposit.full", uid)
		T.expect(err).toBe(nil)
		T.expect(inv["3"]).toBe(nil)
		T.expect(dep["1"].n).toBe(15)
		T.expect(a).toEqual({ 3 })
		T.expect(b).toEqual({ 1 })
	end)

	T.it("put into a chosen empty slot keeps the item (uid) as it is", function()
		local item = stack("potion_hp_1", 4)
		local inv = { ["1"] = item }
		local dep = {}
		local err = Deposit.transfer(inv, 1, dep, 60, 7, nil, "deposit.full", uid)
		T.expect(err).toBe(nil)
		T.expect(dep["7"]).toBe(item)
		T.expect(inv["1"]).toBe(nil)
	end)

	T.it("a part of a stack gets a fresh uid and leaves the rest", function()
		local item = stack("ore_iron", 30)
		local inv = { ["2"] = item }
		local dep = {}
		local err = Deposit.transfer(inv, 2, dep, 60, nil, 12, "deposit.full", uid)
		T.expect(err).toBe(nil)
		T.expect(inv["2"].n).toBe(18)
		T.expect(dep["1"].n).toBe(12)
		T.expect(dep["1"].uid ~= item.uid).toBe(true)
		-- into a chosen slot too
		local err2 = Deposit.transfer(inv, 2, dep, 60, 5, 8, "deposit.full", uid)
		T.expect(err2).toBe(nil)
		T.expect({ inv["2"].n, dep["5"].n }).toEqual({ 10, 8 })
		-- an amount above the stack moves all of it
		local err3 = Deposit.transfer(inv, 2, dep, 60, nil, 999, "deposit.full", uid)
		T.expect(err3).toBe(nil)
		T.expect(inv["2"]).toBe(nil)
		T.expect(total(dep, "ore_iron")).toBe(30)
	end)

	T.it("bad amounts, empty slots and a full side are refused without changes", function()
		local inv = { ["1"] = stack("ore_iron", 5) }
		local dep = {}
		T.expect((Deposit.transfer(inv, 1, dep, 60, nil, 0, "deposit.full", uid))).toBe("error.badRequest")
		T.expect((Deposit.transfer(inv, 1, dep, 60, nil, 1.5, "deposit.full", uid))).toBe("error.badRequest")
		T.expect((Deposit.transfer(inv, 9, dep, 60, nil, nil, "deposit.full", uid))).toBe("error.stale")
		local full = { ["1"] = stack("pickaxe") }
		local err = Deposit.transfer(inv, 1, full, 1, nil, nil, "deposit.full", uid)
		T.expect(err).toBe("deposit.full")
		T.expect(inv["1"].n).toBe(5)
		-- a chosen slot outside the size (or taken) falls back to the normal add
		local dep2 = { ["2"] = stack("pickaxe") }
		T.expect((Deposit.transfer(inv, 1, dep2, 2, 2, nil, "deposit.full", uid))).toBe(nil)
		T.expect(dep2["1"].n).toBe(5)
	end)

	T.it("a full stack partly fits: the rest stays where it was", function()
		local inv = { ["1"] = stack("ore_iron", 50) }
		local dep = { ["1"] = stack("ore_iron", 990) }
		local err = Deposit.transfer(inv, 1, dep, 1, nil, nil, "deposit.full", uid)
		T.expect(err).toBe(nil)
		T.expect({ dep["1"].n, inv["1"].n }).toEqual({ 999, 41 })
	end)

	T.it("overflow above the size can be taken out but never filled", function()
		local dep = { ["70"] = stack("ore_iron", 3) }
		local inv = {}
		T.expect(Deposit.shown(60, dep)).toBe(70)
		T.expect(Deposit.shown(60, {})).toBe(60)
		local err = Deposit.transfer(dep, 70, inv, 20, nil, nil, "inventory.full", uid)
		T.expect(err).toBe(nil)
		T.expect(dep["70"]).toBe(nil)
		-- putting into slot 70 of a 60-slot vault goes to slot 1 instead
		local err2 = Deposit.transfer(inv, 1, dep, 60, 70, nil, "deposit.full", uid)
		T.expect(err2).toBe(nil)
		T.expect({ dep["70"] == nil, dep["1"] ~= nil }).toEqual({ true, true })
	end)

	T.it("Add to stacks: only what already lies in the vault; bound and free never mix", function()
		local inv = {
			["1"] = stack("ore_iron", 20),
			["2"] = stack("potion_hp_1", 3),
			["4"] = stack("ore_iron", 7),
			["5"] = stack("pickaxe"),
		}
		local boundOre = stack("herb_moonpetal", 2)
		boundOre.bound = true
		inv["6"] = boundOre
		local dep = { ["1"] = stack("ore_iron", 1), ["2"] = stack("herb_moonpetal", 4), ["3"] = stack("pickaxe") }
		T.expect(Deposit.stackTargets(inv, dep, 60)).toEqual({ 1, 4 })
		local invChanged, depChanged, units = Deposit.stackAll(inv, dep, 60, uid)
		T.expect(units).toBe(27)
		T.expect(invChanged).toEqual({ 1, 4 })
		T.expect(depChanged).toEqual({ 1 })
		T.expect(dep["1"].n).toBe(28)
		T.expect({ inv["1"], inv["4"] }).toEqual({})
		T.expect({ inv["2"].n, inv["5"].id, inv["6"].n }).toEqual({ 3, "pickaxe", 2 })
		-- nothing left to stack
		local _, _, none = Deposit.stackAll(inv, dep, 60, uid)
		T.expect(none).toBe(0)
	end)

	T.it("gold: in and out without a fee, never below zero, never doubled", function()
		local err, c, b = Deposit.moveGold(1000, 50, 300, true)
		T.expect({ err, c, b }).toEqual({ nil, 700, 350 } :: any)
		err, c, b = Deposit.moveGold(700, 350, 350, false)
		T.expect({ err, c, b }).toEqual({ nil, 1050, 0 } :: any)
		-- nil = everything on the giving side
		err, c, b = Deposit.moveGold(1050, 0, nil, true)
		T.expect({ err, c, b }).toEqual({ nil, 0, 1050 } :: any)
		err, c, b = Deposit.moveGold(0, 1050, nil, false)
		T.expect({ err, c, b }).toEqual({ nil, 1050, 0 } :: any)
		-- refusals leave both sides as they were
		T.expect({ Deposit.moveGold(100, 0, 101, true) }).toEqual({ "shop.error.gold", 100, 0 })
		T.expect({ Deposit.moveGold(100, 10, 11, false) }).toEqual({ "deposit.error.goldShort", 100, 10 })
		T.expect({ Deposit.moveGold(100, 10, 0, true) }).toEqual({ "deposit.error.amount", 100, 10 })
		T.expect({ Deposit.moveGold(100, 10, -5, false) }).toEqual({ "deposit.error.amount", 100, 10 })
		T.expect({ Deposit.moveGold(100, 10, 2.5, true) }).toEqual({ "deposit.error.amount", 100, 10 })
		T.expect({ Deposit.moveGold(0, 10, nil, true) }).toEqual({ "shop.error.gold", 0, 10 })
		T.expect({ Deposit.moveGold(10, 0, nil, false) }).toEqual({ "deposit.error.goldShort", 10, 0 })
		local cap = Config.Deposit.maxGold
		T.expect({ Deposit.moveGold(10, cap - 5, 10, true) }).toEqual({ "deposit.error.goldMax", 10, cap - 5 })
		-- the sum is kept by every accepted move
		local sum = 0
		local cg, bg = 5000, 0
		for i = 1, 20 do
			local e, nc, nb = Deposit.moveGold(cg, bg, i * 37, i % 2 == 0)
			if not e then
				cg, bg = nc, nb
			end
			sum = cg + bg
			T.expect(sum).toBe(5000)
		end
	end)
end)
