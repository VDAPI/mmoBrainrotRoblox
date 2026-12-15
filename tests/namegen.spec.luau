--!strict
-- Audit start-R01 "kreator" P4: the creator's rolled names (Logic/NameGen over Data/NamePools) always pass the name
-- rules and vary.

local Config = require("../src/shared/Config")
local NameGen = require("../src/shared/Logic/NameGen")
local NamePools = require("../src/shared/Data/NamePools")
local NameRules = require("../src/shared/Logic/NameRules")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")

T.describe("NameGen", function()
	T.it("every start and ending of a voice joins into a valid name, every whole name is valid", function()
		local bad: { string } = {}
		for voice, starts in NamePools.starts :: any do
			for _, start in starts do
				for _, ending in (NamePools.ends :: any)[voice] do
					local name = NameGen.join(start, ending)
					if not NameRules.validate(name) or #name > Config.CharacterName.MaxLength then
						table.insert(bad, name)
					end
				end
			end
		end
		for _, name in NamePools.whole do
			if not NameRules.validate(name) then
				table.insert(bad, name)
			end
		end
		T.expect(table.concat(bad, ", ")).toBe("")
	end)

	T.it("joins a doubled vowel once", function()
		T.expect(NameGen.join("Ce", "elle")).toBe("Celle")
		T.expect(NameGen.join("Gar", "ric")).toBe("Garric")
	end)

	T.it("rolls valid and varied names", function()
		local rng = Rng.new(7)
		local seen: { [string]: boolean } = {}
		local count = 0
		for _ = 1, 200 do
			local name = NameGen.roll(rng)
			T.expect(name ~= nil and (NameRules.validate(name :: string))).toBe(true)
			if name and not seen[name] then
				seen[name] = true
				count += 1
			end
		end
		T.expect(count > 120).toBe(true)
	end)
end)
