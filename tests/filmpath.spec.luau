--!strict
local T = require("./Test")
local FilmPath = require("../src/shared/Logic/FilmPath")
local FilmShots = require("../src/shared/Data/FilmShots")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local Mounts = require("../src/shared/Data/Mounts")
local Skills = require("../src/shared/Data/Skills")

local function v(x: number, y: number, z: number): FilmPath.Vec
	return { x = x, y = y, z = z }
end

T.describe("FilmPath", function()
	T.it("eases from 0 to 1 and clamps outside", function()
		for _, kind in { "linear", "inOut", "in", "out" } do
			T.expect(FilmPath.ease(kind :: any, 0)).toBeNear(0, 1e-9)
			T.expect(FilmPath.ease(kind :: any, 1)).toBeNear(1, 1e-9)
			T.expect(FilmPath.ease(kind :: any, -2)).toBeNear(0, 1e-9)
			T.expect(FilmPath.ease(kind :: any, 3)).toBeNear(1, 1e-9)
		end
		T.expect(FilmPath.ease(nil, 0.5)).toBeNear(0.5, 1e-9)
		T.expect(FilmPath.ease("in", 0.5) < 0.5).toBe(true)
		T.expect(FilmPath.ease("out", 0.5) > 0.5).toBe(true)
	end)

	T.it("passes through every key of the spline", function()
		local keys = { v(0, 0, 0), v(10, 5, 0), v(20, 0, 10), v(30, 2, 30) }
		for i, key in keys do
			local p = FilmPath.sample(keys, (i - 1) / (#keys - 1))
			T.expect(p.x).toBeNear(key.x, 1e-6)
			T.expect(p.y).toBeNear(key.y, 1e-6)
			T.expect(p.z).toBeNear(key.z, 1e-6)
		end
		local one = FilmPath.sample({ v(1, 2, 3) }, 0.7)
		T.expect(one).toEqual(v(1, 2, 3))
	end)

	T.it("moves smoothly between keys (no jumps at a key)", function()
		local keys = { v(0, 0, 0), v(10, 0, 0), v(10, 0, 10) }
		local before = FilmPath.sample(keys, 0.5 - 1e-4)
		local after = FilmPath.sample(keys, 0.5 + 1e-4)
		T.expect(math.abs(before.x - after.x) + math.abs(before.z - after.z) < 0.01).toBe(true)
	end)

	T.it("closes the lens to a share of the height", function()
		T.expect(FilmPath.lens(66, 1)).toBeNear(66, 1e-6)
		T.expect(math.tan(math.rad(FilmPath.lens(66, 0.5)) / 2)).toBeNear(math.tan(math.rad(33)) / 2, 1e-9)
	end)

	T.it("blends pairs and keeps a single value", function()
		T.expect(FilmPath.blend({ 10, 20 }, 0.25, 0)).toBeNear(12.5, 1e-9)
		T.expect(FilmPath.blend({ 7 }, 0.9, 0)).toBe(7)
		T.expect(FilmPath.blend(nil, 0.5, 3)).toBe(3)
		T.expect(FilmPath.blend({ 0, 10 }, 2, 0)).toBe(10)
	end)

	T.it("puts a follow camera to the right of the travel direction", function()
		local dir = assert(FilmPath.flatDir(v(0, 0, 0), v(0, 0, -10)))
		T.expect(FilmPath.right(dir).x).toBeNear(1, 1e-9)
		local pos, look = FilmPath.follow({ side = { 10 }, up = { 4 }, ahead = { 6 } }, v(0, 5, 0), dir, 0)
		T.expect(pos).toEqual(v(10, 9, -6))
		T.expect(look.x).toBeNear(0, 1e-9)
		T.expect(look.y).toBeNear(7.5, 1e-9)
		T.expect(look.z).toBeNear(-2, 1e-9)
		T.expect(FilmPath.flatDir(v(1, 0, 1), v(1, 9, 1))).toBeNil()
	end)

	T.it("orbits from behind (0 degrees) to the right side (90 degrees)", function()
		local face = v(0, 0, -1)
		local o = { angle = { 0, 90 }, radius = { 10 }, height = { 5 } }
		local behind = FilmPath.orbit(o, v(0, 0, 0), face, 0)
		T.expect(behind.x).toBeNear(0, 1e-9)
		T.expect(behind.y).toBeNear(5, 1e-9)
		T.expect(behind.z).toBeNear(10, 1e-9)
		local side = FilmPath.orbit(o, v(0, 0, 0), face, 1)
		T.expect(side.x).toBeNear(10, 1e-9)
		T.expect(side.z).toBeNear(0, 1e-9)
	end)

	T.it("grows an orbit for a bigger focus and keeps its angles", function()
		local o = { angle = { 10, 20 }, radius = { 10, 8 }, height = { 4 }, lookUp = 2 }
		local big = FilmPath.scaleOrbit(o, 2.5)
		T.expect(big.angle).toEqual({ 10, 20 })
		T.expect(big.radius).toEqual({ 25, 20 })
		T.expect(big.height).toEqual({ 10 })
		T.expect(big.lookUp).toBe(5)
		T.expect(big.lookAhead).toBeNil()
	end)

	T.it("splits a shot into pre-roll, move and after", function()
		T.expect(FilmPath.phase(0.5, 1, 8)).toBe(-1)
		T.expect(FilmPath.phase(5, 1, 8)).toBeNear(0.5, 1e-9)
		T.expect(FilmPath.phase(10, 1, 8) > 1).toBe(true)
	end)
end)

T.describe("FilmShots", function()
	T.it("has shots that point at real maps, monsters, mounts and skills", function()
		for _, shot in FilmShots.list do
			if shot.here then
				T.expect(shot.map == nil and shot.stand == nil and shot.pos == nil).toBe(true)
			else
				T.expect(shot.map ~= nil and Maps.get(shot.map :: string) ~= nil and shot.stand ~= nil).toBe(true)
			end
			if shot.focus == "boss" then
				T.expect(shot.orbit ~= nil and shot.here == true).toBe(true)
			end
			T.expect(shot.seconds > 0).toBe(true)
			local kinds = (if shot.pos then 1 else 0) + (if shot.follow then 1 else 0) + (if shot.orbit then 1 else 0)
			T.expect(kinds).toBe(1)
			if shot.pos then
				T.expect(shot.look ~= nil and #shot.look > 0 and #shot.pos > 0).toBe(true)
			end
			if shot.follow then
				T.expect(shot.to ~= nil).toBe(true)
			end
			if shot.ride then
				T.expect(Mounts.get(shot.ride) ~= nil).toBe(true)
			end
			for _, s in shot.spawns or {} do
				T.expect(Monsters.get(s.monster) ~= nil).toBe(true)
			end
			for _, c in shot.casts or {} do
				T.expect(Skills.get(c.skill) ~= nil).toBe(true)
				T.expect(c.at >= 0 and c.at < shot.seconds).toBe(true)
			end
		end
	end)

	T.it("gives every class a crew role with its own skills", function()
		for class, list in Skills.byClass do
			local role = FilmShots.crew[class]
			T.expect(role ~= nil and #role.skills > 0 and role.radius >= 0).toBe(true)
			for _, skillId in (role :: FilmShots.CrewRole).skills do
				T.expect(table.find(list, Skills.get(skillId) :: any) ~= nil).toBe(true)
			end
		end
		T.expect(FilmShots.CREW_STEP[1] <= FilmShots.CREW_STEP[2]).toBe(true)
		T.expect(FilmShots.CREW_CAST_GAP[1] > 0 and FilmShots.CREW_CAST_GAP[1] <= FilmShots.CREW_CAST_GAP[2]).toBe(true)
	end)

	T.it("resolves sets and single shots", function()
		for id, ids in FilmShots.sets do
			T.expect(#ids > 0).toBe(true)
			for _, shotId in ids do
				T.expect(FilmShots.get(shotId) ~= nil).toBe(true)
			end
			T.expect(FilmShots.resolve(id)).toEqual(ids)
		end
		T.expect(FilmShots.resolve("city_push")).toEqual({ "city_push" })
		T.expect(FilmShots.resolve("nope")).toBeNil()
		-- /film skills: the shot of the character's class
		for _, class in { "Warrior", "Mage", "Hunter", "Cleric" } do
			T.expect(FilmShots.resolve("skills", class)).toEqual({ `skills_{string.lower(class)}` })
		end
		T.expect(FilmShots.resolve("skills")).toBeNil()
		local seconds = FilmShots.length({ "city_push" })
		T.expect(seconds).toBeNear(FilmShots.PREROLL + 7.5 + FilmShots.HOLD, 1e-9)
	end)

	T.it("never names a shot like a command word", function()
		for _, word in { "list", "stop", "prep", "end" } do
			T.expect(FilmShots.resolve(word)).toBeNil()
		end
	end)
end)
