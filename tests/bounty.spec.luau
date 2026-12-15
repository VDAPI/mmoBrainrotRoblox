--!strict
-- Audit pvp_strefy P3 / P7 (2026-12-15): the killer's brand, the wanted poster and its reward, the remembered foes
-- (Logic/Bounty, Data/Bounty).

local Bounty = require("../src/shared/Logic/Bounty")
local Data = require("../src/shared/Data/Bounty")
local T = require("./Test")

local describe, it, expect = T.describe, T.it, T.expect

local NOW = 1_000_000

describe("Bounty: which kills brand (P3)", function()
	it("a victim's hit within the window makes a fair fight", function()
		expect(Bounty.provoked(NOW - Data.provokedWindow, NOW)).toBe(true)
		expect(Bounty.provoked(NOW - Data.provokedWindow - 1, NOW)).toBe(false)
		expect(Bounty.provoked(nil, NOW)).toBe(false)
	end)

	it("only an unprovoked open-world kill of an honest player counts", function()
		local base = { provoked = false, special = false, victimOutlaw = false }
		expect(Bounty.counts(base)).toBe(true)
		expect(Bounty.counts({ provoked = true, special = false, victimOutlaw = false })).toBe(false)
		expect(Bounty.counts({ provoked = false, special = true, victimOutlaw = false })).toBe(false)
		expect(Bounty.counts({ provoked = false, special = false, victimOutlaw = true })).toBe(false)
	end)
end)

describe("Bounty: brand and poster (P3)", function()
	it("the first kill brands for markSeconds", function()
		local o, event = Bounty.brand(nil, 1, NOW)
		expect(event).toBe("marked")
		expect(o.markUntil).toBe(NOW + Data.markSeconds)
		expect(Bounty.status(o, NOW)).toBe("marked")
		expect(Bounty.status(o, NOW + Data.markSeconds)).toBeNil()
	end)

	it("threshold different victims under one brand post him as wanted", function()
		local o: Bounty.Outlaw? = nil
		local event: Bounty.Event = "marked"
		for id = 1, Data.threshold do
			o, event = Bounty.brand(o, id, NOW + id)
		end
		expect(event).toBe("wanted")
		expect(Bounty.wanted(o, NOW + Data.threshold)).toBe(true)
		expect((o :: Bounty.Outlaw).wantedVictims).toBe(Data.threshold)
		expect(Bounty.status(o, NOW + Data.threshold + Data.wantedSeconds)).toBeNil()
	end)

	it("the same victim twice counts once", function()
		local o = Bounty.brand(nil, 7, NOW)
		for _ = 1, 5 do
			o = Bounty.brand(o, 7, NOW + 1)
		end
		expect(#(o.victims :: { number })).toBe(1)
		expect(Bounty.wanted(o, NOW + 1)).toBe(false)
	end)

	it("an expired brand starts the victims over", function()
		local o = Bounty.brand(nil, 1, NOW)
		o = Bounty.brand(o, 2, NOW + 1)
		local later = NOW + 1 + Data.markSeconds + 1
		local again, event = Bounty.brand(o, 3, later)
		expect(event).toBe("marked")
		expect(#(again.victims :: { number })).toBe(1)
	end)

	it("a wanted player's new victim renews the poster and raises the reward", function()
		local o: Bounty.Outlaw? = nil
		for id = 1, Data.threshold do
			o = Bounty.brand(o, id, NOW)
		end
		local before = Bounty.reward(50, o, NOW + 10)
		local after, event = Bounty.brand(o, 99, NOW + 10)
		expect(event).toBe("renewed")
		expect(after.wantedUntil).toBe(NOW + 10 + Data.wantedSeconds)
		expect(Bounty.reward(50, after, NOW + 10) > before).toBe(true)
	end)
end)

describe("Bounty: reward (P3)", function()
	local function wantedOf(victims: number, at: number?): Bounty.Outlaw
		local o: Bounty.Outlaw? = nil
		for id = 1, victims do
			o = Bounty.brand(o, id, at or NOW)
		end
		return o :: Bounty.Outlaw
	end

	it("level x rewardPerLevel for the base poster, nothing without one", function()
		expect(Bounty.reward(61, wantedOf(Data.threshold), NOW)).toBe(61 * Data.rewardPerLevel)
		expect(Bounty.reward(61, Bounty.brand(nil, 1, NOW), NOW)).toBe(0)
		expect(Bounty.reward(61, nil, NOW)).toBe(0)
	end)

	it("a rampage pays more, at most rewardMaxMul", function()
		local big = Bounty.reward(100, wantedOf(Data.threshold * 10), NOW)
		expect(big).toBe(100 * Data.rewardPerLevel * Data.rewardMaxMul)
	end)

	it("a paid poster pays nothing again within the cooldown", function()
		local o = wantedOf(Data.threshold)
		local cleared = Bounty.cleared(o, true, NOW)
		expect(Bounty.wanted(cleared, NOW)).toBe(false)
		expect(Bounty.marked(cleared, NOW)).toBe(false)
		local soon = wantedOf(Data.threshold, NOW + 60)
		soon.paidAt = cleared.paidAt
		expect(Bounty.reward(80, soon, NOW + 60)).toBe(0)
		local later = wantedOf(Data.threshold, NOW + Data.rewardCooldown)
		later.paidAt = cleared.paidAt
		expect(Bounty.reward(80, later, NOW + Data.rewardCooldown) > 0).toBe(true)
	end)

	it("the economy: the base reward stays a few minutes of grinding", function()
		-- docs/BALANS.md: ~15k gold per hour at level 60, ~40k at 100 (drops sold)
		expect(Bounty.reward(60, wantedOf(Data.threshold), NOW) <= 15000 / 6).toBe(true)
		expect(Bounty.reward(100, wantedOf(Data.threshold * 10), NOW) <= 40000 / 6).toBe(true)
	end)

	it("a death to a monster ends the poster, the brand and its victims stay", function()
		local o = Bounty.endPoster(wantedOf(Data.threshold))
		expect(Bounty.wanted(o, NOW)).toBe(false)
		expect(Bounty.marked(o, NOW)).toBe(true)
		local again, event = Bounty.brand(o, 50, NOW + 5)
		expect(event).toBe("wanted")
		expect(again.wantedVictims).toBe(Data.threshold + 1)
	end)

	it("prune drops what no longer matters", function()
		local o = wantedOf(Data.threshold)
		expect(Bounty.prune(o, NOW) ~= nil).toBe(true)
		expect(Bounty.prune(o, NOW + Data.wantedSeconds + 1)).toBeNil()
		local paid = Bounty.cleared(o, true, NOW)
		expect((Bounty.prune(paid, NOW + 1) :: Bounty.Outlaw).paidAt).toBe(NOW)
		expect(Bounty.prune(paid, NOW + Data.rewardCooldown)).toBeNil()
	end)
end)

describe("Bounty: remembered foes (P7)", function()
	it("remember lasts rememberSeconds and renews", function()
		local foes = Bounty.remember(nil, 5, NOW)
		expect(#Bounty.foes(foes, NOW + Data.rememberSeconds - 1)).toBe(1)
		expect(#Bounty.foes(foes, NOW + Data.rememberSeconds)).toBe(0)
		foes = Bounty.remember(foes, 5, NOW + 100)
		expect(#foes).toBe(1)
		expect(foes[1].untilAt).toBe(NOW + 100 + Data.rememberSeconds)
	end)

	it("keeps at most rememberMax, the oldest goes", function()
		local foes = nil
		for id = 1, Data.rememberMax + 2 do
			foes = Bounty.remember(foes, id, NOW + id)
		end
		local list = foes :: { Bounty.Foe }
		expect(#list).toBe(Data.rememberMax)
		expect(list[1].id).toBe(3)
	end)
end)
