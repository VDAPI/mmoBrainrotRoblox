--!strict
-- 2026-12-15 plac_czempionow (audit arena_wyglad P7): the champions' looks for their statues (Logic/StatueLook) and the
-- statue a plinth shows (Logic/FameStatue.forPlinth / ofLook / size).

local FameStatue = require("../src/shared/Logic/FameStatue")
local StatueLook = require("../src/shared/Logic/StatueLook")
local T = require("./Test")

local function char(class: string, weapon: string?, offhand: string?): any
	return {
		class = class,
		name = "Rivka",
		look = { face = "face_calm", hair = "hair_long", skin = "skin_2", junk = "x" },
		equipment = {
			weapon = if weapon then { id = weapon } else nil,
			offhand = if offhand then { id = offhand } else nil,
		},
	}
end

T.describe("StatueLook", function()
	T.it("reads a class from a class id or a leaderboard class key", function()
		T.expect(StatueLook.classOf("Warrior")).toBe("Warrior")
		T.expect(StatueLook.classOf("@class.Mage.name")).toBe("Mage")
		T.expect(StatueLook.classOf("get")).toBeNil()
		T.expect(StatueLook.classOf("Necromancer")).toBeNil()
		T.expect(StatueLook.classOf(nil)).toBeNil()
	end)

	T.it("captures the class, the creator look, the outfit, the dye and the held items", function()
		local look = StatueLook.capture(char("Warrior", "sword1h_1"), { cosmetics = { equipped = { dye = "dye_x" } } })
		assert(look, "a look")
		T.expect(look.c).toBe("Warrior")
		T.expect(look.l.hair).toBe("hair_long")
		T.expect((look.l :: any).junk).toBeNil()
		T.expect(look.d).toBe("dye_x")
		T.expect(look.o).toBeNil() -- no outfit owned
		T.expect(look.w).toBe("sword1h_1")
		T.expect(look.wt).toBe("sword1h")
		T.expect(look.h).toBeNil()
		T.expect(StatueLook.capture({ class = "Nobody" }, nil)).toBeNil()
		T.expect(StatueLook.capture(nil, nil)).toBeNil()
	end)

	T.it("cleans what comes back from a store: unknown classes, types and long texts are dropped", function()
		T.expect(StatueLook.clean({ c = "Nobody" })).toBeNil()
		T.expect(StatueLook.clean("text")).toBeNil()
		local look = StatueLook.clean({
			c = "Mage",
			l = { hair = "hair_short", face = string.rep("f", 80), other = "x" },
			w = "staff_1",
			wt = "staff",
			h = "x",
			ht = "no_such_type",
			d = 5,
		})
		assert(look, "a look")
		T.expect(look.c).toBe("Mage")
		T.expect(look.l.hair).toBe("hair_short")
		T.expect(look.l.face).toBeNil()
		T.expect((look.l :: any).other).toBeNil()
		T.expect(look.wt).toBe("staff")
		T.expect(look.h).toBeNil()
		T.expect(look.ht).toBeNil()
		T.expect(look.d).toBeNil()
	end)

	T.it("keys a season's look by the name and a tournament's by its id and the character", function()
		T.expect(StatueLook.arenaKey("202612", "Rivka")).toBe("a_202612_rivka")
		T.expect(StatueLook.tourneyKey("t20261219", "123_1")).toBe("t_t20261219_123_1")
		-- DataStore keys stay under 50 characters
		T.expect(#StatueLook.arenaKey("202612", string.rep("n", 20)) <= 50).toBe(true)
	end)
end)

T.describe("FameStatue on the Champions' Square", function()
	T.it("stands the champions twice a player's height on 5-stud plinths, the town's Hall as before", function()
		local arena, tourney, town =
			FameStatue.size("ArenaFame"), FameStatue.size("TourneyFame"), FameStatue.size("Fame")
		T.expect(arena.scale).toBe(2)
		T.expect(arena.top).toBe(5)
		T.expect(tourney.scale).toBe(2)
		T.expect(town.scale).toBe(FameStatue.SCALE)
		T.expect(town.top).toBe(FameStatue.TOP)
	end)

	T.it("shows the champion's look and held items, or their class, or the hall's own figure", function()
		-- no champion yet: the figures as before
		T.expect(FameStatue.forPlinth("TourneyFame", 1, nil, nil).class).toBe("Warrior")
		T.expect(FameStatue.forPlinth("ArenaFame", 3, nil, nil).class).toBe("Mage")
		-- a champion without a stored look: the class figure
		local cleric = FameStatue.forPlinth("TourneyFame", 1, nil, "@class.Cleric.name")
		T.expect(cleric.class).toBe("Cleric")
		T.expect(cleric.look).toBeNil()
		-- a stored look: the champion's own weapon and off-hand, posed by them
		local warrior = FameStatue.forPlinth("ArenaFame", 2, {
			c = "Warrior",
			l = { hair = "hair_long" },
			w = "sword1h_1",
			wt = "sword1h",
			h = "shield_1",
			ht = "shield",
		}, "@class.Hunter.name")
		T.expect(warrior.class).toBe("Warrior")
		T.expect(warrior.look ~= nil).toBe(true)
		T.expect(warrior.weapon).toBe("sword1h")
		T.expect(warrior.weaponId).toBe("sword1h_1")
		T.expect(warrior.offhand).toBe("shield")
		T.expect(warrior.pose.lElbow ~= nil).toBe(true)
		-- a two-handed weapon leaves the off-hand out
		local heavy = FameStatue.ofLook({ c = "Warrior", l = {}, w = "x", wt = "sword2h", h = "y", ht = "shield" })
		T.expect(heavy.weapon).toBe("sword2h")
		T.expect(heavy.offhand).toBeNil()
		-- a bow in the left hand with the quiver on the back
		local hunter = FameStatue.ofLook({ c = "Hunter", l = {}, wt = "bow", w = "bow_1", ht = "quiver", h = "q" })
		T.expect(hunter.weapon).toBe("bow")
		T.expect(hunter.offhand).toBe("quiver")
		T.expect(hunter.pose.lShoulder ~= nil).toBe(true)
		-- no weapon look: the class weapon in the champion's look
		local mage = FameStatue.ofLook({ c = "Mage", l = { hair = "hair_short" } })
		T.expect(mage.weapon).toBe("staff")
		T.expect(mage.look ~= nil).toBe(true)
	end)
end)
