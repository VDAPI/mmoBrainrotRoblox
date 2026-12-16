--!strict
-- Hunter A (docs/zespol/drzewka, lowca/A/PROJEKT.md): the rules of the Hunter's direction mechanics, one module each:
-- Focus (the Marksman: standing still charges the next shot), Momentum (the Skirmisher: moving charges it), Snare
-- (the Trapper's Hunter's Snare and "your snares"), Trapper (the Trapper's venom: the tip poison's stacks), Falcon (the
-- Falconer's permanent falcon and Dive), Trophies (the bound weekly currency of Elites) and Marksman (the Marksman's
-- node effects). Every rule works only while its hook is above 0 (CombatService.Hook): a character without the nodes
-- plays as before. Numbers only here (tools/balance_reasons.luau "HunterRules/*").

local Falcon = require("@self/Falcon")
local Focus = require("@self/Focus")
local Marksman = require("@self/Marksman")
local Momentum = require("@self/Momentum")
local Scout = require("@self/Scout")
local Snare = require("@self/Snare")
local Trapper = require("@self/Trapper")
local Trophies = require("@self/Trophies")

return table.freeze({
	Focus = Focus,
	Momentum = Momentum,
	Snare = Snare,
	Trapper = Trapper,
	Falcon = Falcon,
	Trophies = Trophies,
	Marksman = Marksman,
	Scout = Scout,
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
		-- "your snares" (Snare.OWN_SNARES; Logic/HunterSnare, Skills/Types/Movement, Skills/HunterSnares):
		snareBlast = "P3", -- Blast Snares: the value = % of the snare's hit the blast deals Snare.blastDelay s after
		snareChain = "P3", -- Snare Chain: a blast (a spring without Blast Snares) sets off your snares in chainRadius
		snareLure = "P3", -- Lure: the value = studs from the snare it pulls enemies in from as it springs (6)
		snareRing = "P3", -- keystone Killing Field: a ring of regrowing snares; outside a ring less damage
		snareMobile = "P3", -- Mobile Snares: Disengage leaves a snare where it took off
		snareFortress = "P3", -- Fortress: the value = % less damage taken within fortressRadius of your snares (20)
		snareTriple = "P3", -- Dense Snares: the value = snares Hunter's Snare lays (3)
		-- the Trapper's venom (Trapper; Logic/HunterVenom, Services/HunterVenomService, CombatService's poisons), each
		-- "on" above 0, the numbers in HunterRules.Trapper:
		venomTips = "P6c", -- Venom Tips: A1, A2 and your snares add tip poison stacks (a crossbow 2)
		contagion = "P6c", -- Contagion: a poisoned monster's death passes its stacks to the nearest
		huntingGround = "P6c", -- Hunting Ground: in your snares' circles (and Toxic Clouds) enemies move slower
		thrift = "P6c", -- Thrift: an enemy caught in your snare gives energy back
		toxicologist = "P6c", -- Toxicologist: less damage from enemies carrying your poison (incoming modifier)
		poisonCap = "P6c", -- Virulent Venom: the tip poison's stack limit 5 -> 8
		venomBurst = "P6c", -- Venom Burst: the S3 hit spends your poison stacks for more damage
		paralysis = "P6c", -- Paralysis: 5+ stacks of your poison slow
		toxicCloud = "P6c", -- Toxic Cloud: A1 and A2 leave a cloud of venom
		epidemic = "P6c", -- Epidemic: Contagion reaches 3 enemies
		basilisk = "P6c", -- Basilisk Venom: on a boss your poisons do not run out
		corrosive = "P6c", -- Corrosive Venom: enemies carrying your poison have less armour
		reaper = "P6c", -- Reaper: poison ticks x2 under 25% HP
		forestCure = "P6c", -- Forest Cure: a kill carrying your poison heals 3% max HP
		plague = "P6c", -- keystone Plague: the tip poison jumps on by itself every 2 s; direct hits -35%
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
		focusOnEliteHit = "P5", -- Quarry Trail: the first hit on each Elite gives Focus, Elites on the party's minimaps
		spotRare = "P5", -- Sighting: Elites, Elite II and bosses on the party's minimaps (Services/TrophyService)
		-- the Marksman's nodes (Marksman, Logic/HunterMarksman, Services/HunterMarksmanService): switches (> 0 = on),
		-- numbers in Marksman. A "marks" prefix: weakSpot (S77) and executioner (the Warrior) are taken.
		marksWeakSpot = "P6b", -- Weak Spot: +2 % per hit on the selected target, up to 10
		marksPatience = "P6b", -- Patience: your Hunter's Mark on the selected target lasts until it dies
		marksExecutioner = "P6b", -- Executioner: a kill ends the S1's cooldown
		marksKingsArrow = "P6b", -- King's Arrow: the S3 aims 0.5 s shorter, its hit breaks armour
		marksDeadlyArrow = "P6b", -- Deadly Arrow: the S3 x2 under 35 % HP
		marksFinisher = "P6b", -- Finisher: S1 / S2 x1.5 under 30 % HP
		marksSplitArmor = "P6b", -- Split Armour: an S3 crit on a boss = -10 % armour
		marksCountdown = "P6b", -- Countdown: 3 crits of other skills end the S3's cooldown (once per 12 s)
		marksVerdict = "P6b", -- Verdict: an S3 kill under 20 % HP makes the S3 ready
		marksUnmoved = "P6b", -- Unmoved: full Focus = no knockback
		marksSharedTarget = "P6b", -- Shared Target: an S3 crit gives the party +10 crit for 5 s
		marksLoneWolf = "P6b", -- Lone Wolf: nobody of the party within 15 m: +15 %
		marksOneShot = "P6b", -- keystone One Shot: S3 x2.5, a sure crit; drawback: other hits -25 %, Countdown off
		-- P6d (HunterRules.Scout, Logic/HunterScout, Services/HunterScoutService): the Guide and the Skirmisher
		vigilance = "P6d", -- Vigilance: % party move speed in a red zone (Scout.vigilanceMove)
		warning = "P6d", -- Warning: % less party damage there (Scout.warningGuard)
		woundedTrail = "P6d", -- Wounded Trail: studs the Hunter's Mark jumps when its bearer dies (Scout.trailRadius)
		nagCry = "P6d", -- Rallying Cry: % party attack speed in the Drive's circle (Scout.cryAttackSpeed)
		markFast = "P6d", -- Quick Mark: % shorter Hunter's Mark cooldown (Scout.quickMarkCdr)
		markDeep = "P6d", -- Deep Mark: + % of the Mark, which does not fall on monsters (Scout.deepMark)
		commander = "P6d", -- Commander: party crit points on a target with your Mark (Scout.commanderCrit)
		shadowStep = "P6d", -- Shadow Step: O1 removes your root (a switch)
		decoy = "P6d", -- Decoy: seconds monsters fighting you go for the decoy O1 leaves (Scout.decoySeconds)
		duel = "P6d", -- Duel: % more damage on a player with nobody else near (Scout.duelBonus)
		harass = "P6d", -- Harass: % stronger slows of yours (Scout.harassSlow)
		frailty = "P6d", -- the keystone Elusive's drawback: % less max HP (Scout.elusiveFrailty)
		disengageCharges = "P6d", -- Retreat / Elusive: extra Disengage charges (Scout.retreatCharges, elusiveCharges)
		-- P6e (P6a gave them nodes): the last node hooks, each read by name in a service, the value = the node's number
		hunterEye = "P6e", -- the Hunter's Eye (Bounty Hunter 68): the strongest monster near gets the Mark by itself (a
		-- switch, 1; Marksman.eyeRadius / eyeCheck, Services/HunterMarksmanService)
		thornRain = "P6e", -- Thorn Rain (Snarer 52): the first hit of an A1 cast leaves thorns that slow by this % for
		-- Snare.thornDuration s (30; Services/HunterSnarerService)
		snareExposed = "P6e", -- Exposed (Snarer 60): % more damage from the party on the caught (15; HunterSnarerService)
		falconGuard = "P6e", -- Guardian Falcon (Guide 46): % less damage for the weakest ally (15; HunterFalconService)
		huntersSnareCharges = "P6e", -- Snare Master (Snarer 68): extra Hunter's Snare charges (1; Snare.CHARGE_HOOKS,
		-- Logic/SkillCharges in SkillService, at most Snare.masterCharges). Old hooks the tree reuses as they are: deadEye
		-- (Dead Eye, 100 = a target at full health, Logic/DeadEye), trapRootDuration (Entrapment, +1 s,
		-- Skills/Types/Movement.trap). The old S77 weakSpot hook has no node any more (Weak Spot is marksWeakSpot).
	}),
})
