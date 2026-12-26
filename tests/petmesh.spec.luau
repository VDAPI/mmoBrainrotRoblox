--!strict
-- Owner 2026-12-07: mesh names of the Blender pets (Data/PetModels, Logic/PetMesh).

local PetMesh = require("../src/shared/Logic/PetMesh")
local PetModels = require("../src/shared/Data/PetModels")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("PetMesh", function()
	it("reads piece, colour and motion, also after the importer's suffix", function()
		local tail = PetMesh.parse("tail-base-tail.003")
		expect(tail and tail.piece).toBe("tail")
		expect(tail and tail.color).toBe("base")
		expect(tail and tail.motion).toBe("tail")
		local wing = PetMesh.parse("wingR-detail-flapR")
		expect(wing and wing.motion).toBe("flapR")
		local eye = PetMesh.parse("eyeL-iris")
		expect(eye and eye.motion).toBe(nil)
		expect(PetMesh.parse("head-base-spin") and (PetMesh.parse("head-base-spin") :: any).motion).toBe(nil)
	end)

	it("skips markers and names outside the scheme", function()
		expect(PetMesh.parse("pet_fox__ref")).toBe(nil)
		expect(PetMesh.parse("tail-pivot.002")).toBe(nil)
		expect(PetMesh.parse("Mesh")).toBe(nil)
		expect(PetMesh.pivotOf("tail-pivot.002")).toBe("tail")
		expect(PetMesh.pivotOf("tail-base")).toBe(nil)
	end)

	it("colours from the look first, then the fixed colours, then the base", function()
		local colors = { base = "#111111", eye = "#FFD23A" }
		expect(PetMesh.color("eye", colors)).toBe("#FFD23A")
		expect(PetMesh.color("pupil", colors)).toBe(PetModels.FIXED.pupil)
		expect(PetMesh.color("unknown", colors)).toBe("#111111")
		expect(PetMesh.material("eye", nil)).toBe("Glass")
		expect(PetMesh.material("base", { base = "Glass" })).toBe("Glass")
		expect(PetMesh.material("base", nil)).toBe("SmoothPlastic")
	end)

	it("every motion maps to a PetController role", function()
		local roles = { tail = true, flap = true, orbit = true }
		for _, motion in PetModels.MOTION do
			expect(roles[motion.role]).toBe(true)
		end
		expect(PetMesh.model("pet_s1_snowfox")).toBe("pet_snowfox")
		expect(PetMesh.model("pet_cat")).toBe("pet_cat")
	end)

	it("the snow fox looks for its own model, then the fox's, then its id (owner 2026-12-11)", function()
		local names = PetMesh.candidates("pet_s1_snowfox")
		expect(#names).toBe(3)
		expect(names[1]).toBe("pet_snowfox")
		expect(names[2]).toBe("pet_fox")
		expect(names[3]).toBe("pet_s1_snowfox")
		local cat = PetMesh.candidates("pet_cat")
		expect(#cat).toBe(1)
		expect(cat[1]).toBe("pet_cat")
	end)

	it("a wolf or a pup of a season pass never stands in the hound's harness (postac.pet_ogar 2026-12-26)", function()
		for _, id in { "pet_s1_icewolf", "pet_s1_snowpup", "pet_s2_duskwolf", "pet_s2_wolfpup" } do
			expect(table.find(PetMesh.candidates(id), "pet_hound")).toBeNil()
		end
	end)
end)
