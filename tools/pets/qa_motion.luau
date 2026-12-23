--!strict
-- QA of the pets' motion (owner 2026-12-11, tools/pets): runs Logic/PetMotion on a pet's rig dump
-- (tools/anim/rigs/<model>.json) through a scenario and prints, for each sample time, every bone's world turn (model
-- axes) and joint (model frame) as JSON, for tools/pets/qa_render.py to pose the GLB in Blender and render it.
--   lune run tools/pets/qa_motion.luau <model> <scenario> <t1,t2,...> [> out.json]
-- scenarios: stand (still 0), sit (still 30), walk (2.5 studs/s), jog (3.3: a big quad's trot), trot (6), run (16), fly (still, hovering), flyfast
-- (8 studs/s), hop (6 studs/s)

local process = require("@lune/process")
local serde = require("@lune/serde")

local NpcPose = require("../../src/shared/Logic/NpcPose")
local PetMotion = require("../../src/shared/Logic/PetMotion")
local QuadRigFk = require("../../tests/QuadRigFk")

local mul, transpose, apply = NpcPose.mul, NpcPose.transpose, NpcPose.apply

local model = process.args[1]
local scenario = process.args[2] or "stand"
local times: { number } = {}
for _, part in string.split(process.args[3] or "1", ",") do
	table.insert(times, (assert(tonumber(part), part)))
end

local SPEED = { stand = 0, sit = 0, walk = 2.5, jog = 3.3, trot = 6, run = 16, fly = 0, flyfast = 8, hop = 6 }
local dump = QuadRigFk.load(model)
local inst = assert(PetMotion.new(dump.bones, model, 7), "no motion for " .. model)

-- parents first
local order: { string } = {}
local seen: { [string]: boolean } = {}
local function visit(name: string)
	if seen[name] then
		return
	end
	local p = dump.bones[name].parent
	if p and dump.bones[p] then
		visit(p)
	end
	seen[name] = true
	table.insert(order, name)
end
for _, name in dump.names do
	visit(name)
end

local frames = {}
local now = 0
local dt = 1 / 60
local still = if scenario == "sit" then 30 else 0
local k = 1
while k <= #times do
	now += dt
	if SPEED[scenario] == 0 then
		still += dt
	end
	local posed = PetMotion.step(inst, {
		now = now,
		dt = dt,
		speed = tonumber(process.args[4]) or SPEED[scenario] or 0, -- (a small pet trots slower: 4th argument)
		yawRate = 0,
		still = still,
		snap = now <= dt,
	})
	if now >= times[k] - 1e-9 then
		local world: { [string]: { number } } = {}
		local at: { [string]: { number } } = {}
		local out = {}
		for _, name in order do
			local bone = dump.bones[name]
			local p = bone.parent
			local pw = if p and world[p] then world[p] else NpcPose.IDENTITY
			local e = posed[name]
			local rest = bone.rest
			local turn = if e then mul(mul(rest, e.rot), transpose(rest)) else NpcPose.IDENTITY
			local w = mul(pw, turn)
			world[name] = w
			local pos: { number }
			if p and at[p] then
				local d = apply(
					pw,
					{
						bone.pos[1] - dump.bones[p].pos[1],
						bone.pos[2] - dump.bones[p].pos[2],
						bone.pos[3] - dump.bones[p].pos[3],
					}
				)
				pos = { at[p][1] + d[1], at[p][2] + d[2], at[p][3] + d[3] }
			else
				pos = { bone.pos[1], bone.pos[2], bone.pos[3] }
			end
			if e and e.offset then
				local s = apply(pw, apply(rest, e.offset))
				pos = { pos[1] + s[1], pos[2] + s[2], pos[3] + s[3] }
			end
			at[name] = pos
			out[name] = { w = w, p = pos }
		end
		table.insert(frames, { t = times[k], bones = out })
		k += 1
	end
end
print(serde.encode("json", { model = model, scenario = scenario, frames = frames }))
