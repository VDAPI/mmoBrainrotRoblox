--!strict
-- The heads cut from the pets' pictures for the HUD portrait (Data/PetFaces): every pet has one, inside its cell.

local Cosmetics = require("../src/shared/Data/Cosmetics")
local PetFaces = require("../src/shared/Data/PetFaces")
local Test = require("./Test")
local UiArt = require("../src/shared/Logic/UiArt")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Pet faces (HUD portrait)", function()
	it("every pet's newest picture has a face inside its cell", function()
		local pets = 0
		for _, def in Cosmetics.list do
			if def.kind == "pet" then
				pets += 1
				local remade = UiArt.remade(def.id)
				local key = if UiArt.cell(remade) then remade else UiArt.cosmetic(def.id)
				local face = PetFaces[key]
				if not UiArt.cell(key) or not face then
					error(`{def.id}: no picture or no face for {key}`)
				end
				expect(face[1] >= 0 and face[2] >= 0 and face[3] > 0).toBe(true)
				expect(math.max(face[1], face[2]) + face[3] <= UiArt.CELL).toBe(true)
			end
		end
		expect(pets > 0).toBe(true)
	end)
end)
