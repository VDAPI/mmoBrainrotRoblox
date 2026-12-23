--!strict
-- Morvane, Queen of the Crypts. Data (Data/Bosses): phase 1 soul orbs at 3 random players and the curse field under the
-- nearest one (lochy-R01: a trap to dodge that leaves 8 s of cursed ground); phase 2 (70 %) two Crypt Wardens rise at
-- two knights' sarcophagi and she cannot be hurt while they stand; the requiem to break from phase 2; phase 3 (35 %)
-- the ring of death with a safe centre, faster orbs and the spiral, and a requiem broken there makes her falter
-- (6 s, +25 % damage; a fighter on her story quest may speak her name, DungeonService). The script adds the visual of
-- the shield (a ghostly glow while the wardens live) and the wardens' chains to their sarcophagi.
-- bossy.pomysly B5: from phase 2 the soul reap comes out of a sarcophagus of the two wardens: its lid glows, then a
-- long cone runs from it at the target (Data/BossTuning.sarcophagi). In the Blender hall (bossy-R06) the stone warden on
-- the lid and the light under it glow; without its models a column of light stands there.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArenaSign = require(script.Parent.Parent.ArenaSign)
local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)
local HallSign = require(script.Parent.Parent.HallSign)

local Morvane = {}

local CHAIN = "#9FE0C9"
local GRAVE_NEAR = 16 -- the sarcophagus stands within this of its anchor

local function setGlow(boss: any, on: boolean)
	local root = boss.monster.root :: BasePart
	local existing = root:FindFirstChild("MorvaneShield")
	if on and not existing then
		local shield = Instance.new("SelectionSphere")
		shield.Name = "MorvaneShield"
		shield.Adornee = root
		shield.Color3 = Color3.fromHex("#9FE0C9")
		shield.SurfaceTransparency = 0.7
		shield.Transparency = 0.4
		shield.Parent = root
	elseif not on and existing then
		existing:Destroy()
	end
end

function Morvane.onPhase(boss: any, phase: number)
	if phase == 2 then
		setGlow(boss, true)
		task.spawn(function()
			while boss.monster:IsAlive() and boss.monster.invulnerable do
				task.wait(0.5)
			end
			setGlow(boss, false)
		end)
	end
end

-- lochy-R01 (P4): a ghostly chain from each warden's sarcophagus (Summon.anchors) to the warden; it goes with him.
function Morvane.onSummon(boss: any, summon: any, helpers: { any })
	local anchors = summon.anchors
	if not anchors then
		return
	end
	boss.chains = boss.chains or {}
	local centre = (boss.centre :: CFrame).Position
	for i, helper in helpers do
		local anchor = anchors[(i - 1) % #anchors + 1]
		local root = helper.root :: BasePart?
		if not root then
			continue
		end
		local post = Instance.new("Part")
		post.Name = "MorvaneChainPost"
		post.Anchored = true
		post.CanCollide = false
		post.CanQuery = false
		post.CanTouch = false
		post.Transparency = 1
		post.Size = Vector3.new(0.4, 0.4, 0.4)
		post.Position = centre + Vector3.new(anchor[1], 2.5, anchor[2])
		post.Parent = workspace
		local from = Instance.new("Attachment")
		from.Parent = post
		local to = Instance.new("Attachment")
		to.Name = "MorvaneChain"
		to.Parent = root
		local beam = Instance.new("Beam")
		beam.Attachment0 = from
		beam.Attachment1 = to
		beam.Color = ColorSequence.new(Color3.fromHex(CHAIN))
		beam.LightEmission = 0.6
		beam.Transparency = NumberSequence.new(0.25)
		beam.Width0 = 0.5
		beam.Width1 = 0.5
		beam.Segments = 12
		beam.CurveSize0 = -3
		beam.CurveSize1 = 3
		beam.FaceCamera = true
		beam.Parent = post
		table.insert(boss.chains, post)
		-- the chain falls with its warden
		task.spawn(function()
			while helper:IsAlive() and post.Parent do
				task.wait(0.5)
			end
			post:Destroy()
		end)
	end
end

-- The sarcophagus at `from` glows for `seconds`.
function Morvane.openGrave(boss: any, from: Vector3, seconds: number)
	if boss.grave then
		boss.grave()
	end
	local close: () -> ()
	local real = HallSign.near("grave", from, GRAVE_NEAR)
	if #real > 0 then
		local lid = { color = CHAIN, material = Enum.Material.Neon }
		close = HallSign.show(real, { krol = lid, blask = lid }, { color = CHAIN, range = 34, brightness = 4 }).restore
	else
		local column = ArenaSign.column("MorvaneGrave", 3, 18, from, CHAIN, 0.45)
		close = function()
			column:Destroy()
		end
	end
	boss.grave = close
	task.delay(seconds, function()
		close()
		if boss.grave == close then
			boss.grave = nil
		end
	end)
end

-- B5: the soul reap out of the sarcophagus nearest to a random fighter.
function Morvane.onCast(boss: any, attack: any, ability: any): boolean
	local rule = BossTuning.sarcophagi
	if attack.id ~= "soulReap" or boss.phase < rule.from then
		return false
	end
	local services = boss.services
	local fighters = services.fighters()
	local target = fighters[boss.random:NextInteger(1, math.max(1, #fighters))]
	local aim = target and services.position(target)
	if not aim then
		return true
	end
	local centre = (boss.centre :: CFrame).Position
	local from, best = centre, math.huge
	for _, anchor in boss.def.summons[1].anchors do
		local at = centre + Vector3.new(anchor[1], 0, anchor[2])
		local d = Vector3.new(at.X - aim.X, 0, at.Z - aim.Z).Magnitude
		if d < best then
			from, best = at, d
		end
	end
	if not boss.graveTold then
		boss.graveTold = true
		services.announce("boss.morvane.grave", nil)
	end
	Morvane.openGrave(boss, from, rule.glow + attack.windup)
	ability.radius = rule.radius
	ability.angle = rule.angle
	task.delay(rule.glow, function()
		if not boss.monster:IsAlive() then
			return
		end
		aim = services.position(target) or aim
		local area = CFrame.lookAt(from, Vector3.new(aim.X, from.Y, aim.Z))
		services.telegraph(boss.monster, ability, area, { mechanic = "avoid" })
		task.delay(attack.windup, function()
			if boss.monster:IsAlive() then
				services.resolve(boss.monster, ability, area, nil)
			end
		end)
	end)
	return true
end

function Morvane.onDestroy(boss: any)
	for _, post in boss.chains or {} do
		post:Destroy()
	end
	boss.chains = nil
	if boss.grave then
		boss.grave()
		boss.grave = nil
	end
end

return Morvane
