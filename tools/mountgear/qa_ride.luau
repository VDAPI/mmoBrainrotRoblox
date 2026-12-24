--!strict
-- QA of mount gear in motion (tools/mountgear/lux.py): runs the game's Logic/QuadMotion on a mount's own bones (a JSON
-- written by lux.py from art/mounts/dump) and prints, for each sample, every bone's world turn and joint (model axes)
-- plus the saddle's rise, pitch and roll under the rider, so the gear can be skinned and checked without Studio.
--   lune run tools/mountgear/qa_ride.luau <rig.json> <mount> <style> <speed> <warm-up seconds> <samples> <step seconds>

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local NpcPose = require("../../src/shared/Logic/NpcPose")
local QuadMotion = require("../../src/shared/Logic/QuadMotion")
local QuadPose = require("../../src/shared/Logic/QuadPose")
local QuadRigs = require("../../src/shared/Data/QuadRigs")

local mul, transpose, apply = NpcPose.mul, NpcPose.transpose, NpcPose.apply

local raw = serde.decode("json", fs.readFile(process.args[1]))
local speed = assert(tonumber(process.args[4]))
local warm = assert(tonumber(process.args[5]))
local count = assert(tonumber(process.args[6]))
local step = assert(tonumber(process.args[7]))

local bones: { [string]: QuadPose.Bone } = {}
for _, b in raw.bones do
	bones[b.name] = { rest = b.rest, pos = b.pos, parent = b.parent }
end
local rig = assert(
	QuadRigs.find(process.args[2], function(name: string): boolean
		return bones[name] ~= nil
	end),
	"no role map"
)
local skel = assert(QuadPose.skeleton(bones, rig), "no skeleton")
local inst = assert(QuadMotion.new(skel, process.args[3], 7), "no motion")

local order: { string } = {}
local seen: { [string]: boolean } = {}
local function visit(name: string)
	if seen[name] then
		return
	end
	seen[name] = true
	local p = bones[name].parent
	if p and bones[p] then
		visit(p)
	end
	table.insert(order, name)
end
for _, b in raw.bones do
	visit(b.name)
end

local frames = {}
local now, dt = 0, 1 / 60
local due = warm
while #frames < count do
	now += dt
	local posed =
		QuadMotion.step(inst, { now = now, dt = dt, speed = speed, yawRate = 0, combat = false, snap = now <= dt })
	if now >= due - 1e-9 then
		due += step
		local world: { [string]: { number } } = {}
		local at: { [string]: { number } } = {}
		local out = {}
		for _, name in order do
			local bone = bones[name]
			local p = bone.parent
			local pw = if p and world[p] then world[p] else NpcPose.IDENTITY
			local e = posed[name]
			local turn = if e then mul(mul(bone.rest, e.rot), transpose(bone.rest)) else NpcPose.IDENTITY
			local w = mul(pw, turn)
			local pos = bone.pos
			if p and at[p] then
				local q = bones[p].pos
				local d = apply(pw, { bone.pos[1] - q[1], bone.pos[2] - q[2], bone.pos[3] - q[3] })
				pos = { at[p][1] + d[1], at[p][2] + d[2], at[p][3] + d[3] }
			end
			if e and e.offset then
				local s = apply(pw, apply(bone.rest, e.offset))
				pos = { pos[1] + s[1], pos[2] + s[2], pos[3] + s[3] }
			end
			world[name], at[name] = w, pos
			out[name] = { w = w, p = pos }
		end
		local rise, pitch, roll = QuadMotion.saddle(inst, skel.bones[skel.rig.body].pos)
		table.insert(frames, { t = now, bones = out, saddle = { rise, pitch, roll } })
	end
end
print(serde.encode("json", { speed = speed, gait = QuadMotion.gaitOf(inst), frames = frames }))
