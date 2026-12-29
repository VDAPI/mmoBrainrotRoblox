--!strict
-- Owner 2026-12-29 ("a cutscene started while I was fighting the rabbits"): a story scene waits for a few seconds of
-- peace and one cut short by a fight is not counted as watched (Logic/Cutscenes, Controllers/CutsceneController).

local fs = require("@lune/fs")

local Config = require("../src/shared/Config")
local Cutscenes = require("../src/shared/Logic/Cutscenes")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Cutscenes in a fight", function()
	it("wait until the fight is Config.Cutscene.calm seconds old", function()
		expect(Cutscenes.calm(100, nil)).toBe(true)
		expect(Cutscenes.calm(100, 100)).toBe(false)
		expect(Cutscenes.calm(100 + Config.Cutscene.calm - 0.1, 100)).toBe(false)
		expect(Cutscenes.calm(100 + Config.Cutscene.calm, 100)).toBe(true)
	end)
	-- the omen on the rabbit fields has its own trigger and watched only the damage taken
	it("the omen of IntroController waits for the same peace", function()
		local text = string.gsub(fs.readFile("src/client/Controllers/IntroController.luau"), "\r\n", "\n")
		local from = string.find(text, "omenDue\n", 1, true) :: number
		local upto = string.find(text, "playOmen()", from, true) :: number
		expect(string.find(string.sub(text, from, upto), "CutsceneController.IsCalm()", 1, true) ~= nil).toBe(true)
	end)
	it("interrupted ones play again", function()
		expect(Cutscenes.watched("interrupted")).toBe(false)
		expect(Cutscenes.watched("done")).toBe(true)
		expect(Cutscenes.watched("skipped")).toBe(true)
	end)
end)
