--!strict
-- Lasting status auras (owner 2026-12-07): data integrity, the pick and the "EffectSources" codec.
local EffectStack = require("../src/shared/Logic/EffectStack")
local SkillData = require("../src/shared/Data/Skills")
local StatusAuraPick = require("../src/shared/Logic/StatusAuraPick")
local StatusAuras = require("../src/shared/Data/StatusAuras")
local T = require("./Test")
local VfxMeshes = require("../src/shared/Data/VfxMeshes")
local VfxTextures = require("../src/shared/Data/VfxTextures")

local MOTIONS = { rise = true, fall = true, swirl = true, mist = true, drip = true, spark = true }
local WHERE = { body = true, feet = true, head = true, hands = true }
local SHAPES = { ball = true, shard = true, plate = true, star = true }
local BEATS = { breath = true, heart = true, flicker = true, steady = true }
local WK = { rage = true, holy = true, guard = true }

T.describe("StatusAuras: data", function()
	T.it("every kind and skill names a style that exists", function()
		for kind, def in StatusAuras.kinds do
			T.expect({ kind, StatusAuras.styles[def.style] ~= nil }).toEqual({ kind, true })
			T.expect({ kind, (string.match(def.color, "^#%x%x%x%x%x%x$")) ~= nil }).toEqual({ kind, true })
		end
		for skill, style in StatusAuras.skills do
			T.expect({ skill, SkillData.get(skill) ~= nil, StatusAuras.styles[style] ~= nil })
				.toEqual({ skill, true, true })
		end
	end)

	T.it("styles use known textures, meshes, motions and shapes", function()
		for name, style in StatusAuras.styles do
			if style.wk then
				T.expect({ name, WK[style.wk] == true }).toEqual({ name, true })
			end
			if style.color then
				T.expect({ name, (string.match(style.color, "^#%x%x%x%x%x%x$")) ~= nil }).toEqual({ name, true })
			end
			local ground = style.ground
			if ground then
				T.expect({ name, VfxTextures.get(ground.rune) ~= nil }).toEqual({ name, true })
			end
			local shell = style.shell
			if shell then
				T.expect({ name, VfxMeshes.meshes[shell.mesh] ~= nil }).toEqual({ name, true })
			end
			for _, m in style.motes or {} do
				T.expect({ name, m.key, VfxTextures.get(m.key) ~= nil }).toEqual({ name, m.key, true })
				T.expect({ name, MOTIONS[m.motion] == true, WHERE[m.where] == true }).toEqual({ name, true, true })
				T.expect({ name, #m.life, #m.speed }).toEqual({ name, 2, 2 })
			end
			local orbit = style.orbit
			if orbit then
				T.expect({ name, SHAPES[orbit.shape] == true, orbit.count >= 1 }).toEqual({ name, true, true })
			end
			local light = style.light
			if light then
				T.expect({ name, BEATS[light.beat] == true }).toEqual({ name, true })
			end
		end
	end)

	T.it("nothing draws bleeding", function()
		T.expect(StatusAuras.kinds.bleed).toBe(nil)
	end)
end)

T.describe("StatusAuraPick", function()
	T.it("keeps the strongest auras first, one per style, at most max", function()
		local picks = StatusAuraPick.pick({ "slow", "stun", "vulnerability", "taunt", "burn" }, {}, 3)
		T.expect(#picks).toBe(3)
		T.expect(picks[1].kind).toBe("stun")
		T.expect(picks[2].kind).toBe("burn")
		T.expect(picks[3].kind).toBe("slow")
	end)

	T.it("a skill's own style wins over the kind's", function()
		local picks = StatusAuraPick.pick({ "statBuff" }, { statBuff = "auraOfEndurance" }, 2)
		T.expect(picks[1].style).toBe("endurance")
		T.expect(picks[1].skill).toBe("auraOfEndurance")
		local plain = StatusAuraPick.pick({ "statBuff" }, {}, 2)
		T.expect(plain[1].style).toBe("empower")
	end)

	T.it("a skill that shows an effect by itself takes no aura for it", function()
		T.expect(#StatusAuraPick.pick({ "shield" }, { shield = "wovenShields" }, 2)).toBe(0)
		T.expect(#StatusAuraPick.pick({ "shield" }, {}, 2)).toBe(1)
		for skill, kinds in StatusAuras.own do
			T.expect({ skill, SkillData.get(skill) ~= nil }).toEqual({ skill, true })
			for kind in kinds do
				T.expect({ skill, kind, StatusAuras.kinds[kind] ~= nil }).toEqual({ skill, kind, true })
			end
		end
	end)

	T.it("camouflage only on the local character; unknown kinds are skipped", function()
		T.expect(#StatusAuraPick.pick({ "camouflage", "fury" }, {}, 2, false)).toBe(0)
		T.expect(#StatusAuraPick.pick({ "camouflage" }, {}, 2, true)).toBe(1)
	end)

	T.it("low quality: one aura per model and fewer models", function()
		local per, models = StatusAuraPick.budget(true)
		T.expect(per).toBe(1)
		T.expect(models < StatusAuras.maxModels).toBe(true)
	end)
end)

T.describe("EffectStack: EffectSources", function()
	T.it("names the skill of the latest entry per kind, skipping items and ended ones", function()
		local text = EffectStack.encodeSources({
			{ kind = "statBuff", expiresAt = 20, skillId = "battleCry" },
			{ kind = "statBuff", expiresAt = 30, skillId = "auraOfEndurance" },
			{ kind = "shield", expiresAt = 15, skillId = "item" },
			{ kind = "burn", expiresAt = 5, skillId = "fireball" },
			{ kind = "hot", expiresAt = 40 },
		}, 10)
		T.expect(text).toBe("statBuff=auraOfEndurance")
		T.expect(EffectStack.decodeSources(text).statBuff).toBe("auraOfEndurance")
		T.expect(EffectStack.encodeSources({}, 0)).toBe(nil)
		T.expect(next(EffectStack.decodeSources("bad;;x=;=y"))).toBe(nil)
	end)
end)
