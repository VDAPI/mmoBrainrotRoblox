--!strict
-- Q-zasadzki (2026-12-16): the ambushes on escorts. Logic/Ambush (waves, raiders, levels, cover, the fight's steps, the
-- escorted body's health and the fail rule, turns) and the parts of Logic/Companion it drives (the plain route's nodes,
-- the checkpoint, the stop at an ambush, the hold, failing back to the checkpoint), and the quest data that uses it.

local Ambush = require("../src/shared/Logic/Ambush")
local AmbushRules = require("../src/shared/Data/AmbushRules")
local Companion = require("../src/shared/Logic/Companion")
local Config = require("../src/shared/Config")
local Locale = require("../src/shared/Util/Locale")
local Quests = require("../src/shared/Data/Quests")
local Talk = require("../src/shared/Data/Quests/Talk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local C = Config.Companion

-- Mira leads a wagon east along a straight road: start (0, 0), via (50, 0) (100, 0) (150, 0), goal (200, 0); the
-- ambush waits at via 2 (node 3, x = 100).
local AMBUSH: any = {
	id = "test_ambush",
	level = 10,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	objectives = {
		Talk.ambushed(
			Talk.escort("scout_meadows", "meadows", 200, 0, 8, "place.ravineRoad", {
				{ x = 50, z = 0 },
				{ x = 100, z = 0 },
				{ x = 150, z = 0 },
			}),
			{ Talk.ambush(2, 2, "bandit", "bush", "bandit", { x = 100, z = 100 }) },
			true
		),
	},
	reward = { exp = 1, gold = 1 },
	companion = Talk.lead("scout_meadows", "meadows", { 1 }, { join = 1, ambush = 1 }, { x = 0, z = 0 }),
}

local function input(fields: { [string]: any }): Companion.Input
	local out: any = {
		figure = { x = 0, z = 0 },
		player = { x = 0, z = 0 },
		alive = true,
		sameMap = true,
		moved = 1,
		inCombat = false,
		now = 0,
	}
	for key, value in fields do
		out[key] = value
	end
	return out
end

local function leadState(): Companion.State
	local objective = Companion.escortOf(AMBUSH)
	local state = Companion.newState(AMBUSH.companion, { x = 0, z = 0 }, objective)
	local s = Companion.step(state, input({}))
	expect(s.phase).toBe("lead")
	return s
end

describe("Ambush: numbers (Data/AmbushRules)", function()
	it("waves are 4 + 2 per extra player, at most max; half of them (rounded up) go for the body", function()
		expect(Ambush.waveSize(1)).toBe(4)
		expect(Ambush.waveSize(2)).toBe(6)
		expect(Ambush.waveSize(3)).toBe(8)
		expect(Ambush.waveSize(50)).toBe(AmbushRules.wave.max)
		expect(Ambush.waveSize(0)).toBe(4)
		expect(Ambush.raiders(4)).toBe(2)
		expect(Ambush.raiders(5)).toBe(3)
		expect(Ambush.raiders(1)).toBe(1)
	end)

	it("foes stand at the player's level +0..+1, between the quest's less 2 and the quest's (2026-12-31)", function()
		expect(Ambush.levelFor(10, 0)).toBe(10)
		expect(Ambush.levelFor(10, 0.49)).toBe(10)
		expect(Ambush.levelFor(10, 0.5)).toBe(11)
		expect(Ambush.levelFor(10, 1)).toBe(11)
		expect(Ambush.levelFor(10, 0, 8)).toBe(8) -- the story lets it be taken 2 levels early
		expect(Ambush.levelFor(10, 1, 8)).toBe(9)
		expect(Ambush.levelFor(10, 0, 3)).toBe(8)
		expect(Ambush.levelFor(10, 0, 30)).toBe(10)
		expect(AmbushRules.level.below).toBe(Quests.Main.LEVEL_SLACK)
		for i = 0, 20 do
			local level = Ambush.levelFor(64, i / 20)
			expect(level).toBeBetween(64, 65)
		end
	end)

	it("a solo player can win: the body outlasts a wave left alone for a long time", function()
		-- every raider of a solo wave striking it non-stop: seconds until the body falls
		local raiders = Ambush.raiders(Ambush.waveSize(1))
		local perSecond = raiders * AmbushRules.body.hit / AmbushRules.body.hitEvery
		expect(AmbushRules.body.hp / perSecond >= 45).toBe(true)
	end)
end)

describe("Ambush: cover and where foes come from", function()
	it("cover pieces stand on both sides of the road, within side.min..max studs of it", function()
		local centre, dir = { x = 100, z = 0 }, { x = 1, z = 0 }
		local covers = Ambush.covers(centre, dir)
		expect(#covers).toBe(AmbushRules.cover * 2)
		local left, right = 0, 0
		for _, c in covers do
			local across = math.abs(c.z)
			expect(across >= AmbushRules.side.min - 1e-6 and across <= AmbushRules.side.max + 1e-6).toBe(true)
			expect(math.abs(c.x - 100) <= AmbushRules.side.spread + 1e-6).toBe(true)
			if c.z > 0 then
				left += 1
			else
				right += 1
			end
		end
		expect(left).toBe(AmbushRules.cover)
		expect(right).toBe(AmbushRules.cover)
		-- the same bushes every time (every player sees them)
		local again = Ambush.covers(centre, dir)
		expect(again[3].x).toBe(covers[3].x)
		expect(again[3].z).toBe(covers[3].z)
	end)

	it("foes jump out from behind the cover (farther from the road), sides taking turns", function()
		local centre = { x = 0, z = 0 }
		local covers = Ambush.covers(centre, { x = 0, z = 1 })
		local a = Ambush.spawnAt(covers, centre, 1)
		local b = Ambush.spawnAt(covers, centre, 2)
		expect(math.abs(a.x) > math.abs(covers[1].x)).toBe(true)
		expect(a.x * b.x < 0).toBe(true) -- opposite sides
		local wrap = Ambush.spawnAt(covers, centre, #covers + 1)
		expect(wrap.x).toBeNear(a.x, 1e-6)
	end)

	it("the road's direction at a node is the mean of its legs", function()
		local nodes = { { x = 0, z = 0 }, { x = 10, z = 0 }, { x = 10, z = 10 } }
		local d = Ambush.direction(nodes, 2)
		expect(d.x).toBeNear(math.sqrt(0.5), 1e-6)
		expect(d.z).toBeNear(math.sqrt(0.5), 1e-6)
		local first = Ambush.direction(nodes, 1)
		expect(first.x).toBeNear(1, 1e-6)
	end)
end)

describe("Ambush: the fight's steps", function()
	it("wave 1 at once, a cleared wave waits `gap`, the last one wins", function()
		local f = Ambush.newFight(2)
		local f1, e1 = Ambush.stepFight(f, 0, 0)
		expect(e1).toBe("wave")
		expect(f1.wave).toBe(1)
		expect(Ambush.waveShown(f1)).toBe(1)
		local f2, e2 = Ambush.stepFight(f1, 5, 3)
		expect(e2).toBeNil()
		local f3, e3 = Ambush.stepFight(f2, 20, 0)
		expect(e3).toBe("cleared")
		expect(f3.phase).toBe("gap")
		expect(Ambush.waveShown(f3)).toBe(2)
		local f4, e4 = Ambush.stepFight(f3, 20 + AmbushRules.gap - 0.1, 0)
		expect(e4).toBeNil()
		local f5, e5 = Ambush.stepFight(f4, 20 + AmbushRules.gap, 0)
		expect(e5).toBe("wave")
		expect(f5.wave).toBe(2)
		local f6, e6 = Ambush.stepFight(f5, 40, 0)
		expect(e6).toBe("won")
		expect(f6.phase).toBe("won")
		local _, e7 = Ambush.stepFight(f6, 50, 0)
		expect(e7).toBeNil()
	end)

	it("a wave still up after waveSeconds gives up (never a stuck escort)", function()
		local f = Ambush.stepFight(Ambush.newFight(1), 0, 0)
		local _, early = Ambush.stepFight(f, AmbushRules.waveSeconds - 1, 2)
		expect(early).toBeNil()
		local won, late, stale = Ambush.stepFight(f, AmbushRules.waveSeconds, 2)
		expect(late).toBe("won")
		expect(stale).toBe(true)
		expect(won.phase).toBe("won")
	end)
end)

describe("Ambush: the escorted body", function()
	it("raider blows take `hit` each; at 0 the fight is lost", function()
		local g = Ambush.newGuard()
		expect(Ambush.percent(g)).toBe(100)
		local g1, lost1 = Ambush.stepGuard(g, { dt = 1, blows = 2, far = false })
		expect(g1.hp).toBeNear(AmbushRules.body.hp - 2 * AmbushRules.body.hit, 1e-9)
		expect(lost1).toBe(false)
		local _, lost2 = Ambush.stepGuard(g1, { dt = 1, blows = 1000, far = false })
		expect(lost2).toBe(true)
	end)

	it("its player away more than fail.far for fail.farSeconds loses it; coming back resets the count", function()
		local g = Ambush.newGuard()
		local lost = false
		for _ = 1, AmbushRules.fail.farSeconds - 1 do
			g, lost = Ambush.stepGuard(g, { dt = 1, blows = 0, far = true })
		end
		expect(lost).toBe(false)
		local back = Ambush.stepGuard(g, { dt = 1, blows = 0, far = false })
		expect(back.farFor).toBe(0)
		local _, gone = Ambush.stepGuard(g, { dt = 1, blows = 0, far = true })
		expect(gone).toBe(true)
	end)
end)

describe("Companion: the escort's checkpoints and ambush stop (Q-zasadzki)", function()
	it("keeps the plain route's nodes and passes them as it walks", function()
		local s = leadState()
		expect(#(s.nodes :: any)).toBe(5)
		expect(s.node).toBe(1)
		local node, at = Companion.passNodes(s.nodes :: any, { x = 50 - C.nodeReach + 1, z = 0 }, 1, nil)
		expect(node).toBe(2)
		expect(at).toBe(false)
		-- never past the ambush node; standing at it says so
		local n2, at2 = Companion.passNodes(s.nodes :: any, { x = 120, z = 0 }, 1, 3)
		expect(n2).toBe(2)
		expect(at2).toBe(true)
		-- the goal is never a node passed
		local n3 = Companion.passNodes(s.nodes :: any, { x = 199, z = 0 }, 1, nil)
		expect(n3).toBe(4)
	end)

	it("stops at the next ambush (action ambush), the checkpoint before it", function()
		local s = leadState()
		local objective = Companion.escortOf(AMBUSH)
		local ambushNode = Ambush.nextNode(objective, 0)
		expect(ambushNode).toBe(3)
		local s1, a1 = Companion.step(
			s,
			input({ figure = { x = 52, z = 0 }, player = { x = 45, z = 0 }, now = 1, ambushNode = ambushNode })
		)
		expect(a1.kind).toBe("walk")
		expect(s1.node).toBe(2)
		expect((s1.checkpoint :: any).x).toBe(50)
		local s2, a2 = Companion.step(
			s1,
			input({ figure = { x = 99, z = 0 }, player = { x = 92, z = 0 }, now = 2, ambushNode = ambushNode })
		)
		expect(a2.kind).toBe("ambush")
		expect(s2.node).toBe(2)
		-- held: it stands, never fails or walks on, even with the player far
		local s3, a3 = Companion.step(
			s2,
			input({
				figure = { x = 99, z = 0 },
				player = { x = 400, z = 0 },
				now = 30,
				hold = true,
				ambushNode = ambushNode,
			})
		)
		expect(a3.kind).toBe("stand")
		expect(s3.phase).toBe("lead")
		expect(s3.farFor).toBe(0)
		-- won: the next ambush node is none, it walks past
		local s4, a4 = Companion.step(
			s3,
			input({
				figure = { x = 101, z = 0 },
				player = { x = 95, z = 0 },
				now = 31,
				ambushNode = Ambush.nextNode(objective, 1),
			})
		)
		expect(a4.kind).toBe("walk")
		expect(s4.node).toBe(3)
	end)

	it("a lost fight sends it back to the last checkpoint, not its start", function()
		local s = leadState()
		local s1 = Companion.step(
			s,
			input({ figure = { x = 52, z = 0 }, player = { x = 45, z = 0 }, now = 1, ambushNode = 3 })
		)
		local back, action = Companion.fail(s1)
		expect(action.kind).toBe("reset")
		expect(back.phase).toBe("back")
		expect(back.from.x).toBe(50)
		-- it comes back there when the player does
		local far = Companion.step(back, input({ figure = nil, player = { x = 0, z = 0 }, now = 2 }))
		expect(far.phase).toBe("back")
		local _, spawn = Companion.step(back, input({ figure = nil, player = { x = 55, z = 0 }, now = 3 }))
		expect(spawn.kind).toBe("spawn")
		expect((spawn.to :: any).x).toBe(50)
	end)

	it("an escort without ambushes still goes back to its start", function()
		local plain: any = table.clone(AMBUSH)
		plain.objectives =
			{ Talk.escort("scout_meadows", "meadows", 200, 0, 8, "place.ravineRoad", { { x = 50, z = 0 } }) }
		local state = Companion.newState(plain.companion, { x = 0, z = 0 }, (Companion.escortOf(plain)))
		local s = Companion.step(state, input({}))
		local s1 = Companion.step(s, input({ figure = { x = 52, z = 0 }, player = { x = 45, z = 0 }, now = 1 }))
		expect(s1.node).toBe(2)
		local back = Companion.fail(s1)
		expect(back.from.x).toBe(0)
	end)

	it("slows down in turns, full speed on a straight", function()
		local straight = { { x = 0, y = 0, z = 0 }, { x = 50, y = 0, z = 0 }, { x = 100, y = 0, z = 0 } }
		expect(Ambush.turnFactor(straight, 20, C)).toBeNear(1, 1e-6)
		local corner = { { x = 0, y = 0, z = 0 }, { x = 50, y = 0, z = 0 }, { x = 50, y = 0, z = 50 } }
		local slow = Ambush.turnFactor(corner, 45, C)
		expect(slow).toBeNear(C.turnMin, 1e-6)
		local before = Ambush.turnFactor(corner, 20, C)
		expect(before).toBeNear(1, 1e-6)
	end)

	it("a wagon escort never jumps in front of a player who runs ahead", function()
		local s = leadState()
		local _, jump = Companion.step(
			s,
			input({ figure = { x = 10, z = 0 }, player = { x = 10 + C.leadLeap + 10, z = 0 }, now = 1 })
		)
		expect(jump.kind).toBe("teleport")
		local _, smooth = Companion.step(
			s,
			input({ figure = { x = 10, z = 0 }, player = { x = 10 + C.leadLeap + 10, z = 0 }, now = 1, smooth = true })
		)
		expect(smooth.kind).toBe("walk")
	end)
end)

describe("Ambush: quest data", function()
	it("the test escort validates; broken ones do not", function()
		expect(Ambush.validate(Companion.escortOf(AMBUSH))).toBe("")
		local bad: any = table.clone(Companion.escortOf(AMBUSH) :: any)
		bad.ambush = { Talk.ambush(9, 2, "bandit") }
		expect(Ambush.validate(bad) ~= "").toBe(true)
		bad.ambush = { Talk.ambush(1, 4, "bandit") }
		expect(Ambush.validate(bad) ~= "").toBe(true)
		bad.ambush = { Talk.ambush(1, 2, "nope") }
		expect(Ambush.validate(bad) ~= "").toBe(true)
		bad.ambush = { Talk.ambush(2, 2, "bandit"), Talk.ambush(1, 2, "bandit") }
		expect(Ambush.validate(bad) ~= "").toBe(true)
	end)

	it("banditRoad and side_ash_king are escorts with an ambush; every ambush's texts exist", function()
		local found = 0
		local all: { any } = {}
		for _, quest in Quests.Main.list do
			table.insert(all, quest)
		end
		for _, quest in Quests.npcList do
			table.insert(all, quest)
		end
		for _, quest in all do
			for _, objective in quest.objectives do
				if objective.ambush then
					found += 1
					expect(Ambush.validate(objective)).toBe("")
					for _, def in Ambush.list(objective) do
						local cries = def.cry and (Ambush.CRIES :: any)[def.cry] or 0
						for n = 1, cries do
							expect(
								Locale.has(`ambush.cry.{def.cry}{n}`, "pl")
									and Locale.has(`ambush.cry.{def.cry}{n}`, "en")
							).toBe(true)
						end
						if def.scout then
							local key = `ambush.scout.{def.cry or "bandit"}`
							expect(Locale.has(key, "pl") and Locale.has(key, "en")).toBe(true)
						end
					end
				end
			end
		end
		expect(found >= 2).toBe(true)
		local bandit = Quests.Main.get("banditRoad")
		expect(bandit and bandit.objectives[1].type).toBe("escort")
		expect(bandit and bandit.objectives[1].wagon).toBe(true)
		local king = Quests.npcQuest("side_ash_king")
		expect(king and king.objectives[1].ambush ~= nil).toBe(true)
		expect(#Companion.validate()).toBe(0)
	end)

	it("the generic lines and tracker labels exist in both languages", function()
		for _, key in
			{
				"companion.line.ambush",
				"companion.line.cleared",
				"companion.line.wave",
				"companion.line.wagonLow",
				"companion.line.last",
				"quest.obj.ambushWagonLeft",
				"quest.obj.ambushNpcLeft",
				"companion.line.retreat",
				"quest.obj.ambushWagon",
				"quest.obj.ambushNpc",
				"quest.ambush.start",
				"quest.ambush.startWagon",
				"quest.ambush.won",
				"quest.ambush.lost",
			}
		do
			expect(Locale.has(key, "pl") and Locale.has(key, "en")).toBe(true)
		end
	end)
end)
