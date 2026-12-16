--!strict
-- Kapłan A, Healer, Frontline road (drzewka/kaplan pakiet H): Hallowed Ground (healZone on Consecrate), Leap to the
-- Wounded (allyLeap), Sacrifice (hpCost), Rhythm (strikeCount) and Poured Light (damageHealsParty). Pure logic
-- (Logic/Frontline, Logic/Skills); the node numbers come from fixture nodes (hooks summed like
-- Logic/Paths.passiveTotals, modify.bp merged like Logic/Paths.skillMods), not from Data/Paths/Cleric.

local Frontline = require("../src/shared/Logic/Frontline")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local FRONTLINE = SkillData.FRONTLINE

-- Fixture nodes of SPEC §2 (Pierwsza Linia): Ofiara 1.5 HP per mana, Przelane Światło 25%; the modify nodes' bp.
local NODES: { [string]: any } = {
	sacrifice = { values = { perMana = 1.5 }, passive = { hooks = { hpCost = "perMana" } } },
	pouredLight = { values = { share = 25 }, passive = { hooks = { damageHealsParty = "share" } } },
}
local HALLOWED = { healZone = { duration = 2, pct = 3 } }
local LEAP = { allyLeap = { range = 15, pct = 120 } }
local RHYTHM = { strikeCount = { every = 3, hpPct = 8, radius = 15 } }

local function hooksOf(ids: { string }): { [string]: number }
	local totals = { flat = {}, pct = {}, hooks = {} }
	for _, id in ids do
		Skills.addPassive(totals :: any, NODES[id], 1)
	end
	return totals.hooks
end

local function skill(id: string): SkillData.SkillDef
	return SkillData.get(id) :: SkillData.SkillDef
end

T.describe("Frontline road (Kapłan A, H)", function()
	T.it("the node hooks sum to the numbers the logic reads", function()
		local hooks = hooksOf({ "sacrifice", "pouredLight" })
		T.expect(hooks[Frontline.HOOKS.hpCost]).toBe(1.5)
		T.expect(hooks[Frontline.HOOKS.damageHealsParty]).toBe(25)
		T.expect(hooksOf({})[Frontline.HOOKS.hpCost]).toBeNil()
	end)

	T.it("Hallowed Ground: Consecrate's healZone heals 3% of max HP a second; own heals keep their base", function()
		local consecrate = skill("consecrate")
		local _, behaviour = Skills.effective(consecrate, 1, nil, { HALLOWED :: any }, false)
		T.expect(behaviour.healZone).toEqual({ duration = 2, pct = 3 })
		T.expect(Frontline.hasOwnHeal(consecrate.values)).toBe(false)
		T.expect(Frontline.zoneHeal(false, 0, 1000, behaviour.healZone.pct)).toBeNear(30, 1e-9)
		-- Circle of Light (heal of its own) keeps "pct % of its heal": no balance change
		local circle = skill("circleOfLight")
		T.expect(Frontline.hasOwnHeal(circle.values)).toBe(true)
		T.expect(Frontline.zoneHeal(true, 200, 1000, 6)).toBeNear(12, 1e-9)
		T.expect(Frontline.hasOwnHeal(skill("sanctuary").values)).toBe(true)
		T.expect(Frontline.zoneHeal(false, 0, 1000, 0)).toBe(0)
		-- followZone (pakiet C) stacks with it
		local _, both = Skills.effective(consecrate, 1, nil, { HALLOWED :: any, { followZone = true } :: any }, false)
		T.expect(both.followZone).toBe(true)
		T.expect(both.healZone ~= nil).toBe(true)
	end)

	T.it("Leap to the Wounded: an allied player within 15 studs, 2 studs before them, heals 120% of the hit", function()
		local strike = skill("holyStrike")
		local def, behaviour = Skills.effective(strike, 1, nil, { LEAP :: any }, false)
		local spec = behaviour.allyLeap
		T.expect(spec).toEqual({ range = 15, pct = 120 })
		T.expect(Frontline.leaps(spec, true, false, 14.9)).toBe(true)
		T.expect(Frontline.leaps(spec, true, false, 15)).toBe(true)
		T.expect(Frontline.leaps(spec, true, false, 15.1)).toBe(false)
		T.expect(Frontline.leaps(spec, false, false, 5)).toBe(false) -- not an ally
		T.expect(Frontline.leaps(spec, true, true, 0)).toBe(false) -- the caster
		T.expect(Frontline.leaps(nil, true, false, 5)).toBe(false) -- no node
		local dmg = Skills.valueAt(def, "dmg", 1)
		T.expect(Frontline.leapHeal(100, dmg, spec.pct)).toBeNear(100 * dmg / 100 * 1.2, 1e-9)
		T.expect(Frontline.leapHeal(100, dmg, 0)).toBe(0)
		local x, z = Frontline.landing(0, 0, 10, 0)
		T.expect(x).toBeNear(10 - FRONTLINE.leapGap, 1e-9)
		T.expect(z).toBeNear(0, 1e-9)
		local sx, sz = Frontline.landing(0, 0, 3, 4) -- 5 studs: lands 2 before
		T.expect(math.sqrt((3 - sx) ^ 2 + (4 - sz) ^ 2)).toBeNear(FRONTLINE.leapGap, 1e-9)
		local nx, nz = Frontline.landing(1, 1, 2, 1) -- already close: stay
		T.expect({ nx, nz }).toEqual({ 1, 1 })
	end)

	T.it("Sacrifice: no mana, the cost in HP (1 mana = 1.5 HP), never below 10% of max HP", function()
		local per = hooksOf({ "sacrifice" })[Frontline.HOOKS.hpCost]
		T.expect(Frontline.hpPay(12, 50, 500, 1000, per)).toBeNil() -- the mana pays
		T.expect(Frontline.hpPay(12, 5, 500, 1000, per)).toBeNear(18, 1e-9)
		T.expect(Frontline.hpPay(40, 0, 160, 1000, per)).toBeNear(60, 1e-9) -- 100 left = exactly 10%
		T.expect(Frontline.hpPay(40, 0, 159, 1000, per)).toBeNil() -- would drop below 10%
		T.expect(Frontline.hpPay(12, 5, 500, 1000, 0)).toBeNil() -- no node
		T.expect(Frontline.hpPay(0, 0, 500, 1000, per)).toBeNil() -- free cast
		T.expect(FRONTLINE.hpFloor).toBe(10)
	end)

	T.it("Rhythm: every 3rd landed Holy Strike heals the party 8% of max HP within 15 studs", function()
		local _, behaviour = Skills.effective(skill("holyStrike"), 1, nil, { RHYTHM :: any }, false)
		local spec = behaviour.strikeCount
		T.expect(spec).toEqual({ every = 3, hpPct = 8, radius = 15 })
		local count, fired = 0, {}
		for i = 1, 9 do
			local fires
			count, fires = Frontline.rhythm(count, spec)
			if fires then
				table.insert(fired, i)
			end
		end
		T.expect(fired).toEqual({ 3, 6, 9 })
		T.expect(count).toBe(0)
		T.expect({ Frontline.rhythm(5, nil) }).toEqual({ 0, false })
		T.expect({ Frontline.rhythm(0, { every = 1, hpPct = 8, radius = 15 }) }).toEqual({ 0, true })
	end)

	T.it("Poured Light: 25% of a hit split evenly between the wounded allies, full ones get nothing", function()
		local pct = hooksOf({ "pouredLight" })[Frontline.HOOKS.damageHealsParty]
		T.expect(Frontline.pouredShares(400, pct, { 0.5, 0.9 })).toEqual({ 50, 50 })
		T.expect(Frontline.pouredShares(400, pct, { 0.5, 1, 0.2 })).toEqual({ 50, 0, 50 })
		T.expect(Frontline.pouredShares(400, pct, { 1, 1 })).toEqual({ 0, 0 })
		T.expect(Frontline.pouredShares(400, pct, {})).toEqual({})
		T.expect(Frontline.pouredShares(0, pct, { 0.5 })).toEqual({ 0 })
		T.expect(Frontline.pouredShares(400, 0, { 0.5 })).toEqual({ 0 })
		T.expect(FRONTLINE.partyRadius).toBe(15)
	end)
end)
