--!strict
-- Azgor, Lord of Flames (boss 70). Data (Data/Bosses): fire waves along a line at a random player, flame
-- cleave, meteors under every player; a shield wave at the start of phases 2 (70 %) and 3 (35 %); phase 3 inferno ring.
-- The script adds (audit lochy 2026-12-15, Logic/AzgorFight):
--   * the lava field of phase 3: the floor past a safe circle turns to lava all the way over the moat (no ledge to
--     wait on) after WARN seconds of warning (the lava pulses, the safe circle has a blue rim); the safe circle shrinks
--     from SAFE_START to SAFE_END as Azgor's health falls from SHRINK_FROM to SHRINK_TO; standing on lava burns every
--     TICK seconds,
--   * the Chains (phases 2 and 3, never behind the shield): three golden runes light up (in phase 3 near the rim of
--     the safe circle, never farther than BossTuning.chains.ringMax); every rune stood on within the window binds
--     Azgor: he is stunned, takes more damage and skips his next inferno ring (Data/BossTuning.chains), and his lava
--     is out until the Chains end (then it warns again for WARN seconds),
--     bossy-R06: in the Blender hall the lava of the Maw goes cold with it and the runes of the Chains' pillars flare,
--   * slag of a fallen helper: a grey patch where it fell that the lava does not burn for SLAG_SECONDS.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AzgorFight = require(ReplicatedStorage.Shared.Logic.AzgorFight)
local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local HallSign = require(script.Parent.Parent.HallSign)

local Azgor = {}

-- the lava reaches over the moat (82-96) and the causeway's niche: it burns where it is drawn
local LAVA_OUTER = 104
local SAFE_START = 50
local SAFE_END = 20
local SHRINK_FROM = 0.35
local SHRINK_TO = 0.05
local WARN = 3
local TICK = 1
local RUNE_SIZE = 4
local SLAG_RADIUS = 6
local SLAG_SECONDS = 10

local LAVA = "#E8541A"
local COLD_LAVA = "#2E2420" -- the lava while Azgor is bound
local BASALT = "#3A2A22"
local SAFE_RIM = "#6FC8FF" -- blue rim = a safe place (the telegraph colours)
local GOLD = "#E8C25A" -- gold = stand together
local GOLD_LIT = "#FFF1B8"
local CHAIN = "#8FD8FF" -- the Chains' blue runes of the story
local SLAG = "#8A8580"
local HALL = 160 -- studs round the centre: the whole hall
local COALS = "#5A2412" -- the Maw's fire while Azgor is bound

-- `height` = the disc's centre over the floor (it is 0.3 thick). bossy.walka: every top is 0.11-0.23: over a hall's
-- floor pattern (at most 0.1) and under the filled telegraphs (top 0.26 and up), which higher discs hid in phase 3.
local function makeDisc(name: string, radius: number, centre: Vector3, color: string, height: number): Part
	local disc = Instance.new("Part")
	disc.Name = name
	disc.Shape = Enum.PartType.Cylinder
	disc.Anchored = true
	disc.CanCollide = false
	disc.CanQuery = false
	disc.CanTouch = false
	disc.CastShadow = false
	disc.Material = Enum.Material.Neon
	disc.Color = Color3.fromHex(color)
	disc.Size = Vector3.new(0.3, radius * 2, radius * 2)
	disc.CFrame = CFrame.new(centre + Vector3.new(0, height, 0)) * CFrame.Angles(0, 0, math.rad(90))
	disc.Parent = workspace
	return disc
end

local function resize(disc: Part, radius: number)
	disc.Size = Vector3.new(disc.Size.X, radius * 2, radius * 2)
end

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function state(boss: any): any
	if not boss.az then
		boss.az = { burns = 0, slag = {}, seen = {}, nextRunes = os.clock() + BossTuning.chains.every * 0.5 }
	end
	return boss.az
end

local function safeRadius(boss: any): number
	return AzgorFight.safeRadius(boss:HpFraction(), SHRINK_FROM, SHRINK_TO, SAFE_START, SAFE_END)
end

-- Lava -----------------------------------------------------------------------------------------------------------------

local function startLava(boss: any)
	local st = state(boss)
	local centre = boss.centre.Position
	local lava = makeDisc("AzgorLava", LAVA_OUTER, centre, LAVA, -0.04)
	lava.Transparency = 0.6
	local rim = makeDisc("AzgorSafeRim", SAFE_START + 1.2, centre, SAFE_RIM, -0.01)
	local safe = makeDisc("AzgorSafe", SAFE_START, centre, BASALT, 0.02)
	safe.Material = Enum.Material.Basalt
	local now = os.clock()
	st.lava = { lava = lava, rim = rim, safe = safe, burnsFrom = now + WARN, nextTick = now + WARN }
end

local function onSlag(st: any, position: Vector3, now: number): boolean
	for _, patch in st.slag do
		if now < patch.untilAt and flat(position, patch.at) <= SLAG_RADIUS then
			return true
		end
	end
	return false
end

local function stepLava(boss: any, now: number)
	local st = state(boss)
	local lava = st.lava
	if not lava then
		return
	end
	local radius = safeRadius(boss)
	resize(lava.safe, radius)
	resize(lava.rim, radius + 1.2)
	if st.bound then
		-- bossy.pomysly B1: a bound Azgor's lava goes out; it warns again before it burns
		lava.lava.Color = Color3.fromHex(COLD_LAVA)
		lava.lava.Transparency = 0.3
		lava.burnsFrom = now + WARN
		lava.nextTick = lava.burnsFrom
		return
	end
	lava.lava.Color = Color3.fromHex(LAVA)
	if now < lava.burnsFrom then
		-- the warning: the lava pulses before it burns
		lava.lava.Transparency = 0.35 + 0.3 * math.abs(math.sin(now * 5))
		return
	end
	lava.lava.Transparency = 0.15
	if now < lava.nextTick then
		return
	end
	lava.nextTick = now + TICK
	local centre = boss.centre.Position
	for _, player in boss.services.fighters() do
		local position = boss.services.position(player)
		if
			position
			and AzgorFight.burns(flat(position, centre), radius, LAVA_OUTER)
			and not onSlag(st, position, now)
		then
			st.burns += 1
			boss:Hazard({
				id = "lava",
				shape = "circle",
				origin = "self",
				radius = 2,
				windup = 0,
				damage = BossTuning.hazards.azgor.lava, -- S87: Data/BossTuning (balance plan D3)
				cooldown = TICK,
				element = "fire",
				damageKind = "magic",
			}, player, CFrame.new(position - Vector3.new(0, 3, 0)))
		end
	end
end

-- Slag of the fallen helpers --------------------------------------------------------------------------------------------

local function stepSlag(boss: any, now: number)
	local st = state(boss)
	for _, summon in boss.summons do
		if not st.seen[summon] and not summon:IsAlive() then
			st.seen[summon] = true
			local root = summon.root :: BasePart?
			if root then
				local at = Vector3.new(root.Position.X, boss.centre.Position.Y, root.Position.Z)
				local disc = makeDisc("AzgorSlag", SLAG_RADIUS, at, SLAG, 0.05)
				disc.Material = Enum.Material.Slate
				table.insert(st.slag, { at = at, untilAt = now + SLAG_SECONDS, disc = disc })
			end
		end
	end
	for i = #st.slag, 1, -1 do
		local patch = st.slag[i]
		if now >= patch.untilAt then
			patch.disc:Destroy()
			table.remove(st.slag, i)
		end
	end
end

-- The Chains -----------------------------------------------------------------------------------------------------------

local function clearRunes(st: any)
	local runes = st.runes
	if runes then
		for _, part in runes.parts do
			part:Destroy()
		end
		st.runes = nil
	end
end

local function paintRunes(runes: any)
	for i, part in runes.parts do
		local lit = runes.chains.lit[i]
		part.Color = Color3.fromHex(if lit then GOLD_LIT else GOLD)
		part.Transparency = if lit then 0 else 0.35
	end
end

local function lightRunes(boss: any, now: number)
	local st = state(boss)
	local ring = if st.lava
		then AzgorFight.runeRing(safeRadius(boss), BossTuning.chains.ringMax)
		else BossTuning.chains.ring
	local centre = boss.centre.Position
	local parts = {}
	for i, spot in AzgorFight.runeSpots(ring, boss.random:NextNumber() * math.pi * 2) do
		local part = makeDisc(`AzgorRune{i}`, RUNE_SIZE, centre + Vector3.new(spot.x, 0, spot.z), GOLD, 0.08)
		local light = Instance.new("PointLight")
		light.Color = Color3.fromHex(GOLD)
		light.Range = 12
		light.Brightness = 2
		light.Parent = part
		table.insert(parts, part)
	end
	st.runes = { parts = parts, chains = AzgorFight.newChains(now, BossTuning.chains.life) }
	paintRunes(st.runes)
	boss.services.announce("boss.azgor.chains.lit", nil)
end

local function unbind(boss: any)
	local st = state(boss)
	local bound = st.bound
	if not bound then
		return
	end
	st.bound = nil
	for _, sign in bound.signs do
		sign.restore()
	end
	for _, item in bound.items do
		item:Destroy()
	end
	boss.monster.damageTakenMul = nil
	boss.monster.model:SetAttribute("Chained", nil)
end

local function bind(boss: any, now: number)
	local st = state(boss)
	local spec = BossTuning.chains
	local monster = boss.monster
	local root = monster.root :: BasePart
	local target = Instance.new("Attachment")
	target.Name = "AzgorChains"
	target.Parent = root
	local items: { Instance } = { target }
	-- the runes stay as the chains' anchors while Azgor is bound
	for _, part in (if st.runes then st.runes.parts else {}) :: { Part } do
		part.Color = Color3.fromHex(GOLD_LIT)
		part.Transparency = 0
		local from = Instance.new("Attachment")
		from.Parent = part
		local beam = Instance.new("Beam")
		beam.Attachment0 = from
		beam.Attachment1 = target
		beam.Color = ColorSequence.new(Color3.fromHex(CHAIN))
		beam.LightEmission = 1
		beam.Width0 = 0.8
		beam.Width1 = 0.8
		beam.FaceCamera = true
		beam.Parent = part
		table.insert(items, part)
	end
	st.runes = nil
	local centre = boss.centre.Position
	local cold = { color = COLD_LAVA, material = Enum.Material.Basalt }
	local rune = { color = CHAIN, transparency = 0 }
	st.bound = {
		items = items,
		untilAt = now + spec.seconds,
		signs = {
			HallSign.show(HallSign.near("lava", centre, HALL), { lawa = cold, zar = { color = COALS } }),
			HallSign.show(HallSign.near("runes", centre, HALL), { runa = rune }),
		},
	}
	-- stunned like after a broken channel (the boss bar shows it), more damage taken, the next inferno ring skipped
	boss.staggerUntil = now + spec.seconds
	boss.phaseHeldUntil = now + spec.seconds -- bossy.pomysly A9: phase 3's shield never eats the window
	monster.state = "cast"
	monster.castEnd = now + spec.seconds
	monster.castArea = nil
	monster.model:SetAttribute("Staggered", true)
	monster.model:SetAttribute("Chained", true)
	monster.damageTakenMul = spec.damageTaken
	boss.nextGlobal = math.max(boss.nextGlobal, now + spec.seconds)
	for _, attack in boss.def.attacks do
		if attack.id == "inferno" then
			boss.nextAttack.inferno = math.max(boss.nextAttack.inferno or now, now) + attack.cooldown
		end
	end
	boss.services.announce("boss.azgor.chains.bound", nil)
end

local function stepChains(boss: any, now: number)
	local st = state(boss)
	local spec = BossTuning.chains
	if st.bound and now >= st.bound.untilAt then
		unbind(boss)
		st.nextRunes = now + spec.every
	end
	if #boss.shielded > 0 then
		clearRunes(st)
		st.nextRunes = math.max(st.nextRunes, now + spec.every * 0.5)
		return
	end
	if boss.phase < 2 or st.bound then
		return
	end
	local runes = st.runes
	if not runes then
		if now >= st.nextRunes then
			lightRunes(boss, now)
		end
		return
	end
	if now >= runes.chains.fadesAt then
		clearRunes(st)
		st.nextRunes = now + spec.every
		return
	end
	if AzgorFight.lapse(runes.chains, now, spec.window) then
		paintRunes(runes)
	end
	for _, player in boss.services.fighters() do
		local position = boss.services.position(player)
		if position then
			for i, part in runes.parts do
				if flat(position, part.Position) <= RUNE_SIZE then
					local result = AzgorFight.touch(runes.chains, i, now, spec.window)
					if result == "bound" then
						bind(boss, now)
						return
					elseif result == "lit" then
						paintRunes(runes)
					end
				end
			end
		end
	end
end

function Azgor.onPhase(boss: any, phase: number)
	if phase == 3 and not state(boss).lava then
		startLava(boss)
	end
end

function Azgor.onTick(boss: any, now: number): boolean?
	stepSlag(boss, now)
	stepLava(boss, now)
	stepChains(boss, now)
	return nil
end

-- Admin (/boss cast): the lava field, the Chains' runes (from phase 2) and Azgor bound by them.
Azgor.events = {
	lava = function(boss: any): boolean
		if state(boss).lava then
			return false
		end
		startLava(boss)
		return true
	end,
	runes = function(boss: any, now: number): boolean
		local st = state(boss)
		if boss.phase < 2 or st.runes or st.bound or #boss.shielded > 0 then
			return false
		end
		lightRunes(boss, now)
		return true
	end,
	chains = function(boss: any, now: number): boolean
		local st = state(boss)
		if st.bound or #boss.shielded > 0 then
			return false
		end
		if not st.runes then
			lightRunes(boss, now)
		end
		bind(boss, now)
		return true
	end,
}

function Azgor.stats(boss: any): { [string]: number }
	return { burns = state(boss).burns }
end

function Azgor.onDestroy(boss: any)
	local st = boss.az
	if not st then
		return
	end
	if st.lava then
		st.lava.lava:Destroy()
		st.lava.rim:Destroy()
		st.lava.safe:Destroy()
		st.lava = nil
	end
	for _, patch in st.slag do
		patch.disc:Destroy()
	end
	st.slag = {}
	clearRunes(st)
	unbind(boss)
end

return Azgor
