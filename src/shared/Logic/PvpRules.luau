--!strict
-- Who may attack whom (DESIGN §3.3). Pure; the zone is the one the TARGET stands in.
--   green  : never
--   yellow : only when both players have PvP enabled
--   red    : always (the toggle is ignored), but never across RED_LEVEL_GAP+ levels (audit 2026-12-15)
-- Party members are always protected; guild members unless the guild disabled the protection.
-- Review 2026-11-10: `hostile` is the same rule from what the client sees (TargetController.IsEnemy), so a tapped skill
-- never takes a party or guild member for an enemy.
-- 2026-12-15 pvp_ochrona (audit pvp_strefy P1, P2): level protection (nobody hits a player Config.PvpProtection.gap
-- levels or more below unless provoked: that player hit them within provokeSeconds, PvpService tracks it) and the
-- novice shield (under noviceLevel neither side fights, unless the character dropped it). Duels and arena matches are
-- fight rules of PvpService and never reach canAttack, so both stay voluntary fights without these checks.

local Config = require("../Config")

export type Zone = "green" | "yellow" | "red"

-- `level`: the character's level (nil: not known, no level gap check)
export type Combatant = { pvpEnabled: boolean, level: number? }

export type Context = {
	zone: Zone,
	sameParty: boolean?,
	sameGuild: boolean?,
	guildProtection: boolean?, -- defaults to true
	-- the zone the ATTACKER stands in (nil: not known, no check). Audit 2026-12-11: a green zone shelters both ways, so
	-- nobody in the city's stands shoots a player on the Ristalle sand (a yellow zone) who cannot answer back.
	attackerZone: Zone?,
	-- 2026-12-15 pvp_ochrona: levels (nil: not known, no level check), provocation and the novice shields
	attackerLevel: number?,
	targetLevel: number?,
	provoked: boolean?, -- the target hit the attacker within Config.PvpProtection.provokeSeconds
	attackerNovice: boolean?,
	targetNovice: boolean?,
}

local PvpRules = {}

-- Audit "Jaskinie" P3 (owner 2026-12-15, changes the S17 decision "caves are always red" in part): in a red zone no
-- player fights one this many levels or more apart (the idea of the Elites' level lock). Both ways: the much weaker
-- one cannot start a fight the stronger one could not answer. Fights of near levels stay.
PvpRules.RED_LEVEL_GAP = 15

-- Whether the level gap keeps two players apart (both levels known, GAP+ levels between them).
function PvpRules.levelGap(attacker: Combatant, target: Combatant): boolean
	return attacker.level ~= nil
		and target.level ~= nil
		and math.abs(attacker.level - target.level) >= PvpRules.RED_LEVEL_GAP
end

-- 2026-12-15 pvp_ochrona (P2): whether a character of `level` carries the novice shield (`dropped`: the player took it
-- off for good, character.pvp.noviceOff).
function PvpRules.novice(level: number, dropped: boolean?): boolean
	return dropped ~= true and level < Config.PvpProtection.noviceLevel
end

-- 2026-12-15 pvp_ochrona (P1): whether a target of `targetLevel` is out of reach of an attacker of `attackerLevel`
-- (gap or more levels below, the monsters' LevelLock gap) and did not provoke them. Unknown levels: never.
function PvpRules.levelProtected(attackerLevel: number?, targetLevel: number?, provoked: boolean?): boolean
	if attackerLevel == nil or targetLevel == nil or provoked == true then
		return false
	end
	return attackerLevel - targetLevel >= Config.PvpProtection.gap
end

-- Returns (allowed, reasonKey?). Reason keys are localization keys "pvp.deny.<reason>".
function PvpRules.canAttack(attacker: Combatant, target: Combatant, context: Context): (boolean, string?)
	if context.sameParty then
		return false, "pvp.deny.party"
	end
	if context.sameGuild and context.guildProtection ~= false then
		return false, "pvp.deny.guild"
	end
	if context.zone == "green" or context.attackerZone == "green" then
		return false, "pvp.deny.safeZone"
	end
	if context.attackerNovice then
		return false, "pvp.deny.selfNovice"
	end
	if context.targetNovice then
		return false, "pvp.deny.novice"
	end
	if PvpRules.levelProtected(context.attackerLevel, context.targetLevel, context.provoked) then
		return false, "pvp.deny.lowLevel"
	end
	if context.zone == "red" then
		if PvpRules.levelGap(attacker, target) then
			return false, "pvp.deny.levelGap"
		end
		return true, nil
	end
	if not attacker.pvpEnabled then
		return false, "pvp.deny.selfDisabled"
	end
	if not target.pvpEnabled then
		return false, "pvp.deny.targetDisabled"
	end
	return true, nil
end

-- What the client sees of another player (review 2026-11-10: the client's enemy test, TargetController.IsEnemy, said
-- "PvP on or a red zone" and so counted party and guild members as enemies). Read from the model's attributes
-- (PvpZone, PvpEnabled, GuildTag, DuelId) and our own state (party, guild, arenaLive) and model (PvpEnabled, DuelId).
export type Seen = {
	zone: string?, -- their PvpZone attribute (nil: not known yet, green as on the server)
	myZone: string?, -- our own PvpZone attribute (nil: not known, no check)
	pvpEnabled: boolean, -- their PvpEnabled attribute (the toggle, or standing on an arena sand)
	myPvp: boolean, -- our own PvpEnabled attribute
	sameParty: boolean?,
	sameGuild: boolean?,
	guildProtection: boolean?, -- our guild's setting (defaults to true)
	myDuel: string?, -- our DuelId attribute (DuelService: both duelists carry the same one while their duel runs)
	duel: string?, -- their DuelId attribute
	mySide: number?, -- our side in an arena match we fight in (nil: none)
	side: number?, -- their side in that match (nil or 0: not a fighter of it)
	-- 2026-12-15 pvp_ochrona: their / our Level and Novice attributes, and whether they hit us within
	-- Config.PvpProtection.provokeSeconds (the `pvp.provokers` state branch from PvpService)
	level: number?,
	myLevel: number?,
	novice: boolean?,
	myNovice: boolean?,
	provoked: boolean?,
}

-- Whether we may attack the player we see, as PvpService.CanAttack decides it: its fight rules first, as far as the
-- client sees them (an arena match we fight in: only the other side; a duel: the two duelists, whatever party or
-- guild, and nobody else may touch them), then canAttack with the same context (the target's zone, both PvP flags,
-- party, guild and our guild's protection). Review 2026-11-10: standing on an arena sand lifts no protection, only our
-- own duel does (the duel rule says nothing about anyone else, so the server protects a party member on an idle sand).
function PvpRules.hostile(seen: Seen): boolean
	if seen.mySide ~= nil then
		return seen.side ~= nil and seen.side ~= 0 and seen.side ~= seen.mySide
	end
	if seen.myDuel ~= nil or seen.duel ~= nil then
		-- the duel rule: the pair fights (blows land once the countdown ends), "deny" when only one of us duels
		return seen.myDuel == seen.duel
	end
	local zone: Zone = if seen.zone == "yellow" then "yellow" elseif seen.zone == "red" then "red" else "green"
	local myZone: Zone? = if seen.myZone == "green" then "green" else nil
	local me: Combatant = { pvpEnabled = seen.myPvp, level = seen.myLevel }
	local allowed = PvpRules.canAttack(me, { pvpEnabled = seen.pvpEnabled, level = seen.level }, {
		zone = zone,
		sameParty = seen.sameParty == true,
		sameGuild = seen.sameGuild == true,
		guildProtection = seen.guildProtection,
		attackerZone = myZone,
		attackerLevel = seen.myLevel,
		targetLevel = seen.level,
		provoked = seen.provoked == true,
		attackerNovice = seen.myNovice == true,
		targetNovice = seen.novice == true,
	})
	return allowed
end

-- Review 2026-11-10: a player we fight beside, whom a click on their body selects over an enemy drawn next to them
-- (TargetController): a fighter of our side in an arena match we fight in (the server's help group), else a party
-- member or a guild member under the guild's protection. The caller asks `hostile` first (a party member we duel is an
-- enemy).
function PvpRules.teammate(seen: Seen): boolean
	if seen.mySide ~= nil then
		return seen.side == seen.mySide
	end
	return seen.sameParty == true or (seen.sameGuild == true and seen.guildProtection ~= false)
end

-- True when the player's own PvP toggle matters in this zone (only yellow zones).
function PvpRules.toggleMatters(zone: Zone): boolean
	return zone == "yellow"
end

-- UI plan phase 1 (owner 2026-10-31, too much on one screen): the HUD's PvP toggle shows only where PvP is in play: a
-- yellow zone (the toggle matters), PvP on (a red zone forces it; in a green zone it is off whatever the switch says)
-- or a switch counting down (`pendingTarget`). The dot on the portrait always tells the state.
function PvpRules.toggleShown(zone: Zone?, pendingTarget: boolean?): boolean
	return zone == "yellow" or zone == "red" or pendingTarget ~= nil
end

-- Whether the toggle may switch now. Turning PvP off is blocked for `combatLock` seconds after PvP combat.
function PvpRules.canToggle(
	zone: Zone,
	wantEnabled: boolean,
	now: number,
	lastPvpCombat: number?,
	combatLock: number
): (boolean, string?)
	if zone ~= "yellow" then
		return false, "pvp.error.zone"
	end
	if not wantEnabled and lastPvpCombat and now - lastPvpCombat < combatLock then
		return false, "pvp.error.inCombat"
	end
	return true, nil
end

export type Indicator = "off" | "on" | "forced" | "switching" | "locked" | "novice"

-- PvP dot next to a name (DESIGN §3.3, after the S17 tests): forced in red zones, switching while a toggle
-- counts down, locked (grey, padlock) when the toggle cannot change (green zone or the post-combat lock),
-- otherwise on/off. For other players only `enabled` and `zone` are known (pass nil for the rest).
-- 2026-12-15 pvp_ochrona (P2): `novice` (the novice shield: no PvP in any zone) wins over everything.
function PvpRules.indicator(
	enabled: boolean,
	zone: Zone?,
	pendingTarget: boolean?,
	lockedUntil: number?,
	now: number,
	novice: boolean?
): Indicator
	if novice then
		return "novice"
	elseif zone == "red" then
		return "forced"
	elseif pendingTarget ~= nil then
		return "switching"
	elseif zone == "green" or (lockedUntil ~= nil and lockedUntil > now) then
		return "locked"
	end
	return if enabled then "on" else "off"
end

-- S61 (ROZWOJ 7.6): a player is in PvP combat within `window` seconds of the last player hit (dealt or taken).
function PvpRules.inPvpCombat(now: number, lastPvpCombat: number?, window: number): boolean
	return lastPvpCombat ~= nil and now - lastPvpCombat <= window
end

return PvpRules
