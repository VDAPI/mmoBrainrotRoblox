--!strict
-- Data/HeroLooks: the creator's ready-made heroes (owner 2026-12-24): five per class, valid and free looks that are
-- clearly different people, each with a name in both languages and a cell of its own on the sheets.

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local Classes = require("../src/shared/Data/Classes")
local HeroLooks = require("../src/shared/Data/HeroLooks")
local LookLayout = require("../src/shared/Logic/LookLayout")
local LookTileArt = require("../src/shared/Logic/LookTileArt")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en") :: { [string]: string }
local pl = require("../src/shared/Data/Localization/pl") :: { [string]: string }

T.describe("HeroLooks", function()
	for _, classId in Classes.order do
		T.it(`{classId}: five heroes, their looks known, free and kept as written`, function()
			local heroes = HeroLooks.of(classId)
			T.expect(#heroes).toBe(LookLayout.K.columnsHero)
			for _, hero in heroes do
				local look = CharacterLook.normalize(hero.look) :: any
				for field, id in hero.look do
					T.expect(`{hero.id} {field} {look[field]}`).toBe(`{hero.id} {field} {id}`)
				end
				T.expect(`{hero.id} {(CharacterLook.isValid(look))}`).toBe(`{hero.id} true`)
				T.expect(`{hero.id} {#CharacterLook.locked(look, {})}`).toBe(`{hero.id} 0`)
				T.expect(`{hero.id} {CharacterLook.fitHairColor(look.hair, look.hairColor)}`)
					.toBe(`{hero.id} {look.hairColor}`)
				local key = `look.hero.{hero.id}`
				T.expect({ hero.id, pl[key] ~= nil, en[key] ~= nil }).toEqual({ hero.id, true, true })
			end
		end)

		T.it(`{classId}: no two heroes share a face, a hairstyle or a skin`, function()
			for _, field in { "face", "hair", "skin" } do
				local seen: { [string]: string } = {}
				for _, hero in HeroLooks.of(classId) do
					local id = hero.look[field]
					T.expect(`{hero.id} {field} {id} {seen[id] or "new"}`).toBe(`{hero.id} {field} {id} new`)
					seen[id] = hero.id
				end
			end
		end)
	end

	T.it("no two heroes of any classes share a face and a paint", function()
		local seen: { [string]: string } = {}
		for _, classId in Classes.order do
			for _, hero in HeroLooks.of(classId) do
				if hero.look.paint then
					local key = `{hero.look.face} {hero.look.paint}`
					T.expect(`{hero.id} {key} {seen[key] or "new"}`).toBe(`{hero.id} {key} new`)
					seen[key] = hero.id
				end
			end
		end
	end)

	T.it("every hero has a cell of its own inside its sheet, clear of the tab's picture", function()
		local seen: { [string]: boolean } = {}
		local count = 0
		for _, classId in Classes.order do
			for _, hero in HeroLooks.of(classId) do
				local cell = HeroLooks.picture(hero.id)
				assert(cell, hero.id)
				local slot = `{cell.sheet}:{cell.x}:{cell.y}`
				T.expect(seen[slot]).toBeNil()
				seen[slot] = true
				T.expect(cell.x + cell.w <= 1024 and cell.y + cell.h <= HeroLooks.TAB.y).toBe(true)
				T.expect(#(LookTileArt.layers(hero.id) or {})).toBe(1)
				count += 1
			end
		end
		T.expect(count).toBe(20)
	end)
end)
