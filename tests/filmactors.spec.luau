--!strict
local T = require("./Test")
local Classes = require("../src/shared/Data/Classes")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Emotes = require("../src/shared/Data/Emotes")
local FilmActors = require("../src/shared/Logic/FilmActors")
local FilmShots = require("../src/shared/Data/FilmShots")
local Skills = require("../src/shared/Data/Skills")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")

local ORDER = { "Warrior", "Mage", "Hunter", "Cleric" }

T.describe("FilmActors", function()
	T.it("leaves the leader's class out unless the whole roster plays", function()
		T.expect(FilmActors.classes(ORDER, "Warrior", 3)).toEqual({ "Mage", "Hunter", "Cleric" })
		T.expect(FilmActors.classes(ORDER, "Hunter", 3)).toEqual({ "Warrior", "Mage", "Cleric" })
		T.expect(FilmActors.classes(ORDER, "Mage", 1)).toEqual({ "Warrior" })
		T.expect(FilmActors.classes(ORDER, "Mage", 4)).toEqual(ORDER)
		T.expect(FilmActors.classes(ORDER, nil, 2)).toEqual({ "Warrior", "Mage" })
		T.expect(#FilmActors.classes(ORDER, "Cleric", 0)).toBe(1)
		T.expect(#FilmActors.classes(ORDER, "Cleric", 9)).toBe(4)
	end)

	T.it("puts a role on the boss-to-leader line, off the boss's body", function()
		-- leader straight +x of the boss: angle 0 stands between them, radius + distance out
		local front = FilmActors.roleSpot(0, 0, 5, 50, 0, 0, 4)
		T.expect(front.x).toBeNear(9, 1e-9)
		T.expect(front.z).toBeNear(0, 1e-9)
		-- 180 degrees: behind the boss
		local back = FilmActors.roleSpot(10, 10, 2, 10, 40, 180, 3)
		T.expect(back.x).toBeNear(10, 1e-9)
		T.expect(back.z).toBeNear(5, 1e-9)
		-- any angle keeps the distance from the boss's centre
		for _, angle in { -110, -12, 25, 70 } do
			local s = FilmActors.roleSpot(3, -4, 6, 20, 20, angle, 30)
			T.expect(math.sqrt((s.x - 3) ^ 2 + (s.z + 4) ^ 2)).toBeNear(36, 1e-9)
		end
		-- opposite angles mirror over the line
		local l = FilmActors.roleSpot(0, 0, 0, 0, 10, 60, 10)
		local r = FilmActors.roleSpot(0, 0, 0, 0, 10, -60, 10)
		T.expect(l.x).toBeNear(-r.x, 1e-9)
		T.expect(l.z).toBeNear(r.z, 1e-9)
		-- a leader on the boss's centre does not break it
		local same = FilmActors.roleSpot(1, 1, 1, 1, 1, 0, 1)
		T.expect(same.x).toBeNear(1, 1e-9)
		T.expect(same.z).toBeNear(3, 1e-9)
	end)

	T.it("lines the actors up right and left of the leader", function()
		-- facing -z: the right hand is +x
		local spots = FilmActors.lineSpots(0, 0, 0, -1, 4, 5)
		T.expect(#spots).toBe(4)
		local xs = {}
		for _, s in spots do
			T.expect(s.z).toBeNear(0, 1e-9)
			table.insert(xs, s.x)
		end
		T.expect(xs).toEqual({ 5, -5, 10, -10 })
		-- facing +x: the row runs along z
		local turned = FilmActors.lineSpots(2, 2, 3, 0, 1, 4)
		T.expect(turned[1].x).toBeNear(2, 1e-9)
		T.expect(turned[1].z).toBeNear(6, 1e-9)
		T.expect(#FilmActors.lineSpots(0, 0, 0, 0, 0, 5)).toBe(0)
	end)

	T.it("has a complete kit and crew role for every actor class", function()
		T.expect(#FilmShots.ACTOR_ORDER).toBe(4)
		for _, class in FilmShots.ACTOR_ORDER do
			T.expect(Classes.get(class) ~= nil).toBe(true)
			local kit = FilmShots.actors[class]
			T.expect(kit ~= nil).toBe(true)
			T.expect(WeaponLooks.get(kit.weapon) ~= nil).toBe(true)
			if kit.offhand then
				T.expect(WeaponLooks.get(kit.offhand) ~= nil).toBe(true)
			end
			if kit.fx then
				local def = Cosmetics.get(kit.fx)
				T.expect(def ~= nil and def.kind == "weapon").toBe(true)
			end
			T.expect(Emotes.get(kit.emote) ~= nil).toBe(true)
			local role = FilmShots.crew[class]
			T.expect(role ~= nil).toBe(true)
			for _, id in role.skills do
				local skill = Skills.get(id)
				T.expect(skill ~= nil and skill.class == class).toBe(true)
			end
		end
		T.expect(FilmShots.ACTOR_DEFAULT <= #FilmShots.ACTOR_ORDER).toBe(true)
		T.expect(FilmShots.ACTOR_DAMAGE > 0).toBe(true)
	end)
end)
