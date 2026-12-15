--!strict
-- Kaplan A (pakiet I1): what Roll of the Dice remembers between casts, on the server. Rules are Logic/Roll; this keeps
-- the state and publishes the caster's part as the state branch { "skills", "dice" } = { next?, reroll? }:
--   memory   Streak (rollStreak): per caster, per ally (UserId) the last face and its run (Roll.Memory)
--   next     Coin (rollPreroll): the caster's own next face, drawn ahead (a face name)
--   pending  Die in Hand (rollReroll): an ally's one reroll of the face they got, until the face ends (`reroll` =
--            its end in server time); RerollDice (SkillService) spends it
-- SkillService sets the publisher (PlayerStateService) and forgets a player who leaves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Roll = require(ReplicatedStorage.Shared.Logic.Roll)

local Dice = {}

type Pending = { endsAt: number, reroll: () -> boolean }

local memories: { [Player]: { [number]: Roll.Memory } } = {}
local nextFace: { [Player]: string } = {}
local pending: { [Player]: Pending } = {}
local publisher: ((player: Player, value: { [string]: any }) -> ())? = nil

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
	nextFace[caster] = face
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

function Dice.forget(player: Player)
	memories[player] = nil
	nextFace[player] = nil
	pending[player] = nil
	for _, list in memories do
		list[player.UserId] = nil
	end
end

return Dice
