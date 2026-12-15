--!strict
-- The Falconer's two sub-branches (Hunter A; lowca/A/PROJEKT.md §3), P6d: the Guide (the party: Vigilance, Warning,
-- Wounded Trail, Rallying Cry, Quick / Deep Mark, Commander) and the Skirmisher's rules other than Momentum (Shadow
-- Step, Decoy, Duel, Harass, Retreat and the keystone Elusive's charges and drawback). Logic/HunterScout,
-- Logic/SkillCharges, Services/HunterScoutService, Skills/HunterScout. Every rule works only while its hook is above 0;
-- the hook's value is the node's number named below (P6a writes these numbers into the nodes).

return table.freeze({
	-- the Hunter's Mark (Data/Skills/Hunter, the common C2): the skill Quick Mark, Deep Mark, Wounded Trail and Commander
	-- work on
	MARK_SKILL = "huntersMark",
	-- the Drive (the Falconer's skill, Nagonka): its circle is Rallying Cry's
	CRY_SKILL = "drive",
	-- O1 of each Hunter pool (role "O1": the Bow's Wind Step, the Crossbow's Camouflage): Shadow Step and Decoy
	ESCAPE_SKILLS = table.freeze({ windstep = true, camouflage = true }),
	-- the skills with hooked cooldown charges (Logic/SkillCharges): skill id -> hook (its value = extra charges)
	CHARGE_HOOKS = table.freeze({ disengage = "disengageCharges" }),

	vigilanceMove = 15, -- Vigilance (hook vigilance): % party move speed in a red zone (CombatService vigilance rule)
	warningGuard = 15, -- Warning (hook warning): % less damage for the party in a red zone
	trailRadius = 20, -- Wounded Trail (hook woundedTrail = these studs): the Mark jumps this far when its bearer dies
	cryAttackSpeed = 15, -- Rallying Cry (hook nagCry): % attack speed of the party in the Drive's circle
	cryDuration = 6, -- Rallying Cry: seconds the Drive's circle keeps the buff up
	quickMarkCdr = 50, -- Quick Mark (hook markFast): % shorter Hunter's Mark cooldown
	maxMarkCdr = 75, -- the most Quick Mark hooks may cut together (%)
	deepMark = 4, -- Deep Mark (hook markDeep): + % of the Mark
	deepMarkDuration = 600, -- Deep Mark: seconds of a Mark on a monster ("it does not fall"; a new cast refreshes it)
	commanderCrit = 10, -- Commander (hook commander): points of crit chance of the party on a target with your Mark
	shadowStep = 1, -- Shadow Step (hook shadowStep, a switch): O1 removes your root
	decoySeconds = 2, -- Decoy (hook decoy = these seconds): monsters fighting you go for the decoy instead
	decoyRadius = 20, -- Decoy: studs around the decoy (your spot at the cast) the monsters are taken from
	duelBonus = 15, -- Duel (hook duel): % more damage on a player while nobody else stands near
	duelRadius = 20, -- Duel: studs around you and your target with no other living player
	harassSlow = 50, -- Harass (hook harass): % stronger slows of yours (StatusEffectService.Apply)
	elusiveFrailty = 25, -- the keystone Elusive's drawback (hook frailty): % less max HP
	maxFrailty = 90, -- the most a frailty hook may take (%)
	retreatCharges = 1, -- Retreat (hook disengageCharges = these extra charges): Disengage 2 charges
	elusiveCharges = 2, -- the keystone Elusive (the same hook): Disengage 3 charges
	maxDisengageCharges = 3, -- Retreat and Elusive together still give 3
})
