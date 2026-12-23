--!strict
-- W30 (walka-lm): where the pieces outside the impact are allowed (Data/SkillVfx castFx, flight). The pieces themselves
-- (layer, phase, cost, both halves of every skill's files): tests/sgvfx.spec.

local SkillData = require("../src/shared/Data/Skills")
local SkillVfx = require("../src/shared/Data/SkillVfx")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("cast pieces and flights (W30)", function()
	it("cast pieces only on skills whose motion gathers, flights only on projectiles", function()
		for id, entry in SkillVfx do
			local skill = SkillData.get(id)
			if skill then
				if entry.flight then
					local projectile = skill.type == "projectile"
						or (skill.type == "circleTarget" and entry.projectile ~= nil)
					expect({ id, projectile }).toEqual({ id, true })
				end
				-- (2026-12-23: a beam winds up too, Arcane Torrent's motion gathers before the first tick)
				if entry.castFx then
					expect({ id, skill.type ~= "channel" }).toEqual({ id, true })
				end
			end
		end
	end)
end)
