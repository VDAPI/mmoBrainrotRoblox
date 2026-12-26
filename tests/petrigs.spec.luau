--!strict
-- Owner 2026-12-11 (pets remade in Blender, tools/pets): every skinned pet's rig (Data/PetRigs) on its rig dump
-- (tools/anim/rigs/<model>.json, written by tools/pets/build.py: every bone's head and tail, the feet at y = 0) and its
-- motion (Logic/PetMotion) through the dump's forward kinematics: the bones it needs, the lids' axes, nothing through
-- the ground (bone tips included: a tail or a toe), no pop between frames, the sit, wingbeats, hops, orbiting crystals.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Cosmetics = require("../src/shared/Data/Cosmetics")
local NpcPose = require("../src/shared/Logic/NpcPose")
local PetMesh = require("../src/shared/Logic/PetMesh")
local PetMotion = require("../src/shared/Logic/PetMotion")
local PetRigs = require("../src/shared/Data/PetRigs")
local QuadPose = require("../src/shared/Logic/QuadPose")
local QuadRigFk = require("./QuadRigFk")
local T = require("./Test")

type Vec = { number }
type Mat = { number }
local mul, transpose, apply = NpcPose.mul, NpcPose.transpose, NpcPose.apply
local DT = 1 / 60

type Rig = {
	dump: QuadRigFk.Dump,
	tails: { [string]: Vec }, -- every bone's tail from its head (model frame, rest)
	leaves: { string }, -- the bones nothing hangs from (their tips are the pet's ends: toes, tail tip, ear tips)
}

local cache: { [string]: Rig } = {}
local function rigOf(model: string): Rig
	local done = cache[model]
	if done then
		return done
	end
	local raw = serde.decode("json", fs.readFile(`tools/anim/rigs/{model}.json`))
	-- at the size it stands in the game (D1: Data/PetRigs `scale`)
	local k = assert(PetRigs.get(model)).scale
	local tails: { [string]: Vec } = {}
	local parentOf: { [string]: boolean } = {}
	for _, b in raw.bones do
		tails[b.name] = { (b.tail[1] - b.head[1]) * k, (b.tail[2] - b.head[2]) * k, (b.tail[3] - b.head[3]) * k }
		if b.parent then
			parentOf[b.parent] = true
		end
	end
	local leaves: { string } = {}
	for _, b in raw.bones do
		if not parentOf[b.name] and b.name ~= "PetRoot" then
			table.insert(leaves, b.name)
		end
	end
	local rig = { dump = QuadRigFk.load(model, k), tails = tails, leaves = leaves }
	cache[model] = rig
	return rig
end

-- Every joint (model frame) of a posed frame and the tips of the leaves.
local function joints(rig: Rig, posed: QuadPose.Posed): ({ [string]: Vec }, { [string]: Vec })
	local dump = rig.dump
	local world: { [string]: Mat } = {}
	local at: { [string]: Vec } = {}
	local function place(name: string)
		if at[name] then
			return
		end
		local bone = dump.bones[name]
		local p = bone.parent
		if p and dump.bones[p] then
			place(p)
		end
		local pw = if p and world[p] then world[p] else NpcPose.IDENTITY
		local e = posed[name]
		local rest = bone.rest
		-- Transform = rest^-1 * turn * rest
		local turn = if e then mul(mul(rest, e.rot), transpose(rest)) else NpcPose.IDENTITY
		world[name] = mul(pw, turn)
		local pos: Vec
		if p and at[p] then
			local pp = dump.bones[p].pos
			local d = apply(pw, { bone.pos[1] - pp[1], bone.pos[2] - pp[2], bone.pos[3] - pp[3] })
			pos = { at[p][1] + d[1], at[p][2] + d[2], at[p][3] + d[3] }
		else
			pos = { bone.pos[1], bone.pos[2], bone.pos[3] }
		end
		if e and e.offset then
			local s = apply(pw, apply(rest, e.offset))
			pos = { pos[1] + s[1], pos[2] + s[2], pos[3] + s[3] }
		end
		at[name] = pos
	end
	for _, name in dump.names do
		place(name)
	end
	local tips: { [string]: Vec } = {}
	for _, name in rig.leaves do
		local d = apply(world[name], rig.tails[name])
		tips[name] = { at[name][1] + d[1], at[name][2] + d[2], at[name][3] + d[3] }
	end
	return at, tips
end

-- The lowest point of a frame (joints and leaf tips, the root left out) and what it is.
local function lowest(rig: Rig, posed: QuadPose.Posed): (number, string)
	local at, tips = joints(rig, posed)
	local low, what = math.huge, ""
	for name, p in at do
		if name ~= "PetRoot" and p[2] < low then
			low, what = p[2], name
		end
	end
	for name, p in tips do
		if p[2] < low then
			low, what = p[2], name .. " tip"
		end
	end
	return low, what
end

-- Steps the motion on from where it is (the clock goes on), `still` counting from this call.
local function run(
	inst: PetMotion.Instance,
	seconds: number,
	speed: number,
	still: boolean,
	each: ((QuadPose.Posed) -> ())?,
	dt: number?
): QuadPose.Posed
	local step = dt or DT
	local now, stood = inst.lastNow, 0
	local first = now == 0
	local posed: QuadPose.Posed = {}
	for i = 1, math.floor(seconds / step + 0.5) do
		now += step
		if still then
			stood += step
		end
		posed = PetMotion.step(inst, {
			now = now,
			dt = step,
			speed = speed,
			yawRate = 0,
			still = stood,
			snap = first and i == 1,
		})
		if each then
			each(posed)
		end
	end
	return posed
end

local function hasNaN(posed: QuadPose.Posed): boolean
	for _, e in posed do
		for _, v in e.rot do
			if v ~= v then
				return true
			end
		end
		for _, v in e.offset or {} do
			if v ~= v then
				return true
			end
		end
	end
	return false
end

local function angleBetween(a: Mat, b: Mat): number
	local m = mul(transpose(a), b)
	return math.acos(math.clamp((m[1] + m[5] + m[9] - 1) / 2, -1, 1))
end

local function walks(rig: PetRigs.Rig): boolean
	return rig.kind == "quad" or rig.kind == "frog"
end

local function makeMotion(model: string, seed: number): PetMotion.Instance
	return assert(PetMotion.new(rigOf(model).dump.bones, model, seed, assert(PetRigs.get(model)).scale))
end

T.describe("Pets: every pet has a skinned rig", function()
	T.it("each pet of Data/Cosmetics looks for a model with a rig and its rig dump (the snow fox its own)", function()
		local seen = 0
		for _, def in Cosmetics.list do
			if def.kind == "pet" then
				local model = PetMesh.model(def.id)
				T.expect(PetRigs.get(model) ~= nil).toBe(true)
				T.expect(fs.isFile(`tools/anim/rigs/{model}.json`)).toBe(true)
				seen += 1
			end
		end
		T.expect(seen >= 8).toBe(true)
		T.expect(PetMesh.model("pet_s1_snowfox")).toBe("pet_snowfox")
	end)
end)

for _, model in PetRigs.models() do
	local def = assert(PetRigs.get(model))
	T.describe(`Pets: {model} ({def.kind})`, function()
		local rig = rigOf(model)
		T.it("the motion finds every bone it needs", function()
			T.expect(PetMotion.new(rig.dump.bones, model, 1) ~= nil).toBe(true)
		end)
		T.it("the lids turn about the lid bones (their head to tail in the dump)", function()
			for side, axis in { L = def.lids.L, R = def.lids.R } do
				local d = rig.tails["Lid" .. side]
				local n = math.sqrt(d[1] * d[1] + d[2] * d[2] + d[3] * d[3])
				for i = 1, 3 do
					T.expect(axis[i]).toBeNear(d[i] / n, 0.01)
				end
			end
		end)
		local breath = def.breath
		if breath then
			T.it("its breath leaves from the front of its head, near the bone's end, in puffs far apart", function()
				local tail = rig.tails[breath.bone]
				T.expect(tail ~= nil).toBe(true)
				T.expect(breath.at[1]).toBe(0)
				for i = 2, 3 do
					T.expect(breath.at[i]).toBeNear(tail[i] / def.scale, 0.1)
				end
				T.expect(breath.toward[3] < 0).toBe(true)
				T.expect(breath.low < breath.count and breath.count <= 8).toBe(true)
				T.expect(breath.life[2] < breath.every).toBe(true)
			end)
		end
		T.it("the limb tips it keeps out of the ground are the dump's bone tips", function()
			for _, g in def.ground or {} do
				for i = 1, 3 do
					T.expect(g.tip[i] * def.scale).toBeNear(rig.tails[g.chain[#g.chain]][i], 0.002 * def.scale)
				end
			end
		end)
		T.it("at rest it stands on the ground (the dump's feet at y = 0)", function()
			local low = lowest(rig, {})
			T.expect(low).toBeBetween(0, 0.06 * def.scale)
		end)
		T.it("a blink closes both lids and opens them again", function()
			local m = makeMotion(model, 11)
			local shut, open = 0, math.huge
			run(m, 8, 0, false, function(posed)
				for _, lid in { posed.LidL, posed.LidR } do
					local a = angleBetween(NpcPose.IDENTITY, lid.rot)
					shut = math.max(shut, a)
					open = math.min(open, a)
				end
			end)
			T.expect(shut > math.rad(100)).toBe(true)
			T.expect(open < math.rad(2)).toBe(true)
		end)
		T.it("the same seed moves the same", function()
			local pa = run(makeMotion(model, 5), 3, 3, false)
			local pb = run(makeMotion(model, 5), 3, 3, false)
			for name, e in pa do
				for i = 1, 9 do
					T.expect(e.rot[i]).toBeNear(pb[name].rot[i], 1e-9)
				end
			end
		end)
		-- standing 12 s takes a quad through its sit; the paws of a gait roll a little into the ground (about 0.05 L)
		local paces = if walks(def) then { 0, 2.5, 6, 16, 40 } else { 0, 8, 30 }
		for _, pace in paces do
			T.it(`at {pace} studs/s: no NaN{if walks(def) then ", nothing through the ground" else ""}`, function()
				local m = makeMotion(model, 3)
				local low, what = math.huge, ""
				local bad = false
				run(m, if pace == 0 then 12 else 4, pace, pace == 0, function(posed)
					bad = bad or hasNaN(posed)
					local l, w = lowest(rig, posed)
					if l < low then
						low, what = l, w
					end
				end)
				T.expect(bad).toBe(false)
				-- a flyer hangs in the air (the client hovers it)
				if walks(def) and low / m.unit <= -0.07 then
					error(`{what} goes {string.format("%.3f", -low)} studs into the ground`)
				end
			end)
		end
		T.it("no pop: twice the frame rate halves the largest turn of every bone between frames", function()
			local function deltas(dt: number): { [string]: number }
				local m = makeMotion(model, 8)
				local last: QuadPose.Posed? = nil
				local most: { [string]: number } = {}
				local function track(posed: QuadPose.Posed)
					local prev = last
					if prev then
						for name, e in posed do
							local p = prev[name]
							local a = if p then angleBetween(p.rot, e.rot) else 0
							most[name] = math.max(most[name] or 0, a)
						end
					end
					last = posed
				end
				-- standing (a quad sits), off at a walk, a run, a sudden stop
				run(m, 9, 0, true, track, dt)
				run(m, 2, 3, false, track, dt)
				run(m, 2, 12, false, track, dt)
				run(m, 3, 0, true, track, dt)
				return most
			end
			local at60, at120 = deltas(1 / 60), deltas(1 / 120)
			for name, a in at60 do
				local b = at120[name] or 0
				if b > 0.75 * a + 0.01 then
					error(`{name} jumps {string.format("%.1f", math.deg(b))} deg in a frame at 120 fps`)
				end
			end
		end)
	end)
end

-- D1 (2026-12-22): the pets grew (Data/PetRigs `scale`), nothing else about them did.
T.describe("Pets: their size in the game", function()
	T.it("each stands as tall as the plan says, never over the owner's waist but for ears and wings", function()
		local want = {
			pet_fox = 1.5,
			pet_snowfox = 1.5,
			pet_hound = 1.5,
			pet_owl = 1.5,
			pet_nightowl = 1.5,
			pet_wisp = 1.5,
			pet_wraith = 1.5,
			pet_cat = 1.4,
			pet_dragon = 1.75,
			pet_drake = 1.75,
			pet_frog = 1.2,
		}
		for _, model in PetRigs.models() do
			local scale = assert(PetRigs.get(model)).scale
			if want[model] then
				T.expect({ model, scale }).toEqual({ model, want[model] })
			end
			local raw = serde.decode("json", fs.readFile(`tools/anim/rigs/{model}.json`))
			T.expect(raw.size[2] * scale <= 2.6).toBe(true)
		end
	end)

	T.it("the motion of the grown pet is the model's own, scaled: the same turns at the same leg lengths", function()
		for _, model in PetRigs.models() do
			local scale = assert(PetRigs.get(model)).scale
			-- (a flyer leans by studs per second, so it is compared in one place)
			local pace = if walks(assert(PetRigs.get(model))) then 4 else 0
			local big = run(makeMotion(model, 5), 3, pace * scale, false)
			local small = run(assert(PetMotion.new(QuadRigFk.load(model).bones, model, 5)), 3, pace, false)
			for name, e in small do
				for i = 1, 9 do
					T.expect(big[name].rot[i]).toBeNear(e.rot[i], 1e-4)
				end
				local o, p = e.offset, big[name].offset
				if o and p then
					for i = 1, 3 do
						T.expect(p[i]).toBeNear(o[i] * scale, 1e-4)
					end
				end
			end
		end
	end)

	T.it("a quad's room takes in its whole length: its gap to the owner stays a small pet's", function()
		for _, model in PetRigs.models() do
			local rig = PetRigs.get(model) :: PetRigs.Rig
			if rig.kind == "quad" then
				local file = fs.readFile(`tools/anim/rigs/{model}.json`)
				local length = serde.decode("json", file).size[3] * rig.scale
				T.expect(length / (rig.room or rig.scale) <= 2.6).toBe(true)
			end
		end
	end)

	T.it("a walking quad's planted feet do not slide: they go back at the ground speed", function()
		for _, model in { "pet_fox", "pet_hound", "pet_cat", "pet_wolf_ice", "pet_pup_snow" } do
			local rig = rigOf(model)
			local m = makeMotion(model, 3)
			run(m, 2, 3, false)
			local last: number? = nil
			local back: { number } = {}
			run(m, 2, 3, false, function(posed)
				local z = (joints(rig, posed)).PawL[3]
				local was = last
				if was and z > was then -- going back: on the ground
					table.insert(back, (z - was) / DT)
				end
				last = z
			end)
			table.sort(back)
			T.expect(#back > 30).toBe(true)
			-- (the joint rolls over the planted paw, so it goes a little slower than the paw)
			T.expect(back[#back // 2 + 1]).toBeBetween(2.4, 3.6)
		end
	end)
end)

T.describe("Pets: what the motions do", function()
	T.it("a quad sits after standing: hips low, paws flat, tail along the ground; it gets up when it moves", function()
		for _, model in
			{
				"pet_fox",
				"pet_snowfox",
				"pet_hound",
				"pet_cat",
				"pet_wolf_ice",
				"pet_wolf_dusk",
				"pet_pup_snow",
				"pet_pup_wolf",
			}
		do
			local rig = rigOf(model)
			local m = makeMotion(model, 9)
			local stand = joints(rig, run(makeMotion(model, 9), 1, 0, false))
			local sat, tips = joints(rig, run(m, 12, 0, true))
			local L = m.unit
			T.expect(m.sit).toBe(1)
			T.expect((stand.Hips[2] - sat.Hips[2]) / L > 0.25).toBe(true)
			for _, paw in { "PawL", "PawR", "FootL", "FootR" } do
				local restTip = rig.dump.bones[paw].pos[2] + rig.tails[paw][2]
				T.expect(math.abs(tips[paw][2] - restTip) / L < 0.03).toBe(true)
			end
			T.expect(tips.Tail5[2] >= 0).toBe(true)
			T.expect(tips.Tail5[2] / L < 0.35).toBe(true)
			local posed = run(m, 1, 4, false)
			T.expect(m.sit).toBe(0)
			T.expect(hasNaN(posed)).toBe(false)
		end
	end)

	-- postac.pet_kot 2026-12-26: the code of the witch's cat came before its import
	T.it("the first cat, while it is still imported, keeps its own motion; the witch's cat has the new one", function()
		local k = assert(PetRigs.get("pet_cat")).scale
		for _, scale in { 1, k } do
			local new = assert(PetMotion.new(QuadRigFk.load("pet_cat", scale).bones, "pet_cat", 5, scale))
			local old = assert(PetMotion.new(QuadRigFk.load("pet_cat_first", scale).bones, "pet_cat", 5, scale))
			T.expect(new.rig).toBe(PetRigs.get("pet_cat"))
			T.expect(new.rig.style).toBe("housecat")
			T.expect(old.rig.style).toBe("canine")
		end
		local dump = QuadRigFk.load("pet_cat_first", k)
		local m = assert(PetMotion.new(dump.bones, "pet_cat", 9, k))
		run(m, 8, 0, true, function(posed) -- it sits down: no joint of the tail in the ground
			for i = 2, 5 do
				local at = assert(PetMotion.jointAt(m, posed, "Tail" .. i))
				T.expect(at[2] > 0).toBe(true)
			end
		end)
		T.expect(m.sit).toBe(1)
	end)

	-- postac.pet_ogar 2026-12-26: likewise the tracker's hound, whose tail is carried low
	T.it(
		"the first hound, while it is still imported, keeps its own motion; the tracker's hound has the new one",
		function()
			local k = assert(PetRigs.get("pet_hound")).scale
			for _, scale in { 1, k } do
				local new = assert(PetMotion.new(QuadRigFk.load("pet_hound", scale).bones, "pet_hound", 5, scale))
				local old = assert(PetMotion.new(QuadRigFk.load("pet_hound_first", scale).bones, "pet_hound", 5, scale))
				T.expect(new.rig).toBe(PetRigs.get("pet_hound"))
				T.expect(new.rig.style).toBe("hound")
				T.expect(old.rig.style).toBe("canine")
			end
			local m = assert(PetMotion.new(QuadRigFk.load("pet_hound_first", k).bones, "pet_hound", 9, k))
			run(m, 8, 0, true, function(posed) -- it sits down: no joint of the tail in the ground
				for i = 2, 5 do
					local at = assert(PetMotion.jointAt(m, posed, "Tail" .. i))
					T.expect(at[2] > 0).toBe(true)
				end
			end)
			T.expect(m.sit).toBe(1)
		end
	)

	T.it("the hound carries its tail under the player's line of sight (35 degrees) in a run", function()
		local rig = rigOf("pet_hound")
		local m = makeMotion("pet_hound", 3)
		run(m, 2, 16, false)
		run(m, 1, 16, false, function(posed)
			local at, tips = joints(rig, posed)
			local up, back = tips.Tail5[2] - at.Tail1[2], tips.Tail5[3] - at.Tail1[3]
			T.expect(math.deg(math.atan2(up, back)) < 32).toBe(true)
		end)
	end)

	T.it("the hound's hanging ears fly back and out in a run and hang still when it stands", function()
		local rig = rigOf("pet_hound")
		local function tip(speed: number): (number, number)
			local m = makeMotion("pet_hound", 3)
			local far, out = -math.huge, -math.huge
			run(m, 2, speed, false)
			run(m, 1, speed, false, function(posed)
				local at, tips = joints(rig, posed)
				far = math.max(far, (tips.EarR[3] - at.EarR[3]) / m.unit)
				out = math.max(out, (tips.EarR[1] - at.EarR[1]) / m.unit)
			end)
			return far, out
		end
		local restBack, restOut = tip(0)
		local back, out = tip(16)
		T.expect(back - restBack > 0.2).toBe(true)
		T.expect(out - restOut > 0.1).toBe(true)
	end)

	T.it("the owls and the dragon beat their wings up and down", function()
		for model, wing in
			{ pet_owl = "Wing2R", pet_nightowl = "Wing2R", pet_dragon = "WingA2R", pet_drake = "WingA2R" }
		do
			local rig = rigOf(model)
			local m = makeMotion(model, 4)
			local hi, lo = -math.huge, math.huge
			run(m, 2, 0, false, function(posed)
				local y = (joints(rig, posed))[wing][2]
				hi = math.max(hi, y)
				lo = math.min(lo, y)
			end)
			T.expect((hi - lo) / m.unit > 0.15).toBe(true)
		end
	end)

	T.it("the frog pushes off with its feet on the ground, throws its legs back, lands and sits still", function()
		local rig = rigOf("pet_frog")
		local m = makeMotion("pet_frog", 2)
		local rest = rig.dump.bones
		local restToe = rest.ToesL.pos[2] + rig.tails.ToesL[2]
		-- a hop starts on the first step on the move: an eighth of a hop on, the body rises over feet still down
		local early = run(m, 0.05, 6, false)
		local at, tips = joints(rig, early)
		T.expect(at.Hips[2] > rest.Hips.pos[2]).toBe(true)
		T.expect(tips.ToesL[2] - restToe).toBeBetween(-0.012 * 1.3 * m.scale, 0.03 * m.scale)
		-- in the air: up, the toes well behind the hips
		local top, back = -math.huge, -math.huge
		run(m, 0.6, 6, false, function(posed)
			local j, t = joints(rig, posed)
			top = math.max(top, j.Hips[2] - rest.Hips.pos[2])
			back = math.max(back, t.ToesL[3] - j.Hips[3])
		end)
		T.expect(top / m.unit > 0.2).toBe(true)
		T.expect(back / m.unit > 0.5).toBe(true)
		-- it stops: the hop under way lands, then it sits at rest height
		local posed = run(m, 1.5, 0, true)
		T.expect((joints(rig, posed)).Hips[2]).toBeNear(rest.Hips.pos[2], 1e-6)
		T.expect(m.air).toBe(-1)
	end)

	T.it("the wisps' crystals orbit round their bodies", function()
		for _, model in { "pet_wisp", "pet_wraith" } do
			local rig = rigOf(model)
			local m = makeMotion(model, 6)
			local first: number? = nil
			local turned = 0
			run(m, 3, 0, false, function(posed)
				local at, tips = joints(rig, posed)
				local a = math.atan2(tips.Mote1[1] - at.Mote1[1], tips.Mote1[3] - at.Mote1[3])
				if first then
					turned = math.max(turned, math.abs((a - first + math.pi) % (2 * math.pi) - math.pi))
				else
					first = a
				end
			end)
			T.expect(turned > 1).toBe(true)
		end
	end)
end)
