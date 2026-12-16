--!strict
-- Q-teksty (2026-12-16, docs/zespol/questy/SLOWNIK.md, audit docs/zespol/questy/R01/teksty.md): one English name for
-- every Polish name of the story. People keep their Polish name in English, written without Polish letters (owner
-- 2026-12-16: "imiona NPC po angielsku takie same jak po polsku"); places, factions and relics have one fixed English
-- name. The list below is the glossary: a new name of the story goes into it and into SLOWNIK.md together.

local Test = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Pair = {
	pl: { string }, -- Polish forms (stems are fine: "Kazimierz" covers "Kazimierza", "Kazimierzowi")
	en: string, -- the one English name
	banned: { string }?, -- English variants that must not come back
}

-- People: the Polish name without Polish letters.
local PEOPLE: { Pair } = {
	{ pl = { "Aldric" }, en = "Aldric" },
	{ pl = { "Mira" }, en = "Mira" },
	{ pl = { "Borin" }, en = "Borin" },
	{ pl = { "Kesr" }, en = "Kesra" },
	{ pl = { "Halvar" }, en = "Halvar" },
	{ pl = { "Anzelm" }, en = "Anzelm", banned = { "Anselm" } },
	{ pl = { "Dorgan" }, en = "Dorgan" },
	{ pl = { "Ysolde" }, en = "Ysolde" },
	{ pl = { "Hedwig" }, en = "Hedwig" },
	{ pl = { "Dobiesław" }, en = "Dobieslaw", banned = { "Dobiesław", "Dobroslav" } },
	{ pl = { "Wacław" }, en = "Waclaw", banned = { "Vaclav", "Wacław" } },
	{ pl = { "Wojsław" }, en = "Wojslaw", banned = { "Voislav" } },
	{ pl = { "Radosław" }, en = "Radoslaw", banned = { "Radoslav" } },
	{ pl = { "Ołdrzych" }, en = "Oldrzych", banned = { "Oldrich" } },
	{ pl = { "Leszek", "Leszk" }, en = "Leszek", banned = { "Lestek" } },
	{ pl = { "Miłosz" }, en = "Milosz", banned = { "Milos " } },
	{ pl = { "Stach" }, en = "Stach", banned = { "Slavko" } },
	{ pl = { "Kazimierz" }, en = "Kazimierz", banned = { "Kazimir " } },
	{ pl = { "Bartosz" }, en = "Bartosz", banned = { "Piast" } },
	{ pl = { "Dalibor" }, en = "Dalibor" },
	{ pl = { "Tobiasz" }, en = "Tobiasz", banned = { "Bogdan" } },
	{ pl = { "Wincent" }, en = "Wincenty", banned = { "Stoyan" } },
	{ pl = { "Siostra Agat" }, en = "Agata", banned = { "Milada" } },
	{ pl = { "Mszczuj" }, en = "Mszczuj", banned = { "Mestwin" } },
	{ pl = { "Cyrulik Bazyli", "Bazylego" }, en = "Bazyli", banned = { "Basil the" } },
	{ pl = { "Ignac" }, en = "Ignacy", banned = { "Ignatius" } },
	{ pl = { "Wiesław" }, en = "Wieslaw", banned = { "Wiesław" } },
	{ pl = { "Bogumił" }, en = "Bogumil", banned = { "Bogumił" } },
	{ pl = { "Radosz" }, en = "Radosz" },
	{ pl = { "Brokk" }, en = "Brokk" },
	{ pl = { "Ghash" }, en = "Ghasha" },
	{ pl = { "Sigrun" }, en = "Sigrun" },
	{ pl = { "Ilvar" }, en = "Ilvar" },
	{ pl = { "Halgrim" }, en = "Halgrim" },
	{ pl = { "Grimrok" }, en = "Grimrok" },
	{ pl = { "Morvane" }, en = "Morvane" },
	{ pl = { "Azgor" }, en = "Azgor" },
	{ pl = { "Vaelgrath" }, en = "Vaelgrath" },
}

-- Places, factions and relics: one English name each (the map names of Data/Localization map.*.name).
local NAMES: { Pair } = {
	{ pl = { "Lodowa Straż ", "Lodowej Straży", "Lodową Strażą" }, en = "Frost Watch", banned = { "Ice Guard" } },
	{
		pl = { "Lodowa Strażnica", "Lodowej Strażnicy", "Lodową Strażnicą" },
		en = "Ice Watch",
		banned = { "Icewatch" },
	},
	{ pl = { "Lodowe Szczyty", "Lodowych Szczyt" }, en = "Frostpeak", banned = { "Frost Peaks" } },
	{ pl = { "Szepczące Łąki", "Szepczących Łąk" }, en = "Whispering Meadows" },
	{ pl = { "Mroczny Bór", "Mrocznego Boru", "Mrocznym Borze" }, en = "Duskwood" },
	{ pl = { "Spalone Pustkowia", "Spalonych Pustkowi" }, en = "Ashen Wastes" },
	{ pl = { "Kuźni Głębin", "Kuźnia Głębin", "Kuźnię Głębin" }, en = "Deepforge" },
	{ pl = { "Jaskini Mchów", "Jaskinia Mchów" }, en = "Mosshollow" },
	{ pl = { "Krypt Zapomnianych", "Krypty Zapomnianych", "Krypta Zapomnianych" }, en = "Crypt of the Forgotten" },
	{ pl = { "Serce Lodowca", "Serca Lodowca", "Sercu Lodowca" }, en = "Glacier Heart" },
	{ pl = { "Zamarznięta Twierdza", "Zamarzniętej Twierdzy", "Zamarzniętą Twierdz" }, en = "Frozen Hold" },
	{ pl = { "Cierń Vaela", "Ciernia Vaela", "Cierniem Vaela" }, en = "Thorn of Vael" },
	{ pl = { "Kajdany Zimy", "Kajdan Zimy", "Kajdanach Zimy" }, en = "Chains of Winter" },
	{ pl = { "Szara Ręka", "Szarej Ręki", "Szarą Ręk" }, en = "Grey Hand" },
	{ pl = { "Serce Zimy", "Serca Zimy", "Sercu Zimy" }, en = "Heart of Winter" },
}

local function has(text: string, part: string): boolean
	return string.find(text, part, 1, true) ~= nil
end

-- The quest and NPC texts (the story), sorted for stable messages.
local function storyKeys(): { string }
	local keys = {}
	for key in pl :: { [string]: string } do
		if (string.sub(key, 1, 6) == "quest." or string.sub(key, 1, 4) == "npc.") and (en :: any)[key] then
			table.insert(keys, key)
		end
	end
	table.sort(keys)
	return keys
end

local function fail(problems: { string }, what: string)
	if #problems > 0 then
		error(`{#problems} {what}:\n{table.concat(problems, "\n", 1, math.min(#problems, 30))}`, 0)
	end
end

describe("Story glossary: one English name for each Polish one (Q-teksty)", function()
	it("no English text uses a banned variant of a name", function()
		local problems = {}
		for key, text in en :: { [string]: string } do
			for _, list in { PEOPLE, NAMES } do
				for _, pair in list do
					for _, variant in pair.banned or {} do
						if has(text, variant) then
							table.insert(problems, `{key}: {variant} (use {pair.en})`)
						end
					end
				end
			end
		end
		table.sort(problems)
		fail(problems, "English texts with a banned name variant")
	end)

	it("where the Polish story text names a place or faction, the English one uses its one English name", function()
		local problems = {}
		for _, key in storyKeys() do
			local plText, enText = (pl :: any)[key] :: string, (en :: any)[key] :: string
			for _, pair in NAMES do
				for _, form in pair.pl do
					if has(plText, form) and not has(enText, pair.en) then
						table.insert(problems, `{key}: {form} -> {pair.en}`)
						break
					end
				end
			end
		end
		fail(problems, "English story texts without the glossary name")
	end)

	it("where the Polish story text names a person, the English one names them the same way", function()
		local problems = {}
		for _, key in storyKeys() do
			local plText, enText = (pl :: any)[key] :: string, (en :: any)[key] :: string
			for _, pair in PEOPLE do
				for _, form in pair.pl do
					if has(plText, form) and not has(enText, pair.en) then
						table.insert(problems, `{key}: {form} -> {pair.en}`)
						break
					end
				end
			end
		end
		fail(problems, "English story texts naming a person differently")
	end)

	it("English NPC names carry no Polish letters and no Polish name is worn by two NPCs", function()
		local problems = {}
		local seen: { [string]: string } = {}
		-- role and title words are no personal names ("Brat Anzelm" and "Brat Kaspar" are two people)
		local roles: { [string]: boolean } = { Brat = true, Siostra = true, Mistrz = true, Stara = true, Duch = true }
		for _, key in storyKeys() do
			if string.match(key, "^npc%.[^.]+%.role$") then
				for word in string.gmatch((pl :: any)[key] :: string, "%S+") do
					roles[word] = true
				end
			end
		end
		for _, key in storyKeys() do
			if string.match(key, "^npc%.[^.]+%.name$") then
				local enName = (en :: any)[key] :: string
				if string.find(enName, "[\196\197]") then -- ą ć ę ł ń ś ź ż (and Ó) start with 0xC4 / 0xC5
					table.insert(problems, `{key}: Polish letters in "{enName}"`)
				end
				-- the personal name: the capitalised words of the Polish name that are not its role
				for word in string.gmatch((pl :: any)[key] :: string, "%S+") do
					if not roles[word] and string.find(word, "^[A-Z]") and #word > 3 then
						if seen[word] and seen[word] ~= key then
							table.insert(problems, `{key}: {word} is also {seen[word]}`)
						end
						seen[word] = key
					end
				end
			end
		end
		table.sort(problems)
		fail(problems, "NPC name problems")
		expect(#PEOPLE + #NAMES >= 50).toBe(true)
	end)
end)
