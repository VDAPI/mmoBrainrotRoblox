--!strict
-- Owner 2026-12-08 (skill signatures: "każda umiejętność inna, dużo particli, nie kwadraty"), 2026-12-23: every active
-- skill has files of its own (Data/SkillFx/<id>, client/Vfx/SkillFx/<id>) and pieces named <id>_<name>: every described
-- piece is written in the client half and the other way round, every list holds pieces of its phase, no skill borrows
-- another one's piece (the falcon and the snare on the ground are shared), and each stays within the budget of a cast.

local fs = require("@lune/fs")

local SgVfxPieces = require("../src/shared/Data/SgVfxPieces")
local SkillData = require("../src/shared/Data/Skills")
local SkillFxIndex = require("../src/shared/Data/SkillFxIndex")
local SkillLooks = require("./SkillLooks")
local SkillVfx = require("../src/shared/Data/SkillVfx")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CLASSES = { "Warrior", "Cleric", "Hunter", "Mage" }
local SHARED = { falcon = true, snare = true } -- VfxController.piece
local LAYERS = { core = true, body = true, trail = true }
local PHASES = { impact = true, cast = true, release = true, flight = true }

-- Every piece of its own an entry uses, with the phase of the list it is in.
local function usesOf(entry: SkillVfx.Entry): { { name: string, phase: string } }
	local out = {}
	local lists = { entry.impact, entry.trigger or {}, entry.strike or {}, entry.allies or {}, entry.everyWave or {} }
	for _, list in entry.extras or {} do
		table.insert(lists, list)
	end
	for _, list in lists do
		for _, name in list do
			if not SHARED[name] then
				table.insert(out, { name = name, phase = "impact" })
			end
		end
	end
	for _, name in entry.castFx or {} do
		table.insert(out, { name = name, phase = "cast" })
	end
	for _, name in entry.releaseFx or {} do
		table.insert(out, { name = name, phase = "release" })
	end
	if entry.flight then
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

local function isDarkRed(hex: string): boolean
	local r = (tonumber(string.sub(hex, 1, 2), 16) :: number) / 255
	local g = (tonumber(string.sub(hex, 3, 4), 16) :: number) / 255
	local b = (tonumber(string.sub(hex, 5, 6), 16) :: number) / 255
	return r > g * 1.6 and r > b * 1.6 and math.max(r, g, b) < 0.8
end

describe("skill signatures (owner 2026-12-08)", function()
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

	it("SkillVfx lists the pieces only in the lists of their phase", function()
		for id, entry in SkillVfx do
			for _, use in usesOf(entry) do
				local spec = SgVfxPieces[use.name]
				expect({ id, use.name, spec ~= nil }).toEqual({ id, use.name, true })
				if spec then
					expect({ id, use.name, spec.phase }).toEqual({ id, use.name, use.phase })
				end
			end
			expect({ id, entry.sg, #usesOf(entry) > 0 }).toEqual({ id, true, true })
		end
	end)

	it("every active skill of every class has a file of its own and uses only its own pieces", function()
		for _, class in CLASSES do
			for _, skill in activesOf(class) do
				local entry = SkillVfx[skill.id]
				expect({ skill.id, SkillFxIndex[skill.id] ~= nil, entry ~= nil }).toEqual({ skill.id, true, true })
				if entry then
					local prefix = skill.id .. "_"
					for _, use in usesOf(entry) do
						expect({ skill.id, use.name, string.sub(use.name, 1, #prefix) }).toEqual({
							skill.id,
							use.name,
							prefix,
						})
					end
				end
			end
		end
	end)

	-- Studio rounds 12 and 14 (2026-12-09): dark-red droplets (darkSpark) and deep crimson read as blood; the owner's rule is
	-- no blood, so the rage school of the breakpoint extras uses neither (the skills' own files: the last test here)
	it("the rage school of the breakpoint extras: no droplet texture, no dark red", function()
		local source = fs.readFile("src/client/Vfx/SgExtra.luau")
		local scope = string.match(source, "\n\trage = (%b{})") or ""
		expect({ #scope > 0, string.find(scope, '"darkSpark"', 1, true) == nil }).toEqual({ true, true })
		local dark = {}
		for hex in string.gmatch(scope, 'fromHex%("#(%x%x%x%x%x%x)"%)') do
			if isDarkRed(hex) then
				table.insert(dark, hex)
			end
		end
		expect(table.concat(dark, ",")).toBe("")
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
				expect({ path, hex, isDarkRed(hex) }).toEqual({ path, hex, false })
			end
		end
	end)
end)
