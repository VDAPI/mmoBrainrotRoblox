--!strict
-- Audit R01 minimapa P1 / P2 / P7 (S3 open world): the minimap's pure part (Logic/MinimapWorld):
-- points across maps, the neighbours' edge names, the passes and the one budget for the edge arrows.

local Maps = require("../src/shared/Data/Maps")
local MinimapWorld = require("../src/shared/Logic/MinimapWorld")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("MinimapWorld on", function()
	it("puts the city's square round its centre", function()
		local rect = assert(MinimapWorld.rectOf("city", true))
		local size = assert(Maps.get("city")).size.x
		expect(rect.x0).toBeNear(-size / 2)
		expect(rect.x1).toBeNear(size / 2)
		expect(MinimapWorld.rectOf("ashen_cave", true)).toBeNil()
	end)

	it("moves a point between two open maps by their offsets", function()
		local a, b = assert(Maps.origin("city", true)), assert(Maps.origin("meadows", true))
		local x, z = MinimapWorld.toLocal("meadows", 0, 0, "city", true)
		expect(x).toBeNear(b.x - a.x)
		expect(z).toBeNear(b.z - a.z)
		local cx, cz = MinimapWorld.toLocal("meadows", 0, 0, "ashen_cave", true)
		expect(cx).toBeNil()
		expect(cz).toBeNil()
	end)

	it("keeps a zone's caption whole inside the disc", function()
		local x, y = MinimapWorld.fitCaption(10, -20, 55, 7, 82)
		expect(x).toBe(10)
		expect(y).toBe(-20)
		for angle = 0, 350, 10 do
			local a = math.rad(angle)
			local fx, fy = MinimapWorld.fitCaption(math.cos(a) * 200, math.sin(a) * 200, 55, 7, 82)
			local far = math.sqrt((math.abs(fx) + 55) ^ 2 + (math.abs(fy) + 7) ^ 2)
			expect(far <= 82.001).toBe(true)
		end
	end)

	it("names the Meadows east of the player at the east gate", function()
		local labels = MinimapWorld.labels("city", 560, 0, 300, true)
		expect(#labels >= 1).toBe(true)
		expect(labels[1].id).toBe("meadows")
		expect(labels[1].dx > 0).toBe(true)
		expect(math.abs(labels[1].dz) < 1).toBe(true)
		expect(#labels <= MinimapWorld.MAX_LABELS).toBe(true)
	end)

	it("lists the region-to-region ways as passes with a name key", function()
		local passes = MinimapWorld.passes(true)
		expect(#passes >= 1).toBe(true)
		for _, pass in passes do
			expect(pass.from ~= "city" and pass.to ~= "city").toBe(true)
			expect(pass.nameKey).toBe(`minimap.pass.{pass.id}`)
		end
	end)
end)

describe("MinimapWorld arrows", function()
	it("turns a screen direction into one of eight arrows", function()
		expect(MinimapWorld.arrowGlyph(1, 0)).toBe("→")
		expect(MinimapWorld.arrowGlyph(0, 1)).toBe("↓")
		expect(MinimapWorld.arrowGlyph(-1, 0)).toBe("←")
		expect(MinimapWorld.arrowGlyph(0, -1)).toBe("↑")
		expect(MinimapWorld.arrowGlyph(1, -1)).toBe("↗")
		expect(MinimapWorld.arrowGlyph(-1, 1)).toBe("↙")
	end)

	it("keeps at most five, the more important and then the nearer", function()
		local keep = MinimapWorld.pickArrows({
			{ key = "m", kind = "merchant", distance = 10 },
			{ key = "p1", kind = "party", distance = 500 },
			{ key = "p2", kind = "party", distance = 100 },
			{ key = "p3", kind = "party", distance = 300 },
			{ key = "o", kind = "outpost", distance = 50 },
			{ key = "q", kind = "quest", distance = 900 },
			{ key = "b", kind = "boss", distance = 2000 },
		})
		local count = 0
		for _ in keep do
			count += 1
		end
		expect(count).toBe(5)
		expect(keep.q).toBe(true)
		expect(keep.p2).toBe(true)
		expect(keep.b).toBe(true)
		expect(keep.m).toBeNil()
		expect(keep.o).toBeNil()
		expect(MinimapWorld.meters(319.6)).toBe(320)
	end)
end)
