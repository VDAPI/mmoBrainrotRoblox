--!strict
-- Known breakpoint keys (Data/Skills/Types Breakpoint), a helper of tests/skillmotion.spec (skill breakpoints) and
-- tests/paths.spec (modify.bp of path nodes, S71). Not a spec itself.

local KEYS: { [string]: boolean } = {}
for _, key in
	{
		"add",
		"mul",
		"values",
		"pull",
		"knockback",
		"castMove",
		"stunNear",
		"bleedStacks",
		"lingering",
		"echo",
		"pierce",
		"execute",
		"trap",
		"split",
		"stunLast",
		"splash",
		"secondTarget",
		"overhealShield",
		"cleanse",
		"lifesteal",
		"selfHeal",
		"healWounded",
		"chainHeal",
		"healZone",
		"roll", -- S70
		"rollDouble",
		"steadfast",
		"burst",
		"stunSplash", -- S71
		"shieldBurst",
		"extraTargets", -- Cleric A Bastion (package E)
		"shieldPass",
		"tauntNear", -- S73
		"shieldPerHit",
		"extendOnKill",
		"behindEffect",
		"allyHeal",
		"allyShield",
		"poisonStacks", -- S76
		"critCdr",
		"finisher",
		"poisonSpread",
		"markJump",
		"firstWave",
		"cdrPerTarget", -- S79
		"channelMove",
		"grantCharges", -- S80
		"empower",
		"scale", -- Kapłan A (Z)
		"maxTargets",
		"uncappedArea",
		"renewRefresh", -- Cleric A Spring (package F)
		"dormantHot",
		"renewHop",
		"zoneLimit",
		"zoneCap",
		"uncappedZone",
		"pullReach", -- Kapłan A (C)
		"followZone",
		"rollStreak", -- Kaplan A I1 (Roll of the Dice)
		"rollPreroll",
		"rollFavorite",
		"rollSureFate",
		"rollReroll",
		"cdCharges",
		"healDie", -- Kaplan A I2
		"rollExtend",
		"rollSharedCrit",
		"rollBold",
		"centerOnTarget", -- pakiet B (in work): Halo, Flare
		"selfRing", -- pakiet B: Blinding Ring
		"rampSameTarget", -- pakiet B: Scorch
		"beam", -- pakiet B: Zenith
		"allyLeap", -- pakiet H (in work): Leap to the Wounded
		"dash", -- pakiet M2 (planned): Leap Back
		"holdCast", -- pakiet J2 (planned): Reversed Die
		"pierceMarked", -- Kapłan A (B)
		"strikeCount",
		"effect",
		"selfEffect",
		"allyEffect",
	}
do
	KEYS[key] = true
end

return KEYS
