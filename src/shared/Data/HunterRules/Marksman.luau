--!strict
-- The Marksman's node effects (Hunter A P6b, lowca/A/PROJEKT.md §1: the trunk's Weak Spot, Patience and Executioner,
-- the Kingslayer, the Bounty Hunter's Finisher). Logic/HunterMarksman (pure), Services/HunterMarksmanService (the
-- shot modifier, Casted, MonsterKilled, Crit, ResetCooldown). Every node is a switch: its hook (HunterRules.HOOKS,
-- "marks*") above 0 turns it on, the numbers are here. S1 / S2 / S3 are skill roles of the weapon pools (Data/Skills
-- role: the Bow's Aimed Shot / Double Shot / Heartseeker, the Crossbow's Heavy Bolt / Venom Arrow / Deadly Bolt), so
-- every rule works with both weapons.

return table.freeze({
	-- Weak Spot (trunk Lv 28): every hit on the selected target adds a stack (+perStack % each, up to maxStacks); a new
	-- selected target starts again. noProc hits (falcon, splash, a pierce's second target) neither build nor count.
	weakSpotPerStack = 2,
	weakSpotMax = 10,
	-- Executioner (trunk Lv 34, rhomb with Slayer): a kill ends the S1's cooldown (both pools' S1).
	-- Countdown (Kingslayer 60, rhomb with Verdict): `countdownCrits` crits of OTHER skills (not S3, not basic attacks,
	-- one per cast) end the S3's cooldown, at most once per countdownGap s; off with the One Shot keystone.
	countdownCrits = 3,
	countdownGap = 12,
	castWindow = 0.4, -- seconds: the hits of one cast count as one crit (an area skill crits several targets)
	-- Verdict: an S3 killing blow on a target under verdictHp % HP (before the hit) makes the S3 ready.
	verdictHp = 20,
	killWindow = 0.5, -- seconds between the S3's hit and the death for the S3 to count as the killing blow
	-- Split Armour (Kingslayer 52): an S3 crit on a boss (or Elite II) breaks its armour by splitArmor % for
	-- splitArmorDuration s (enemyArmor: every attacker gains).
	splitArmor = 10,
	splitArmorDuration = 10,
	-- Shared Target (Kingslayer 76, rhomb with Lone Wolf): an S3 crit gives the party within sharedRadius studs
	-- +sharedCrit points of crit chance for sharedDuration s (allyCrit, the hunter too).
	sharedCrit = 10,
	sharedDuration = 5,
	sharedRadius = 40,
	-- Lone Wolf: no living party member within loneRadius studs (15 m): +loneBonus % damage.
	loneBonus = 15,
	loneRadius = 50,
	-- Finisher (Bounty Hunter 46): S1 and S2 hits on a target under finisherHp % HP deal x finisherMul.
	finisherHp = 30,
	finisherMul = 1.5,
	-- King's Arrow (Kingslayer 40): the S3 aims kingsAim s shorter (a skill with castTime; never below kingsAimMin) and
	-- its hit breaks the target's armour by kingsArmor % for kingsArmorDuration s (before the hit counts it).
	kingsAim = 0.5,
	kingsAimMin = 0.3,
	kingsArmor = 20,
	kingsArmorDuration = 6,
	-- Deadly Arrow (Kingslayer 46, rhomb with Long Breath): the S3 deals x deadlyMul on a target under deadlyHp % HP; a
	-- skill with its own finisher (Heartseeker, hp 20 x2) keeps its own below that line (they do not multiply).
	deadlyHp = 35,
	deadlyMul = 2,
	-- Unmoved (Kingslayer 68): full Focus = knockbacks do not move the hunter.
	-- Patience (trunk Lv 22, rhomb with Quick Hand): the hunter's Hunter's Mark on the selected target lasts until it
	-- dies (every patienceTick s the mark gains the time it lost, while the target lives and the mark runs).
	patienceTick = 1,
	patienceSkill = "huntersMark",
	-- One Shot (keystone Kingslayer 82): the S3 deals x oneShotMul and always crits; drawback: every other hit
	-- -oneShotOthers %, Countdown off.
	oneShotMul = 2.5,
	oneShotOthers = 25,
	-- Hunter's Eye (Bounty Hunter 68, P6e; hook hunterEye, a switch): every eyeCheck s in combat the strongest monster
	-- within eyeRadius studs (a boss or an Elite II first, then the most max HP) gets the hunter's Hunter's Mark by
	-- itself (the skill's own effects at its rank), unless it already carries it.
	eyeRadius = 30,
	eyeCheck = 2,
})
