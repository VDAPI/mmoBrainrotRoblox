--!strict
-- start-R02 (audit "pierwsza godzina" P1, owner 2026-12-15): the goblin raid's owners (Logic/TutorialRaid, spawned by
-- TutorialService). A raid goblin belongs to one player: only that player may hit it and it goes only for that player,
-- also in the city's green zone, where nothing else fights (CombatService and SkillService ask `owns` / `active`,
-- MonsterService's canTarget asks `owns`, Entities/Monster keeps chasing a model with the RaidOwner attribute into the
-- safe zone). A plain module, not a service: those services read it without a dependency cycle.

local TutorialRaid = {}

-- The model attribute that marks a raid goblin (its owner's UserId); replicated, so clients may tell it too.
TutorialRaid.ATTRIBUTE = "RaidOwner"

local owners: { [any]: Player } = {}

-- Registers a raid goblin of `player`.
function TutorialRaid.add(monster: any, player: Player)
	owners[monster] = player
end

-- Forgets a raid goblin (dead or removed).
function TutorialRaid.remove(monster: any)
	owners[monster] = nil
end

-- Whether `monster` is a living raid goblin of `player`.
function TutorialRaid.owns(player: Player, monster: any): boolean
	return monster ~= nil and owners[monster] == player and monster:IsAlive()
end

-- The raid goblins of `player` still alive (the dead ones of any player are forgotten on the way).
function TutorialRaid.of(player: Player): { any }
	local out = {}
	for monster, owner in owners do
		if not monster:IsAlive() then
			owners[monster] = nil
		elseif owner == player then
			table.insert(out, monster)
		end
	end
	return out
end

-- Whether `player` has a living raid goblin (its skills may be cast in the green zone meanwhile).
function TutorialRaid.active(player: Player): boolean
	for monster, owner in owners do
		if owner == player and monster:IsAlive() then
			return true
		end
	end
	return false
end

return TutorialRaid
