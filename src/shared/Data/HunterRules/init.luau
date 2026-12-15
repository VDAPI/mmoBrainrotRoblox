--!strict
-- Hunter A (docs/zespol/drzewka, lowca/A/PROJEKT.md): the rules of the Hunter's direction mechanics, one module each:
-- Focus (the Marksman: standing still charges the next shot), Momentum (the Skirmisher: moving charges it), Snare
-- (the Trapper's Hunter's Snare and "your snares"), Falcon (the Falconer's permanent falcon and Dive) and Trophies (the
-- bound weekly currency of Elites). Every rule works only while its hook is above 0 (CombatService.Hook): a character
-- without the nodes plays as before. Numbers only here (tools/balance_reasons.luau "HunterRules/*").

local Falcon = require("@self/Falcon")
local Focus = require("@self/Focus")
local Momentum = require("@self/Momentum")
local Snare = require("@self/Snare")
local Trophies = require("@self/Trophies")

return table.freeze({
	Focus = Focus,
	Momentum = Momentum,
	Snare = Snare,
	Falcon = Falcon,
	Trophies = Trophies,
	-- The direction skills of Hunter A (Data/Skills/Hunter, path skills without a pool; a node of kind "skill" opens
	-- them, P6a): skill id -> direction id
	DIRECTION_SKILLS = table.freeze({ huntersSnare = "trapper", falconDive = "scout" }),
	-- The hooks the Hunter's mechanics read (node passive.hooks; /hook <id> <value> before the TreeDef): id -> the
	-- package that reads it. Values are the node's numbers (a hook > 0 switches the rule on).
	HOOKS = table.freeze({
		focus = "P1", -- Focus on: the value = bonus % of a charged shot (crossbow variant: Focus.crossbowBonus)
		focusCharges = "P1", -- Long Breath: Focus charges
		focusBoss = "P1", -- Slayer: x charge speed on a boss
		focusOnDisengage = "P1", -- Quick Hand: Disengage gives full Focus
		momentum = "P2", -- Momentum on: the value = bonus % of a full-Momentum shot
		momentumRoot = "P2", -- Binding Shot: root seconds of a full-Momentum shot
		momentumOnDodge = "P2", -- Light Foot: a dodge gives Momentum and move %
		momentumElusive = "P2", -- Elusive: a dodge and Disengage give full Momentum
		huntersSnare = "P3", -- the Hunter's Snare node (the skill itself comes from the skill node)
		snareBlast = "P3",
		snareChain = "P3",
		snareLure = "P3",
		snareRing = "P3", -- keystone Killing Field
		snareMobile = "P3",
		snareFortress = "P3",
		falconCompanion = "P4",
		falconMark = "P4",
		falconTalons = "P4",
		diveBlind = "P4",
		diveInterrupt = "P4",
		diveShield = "P4",
		diveHealCut = "P4",
		duetDive = "P4",
		sovereign = "P4", -- keystone Lord of the Hunt
		trophies = "P5",
		trophyParty = "P5",
		trophySeal = "P5",
		eliteHunt = "P5",
		contract = "P5", -- keystone Contract
		pursuit = "P5",
		focusOnEliteHit = "P5",
	}),
})
