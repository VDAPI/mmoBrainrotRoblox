--!strict
-- Kaplan A (pakiet I1): what Roll of the Dice remembers between casts, on the server. Rules are Logic/Roll; this keeps
-- the state and publishes the caster's part as the state branch { "skills", "dice" } = { next?, reroll? }:
--   memory   Streak (rollStreak): per caster, per ally (UserId) the last face and its run (Roll.Memory)
--   next     Coin (rollPreroll): the caster's own next face, drawn ahead (a face name)
--   pending  Die in Hand (rollReroll): an ally's one reroll of the face they got, until the face ends (`reroll` =
--            its end in server time); RerollDice (SkillService) spends it
-- Kaplan A (pakiet I2, Logic/PartyLuck):
--   shared   Shared Chance (rollSharedCrit): per ally the casters whose face they got with the node; a crit of the ally
--            while the face runs (StatusEffectService.HasSkillFrom) gives that caster mana (Dice.onCrit)
--   autoAt   Eternal Wheel (hook autoRoll): the time of the caster's last automatic roll (Dice.autoDue)
-- SkillService sets the publisher (PlayerStateService) and forgets a player who leaves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local PartyLuck = require(ReplicatedStorage.Shared.Logic.PartyLuck)
local Roll = require(ReplicatedStorage.Shared.Logic.Roll)

local Dice = {}

type Pending = { endsAt: number, reroll: () -> boolean }

local memories: { [Player]: { [number]: Roll.Memory } } = {}
local nextFace: { [Player]: string } = {}
local pending: { [Player]: Pending } = {}
local publisher: ((player: Player, value: { [string]: any }) -> ())? = nil
-- I2: ally -> caster -> { spec, skillId } (Shared Chance); caster -> last mana time; caster -> last automatic roll
local shared: { [Player]: { [Player]: { spec: PartyLuck.SharedCrit, skillId: string } } } = {}
local sharedAt: { [Player]: number } = {}
local autoAt: { [Player]: number } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- The caster's published part (next face, end of the pending reroll).
function Dice.view(player: Player): { [string]: any }
	local entry = pending[player]
	return {
		next = nextFace[player],
		reroll = if entry and entry.endsAt > now() then entry.endsAt else nil,
	}
end

function Dice.publish(player: Player)
	if publisher then
		publisher(player, Dice.view(player))
	end
end

function Dice.SetPublisher(fn: (player: Player, value: { [string]: any }) -> ())
	publisher = fn
end

-- Streak: the memory of `caster`'s die on `ally` (made on first use).
function Dice.memory(caster: Player, ally: Player): Roll.Memory
	local list = memories[caster]
	if not list then
		list = {}
		memories[caster] = list
	end
	local memory = list[ally.UserId]
	if not memory then
		memory = Roll.newMemory()
		list[ally.UserId] = memory
	end
	return memory
end

-- Coin: the caster's next face (nil = none drawn yet).
function Dice.next(caster: Player): string?
	return nextFace[caster]
end

function Dice.setNext(caster: Player, face: string?)
	if nextFace[caster] == face then
		return
	end
	nextFace[caster] = face :: any -- nil clears it
	Dice.publish(caster)
end

-- Die in Hand: `ally` may reroll once within `seconds` (a newer roll replaces an older offer).
function Dice.offerReroll(ally: Player, seconds: number, reroll: () -> boolean)
	if seconds <= 0 then
		return
	end
	pending[ally] = { endsAt = now() + seconds, reroll = reroll }
	Dice.publish(ally)
end

-- Spends `ally`'s reroll: (false, errorKey) without one.
function Dice.reroll(ally: Player): (boolean, string?)
	local entry = pending[ally]
	pending[ally] = nil
	if not entry or entry.endsAt <= now() then
		if entry then
			Dice.publish(ally)
		end
		return false, "skills.dice.noReroll"
	end
	local ok = entry.reroll()
	Dice.publish(ally)
	if not ok then
		return false, "skills.dice.noReroll"
	end
	return true, nil
end

-- Shared Chance: `ally` holds a face `caster` gave with the node (the newest spec counts).
function Dice.share(ally: Player, caster: Player, spec: PartyLuck.SharedCrit, skillId: string)
	local list = shared[ally]
	if not list then
		list = {}
		shared[ally] = list
	end
	list[caster] = { spec = spec, skillId = skillId }
end

-- Shared Chance: `ally` landed a crit. Every caster whose face the ally still holds gets mana (`grant(caster, spec,
-- lastAt)` returns the mana given, 0 = none; it reads max mana and adds it). `holds(ally, caster, skillId)` checks the
-- running face.
function Dice.onCrit(
	ally: Player,
	holds: (ally: Player, caster: Player, skillId: string) -> boolean,
	grant: (caster: Player, spec: PartyLuck.SharedCrit, lastAt: number?, t: number) -> number
)
	local list = shared[ally]
	if not list then
		return
	end
	local t = now()
	for caster, entry in list do
		if caster.Parent == nil or not holds(ally, caster, entry.skillId) then
			list[caster] = nil
		elseif grant(caster, entry.spec, sharedAt[caster], t) > 0 then
			sharedAt[caster] = t
		end
	end
	if next(list) == nil then
		shared[ally] = nil
	end
end

-- Eternal Wheel: true (and the time kept) when the caster's automatic roll is due every `interval` s.
function Dice.autoDue(caster: Player, interval: number): boolean
	local t = now()
	if not PartyLuck.autoDue(autoAt[caster], t, interval) then
		return false
	end
	autoAt[caster] = t
	return true
end

function Dice.forget(player: Player)
	memories[player] = nil
	nextFace[player] = nil
	pending[player] = nil
	shared[player] = nil
	sharedAt[player] = nil
	autoAt[player] = nil
	for _, list in memories do
		list[player.UserId] = nil
	end
	for _, list in shared do
		list[player] = nil
	end
end

return Dice
