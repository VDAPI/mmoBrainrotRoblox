--!strict
-- S101b (DESIGN-15 §3.5): quest companions (Logic/Companion): which companion the quests want, the step machine of
-- `follow` and `lead` on flat points, the route, the data and the `escort` objective.

local Companion = require("../src/shared/Logic/Companion")
local Config = require("../src/shared/Config")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local Quests = require("../src/shared/Data/Quests")
local Rng = require("../src/shared/Logic/Rng")
local SideQuests = require("../src/shared/Logic/SideQuests")
local Talk = require("../src/shared/Data/Quests/Talk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local C = Config.Companion

local function quests(fields: { [string]: any }?): any
	local out: any = {
		main = nil,
		mainDone = 0,
		daily = { day = 0, list = {}, rerolls = 0 },
		side = { active = {}, done = {} },
		said = {},
	}
	for key, value in fields or {} do
		out[key] = value
	end
	return out
end

-- A story quest led by Mira along a road to (100, 0) through (50, 0), after a talk objective outside `during`.
local LEAD: any = {
	id = "test_lead",
	level = 5,
	giver = "scout_meadows",
	turnIn = "scout_meadows",
	objectives = {
		{ type = "talk", n = 1, npc = "scout_meadows" },
		Talk.escort("scout_meadows", "meadows", 100, 0, 8, "area.meadows_toadmire", { { x = 50, z = 0 } }),
	},
	reward = { exp = 1, gold = 1 },
	companion = Talk.lead("scout_meadows", "meadows", { 2 }, { join = 1, wait = 1, arrive = 1 }, { x = 0, z = 0 }),
}

-- A side quest followed by Borys through three objectives; the first one outside `during`.
local FOLLOW: any = {
	id = "test_follow",
	level = 5,
	giver = "hunter_borys",
	turnIn = "hunter_borys",
	arc = "ravine",
	pages = 1,
	objectives = {
		{ type = "kill", n = 1, monster = "rabbit" },
		{ type = "kill", n = 2, monster = "wolf" },
		{ type = "kill", n = 2, monster = "boar" },
	},
	reward = { exp = 1, gold = 1 },
	companion = Talk.follow("hunter_borys", "meadows", { 2, 3 }),
}

local SOURCE: Companion.Source = {
	main = function(id: string): any
		return if id == LEAD.id then LEAD else nil
	end,
	side = { FOLLOW },
}

describe("Companion.want (S101b T6)", function()
	it("the story before side quests, at most one", function()
		local both = quests({
			main = { id = "test_lead", progress = { 1, 0 } },
			side = { active = { test_follow = { progress = { 1, 0, 0 }, used = {} } }, done = {} },
		})
		local want = assert(Companion.want(both, 5, SOURCE))
		expect(want.quest).toBe("test_lead")
		expect(want.kind).toBe("main")
		expect(want.objective).toBe(2)
		-- the story's objective before `during` still open: the side quest's companion
		local early = quests({
			main = { id = "test_lead", progress = { 0, 0 } },
			side = { active = { test_follow = { progress = { 1, 0, 0 }, used = {} } }, done = {} },
		})
		local other = assert(Companion.want(early, 5, SOURCE))
		expect(other.quest).toBe("test_follow")
		expect(other.def.npc).toBe("hunter_borys")
	end)

	it("where the player stands: one that can walk with them there goes first (owner 2026-12-08)", function()
		local both = quests({
			main = { id = "test_lead", progress = { 1, 0 } },
			side = { active = { test_follow = { progress = { 1, 0, 0 }, used = {} } }, done = {} },
		})
		local function want(x: number, z: number, current: string?, map: string?): string?
			local w = Companion.want(both, 5, SOURCE, { map = map or "meadows", x = x, z = z, current = current })
			return if w then w.quest else nil
		end
		-- far from the story leader's start and route: Borys walks with them meanwhile
		expect(want(500, 500)).toBe("test_follow")
		-- at the leader's start or on its route: the story
		expect(want(10, 0)).toBe("test_lead")
		expect(want(60, 20)).toBe("test_lead")
		-- Borys walking with them stays near the route, gives way right at the leader's start
		expect(want(60, 20, "test_follow")).toBe("test_follow")
		expect(want(5, 0, "test_follow")).toBe("test_lead")
		-- the leader walking with them stays while they are on its route
		expect(want(60, 20, "test_lead")).toBe("test_lead")
		-- on another map nobody can: the story first (it waits for them)
		expect(want(0, 0, nil, "duskwood")).toBe("test_lead")
		-- a leader whose start is far: it appears only once they come (spawnNow)
		local state = Companion.newState(LEAD.companion, { x = 0, z = 0 }, (Companion.escortOf(LEAD)))
		expect(Companion.spawnNow(state, { x = 500, z = 500 })).toBe(false)
		expect(Companion.spawnNow(state, { x = 30, z = 30 })).toBe(true)
		expect(Companion.spawnNow(state, { x = 70, z = 10 })).toBe(true)
	end)

	it("only while an open objective of `during` comes first (focus may skip within `during`)", function()
		local function want(progress: { number }): string?
			local w = Companion.want(
				quests({ side = { active = { test_follow = { progress = progress, used = {} } }, done = {} } }),
				5,
				SOURCE
			)
			return if w then `{w.quest}#{w.objective}` else nil
		end
		expect(want({ 0, 0, 0 })).toBeNil()
		expect(want({ 1, 0, 0 })).toBe("test_follow#2")
		expect(want({ 1, 2, 0 })).toBe("test_follow#3")
		expect(want({ 1, 0, 2 })).toBe("test_follow#2")
		expect(want({ 1, 2, 2 })).toBeNil()
		expect(Companion.want(nil, 5, SOURCE)).toBeNil()
	end)

	it("Borys walks with the player through side_den until both objectives are done", function()
		local function want(progress: { number }): string?
			local w = Companion.want(
				quests({ side = { active = { side_den = { progress = progress, used = {} } }, done = {} } }),
				19
			)
			return if w then w.def.npc else nil
		end
		expect(want({ 0, 0 })).toBe("hunter_borys")
		expect(want({ 1, 3 })).toBe("hunter_borys")
		expect(want({ 0, 6 })).toBe("hunter_borys")
		expect(want({ 1, 6 })).toBeNil()
		expect(Companion.want(quests(), 19)).toBeNil()
	end)
end)

-- One step with defaults.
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
	if out.figure == false then
		out.figure = nil -- `figure = false` in a test: no figure
	end
	return out
end

local function followState(): Companion.State
	local state = Companion.newState(FOLLOW.companion, { x = 0, z = 0 }, nil)
	local s = Companion.step(state, input({}))
	expect(s.phase).toBe("follow")
	return s
end

local function leadState(): Companion.State
	local objective = Companion.escortOf(LEAD)
	local state = Companion.newState(LEAD.companion, { x = 0, z = 0 }, objective)
	local s = Companion.step(state, input({}))
	expect(s.phase).toBe("lead")
	return s
end

describe("Companion.step: follow (S101b T7)", function()
	it("stands near the player, walks once they are farther than walkFrom", function()
		local s = followState()
		local s1, a1 = Companion.step(s, input({ player = { x = C.walkFrom - 1, z = 0 }, now = 1 }))
		expect(a1.kind).toBe("stand")
		local s2, a2 = Companion.step(s1, input({ player = { x = C.walkFrom + 2, z = 0 }, now = 2 }))
		expect(a2.kind).toBe("walk")
		local to = assert(a2.to, "expected a value")
		expect(to.x).toBeNear(C.walkFrom + 2 - C.followDist, 1e-6)
		-- arrived at followDist: stands again
		local _, a3 = Companion.step(
			s2,
			input({
				figure = { x = C.walkFrom + 2 - C.followDist, z = 0 },
				player = { x = C.walkFrom + 2, z = 0 },
				now = 3,
			})
		)
		expect(a3.kind).toBe("stand")
	end)

	it("teleports past catchUp and after stuckSeconds without moving", function()
		local s = followState()
		local _, far = Companion.step(s, input({ player = { x = C.catchUp + 10, z = 0 }, now = 1 }))
		expect(far.kind).toBe("teleport")
		expect((assert(far.to, "expected a value")).x).toBeNear(C.catchUp + 10 - C.followDist, 1e-6)
		local state = s
		local action: Companion.Action = { kind = "stand" }
		local t = 1
		local teleported = false
		for _ = 1, 20 do
			state, action = Companion.step(state, input({ player = { x = 20, z = 0 }, moved = 0, now = t }))
			t += 0.5
			if action.kind == "teleport" then
				teleported = true
				break
			end
		end
		expect(teleported).toBe(true)
	end)

	it("stands while the player fights; hurries (wait) past waitDist", function()
		local s = followState()
		local _, fight = Companion.step(s, input({ player = { x = 20, z = 0 }, inCombat = true, now = 1 }))
		expect(fight.kind).toBe("stand")
		local lag, walk = Companion.step(s, input({ player = { x = C.waitDist + 5, z = 0 }, now = 1 }))
		expect(lag.phase).toBe("wait")
		expect(walk.kind).toBe("walk")
		local back = Companion.step(lag, input({ player = { x = 2, z = 0 }, now = 2 }))
		expect(back.phase).toBe("follow")
	end)

	it("after the player's death it appears next to them", function()
		local s = followState()
		local dead, a1 = Companion.step(s, input({ alive = false, player = { x = 30, z = 0 }, now = 1 }))
		expect(a1.kind).toBe("stand")
		local _, a2 = Companion.step(dead, input({ player = { x = 40, z = 0 }, now = 5 }))
		expect(a2.kind).toBe("teleport")
	end)

	it("a map change sends it away; back on the map it joins next to the player", function()
		local s = followState()
		local gone, a1 = Companion.step(s, input({ sameMap = false, now = 1 }))
		expect(gone.phase).toBe("back")
		expect(a1.kind).toBe("despawn")
		local still, a2 = Companion.step(gone, input({ sameMap = false, figure = false, now = 2 }))
		expect(still.phase).toBe("back")
		expect(a2.kind).toBe("stand")
		local joined, a3 = Companion.step(gone, input({ figure = false, player = { x = 500, z = 0 }, now = 3 }))
		expect(joined.phase).toBe("join")
		expect(a3.kind).toBe("spawn")
		expect((assert(a3.to, "expected a value")).x).toBeNear(500 - C.followDist, 1e-6)
		-- near its start it appears there
		local _, a4 = Companion.step(gone, input({ figure = false, player = { x = 10, z = 0 }, now = 3 }))
		expect((assert(a4.to, "expected a value")).x).toBe(0)
	end)

	it("once its objectives are done it walks back to its start and goes", function()
		local s = followState()
		local done, a1 = Companion.step(s, input({ finished = true, figure = { x = 40, z = 0 }, now = 1 }))
		expect(done.phase).toBe("arrived")
		expect(a1.kind).toBe("stand")
		local _, a2 = Companion.step(done, input({ figure = { x = 40, z = 0 }, now = 2 }))
		expect(a2.kind).toBe("walk")
		local _, a3 = Companion.step(done, input({ figure = { x = 40, z = 0 }, now = 1 + C.arriveLinger }))
		expect(a3.kind).toBe("despawn")
	end)
end)

describe("Companion with meet (owner 2026-12-27: Mira goes only where the real one stands)", function()
	local MEET = { x = 200, z = 0 }

	it("portal: Mira joins in the city and may walk on over the Meadows to her own place", function()
		local def = assert((assert(Quests.Main.get("portal")) :: any).companion, "companion")
		expect(Companion.walksOn(def, "city")).toBe(true)
		expect(Companion.walksOn(def, "meadows")).toBe(true)
		expect(Companion.walksOn(def, "duskwood")).toBe(false)
		expect(Companion.meetOf(def, "city")).toBeNil()
		expect(Companion.meetOf(def, "meadows") ~= nil).toBe(true)
		-- any other companion keeps to its one map
		expect(Companion.walksOn(FOLLOW.companion, "city")).toBe(false)
		expect(Companion.meetOf(FOLLOW.companion, "meadows")).toBeNil()
	end)

	it("follows while the place is far, then walks up to it and goes there", function()
		local s = followState()
		local a: any
		s, a =
			Companion.step(s, input({ player = { x = 50, z = 0 }, figure = { x = 30, z = 0 }, now = 1, meet = MEET }))
		expect(a.kind).toBe("walk")
		expect(s.phase ~= "meet").toBe(true)
		local near = { x = MEET.x - C.meetDist + 1, z = 0 }
		s, a = Companion.step(s, input({ player = near, figure = { x = near.x - 8, z = 0 }, now = 2, meet = MEET }))
		expect(s.phase).toBe("meet")
		expect(a.kind).toBe("walk")
		expect(a.to.x > near.x).toBe(true)
		-- the player turning away does not call it back
		s, a = Companion.step(
			s,
			input({ player = { x = 100, z = 0 }, figure = { x = MEET.x - C.meetReach, z = 0 }, now = 3, meet = MEET })
		)
		expect(a.kind).toBe("despawn")
		expect(s.phase).toBe("arrived")
	end)

	it("never keeps the player waiting: blocked on the way it goes after meetSeconds", function()
		local s = followState()
		local a: any
		local far = { x = MEET.x - 40, z = 0 }
		s, a = Companion.step(s, input({ player = MEET, figure = far, now = 1, meet = MEET }))
		expect(a.kind).toBe("walk")
		s, a = Companion.step(s, input({ player = MEET, figure = far, now = 1 + C.meetSeconds, meet = MEET }))
		expect(a.kind).toBe("despawn")
	end)
end)

describe("Companion.step: lead (S101b T7)", function()
	it("the route is the start, the waypoints and the goal", function()
		local objective = Companion.escortOf(LEAD)
		local route = Companion.route(LEAD.companion, objective, { x = 0, z = 0 })
		expect(#route).toBe(3)
		expect(route[2].x).toBe(50)
		expect(route[3].x).toBe(100)
		expect(#Companion.route(FOLLOW.companion, nil, { x = 0, z = 0 })).toBe(0)
	end)

	it("walks the route, waits for the player and walks on when they come close", function()
		local s = leadState()
		local s1, a1 = Companion.step(s, input({ player = { x = 2, z = 0 }, now = 1 }))
		expect(a1.kind).toBe("walk")
		expect((assert(a1.to, "expected a value")).x).toBeNear(C.lookAhead, 1e-6)
		local waiting, a2 =
			Companion.step(s1, input({ figure = { x = 40, z = 0 }, player = { x = 0, z = 0 }, now = 2 }))
		expect(waiting.phase).toBe("wait")
		expect(a2.kind).toBe("stand")
		-- waiting, it turns to the player
		local face = assert(a2.face, "expected a value")
		expect(face.x).toBe(0)
		local still = Companion.step(
			waiting,
			input({ figure = { x = 40, z = 0 }, player = { x = 40 - C.leadResume - 2, z = 0 }, now = 3 })
		)
		expect(still.phase).toBe("wait")
		local going, a3 = Companion.step(
			waiting,
			input({ figure = { x = 40, z = 0 }, player = { x = 40 - C.leadResume + 2, z = 0 }, now = 4 })
		)
		expect(going.phase).toBe("lead")
		expect(a3.kind).toBe("walk")
	end)

	it("arrives only with the player near, then goes after arriveLinger", function()
		local s = leadState()
		local alone = Companion.step(s, input({ figure = { x = 96, z = 0 }, player = { x = 60, z = 0 }, now = 1 }))
		expect(alone.phase).toBe("wait")
		local there, a1 = Companion.step(s, input({ figure = { x = 96, z = 0 }, player = { x = 90, z = 0 }, now = 1 }))
		expect(there.phase).toBe("arrived")
		expect(a1.kind).toBe("arrived")
		local _, a2 = Companion.step(there, input({ figure = { x = 96, z = 0 }, player = { x = 90, z = 0 }, now = 2 }))
		expect(a2.kind).toBe("stand")
		local _, a3 = Companion.step(there, input({ now = 1 + C.arriveLinger }))
		expect(a3.kind).toBe("despawn")
	end)

	it("the player's death or getting lost sends it back; the route starts again at its start", function()
		local s = leadState()
		local back, a1 = Companion.step(s, input({ alive = false, now = 1 }))
		expect(back.phase).toBe("back")
		expect(a1.kind).toBe("reset")
		local _, wait = Companion.step(back, input({ figure = false, player = { x = 60, z = 0 }, now = 2 }))
		expect(wait.kind).toBe("stand")
		local again, spawn =
			Companion.step(back, input({ figure = false, player = { x = C.rejoin - 1, z = 0 }, now = 3 }))
		expect(again.phase).toBe("join")
		expect(spawn.kind).toBe("spawn")
		expect((assert(spawn.to, "expected a value")).x).toBe(0)
		-- lost: farther than failDist for failSeconds
		local state = s
		local action: Companion.Action = { kind = "stand" }
		local t = 1
		while t < C.failSeconds + 5 and action.kind ~= "reset" do
			state, action = Companion.step(state, input({ player = { x = C.failDist + 50, z = 0 }, now = t }))
			t += 1
		end
		expect(action.kind).toBe("reset")
		expect(state.phase).toBe("back")
		expect(t - 1 >= C.failSeconds).toBe(true)
	end)

	it("stays ahead: waits once the player is leadWait studs behind", function()
		expect(C.leadWait <= 30 and C.leadResume < C.leadWait).toBe(true)
		local s = leadState()
		local waiting = Companion.step(
			s,
			input({ figure = { x = 30, z = 0 }, player = { x = 30 - C.leadWait - 1, z = 0 }, now = 1 })
		)
		expect(waiting.phase).toBe("wait")
	end)

	it("stuck: first a fresh path, then a short hop along the route", function()
		local state = leadState()
		local action: Companion.Action = { kind = "stand" }
		local t = 1
		state, action =
			Companion.step(state, input({ figure = { x = 20, z = 0 }, player = { x = 10, z = 0 }, now = t }))
		local kinds: { string } = {}
		while t < 3 * C.stuckSeconds + 4 and action.kind ~= "teleport" do
			t += 1
			state, action = Companion.step(
				state,
				input({ figure = { x = 20, z = 0 }, player = { x = 10, z = 0 }, moved = 0, now = t })
			)
			if action.repath then
				table.insert(kinds, "repath")
			end
		end
		expect(#kinds > 0).toBe(true)
		expect(action.kind).toBe("teleport")
		local to = assert(action.to, "expected a value")
		expect(to.x).toBeNear(20 + C.stuckHop, 1e-6)
		-- walking again clears it
		local moving, walk = Companion.step(
			state,
			input({ figure = { x = 26, z = 0 }, player = { x = 18, z = 0 }, moved = 3, now = t + 1 })
		)
		expect(moving.stuck).toBe(0)
		expect(walk.repath).toBe(false)
	end)

	it("with objectives of `during` left it stays after the arrival as a follower", function()
		local s = leadState()
		local there = Companion.step(s, input({ figure = { x = 96, z = 0 }, player = { x = 90, z = 0 }, now = 1 }))
		expect(there.phase).toBe("arrived")
		local _, a1 = Companion.step(
			there,
			input({ figure = { x = 96, z = 0 }, player = { x = 90, z = 0 }, more = true, now = 2 })
		)
		expect(a1.kind).toBe("stand")
		local after, a2 = Companion.step(
			there,
			input({ figure = { x = 96, z = 0 }, player = { x = 90, z = 0 }, more = true, now = 1 + C.arriveLinger })
		)
		expect(a2.kind).toBe("stand")
		expect(after.mode).toBe("follow")
		expect(after.phase).toBe("follow")
		local _, a3 = Companion.step(after, input({ figure = { x = 96, z = 0 }, player = { x = 60, z = 0 }, now = 9 }))
		expect(a3.kind).toBe("walk")
		-- joining again with the escort done: a follower from the start
		local again = Companion.newState(LEAD.companion, { x = 0, z = 0 }, Companion.escortOf(LEAD), true)
		expect(again.mode).toBe("follow")
		expect(#again.route).toBe(0)
	end)

	it("without a figure the escort counts when the player reaches the goal", function()
		local s = leadState()
		local _, a1 = Companion.step(s, input({ figure = false, player = { x = 50, z = 0 }, now = 1 }))
		expect(a1.kind).toBe("stand")
		local arrived, a2 = Companion.step(s, input({ figure = false, player = { x = 97, z = 0 }, now = 1 }))
		expect(arrived.phase).toBe("arrived")
		expect(a2.kind).toBe("arrived")
	end)

	it("a map change sends it away", function()
		local s = leadState()
		local gone, a1 = Companion.step(s, input({ sameMap = false, now = 1 }))
		expect(gone.phase).toBe("back")
		expect(a1.kind).toBe("despawn")
	end)

	it("a player ahead along the route: no waiting, it hurries, past catchUp it jumps next to them", function()
		local s = leadState()
		-- the player 20 studs ahead on the road: it walks on, running at full speed, never waits
		local s1, a1 = Companion.step(s, input({ figure = { x = 10, z = 0 }, player = { x = 30, z = 0 }, now = 1 }))
		expect(s1.phase).toBe("lead")
		expect(a1.kind).toBe("walk")
		expect(a1.hurry).toBe(true)
		expect(a1.speed).toBe(C.speedLeadMax)
		-- far ahead: back in front of them on the route; never counted as lost
		local s2, a2 = Companion.step(s1, input({ figure = { x = 0, z = 0 }, player = { x = 95, z = 0 }, now = 2 }))
		expect(a2.kind).toBe("teleport")
		expect((assert(a2.to, "expected a value")).x > 85).toBe(true)
		expect(s2.farFor).toBe(0)
		-- the same distance behind it: it waits as before
		local s3 = Companion.step(s, input({ figure = { x = 40, z = 0 }, player = { x = 10, z = 0 }, now = 1 }))
		expect(s3.phase).toBe("wait")
	end)

	it("owner 2026-12-11: it runs in front of the player, leadGap studs ahead, and gets back in front", function()
		-- the speed: the player's own at leadGap, faster closer or behind them, slower farther
		expect(Companion.leadSpeed(C.leadGap)).toBeNear(C.speedMatch, 1e-6)
		expect(Companion.leadSpeed(0) > C.speedMatch).toBe(true)
		expect(Companion.leadSpeed(-10)).toBe(C.speedLeadMax)
		expect(Companion.leadSpeed(C.leadWait - 1) < C.speedMatch).toBe(true)
		expect(C.speedLeadMax > C.speedMatch and C.speedLead < C.speedMatch).toBe(true)
		expect(C.leadGap < C.leadResume and C.leadResume < C.leadWait).toBe(true)
		-- side by side: it walks, faster than the player
		local _, beside =
			Companion.step(leadState(), input({ figure = { x = 20, z = 0 }, player = { x = 20, z = 3 }, now = 1 }))
		expect(beside.kind).toBe("walk")
		expect(assert(beside.speed, "expected a value") > C.speedMatch).toBe(true)
		-- the player past leadLeap ahead: a jump leadGap in front of them on the route
		local _, leap = Companion.step(
			leadState(),
			input({ figure = { x = 10, z = 0 }, player = { x = 10 + C.leadLeap + 4, z = 0 }, now = 1 })
		)
		expect(leap.kind).toBe("teleport")
		expect((assert(leap.to, "expected a value")).x).toBeNear(10 + C.leadLeap + 4 + C.leadGap, 1e-6)
	end)

	it("owner 2026-12-11: a player walking after it at full speed stays behind it the whole way", function()
		local state = leadState()
		local fig, ply = 0, 0
		local t, dt = 1, C.tick
		local minLead, arrived = math.huge, false
		while t < 60 and not arrived do
			local action
			state, action = Companion.step(
				state,
				input({ figure = { x = fig, z = 0 }, player = { x = ply, z = 0 }, moved = 1, now = t })
			)
			if action.kind == "arrived" then
				arrived = true
				break
			end
			if action.kind == "walk" and action.to then
				local v = action.speed or C.speedLead
				fig = math.min(fig + v * dt, action.to.x)
			elseif action.kind == "teleport" and action.to then
				fig = action.to.x
			end
			-- the player walks at 16 towards the leader, never past it
			ply = math.min(ply + C.speedMatch * dt, fig)
			if t > 3 and fig < 95 then
				minLead = math.min(minLead, fig - ply)
			end
			t += dt
		end
		expect(arrived).toBe(true)
		-- after the start it keeps well in front (owner: stops ~15 in front, not 2)
		expect(minLead >= C.leadGap - 3).toBe(true)
	end)

	it("sliding against a wall without getting farther along the route counts as stuck", function()
		local state = leadState()
		local t = 0
		local action: Companion.Action = { kind = "stand" }
		local repaths, teleported = 0, false
		while t < 10 * C.stuckSeconds and not teleported do
			t += 0.25
			-- it moves (sideways, to and fro) but stays at x = 20 along the road
			local z = if math.floor(t * 4) % 2 == 0 then 1 else -1
			state, action = Companion.step(
				state,
				input({ figure = { x = 20, z = z }, player = { x = 14, z = 0 }, moved = 2, now = t })
			)
			if action.repath then
				repaths += 1
			end
			teleported = action.kind == "teleport"
		end
		expect(repaths > 0).toBe(true)
		expect(teleported).toBe(true)
	end)

	it("joining again (relog, back on the map) it picks the walk up next to a player on its route", function()
		local objective = Companion.escortOf(LEAD)
		local fresh = Companion.newState(LEAD.companion, { x = 0, z = 0 }, objective)
		-- relog mid-route: next to the player, a little ahead of them, never farther than followDist
		local player = { x = 60, z = 6 }
		local at = Companion.spawnPoint(fresh, player)
		local gap = math.sqrt((at.x - player.x) ^ 2 + (at.z - player.z) ^ 2)
		expect(gap <= C.followDist + 1e-6).toBe(true)
		expect(at.x > player.x).toBe(true)
		-- at the start, off the route or past resumeRoute: at its start
		expect(Companion.spawnPoint(fresh, { x = 5, z = 0 }).x).toBe(0)
		expect(Companion.spawnPoint(fresh, { x = 60, z = C.resumeRoute + 5 }).x).toBe(0)
		-- back on the map after a map change: it joins next to the player on the route
		local gone = Companion.step(leadState(), input({ sameMap = false, now = 1 }))
		local again, spawn = Companion.step(gone, input({ figure = false, player = player, now = 2 }))
		expect(again.phase).toBe("join")
		expect(spawn.kind).toBe("spawn")
		expect((assert(spawn.to, "expected a value")).x > 50).toBe(true)
		-- after failing (death) the walk starts again at its start
		local failed = Companion.step(leadState(), input({ alive = false, now = 1 }))
		expect(failed.resume).toBe(false)
		expect(Companion.spawnPoint(failed, player).x).toBe(0)
		-- a follower has no route to resume
		expect(Companion.resumeAt(followState(), player)).toBeNil()
	end)
end)

describe("Companion data and the escort objective (S101b T8)", function()
	it("the data is valid", function()
		expect(Companion.validate()).toEqual({})
		expect(Companion.validate({ LEAD, FOLLOW })).toEqual({})
	end)

	it("the validator catches broken companions", function()
		local noEscort: any = table.clone(LEAD)
		noEscort.objectives = { LEAD.objectives[1] }
		noEscort.companion = Talk.lead("scout_meadows", "meadows", { 1 }, nil, { x = 0, z = 0 })
		expect(#Companion.validate({ noEscort }) >= 1).toBe(true)
		local wrongNpc: any = table.clone(LEAD)
		wrongNpc.companion = Talk.lead("hunter_borys", "meadows", { 2 }, nil, { x = 0, z = 0 })
		expect(#Companion.validate({ wrongNpc })).toBe(1)
		local followEscort: any = table.clone(LEAD)
		followEscort.companion = Talk.follow("scout_meadows", "meadows", { 2 }, nil, { x = 0, z = 0 })
		expect(#Companion.validate({ followEscort })).toBe(1)
		local stray: any = table.clone(LEAD)
		stray.companion = nil
		expect(#Companion.validate({ stray })).toBe(1)
		local offMap: any = table.clone(FOLLOW)
		offMap.companion = Talk.follow("captain", "meadows", { 2 })
		expect(#Companion.validate({ offMap })).toBe(1)
		local badDuring: any = table.clone(FOLLOW)
		badDuring.companion = Talk.follow("hunter_borys", "meadows", { 4 }, { join = 9 })
		expect(#Companion.validate({ badDuring })).toBe(2)
	end)

	it("escort counts for the companion's NPC only", function()
		local objective = LEAD.objectives[2]
		expect(QuestLogic.amount(objective, "escort", { npc = "scout_meadows" }, 0)).toBe(1)
		expect(QuestLogic.amount(objective, "escort", { npc = "hunter_borys" }, 0)).toBe(0)
		expect(QuestLogic.amount(objective, "talk", { npc = "scout_meadows" }, 0)).toBe(0)
		local progress = { 1, 0 }
		local changed = QuestLogic.advance(progress, LEAD.objectives, "escort", { npc = "scout_meadows" }, Rng.new(1))
		expect(changed).toEqual({ 2 })
		expect(QuestLogic.isComplete(progress, LEAD.objectives)).toBe(true)
		-- a side quest with an escort objective
		local side: any = table.clone(FOLLOW)
		side.objectives = { LEAD.objectives[2] }
		local entry = SideQuests.newEntry(side)
		expect(SideQuests.advance(entry, side, "escort", { npc = "scout_meadows" }, Rng.new(1))).toEqual({ 1 })
		expect(SideQuests.isComplete(entry, side)).toBe(true)
	end)

	it("side_den keeps its objectives (no escort: progress of running quests and the ledger stay)", function()
		local den = assert(Quests.Side.get("side_den"))
		expect(#den.objectives).toBe(2)
		expect(den.objectives[1].type).toBe("use")
		expect(den.objectives[2].type).toBe("kill")
		local def = assert(den.companion, "expected a value")
		expect(def.mode).toBe("follow")
		expect(Companion.fromOf(def) ~= nil).toBe(true)
	end)

	it("speeds: following at least the player's walk, at most twice", function()
		local Stats = require("../src/shared/Data/Stats")
		local walk = (Stats :: any).Formula.walkSpeed
		expect(C.speedFollow >= walk).toBe(true)
		expect(C.speedFollow <= 2 * walk).toBe(true)
		expect(C.resumeDist < C.waitDist).toBe(true)
		expect(C.followDist < C.walkFrom).toBe(true)
		expect(C.catchUp < C.failDist).toBe(true)
	end)
end)

describe("Companions of story chapter I (S102 T12)", function()
	it(
		"frostSign route: Dobiesław leads from the guardhouse to the temple, every waypoint free, legs <= legMax",
		function()
			local TownPlaces = require("../src/shared/Logic/TownPlaces")
			local quest = assert(Quests.Main.get("frostSign"))
			local def = assert(quest.companion, "companion")
			expect(def.npc).toBe("sergeant")
			expect(def.mode).toBe("lead")
			local escort = quest.objectives[2]
			expect(escort.type).toBe("escort")
			local route = Companion.route(def, escort, assert(Companion.fromOf(def), "from"))
			expect(#route >= 3).toBe(true)
			for i, point in route do
				if i > 1 then
					-- the start is the sergeant's own place in the guardhouse
					expect(`{point.x},{point.z} {TownPlaces.isFree(point.x, point.z)}`).toBe(`{point.x},{point.z} true`)
					local prev = route[i - 1]
					local leg = math.sqrt((point.x - prev.x) ^ 2 + (point.z - prev.z) ^ 2)
					expect(leg <= C.legMax).toBe(true)
				end
			end
			local function want(progress: { number }): any
				return Companion.want(quests({ main = { id = "frostSign", progress = progress } }))
			end
			local w = want({ 1, 0, 0 })
			expect(w and w.def.npc).toBe("sergeant")
			expect(w and w.objective).toBe(2)
			expect(want({ 0, 0, 0 })).toBeNil()
			expect(want({ 1, 1, 0 })).toBeNil()
		end
	)

	it("frostRuins: Mira leads to the ruins, then stays for the crest (owner 2026-12-07)", function()
		local function want(progress: { number }): any
			return Companion.want(quests({ main = { id = "frostRuins", progress = progress } }))
		end
		for _, progress in { { 0, 0, 0 }, { 1, 0, 0 } } do
			local w = want(progress)
			expect(w and w.def.npc).toBe("scout_meadows")
			expect(w and w.def.mode).toBe("lead")
		end
		expect(want({ 1, 1, 0 })).toBeNil()
		local quest = assert(Quests.Main.get("frostRuins"))
		expect(Companion.escortDone(quest, { 0, 0, 0 })).toBe(false)
		expect(Companion.escortDone(quest, { 1, 0, 0 })).toBe(true)
		expect(Companion.moreAfterEscort(quest, { 1, 0, 0 })).toBe(true)
		expect(Companion.moreAfterEscort(quest, { 1, 1, 0 })).toBe(false)
		-- the route: walkable and dry, legs <= legMax
		local MapTerrain = require("../src/shared/Logic/MapTerrain")
		local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
		local def = assert(quest.companion, "companion")
		local route = Companion.route(def, assert(Companion.escortOf(quest)), assert(Companion.fromOf(def)))
		expect(#route >= 3).toBe(true)
		for i, point in route do
			expect(`{i} {MapTerrain.walkable("meadows", point.x, point.z, 4)}`).toBe(`{i} true`)
			expect(MeadowsTerrain.isWater(point.x, point.z)).toBe(false)
		end
		expect(Companion.validate()).toEqual({})
	end)
end)

describe("Companions of story chapter II (S103)", function()
	local MapTerrain = require("../src/shared/Logic/MapTerrain")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local T = assert(RegionTerrain.get("duskwood"))

	it("lostHunters: Radomir's route through Duskwood is walkable, dry and in legs of at most legMax", function()
		local quest = assert(Quests.Main.get("lostHunters"))
		local def = assert(quest.companion, "companion")
		local escort = assert(Companion.escortOf(quest))
		local start = assert(Companion.fromOf(def))
		local route = Companion.route(def, escort, start)
		expect(#route >= 3).toBe(true)
		for i, point in route do
			expect(`{i} {MapTerrain.walkable("duskwood", point.x, point.z, 4)}`).toBe(`{i} true`)
			expect(T.water(point.x, point.z)).toBeNil()
			if i > 1 then
				local before = route[i - 1]
				local leg = math.sqrt((point.x - before.x) ^ 2 + (point.z - before.z) ^ 2)
				expect(leg <= Config.Companion.legMax).toBe(true)
			end
		end
		-- the goal before the lost camp, 12+ studs from its anchor
		local Areas = require("../src/shared/Data/Areas")
		local anchor = assert(Areas.anchorById("lost_camp"))
		local gx, gz = escort.x :: number, escort.z :: number
		expect(math.sqrt((gx - anchor.x) ^ 2 + (gz - anchor.z) ^ 2) >= 12).toBe(true)
		expect(Companion.validate()).toEqual({})
	end)

	it("witchCounsel: Ragna joins at her place by the stilt village and follows during the marsh objectives", function()
		local quest = assert(Quests.Main.get("witchCounsel"))
		local def = assert(quest.companion, "companion")
		local from = assert(Companion.fromOf(def))
		local npc = assert(require("../src/shared/Data/Npcs").get("witch_ragna"))
		expect(from.x).toBe(npc.position.x)
		expect(from.z).toBe(npc.position.z)
		expect(quest.objectives[2].area).toBe("duskwood_witchmarsh") -- Q-fabula: one marsh step (kill-N cut)
		expect(#quest.objectives).toBe(2)
	end)
end)

describe("Companions of story chapter III (S104)", function()
	local MapTerrain = require("../src/shared/Logic/MapTerrain")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local Areas = require("../src/shared/Data/Areas")
	local T = assert(RegionTerrain.get("ashen"))

	it("deadOasis: Brokk's route to his caravan is walkable, dry, away from lava, legs <= legMax", function()
		local quest = assert(Quests.Main.get("deadOasis"))
		local def = assert(quest.companion, "companion")
		local escort = assert(Companion.escortOf(quest))
		local start = assert(Companion.fromOf(def))
		local npc = assert(require("../src/shared/Data/Npcs").get("runesmith_brokk"))
		expect(start.x).toBe(npc.position.x)
		expect(start.z).toBe(npc.position.z)
		local route = Companion.route(def, escort, start)
		expect(#route >= 3).toBe(true)
		for i, point in route do
			expect(`{i} {MapTerrain.walkable("ashen", point.x, point.z, 4)}`).toBe(`{i} true`)
			expect(T.isWater(point.x, point.z)).toBe(false)
			expect(T.lavaDistance(point.x, point.z) >= RegionTerrain.LAVA_CLEARANCE).toBe(true)
			for _, lake in Areas.byMap.ashen.lakes do
				expect(math.sqrt((point.x - lake.x) ^ 2 + (point.z - lake.z) ^ 2) > lake.r).toBe(true)
			end
			if i > 1 then
				local before = route[i - 1]
				local leg = math.sqrt((point.x - before.x) ^ 2 + (point.z - before.z) ^ 2)
				expect(leg <= Config.Companion.legMax).toBe(true)
			end
		end
		-- the goal lies in the caravan graveyard's avoid circle (no monster group there)
		local grave = assert(Areas.byMap.ashen.sites).caravanGrave
		local gx, gz = escort.x :: number, escort.z :: number
		expect(math.sqrt((gx - grave.x) ^ 2 + (gz - grave.z) ^ 2) <= 34 - 2).toBe(true)
		expect(Companion.validate()).toEqual({})
	end)

	it("forgeChains: Brokk joins by the cave's respawn point on the cave floor and follows the posts", function()
		local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
		local Maps = require("../src/shared/Data/Maps")
		local quest = assert(Quests.Main.get("forgeChains"))
		local def = assert(quest.companion, "companion")
		local from = assert(Companion.fromOf(def))
		local cave = assert(CaveTerrain.get("ashen_cave"))
		expect(cave.floor(from.x, from.z) ~= nil).toBe(true)
		expect(cave.liquid(from.x, from.z)).toBeNil()
		local spawn = assert(Maps.get("ashen_cave")).spawn
		expect(math.sqrt((from.x - spawn.x) ^ 2 + (from.z - spawn.z) ^ 2) <= Config.Companion.rejoin).toBe(true)
		local function want(progress: { number }): any
			return Companion.want(quests({ main = { id = "forgeChains", progress = progress } }))
		end
		local w = want({ 1, 0 })
		expect(w and w.def.npc).toBe("runesmith_brokk")
		expect(want({ 3, 0 })).toBeNil()
	end)
end)

describe("Companions of story chapter IV and the finale (S105)", function()
	local MapTerrain = require("../src/shared/Logic/MapTerrain")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local Areas = require("../src/shared/Data/Areas")
	local T = assert(RegionTerrain.get("frostpeak"))

	local function routeOk(id: string): { any }
		local quest = assert(Quests.Main.get(id))
		local def = assert(quest.companion, "companion")
		local escort = assert(Companion.escortOf(quest))
		local start = assert(Companion.fromOf(def))
		local route = Companion.route(def, escort, start)
		expect(#route >= 3).toBe(true)
		for i, point in route do
			local tag = `{id} {i}`
			expect(`{tag} {MapTerrain.walkable("frostpeak", point.x, point.z, 4)}`).toBe(`{tag} true`)
			expect(T.isWater(point.x, point.z)).toBe(false)
			expect(T.crevasseDistance(point.x, point.z) > 10).toBe(true)
			for _, lake in Areas.byMap.frostpeak.lakes do
				expect(math.sqrt((point.x - lake.x) ^ 2 + (point.z - lake.z) ^ 2) > lake.r).toBe(true)
			end
			if i > 1 then
				local before = route[i - 1]
				local leg = math.sqrt((point.x - before.x) ^ 2 + (point.z - before.z) ^ 2)
				expect(`{tag} {leg <= Config.Companion.legMax}`).toBe(`{tag} true`)
			end
		end
		return route
	end

	it("frozenHold: Halvar's route across the tundra to the Giants' Breach is walkable, legs <= legMax", function()
		local route = routeOk("frozenHold")
		-- where the tundra road climbs onto the plateau (the Mammoth Tundra's arrival until it joined the pass, 2026-12-25)
		local start = route[1]
		expect(start.x).toBe(277)
		expect(start.z).toBe(-336)
		-- the goal lies on the road 55 studs before the Hold's gate
		local gate = assert(Areas.byMap.frostpeak.sites).holdGate
		local goal = route[#route]
		expect(math.sqrt((goal.x - gate.x) ^ 2 + (goal.z - gate.z) ^ 2) <= 60).toBe(true)
	end)

	it("dragonsBrood: Sigrun leads up the Bone Trail from the fork to the wyrm's ribs", function()
		local route = routeOk("dragonsBrood")
		local bones = assert(Areas.byMap.frostpeak.sites).wyrmBones
		local goal = route[#route]
		expect(math.sqrt((goal.x - bones.x) ^ 2 + (goal.z - bones.z) ^ 2) <= 34 - 2).toBe(true)
		-- voiceOfWinter starts where she stopped
		local voice = assert(assert(Quests.Main.get("voiceOfWinter")).companion, "voiceOfWinter companion")
		expect(Companion.fromOf(voice)).toEqual({ x = goal.x, z = goal.z })
		expect(Companion.validate()).toEqual({})
	end)

	it(
		"iceGrotto and voiceOfWinter: Sigrun joins at her camp / before the ribs and follows the first objective",
		function()
			local npc = assert(require("../src/shared/Data/Npcs").get("trapper_sigrun"))
			local grotto = assert(assert(Quests.Main.get("iceGrotto")).companion, "iceGrotto companion")
			local from = assert(Companion.fromOf(grotto))
			expect(from.x).toBe(npc.position.x)
			expect(from.z).toBe(npc.position.z)
			local function want(id: string, progress: { number }): any
				return Companion.want(quests({ main = { id = id, progress = progress } }))
			end
			expect((want("iceGrotto", { 0, 0, 0 }) :: any).def.npc).toBe("trapper_sigrun")
			expect(want("iceGrotto", { 1, 0, 0 })).toBeNil()
			expect((want("voiceOfWinter", { 0, 0, 0, 0 }) :: any).def.npc).toBe("trapper_sigrun")
			expect(want("voiceOfWinter", { 1, 0, 0, 0 })).toBeNil()
			local voiceFrom = assert(
				Companion.fromOf(assert(assert(Quests.Main.get("voiceOfWinter")).companion, "voiceOfWinter companion"))
			)
			expect(MapTerrain.walkable("frostpeak", voiceFrom.x, voiceFrom.z, 4)).toBe(true)
		end
	)
end)

describe("Companions of the Duskwood side arcs (S106)", function()
	local MapTerrain = require("../src/shared/Logic/MapTerrain")
	local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
	local Npcs = require("../src/shared/Data/Npcs")
	local T = assert(RegionTerrain.get("duskwood"))

	it("side_boneTree: Wanda leads from the Dusk Gate to the Bone Tree, walkable, dry, legs <= legMax", function()
		local quest = assert(Quests.Side.get("side_boneTree"))
		local def = assert(quest.companion, "companion")
		expect(def.mode).toBe("lead")
		local escort, index = Companion.escortOf(quest)
		local e = assert(escort, "escort")
		expect(table.find(def.during, index :: number) ~= nil).toBe(true)
		local start = assert(Companion.fromOf(def))
		local wanda = assert(Npcs.get("huntress_wanda"))
		expect(start.x).toBe(wanda.position.x)
		expect(start.z).toBe(wanda.position.z)
		local route = Companion.route(def, e, start)
		expect(#route >= 3).toBe(true)
		for i, point in route do
			expect(`{i} {MapTerrain.walkable("duskwood", point.x, point.z, 4)}`).toBe(`{i} true`)
			expect(T.water(point.x, point.z)).toBeNil()
			if i > 1 then
				local before = route[i - 1]
				local leg = math.sqrt((point.x - before.x) ^ 2 + (point.z - before.z) ^ 2)
				expect(leg <= Config.Companion.legMax).toBe(true)
			end
		end
		expect(Companion.validate()).toEqual({})
	end)

	it("side_rotSap: Dobrawa joins at her place and follows the sap and the petals", function()
		local quest = assert(Quests.Side.get("side_rotSap"))
		local def = assert(quest.companion, "companion")
		expect(def.mode).toBe("follow")
		expect(def.during).toEqual({ 1, 2 })
		local from = assert(Companion.fromOf(def))
		local dobrawa = assert(Npcs.get("herbalist_dobrawa"))
		expect(from.x).toBe(dobrawa.position.x)
		expect(from.z).toBe(dobrawa.position.z)
	end)
end)
