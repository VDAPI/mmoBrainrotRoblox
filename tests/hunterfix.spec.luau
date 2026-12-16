--!strict
-- Przegląd Łowcy A (2026-12-16): shot modifiers only on a valid target and their spending only on a landed hit (K1,
-- W2), Quarry Trail through HunterFocusService.GrantCharge (W1), the falcon scan's guard and mark cleanup (W3, D3).
-- The server files are read as text (no Roblox runtime in Lune); Logic/Falcon.sweep is tested as code.

local fs = require("@lune/fs")
local Falcon = require("../src/shared/Logic/Falcon")
local T = require("./Test")

local function has(source: string, literal: string): boolean
	return string.find(source, literal, 1, true) ~= nil
end

local function at(source: string, literal: string): number
	local i = string.find(source, literal, 1, true)
	assert(i, literal)
	return i
end

local function dealDamage(source: string): string
	local start = at(source, "function CombatService.DealDamage(")
	local stop = string.find(source, "\ntryCounter = function", start, true)
	assert(stop, "end of DealDamage")
	return string.sub(source, start, stop)
end

T.describe("hunterfix: shot modifiers after the target checks (K1, W2)", function()
	local combat = fs.readFile("src/server/Services/CombatService.luau")
	local deal = dealDamage(combat)

	T.it("checks CanAttack and a living monster before nextShot and the shot modifiers", function()
		local check = at(deal, "or not PvpService.CanAttack(player, targetEntity.player)")
		local alive = at(deal, "if not targetEntity.monster or not targetEntity.monster:IsAlive() then")
		local nextShot = at(deal, 'StatusEffectService.Consume(selfEntity, "nextShot")')
		local loop = at(deal, "for _, modifier in shotModifiers do")
		T.expect(check < nextShot and alive < nextShot and nextShot < loop).toBe(true)
	end)

	T.it("runs the landed callbacks only for a hit that is not dodged, before PlayerHit", function()
		local callbacks = at(deal, "if landed and not result.dodged then")
		local hit = at(deal, "CombatService.PlayerHit:Fire(player, targetEntity, result, options)")
		local pierce = at(deal, "shotPierce[player] = if pierce > 0 and not result.dodged then pierce else nil")
		T.expect(callbacks < hit and hit < pierce).toBe(true)
	end)

	T.it("lets no basic attack swing at a player one may not attack", function()
		local start = at(combat, "local function tryBasicAttack(")
		local body = string.sub(combat, start, at(combat, "-- Monster -> player"))
		T.expect(has(body, 'target.kind == "player" and not (target.player and PvpService.CanAttack(')).toBe(true)
	end)

	T.it("spends Focus, Momentum, Venom Burst and Weak Spot only in the landed callback", function()
		local focus = fs.readFile("src/server/Services/HunterFocusService.luau")
		local fm = string.sub(
			focus,
			at(focus, "local function shotModifier("),
			at(focus, "function HunterFocusService.GrantCharge")
		)
		T.expect(at(fm, "local function landed()") < at(fm, 'StatusEffectService.UseStack(entity, "focus")')).toBe(true)
		local momentum = fs.readFile("src/server/Services/HunterMomentumService.luau")
		local mm = string.sub(momentum, at(momentum, "local function shotModifier("))
		T.expect(at(mm, "local function landed()") < at(mm, "HunterMomentum.spend(")).toBe(true)
		local venom = fs.readFile("src/server/Services/HunterVenomService.luau")
		local vm = string.sub(venom, at(venom, "local function shotModifier("))
		T.expect(at(vm, "local stacks = countAll(player, target)") < at(vm, "local taken = takeAll(player, target)"))
			.toBe(true)
		T.expect(has(vm, "return mul, nil, nil, burst")).toBe(true)
		local marks = fs.readFile("src/server/Services/HunterMarksmanService.luau")
		T.expect(has(marks, "HunterMarksman.weakSpot(probe,")).toBe(true)
		T.expect(has(marks, "return mul, crit, nil, landed")).toBe(true)
	end)
end)

T.describe("hunterfix: Quarry Trail within the Focus limit (W1)", function()
	T.it("grants through HunterFocusService and never applies a second focus entry", function()
		local trophy = fs.readFile("src/server/Services/TrophyService.luau")
		T.expect(has(trophy, "HunterFocusService.GrantCharge(player)")).toBe(true)
		T.expect(has(trophy, 'Apply(entity, "focus"')).toBe(false)
		local focus = fs.readFile("src/server/Services/HunterFocusService.luau")
		local grant = string.sub(focus, at(focus, "function HunterFocusService.GrantCharge"))
		grant = string.sub(grant, 1, at(grant, "\nend\n"))
		T.expect(has(grant, "if not holders[player] then")).toBe(true)
		T.expect(has(grant, "if charges < max then")).toBe(true)
		T.expect(has(grant, "give(player, entity, charges + 1, max)")).toBe(true)
	end)
end)

T.describe("hunterfix: the falcon scan and its marks (W3, D3)", function()
	T.it("guards the scan with pcall and drops every guard when it fails", function()
		local falcon = fs.readFile("src/server/Services/HunterFalconService.luau")
		T.expect(has(falcon, "local ok, found = pcall(scanGuards :: any)")).toBe(true)
		T.expect(has(falcon, "local ok, err = pcall(scan :: any)")).toBe(true)
		T.expect(has(falcon, "Companion.forgetTarget(info.entityId)")).toBe(true)
	end)

	T.it("sweep drops expired marks and empty entries, keeps live ones", function()
		local marks: any = {}
		Falcon.mark(marks, "m1", "a", 0)
		Falcon.mark(marks, "m2", "a", 0)
		Falcon.mark(marks, "m2", "b", 100)
		Falcon.sweep(marks, 50)
		T.expect(marks.m1).toBe(nil)
		T.expect(marks.m2 ~= nil and marks.m2.a == nil and marks.m2.b ~= nil).toBe(true)
	end)
end)
