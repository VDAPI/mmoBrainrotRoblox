--!strict
-- Morvane, Queen of the Crypts. Data (Data/Bosses): phase 1 soul orbs at 3 random players and the curse field under the
-- nearest one (lochy-R01: a trap to dodge that leaves 8 s of cursed ground); phase 2 (70 %) two Crypt Wardens rise at
-- two knights' sarcophagi and she cannot be hurt while they stand; the requiem to break from phase 2; phase 3 (35 %)
-- the ring of death with a safe centre, faster orbs and the spiral, and a requiem broken there makes her falter
-- (6 s, +25 % damage; a fighter on her story quest may speak her name, DungeonService). The script adds the visual of
-- the shield (a ghostly glow while the wardens live) and the wardens' chains to their sarcophagi.

local Morvane = {}

local CHAIN = "#9FE0C9"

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

function Morvane.onDestroy(boss: any)
	for _, post in boss.chains or {} do
		post:Destroy()
	end
	boss.chains = nil
end

return Morvane
