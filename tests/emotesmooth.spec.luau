--!strict
-- 2026-12-12 (owner: the emotes looked bad): smooth motions (Data/SkillMotions `smooth`, Logic/SkillPose) pass through
-- every key, never jump between two frames, and a held emote repeats without a hitch at its loop seam.

local Emotes = require("../src/shared/Data/Emotes")
local SkillPose = require("../src/shared/Logic/SkillPose")
local T = require("./Test")

local FPS = 60
local MAX_STEP = 40 -- degrees one joint may turn between two frames at 60 fps (a snap or a hop is the fastest)

local function close(a: { number }, b: { number }): boolean
	for i = 1, math.max(#a, #b) do
		if math.abs((a[i] or 0) - (b[i] or 0)) > 1e-3 then
			return false
		end
	end
	return true
end

T.describe("Emotes: smooth motions (2026-12-12)", function()
	T.it("every emote is smooth and passes through its keys", function()
		for _, emote in Emotes.list do
			local m = emote.motion
			T.expect({ emote.id, m.smooth }).toEqual({ emote.id, true })
			for i, key in m.keys do
				if i > 1 then
					local pose = SkillPose.sample(m, key.t)
					for joint, value in key.pose do
						T.expect({ emote.id, i, joint, close(pose[joint], value) })
							.toEqual({ emote.id, i, joint, true })
					end
				end
			end
		end
	end)

	T.it("no joint jumps between two frames, loops included", function()
		local problems: { string } = {}
		for _, emote in Emotes.list do
			local m = emote.motion
			local loopUntil = if m.loop then m.loop.to + 2 * (m.loop.to - m.loop.from) else nil
			local last = SkillPose.sample(m, 0, { loopUntil = loopUntil })
			local t = 0
			local stop = SkillPose.duration(m, loopUntil)
			while t < stop do
				t += 1 / FPS
				local pose = SkillPose.sample(m, t, { loopUntil = loopUntil })
				for joint, value in pose do
					local before = last[joint] or {}
					for c = 1, math.min(3, #value) do
						local step = math.abs(value[c] - (before[c] or 0))
						if step > MAX_STEP then
							table.insert(
								problems,
								`{emote.id} {joint}[{c}] {math.floor(step)}° at {math.floor(t * 100) / 100}`
							)
						end
					end
				end
				last = pose
			end
		end
		T.expect(problems).toEqual({})
	end)

	T.it("a loop starts and ends on the same pose", function()
		for _, emote in Emotes.list do
			local loop = emote.motion.loop
			if loop then
				local a = SkillPose.sample(emote.motion, loop.from)
				local b = SkillPose.sample(emote.motion, loop.to)
				for joint, value in a do
					T.expect({ emote.id, joint, close(value, b[joint]) }).toEqual({ emote.id, joint, true })
				end
			end
		end
	end)

	T.it("a motion without `smooth` samples as before (eased keys)", function()
		local motion: any = {
			keys = { { t = 1, pose = { waist = { 10, 0, 0 } } }, { t = 2, pose = { waist = { 30, 0, 0 } } } },
			recover = 0.5,
		}
		local half = SkillPose.sample(motion, 1.5)
		T.expect(math.abs(half.waist[1] - 20) < 1e-6).toBe(true)
		local quarter = SkillPose.sample(motion, 1.25)
		T.expect(math.abs(quarter.waist[1] - (10 + 20 * 0.15625)) < 1e-6).toBe(true)
	end)
end)
