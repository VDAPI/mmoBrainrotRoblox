--!strict
-- D1 (2026-12-22): the camera of a pet's preview (Logic/PetFrame) on every pet's rig dump, posed by its motion as
-- Anim/PetActor does it (standing still from the start: it sits, a flyer beats its wings): the pet is big, and stays in
-- the frame from every side the player turns it to.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local PetFrame = require("../src/shared/Logic/PetFrame")
local PetMotion = require("../src/shared/Logic/PetMotion")
local PetRigs = require("../src/shared/Data/PetRigs")
local PreviewOrbit = require("../src/shared/Logic/PreviewOrbit")
local QuadRigFk = require("./QuadRigFk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Vec = { number }
local FOV = math.rad(40)

local function sub(a: Vec, b: Vec): Vec
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end
local function dot(a: Vec, b: Vec): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end
local function turned(v: Vec, a: number): Vec
	local s, c = math.sin(a), math.cos(a)
	return { v[1] * c + v[3] * s, v[2], -v[1] * s + v[3] * c }
end

-- Where a point shows (-1..1 across and up the frame) from the starting view.
local function project(p: Vec, target: Vec, distance: number, aspect: number): (number, number)
	local s = PreviewOrbit.new(PreviewOrbit.THREE_QUARTER, PreviewOrbit.PITCH)
	local ex, ey, ez = PreviewOrbit.eye(s, distance)
	local d = distance
	local fwd: Vec = { -ex / d, -ey / d, -ez / d }
	local flat = math.sqrt(fwd[1] ^ 2 + fwd[3] ^ 2)
	local right: Vec = { -fwd[3] / flat, 0, fwd[1] / flat }
	local up: Vec = { -fwd[1] * fwd[2] / flat, flat, -fwd[3] * fwd[2] / flat }
	local v = sub(p, { target[1] + ex, target[2] + ey, target[3] + ez })
	local depth = dot(v, fwd)
	local t = math.tan(FOV / 2)
	return dot(v, right) / (depth * t * aspect), dot(v, up) / (depth * t)
end

type Subject = { pet: PetFrame.Pet, frames: { { [string]: Vec } } }

-- A pet through 12 seconds in one place: the points of its bones (joints and tips of the bones), ten a second.
local function subject(model: string): Subject
	local scale = assert(PetRigs.get(model)).scale
	local dump = QuadRigFk.load(model, scale)
	local raw = serde.decode("json", fs.readFile(`tools/anim/rigs/{model}.json`))
	local tails: { [string]: Vec } = {}
	local low, high = math.huge, -math.huge
	for _, b in raw.bones do
		tails[b.name] =
			{ (b.tail[1] - b.head[1]) * scale, (b.tail[2] - b.head[2]) * scale, (b.tail[3] - b.head[3]) * scale }
		low = math.min(low, b.head[3] * scale, b.tail[3] * scale)
		high = math.max(high, b.head[3] * scale, b.tail[3] * scale)
	end
	local size = { raw.size[1] * scale, raw.size[2] * scale, raw.size[3] * scale }
	local motion = assert(PetMotion.new(dump.bones, model, 3, scale))
	local frames = {}
	for i = 1, 720 do
		local now = i / 60
		local posed =
			PetMotion.step(motion, { now = now, dt = 1 / 60, speed = 0, yawRate = 0, still = now, snap = i == 1 })
		if i % 6 == 1 then
			local at: { [string]: Vec } = {}
			for name in dump.bones do
				local p = assert(PetMotion.jointAt(motion, posed, name))
				at[name] = p
				-- the ends of the tail and the wings: on along the line from the bone before
				local parent = dump.bones[name].parent
				if parent and (string.find(name, "Tail") or string.find(name, "Wing")) then
					local d = sub(p, assert(PetMotion.jointAt(motion, posed, parent)))
					local k = math.sqrt(dot(tails[name], tails[name]) / math.max(dot(d, d), 1e-6))
					at[name .. "Tip"] = { p[1] + d[1] * k, p[2] + d[2] * k, p[3] + d[3] * k }
				end
			end
			table.insert(frames, at)
		end
	end
	local first = frames[1][PetFrame.HEAD]
	return {
		pet = {
			size = size,
			middle = { 0, size[2] / 2, (low + high) / 2 },
			head = first,
			headRest = first,
		},
		frames = frames,
	}
end

describe("PetFrame", function()
	for _, model in PetRigs.models() do
		local s = subject(model)
		it(`{model}: big in the wardrobe's preview and whole from every side`, function()
			local aspect = 330 / 370
			local target, distance = PetFrame.aim(s.pet, "whole", FOV, aspect)
			local widest, tallest = 0, 0
			for turn = 0, 11 do
				local left, right, low, high = 1, -1, 1, -1
				for _, frame in s.frames do
					for name, p in frame do
						local q = turned(sub(p, target), turn * math.pi / 6)
						local x, y = project({ q[1], q[2], q[3] }, { 0, 0, 0 }, distance, aspect)
						if math.abs(x) > 1 or math.abs(y) > 1 then
							error(`{name} out of the frame at {turn * 30} degrees: {x}, {y}`)
						end
						left, right = math.min(left, x), math.max(right, x)
						low, high = math.min(low, y), math.max(high, y)
					end
				end
				widest, tallest = math.max(widest, (right - left) / 2), math.max(tallest, (high - low) / 2)
			end
			-- about 60% of the frame, one way or the other (the skin reaches past the bones)
			expect(math.max(widest, tallest) > 0.5).toBe(true)
		end)
		it(`{model}: the bust shows its face, close`, function()
			local lids = { "LidL", "LidR" }
			for _, frame in s.frames do
				local pet = table.clone(s.pet)
				pet.head = frame[PetFrame.HEAD]
				local target, distance = PetFrame.aim(pet, "bust", FOV, 1)
				local _, whole = PetFrame.aim(pet, "whole", FOV, 1)
				expect(distance <= whole).toBe(true)
				for _, name in lids do
					local x, y = project(frame[name], target, distance, 1)
					expect(math.abs(x) < 0.7 and math.abs(y) < 0.7).toBe(true)
				end
			end
		end)
	end
end)
