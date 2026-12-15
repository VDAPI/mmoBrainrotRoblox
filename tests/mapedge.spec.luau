--!strict
-- Audit R01 P7 (owner 2026-12-15): party members and the quest goal outside the world map's view become an arrow on
-- the view's edge (Logic/MapEdge).

local MapEdge = require("../src/shared/Logic/MapEdge")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local W, H = 800, 400

describe("MapEdge", function()
	it("a point inside the view needs no arrow", function()
		local placed = MapEdge.place(300, 200, W, H, 20)
		expect(placed.inside).toBe(true)
		expect(placed.x).toBe(300)
		expect(placed.y).toBe(200)
	end)

	it("a point far right sits on the right edge, pointing right", function()
		local placed = MapEdge.place(5000, 200, W, H, 20)
		expect(placed.inside).toBe(false)
		expect(placed.x).toBeNear(780, 1e-6)
		expect(placed.y).toBeNear(200, 1e-6)
		expect(placed.angle).toBeNear(90, 1e-6)
	end)

	it("a point above sits on the top edge, pointing up", function()
		local placed = MapEdge.place(400, -900, W, H, 20)
		expect(placed.y).toBeNear(20, 1e-6)
		expect(placed.x).toBeNear(400, 1e-6)
		expect(placed.angle).toBeNear(0, 1e-6)
	end)

	it("a corner point stays on the line from the middle and inside the inset", function()
		local placed = MapEdge.place(-1000, 1000, W, H, 20)
		expect(placed.inside).toBe(false)
		expect(placed.x >= 20 - 1e-6 and placed.x <= 780 + 1e-6).toBe(true)
		expect(placed.y >= 20 - 1e-6 and placed.y <= 380 + 1e-6).toBe(true)
		-- same direction as the point: the cross product of (point - middle) and (arrow - middle) is 0
		local ax, ay = -1000 - W / 2, 1000 - H / 2
		local bx, by = placed.x - W / 2, placed.y - H / 2
		expect(ax * by - ay * bx).toBeNear(0, 1e-3)
		expect(placed.angle).toBeNear(math.deg(math.atan2(ax, -ay)), 1e-6)
		expect(placed.angle < -90 and placed.angle > -180).toBe(true) -- down and to the left
	end)

	it("toView maps the centre pixel to the view's middle and scales by the zoom", function()
		local x, y = MapEdge.toView(100, 100, 100, 100, 2, W, H)
		expect(x).toBe(400)
		expect(y).toBe(200)
		x, y = MapEdge.toView(110, 100, 100, 100, 2, W, H)
		expect(x).toBe(420)
		expect(y).toBe(200)
	end)
end)
