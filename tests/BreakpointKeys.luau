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
		"pierceMarked", -- Kapłan A (B)
		"centerOnTarget",
		"selfRing",
		"rampSameTarget",
		"beam",
		"effect",
		"selfEffect",
		"allyEffect",
	}
do
	KEYS[key] = true
end

return KEYS
