--!strict
-- The Lava Citadel in Ashen (ashen_lavacitadel, a party ground): four files of one art at one origin
-- (art/zespol/swiat/cytadela-lawy, WPISY.md), read off their generated data, so it holds before they are placed too.
-- Points in the art's frame (Blender studs, the gate at -y, the courtyards at 0).

local ModelFloor = require("./ModelFloor")
local ModelWalk = require("./ModelWalk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local PARTS: { any } = {
	require("../src/shared/Data/WorldModels/Models/world_lava_citadel_gate_01"),
	require("../src/shared/Data/WorldModels/Models/world_lava_citadel_yard_01"),
	require("../src/shared/Data/WorldModels/Models/world_lava_citadel_forge_01"),
	require("../src/shared/Data/WorldModels/Models/world_lava_citadel_keep_01"),
}

-- the open rounds of the three courtyards (x, y, r; WPISY.md) and the Elite's place (x, y, r, level)
local YARDS = { { 0, -121, 32 }, { 0, -37, 36 }, { 0, 47, 34 } }
local ELITE = { 0, 129, 25, 7 }
-- the gate and the ways through the walls between the courtyards (x, y, half width, half depth)
local WAYS = { { 0, -173, 11, 12 }, { 0, -80, 14, 8 }, { -85, -80, 9, 8 }, { 0, 7, 14, 8 }, { 84.5, 7, 9, 8 } }
-- the level gratings over the lava (x0, x1, y0, y1), each at least 16 wide
local GRATES = {
	{ -20, 20, -97, -86 },
	{ 49, 57, -126, -110 },
	{ -54, -46, -31, -15 },
	{ -54, -46, -65, -49 },
	{ 54, 62, -31, -15 },
	{ 51, 56, -72, -62 }, -- (aslant)
	{ -66, -58, 42, 58 },
	{ 58, 66, 42, 58 },
	{ -66, -58, 88, 104 },
	{ 58, 66, 88, 104 },
}

local span = ModelFloor.span

describe("World models: the Lava Citadel", function()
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

	it("keeps every file inside one import's budget and its lights few", function()
		local lights = 0
		for _, part in PARTS do
			expect(part.tris <= 24000 and part.meshMax == nil or part.meshMax <= 20000).toBe(true)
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
	end)

	it(
		"leads from the road through the gate and the three courtyards up the stair to the Elite, 16 studs wide",
		function()
			for _, x in { -8, -4, 4, 8 } do
				expect(walk({
					{ x, -216, 0 },
					{ x, -160, 0 },
					{ x, -80, 0 },
					{ x, -56, 0 },
					{ x, -36, 0 },
					{ x, -16, 0 },
					{ x, 7, 0 },
					{ x, 82, 0 },
					{ x, 100, 7 },
					{ x, 145, 7 },
				})).toBeNil()
			end
		end
	)

	it("leads round through the side gaps, over the gratings and up both side ramps", function()
		expect(walk({
			{ -30, -108, 0 },
			{ -58, -104, 0 },
			{ -84, -90, 0 },
			{ -84, -66, 0 },
			{ -78, -57.5, 0 },
			{ -30, -57.5, 0 },
		})).toBeNil()
		expect(walk({
			{ 30, -23, 0 },
			{ 67, -23, 0 },
			{ 68, -8, 0 },
			{ 84, -5, 0 },
			{ 84, 24, 0 },
			{ 84, 50, 0 },
			{ 40, 50, 0 },
		})).toBeNil()
		for _, s in { -1, 1 } do
			for _, d in { -4, 0, 4 } do
				expect(walk({
					{ s * 40, 70, 0 },
					{ s * 50, 108, 0 },
					{ s * 51, 129 + d, 0 },
					{ s * 28, 129 + d, 7 },
					{ 0, 129 + d, 7 },
				})).toBeNil()
			end
		end
	end)

	it("keeps the courtyards, the ways between them, the gratings and the Elite's place free", function()
		for i, r in YARDS do
			for x = -r[3], r[3], 2 do
				for y = -r[3], r[3], 2 do
					if x * x + y * y <= r[3] ^ 2 then
						local free = blocked(r[1] + x, r[2] + y, 0.9, 0) == nil
						expect(`yard {i} ({r[1] + x}, {r[2] + y}) {free}`).toBe(
							`yard {i} ({r[1] + x}, {r[2] + y}) true`
						)
					end
				end
			end
		end
		for _, w in WAYS do
			for d = -w[3], w[3] do
				for y = w[2] - w[4], w[2] + w[4], 2 do
					local free = blocked(w[1] + d, y, 0.9, 0) == nil
					expect(`way ({w[1] + d}, {y}) {free}`).toBe(`way ({w[1] + d}, {y}) true`)
				end
			end
		end
		for _, g in GRATES do
			for x = g[1], g[2] do
				for y = g[3], g[4] do
					expect(`grate ({x}, {y}) {blocked(x, y, 0, 0) == nil}`).toBe(`grate ({x}, {y}) true`)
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
