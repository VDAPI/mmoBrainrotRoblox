--!strict
-- Hunter A, the Trapper (Logic/HunterSnare, Data/HunterRules.Snare): the live "your snares" of every hunter on the
-- server, for the rules that look at them after the cast: Snare Chain (a blast sets off the armed snares near it),
-- Fortress (near your snares: less damage taken, an incoming modifier) and Killing Field (outside your ring: less
-- damage dealt, a shot modifier). Skills/Types/Movement adds and removes the snares; the modifiers are registered with
-- CombatService on the first snare a hunter lays (HunterSnares.ensure), and each reads its hook first, so nobody
-- without the nodes pays more than a hook lookup.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local HunterSnare = require(ReplicatedStorage.Shared.Logic.HunterSnare)

local Snare = HunterRules.Snare

local HunterSnares = {}

-- One armed snare: where it lies, until when, and how to set it off (Snare Chain)
export type Live = {
	at: Vector3,
	expires: number,
	spring: (() -> ())?,
}

type Ring = { at: Vector3, radius: number, expires: number }

local snares: { [Player]: { Live } } = setmetatable({}, { __mode = "k" }) :: any
local rings: { [Player]: { Ring } } = setmetatable({}, { __mode = "k" }) :: any
local registered = false

local function flat(v: Vector3): HunterSnare.Point
	return { x = v.X, z = v.Z }
end

local function rootOf(player: Player): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else nil
end

-- The player's armed snares, the expired ones dropped.
local function liveOf(player: Player): { Live }
	local list = snares[player]
	if not list then
		return {}
	end
	local now = os.clock()
	for i = #list, 1, -1 do
		if list[i].expires <= now then
			table.remove(list, i)
		end
	end
	return list
end

local function ringsOf(player: Player): { HunterSnare.Ring }
	local list = rings[player]
	local out: { HunterSnare.Ring } = {}
	if not list then
		return out
	end
	local now = os.clock()
	for i = #list, 1, -1 do
		local ring = list[i]
		if ring.expires <= now then
			table.remove(list, i)
		else
			table.insert(out, { x = ring.at.X, z = ring.at.Z, radius = ring.radius })
		end
	end
	return out
end

-- Registers Fortress and Killing Field with CombatService once (Combat = the CombatService of ctx.services).
-- Przegląd Łowcy A D6: the leaving player's snares and rings go (their springs hold the cast's ctx, so the weak keys
-- alone never let them go).
function HunterSnares.forget(player: Player)
	snares[player] = nil
	rings[player] = nil
end

function HunterSnares.ensure(Combat: any)
	if registered then
		return
	end
	registered = true
	Players.PlayerRemoving:Connect(HunterSnares.forget)
	Combat.RegisterIncomingModifier(function(player: Player, _source: string, _attacker: any?): number
		local hook = Combat.Hook(player, "snareFortress")
		if hook <= 0 then
			return 0
		end
		local list = liveOf(player)
		local at = rootOf(player)
		if #list == 0 or not at then
			return 0
		end
		local points: { HunterSnare.Point } = {}
		for _, live in list do
			table.insert(points, flat(live.at))
		end
		return HunterSnare.fortressGuard(hook, HunterSnare.near(at.X, at.Z, points, Snare.fortressRadius))
	end)
	Combat.RegisterShotModifier(function(player: Player, _target: any, _params: any, _options: any?): number
		local hook = Combat.Hook(player, "snareRing")
		if hook <= 0 then
			return 1
		end
		local at = rootOf(player)
		return HunterSnare.ringMul(hook, at ~= nil and HunterSnare.inRing(at.X, at.Z, ringsOf(player)))
	end)
end

-- Adds an armed snare; returns it (pass it to HunterSnares.remove when it springs).
function HunterSnares.add(player: Player, at: Vector3, lifetime: number, spring: (() -> ())?): Live
	local live: Live = { at = at, expires = os.clock() + lifetime, spring = spring }
	local list = snares[player]
	if not list then
		list = {}
		snares[player] = list
	end
	table.insert(list, live)
	return live
end

function HunterSnares.remove(player: Player, live: Live)
	local list = snares[player]
	if list then
		local index = table.find(list, live)
		if index then
			table.remove(list, index)
		end
	end
end

-- A ring of Killing Field: the hunter is "inside" within `radius` of its centre while it lasts.
function HunterSnares.addRing(player: Player, at: Vector3, radius: number, lifetime: number)
	local list = rings[player]
	if not list then
		list = {}
		rings[player] = list
	end
	table.insert(list, { at = at, radius = radius, expires = os.clock() + lifetime })
end

-- Hunter A P6c (Services/HunterVenomService: Venom Tips, Thrift, Hunting Ground): fn(player, at, radius, caught) after
-- one of "your snares" sprang (Skills/Types/Movement fire); caught = the enemies in its circle.
export type SpringListener = (player: Player, at: Vector3, radius: number, caught: { any }) -> ()
local springListeners: { SpringListener } = {}

function HunterSnares.onSpring(fn: SpringListener)
	table.insert(springListeners, fn)
end

function HunterSnares.sprang(player: Player, at: Vector3, radius: number, caught: { any })
	for _, fn in springListeners do
		fn(player, at, radius, caught)
	end
end

-- Snare Chain: sets off the player's other armed snares within Snare.chainRadius of `at` (each once: a snare leaves
-- the list before its spring runs, so chains never loop).
function HunterSnares.chain(player: Player, at: Vector3)
	local list = liveOf(player)
	local points: { HunterSnare.Point } = {}
	for _, live in list do
		table.insert(points, flat(live.at))
	end
	local hit: { Live } = {}
	for _, index in HunterSnare.chained(at.X, at.Z, points, Snare.chainRadius) do
		local live = list[index]
		if (live.at - at).Magnitude > 0.05 then -- not the snare that went off itself
			table.insert(hit, live)
		end
	end
	for _, live in hit do
		HunterSnares.remove(player, live)
		local spring = live.spring
		if spring then
			task.spawn(spring)
		end
	end
end

return HunterSnares
