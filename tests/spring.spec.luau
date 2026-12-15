--!strict
-- Cleric A, the Spring road (package F): Stream's copy target, Dormant Renew's wait and wake, Eternal Spring's hop and
-- uncapped field, Twin Springs' charges and zone limit, Dew's mana cap (Logic/Spring, Data/Skills.SPRING), and the
-- breakpoint fields reaching the effective skill (Logic/Skills.effective, as a modify node gives them).

local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local Spring = require("../src/shared/Logic/Spring")
local T = require("./Test")

local SPRING = SkillData.SPRING

T.describe("Spring: Stream (renewRefresh)", function()
	T.it("the copy goes to the nearest wounded ally without the healer's Renew within 20 studs", function()
		T.expect(SPRING.copyRadius).toBe(20)
		T.expect(Spring.copyTarget({
			{ fraction = 0.2, distance = 15, renewed = false },
			{ fraction = 0.9, distance = 5, renewed = false },
			{ fraction = 0.1, distance = 2, renewed = true }, -- already has it
			{ fraction = 1, distance = 1, renewed = false }, -- not wounded
			{ fraction = 0.1, distance = 21, renewed = false }, -- too far
		})).toBe(2)
		T.expect(Spring.copyTarget({ { fraction = 1, distance = 3, renewed = false } })).toBeNil()
		T.expect(Spring.copyTarget({})).toBeNil()
	end)

	T.it("Renew is the heal over time Stream follows", function()
		T.expect(SPRING.hots.renew).toBe(true)
		T.expect(SkillData.get("renew")).toBeTruthy()
		local heal = SkillData.get("heal") :: SkillData.SkillDef
		local _, bp = Skills.effective(heal, 1, nil, { { renewRefresh = true } })
		T.expect(bp.renewRefresh).toBe(true)
		local _, plain = Skills.effective(heal, 1, nil, nil)
		T.expect(plain.renewRefresh).toBeNil()
	end)
end)

T.describe("Spring: Dormant Renew (dormantHot)", function()
	T.it("waits up to 20 s only on a full-HP ally and only with the node", function()
		T.expect(Spring.dormantWait(1000, 1000, true)).toBe(20)
		T.expect(SPRING.dormantMax).toBe(20)
		T.expect(Spring.dormantWait(999.8, 1000, true)).toBe(20) -- rounding counts as full
		T.expect(Spring.dormantWait(900, 1000, true)).toBe(0)
		T.expect(Spring.dormantWait(1000, 1000, false)).toBe(0)
		T.expect(Spring.dormantWait(1000, 1000, nil)).toBe(0)
	end)

	T.it("a blow moves the first tick and the end back by the wait left", function()
		-- applied at 100 with a 20 s wait, 10 s Renew: first tick 121, end 130; hit at 105
		local nextTick, expiresAt = Spring.wake(120, 121, 130, 105)
		T.expect(nextTick).toBe(106)
		T.expect(expiresAt).toBe(115)
		-- after the wait it simply runs (nothing moves)
		nextTick, expiresAt = Spring.wake(120, 122, 130, 121.5)
		T.expect(nextTick).toBe(122)
		T.expect(expiresAt).toBe(130)
	end)
end)

T.describe("Spring: Eternal Spring (renewHop, uncappedZone)", function()
	T.it("Renew hops to the most wounded new ally below 90 % within 30 studs", function()
		T.expect(SPRING.hopBelow).toBe(90)
		T.expect(SPRING.hopRadius).toBe(30)
		T.expect(Spring.hopTarget({
			{ fraction = 0.95, distance = 5, renewed = false }, -- not wounded enough
			{ fraction = 0.6, distance = 25, renewed = false },
			{ fraction = 0.3, distance = 10, renewed = false, visited = true }, -- this cast already healed it
			{ fraction = 0.2, distance = 10, renewed = true }, -- has the healer's Renew
			{ fraction = 0.1, distance = 31, renewed = false }, -- too far
			{ fraction = 0.8, distance = 3, renewed = false },
		})).toBe(2)
		T.expect(Spring.hopTarget({ { fraction = 0.9, distance = 1, renewed = false } })).toBeNil()
	end)

	T.it("at most hopMax hops per cast", function()
		T.expect(SPRING.hopMax).toBe(4)
		T.expect(Spring.hopsLeft(0)).toBe(true)
		T.expect(Spring.hopsLeft(SPRING.hopMax - 1)).toBe(true)
		T.expect(Spring.hopsLeft(SPRING.hopMax)).toBe(false)
	end)

	T.it("a field's zoneCap heals the most wounded; uncappedZone (field or hook) lifts it", function()
		T.expect(Spring.zoneCap(nil, nil, 0)).toBeNil() -- today: no cap
		T.expect(Spring.zoneCap(3, nil, 0)).toBe(3)
		T.expect(Spring.zoneCap(3, { zoneCap = 2 }, 0)).toBe(2)
		T.expect(Spring.zoneCap(3, { uncappedZone = true }, 0)).toBeNil()
		T.expect(Spring.zoneCap(3, nil, 1)).toBeNil()
		T.expect(Spring.zoneCap(0, nil, 0)).toBe(1)
		T.expect(Spring.zoneTargets({ 0.9, 0.2, 0.5, 0.1 }, 2)).toEqual({ 2, 4 })
		T.expect(Spring.zoneTargets({ 0.9, 0.2, 0.5, 0.1 }, nil)).toEqual({ 1, 2, 3, 4 })
		T.expect(Spring.zoneTargets({ 0.5, 0.5, 0.5 }, 2)).toEqual({ 1, 2 }) -- ties: the first
	end)

	T.it("a modify node's renewHop / dormantHot / uncappedZone reach the effective skills", function()
		local renew = SkillData.get("renew") :: SkillData.SkillDef
		local _, bp = Skills.effective(renew, 1, nil, { { renewHop = true }, { dormantHot = true } })
		T.expect(bp.renewHop).toBe(true)
		T.expect(bp.dormantHot).toBe(true)
		local sanctuary = SkillData.get("sanctuary") :: SkillData.SkillDef
		local _, zone = Skills.effective(sanctuary, 1, nil, { { uncappedZone = true } })
		T.expect(zone.uncappedZone).toBe(true)
	end)
end)

T.describe("Spring: Twin Springs (zoneLimit)", function()
	T.it("two Sanctuaries: 2 charges, half the duration", function()
		local sanctuary = SkillData.get("sanctuary") :: SkillData.SkillDef
		local base = Skills.scaled(sanctuary, sanctuary.duration, 1)
		local def, bp = Skills.effective(sanctuary, 1, nil, { { zoneLimit = 2, add = { duration = -base / 2 } } })
		T.expect(bp.zoneLimit).toBe(2)
		T.expect(Spring.charges(bp)).toBe(2)
		T.expect(Skills.scaled(def, def.duration, 1)).toBe(base / 2)
		T.expect(Spring.charges({ cdCharges = 3, zoneLimit = 2 })).toBe(3)
		T.expect(Spring.charges({})).toBeNil()
	end)

	T.it("a field over the limit ends the oldest; no limit ends none", function()
		T.expect(Spring.evictCount(0, 2)).toBe(0)
		T.expect(Spring.evictCount(1, 2)).toBe(0)
		T.expect(Spring.evictCount(2, 2)).toBe(1)
		T.expect(Spring.evictCount(4, 2)).toBe(3)
		T.expect(Spring.evictCount(5, nil)).toBe(0)
		T.expect(Spring.evictCount(1, 0)).toBe(1) -- a limit below 1 counts as 1
	end)
end)

T.describe("Spring: Dew (hotManaBack)", function()
	T.it("0.4 % of max mana per tick, at most 2 % per second", function()
		T.expect(SPRING.manaCap).toBe(2)
		T.expect(SPRING.manaSkills.renew).toBe(true)
		T.expect(SPRING.manaSkills.sanctuary).toBe(true)
		local window = { at = -math.huge, given = 0 }
		local total = 0
		for _ = 1, 7 do -- 7 ticks in the same second (several allies in the field)
			total += Spring.manaBack(window, 10, 1000, 0.4)
		end
		T.expect(total).toBeNear(20, 1e-9)
		T.expect(Spring.manaBack(window, 10.9, 1000, 0.4)).toBe(0)
		T.expect(Spring.manaBack(window, 11, 1000, 0.4)).toBeNear(4, 1e-9) -- a new second
		T.expect(Spring.manaBack(window, 12, 1000, 0)).toBe(0) -- without the node
		T.expect(Spring.manaBack(window, 12, 0, 0.4)).toBe(0)
	end)
end)
