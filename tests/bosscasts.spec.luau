--!strict
-- /boss cast (Logic/BossCasts, Entities/Boss.AdminCast): one id list per boss with every attack, pattern and event.

local BossCasts = require("../src/shared/Logic/BossCasts")
local BossTuning = require("../src/shared/Data/BossTuning")
local Bosses = require("../src/shared/Data/Bosses")
local HazardPatterns = require("../src/shared/Data/HazardPatterns")
local T = require("./Test")

T.describe("Boss casts (/boss cast)", function()
	T.it("list every attack, ambient pattern and phase of every boss once", function()
		for _, def in Bosses.all do
			local kinds: { [string]: string } = {}
			for _, entry in BossCasts.list(def, { "testEvent" }) do
				T.expect(kinds[entry.id]).toBeNil()
				kinds[entry.id] = entry.kind
				if entry.kind == "ambient" or entry.kind == "far" or entry.kind == "shield" then
					T.expect(HazardPatterns.get(entry.id) ~= nil).toBe(true)
				end
			end
			for _, attack in def.attacks do
				T.expect(kinds[attack.id]).toBe("attack")
			end
			local patterns = (BossTuning.patterns :: any)[def.id]
			for _, entry in patterns.ambient or {} do
				T.expect(kinds[entry.pattern]).toBe("ambient")
			end
			T.expect(kinds.testEvent).toBe("event")
			T.expect(kinds[`phase{#def.phases + 1}`]).toBe("phase")
			T.expect(kinds.fury).toBe(if def.world then nil else "fury")
		end
	end)
end)
