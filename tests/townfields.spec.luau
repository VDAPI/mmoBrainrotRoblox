--!strict
-- miasto R24 (2026-12-23, art/zespol/miasto/pola-uprawy and pola-granice v3): the modules of the city's fields (Logic/FarmBuild)
-- lie on the ground with their feet in it, one plain look per slot and nothing drawn twice, the grain in its crop's colours,
-- the gates and stiles of Data/Town/crossings each once on their bound, off the crops and the trees; Mill Vale has none.

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Crossings = require("../src/shared/Data/Town/crossings")
local FarmBuild = require("../src/shared/Logic/FarmBuild")
local Farmland = require("../src/shared/Logic/Farmland")
local Kit = require("../src/shared/Data/Kit")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local describe, it, expect = Test.describe, Test.it, Test.expect
local ground = TownTerrain.heightAt

-- studs of a module under its z 0, and half the width its foot covers
local ROOT = { green = 0.3, furrows = 0.4, hedge = 0.8, hedgeB = 0.8, wall = 0.8, wallB = 0.8, gate = 0.8 }

local farms: { any } = {}
for _, b in TownGen.Outside.all(Town.city, ground) do
	if b.tag == "farmland" then
		table.insert(farms, b)
	end
end

local function apply(r: { number }, x: number, y: number, z: number): (number, number, number)
	return r[1] * x + r[2] * y + r[3] * z, r[4] * x + r[5] * y + r[6] * z, r[7] * x + r[8] * y + r[9] * z
end

describe("The fields outside the city's walls (miasto R24)", function()
	it("lay every module on the ground, its foot in it (Util/KitAssets' frame: turn, tilt, roll)", function()
		local laid = 0
		for _, b in farms do
			for _, slot in b.bp.kits do
				local kind = string.match(slot.key, "^field:(%w+)$")
				if not kind or not slot.tilt then
					continue
				end
				laid += 1
				local root = (ROOT :: any)[kind] or slot.high
				local along = if kind == "gate" then 3 else slot.x / 2
				local across = if (ROOT :: any)[kind] and root == 0.8 then 1 else 5 * slot.wide
				for _, i in { -1, -0.5, 0, 0.5, 1 } do
					for _, j in { -1, 0, 1 } do
						local x, y, z = apply(Blueprint.angles(slot.roll, 0, 0), i * along, 0, j * across)
						x, y, z = apply(Blueprint.angles(0, 0, slot.tilt), x, y, z)
						x, y, z = apply(Blueprint.angles(0, slot.ry, 0), x, y, z)
						local foot = b.at.y + slot.p[2] + y
						local over = foot - ground(b.at.x + slot.p[1] + x, b.at.z + slot.p[3] + z)
						if over > root + 0.05 or over < -2 then
							error(`{b.name} {slot.key}: its foot {over} over the ground`)
						end
					end
				end
			end
		end
		expect(laid > 500).toBe(true)
	end)

	it("have one plain look per slot and leave none beside the models", function()
		for _, b in farms do
			local far: { [number]: number } = {}
			for _, p in b.bp.pieces do
				if p.lod == "far" then
					expect(p.k ~= nil and not p.col).toBe(true)
					far[p.k] = (far[p.k] or 0) + 1
				elseif p.lod == "detail" then
					expect(p.k ~= nil).toBe(true)
				end
			end
			for i, slot in b.bp.kits do
				local kind = string.match(slot.key, "^field:(%w+)$")
				if kind then
					local none = kind == "stook" or kind == "bale" or kind == "furrows" or kind == "stile"
					none = none or string.sub(kind, 1, 9) == "scarecrow"
					expect(`{slot.key} {far[i] or 0}`).toBe(`{slot.key} {if none then 0 else 1}`)
					expect(#(Kit.slots[slot.key] :: any).city).toBe(1)
				end
			end
		end
	end)

	it("colour the grain by its crop: the ears the crop's top, the stalks a fifth darker than its colour", function()
		for name, crop in Farmland.CROPS do
			if crop.h < 2 then
				continue
			end
			local dark = "#"
			for i = 2, 6, 2 do
				dark ..= string.format("%02X", (tonumber(string.sub(crop.c, i, i + 1), 16) :: number) * 0.8 + 0.5)
			end
			for _, suffix in { "", "B" } do
				local colors = (Kit.slots[`field:{name}{suffix}`] :: any).city[1].colors
				expect(colors.klosy).toBe(crop.top)
				for i = 2, 6, 2 do
					local a = tonumber(string.sub(colors.lan, i, i + 1), 16) :: number
					local d = tonumber(string.sub(dark, i, i + 1), 16) :: number
					expect(`{name} {math.abs(a - d) <= 1}`).toBe(`{name} true`)
				end
			end
		end
	end)

	it("have each gate and stile once, on its bound, off the crops and the hedgerow trees", function()
		local found = { gate = 0, stile = 0 }
		for _, b in farms do
			for _, slot in b.bp.kits do
				local kind = string.match(slot.key, "^field:(%w+)$")
				if kind == "gate" or kind == "stile" then
					(found :: any)[kind] += 1
				end
			end
		end
		local want = { gate = 0, stile = 0 }
		for _, c in Crossings do
			(want :: any)[c.kind] += 1
			for _, s in Farmland.strips("city") do
				local crop = Farmland.CROPS[s.crop]
				expect(crop.h > 0 and Farmland.onStrip(s, c.x, c.z, 2.4)).toBe(false)
			end
			local on = 0
			for _, b in Farmland.bounds("city") do
				if TownGeom.lineDist({ { b.ax, b.az }, { b.bx, b.bz } }, c.x, c.z) < 1 then
					on += 1
					expect(b.kind).toBe(if c.kind == "gate" then "hedge" else "wall")
				end
				for _, t in b.trees or {} do
					expect((t[1] - c.x) ^ 2 + (t[2] - c.z) ^ 2 > 25).toBe(true)
				end
			end
			expect(on).toBe(1)
		end
		expect(found).toEqual(want)
	end)

	it("keep Mill Vale's lean set without the models", function()
		local land = assert(LandTerrain.get("millvale"))
		local opts = { tags = { field = "farmland", home = "home", yard = "yard" }, lean = true }
		for _, b in
			FarmBuild.all("millvale", land.heightAt or function(x: number, z: number): number
				return (land.sample(x, z))
			end, true, opts)
		do
			expect(b.bp.far).toBe(0)
			for _, slot in b.bp.kits do
				expect(string.sub(slot.key, 1, 6) == "field:" or string.sub(slot.key, 1, 6) == "house:").toBe(false)
			end
		end
	end)
end)
