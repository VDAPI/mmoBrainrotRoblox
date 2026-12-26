--!strict
-- Owner 2026-12-11 ("sometimes the outfits are 1:1 the same, in the same colours"): two wardrobe outfits of one class
-- on the same Blender kit must look different: their kit colours (Logic/ClassKit.colors through CharacterLook.resolve),
-- weighted by how many pieces of the kit wear each colour role, stay at least MIN apart on average (RGB distance 0-441).

local Test = require("./Test")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local Cosmetics = require("../src/shared/Data/Cosmetics")

local describe, it, expect = Test.describe, Test.it, Test.expect

local MIN = 40

local function rgb(hex: string): (number, number, number)
	local h = string.gsub(hex, "#", "")
	return tonumber(string.sub(h, 1, 2), 16) :: number,
		tonumber(string.sub(h, 3, 4), 16) :: number,
		tonumber(string.sub(h, 5, 6), 16) :: number
end

local function distance(a: string?, b: string?): number
	if not a or not b then
		return 0
	end
	local r1, g1, b1 = rgb(a)
	local r2, g2, b2 = rgb(b)
	return math.sqrt((r1 - r2) ^ 2 + (g1 - g2) ^ 2 + (b1 - b2) ^ 2)
end

describe("Wardrobe outfits", function()
	it("two outfits on one kit never look the same", function()
		local looks: { { id: string, kit: string, colors: { [string]: string } } } = {}
		for _, def in Cosmetics.list do
			-- a free starting outfit is a cut of the class's own on body B; its kit only stands in for it
			if def.kind == "outfit" and def.class and not def.free then
				-- the body it is cut for: the other one would get the class's own outfit
				local spec: any = CharacterLook.resolve({
					classId = def.class,
					outfitId = def.id,
					robloxAvatar = false,
					sex = def.body,
				} :: any)
				if spec.kit and spec.kitColors then
					table.insert(looks, { id = def.id, kit = spec.kit, colors = spec.kitColors })
				end
			end
		end
		expect(#looks > 0).toBe(true)
		for i = 1, #looks do
			for j = i + 1, #looks do
				local a, b = looks[i], looks[j]
				local pieces = (ClassKitPieces :: any)[a.kit]
				if a.kit ~= b.kit or not pieces then
					continue
				end
				local total, count = 0, 0
				for _, piece in pieces do
					total += distance(a.colors[piece.role], b.colors[piece.role])
					count += 1
				end
				local average = total / math.max(1, count)
				expect({ a.id, b.id, average >= MIN }).toEqual({ a.id, b.id, true })
			end
		end
	end)
end)
