--!strict
-- Rolled character names (audit start-R01 "kreator", P4): a start and an ending of one voice from Data/NamePools
-- (sometimes a whole ready name), checked against Logic/NameRules. Pure: the server rolls with Logic/Rng and asks
-- NameService whether the name is free (CharacterService "SuggestName").

local NamePools = require("../Data/NamePools")
local NameRules = require("./NameRules")
local Rng = require("./Rng")

local NameGen = {}

local WHOLE_CHANCE = 0.15 -- of the rolls that take a ready name
local TRIES = 8 -- rolls before giving up on a valid shape (never reached with the shipped pools)

-- Joins a start and an ending; a vowel doubled at the seam is written once ("Ce" + "elle" -> "Celle").
function NameGen.join(start: string, ending: string): string
	local last = string.lower(string.sub(start, -1))
	local first = string.lower(string.sub(ending, 1, 1))
	if last == first and string.match(last, "[aeiouy]") then
		ending = string.sub(ending, 2)
	end
	return start .. ending
end

-- One name of a random voice; nil only if every try broke the name rules.
function NameGen.roll(rng: Rng.Rng): string?
	for _ = 1, TRIES do
		local name: string
		if rng:chance(WHOLE_CHANCE) then
			name = rng:pick(NamePools.whole :: { string })
		else
			local voice = if rng:chance(0.5) then "low" else "high"
			local starts = (NamePools.starts :: any)[voice] :: { string }
			local ends = (NamePools.ends :: any)[voice] :: { string }
			name = NameGen.join(rng:pick(starts), rng:pick(ends))
		end
		if NameRules.validate(name) then
			return name
		end
	end
	return nil
end

return NameGen
