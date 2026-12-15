--!strict
local Config = require("../src/shared/Config")
local PvpRules = require("../src/shared/Logic/PvpRules")
local T = require("./Test")

local ON = { pvpEnabled = true }
local OFF = { pvpEnabled = false }

T.describe("PvpRules.canAttack", function()
	-- zone, attacker, target -> allowed
	local cases: { { any } } = {
		{ "green", ON, ON, false },
		{ "green", OFF, OFF, false },
		{ "yellow", ON, ON, true },
		{ "yellow", ON, OFF, false },
		{ "yellow", OFF, ON, false },
		{ "yellow", OFF, OFF, false },
		{ "red", ON, ON, true },
		{ "red", OFF, OFF, true },
		{ "red", ON, OFF, true },
	}
	for _, case in cases do
		local zone, a, b, allowed = case[1], case[2], case[3], case[4]
		T.it(`{zone} {a.pvpEnabled}/{b.pvpEnabled} -> {allowed}`, function()
			T.expect((PvpRules.canAttack(a, b, { zone = zone }))).toBe(allowed)
		end)
	end

	T.it("party members are protected everywhere", function()
		for _, zone in { "green", "yellow", "red" } do
			local ok, reason = PvpRules.canAttack(ON, ON, { zone = zone :: any, sameParty = true })
			T.expect({ ok, reason }).toEqual({ false, "pvp.deny.party" })
		end
	end)

	T.it("guild members are protected unless protection is off", function()
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", sameGuild = true }))).toBe(false)
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", sameGuild = true, guildProtection = false }))).toBe(true)
	end)

	T.it("gives reasons", function()
		T.expect(select(2, PvpRules.canAttack(ON, ON, { zone = "green" }))).toBe("pvp.deny.safeZone")
		T.expect(select(2, PvpRules.canAttack(OFF, ON, { zone = "yellow" }))).toBe("pvp.deny.selfDisabled")
		T.expect(select(2, PvpRules.canAttack(ON, OFF, { zone = "yellow" }))).toBe("pvp.deny.targetDisabled")
	end)

	T.it("audit 2026-12-11: nobody attacks out of a green zone (the city stands onto the Ristalle sand)", function()
		local ok, reason = PvpRules.canAttack(ON, ON, { zone = "yellow", attackerZone = "green" })
		T.expect({ ok, reason }).toEqual({ false, "pvp.deny.safeZone" })
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", attackerZone = "green" }))).toBe(false)
		T.expect((PvpRules.canAttack(ON, ON, { zone = "yellow", attackerZone = "yellow" }))).toBe(true)
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", attackerZone = "yellow" }))).toBe(true)
	end)
end)

T.describe("PvpRules: level protection and the novice shield (2026-12-15 pvp_ochrona, audit P1 P2)", function()
	local GAP = Config.PvpProtection.gap
	local NOVICE = Config.PvpProtection.noviceLevel

	T.it("the gap is the monsters' level lock gap", function()
		T.expect(GAP).toBe(Config.LevelLock.gap)
		T.expect(GAP).toBe(10)
		T.expect(Config.PvpProtection.provokeSeconds).toBe(30)
		T.expect(NOVICE).toBe(20)
	end)

	T.it("nobody hits a player gap+ levels below, in any zone, unless provoked", function()
		for _, zone in { "yellow", "red" } do
			local ok, reason = PvpRules.canAttack(ON, ON, { zone = zone :: any, attackerLevel = 50, targetLevel = 40 })
			T.expect({ zone, ok, reason }).toEqual({ zone, false, "pvp.deny.lowLevel" })
			T.expect((PvpRules.canAttack(ON, ON, { zone = zone :: any, attackerLevel = 50, targetLevel = 41 })))
				.toBe(true)
			T.expect((PvpRules.canAttack(ON, ON, {
				zone = zone :: any,
				attackerLevel = 50,
				targetLevel = 40,
				provoked = true,
			}))).toBe(true)
		end
		-- the lower player may always hit the higher one (and so provoke them)
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", attackerLevel = 40, targetLevel = 100 }))).toBe(true)
		-- unknown levels: no level check
		T.expect((PvpRules.canAttack(ON, ON, { zone = "red", attackerLevel = 100 }))).toBe(true)
		-- the toggle still decides in a yellow zone after the level check passes
		T.expect(select(2, PvpRules.canAttack(ON, OFF, { zone = "yellow", attackerLevel = 50, targetLevel = 45 })))
			.toBe("pvp.deny.targetDisabled")
		-- a green zone keeps its own reason
		T.expect(select(2, PvpRules.canAttack(ON, ON, { zone = "green", attackerLevel = 90, targetLevel = 20 })))
			.toBe("pvp.deny.safeZone")
	end)

	T.it("levelProtected", function()
		T.expect(PvpRules.levelProtected(30, 30 - GAP, false)).toBe(true)
		T.expect(PvpRules.levelProtected(30, 30 - GAP + 1, false)).toBe(false)
		T.expect(PvpRules.levelProtected(30, 30 - GAP, true)).toBe(false)
		T.expect(PvpRules.levelProtected(30 - GAP, 30, false)).toBe(false)
		T.expect(PvpRules.levelProtected(nil, 1, false)).toBe(false)
	end)

	T.it("the novice shield: under level 20 unless dropped; neither side fights", function()
		T.expect(PvpRules.novice(1)).toBe(true)
		T.expect(PvpRules.novice(NOVICE - 1)).toBe(true)
		T.expect(PvpRules.novice(NOVICE)).toBe(false)
		T.expect(PvpRules.novice(5, true)).toBe(false)
		for _, zone in { "yellow", "red" } do
			local ok, reason = PvpRules.canAttack(ON, ON, { zone = zone :: any, targetNovice = true })
			T.expect({ ok, reason }).toEqual({ false, "pvp.deny.novice" })
			ok, reason = PvpRules.canAttack(ON, ON, { zone = zone :: any, attackerNovice = true })
			T.expect({ ok, reason }).toEqual({ false, "pvp.deny.selfNovice" })
			-- provocation does not lift a shield
			T.expect((PvpRules.canAttack(ON, ON, { zone = zone :: any, targetNovice = true, provoked = true })))
				.toBe(false)
		end
		-- party / guild reasons stay first
		T.expect(select(2, PvpRules.canAttack(ON, ON, { zone = "red", sameParty = true, targetNovice = true })))
			.toBe("pvp.deny.party")
	end)

	T.it("hostile reads levels, novice attributes and provocation", function()
		local base = { zone = "red", pvpEnabled = false, myPvp = false, myLevel = 60, level = 50 }
		T.expect(PvpRules.hostile(base :: any)).toBe(false)
		local provoked = table.clone(base) :: any
		provoked.provoked = true
		T.expect(PvpRules.hostile(provoked)).toBe(true)
		local close = table.clone(base) :: any
		close.level = 51
		T.expect(PvpRules.hostile(close)).toBe(true)
		local shielded = table.clone(close) :: any
		shielded.novice = true
		T.expect(PvpRules.hostile(shielded)).toBe(false)
		local mineShield = table.clone(close) :: any
		mineShield.myNovice = true
		T.expect(PvpRules.hostile(mineShield)).toBe(false)
		-- a duel and an arena match decide before the protections (voluntary fights)
		local duel = table.clone(base) :: any
		duel.novice, duel.myDuel, duel.duel = true, "d1", "d1"
		T.expect(PvpRules.hostile(duel)).toBe(true)
		local arena = table.clone(base) :: any
		arena.novice, arena.mySide, arena.side = true, 1, 2
		T.expect(PvpRules.hostile(arena)).toBe(true)
	end)

	T.it("the indicator shows the shield over every other state", function()
		T.expect(PvpRules.indicator(false, "red", nil, nil, 0, true)).toBe("novice")
		T.expect(PvpRules.indicator(true, "yellow", true, 100, 50, true)).toBe("novice")
		T.expect(PvpRules.indicator(false, "red", nil, nil, 0, false)).toBe("forced")
	end)
end)

T.describe("Damage: no level advantage player on player (2026-12-15 pvp_ochrona, audit P1)", function()
	local Damage = require("../src/shared/Logic/Damage")
	local Rng = require("../src/shared/Logic/Rng")
	local attacker = { level = 100, physAtk = 1000, magAtk = 0, critChance = 0, critDmg = 150 }
	local defender = { armor = 0, mres = 0, level = 50 }
	local function hit(pvp: boolean): number
		local r = Damage.computeDamage(
			attacker :: any,
			defender :: any,
			{ kind = "phys", pvp = pvp, canDodge = false, canCrit = false },
			Rng.new(7)
		)
		return r.amount
	end

	T.it("a monster-style hit gets the gap bonus, the same hit on a player does not", function()
		local pve, pvp = hit(false), hit(true)
		local gapMul = Damage.levelGap(100, 50)
		T.expect(gapMul > 1).toBe(true)
		-- pvp = pve / gapMul x pvpModifier at the attacker's level (both rolled from the same seed)
		local expected = pve / gapMul * Damage.pvpModifier(100)
		T.expect(math.abs(pvp - expected) <= 1).toBe(true)
	end)
end)

T.describe("Damage: slower PvP at high levels (2026-12-15 pvp_balans, audit P5)", function()
	local Damage = require("../src/shared/Logic/Damage")
	local Combat = require("../src/shared/Data/Combat")
	local P = Combat.pvp

	T.it("the PvP multiplier falls with the attacker's level, flat outside levelFrom..levelTo", function()
		local function near(a: number, b: number): boolean
			return math.abs(a - b) < 1e-9
		end
		T.expect(near(Damage.pvpLevelMul(1), P.levelMulFrom)).toBe(true)
		T.expect(near(Damage.pvpLevelMul(P.levelFrom), P.levelMulFrom)).toBe(true)
		T.expect(near(Damage.pvpLevelMul(P.levelTo), P.levelMulTo)).toBe(true)
		T.expect(near(Damage.pvpLevelMul(P.levelTo + 20), P.levelMulTo)).toBe(true)
		T.expect(near(Damage.pvpModifier(20), 0.75)).toBe(true)
		T.expect(near(Damage.pvpModifier(100), 0.35)).toBe(true)
		local last = math.huge
		for level = 1, 120 do
			local m = Damage.pvpModifier(level)
			T.expect(m <= last + 1e-12).toBe(true)
			last = m
		end
	end)

	T.it("a hit above the knee counts x hitOver past it; small hits and unknown max HP stay", function()
		local hp = 10000
		local knee = P.hitKnee * hp
		T.expect(Damage.pvpKnee(knee * 0.5, hp)).toBe(knee * 0.5)
		T.expect(Damage.pvpKnee(knee, hp)).toBe(knee)
		T.expect(math.abs(Damage.pvpKnee(knee + 1000, hp) - (knee + 1000 * P.hitOver)) < 1e-9).toBe(true)
		T.expect(Damage.pvpKnee(5000, nil)).toBe(5000)
		-- monotonic: a bigger hit never deals less
		T.expect(Damage.pvpKnee(3000, hp) > Damage.pvpKnee(2000, hp)).toBe(true)
	end)

	T.it("computeDamage in PvP uses the level multiplier; fromStats carries max HP", function()
		local Rng = require("../src/shared/Logic/Rng")
		local function hit(level: number, pvp: boolean): number
			local a = { level = level, physAtk = 1000, magAtk = 0, critChance = 0, critDmg = 150 }
			local d = { armor = 0, mres = 0, level = level }
			return Damage.computeDamage(
				a :: any,
				d :: any,
				{ kind = "phys", pvp = pvp, canDodge = false, canCrit = false },
				Rng.new(11)
			).amount
		end
		for _, level in { 20, 60, 100 } do
			local expected = hit(level, false) * Damage.pvpModifier(level)
			T.expect(math.abs(hit(level, true) - expected) <= 1).toBe(true)
		end
		local _, defender = Damage.fromStats(50, { maxHp = 4321 })
		T.expect(defender.maxHp).toBe(4321)
	end)
end)

T.describe("PvpRules.hostile and teammate: the client's view (review 2026-11-10)", function()
	type Case = {
		zone: string?,
		myZone: string?,
		pvp: boolean?,
		mine: boolean?,
		party: boolean?,
		guild: boolean?,
		protection: boolean?,
		myDuel: string?,
		duel: string?,
		mySide: number?,
		side: number?,
	}
	local function seen(c: Case): PvpRules.Seen
		return {
			zone = c.zone,
			myZone = c.myZone,
			pvpEnabled = c.pvp == true,
			myPvp = c.mine == true,
			sameParty = c.party,
			sameGuild = c.guild,
			guildProtection = c.protection,
			myDuel = c.myDuel,
			duel = c.duel,
			mySide = c.mySide,
			side = c.side,
		}
	end
	local function hostile(c: Case): boolean
		return PvpRules.hostile(seen(c))
	end
	local function teammate(c: Case): boolean
		return PvpRules.teammate(seen(c))
	end

	T.it("a party member is never an enemy: red zone, Blood Moon, PvP on", function()
		T.expect(hostile({ zone = "red", party = true })).toBe(false)
		T.expect(hostile({ zone = "red", pvp = true, mine = true, party = true })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, party = true })).toBe(false)
		-- a stranger there is
		T.expect(hostile({ zone = "red" })).toBe(true)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true })).toBe(true)
	end)
	T.it("a guild member only while the guild protects its members", function()
		T.expect(hostile({ zone = "red", guild = true })).toBe(false)
		T.expect(hostile({ zone = "red", guild = true, protection = true })).toBe(false)
		T.expect(hostile({ zone = "red", guild = true, protection = false })).toBe(true)
	end)
	T.it("the zone of the target and both flags, as the server counts them", function()
		-- a yellow zone needs our PvP on too; a green zone never, whatever their flag says
		T.expect(hostile({ zone = "yellow", pvp = true, mine = false })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = false, mine = true })).toBe(false)
		T.expect(hostile({ zone = "green", pvp = true, mine = true })).toBe(false)
		-- a zone not known yet is green, as on the server
		T.expect(hostile({ zone = nil, pvp = true, mine = true })).toBe(false)
	end)
	-- the arena sand is a yellow zone where everyone counts as PvP on (PvpService.InArena): zone "yellow", both flags on
	T.it("our duel is fought whatever party or guild (the server's duel rule comes first)", function()
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, party = true, myDuel = "d3", duel = "d3" }))
			.toBe(true)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, guild = true, myDuel = "d3", duel = "d3" }))
			.toBe(true)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, myDuel = "d3", duel = "d3" })).toBe(true)
	end)
	T.it("nobody else touches a duelist, and a duelist touches nobody else", function()
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, duel = "d3" })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, myDuel = "d3" })).toBe(false)
		T.expect(hostile({ zone = "red", duel = "d3" })).toBe(false)
	end)
	T.it("on an idle sand party and guild still protect, a stranger may be hit (review 2026-11-10)", function()
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, party = true })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, guild = true })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, guild = true, protection = false })).toBe(true)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true })).toBe(true)
		-- someone off the sand, in the green city around it
		T.expect(hostile({ zone = "green", pvp = false, mine = true })).toBe(false)
		-- audit 2026-12-11: and from the green stands nobody on the sand is an enemy (the server denies the shot)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, myZone = "green" })).toBe(false)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, myZone = "yellow" })).toBe(true)
	end)
	T.it("in an arena match only the other side, whatever party, guild or flags", function()
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, party = true, mySide = 1, side = 2 })).toBe(true)
		T.expect(hostile({ zone = "yellow", pvp = true, mine = true, mySide = 1, side = 1 })).toBe(false)
		-- not a fighter of our match (a spectator): nobody we may hit
		T.expect(hostile({ zone = "red", mySide = 1, side = 0 })).toBe(false)
		T.expect(hostile({ zone = "red", mySide = 2 })).toBe(false)
	end)
	T.it("a click on a teammate's body selects them: party, protected guild, our side of a match", function()
		-- in a cave next to the boss: not an enemy, but the healer clicked them on purpose
		T.expect(hostile({ zone = "red", party = true })).toBe(false)
		T.expect(teammate({ zone = "red", party = true })).toBe(true)
		T.expect(teammate({ zone = "red", guild = true })).toBe(true)
		T.expect(teammate({ zone = "red", guild = true, protection = false })).toBe(false)
		-- a stranger is no teammate (S16: the enemy drawn near the click wins)
		T.expect(teammate({ zone = "yellow" })).toBe(false)
		-- an arena match: our side, party or not (teams share no party); not the other side, not a spectator
		T.expect(teammate({ zone = "yellow", pvp = true, mine = true, mySide = 1, side = 1 })).toBe(true)
		T.expect(teammate({ zone = "yellow", pvp = true, mine = true, party = true, mySide = 1, side = 2 })).toBe(false)
		T.expect(teammate({ zone = "red", party = true, mySide = 1, side = 0 })).toBe(false)
	end)
end)

T.describe("PvpRules.canToggle", function()
	T.it("only in yellow zones", function()
		T.expect((PvpRules.canToggle("green", true, 100, nil, 15))).toBe(false)
		T.expect((PvpRules.canToggle("red", true, 100, nil, 15))).toBe(false)
		T.expect((PvpRules.canToggle("yellow", true, 100, nil, 15))).toBe(true)
	end)

	T.it("turning off is blocked shortly after PvP combat", function()
		T.expect((PvpRules.canToggle("yellow", false, 100, 90, 15))).toBe(false)
		T.expect((PvpRules.canToggle("yellow", false, 100, 80, 15))).toBe(true)
		T.expect((PvpRules.canToggle("yellow", true, 100, 99, 15))).toBe(true)
	end)

	T.it("toggle matters only in yellow", function()
		T.expect(PvpRules.toggleMatters("yellow")).toBe(true)
		T.expect(PvpRules.toggleMatters("red")).toBe(false)
	end)

	T.it("the HUD toggle shows only in yellow and red zones or while a switch counts down (UI plan phase 1)", function()
		T.expect(PvpRules.toggleShown("yellow", nil)).toBe(true)
		T.expect(PvpRules.toggleShown("red", nil)).toBe(true)
		T.expect(PvpRules.toggleShown("green", nil)).toBe(false)
		T.expect(PvpRules.toggleShown(nil, nil)).toBe(false)
		-- a countdown started in a yellow zone stays visible after a step into a green one
		T.expect(PvpRules.toggleShown("green", true)).toBe(true)
		T.expect(PvpRules.toggleShown("green", false)).toBe(true)
	end)
end)

T.describe("PvP indicator", function()
	T.it("follows zone, countdown, lock and toggle", function()
		T.expect(PvpRules.indicator(false, "red", nil, nil, 0)).toBe("forced")
		T.expect(PvpRules.indicator(true, "yellow", false, nil, 0)).toBe("switching")
		T.expect(PvpRules.indicator(true, "green", nil, nil, 0)).toBe("locked")
		T.expect(PvpRules.indicator(true, "yellow", nil, 100, 50)).toBe("locked")
		T.expect(PvpRules.indicator(true, "yellow", nil, 100, 150)).toBe("on")
		T.expect(PvpRules.indicator(false, "yellow", nil, nil, 0)).toBe("off")
		T.expect(PvpRules.indicator(false, nil, nil, nil, 0)).toBe("off")
	end)
end)

T.describe("PvpRules.inPvpCombat (S61)", function()
	T.it("10 s after the last player hit", function()
		T.expect(PvpRules.inPvpCombat(100, nil, 10)).toBe(false)
		T.expect(PvpRules.inPvpCombat(105, 100, 10)).toBe(true)
		T.expect(PvpRules.inPvpCombat(110.5, 100, 10)).toBe(false)
	end)
end)

return nil
