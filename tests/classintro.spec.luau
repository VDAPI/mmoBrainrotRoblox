--!strict
-- Audit start-R01 "kreator" P1/P9: every class has its scene (bars, backdrop, a starting look of free choices) and
-- the scene's real pieces exist: a starting weapon with a held look and a first skill with its motion.

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassIntro = require("../src/shared/Data/ClassIntro")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Classes = require("../src/shared/Data/Classes")
local Items = require("../src/shared/Data/Items")
local SkillMotions = require("../src/shared/Data/SkillMotions")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")

T.describe("ClassIntro", function()
	for _, classId in Classes.order do
		T.it(`{classId}: bars, backdrop, a free starting look, a weapon and a signature motion`, function()
			local intro = ClassIntro.get(classId)
			T.expect(intro ~= nil).toBe(true)
			if not intro then
				return
			end
			for _, bar in ClassIntro.BARS do
				local value = (intro.bars :: any)[bar]
				T.expect(`{bar} {type(value) == "number" and value >= 1 and value <= ClassIntro.BAR_MAX}`)
					.toBe(`{bar} true`)
			end
			T.expect(string.match(intro.backdrop, "^#%x%x%x%x%x%x$") ~= nil).toBe(true)
			-- every field is a known choice (normalize keeps it) and none is a paid one
			local look = CharacterLook.normalize(intro.look) :: any
			for field, id in intro.look do
				T.expect(`{field} {look[field]}`).toBe(`{field} {id}`)
			end
			T.expect(#CharacterLook.locked(look, {})).toBe(0)
			-- the same class as a woman
			local woman = CharacterLook.withSex(look, "f", intro.woman) :: any
			for field, id in intro.woman do
				T.expect(`{field} {woman[field]}`).toBe(`{field} {id}`)
			end
			T.expect(#CharacterLook.locked(woman, {})).toBe(0)
			T.expect(ClassLooks.DEFAULT_LOOK ~= nil).toBe(true)
			local weapon = nil
			for _, id in Items.startingGear[classId] or {} do
				local def = Items.get(id)
				if def and def.slot == "weapon" then
					weapon = def
				end
			end
			T.expect(weapon ~= nil and WeaponLooks.get((weapon :: any).type) ~= nil).toBe(true)
			local skill = Skills.startingSkill(classId)
			T.expect(skill ~= nil and SkillMotions.get(skill :: string) ~= nil).toBe(true)
		end)
	end
end)
