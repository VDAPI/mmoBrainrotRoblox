--!strict
-- Cleric A, Slayer (drzewka/kaplan pakiet M): the mark in pure logic (Logic/Mark). One mark per enemy, its refresh,
-- the payout of the bearer's death (mana, Last Mark, Torch) and Execution's move under 30% HP. The node numbers come
-- from fixture passives (hooks summed like Logic/Paths.passiveTotals), not from Data/Paths/Cleric.

local Mark = require("../src/shared/Logic/Mark")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local MARK = SkillData.MARK

-- Fixture nodes of the Slayer (SPEC §2.2): Naznaczenie 10% / 5% mana, Cierpliwy Znak 3 s, Egzekucja 30%,
-- Ostatni Znak 40%, Pochodnia 5%.
local NODES: { [string]: any } = {
	mark = { values = { vuln = 10, mana = 5 }, passive = { hooks = { mark = "vuln", markMana = "mana" } } },
	patient = { values = { gap = 3 }, passive = { hooks = { markRefresh = "gap" } } },
	execution = { values = { hp = 30 }, passive = { hooks = { markExecute = "hp" } } },
	lastMark = { values = { blast = 40 }, passive = { hooks = { lastMark = "blast" } } },
	torch = { values = { heal = 5 }, passive = { hooks = { markTorch = "heal" } } },
}

local function hooksOf(ids: { string }): { [string]: number }
	local totals = { flat = {}, pct = {}, hooks = {} }
	for _, id in ids do
		Skills.addPassive(totals :: any, NODES[id], 1)
	end
	return totals.hooks
end

local A, B = "playerA", "playerB"

-- A tiny stand-in for StatusEffectService: a target's vulnerability entries.
local function apply(entries: { Mark.Entry }, owner: any, hit: Mark.HitAction?)
	if not hit then
		return
	end
	for _, entry in entries do
		if entry.skillId == Mark.KEY and entry.source == owner then
			entry.expiresAt = hit.expiresAt
			return
		end
	end
	table.insert(entries, { kind = "vulnerability", skillId = Mark.KEY, source = owner, expiresAt = hit.expiresAt })
end

T.describe("Mark: one mark per enemy (pakiet M)", function()
	T.it("hook names match the data fields of the nodes", function()
		local hooks = hooksOf({ "mark", "patient", "execution", "lastMark", "torch" })
		T.expect(hooks[Mark.HOOKS.mark]).toBe(10)
		T.expect(hooks[Mark.HOOKS.mana]).toBe(5)
		T.expect(hooks[Mark.HOOKS.refresh]).toBe(3)
		T.expect(hooks[Mark.HOOKS.execute]).toBe(30)
		T.expect(hooks[Mark.HOOKS.lastMark]).toBe(40)
		T.expect(hooks[Mark.HOOKS.torch]).toBe(5)
	end)

	T.it("the first skill hit marks for MARK.duration s; without the node nothing", function()
		local entries: { Mark.Entry } = {}
		T.expect(Mark.onHit(entries, A, 100, 0, 0)).toBe(nil)
		local hit = Mark.onHit(entries, A, 100, 10, 0) :: Mark.HitAction
		T.expect(hit.action).toBe("new")
		T.expect(hit.expiresAt).toBe(100 + MARK.duration)
	end)

	T.it("a marked enemy is never marked again: by its owner or by another player", function()
		local entries: { Mark.Entry } = {}
		apply(entries, A, Mark.onHit(entries, A, 100, 10, 0))
		T.expect(Mark.onHit(entries, A, 101, 10, 0)).toBe(nil)
		T.expect(Mark.onHit(entries, B, 101, 10, 0)).toBe(nil)
		T.expect(Mark.canMark(entries, 101)).toBe(false)
		local count = 0
		for _, entry in entries do
			if entry.skillId == Mark.KEY then
				count += 1
			end
		end
		T.expect(count).toBe(1)
		-- another vulnerability (Hunter's Mark) is no mark
		local other: { Mark.Entry } =
			{ { kind = "vulnerability", skillId = "huntersMark", source = B, expiresAt = 200 } }
		T.expect(Mark.canMark(other, 100)).toBe(true)
	end)

	T.it("an expired mark frees the enemy for a new one", function()
		local entries: { Mark.Entry } = {}
		apply(entries, A, Mark.onHit(entries, A, 100, 10, 0))
		T.expect(Mark.canMark(entries, 100 + MARK.duration + 0.1)).toBe(true)
		local hit = Mark.onHit(entries, B, 100 + MARK.duration + 0.1, 10, 0) :: Mark.HitAction
		T.expect(hit.action).toBe("new")
	end)

	T.it("Patient Mark: the owner's hit every <= 3 s keeps it alive; others' hits do not", function()
		local entries: { Mark.Entry } = {}
		apply(entries, A, Mark.onHit(entries, A, 0, 10, 3))
		-- early hits change nothing (the mark lasts longer anyway)
		T.expect(Mark.onHit(entries, A, 2, 10, 3)).toBe(nil)
		local t = 6
		while t <= 40 do
			apply(entries, A, Mark.onHit(entries, A, t, 10, 3))
			T.expect(Mark.current(entries, t + 2.9) ~= nil).toBe(true)
			t += 3
		end
		T.expect(Mark.onHit(entries, B, t, 10, 3)).toBe(nil)
		T.expect(Mark.current(entries, t + 3.1)).toBe(nil) -- a gap above 3 s lets it fade
	end)
end)

T.describe("Mark: the bearer's death (pakiet M)", function()
	T.it("mana: markMana % of the owner's max mana; nothing without the node", function()
		local pay = Mark.payout(hooksOf({ "mark" }), 400)
		T.expect(pay.mana).toBeNear(20, 1e-9)
		T.expect(pay.blast).toBe(0)
		T.expect(pay.torch).toBe(0)
		T.expect(Mark.payout({}, 400).mana).toBe(0)
	end)

	T.it("Last Mark and Torch: a 40% magic attack blast and a 5% max HP party heal", function()
		local pay = Mark.payout(hooksOf({ "mark", "lastMark", "torch" }), 400)
		T.expect(pay.blast).toBeNear(0.4, 1e-9)
		T.expect(pay.torch).toBe(5)
		T.expect(MARK.blastRadius).toBe(6)
		T.expect(MARK.torchRadius).toBe(10)
	end)
end)

T.describe("Mark: Execution moves it under 30% HP (pakiet M)", function()
	T.it("armed only under the threshold (a kill counts), never without the node", function()
		local pct = hooksOf({ "execution" })[Mark.HOOKS.execute]
		T.expect(Mark.executes(350, 1000, pct)).toBe(false)
		T.expect(Mark.executes(300, 1000, pct)).toBe(false)
		T.expect(Mark.executes(299, 1000, pct)).toBe(true)
		T.expect(Mark.executes(0, 1000, pct)).toBe(true)
		T.expect(Mark.executes(0, 1000, 0)).toBe(false)
	end)

	T.it("the mark goes to the nearest unmarked enemy within 12 studs", function()
		local candidates: { Mark.Candidate } = {
			{ id = "far", x = 13, z = 0, marked = false },
			{ id = "marked", x = 2, z = 0, marked = true },
			{ id = "near", x = 0, z = 5, marked = false },
			{ id = "nearer", x = 4, z = 0, marked = false },
		}
		T.expect(Mark.jumpTarget(0, 0, candidates)).toBe("nearer")
		T.expect(Mark.jumpTarget(0, 0, { candidates[1], candidates[2] })).toBe(nil)
		T.expect(MARK.jumpRadius).toBe(12)
	end)

	T.it("the moved mark keeps one mark per enemy on its new bearer", function()
		local bearer: { Mark.Entry } = {}
		apply(bearer, A, Mark.onHit(bearer, A, 0, 10, 0))
		local next: { Mark.Entry } = {}
		T.expect(Mark.canMark(next, 1)).toBe(true)
		apply(next, A, { action = "new", expiresAt = (bearer[1] :: Mark.Entry).expiresAt })
		T.expect(Mark.canMark(next, 1)).toBe(false)
		T.expect((Mark.current(next, 1) :: Mark.Entry).expiresAt).toBe(MARK.duration)
	end)
end)
