--!strict
-- Owner 2026-11-10 (skill juice): every active skill of the four classes flares at the cast, punches where it lands
-- and has a sound at the cast and at the blow (Data/SkillJuice, Logic/SkillJuice, Data/Sfx skill.<id>.voice); the
-- camera kick (Logic/CameraShake) and the particle / light budgets by graphics level, device and caster.

local fs = require("@lune/fs")

local CameraShake = require("../src/shared/Logic/CameraShake")
local Config = require("../src/shared/Config")
local GraphicsLevel = require("../src/shared/Logic/GraphicsLevel")
local HitFx = require("../src/shared/Data/HitFx")
local Sfx = require("../src/shared/Data/Sfx")
local SfxRules = require("../src/shared/Logic/SfxRules")
local SkillData = require("../src/shared/Data/Skills")
local SkillJuice = require("../src/shared/Logic/SkillJuice")
local SkillJuiceData = require("../src/shared/Data/SkillJuice")
local SkillVfx = require("../src/shared/Data/SkillVfx")
local Test = require("./Test")
local VfxTextures = require("../src/shared/Data/VfxTextures")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CLASSES = { "Warrior", "Cleric", "Hunter", "Mage" }
-- What each class may look like (the owner's identity: steel, holy light, the wood and its poisons, the elements).
local CLASS_STYLES: { [string]: { [string]: boolean } } = {
	Warrior = { steel = true },
	Cleric = { holy = true, heal = true },
	Hunter = { hunt = true, venom = true, ice = true, lightning = true },
	Mage = { fire = true, ice = true, lightning = true, arcane = true },
}

local function actives(class: string): { SkillData.SkillDef }
	local out = {}
	for _, skill in SkillData.byClass[class] do
		if skill.type ~= "passive" then
			table.insert(out, skill)
		end
	end
	return out
end

local function skill(id: string): SkillData.SkillDef
	return SkillData.get(id) :: SkillData.SkillDef
end

local function plan(id: string): SkillJuice.Plan
	return SkillJuice.plan(skill(id), SkillVfx[id], nil)
end

describe("Skill juice data (owner 2026-11-10)", function()
	it("every style's textures are uploaded effect textures and its motions exist", function()
		for name, style in SkillJuiceData.STYLES do
			local keys = { style.core, style.motes, style.burst, style.puff, style.ring }
			for _, key in keys do
				expect({ name, key, VfxTextures.idOf(key) ~= nil }).toEqual({ name, key, true })
			end
			for _, motion in { style.moteMotion, style.burstMotion } do
				expect({ name, motion, SkillJuiceData.MOTIONS[motion] ~= nil }).toEqual({ name, motion, true })
			end
			expect({ name, style.white >= 0 and style.white <= 1 }).toEqual({ name, true })
			expect({ name, style.share >= 0 and style.share <= 1 }).toEqual({ name, true })
			expect({ name, string.match(style.glow, "^#%x%x%x%x%x%x$") ~= nil }).toEqual({ name, true })
			if style.puffColor then
				expect({ name, string.match(style.puffColor, "^#%x%x%x%x%x%x$") ~= nil }).toEqual({ name, true })
			end
		end
		-- the layers the punch adds by name
		for _, key in { "rays", "debris", "glow" } do
			expect({ key, VfxTextures.idOf(key) ~= nil }).toEqual({ key, true })
		end
		expect(SkillJuiceData.MOTIONS.cloud ~= nil and SkillJuiceData.MOTIONS.chips ~= nil).toBe(true)
	end)

	it("motions are sane: ranges in order, short lives, spreads within a half sphere", function()
		for name, m in SkillJuiceData.MOTIONS do
			expect({ name, m.speed[1] >= 0 and m.speed[1] <= m.speed[2] }).toEqual({ name, true })
			expect({ name, m.life[1] > 0 and m.life[1] <= m.life[2] and m.life[2] <= 1.5 }).toEqual({ name, true })
			expect({ name, #m.accel, m.size[1] > 0, m.size[2] >= 0 }).toEqual({ name, 3, true, true })
			expect({ name, m.spread > 0 and m.spread <= 180, m.drag >= 0 }).toEqual({ name, true, true })
		end
	end)

	it("weights grow from light to signature; only big blows throw chips, a light one never kicks", function()
		local W = SkillJuiceData.WEIGHTS
		local light, medium, heavy, signature = W.light, W.medium, W.heavy, W.signature
		for _, field in { "flare", "punch", "motes", "burst", "puff", "ring", "light" } do
			local l, m, h = (light :: any)[field], (medium :: any)[field], (heavy :: any)[field]
			expect({ field, l <= m and m < h }).toEqual({ field, true })
			expect({ field, (signature :: any)[field] >= h }).toEqual({ field, true })
		end
		-- 2026-12-23: how the body answers and our camera grow with the weight; only a signature blow zooms
		for _, field in { "shake", "stop", "lean" } do
			local last = -1
			for _, w in { light, medium, heavy, signature } do
				expect({ field, (w :: any)[field] > last }).toEqual({ field, true })
				last = (w :: any)[field]
			end
		end
		expect({ light.zoom, medium.zoom, heavy.zoom, signature.zoom }).toEqual({ nil, nil, nil, 3 })
		expect(signature.stop <= HitFx.maxHitstop).toBe(true)
		expect({ light.chips, medium.chips, heavy.chips > 0 }).toEqual({ 0, 0, true })
		expect(light.shake).toBe(0)
		-- the heaviest layer stays within one Emit of a phone (Config.Vfx.maxBurst.touch) after the phone's share
		expect(signature.burst * Config.Vfx.juice.touchShare <= Config.Vfx.maxBurst.touch).toBe(true)
		expect(signature.burst <= Config.Vfx.juice.maxParticles).toBe(true)
	end)

	it("every active skill has a weight of its own (2026-12-23), and nothing else", function()
		local counts: { [string]: number } = {}
		for _, class in CLASSES do
			for _, def in actives(class) do
				local weight = SkillJuiceData.WEIGHT_OF[def.id]
				expect({ def.id, weight ~= nil and SkillJuiceData.WEIGHTS[weight] ~= nil }).toEqual({ def.id, true })
				counts[weight] = (counts[weight] or 0) + 1
			end
		end
		for id in SkillJuiceData.WEIGHT_OF do
			local def = SkillData.get(id)
			expect({ id, def ~= nil and def.type ~= "passive" }).toEqual({ id, true })
		end
		for id in SkillJuiceData.LAST_WAVE_FULL do
			expect({ id, SkillJuiceData.WEIGHT_OF[id] ~= nil and (skill(id).hits or 1) > 1 }).toEqual({ id, true })
		end
		expect(counts).toEqual({ light = 30, medium = 36, heavy = 33, signature = 14 })
	end)
end)

describe("Skill juice of every class (owner 2026-11-10)", function()
	it(
		"every active skill: the class's look, a weight, a flare point, a punch and sounds at the cast and the blow",
		function()
			local total = 0
			for _, class in CLASSES do
				for _, def in actives(class) do
					total += 1
					local p = SkillJuice.plan(def, SkillVfx[def.id], nil)
					expect({ def.id, CLASS_STYLES[class][p.style] == true }).toEqual({ def.id, true })
					expect({ def.id, SkillJuiceData.WEIGHTS[p.weight] ~= nil }).toEqual({ def.id, true })
					local anchors = { l = true, r = true, both = true, weapon = true }
					expect({ def.id, anchors[p.anchor] == true }).toEqual({ def.id, true })
					expect({ def.id, p.flareAt == "start" or p.flareAt == "release" }).toEqual({ def.id, true })
					-- a sound when the cast starts (its own wind-up or the juice voice) and at the blow
					local castSound = Sfx.playable(`skill.{def.id}.cast`) or Sfx.playable(`skill.{def.id}.voice`)
					local blowSound = SfxRules.skillKey(def, SkillVfx[def.id].sound, Sfx.playable)
					expect({ def.id, castSound, blowSound ~= nil and Sfx.playable(blowSound :: string) }).toEqual({
						def.id,
						true,
						true,
					})
				end
			end
			expect(total >= 100).toBe(true)
		end
	)

	it(
		"each class keeps its identity: steel for the Warrior, light for the Cleric, the elements for the Mage",
		function()
			expect(plan("mightyStrike").style).toBe("steel")
			expect(plan("holyStrike").style).toBe("holy")
			expect(plan("heal").style).toBe("heal")
			expect(plan("aimedShot").style).toBe("hunt")
			expect(plan("venomArrow").style).toBe("venom")
			expect(plan("stormArrow").style).toBe("lightning")
			expect(plan("fireball").style).toBe("fire")
			expect(plan("iceShard").style).toBe("ice")
			expect(plan("chainLightning").style).toBe("lightning")
			expect(plan("arcaneDischarge").style).toBe("arcane")
			-- an adaptive look takes the weapon's element (the event's `el`)
			expect(SkillJuice.plan(skill("arcaneDischarge"), SkillVfx.arcaneDischarge, "fire").style).toBe("fire")
			expect(SkillJuice.plan(skill("mightyStrike"), SkillVfx.mightyStrike, "fire").style).toBe("steel")
		end
	)

	-- Studio round 15 (2026-12-09): under Rend the juice's flare and punch lights stacked on the heart's own and lit the
	-- floor coral; a skill drawing its own look with lights of its own (Data/SgVfxPieces cost) gets no juice light
	it("a skill flashing its own lights gets no juice light, one without any keeps it", function()
		expect(plan("rend").lit).toBe(true) -- its heart flashes
		expect(plan("execute").lit).toBe(true)
		expect(plan("thunderStrike").lit).toBe(true)
		expect(plan("doubleShot").lit).toBe(false) -- an archer's shot: no light of its own
		expect(SkillJuice.ownLight(nil)).toBe(false)
		local plain = table.clone(SkillVfx.rend) :: any
		plain.sg = nil
		expect(SkillJuice.ownLight(plain)).toBe(false) -- the shared look keeps the juice's light
	end)

	it("weights: the showpieces are signature, finishers heavy, quick and helping skills light", function()
		expect(plan("execute").weight).toBe("heavy")
		expect(plan("heartseeker").weight).toBe("signature")
		expect(plan("earthquake").weight).toBe("heavy")
		expect(plan("meteor").weight).toBe("signature")
		expect(plan("pyroblast").weight).toBe("heavy")
		expect(plan("mightyStrike").weight).toBe("medium")
		expect(plan("firebolt").weight).toBe("light")
		expect(plan("heal").weight).toBe("light")
		expect(plan("manaShield").weight).toBe("light")
		expect(plan("huntersMark").weight).toBe("light")
		expect(plan("frostTrap").weight).toBe("medium")
		expect(SkillJuice.weightOf("no such skill")).toBe("medium")
		expect(SkillJuice.lighter("signature")).toBe("heavy")
		expect(SkillJuice.lighter("heavy")).toBe("medium")
		expect(SkillJuice.lighter("medium")).toBe("light")
		expect(SkillJuice.lighter("light")).toBe("light")
		-- every blow that harms kicks our camera by its weight; helping blows only by their own shake
		for _, class in CLASSES do
			for _, def in actives(class) do
				local p = SkillJuice.plan(def, SkillVfx[def.id], nil)
				if not p.support then
					expect({ def.id, p.shake >= SkillJuiceData.WEIGHTS[p.weight].shake }).toEqual({ def.id, true })
				end
				if p.support then
					expect({ def.id, p.shake }).toEqual({ def.id, SkillVfx[def.id].shake or 0 })
				end
			end
		end
	end)

	-- 2026-12-23 (docs/zespol/animacje/E00/uderzenie-i-dzwiek.md P1, P4)
	it("the struck body answers by the weight, the element and the throw; a helping skill moves nothing", function()
		local W = SkillJuiceData.WEIGHTS
		local function answer(id: string, boss: boolean?): SkillJuice.Answer
			return SkillJuice.answer(skill(id), boss == true) :: SkillJuice.Answer
		end
		local strike = answer("mightyStrike")
		expect({ strike.stop, strike.lean, strike.pull, strike.flash }).toEqual({
			W.medium.stop,
			W.medium.lean,
			false,
			nil,
		})
		-- ice stands longer and gives less, lightning flashes twice, the Cleric's light is golden
		local nova = answer("frostNova")
		expect(nova.stop).toBeNear(W.heavy.stop * 1.4, 1e-9)
		expect(nova.lean < W.heavy.lean * HitFx.throwLean).toBe(true)
		expect((answer("lightningBolt").flash :: any).twice).toBe(true)
		expect(answer("holyStrike").flash).toEqual(HitFx.byElement.light)
		-- a throw leans more, a pull the other way; a boss is neither thrown nor pulled
		expect(answer("rebuke").lean > answer("rebuke", true).lean).toBe(true)
		expect({ answer("drive").pull, answer("drive", true).pull }).toEqual({ true, false })
		expect(answer("warStomp", true).bossFlash).toBe(0.22)
		for _, class in CLASSES do
			for _, def in actives(class) do
				local a = answer(def.id)
				expect({ def.id, a.lean <= HitFx.leanMax, a.stop <= HitFx.maxHitstop + 0.01 }).toEqual({
					def.id,
					true,
					true,
				})
				if SkillJuiceData.SUPPORT[def.type] then
					expect({ def.id, a.stop, a.lean }).toEqual({ def.id, 0, 1 })
				end
			end
		end
	end)

	it(
		"the answer and the shake wait for the picture: Judgement's sword, not a blow the server itself holds",
		function()
			expect(SkillJuice.answerDelay(skill("judgement"), SkillVfx.judgement)).toBe(0.13)
			expect(SkillJuice.answerDelay(skill("hammerOfHeaven"), SkillVfx.hammerOfHeaven)).toBe(0) -- its damage lands with it
			expect(SkillJuice.answerDelay(skill("charge"), SkillVfx.charge)).toBe(0)
			expect(SkillJuice.answerDelay(skill("drive"), SkillVfx.drive)).toBe(0) -- the drag comes first
			expect(SkillJuice.answerDelay(skill("arrowRain"), SkillVfx.arrowRain)).toBe(SkillVfx.arrowRain.coreDelay)
			expect(SkillJuice.answerDelay(skill("mightyStrike"), nil)).toBe(0)
		end
	)

	it("later waves shake half as hard, the last blow of Titan's Wrath in full; its caster hardly stops", function()
		expect(SkillJuice.waveShake("titansWrath", 0.7, 1, 3)).toBeNear(0.2625, 1e-9)
		expect(SkillJuice.waveShake("titansWrath", 0.7, 2, 3)).toBeNear(0.35, 1e-9)
		expect(SkillJuice.waveShake("titansWrath", 0.7, 3, 3)).toBe(0.7)
		expect(SkillJuice.waveShake("titansWrath", 0.7, 3, 4)).toBeNear(0.35, 1e-9) -- the fourth blow is the last
		expect(SkillJuice.waveShake("bladeWhirl", 0.2, 3, 3)).toBeNear(0.1, 1e-9)
		expect(SkillJuice.waveShake("cleave", nil, 2, 3)).toBeNil()
		local W = SkillJuiceData.WEIGHTS
		expect(SkillJuice.casterStop(skill("titansWrath"), W.signature.stop)).toBe(W.light.stop)
		expect(SkillJuice.casterStop(skill("execute"), W.heavy.stop)).toBe(W.heavy.stop)
	end)

	it("the flare shows at the hand or the weapon; a gathered spell flares when it is let go", function()
		expect(plan("mightyStrike").anchor).toBe("weapon")
		expect(plan("aimedShot").anchor).toBe("l") -- the bow hand
		expect(plan("frostTrap").anchor).toBe("r") -- the throwing hand
		expect(plan("heal").anchor).toBe("l")
		expect(plan("fireball").anchor).toBe("l") -- SkillVfx launch
		expect(plan("aimedShot").flareAt).toBe("release") -- lmCharge gathers first
		-- owner 2026-12-08: Mighty Strike's signature winds up first (castFx), so its flare waits the blow; a look
		-- without a gathering flares at the start
		expect(plan("mightyStrike").flareAt).toBe("release")
		local bare = table.clone(SkillVfx.mightyStrike :: any)
		bare.castFx = nil
		expect(SkillJuice.plan(skill("mightyStrike"), bare, nil).flareAt).toBe("start")
	end)
end)

describe("Skill juice sounds (owner 2026-11-10)", function()
	it("every active skill has its own cast voice; no two skills of a class share one", function()
		for _, class in CLASSES do
			local seen: { [string]: string } = {}
			for _, def in actives(class) do
				local key = `skill.{def.id}.voice`
				local d = Sfx.get(key)
				expect({ key, d ~= nil and #d.ids == 1 }).toEqual({ key, true })
				if d then
					local voice = `{d.ids[1]}@{d.pitch[1]}`
					expect({ key, seen[voice] }).toEqual({ key, nil })
					seen[voice] = def.id
					expect({ key, d.volume < 0.65 }).toEqual({ key, true }) -- under the blow's own sound
				end
			end
		end
	end)

	it("voices use only sound files already checked in docs/ASSETS.md", function()
		local assets = fs.readFile("docs/ASSETS.md")
		local used: { [string]: boolean } = {}
		for _, key in Sfx.keys("skill.") do
			if string.match(key, "%.voice$") or string.sub(key, 1, 13) == "skill.impact." then
				for _, id in Sfx.defs[key].ids do
					used[id] = true
				end
			end
		end
		for name, id in Sfx.VOICE_IDS do
			expect({ name, string.find(assets, id, 1, true) ~= nil }).toEqual({ name, true })
		end
		for id in used do
			expect({ id, string.find(assets, id, 1, true) ~= nil }).toEqual({ id, true })
		end
		for style, voice in SkillJuiceData.VOICES do
			for _, name in voice.ids do
				expect({ style, name, Sfx.VOICE_IDS[name] ~= nil }).toEqual({ style, name, true })
			end
		end
	end)

	it(
		"the cast voice plays without a wind-up of the skill's own and only when the blow does not follow at once",
		function()
			local playable = function(key: string): boolean
				return key == "skill.a.voice" or key == "skill.b.voice" or key == "skill.b.cast"
			end
			local gap = Config.Vfx.juice.voiceGap
			expect(SkillJuice.voiced("a", gap, playable)).toBe(true)
			expect(SkillJuice.voiced("a", gap * 0.5, playable)).toBe(false) -- the blow's own sound says it
			expect(SkillJuice.voiced("a", nil, playable)).toBe(false)
			expect(SkillJuice.voiced("b", 1, playable)).toBe(false) -- its own wind-up plays instead
			expect(SkillJuice.voiced("c", 1, playable)).toBe(false) -- no voice
			expect(SkillJuice.voiced("mightyStrike", 0.3, Sfx.playable)).toBe(true)
			expect(SkillJuice.voiced("earthquake", 0.48, Sfx.playable)).toBe(false) -- skill.earthquake.cast
		end
	)

	it("spells sound where their projectile lands; arrows and steel keep the hit material", function()
		for _, style in { "fire", "ice", "lightning", "arcane", "holy", "venom" } do
			expect({ style, SkillJuice.impactKey(style, Sfx.playable) }).toEqual({ style, `skill.impact.{style}` })
		end
		expect(SkillJuice.impactKey("hunt", Sfx.playable)).toBeNil()
		expect(SkillJuice.impactKey("steel", Sfx.playable)).toBeNil()
	end)
end)

describe("Skill juice budgets (owner 2026-11-10)", function()
	it("particles scale with the graphics level, far away, another player's skill and a phone", function()
		local high = SkillJuice.count(20, "high", false, true, false)
		local medium = SkillJuice.count(20, "medium", false, true, false)
		local low = SkillJuice.count(20, "low", false, true, false)
		expect(high).toBe(20)
		expect(medium).toBe(math.floor(20 * GraphicsLevel.get("medium").particles + 0.5))
		expect(low < medium and medium < high).toBe(true)
		expect(SkillJuice.count(20, "high", true, true, false)).toBe(10) -- far away / simple
		expect(SkillJuice.count(20, "high", false, false, false) < high).toBe(true) -- someone else's
		expect(SkillJuice.count(20, "high", false, true, true) < high).toBe(true) -- a phone
		expect(SkillJuice.count(20, "high", false, true, false, 12)).toBe(12) -- the device's cap
		expect(SkillJuice.count(500, "high", false, true, false)).toBe(Config.Vfx.juice.maxParticles)
		expect(SkillJuice.count(0, "high", false, true, false)).toBe(0)
		expect(SkillJuice.count(2, "low", true, false, true)).toBe(1) -- never nothing when asked for some
	end)

	it("lights: near, never on low; our own skills, others' only heavy", function()
		expect(SkillJuice.lightOn("high", false, true, "light")).toBe(true)
		expect(SkillJuice.lightOn("high", false, false, "medium")).toBe(false)
		expect(SkillJuice.lightOn("high", false, false, "heavy")).toBe(true)
		expect(SkillJuice.lightOn("high", true, true, "heavy")).toBe(false)
		expect(SkillJuice.lightOn("low", false, true, "heavy")).toBe(false)
	end)

	it("a blow shakes cameras near it: others' half and fading, our own wherever it lands", function()
		local range = Config.Vfx.juice.shakeRange
		expect(SkillJuice.shakeAt(0.4, 0, false)).toBeNear(0.4 * Config.Vfx.juice.othersShake, 1e-9)
		expect(SkillJuice.shakeAt(0.4, range, false)).toBe(0)
		expect(SkillJuice.shakeAt(0.4, range * 2, false)).toBe(0)
		expect(SkillJuice.shakeAt(0.4, 0, true)).toBeNear(0.4, 1e-9)
		expect(SkillJuice.shakeAt(0.4, range * 2, true)).toBeNear(0.4 * Config.Vfx.juice.ownFloor, 1e-9)
		expect(SkillJuice.shakeAt(nil, 0, true)).toBe(0)
		expect(SkillJuice.shakeAt(0, 0, true)).toBe(0)
	end)
end)

-- Owner 2026-11-10 (DECYZJE: fewer particles on lower graphics, on a phone and for other players; in group fights on a
-- phone the juice took the shared effect pools, so skill pieces, hit sparks and boss breaths were dropped).
describe("The juice gives way (owner 2026-11-10)", function()
	local SkillLooks = require("./SkillLooks")

	local function view(own: boolean, simple: boolean): SkillJuice.View
		return { quality = "high", simple = simple, own = own, touch = false }
	end
	local OWN, OWN_FAR = view(true, false), view(true, true)
	local OTHERS, OTHERS_FAR = view(false, false), view(false, true)

	local function occurrences(text: string, needle: string): number
		local n, from = 0, 1
		while true do
			local at = string.find(text, needle, from, true)
			if not at then
				return n
			end
			n += 1
			from = at + #needle
		end
	end

	it("motes, puff and chips only for our own skills near the camera, no spray for others' far ones", function()
		-- a layer the cast goes without counts 0, so it takes no holder at all
		expect(SkillJuice.count(10, "high", false, true, false, nil, "motes")).toBe(10)
		expect(SkillJuice.count(10, "high", true, true, false, nil, "motes")).toBe(0) -- our own far / low
		expect(SkillJuice.count(10, "high", false, false, false, nil, "motes")).toBe(0) -- someone else's
		for _, layer in { "puff", "chips" } do
			expect({ layer, SkillJuice.count(9, "low", false, true, true, nil, layer) > 0 }).toEqual({ layer, true })
			expect({ layer, SkillJuice.count(9, "high", true, true, false, nil, layer) }).toEqual({ layer, 0 })
			expect({ layer, SkillJuice.count(9, "high", false, false, false, nil, layer) }).toEqual({ layer, 0 })
		end
		expect(SkillJuice.count(16, "low", true, true, true, nil, "burst") > 0).toBe(true) -- our own far: the spray
		expect(SkillJuice.count(16, "high", false, false, false, nil, "burst") > 0).toBe(true) -- others' near
		expect(SkillJuice.count(16, "high", true, false, false, nil, "burst")).toBe(0) -- others' far: none
		-- a count without a layer and the cores (no optional layer) always play
		expect(SkillJuice.count(16, "high", true, false, false) > 0).toBe(true)
		expect(SkillJuice.layerOn(nil, true, false)).toBe(true)
		expect(SkillJuice.layerOn("rays", true, false)).toBe(true)
	end)

	it("a flare: its core always, motes and a light for our own cast near the camera", function()
		local own = SkillJuice.flareLayers("medium", OWN)
		expect(own.motes > 0 and own.light).toBe(true)
		local others = SkillJuice.flareLayers("medium", OTHERS)
		expect({ others.motes, others.light }).toEqual({ 0, false })
		expect(SkillJuice.flareLayers("heavy", OTHERS).light).toBe(true) -- others' heavy casts still light up
		local far = SkillJuice.flareLayers("heavy", OWN_FAR)
		expect({ far.motes, far.light }).toEqual({ 0, false })
	end)

	it("a punch: everything for our own blow near the camera, the core, spray and ring for others'", function()
		local own = SkillJuice.punchLayers("steel", "heavy", OWN, false, false)
		expect({ own.spray > 0, own.puff > 0, own.chips > 0, own.ring, own.light, own.arcs, own.rays }).toEqual({
			true,
			true,
			true,
			true,
			true,
			0,
			false,
		})
		local others = SkillJuice.punchLayers("steel", "heavy", OTHERS, false, false)
		expect({ others.spray > 0, others.puff, others.chips, others.ring, others.light }).toEqual({
			true,
			0,
			0,
			true,
			true,
		})
		local far = SkillJuice.punchLayers("lightning", "heavy", OTHERS_FAR, false, false)
		expect({ far.spray, far.arcs, far.rays, far.light, far.ring }).toEqual({ 0, 0, false, false, true })
		expect(SkillJuice.punchLayers("lightning", "heavy", OWN, false, false).arcs).toBe(2)
		expect(SkillJuice.punchLayers("lightning", "medium", OTHERS, false, false).arcs).toBe(1)
		expect(SkillJuice.punchLayers("lightning", "light", OWN, false, false).arcs).toBe(0)
		expect(SkillJuice.punchLayers("lightning", "heavy", OWN, true, false).arcs).toBe(0) -- a helping blow
		local holy = SkillJuice.punchLayers("holy", "medium", OWN, false, false)
		expect({ holy.rays, holy.puff, holy.chips }).toEqual({ true, 0, 0 })
		expect(SkillJuice.punchLayers("holy", "medium", OWN_FAR, false, false).rays).toBe(false)
	end)

	it("a later wave, strike or shot of the same cast flashes only its core and ring", function()
		for style, s in SkillJuiceData.STYLES do
			for weight in SkillJuiceData.WEIGHTS do
				for _, v in { OWN, OWN_FAR, OTHERS, OTHERS_FAR } do
					for _, support in { false, true } do
						local cost = SkillLooks.juiceOf(nil, SkillJuice.punchLayers(style, weight, v, support, true))
						expect({ style, weight, cost }).toEqual({
							style,
							weight,
							{ emitters = 1, beams = 0, lights = 0, decals = if s.ring then 1 else 0 },
						})
					end
				end
			end
		end
	end)

	-- review: Meteor Storm's first rock lands about 1.35 s after its cast, the GCD is 0.5 s
	it("a storm's first strike is kept per caster and skill: a skill cast meanwhile does not take it", function()
		local storms: SkillJuice.Storms = {}
		SkillJuice.stormCast(storms, "mage", "meteorStorm")
		-- the Mage casts Fireball while the first rock still falls; another Mage's storm is not ours
		expect(SkillJuice.firstStrike(storms, "mage", "fireball")).toBe(false)
		expect(SkillJuice.firstStrike(storms, "other", "meteorStorm")).toBe(false)
		expect(SkillJuice.firstStrike(storms, "mage", "meteorStorm")).toBe(true)
		-- the later rocks, a strike without a caster, nothing kept once struck
		expect(SkillJuice.firstStrike(storms, "mage", "meteorStorm")).toBe(false)
		expect(SkillJuice.firstStrike(storms, nil, "meteorStorm")).toBe(false)
		expect(next(storms)).toBeNil()
		-- two storms of one caster wait apart; a new cast opens again
		SkillJuice.stormCast(storms, "mage", "meteorStorm")
		SkillJuice.stormCast(storms, "mage", "tempest")
		expect(SkillJuice.firstStrike(storms, "mage", "tempest")).toBe(true)
		expect(SkillJuice.firstStrike(storms, "mage", "meteorStorm")).toBe(true)
		-- the client keeps the storms apart from the caster's last cast
		local vfx = fs.readFile("src/client/Controllers/VfxController.luau")
		expect(string.find(vfx, "SkillJuice.stormCast(stormsAwaiting, id, skill.id)", 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "SkillJuice.firstStrike(stormsAwaiting,", 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "cast.struck", 1, true)).toBeNil()
	end)

	-- review: Snarefield's five snares landed together, each with a full punch (17 emitters, 6 lights, 5 rings of one
	-- cast); a chain's links, a heal's further targets and the springs of one trap the same way
	it("the punches of one cast landing together: one in full, Config.Vfx.juice.beats beats, then none", function()
		local cfg = Config.Vfx.juice
		local function run(moments: SkillJuice.Moments, key: string, times: { number }, later: boolean): { string }
			local out = {}
			for _, t in times do
				table.insert(out, SkillJuice.momentPunch(moments, key, t, later))
			end
			return out
		end
		-- what n punches of one moment play: the first in full (unless later), then cfg.beats beats, then none
		local function moment(n: number, later: boolean): { string }
			local out = {}
			for i = 1, n do
				local beat = if later then i else i - 1
				table.insert(out, if beat == 0 then "full" elseif beat <= cfg.beats then "beat" else "none")
			end
			return out
		end
		local moments: SkillJuice.Moments = {}
		local snares = SkillJuice.momentKey("hunter", "snarefield")
		expect(run(moments, snares, { 10, 10, 10, 10, 10 }, false)).toEqual(moment(5, false)) -- one frame
		local links = {}
		for i = 1, 8 do
			table.insert(links, 20 + (i - 1) * 0.06) -- a chain's links, 0.06 s apart
		end
		expect(run(moments, SkillJuice.momentKey("mage", "chainLightning"), links, false)).toEqual(moment(8, false))
		-- once `together` passed a new moment opens: a snare springing later punches in full again
		expect(run(moments, snares, { 10 + cfg.together + 0.01 }, false)).toEqual({ "full" })
		-- later waves and strikes (Frozen Orb's 0.4 s apart) keep the beat, each in a moment of its own; later punches
		-- of one moment (a trap's further snares, a chain's further links) stop at the beats
		local orb = SkillJuice.momentKey("mage", "frozenOrb")
		expect(run(moments, orb, { 30, 30.4, 30.8, 31.2 }, true)).toEqual({ "beat", "beat", "beat", "beat" })
		expect(run(moments, orb, { 35, 35, 35, 35 }, true)).toEqual(moment(4, true))
		-- a storm's opening keeps the beat, its first bolt a frame later still punches in full
		local tempest = SkillJuice.momentKey("mage", "tempest")
		expect(SkillJuice.momentPunch(moments, tempest, 40, true)).toBe("beat")
		expect(SkillJuice.momentPunch(moments, tempest, 40.02, false)).toBe("full")
		-- other casters and other skills have moments of their own; moments that passed are forgotten
		expect(SkillJuice.momentPunch(moments, SkillJuice.momentKey("other", "tempest"), 40.03, false)).toBe("full")
		expect(SkillJuice.momentPunch(moments, SkillJuice.momentKey("mage", "fireball"), 40.04, false)).toBe("full")
		SkillJuice.momentPunch(moments, tempest, 50, true)
		local live = 0
		for _ in moments do
			live += 1
		end
		expect(live).toBe(1)
		-- Snarefield at its peak (our own, near, high): the flare, one full punch and two beats instead of five punches
		local snarefield = SkillLooks.juiceCost(skill("snarefield"), SkillVfx.snarefield, false)
		expect(snarefield).toEqual({ emitters = 6 + cfg.beats, beams = 0, lights = 2, decals = 1 + cfg.beats })
	end)

	it("one cast's juice at its peak stays within Config.Vfx.juice.perCast (every style, weight and view)", function()
		local budget = Config.Vfx.juice.perCast
		local worst = { emitters = 0, beams = 0, lights = 0, decals = 0 }
		local cases = 0
		for style in SkillJuiceData.STYLES do
			for weight in SkillJuiceData.WEIGHTS do
				for _, quality in { "low", "medium", "high" } do
					for _, touch in { false, true } do
						for _, own in { true, false } do
							for _, simple in { false, true } do
								for _, support in { false, true } do
									local v: SkillJuice.View = {
										quality = quality,
										simple = simple,
										own = own,
										touch = touch,
										cap = if touch then Config.Vfx.maxBurst.touch else Config.Vfx.maxBurst.desktop,
									}
									local cost = SkillLooks.juiceOf(
										SkillJuice.flareLayers(weight, v),
										SkillJuice.punchLayers(style, weight, v, support, false)
									)
									-- and the beats that may land with it (core and ring, a step lighter)
									local beat = SkillLooks.juiceOf(
										nil,
										SkillJuice.punchLayers(style, SkillJuice.lighter(weight), v, support, true)
									)
									cost.emitters += beat.emitters * Config.Vfx.juice.beats
									cost.beams += beat.beams * Config.Vfx.juice.beats
									cost.lights += beat.lights * Config.Vfx.juice.beats
									cost.decals += beat.decals * Config.Vfx.juice.beats
									worst.emitters = math.max(worst.emitters, cost.emitters)
									worst.beams = math.max(worst.beams, cost.beams)
									worst.lights = math.max(worst.lights, cost.lights)
									worst.decals = math.max(worst.decals, cost.decals)
									cases += 1
								end
							end
						end
					end
				end
			end
		end
		expect(cases > 100).toBe(true)
		expect({
			worst.emitters <= budget.emitters,
			worst.beams <= budget.beams,
			worst.lights <= budget.lights,
			worst.decals <= budget.decals,
		}).toEqual({ true, true, true, true })
		-- another player's far cast: the cores of the flare, the punch and its beats, and their rings, nothing else
		local beats = Config.Vfx.juice.beats
		local far = SkillLooks.juiceCost(skill("mightyStrike"), SkillVfx.mightyStrike, false, OTHERS_FAR)
		expect(far).toEqual({ emitters = 2 + beats, beams = 0, lights = 0, decals = 1 + beats })
	end)

	it("the juice keeps a reserve of every device limit for the skills' own pieces", function()
		-- the reserve rounds up; room stops short of it
		expect(SkillJuice.reserve(24, 0.4)).toBe(10)
		expect(SkillJuice.reserve(48, 0.4)).toBe(20)
		expect(SkillJuice.reserve(10, 0.5)).toBe(5)
		expect(SkillJuice.reserve(6, 0.5)).toBe(3)
		expect(SkillJuice.reserve(7, 0)).toBe(0)
		expect(SkillJuice.reserve(7, 1.5)).toBe(7)
		expect(SkillJuice.reserve(0, 0.5)).toBe(0)
		expect(SkillJuice.room(13, 24, 0.4)).toBe(true)
		expect(SkillJuice.room(14, 24, 0.4)).toBe(false)
		expect(SkillJuice.room(30, 24, 0.4)).toBe(false)
		expect(SkillJuice.room(0, 0, 0.5)).toBe(false)
		expect(SkillJuice.room(5, 6, 0)).toBe(true)
		-- on every device the reserve holds one cast's own pieces and the rest one cast's juice (Config.Vfx.juice.perCast;
		-- its ground ring is a ground image, on the beam limit). Emitters and lights: Config.Vfx.perCast. The beam limit
		-- also carries the pieces' ground images (Vfx/Pool: a "surface" holder counts as a beam), which perCast keeps in
		-- its decals column with the real decals, so 3 beams and 3 ground images within perCast would not fit a phone's
		-- 5: there every skill's own beams and ground images must fit (SkillLooks.beamLoadOf)
		local reserve = Config.Vfx.juice.reserve
		local pieces, juice = Config.Vfx.perCast, Config.Vfx.juice.perCast
		local looks = 0
		for _, device in { "desktop", "touch" } do
			local rows = {
				{ "emitters", Config.Vfx.maxEmitters[device], juice.emitters },
				{ "beams", Config.Vfx.maxBeams[device], juice.beams + juice.decals },
				{ "lights", Config.Vfx.maxLights[device], juice.lights },
			}
			for _, row in rows do
				local name, limit, juiceNeed = row[1], row[2], row[3]
				local kept = SkillJuice.reserve(limit, reserve[name])
				expect({ device, name, limit - kept >= juiceNeed }).toEqual({ device, name, true })
				if name == "beams" then
					for id, entry in SkillVfx do
						looks += 1
						expect({ device, id, SkillLooks.beamLoadOf(entry) <= kept }).toEqual({ device, id, true })
					end
				else
					local piecesNeed = if name == "emitters" then pieces.emitters else pieces.lights
					expect({ device, name, kept >= piecesNeed }).toEqual({ device, name, true })
				end
			end
		end
		-- every look was checked on both devices; a ring is a ground image, cracks and a ground decal real decals (the
		-- decals limit)
		expect(looks > 100).toBe(true)
		expect(SkillLooks.beamLoadOf({ impact = { "shockwave", "cracks", "groundDecal", "beam" } } :: any)).toBe(2)
		for name in SkillLooks.DECAL_PIECES do
			local cost = SkillLooks.PIECE_COST[name]
			expect({ name, cost ~= nil and cost.decals > 0 }).toEqual({ name, true })
		end
	end)

	it("the client asks before every layer and cuts a cast short on a fizzle or the caster's death", function()
		local juice = fs.readFile("src/client/Vfx/Juice.luau")
		expect(occurrences(juice, 'room("emitters")')).toBe(2) -- every core (flash) and particle layer (layer)
		expect(occurrences(juice, 'room("lights")')).toBe(1) -- fadingLight
		expect(occurrences(juice, 'room("beams")')).toBe(2) -- the ring and every arc
		expect(occurrences(juice, "SkillJuice.flareLayers(")).toBe(1)
		expect(occurrences(juice, "SkillJuice.punchLayers(")).toBe(1)
		local pool = fs.readFile("src/client/Vfx/Pool.luau")
		expect(string.find(pool, "function Pool.used(", 1, true) ~= nil).toBe(true)
		local vfx = fs.readFile("src/client/Controllers/VfxController.luau")
		-- the definition, a fizzle, a death: aimEnd cuts nothing (a shot that leaves sends it too)
		expect(occurrences(vfx, "cutShort(")).toBe(3)
		expect(string.find(vfx, "cutShort(casterKey(data))", 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "HealthChanged", 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "if cutOff() or", 1, true) ~= nil).toBe(true) -- the release flare
		expect(string.find(vfx, "cancelled = cutOff", 1, true) ~= nil).toBe(true) -- the gathering's pop
		local hunterMage = fs.readFile("src/client/Vfx/LmHunterMage.luau")
		expect(string.find(hunterMage, "ctx.cancelled", 1, true) ~= nil).toBe(true)
		-- every punch asks its moment (the beat plays as `later`); further targets and a storm's opening only keep the
		-- beat
		expect(occurrences(vfx, "SkillJuice.momentPunch(punchMoments,")).toBe(1)
		expect(string.find(vfx, 'later = verdict == "beat"', 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "local later = lighter or entry.strike ~= nil", 1, true) ~= nil).toBe(true)
		expect(string.find(vfx, "simple, i > 1, i > 1)", 1, true) ~= nil).toBe(true) -- a chain's further links
	end)
end)

describe("Camera kick (owner 2026-11-10)", function()
	local function kick(amp: number, start: number, seconds: number, seed: number): CameraShake.Kick
		return { amp = amp, start = start, seconds = seconds, seed = seed }
	end

	it("the size follows the strength, the Hit feel option and the graphics level", function()
		local full = CameraShake.amp(0.5, 1, "high")
		expect(full).toBeNear(0.5 * Config.Vfx.shake.studs, 1e-9)
		expect(CameraShake.amp(0.5, nil, "high")).toBeNear(full, 1e-9)
		expect(CameraShake.amp(0.5, 0, "high")).toBe(0) -- the option off
		expect(CameraShake.amp(0.5, 0.5, "high")).toBeNear(full * 0.5, 1e-9)
		local low, medium = CameraShake.amp(0.5, 1, "low"), CameraShake.amp(0.5, 1, "medium")
		expect(low < medium and medium < full).toBe(true)
		expect(CameraShake.amp(0.5, 1, "unknown")).toBeNear(full, 1e-9)
		expect(CameraShake.amp(9, 1, "high")).toBeNear(Config.Vfx.shake.maxStrength * Config.Vfx.shake.studs, 1e-9)
		expect(CameraShake.amp(-1, 1, "high")).toBe(0)
		expect(CameraShake.seconds(1) > CameraShake.seconds(0.2)).toBe(true)
		expect(CameraShake.seconds(1) <= 0.6).toBe(true) -- a kick, not a sway
	end)

	it("a kick fades from its start to its end and never moves the camera past the cap", function()
		local k = kick(1, 10, 0.3, 1.3)
		expect(CameraShake.envelope(k, 0)).toBe(1)
		expect(CameraShake.envelope(k, 0.15) < 1 and CameraShake.envelope(k, 0.15) > 0).toBe(true)
		expect(CameraShake.envelope(k, 0.3)).toBe(0)
		expect(CameraShake.envelope(k, -0.1)).toBe(0)
		local x, y = CameraShake.offset({}, 10)
		expect({ x, y }).toEqual({ 0, 0 })
		local many = {}
		for i = 1, 12 do
			table.insert(many, kick(2, 0, 0.5, i))
		end
		local moved = false
		for t = 0, 0.5, 0.01 do
			local ox, oy = CameraShake.offset(many, t)
			expect(math.abs(ox) <= Config.Vfx.shake.maxStuds and math.abs(oy) <= Config.Vfx.shake.maxStuds).toBe(true)
			if math.abs(ox) > 0.05 or math.abs(oy) > 0.05 then
				moved = true
			end
		end
		expect(moved).toBe(true)
		-- the same kicks at the same moment give the same offset (no hidden randomness)
		local ax, ay = CameraShake.offset({ kick(0.5, 0, 0.3, 2) }, 0.07)
		local bx, by = CameraShake.offset({ kick(0.5, 0, 0.3, 2) }, 0.07)
		expect({ ax, ay }).toEqual({ bx, by })
	end)

	-- 2026-12-23: the zoom of our own signature blow
	it(
		"the zoom closes in fast, comes back to nothing and is never more than zoomMax; none with the option off",
		function()
			local cfg = Config.Vfx.shake
			expect(CameraShake.zoomSize(3, 1)).toBe(3)
			expect(CameraShake.zoomSize(3, 0)).toBe(0)
			expect(CameraShake.zoomSize(3, 0.5)).toBeNear(1.5, 1e-9)
			expect(CameraShake.zoomSize(3, 1.5)).toBe(cfg.zoomMax)
			expect(CameraShake.zoomEnvelope(0)).toBe(0)
			expect(CameraShake.zoomEnvelope(cfg.zoomIn)).toBe(1)
			local last = 1
			for t = cfg.zoomIn, cfg.zoomIn + cfg.zoomOut - 0.001, 0.01 do
				local share = CameraShake.zoomEnvelope(t) :: number
				expect(share <= last + 1e-9 and share >= 0).toBe(true)
				last = share
			end
			expect(CameraShake.zoomEnvelope(cfg.zoomIn + cfg.zoomOut)).toBeNil()
			expect(cfg.zoomIn + cfg.zoomOut <= 0.3 + 1e-9).toBe(true)
		end
	)

	it("prune drops the kicks that ended", function()
		local list = { kick(1, 0, 0.2, 1), kick(1, 0, 0.5, 2), kick(1, 0.3, 0.2, 3) }
		expect(CameraShake.prune(list, 0.25)).toBe(2)
		expect(CameraShake.prune(list, 0.6)).toBe(0)
		expect(#list).toBe(0)
	end)
end)
