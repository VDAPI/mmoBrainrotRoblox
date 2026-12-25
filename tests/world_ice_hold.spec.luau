--!strict
-- The frozen knights' hold of the Frost Peaks (frostpeak_icehold, a party ground): four files of one art at one origin
-- (art/zespol/swiat/lodowa-warownia, WPISY.md; the plan of tests/world_cult_fortress), read off their generated data, so it holds before they are placed too.
-- Points in the art's frame (Blender studs, the gate at -y, the courtyards at 0).

local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local PARTS: { any } = {
	require("../src/shared/Data/WorldModels/Models/world_ice_hold_gate_01"),
	require("../src/shared/Data/WorldModels/Models/world_ice_hold_yard_01"),
	require("../src/shared/Data/WorldModels/Models/world_ice_hold_hall_01"),
	require("../src/shared/Data/WorldModels/Models/world_ice_hold_keep_01"),
}

-- the open ground of the three courtyards (x0, x1, y0, y1; WPISY.md), the frozen fountain in the second, the Elite's place
local YARDS = { { -50, 50, -156, -86 }, { -34, 34, -73, 0 }, { -42, 42, 13, 82 } }
local FOUNTAIN = { 0, -36, 9.2 }
local ELITE = { 0, 129, 25, 7 }
-- the ways through the walls between them: the middle ones and the gaps at the sides
local WAYS = { { 0, -80, 14 }, { -85, -80, 12 }, { 0, 7, 14 }, { 84.5, 7, 12 } }

local span = ModelFloor.span

describe("World models: the ice hold", function()
	local geo = { collide = {} :: { any } }
	for _, part in PARTS do
		for _, c in part.collide do
			table.insert(geo.collide, c)
		end
	end

	local function walk(points: { { number } }): string?
		local _, stop = ModelWalk.walk(geo, points)
		return stop
	end

	-- the highest thing at (x, y) grown by `grow` a body with its feet at `feet` runs into, nil when it stands free there
	local function blocked(x: number, y: number, grow: number, feet: number): any
		for _, c in geo.collide do
			local lo, hi = span(c, x, y, grow)
			if lo and hi > feet + 0.4 and lo < feet + 6 then
				return c
			end
		end
		return nil
	end

	it("keeps the four under 75 000 triangles, every file inside one import's budget and its lights few", function()
		local lights, tris = 0, 0
		for _, part in PARTS do
			expect(part.tris <= 24000).toBe(true)
			tris += part.tris
			local meshes = 0
			for _ in part.colors do
				meshes += 1
			end
			expect(meshes <= 60).toBe(true)
			expect(#part.lights <= 6).toBe(true)
			lights += #part.lights
			for _, l in part.lights do
				expect(l.range <= 60).toBe(true)
			end
		end
		expect(lights <= 16).toBe(true)
		expect(tris <= 75000).toBe(true)
	end)

	it(
		"leads from the road through the gate and the three courtyards up the stair to the Elite, 22 studs wide",
		function()
			for _, x in { -11, -4, 4, 11 } do
				expect(walk({
					{ x, -216, 0 },
					{ x, -160, 0 },
					{ x, -80, 0 },
					{ x, -56, 0 },
					{ (if x > 0 then 24 else -24) + x, -36, 0 },
					{ x, -16, 0 },
					{ x, 7, 0 },
					{ x, 82, 0 },
					{ x, 100, 7 },
					{ x, 145, 7 },
				})).toBeNil()
			end
		end
	)

	it("leads round through the side gaps and up both side ramps", function()
		expect(walk({
			{ -40, -102, 0 },
			{ -62, -98, 0 },
			{ -85, -87, 0 },
			{ -85, -69, 0 },
			{ -68, -66, 0 },
			{ -66, -36, 0 },
			{ -30, -36, 0 },
		})).toBeNil()
		expect(
			walk({
				{ 30, -36, 0 },
				{ 72, -36, 0 },
				{ 84, -14, 0 },
				{ 84, 14, 0 },
				{ 75, 22, 0 },
				{ 75, 66, 0 },
				{ 72, 74.5, 0 },
				{ 52, 75, 0 },
			})
		).toBeNil()
		for _, s in { -1, 1 } do
			for _, d in { -6, 0, 6 } do
				expect(
					walk({ { s * 60, 129 + d, 0 }, { s * 49, 129 + d, 0 }, { s * 28, 129 + d, 7 }, { 0, 129 + d, 7 } })
				).toBeNil()
			end
		end
	end)

	it("keeps the courtyards, the ways between them and the Elite's place free", function()
		for i, r in YARDS do
			for x = r[1], r[2], 2 do
				for y = r[3], r[4], 2 do
					if (x - FOUNTAIN[1]) ^ 2 + (y - FOUNTAIN[2]) ^ 2 > (FOUNTAIN[3] + 1.5) ^ 2 then
						local c = blocked(x, y, 0.9, 0)
						expect(`yard {i} ({x}, {y}) {c == nil}`).toBe(`yard {i} ({x}, {y}) true`)
					end
				end
			end
		end
		for _, w in WAYS do
			for d = -w[3], w[3] do
				for y = w[2] - 8, w[2] + 8, 2 do
					local free = blocked(w[1] + d, y, 0.9, 0) == nil
					expect(`way ({w[1] + d}, {y}) {free}`).toBe(`way ({w[1] + d}, {y}) true`)
				end
			end
		end
		for k = 0, 35 do
			for _, q in { 0, 0.5, 1 } do
				local a = k * math.pi / 18
				local x, y = ELITE[1] + math.cos(a) * ELITE[3] * q, ELITE[2] + math.sin(a) * ELITE[3] * q
				expect(`Elite ({x}, {y}) {blocked(x, y, 0.2, ELITE[4]) == nil}`).toBe(`Elite ({x}, {y}) true`)
			end
		end
	end)

	it("opens the hall's doors to both side yards", function()
		for _, s in { -1, 1 } do
			expect(walk({ { s * 36, 75, 0 }, { s * 52, 75, 0 }, { s * 60, 74.5, 0 }, { s * 72, 74.5, 0 } })).toBeNil()
		end
	end)

	-- a grid of 2-stud cells: where a jumping body gets from the gate, and whence it gets back there
	it("holds a jumping player inside its walls and never shuts one in", function()
		local STEP, JUMP, X0, Y0, W, H = 2, 7.6, -170, -230, 170, 230
		local top: { [number]: { number } } = {}
		local function levels(k: number): { number }
			local got = top[k]
			if not got then
				local x, y = X0 + (k % W) * STEP, Y0 + (k // W) * STEP
				got = { 0 }
				for _, c in geo.collide do
					local lo, hi = span(c, x, y, 0.9)
					if lo then
						table.insert(got, hi)
					end
				end
				local free = {}
				for _, z in got do
					local ok = true
					for _, c in geo.collide do
						local lo, hi = span(c, x, y, 0.9)
						if lo and hi > z + 0.01 and lo < z + 5 then
							ok = false
							break
						end
					end
					if ok and not table.find(free, z) then
						table.insert(free, z)
					end
				end
				got = free
				top[k] = got
			end
			return got
		end
		local function flood(back: boolean): { [string]: { number } }
			local start = ((-214 - Y0) // STEP) * W + (0 - X0) // STEP
			local seen: { [string]: { number } } = { [`{start}:0`] = { start, 0 } }
			local queue = { { start, 0 } }
			local head = 1
			while head <= #queue do
				local k, z = queue[head][1], queue[head][2]
				head += 1
				for _, d in { 1, -1, W, -W } do
					local n = k + d
					if n >= 0 and n < W * H and math.abs(n % W - k % W) <= 1 then
						for _, zn in levels(n) do
							local up = if back then z - zn else zn - z
							if up <= JUMP and not seen[`{n}:{zn}`] then
								seen[`{n}:{zn}`] = { n, zn }
								table.insert(queue, { n, zn })
							end
						end
					end
				end
			end
			return seen
		end
		local out, home = flood(false), flood(true)
		for key, at in out do
			local x, y = X0 + (at[1] % W) * STEP, Y0 + (at[1] // W) * STEP
			if not home[key] then
				expect(`shut in at ({x}, {y}, {at[2]})`).toBe("")
			end
			expect(at[2] < 21).toBe(true) -- (no top of a wall)
		end

		-- the walls alone: from the first courtyard with the gate's passage closed nobody gets out
		local gate = { kind = "box", x = { -12, 12 }, y = { -182, -164 }, z = { 0, 60 } }
		table.insert(geo.collide, gate)
		top = {}
		local start = ((-120 - Y0) // STEP) * W + (0 - X0) // STEP
		local seen: { [string]: boolean } = { [`{start}:0`] = true }
		local queue = { { start, 0 } }
		local head = 1
		local far = false
		while head <= #queue do
			local k, z = queue[head][1], queue[head][2]
			head += 1
			local x, y = X0 + (k % W) * STEP, Y0 + (k // W) * STEP
			far = far or math.abs(x) > 160 or y > 200 or y < -190
			for _, d in { 1, -1, W, -W } do
				local n = k + d
				if n >= 0 and n < W * H and math.abs(n % W - k % W) <= 1 then
					for _, zn in levels(n) do
						if zn - z <= JUMP and not seen[`{n}:{zn}`] then
							seen[`{n}:{zn}`] = true
							table.insert(queue, { n, zn })
						end
					end
				end
			end
		end
		table.remove(geo.collide)
		expect(far).toBe(false)
	end)
end)
