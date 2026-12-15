--!strict
-- Kapłan A, Slayer, Sun road (drzewka/kaplan pakiet B): Pierce (pierceMarked), Flare / Halo (centerOnTarget), Blinding
-- Ring (selfRing), Scorch (rampSameTarget) and Zenith (beam). Pure logic (Logic/Sun, Logic/Skills.effective,
-- Logic/SkillAim); the node numbers come from fixture modify nodes (SPEC §2.2 Słońce), not from Data/Paths/Cleric.

local BreakpointKeys = require("./BreakpointKeys")
local SkillAim = require("../src/shared/Logic/SkillAim")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local Sun = require("../src/shared/Logic/Sun")
local T = require("./Test")

local SUN = SkillData.SUN

-- Fixture modify.bp of SPEC §2.2 (Słońce) and the Halo of the healer's crown.
local BP: { [string]: any } = {
	pierce = { pierceMarked = { pct = 60, reach = 8 } }, -- lightRay
	flare = { centerOnTarget = 25 }, -- radiance
	halo = { centerOnTarget = 20 }, -- circleOfLight
	ring = { selfRing = { radius = 8, duration = 0.6 } }, -- blindingLight
	scorch = { rampSameTarget = { step = 8, max = 40 } }, -- lightRay
	zenith = { beam = { growth = 10, max = 60, jumps = 2, radius = 8, silence = 3 } }, -- lightRay
}

local function get(id: string): SkillData.SkillDef
	return SkillData.get(id) :: SkillData.SkillDef
end

T.describe("Sun road (Kapłan A, B)", function()
	T.it("the fixture fields are known breakpoint keys and reach the behaviour", function()
		for _, bp in BP do
			for key in bp do
				T.expect(BreakpointKeys[key]).toBe(true)
			end
		end
		local _, behaviour = Skills.effective(get("lightRay"), 1, nil, { BP.pierce, BP.scorch }, false)
		T.expect(behaviour.pierceMarked.pct).toBe(60)
		T.expect(behaviour.rampSameTarget.max).toBe(40)
		local plain, none = Skills.effective(get("lightRay"), 1, nil, nil, false)
		T.expect(none.pierceMarked).toBeNil()
		T.expect(plain.type).toBe("projectile")
	end)

	T.it("Pierce: only on the caster's marked target, the nearest enemy behind it within 8 studs", function()
		T.expect(Sun.pierceShare(BP.pierce.pierceMarked, true)).toBe(60)
		T.expect(Sun.pierceShare(BP.pierce.pierceMarked, false)).toBe(0)
		T.expect(Sun.pierceShare(nil, true)).toBe(0)
		local from, at = { x = 0, z = 0 }, { x = 10, z = 0 }
		local list: { Sun.Candidate } = {
			{ id = "target", x = 10, z = 0 },
			{ id = "front", x = 5, z = 0 }, -- between the caster and the target
			{ id = "behind", x = 15, z = 1 },
			{ id = "nearer", x = 13, z = -2 },
			{ id = "wide", x = 12, z = SUN.pierceWidth + 1 }, -- off the line
			{ id = "far", x = 18.5, z = 0 }, -- 8.5 behind
		}
		T.expect(Sun.pierceTarget(from, at, "target", 8, list)).toBe("nearer")
		T.expect(Sun.pierceTarget(from, at, "target", 2, list)).toBeNil()
		T.expect(Sun.pierceTarget(from, from, "target", 8, list)).toBeNil() -- no direction
	end)

	T.it("Flare / Halo: the circle goes on an aimed point within the reach (the bar aims it)", function()
		local flare = Skills.effective(get("radiance"), 1, nil, { BP.flare }, false)
		T.expect(flare.target).toBe("point")
		T.expect(flare.range).toBe(25)
		T.expect(flare.type).toBe("circleSelf")
		T.expect(get("radiance").target).toBe("none") -- the data stays
		local halo = Skills.effective(get("circleOfLight"), 1, nil, { BP.halo }, false)
		T.expect(halo.target).toBe("point")
		T.expect(halo.range).toBe(20)
		T.expect(Sun.center({ x = 0, z = 0 }, { x = 10, z = 0 }, 25)).toEqual({ x = 10, z = 0 })
		T.expect(Sun.center({ x = 0, z = 0 }, { x = 30, z = 40 }, 25)).toEqual({ x = 15, z = 20 })
		T.expect(Sun.center({ x = 1, z = 2 }, nil, 25)).toEqual({ x = 1, z = 2 })
		-- a tap: Flare at the enemy we fight, Halo under the selected ally or at our feet (never at an enemy)
		local function source(kind: string, target: boolean, ally: boolean): string
			return SkillAim.source({
				kind = kind,
				mode = "point",
				manual = false,
				target = target,
				nearest = true,
				ally = ally,
			})
		end
		T.expect(source("circleSelf", true, false)).toBe("target")
		T.expect(source("groupHeal", true, false)).toBe("feet")
		T.expect(source("groupHeal", false, true)).toBe("ally")
		T.expect(SkillAim.seeks("groupHeal", "point")).toBe(false)
		T.expect(SkillAim.aims("groupHeal", "self")).toBe(false) -- Circle of Light without the node: as before
	end)

	T.it("Blinding Ring: a ring field reaches the cone's handler, the cone itself unchanged", function()
		local def, behaviour = Skills.effective(get("blindingLight"), 1, nil, { BP.ring }, false)
		T.expect(def.type).toBe("cone")
		T.expect(behaviour.selfRing.radius).toBe(8)
		T.expect(behaviour.selfRing.duration).toBe(0.6)
	end)

	T.it(
		"Scorch: +8% per landed hit on the same target, at most +40%; another target or a pause starts over",
		function()
			local spec = BP.scorch.rampSameTarget
			local ramp: Sun.Ramp? = nil
			local seen = {}
			for i = 1, 7 do
				table.insert(seen, Sun.rampBonus(ramp, "a", i, spec))
				ramp = Sun.rampAfter(ramp, "a", i)
			end
			T.expect(seen).toEqual({ 0, 8, 16, 24, 32, 40, 40 })
			T.expect(Sun.rampBonus(ramp, "b", 8, spec)).toBe(0) -- another target
			local other = Sun.rampAfter(ramp, "b", 8)
			T.expect(other.hits).toBe(1)
			T.expect(Sun.rampBonus(other, "a", 9, spec)).toBe(0) -- back to the first one: reset
			local late = 8 + SUN.rampWindow + 0.1
			T.expect(Sun.rampBonus(other, "b", late, spec)).toBe(0)
			T.expect(Sun.rampAfter(other, "b", late).hits).toBe(1)
			T.expect(Sun.rampBonus(other, "b", 9, nil)).toBe(0) -- no node
		end
	)

	T.it("Zenith: the ray becomes a held beam that pays per tick and stands", function()
		local def, behaviour = Skills.effective(get("lightRay"), 1, nil, { BP.zenith }, false)
		T.expect(def.type).toBe("beam")
		T.expect(def.hold).toBe(true)
		T.expect(def.interval).toBe(SUN.beamInterval)
		T.expect(Skills.beamTicks(def)).toBe(math.floor(SUN.beamDuration / SUN.beamInterval))
		T.expect(def.channelMove).toBeNil()
		T.expect(Skills.cost(def, 1, 30, "Cleric")).toBe(0)
		local drain = Skills.drain(def, 1, 1000, nil, 1)
		T.expect(drain > 0).toBe(true)
		T.expect(behaviour.beam.silence).toBe(3)
		-- a beam without the ray's type (a circle) is left alone
		local nova = Skills.effective(get("radiance"), 1, nil, { BP.zenith }, false)
		T.expect(nova.type).toBe("circleSelf")
		T.expect(get("lightRay").type).toBe("projectile")
	end)

	T.it("Zenith: +10% a second up to +60%, two jumps within 8 studs", function()
		local spec = BP.zenith.beam
		local interval = SUN.beamInterval
		local base = 100 * SUN.beamTick
		T.expect(Sun.beamTickPct(100, spec, 1, interval)).toBeNear(base, 1e-9)
		T.expect(Sun.beamTickPct(100, spec, 3, interval)).toBeNear(base * 1.1, 1e-9) -- 1 s in
		T.expect(Sun.beamTickPct(100, spec, 13, interval)).toBeNear(base * 1.6, 1e-9) -- 6 s: the cap
		T.expect(Sun.beamTickPct(100, spec, 40, interval)).toBeNear(base * 1.6, 1e-9)
		T.expect(Sun.jumpPct(40)).toBeNear(40 * SUN.beamJumpPct / 100, 1e-9)
		local list: { Sun.Candidate } = {
			{ id = "t", x = 0, z = 0 },
			{ id = "c", x = 6, z = 0 },
			{ id = "a", x = 3, z = 0 },
			{ id = "b", x = 0, z = 3 }, -- ties with a: lower id first
			{ id = "out", x = 8.5, z = 0 },
		}
		T.expect(Sun.beamJumps("t", { x = 0, z = 0 }, spec, list)).toEqual({ "a", "b" })
		T.expect(Sun.beamJumps("t", { x = 0, z = 0 }, { jumps = 0, radius = 8 }, list)).toEqual({})
		T.expect(Sun.beamJumps("t", { x = 0, z = 0 }, spec, { list[1] })).toEqual({})
	end)

	T.it("Zenith's drawback: only an enemy's stun, push or interrupt silences; a release lasts one tick", function()
		for _, event in { "disabled", "knockback", "interrupt" } do
			T.expect(Sun.breakSilences(event)).toBe(true)
		end
		for _, event in { "move", "target", "range", "noMana", "cast", "death" } do
			T.expect(Sun.breakSilences(event)).toBe(false)
		end
		T.expect(Sun.breakSilences(nil)).toBe(false) -- a release or the full time
		T.expect(Sun.releaseDelay(0.1, 0.5)).toBeNear(0.4, 1e-9)
		T.expect(Sun.releaseDelay(2, 0.5)).toBe(0)
	end)
end)
