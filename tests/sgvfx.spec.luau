--!strict
-- Owner 2026-12-08 (skill signatures: "każda umiejętność inna, dużo particli, nie kwadraty"): the sg pieces of every
-- class (Data/SgVfxPieces, Data/SgVfx<Class>, client/Vfx/Sg<Class>) and their use in Data/SkillVfx: every described
-- piece is written in its class's client module and the other way round, every list holds pieces of its phase, every
-- active skill of the four classes has a signature of its own (`sg = true` and at least one sg piece of its class),
-- and no two skills of a class share the same set of sg pieces.
-- 2026-12-23: a reworked skill has files of its own (Data/SkillFx/<id>, client/Vfx/SkillFx/<id>) and pieces named
-- <id>_<name>: the same rules, and it never borrows another skill's piece.

local fs = require("@lune/fs")

local SgVfxPieces = require("../src/shared/Data/SgVfxPieces")
local SkillData = require("../src/shared/Data/Skills")
local SkillFxIndex = require("../src/shared/Data/SkillFxIndex")
local SkillLooks = require("./SkillLooks")
local SkillVfx = require("../src/shared/Data/SkillVfx")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CLASSES = {
	{ class = "Warrior", prefix = "sgw", client = "src/client/Vfx/SgWarrior.luau" },
	{ class = "Cleric", prefix = "sgc", client = "src/client/Vfx/SgCleric.luau" },
	{ class = "Hunter", prefix = "sgh", client = "src/client/Vfx/SgHunter.luau" },
	{ class = "Mage", prefix = "sgm", client = "src/client/Vfx/SgMage.luau" },
}
local LAYERS = { core = true, body = true, trail = true }
local PHASES = { impact = true, cast = true, release = true, flight = true }

local function isSg(name: string): boolean
	return string.match(name, "^sg%l%u") ~= nil or string.find(name, "_", 1, true) ~= nil
end

-- The names a client module writes: `pieces.<name> = function`.
local function written(path: string): { [string]: boolean }
	local source = fs.readFile(path)
	local out = {}
	for name in string.gmatch(source, "\npieces%.(sg%w+) = function") do
		out[name] = true
	end
	return out
end

-- Every sg piece an entry uses, with the phase of the list it is in.
local function usesOf(entry: SkillVfx.Entry): { { name: string, phase: string } }
	local out = {}
	local lists = { entry.impact, entry.trigger or {}, entry.strike or {}, entry.allies or {}, entry.everyWave or {} }
	for _, list in entry.extras or {} do
		table.insert(lists, list)
	end
	for _, list in lists do
		for _, name in list do
			if isSg(name) then
				table.insert(out, { name = name, phase = "impact" })
			end
		end
	end
	for _, name in entry.castFx or {} do
		if isSg(name) then
			table.insert(out, { name = name, phase = "cast" })
		end
	end
	for _, name in entry.releaseFx or {} do
		if isSg(name) then
			table.insert(out, { name = name, phase = "release" })
		end
	end
	if entry.flight and isSg(entry.flight) then
		table.insert(out, { name = entry.flight, phase = "flight" })
	end
	return out
end

local function activesOf(class: string): { SkillData.SkillDef }
	local out = {}
	for _, skill in SkillData.byClass[class] do
		if skill.type ~= "passive" then
			table.insert(out, skill)
		end
	end
	return out
end

describe("skill signatures (sg pieces, owner 2026-12-08)", function()
	it("every described piece has a known layer, phase and a cost", function()
		for name, spec in SgVfxPieces do
			expect({ name, LAYERS[spec.layer] == true, PHASES[spec.phase] == true }).toEqual({ name, true, true })
			for _, key in { "emitters", "beams", "lights", "decals" } do
				local v = (spec.cost :: any)[key]
				expect({ name, key, type(v) == "number" and v >= 0 and v <= 8 }).toEqual({ name, key, true })
			end
			expect({ name, spec.immediate == nil or spec.phase == "impact" }).toEqual({ name, true })
		end
	end)

	it("each class module writes exactly its described pieces", function()
		for _, c in CLASSES do
			local pieces = written(c.client)
			for name in SgVfxPieces do
				if string.sub(name, 1, 3) == c.prefix then
					expect({ name, pieces[name] == true }).toEqual({ name, true })
				end
			end
			for name in pieces do
				expect({ name, string.sub(name, 1, 3) == c.prefix, SgVfxPieces[name] ~= nil }).toEqual({
					name,
					true,
					true,
				})
			end
		end
	end)

	it("SkillVfx lists sg pieces only in the lists of their phase", function()
		for id, entry in SkillVfx do
			for _, use in usesOf(entry) do
				local spec = SgVfxPieces[use.name]
				expect({ id, use.name, spec ~= nil }).toEqual({ id, use.name, true })
				if spec then
					expect({ id, use.name, spec.phase }).toEqual({ id, use.name, use.phase })
				end
			end
			if entry.sg then
				expect({ id, #usesOf(entry) > 0 }).toEqual({ id, true })
			end
		end
	end)

	it("every active skill of every class has a signature of its own class", function()
		for _, c in CLASSES do
			local seen: { [string]: string } = {}
			for _, skill in activesOf(c.class) do
				local entry = SkillVfx[skill.id]
				expect({ skill.id, entry ~= nil }).toEqual({ skill.id, true })
				if entry then
					expect({ skill.id, entry.sg == true }).toEqual({ skill.id, true })
					local names = {}
					for _, use in usesOf(entry) do
						-- its own file: its own pieces only; else its class's
						local prefix = if SkillFxIndex[skill.id] then skill.id .. "_" else c.prefix
						expect({ skill.id, use.name, string.sub(use.name, 1, #prefix) }).toEqual({
							skill.id,
							use.name,
							prefix,
						})
						if not table.find(names, use.name) then
							table.insert(names, use.name)
						end
					end
					expect({ skill.id, #names > 0 }).toEqual({ skill.id, true })
					table.sort(names)
					local key = table.concat(names, ",")
					expect({ skill.id, seen[key] or "" }).toEqual({ skill.id, "" })
					seen[key] = skill.id
				end
			end
		end
	end)

	-- Studio round 12 (2026-12-09): Carnage's dark-red darkSpark particles "READ AS BLOOD" (the texture is a droplet);
	-- the owner's rule is no blood, so the Warrior's pieces and the rage school's breakpoint extras never use it
	it("the Warrior's pieces and the rage school never use the droplet texture", function()
		for _, path in { "src/client/Vfx/SgWarrior.luau", "src/client/Vfx/SgExtra.luau" } do
			local source = fs.readFile(path)
			local rage = string.match(source, "\n\trage = (%b{})") or ""
			local scope = if path == "src/client/Vfx/SgWarrior.luau" then source else rage
			expect({ path, #scope > 0, string.find(scope, '"darkSpark"', 1, true) == nil }).toEqual({ path, true, true })
		end
	end)

	-- Studio round 14 (2026-12-09): deep crimson glows (#C3182B, #5E0A14) and red-black smoke (#22080E) still read as
	-- blood; the fury burns red-orange (RAGE #D8352A toward EMBER) and its smoke is charcoal, so no dark red is written
	it("the Warrior's pieces and the rage school use no dark red", function()
		for _, path in { "src/client/Vfx/SgWarrior.luau", "src/client/Vfx/SgExtra.luau" } do
			local source = fs.readFile(path)
			local scope = if path == "src/client/Vfx/SgWarrior.luau"
				then source
				else string.match(source, "\n\trage = (%b{})") or ""
			local dark = {}
			for hex in string.gmatch(scope, 'fromHex%("#(%x%x%x%x%x%x)"%)') do
				local r = (tonumber(string.sub(hex, 1, 2), 16) :: number) / 255
				local g = (tonumber(string.sub(hex, 3, 4), 16) :: number) / 255
				local b = (tonumber(string.sub(hex, 5, 6), 16) :: number) / 255
				if r > g * 1.6 and r > b * 1.6 and math.max(r, g, b) < 0.8 then
					table.insert(dark, hex)
				end
			end
			expect({ path, #scope > 0, table.concat(dark, ",") }).toEqual({ path, true, "" })
		end
	end)

	-- 2026-12-23: the skills with files of their own
	local function files(dir: string): { string }
		local ids = {}
		for _, file in fs.readDir(dir) do
			local id = string.match(file, "^(.+)%.luau$")
			if id then
				table.insert(ids, id)
			end
		end
		table.sort(ids)
		return ids
	end

	it(
		"SkillFx: the index lists every file (lune run tools/vfx/skillfx_index.luau), each with its client half",
		function()
			local listed = {}
			for id in SkillFxIndex do
				table.insert(listed, id)
				local skill = SkillData.get(id)
				expect({ id, skill ~= nil and skill.type ~= "passive" }).toEqual({ id, true })
			end
			table.sort(listed)
			expect(files("src/shared/Data/SkillFx")).toEqual(listed)
			expect(files("src/client/Vfx/SkillFx")).toEqual(listed)
		end
	)

	it(
		"SkillFx: a skill describes exactly the pieces it writes, uses them all, within the budget of one cast",
		function()
			for id, fx in SkillFxIndex do
				local source = fs.readFile(`src/client/Vfx/SkillFx/{id}.luau`)
				local wrote = {}
				for kind, name in string.gmatch(source, "\n(%a+)%.([%w_]+) = ") do
					if kind == "pieces" or kind == "flights" then
						wrote[name] = kind
					end
				end
				local used = {}
				for _, use in usesOf(fx.entry) do
					used[use.name] = true
				end
				for name, spec in fx.pieces do
					local kind = if spec.phase == "flight" then "flights" else "pieces"
					expect({ name, wrote[name], used[name] == true }).toEqual({ name, kind, true })
				end
				for name in wrote do
					expect({ name, fx.pieces[name] ~= nil }).toEqual({ name, true })
				end
				local cost = SkillLooks.costOf(fx.entry)
				expect({ id, SkillLooks.beamLoadOf(fx.entry) <= 10, cost.emitters <= 16 }).toEqual({ id, true, true })
				-- the gathering and the shot hold no more than a blow may
				for _, phase in { "cast", "release", "flight" } do
					local e, b = 0, 0
					for _, spec in fx.pieces do
						if spec.phase == phase then
							e += spec.cost.emitters
							b += spec.cost.beams + spec.cost.decals
						end
					end
					expect({ id, phase, e <= 8, b <= 8 }).toEqual({ id, phase, true, true })
				end
			end
		end
	)

	it("SkillFx: no dark red, no droplets, no Neon blocks", function()
		local paths = { "src/client/Vfx/SkillFxKit.luau" }
		for id in SkillFxIndex do
			table.insert(paths, `src/client/Vfx/SkillFx/{id}.luau`)
			table.insert(paths, `src/shared/Data/SkillFx/{id}.luau`)
		end
		for _, path in paths do
			local source = fs.readFile(path)
			for _, word in { "Neon", '"darkSpark"' } do
				expect({ path, word, string.find(source, word, 1, true) ~= nil }).toEqual({ path, word, false })
			end
			for hex in string.gmatch(source, '"#(%x%x%x%x%x%x)"') do
				local r = (tonumber(string.sub(hex, 1, 2), 16) :: number) / 255
				local g = (tonumber(string.sub(hex, 3, 4), 16) :: number) / 255
				local b = (tonumber(string.sub(hex, 5, 6), 16) :: number) / 255
				local dark = r > g * 1.6 and r > b * 1.6 and math.max(r, g, b) < 0.8
				expect({ path, hex, dark }).toEqual({ path, hex, false })
			end
		end
	end)
end)
