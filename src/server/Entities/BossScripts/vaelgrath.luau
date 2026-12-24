--!strict
-- Vaelgrath, the Frost Dragon (boss 100). Data (Data/Bosses): phase 1 "the ground" (breath, wings, tail, the frost
-- tomb), phase 2 "the sky" (hail of ice, the ice comet, the avalanche, dragonspawn that fight beside it), phase 3
-- "fire and ice" (the glacial ring, Absolute Zero, a second shield wave). The script adds (audit lochy 2026-12-15,
-- Logic/VaelgrathFight):
--   * phase 2: a real flight of FLIGHT_SECONDS: the dragon rises FLIGHT_HEIGHT studs, circles the arena, makes
--     FLIGHT_PASSES breath runs across it along a strip through a fighter (a line to step out of), the hail of ice after each, and lands on a
--     random spot with a shock wave; it cannot be hit in the air,
--   * phase 3: the frost storm. Two neighbouring braziers burn with a blue rim (blue = a safe place), the others are
--     frozen over; every few seconds the older fire freezes and the next one round the hall flares up
--     (Data/BossTuning.braziers); every STORM_TICK seconds a fighter farther than WARM_RADIUS from a burning brazier
--     gets one more chill mark (shown over the character, attribute Chill); only the CHILL_PIPS-th mark freezes (the full blow), and every tick out there after it; warmth clears
--     the marks,
--   * the finisher: at FINISH_AT of its health the dragon falls (it cannot be hurt) and every fighter may drive the
--     Thorn of Vael in for FINISH_WINDOW seconds (Net BossFinisher); the fall is short when every fighter has won it
--     before. Nobody in time: it rises and fights on (the Thorn comes back after FINISH_AGAIN seconds).
-- Brazier positions match World/Layouts/dungeon_frostpeak (relative to the arena centre at 0, -10).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local HallSign = require(script.Parent.Parent.HallSign)
local VaelgrathFight = require(ReplicatedStorage.Shared.Logic.VaelgrathFight)

local Vaelgrath = {}

local BRAZIERS = { Vector3.new(-32, 0, -22), Vector3.new(32, 0, -22), Vector3.new(-32, 0, 38), Vector3.new(32, 0, 38) }
local ROUND = { 1, 2, 4, 3 } -- BRAZIERS in the order round the hall
local WARM_RADIUS = 9
local STORM_TICK = 3
local CHILL_PIPS = 3
-- = VaelgrathFight.flightPlan(FLIGHT_PASSES, PASS_GAP, LAND_WARN).total, rounded up (the balance model reads it)
local FLIGHT_SECONDS = 22
local FLIGHT_PASSES = 2
local FLIGHT_HEIGHT = 14
local FLIGHT_RADIUS = 36
local FLIGHT_SPEED = 34
-- bossy-R06: a run's breath reaches the rim of the floor; the dragon itself (14 studs from its middle to its wing tips and
-- head, 33 up) turns short of the ancestor's ribs, which come under 45 studs only past 80 from the middle
local FLIGHT_EDGE = 64
local BREATH_EDGE = 74
local PASS_GAP = 7
local PASS_WARN = 2.2
local PASS_WIDTH = 12
local PASS_SPEED = 70
local LAND_WARN = 2.5
local LAND_RADIUS = 14
local FINISH_AT = 0.1
local FINISH_WINDOW = 8
local FINISH_FALL = 3
local FINISH_FALL_SHORT = 1
local FINISH_AGAIN = 20

local RIM = "#6FC8FF" -- blue rim = a safe place (the telegraph colours)
local FLARE = "#FFB45A"
local FROZEN = "#A8D8F0"

-- bossy-R06: the hall's own braziers (Data/CaveModels, sign "brazier": the bowl and the ring of wet rock under it). A dead
-- fire is frozen mid-flame over an iced ring; a dying one sinks to dark embers and back.
local BRAZIER_NEAR = 4
local LOOKS: { [string]: { [string]: HallSign.Look } } = {
	ice = {
		ogien = { color = FROZEN, material = Enum.Material.Ice },
		ogien_j = { color = "#DDF2FF", material = Enum.Material.Ice },
		mokra = { color = "#3A4650", material = Enum.Material.Ice }, -- greyish: pale blue would read as a safe place
		Flame = { color = FROZEN },
	},
	dim = { ogien = { color = "#7A2E08" }, ogien_j = { color = "#B4560E" }, Flame = { color = FLARE } },
}

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function state(boss: any): any
	if not boss.vg then
		boss.vg = { frozen = 0, chill = {}, parts = {}, baskets = {} }
	end
	return boss.vg
end

local function warm(boss: any, position: Vector3): boolean
	local centre = boss.centre.Position
	for _, basket in state(boss).baskets do
		if basket.lit and flat(position, centre + basket.offset) <= WARM_RADIUS then
			return true
		end
	end
	return false
end

local function groundY(boss: any): number
	return boss.centre.Position.Y
end

-- The arena floor at an offset from the centre.
local function ground(boss: any, x: number, z: number): Vector3
	local c = boss.centre.Position
	return Vector3.new(c.X + x, groundY(boss), c.Z + z)
end

local function groundAt(boss: any, spot: VaelgrathFight.Spot): Vector3
	return ground(boss, spot.x, spot.z)
end

local function blow(id: string, shape: string, damage: number, size: { [string]: number }, windup: number)
	return {
		id = id,
		shape = shape,
		origin = "self",
		radius = size.radius,
		length = size.length,
		width = size.width,
		windup = windup,
		damage = damage,
		cooldown = windup,
		element = "ice",
		damageKind = "magic",
	}
end

-- The braziers --------------------------------------------------------------------------------------------------------

-- The signs of one brazier: its rim, its light and the ice over a dead fire (setBasket shows them).
local function basketAt(st: any, offset: Vector3, at: Vector3)
	local rim: { Part } = {}
	local segments = 24
	local length = 2 * WARM_RADIUS * math.sin(math.pi / segments) + 0.3
	for k = 1, segments do
		local a = (k - 0.5) / segments * math.pi * 2
		local part = Instance.new("Part")
		part.Name = "VaelgrathWarmRim"
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.Material = Enum.Material.Neon
		part.Color = Color3.fromHex(RIM)
		part.Size = Vector3.new(length, 0.25, 0.6)
		local p = at + Vector3.new(math.cos(a) * WARM_RADIUS, 0.2, math.sin(a) * WARM_RADIUS)
		part.CFrame = CFrame.lookAt(p, at + Vector3.new(0, 0.2, 0)) * CFrame.Angles(0, math.pi / 2, 0)
		part.Transparency = 1
		part.Parent = Workspace
		table.insert(rim, part)
		table.insert(st.parts, part)
	end
	local real = HallSign.near("brazier", at, BRAZIER_NEAR)
	local lamp = HallSign.lamps(real)[1]
	if lamp then
		-- the hall's Blender brazier burns and freezes itself: no lamp and no ball of ice of the script's over it
		table.insert(st.baskets, { offset = offset, rim = rim, real = real, light = lamp, glow = lamp.Brightness })
		return
	end
	local holder = Instance.new("Part")
	holder.Name = "VaelgrathFlare"
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.one
	holder.Position = at + Vector3.new(0, 4, 0)
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex(FLARE)
	light.Range = 18
	light.Enabled = false
	light.Parent = holder
	holder.Parent = Workspace
	table.insert(st.parts, holder)
	local ice = Instance.new("Part")
	ice.Name = "VaelgrathFrozenFire"
	ice.Shape = Enum.PartType.Ball
	ice.Anchored = true
	ice.CanCollide = false
	ice.CanQuery = false
	ice.CanTouch = false
	ice.CastShadow = false
	ice.Material = Enum.Material.Ice
	ice.Color = Color3.fromHex(FROZEN)
	ice.Transparency = 1
	ice.Size = Vector3.one * 7
	ice.Position = at + Vector3.new(0, 4, 0)
	ice.Parent = Workspace
	table.insert(st.parts, ice)
	table.insert(st.baskets, { offset = offset, rim = rim, light = light, ice = ice, glow = 3 })
end

-- The hall's own brazier: "lit" (as it stands before the storm), "dim" (dying) or "ice".
local function dress(basket: any, look: string)
	if not basket.real or basket.look == look then
		return
	end
	basket.look = look
	if basket.sign then
		basket.sign.restore()
	end
	basket.sign = if LOOKS[look] then HallSign.show(basket.real, LOOKS[look]) else nil
end

-- Lights a brazier or freezes it over.
local function setBasket(basket: any, lit: boolean)
	basket.lit = lit
	dress(basket, if lit then "lit" else "ice")
	if basket.ice then
		basket.ice.Transparency = if lit then 1 else 0.1
		basket.light.Enabled = lit
	end
	for _, part in basket.rim do
		part.Transparency = if lit then 0 else 1
	end
	-- the flare: a burst of warm light that settles into a steady glow
	basket.light.Brightness = if lit then basket.glow * 2.7 else 0
	if lit then
		task.delay(1.5, function()
			if basket.lit then
				basket.light.Brightness = basket.glow
			end
		end)
	end
end

local function flareBraziers(boss: any)
	local st = state(boss)
	for _, index in ROUND do
		local offset = BRAZIERS[index]
		basketAt(st, offset, ground(boss, offset.X, offset.Z))
	end
end

-- The fires of the storm move round the hall; a dying one blinks.
local function stepBraziers(boss: any, now: number)
	local st = state(boss)
	local storm = st.storm
	if not storm then
		return
	end
	local elapsed = math.max(0, now - storm.startedAt)
	for i, basket in st.baskets do
		local slot = i - 1 + storm.first
		local lit, fading = VaelgrathFight.brazier(slot, #st.baskets, elapsed, BossTuning.braziers)
		if lit ~= basket.lit then
			setBasket(basket, lit)
		end
		if fading then
			local low = math.floor(now * 4) % 2 == 0
			for _, part in basket.rim do
				part.Transparency = if low then 0.75 else 0
			end
			if basket.real then
				dress(basket, if low then "dim" else "lit")
				basket.light.Brightness = basket.glow * (if low then 0.25 else 1)
			end
			if not storm.told then
				storm.told = true
				boss.services.announce("boss.vaelgrath.fireDies", nil)
			end
		end
	end
end

-- The storm ------------------------------------------------------------------------------------------------------------

local function setChill(player: Player, marks: number)
	local character = player.Character
	if character then
		character:SetAttribute("Chill", if marks > 0 then marks else nil)
	end
end

local function stepStorm(boss: any, now: number)
	local st = state(boss)
	local storm = st.storm
	if not storm or now < storm.nextTick then
		return
	end
	storm.nextTick = now + STORM_TICK
	local fighters = boss.services.fighters()
	for player in st.chill do
		if not table.find(fighters, player) then
			st.chill[player] = nil
			setChill(player, 0)
		end
	end
	for _, player in fighters do
		local position = boss.services.position(player)
		if position then
			local marks, hit = VaelgrathFight.chill(st.chill[player] or 0, warm(boss, position), CHILL_PIPS)
			st.chill[player] = marks
			setChill(player, marks)
			if hit then
				st.frozen += 1
				boss:Hazard({
					id = "freezingStorm",
					shape = "circle",
					origin = "self",
					radius = 2,
					windup = 0,
					damage = BossTuning.hazards.vaelgrath.freezingStorm, -- S87: Data/BossTuning (balance plan D3)
					cooldown = STORM_TICK,
					element = "ice",
					damageKind = "magic",
				}, player, CFrame.new(position - Vector3.new(0, 3, 0)))
			end
		end
	end
end

-- The flight -----------------------------------------------------------------------------------------------------------

local function hold(monster: any)
	monster.state = "cast"
	monster.castEnd = math.huge
	monster.castArea = nil
end

local function release(monster: any)
	if monster.state == "cast" and monster.castEnd == math.huge then
		monster.castEnd = 0
		monster.state = "chase"
	end
end

local function startFlight(boss: any, now: number)
	local monster = boss.monster
	local humanoid = monster.humanoid :: Humanoid
	local plan = VaelgrathFight.flightPlan(FLIGHT_PASSES, PASS_GAP, LAND_WARN)
	plan.total = math.min(plan.total, FLIGHT_SECONDS)
	state(boss).flight = {
		start = now,
		plan = plan,
		hip = humanoid.HipHeight,
		step = 0,
		done = 0,
		hailed = 0,
		landing = false,
		speed = FLIGHT_SPEED,
	}
	monster.invulnerable = true
	monster.model:SetAttribute("Flying", true)
	hold(monster)
	humanoid.HipHeight += FLIGHT_HEIGHT
end

local function land(boss: any, spot: Vector3)
	local st = state(boss)
	local flight = st.flight
	local monster = boss.monster
	if not flight or not monster:IsAlive() then
		return
	end
	st.flight = nil
	local humanoid = monster.humanoid :: Humanoid
	local root = monster.root :: BasePart
	humanoid.HipHeight = flight.hip
	monster.model:PivotTo(CFrame.new(spot + Vector3.new(0, flight.hip + root.Size.Y / 2, 0)) * root.CFrame.Rotation)
	monster.model:SetAttribute("Flying", nil)
	monster.invulnerable = #boss.shielded > 0
	release(monster)
	monster:RefreshSpeed(monster.speedFactor)
	boss.nextGlobal = math.max(boss.nextGlobal, os.clock() + 1.5)
	boss.services.announce("boss.vaelgrath.landed", nil)
end

local function pass(boss: any)
	local st = state(boss)
	local monster = boss.monster
	local fighters = boss.services.fighters()
	if #fighters == 0 then
		return
	end
	local target = boss.services.position(fighters[boss.random:NextInteger(1, #fighters)])
	local centre = boss.centre.Position
	local root = monster.root :: BasePart
	local angle = math.atan2(root.Position.Z - centre.Z, root.Position.X - centre.X)
	local through = if target then { x = target.X - centre.X, z = target.Z - centre.Z } else nil
	local from, to = VaelgrathFight.passLine(FLIGHT_RADIUS + 4, angle, through, BREATH_EDGE)
	local _, turn = VaelgrathFight.passLine(FLIGHT_RADIUS + 4, angle, through, FLIGHT_EDGE)
	local a, b = groundAt(boss, from), groundAt(boss, to)
	local ability = blow(
		"flightBreath",
		"line",
		BossTuning.hazards.vaelgrath.flightBreath,
		{ length = (b - a).Magnitude, width = PASS_WIDTH },
		PASS_WARN
	)
	local area = CFrame.lookAt(a, b)
	local travel = (b - a).Magnitude / PASS_SPEED
	boss.services.telegraph(monster, ability, area, { mechanic = "avoid", travel = travel })
	local humanoid = monster.humanoid :: Humanoid
	humanoid:MoveTo(a)
	st.flight.passing = true
	task.delay(PASS_WARN, function()
		if not monster:IsAlive() or not st.flight then
			return
		end
		-- bossy.pomysly A5: the blow travels under the dragon (stepSweep), it no longer lands on the whole line at once
		st.flight.sweep = { ability = ability, area = area, start = os.clock(), from = 0, hit = {} }
		st.flight.speed = PASS_SPEED
		humanoid.WalkSpeed = PASS_SPEED
		humanoid:MoveTo(groundAt(boss, turn))
		task.delay(travel, function()
			if st.flight then
				st.flight.passing = false
				st.flight.speed = FLIGHT_SPEED
			end
		end)
	end)
end

local function startLanding(boss: any)
	local monster = boss.monster
	local angle = boss.random:NextNumber() * math.pi * 2
	local r = boss.random:NextNumber() * 20
	local spot = ground(boss, math.cos(angle) * r, math.sin(angle) * r)
	local ability = blow("landing", "circle", BossTuning.hazards.vaelgrath.landing, { radius = LAND_RADIUS }, LAND_WARN)
	local area = CFrame.new(spot)
	boss.services.telegraph(monster, ability, area, { mechanic = "avoid" });
	(monster.humanoid :: Humanoid):MoveTo(spot)
	task.delay(LAND_WARN, function()
		if monster:IsAlive() and state(boss).flight then
			boss.services.resolve(monster, ability, area, nil)
			land(boss, spot)
		end
	end)
end

-- The part of the strip the dragon has flown over since the last tick.
local function stepSweep(boss: any, flight: any, now: number)
	local sweep = flight.sweep
	if not sweep then
		return
	end
	local length = sweep.ability.length
	local to = (now - sweep.start) * PASS_SPEED
	local last = to >= length
	boss.services.resolve(
		boss.monster,
		sweep.ability,
		sweep.area,
		{ sweep = { from = sweep.from, to = if last then length + 1 else to, hit = sweep.hit, last = last } }
	)
	sweep.from = to
	if last then
		flight.sweep = nil
	end
end

local function stepFlight(boss: any, now: number): boolean
	local st = state(boss)
	local flight = st.flight
	if not flight then
		return false
	end
	local monster = boss.monster
	monster.invulnerable = true
	hold(monster) -- a stun would send it chasing in the air
	-- every tick: any status on the dragon (a burn, a slow) sets its walking pace again
	local humanoid = monster.humanoid :: Humanoid
	humanoid.WalkSpeed = flight.speed
	stepSweep(boss, flight, now)
	local t = now - flight.start
	local plan = flight.plan
	if flight.landing then
		return true
	end
	if t >= plan.land then
		flight.landing = true
		startLanding(boss)
		return true
	end
	local due = plan.passes[flight.done + 1]
	if due and t >= due then
		flight.done += 1
		pass(boss)
		return true
	end
	-- bossy.pomysly B3: the hail of ice (its own attack) falls in the lap between two runs
	local hail = plan.hails[flight.hailed + 1]
	if hail and t >= hail then
		flight.hailed += 1
		boss:CastNow("blizzard")
	end
	if not flight.passing and t >= plan.rise then
		-- the lap: on to the next point of the circle once near the current one
		local root = monster.root :: BasePart
		local point = groundAt(boss, VaelgrathFight.lapPoint(FLIGHT_RADIUS, flight.step, 12))
		if flat(root.Position, point) < 8 then
			flight.step += 1
			point = groundAt(boss, VaelgrathFight.lapPoint(FLIGHT_RADIUS, flight.step, 12))
		end
		humanoid:MoveTo(point)
	end
	return true
end

-- The finisher ---------------------------------------------------------------------------------------------------------

local function startFall(boss: any, now: number)
	local monster = boss.monster
	local short = boss.services.veterans ~= nil and boss.services.veterans()
	local fall = if short then FINISH_FALL_SHORT else FINISH_FALL
	state(boss).finisher = { opensAt = now + fall, closesAt = now + fall + FINISH_WINDOW, open = false }
	boss:ClearMechanics()
	boss.staggerUntil = 0 -- a stagger from a broken channel would end the fall's
	monster.invulnerable = true
	hold(monster);
	(monster.humanoid :: Humanoid):MoveTo((monster.root :: BasePart).Position)
	monster.model:SetAttribute("Staggered", true)
	monster.model:SetAttribute("Fallen", true)
	boss.services.announce("boss.vaelgrath.falls", nil)
end

local function stepFinisher(boss: any, now: number): boolean
	local st = state(boss)
	local monster = boss.monster
	local fin = st.finisher
	if not fin then
		if
			now >= (st.finisherAgain or 0)
			and not st.flight
			and VaelgrathFight.finisherDue(boss:HpFraction(), FINISH_AT, false)
		then
			startFall(boss, now)
			return true
		end
		return false
	end
	hold(monster) -- a stun would stand it up
	if not fin.open and now >= fin.opensAt then
		fin.open = true
		monster.model:SetAttribute("FinisherUntil", Workspace:GetServerTimeNow() + math.max(0, fin.closesAt - now))
	end
	if now >= fin.closesAt then
		-- nobody drove the Thorn in: the dragon rises and fights on
		st.finisher = nil
		st.finisherAgain = now + FINISH_AGAIN
		monster.invulnerable = #boss.shielded > 0
		release(monster)
		monster.model:SetAttribute("Staggered", nil)
		monster.model:SetAttribute("Fallen", nil)
		monster.model:SetAttribute("FinisherUntil", nil)
		boss.nextGlobal = math.max(boss.nextGlobal, now + 1.5)
		boss.services.announce("boss.vaelgrath.rises", nil)
		return false
	end
	return true
end

function Vaelgrath.onFinisher(boss: any, player: Player)
	local fin = state(boss).finisher
	local monster = boss.monster
	if not fin or not fin.open or os.clock() > fin.closesAt + 0.5 then
		return
	end
	-- bossy.pomysly A7: the client's prompt is no proof of being there
	local at = boss.services.position(player)
	local reach = BossTuning.thorn.range + BossTuning.thorn.slack
	if not at or (at - (monster.root :: BasePart).Position).Magnitude > reach then
		return
	end
	state(boss).finisher = nil
	monster.invulnerable = false
	monster.model:SetAttribute("FinisherUntil", nil)
	monster.model:SetAttribute("Fallen", nil)
	monster:TakeDamage(monster.hp, player)
	if monster:IsAlive() then
		-- the player may not hurt it (over the level cap): another fighter's turn
		monster.invulnerable = true
		state(boss).finisher = fin
		monster.model:SetAttribute("Fallen", true)
		monster.model:SetAttribute(
			"FinisherUntil",
			Workspace:GetServerTimeNow() + math.max(0, fin.closesAt - os.clock())
		)
	end
end

-- The frost storm with its braziers (phase 3).
local function startStorm(boss: any, now: number)
	state(boss).storm =
		{ nextTick = now + STORM_TICK, startedAt = now, first = boss.random:NextInteger(0, 3), told = false }
	flareBraziers(boss)
end

-- Hooks ----------------------------------------------------------------------------------------------------------------

function Vaelgrath.onPhase(boss: any, phase: number)
	local st = state(boss)
	if phase == 2 then
		startFlight(boss, os.clock())
	elseif phase == 3 and not st.storm then
		startStorm(boss, os.clock())
	end
end

function Vaelgrath.onTick(boss: any, now: number): boolean?
	if stepFinisher(boss, now) then
		return true
	end
	stepBraziers(boss, now)
	stepStorm(boss, now)
	return stepFlight(boss, now)
end

-- Admin (/boss cast): the flight, the storm with the braziers and the fall, in any phase.
Vaelgrath.events = {
	flight = function(boss: any, now: number): boolean
		if state(boss).flight or #boss.shielded > 0 then
			return false
		end
		startFlight(boss, now)
		return true
	end,
	storm = function(boss: any, now: number): boolean
		if state(boss).storm then
			return false
		end
		startStorm(boss, now)
		return true
	end,
	fall = function(boss: any, now: number): boolean
		if state(boss).flight or state(boss).finisher then
			return false
		end
		startFall(boss, now)
		return true
	end,
}

function Vaelgrath.stats(boss: any): { [string]: number }
	return { frozen = state(boss).frozen }
end

function Vaelgrath.onDestroy(boss: any)
	local st = boss.vg
	if not st then
		return
	end
	for player in st.chill do
		setChill(player, 0)
	end
	st.chill = {}
	for _, part in st.parts do
		part:Destroy()
	end
	st.parts = {}
	for _, basket in st.baskets do
		basket.lit = false -- no late flare
		if basket.real then
			dress(basket, "lit")
			basket.light.Brightness = basket.glow
		end
	end
	st.baskets = {}
	st.storm = nil
	local model = boss.monster.model
	if model then
		model:SetAttribute("FinisherUntil", nil)
	end
end

return Vaelgrath
