--!strict
-- Kapłan A, Slayer, Hammer road (drzewka/kaplan pakiet C): Wave (stunSpread), Embers (emberStacks), Pull (pullReach),
-- Burning Trail / Wandering Spring (followZone) and Forge of Wrath (cdrEveryN; its uncapped areas are pakiet Z's
-- uncappedArea). Pure logic (Logic/Hammer, Logic/Skills); the node numbers come from fixture nodes (hooks summed like
-- Logic/Paths.passiveTotals, modify.bp merged like Logic/Paths.skillMods), not from Data/Paths/Cleric.

local Hammer = require("../src/shared/Logic/Hammer")
local Knockback = require("../src/shared/Logic/Knockback")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local HAMMER = SkillData.HAMMER

-- Fixture nodes of SPEC §2.2 (Młot): Fala 50% of the stun, Żar 5 stacks, Kuźnia Gniewu every 3rd enemy.
local NODES: { [string]: any } = {
	wave = { values = { share = 50 }, passive = { hooks = { stunSpread = "share" } } },
	embers = { values = { stacks = 5 }, passive = { hooks = { emberStacks = "stacks" } } },
	forge = {
		values = { every = 3, single = -35 },
		passive = { hooks = { cdrEveryN = "every", uncappedArea = "every", singleDamage = "single" } },
	},
}

local function hooksOf(ids: { string }): { [string]: number }
	local totals = { flat = {}, pct = {}, hooks = {} }
	for _, id in ids do
		Skills.addPassive(totals :: any, NODES[id], 1)
	end
	return totals.hooks
end

local function nova(): SkillData.SkillDef
	return SkillData.get(HAMMER.emberSkill) :: SkillData.SkillDef
end

T.describe("Hammer road (Kapłan A, C)", function()
	T.it("the node hooks sum to the numbers the logic reads", function()
		local hooks = hooksOf({ "wave", "embers", "forge" })
		T.expect(hooks[Hammer.HOOKS.stunSpread]).toBe(50)
		T.expect(hooks[Hammer.HOOKS.embers]).toBe(5)
		T.expect(hooks[Hammer.HOOKS.cdrEveryN]).toBe(3)
		T.expect(hooks.singleDamage).toBe(-35)
		T.expect(hooksOf({})[Hammer.HOOKS.stunSpread]).toBeNil()
	end)

	T.it(
		"Wave: half the stun on the enemies within 6 studs, never bosses, never the stunned one, never a copy",
		function()
			T.expect(Hammer.spreadDuration(2, 50)).toBeNear(1, 1e-9)
			T.expect(Hammer.spreadDuration(0.8, 50)).toBeNear(0.4, 1e-9)
			T.expect(Hammer.spreadDuration(2, 0)).toBe(0)
			T.expect(Hammer.spreads(true, false, 50)).toBe(true)
			T.expect(Hammer.spreads(true, true, 50)).toBe(false) -- no chain
			T.expect(Hammer.spreads(false, false, 50)).toBe(false) -- a monster's stun
			T.expect(Hammer.spreads(true, false, 0)).toBe(false)
			local r = HAMMER.spreadRadius
			local list: { Hammer.Candidate } = {
				{ id = "self", x = 0, z = 0, bossLike = false },
				{ id = "near", x = 3, z = 4, bossLike = false }, -- 5 studs
				{ id = "edge", x = r, z = 0, bossLike = false },
				{ id = "far", x = r + 0.5, z = 0, bossLike = false },
				{ id = "boss", x = 1, z = 1, bossLike = true },
			}
			T.expect(Hammer.spreadTargets("self", 0, 0, list)).toEqual({ "near", "edge" })
			T.expect(Hammer.spreadTargets("self", 0, 0, {})).toEqual({})
		end
	)

	T.it("Embers: one stack per enemy of an area cast, none from the cast that spent them; full at the hook", function()
		local max = hooksOf({ "embers" })[Hammer.HOOKS.embers]
		T.expect(Hammer.emberGains(max, true, true, false, false)).toBe(true)
		T.expect(Hammer.emberGains(max, false, true, false, false)).toBe(false) -- a single-target skill
		T.expect(Hammer.emberGains(max, true, false, false, false)).toBe(false) -- a splash, tick or pierce
		T.expect(Hammer.emberGains(max, true, true, true, false)).toBe(false) -- that enemy already counted
		T.expect(Hammer.emberGains(max, true, true, false, true)).toBe(false) -- the spending cast
		T.expect(Hammer.emberGains(0, true, true, false, false)).toBe(false) -- no node
		T.expect(Hammer.emberFull(4, max)).toBe(false)
		T.expect(Hammer.emberFull(5, max)).toBe(true)
		T.expect(Hammer.emberFull(5, 0)).toBe(false)
		T.expect(Hammer.spendsEmbers("holyNova")).toBe(true)
		T.expect(Hammer.spendsEmbers("consecrate")).toBe(false)
		local radius = nova().radius :: number
		T.expect(Hammer.emberRadius(radius)).toBe(radius * 2)
		T.expect(HAMMER.emberDuration).toBe(10)
	end)

	T.it("Forge of Wrath: every 3rd enemy of a cast -0.5 s of every cooldown, at most 3 times per cast", function()
		local n = hooksOf({ "forge" })[Hammer.HOOKS.cdrEveryN]
		local used = 0
		local total = 0
		for count = 1, 14 do
			local cut = Hammer.forgeCut(n, count, used)
			if cut > 0 then
				used += 1
				total += cut
			end
			T.expect({ count, cut > 0 }).toEqual({ count, count % 3 == 0 and count <= 9 })
		end
		T.expect(used).toBe(HAMMER.cdrMax)
		T.expect(total).toBeNear(1.5, 1e-9)
		T.expect(Hammer.forgeCut(0, 3, 0)).toBe(0)
	end)

	T.it("Pull: from the radius + 4 studs (the grown radius too) to 3 studs; bosses stay, players half", function()
		local skill = nova()
		local rank = 1
		local def, behaviour = Skills.effective(skill, rank, nil, { { pullReach = 4 } :: any }, false)
		T.expect(behaviour.pullReach).toBe(4)
		T.expect(Skills.pullRadius(def, behaviour)).toBe((skill.radius :: number) + 4)
		-- without the node Holy Nova pulls nothing
		local plain, none = Skills.effective(skill, rank, nil, nil, false)
		T.expect(Skills.pullRadius(plain, none)).toBe(0)
		-- an existing pull keeps its radius when larger
		T.expect(Skills.pullRadius({ radius = 8 } :: any, { pull = 20, pullReach = 4 } :: any)).toBe(20)
		T.expect(Skills.pullRadius({ radius = 8 } :: any, { pull = true, pullReach = 4 } :: any)).toBe(12)
		-- full Embers double the radius: the pull follows it
		local grown = table.clone(def)
		grown.radius = Hammer.emberRadius(def.radius :: number)
		T.expect(Skills.pullRadius(grown, behaviour)).toBe((skill.radius :: number) * 2 + 4)
		-- the pulled enemy stops PULL_GAP (3) studs short; bosses never move, players half the way
		local d = Knockback.pullDistance(12, 0, 0, 0)
		T.expect(d).toBe(12 - 3)
		T.expect(Knockback.PULL_GAP).toBe(3)
		T.expect(Knockback.scaled(d, "boss")).toBe(0)
		T.expect(Knockback.scaled(d, "player")).toBe(d * 0.5)
		T.expect(Knockback.scaled(d, "monster")).toBe(d)
	end)

	T.it("followZone: a breakpoint field of modify nodes (Burning Trail, Wandering Spring)", function()
		for _, id in { "consecrate", "sanctuary" } do
			local skill = SkillData.get(id) :: SkillData.SkillDef
			T.expect(skill ~= nil).toBe(true)
			local _, behaviour = Skills.effective(skill, 1, nil, { { followZone = true } :: any }, false)
			T.expect(behaviour.followZone).toBe(true)
			local _, none = Skills.effective(skill, 1, nil, nil, false)
			T.expect(none.followZone).toBeNil()
		end
	end)
end)
