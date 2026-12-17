--!strict
-- 2026-12-16: the Champions' Square model as the arena's and the tournament's Hall of Fame (Logic/ChampionSquare,
-- Data/Town/models.luau "placCzempionow", Data/Town/Models/city_champions_01, World/ChampionSquare).

local Arena = require("../src/shared/Data/Arena")
local ChampionSquare = require("../src/shared/Logic/ChampionSquare")
local Classes = require("../src/shared/Data/Classes")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local model = ChampionSquare.model() :: Town.TownModel
local fame = model.geo.fame :: Town.TownModelFame
local city = Town.city

-- the model's outline in map points: its core rects' corners and the terrace drum's rim
local function outline(): { { number } }
	local out = {}
	for _, r in model.geo.core do
		for _, c in { { r[1], r[2] }, { r[3], r[2] }, { r[3], r[4] }, { r[1], r[4] } } do
			local x, z = ModelFrame.point(model, c[1], c[2])
			table.insert(out, { x, z })
		end
	end
	local rim = model.geo.box.max[1]
	for k = 0, 35 do
		local a = math.rad(k * 10)
		local x, z = ModelFrame.point(model, math.cos(a) * rim, math.sin(a) * rim)
		table.insert(out, { x, z })
	end
	return out
end

-- inside this model's footprint (its core rects grown by `m`; Logic/TownModels.inCore asks every model)
local function inSquare(x: number, z: number, m: number?): boolean
	local g = m or 0
	local bx, by = ModelFrame.toLocal(model, x, z)
	for _, r in model.geo.core do
		if bx >= r[1] - g and bx <= r[3] + g and by >= r[2] - g and by <= r[4] + g then
			return true
		end
	end
	return false
end

describe("Champions' Square", function()
	it("stands in the city for the two Hall of Fame props, with a statue for every class", function()
		expect(model ~= nil and fame ~= nil).toBe(true)
		expect(model.special).toBe(nil)
		expect(table.find(model.props or {}, "arenaFame") ~= nil).toBe(true)
		expect(table.find(model.props or {}, "tourneyFame") ~= nil).toBe(true)
		for _, id in Classes.order do
			local statue = fame.statues[id]
			expect({ id, statue ~= nil }).toEqual({ id, true })
			expect(string.sub(statue.model, 1, 5)).toBe("city_")
			expect(statue.height > 5 and statue.height < 14).toBe(true)
		end
		for _, name in { "posag_bronze", "posag_gilt", "posag_shadow" } do
			expect({ name, fame.statueColors[name] ~= nil }).toEqual({ name, true })
		end
	end)

	it("has a plinth for every bracket of both halls, its plaque on its front facing the fire", function()
		local seen: { [string]: { [number]: boolean } } = { arena = {}, tourney = {} }
		for _, p in fame.plinths do
			expect(ChampionSquare.HALLS[p.hall] ~= nil).toBe(true)
			expect(Arena.BRACKETS[p.index] ~= nil).toBe(true)
			expect(seen[p.hall][p.index]).toBe(nil)
			seen[p.hall][p.index] = true
			local q = p.plaque
			expect(q.w > 0.8 and q.w <= p.w and q.h > 0.3).toBe(true)
			expect(q.p[3] > p.p[3] and q.p[3] < p.top).toBe(true)
			-- in front of the plinth: nearer the fire (the model's origin) than the plinth's foot
			expect(math.sqrt(q.p[1] ^ 2 + q.p[2] ^ 2) < math.sqrt(p.p[1] ^ 2 + p.p[2] ^ 2)).toBe(true)
			-- the front (-Y turned by rot) points at the fire
			local r = math.rad(p.rot)
			local fx, fy = math.sin(r), -math.cos(r)
			local len = math.sqrt(p.p[1] ^ 2 + p.p[2] ^ 2)
			expect((fx * -p.p[1] + fy * -p.p[2]) / len > 0.95).toBe(true)
		end
		for _, hall in { "arena", "tourney" } do
			for i = 1, #Arena.BRACKETS do
				expect({ hall, i, seen[hall][i] == true }).toEqual({ hall, i, true })
			end
		end
		-- R07 (vA3): in both rows index 1 stands nearest the entrance (-Y), the next ones further round the fire
		for _, hall in { "arena", "tourney" } do
			local y: { number } = {}
			for _, p in fame.plinths do
				if p.hall == hall then
					y[p.index] = p.p[2]
				end
			end
			for i = 2, #y do
				expect({ hall, i, y[i] > y[i - 1] }).toEqual({ hall, i, true })
			end
		end
	end)

	it("has the two boards the size the Hall of Fame controllers write (12 x 6), by the entrance", function()
		local halls: { [string]: boolean } = {}
		-- R07 (miasto.sala-chwaly vA3): the boards stand in two aediculae at the entrance, before every plinth
		local front = math.huge
		for _, p in fame.plinths do
			front = math.min(front, p.p[2])
		end
		for _, b in fame.boards do
			halls[b.hall] = true
			expect(math.abs(b.w - 12) < 0.01 and math.abs(b.h - 6) < 0.01).toBe(true)
			-- the board's field off the ground and at the front (the entrance's side, Blender -Y)
			expect(b.p[3] - b.h / 2 > 0.5).toBe(true)
			expect(b.p[2] < front and b.p[2] < model.geo.box.min[2] + 6).toBe(true)
			local x, z = ModelFrame.point(model, b.p[1], b.p[2])
			expect(inSquare(x, z, 0.5)).toBe(true)
		end
		expect(halls.arena and halls.tourney).toBe(true)
	end)

	it("puts each class statue's feet on its plinth's top, turned with the plinth", function()
		for _, p in fame.plinths do
			for _, id in Classes.order do
				local spot, rot = ChampionSquare.statueSpot(fame, p, id)
				expect(spot ~= nil).toBe(true)
				local s = spot :: { number }
				expect(rot).toBe(p.rot)
				expect(math.abs(s[3] - (p.top + fame.statues[id].centre[3])) < 1e-6).toBe(true)
				expect(math.sqrt((s[1] - p.p[1]) ^ 2 + (s[2] - p.p[2]) ^ 2) < p.w / 2).toBe(true)
			end
		end
		-- the box offset turns with the plinth
		local fake = { statues = { Mage = { model = "m", height = 8, centre = { 1, 0, 0 } } } } :: any
		local spot = ChampionSquare.statueSpot(fake, { p = { 0, 0, 0 }, rot = 90, top = 2 }, "Mage") :: { number }
		expect(math.abs(spot[1]) < 1e-9 and math.abs(spot[2] - 1) < 1e-9 and spot[3] == 2).toBe(true)
		expect((ChampionSquare.statueSpot(fake, { p = { 0, 0, 0 }, rot = 0, top = 0 }, "Rogue"))).toBe(nil)
	end)

	it("reads the champion's class from the arena's and the tournament's keys", function()
		expect(ChampionSquare.classOf("@class.Mage.name")).toBe("Mage")
		expect(ChampionSquare.classOf("warrior")).toBe("Warrior")
		expect(ChampionSquare.classOf("Cleric")).toBe("Cleric")
		expect(ChampionSquare.classOf("HUNTER")).toBe("Hunter")
		expect(ChampionSquare.classOf("@class.Rogue.name")).toBe(nil)
		expect(ChampionSquare.classOf("")).toBe(nil)
		expect(ChampionSquare.classOf(nil)).toBe(nil)
		expect(ChampionSquare.classOf(7)).toBe(nil)
		-- the banner: the class colour, the hall's bronze or gold while the plinth waits
		expect(ChampionSquare.bannerColor("arena", "Mage")).toBe((Classes.get("Mage") :: any).color)
		expect(ChampionSquare.bannerColor("arena", nil)).toBe("#B07A4A")
		expect(ChampionSquare.bannerColor("tourney", nil)).toBe("#F2C14E")
	end)

	it("stands inside the city wall, off the Ristalle and its stands, clear of the plan around it", function()
		local a = city.arena
		for _, p in outline() do
			local x, z = p[1], p[2]
			expect(TownGeom.inPoly(city.wall, x, z)).toBe(true)
			expect(TownGeom.edgeDist(city.wall, x, z) >= 3).toBe(true)
			local off = math.abs(x - a.x) > a.half + a.stands + 3 or math.abs(z - a.z) > a.half + a.stands + 3
			expect(off).toBe(true)
		end
		for _, lamp in city.lamps do
			expect({ lamp.id, inSquare(lamp.x, lamp.z, 1) }).toEqual({ lamp.id, false })
		end
		for _, g in city.gardens do
			for _, v in g.poly do
				expect({ g.id, inSquare(v[1], v[2]) }).toEqual({ g.id, false })
			end
		end
		for _, lot in city.lots do
			expect({ lot.id, inSquare(lot.x, lot.z, 2) }).toEqual({ lot.id, false })
		end
		for id, spot in Town.allNpcSpots() do
			expect({ id, inSquare(spot.x, spot.z) and spot.at == nil }).toEqual({ id, false })
		end
		for _, street in city.streets do
			for _, v in street.pts do
				expect({ street.id, inSquare(v[1], v[2], street.w / 2) }).toEqual({ street.id, false })
			end
		end
	end)
end)
