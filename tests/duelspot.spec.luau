--!strict
-- 2026-12-15 pvp_pojedynek (audit pvp_strefy P4): the duel in place (Logic/DuelSpot): where a ring may stand, rings
-- keeping apart, in / out of the ring, the push out, the banner, the "Challenges" setting and who hears the result.

local Config = require("../src/shared/Config")
local DuelSpot = require("../src/shared/Logic/DuelSpot")
local Maps = require("../src/shared/Data/Maps")
local T = require("./Test")
local WorldBossData = require("../src/shared/Data/WorldBoss")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local R = Config.DuelRing

local function placeOf(extra: { [string]: any }?): DuelSpot.Place
	local base: any = { sameMap = true, biome = "grass", zones = { "yellow", "yellow" }, distance = 10 }
	for k, v in extra or {} do
		base[k] = v
	end
	return base
end

T.describe("DuelSpot (duel in place)", function()
	T.it("a yellow or red zone outside the city and dungeons is a good place", function()
		T.expect(DuelSpot.placeReason(placeOf())).toBeNil()
		T.expect(DuelSpot.placeReason(placeOf({ zones = { "red", "red" }, biome = "cave" }))).toBeNil()
		T.expect(DuelSpot.placeReason(placeOf({ zones = { "yellow", "red" } }))).toBeNil()
	end)

	T.it("the city, a green zone and Ristalle's sand refuse with the green reason", function()
		T.expect(DuelSpot.placeReason(placeOf({ biome = "city" }))).toBe("duel.error.green")
		T.expect(DuelSpot.placeReason(placeOf({ zones = { "yellow", "green" } }))).toBe("duel.error.green")
		T.expect(DuelSpot.placeReason(placeOf({ zoneNames = { "zone.arena", "" } }))).toBe("duel.error.green")
		-- the city map really is the "city" biome and green
		local city = Maps.get("city")
		T.expect(city ~= nil).toBe(true)
		if city then
			T.expect(city.biome).toBe("city")
			T.expect(city.zone).toBe("green")
		end
	end)

	T.it("a dungeon, another map and fighters too far apart refuse", function()
		T.expect(DuelSpot.placeReason(placeOf({ biome = "dungeon", zones = { "red", "red" } })))
			.toBe("duel.error.dungeon")
		T.expect(DuelSpot.placeReason(placeOf({ sameMap = false }))).toBe("duel.error.far")
		T.expect(DuelSpot.placeReason(placeOf({ distance = R.range + 0.5 }))).toBe("duel.error.far")
		T.expect(DuelSpot.placeReason(placeOf({ distance = R.range }))).toBeNil()
		-- the client: no distance known, no zone known yet
		T.expect(DuelSpot.placeReason(placeOf({ distance = nil, zones = {} }))).toBeNil()
	end)

	T.it("both fighters stand inside the ring at the largest challenge distance", function()
		T.expect(R.range / 2 < R.radius - 2).toBe(true)
		local c = DuelSpot.circle(0, 0, R.range, 0)
		T.expect(c.x).toBe(R.range / 2)
		T.expect(c.z).toBe(0)
		T.expect(c.r).toBe(R.radius)
		T.expect(DuelSpot.inside(c, 0, 0)).toBe(true)
		T.expect(DuelSpot.inside(c, R.range, 0)).toBe(true)
	end)

	T.it("rings keep apart: touching or closer than the gap is refused, farther is fine", function()
		local a = { x = 0, z = 0, r = R.radius }
		local near = { x = 2 * R.radius + R.gap - 0.5, z = 0, r = R.radius }
		local far = { x = 2 * R.radius + R.gap + 0.5, z = 0, r = R.radius }
		T.expect(DuelSpot.overlaps(a, near)).toBe(true)
		T.expect(DuelSpot.overlaps(a, far)).toBe(false)
		T.expect(DuelSpot.ringReason(near, { a })).toBe("duel.error.ringNear")
		T.expect(DuelSpot.ringReason(far, { a })).toBeNil()
		T.expect(DuelSpot.ringReason(far, {})).toBeNil()
		-- several rings: any one of them refuses
		T.expect(DuelSpot.ringReason(a, { far, { x = 0, z = 5, r = R.radius } })).toBe("duel.error.ringNear")
	end)

	T.it("no ring touches the world boss's circle or vestibule, on its map only", function()
		local spot = WorldBossData.spots[1]
		local circles = DuelSpot.worldBossCircles(WorldBossData.map, 1000, -2000)
		T.expect(#circles).toBe(2 * #WorldBossData.spots)
		T.expect(circles[1].x).toBe(1000 + spot.x)
		T.expect(circles[1].r).toBe(spot.r + WorldBossData.fighterReach)
		T.expect(#DuelSpot.worldBossCircles("meadows", 0, 0)).toBe(0)
		local inCircle = { x = circles[1].x + spot.r, z = circles[1].z, r = R.radius }
		T.expect(DuelSpot.ringReason(inCircle, {}, circles)).toBe("duel.error.boss")
		local away = { x = circles[1].x + circles[1].r + R.radius + 1, z = circles[1].z, r = R.radius }
		T.expect(DuelSpot.ringReason(away, {}, { circles[1] })).toBeNil()
	end)

	T.it("leaving the ring: past the edge by more than the slack, or far above / below its ground", function()
		local c = { x = 10, z = 10, r = R.radius }
		T.expect(DuelSpot.left(c, 10 + R.radius, 10, 0)).toBe(false)
		T.expect(DuelSpot.left(c, 10 + R.radius + R.slack - 0.1, 10, 0)).toBe(false)
		T.expect(DuelSpot.left(c, 10 + R.radius + R.slack + 0.1, 10, 0)).toBe(true)
		T.expect(DuelSpot.left(c, 10, 10, R.rise + 1)).toBe(true)
		T.expect(DuelSpot.left(c, 10, 10, -(R.rise + 1))).toBe(true)
		T.expect(DuelSpot.left(c, 10, 10, nil)).toBe(false)
	end)

	T.it("a bystander is pushed just outside the edge, along the ray from the centre", function()
		local c = { x = 0, z = 0, r = R.radius }
		local x, z = DuelSpot.pushOut(c, 0, 5)
		T.expect(math.abs(x) < 1e-9).toBe(true)
		T.expect(math.abs(z - (R.radius + R.push)) < 1e-9).toBe(true)
		T.expect(DuelSpot.inside(c, x, z)).toBe(false)
		local x0, z0 = DuelSpot.pushOut(c, 0, 0) -- from the very centre: towards +X
		T.expect(math.abs(x0 - (R.radius + R.push)) < 1e-9).toBe(true)
		T.expect(math.abs(z0) < 1e-9).toBe(true)
	end)

	T.it("the banner stands on the edge, square to the line between the fighters", function()
		local c = DuelSpot.circle(-8, 0, 8, 0)
		local x, z = DuelSpot.bannerSpot(c, -8, 0, 8, 0)
		T.expect(math.abs(x) < 1e-9).toBe(true)
		T.expect(math.abs(math.abs(z) - R.radius) < 1e-9).toBe(true)
		local x1, z1 = DuelSpot.bannerSpot(c, 0, 0, 0, 0) -- one spot: the +Z edge
		T.expect(math.abs(x1) < 1e-9).toBe(true)
		T.expect(math.abs(z1 - R.radius) < 1e-9).toBe(true)
	end)

	T.it("the Challenges setting: everyone, friends and guild, nobody", function()
		T.expect(DuelSpot.challengeAllowed("all", false, false)).toBe(true)
		T.expect(DuelSpot.challengeAllowed(nil, false, false)).toBe(true) -- an old account before reconcile
		T.expect(DuelSpot.challengeAllowed("friends", false, false)).toBe(false)
		T.expect(DuelSpot.challengeAllowed("friends", true, false)).toBe(true)
		T.expect(DuelSpot.challengeAllowed("friends", false, true)).toBe(true)
		T.expect(DuelSpot.challengeAllowed("none", true, true)).toBe(false)
		T.expect(DuelSpot.settingReason("none", true, true)).toBe("duel.error.closed")
		T.expect(DuelSpot.settingReason("friends", false, false)).toBe("duel.error.friendsOnly")
		T.expect(DuelSpot.settingReason("friends", true, false)).toBeNil()
		T.expect(DuelSpot.SETTINGS).toEqual({ "all", "friends", "none" })
	end)

	T.it("the result reaches players near the ring and friends and guild mates of both, nobody else", function()
		T.expect(DuelSpot.hears(R.hear, false, false)).toBe(true)
		T.expect(DuelSpot.hears(R.hear + 1, false, false)).toBe(false)
		T.expect(DuelSpot.hears(nil, false, false)).toBe(false) -- another map
		T.expect(DuelSpot.hears(nil, true, false)).toBe(true)
		T.expect(DuelSpot.hears(500, false, true)).toBe(true)
	end)

	T.it("every reason and setting label exists in both languages", function()
		for _, key in
			{
				"duel.error.green",
				"duel.error.dungeon",
				"duel.error.far",
				"duel.error.ringNear",
				"duel.error.boss",
				"duel.error.closed",
				"duel.error.friendsOnly",
				"duel.ringClosed",
				"duel.invited",
				"duel.invite.record",
				"duel.invite.rules",
				"menu.duels",
				"menu.duels.info",
			}
		do
			T.expect(type(pl[key])).toBe("string")
			T.expect(type(en[key])).toBe("string")
		end
		for _, value in DuelSpot.SETTINGS do
			T.expect(type(pl[`menu.duels.{value}`])).toBe("string")
			T.expect(type(en[`menu.duels.{value}`])).toBe("string")
		end
	end)
end)
