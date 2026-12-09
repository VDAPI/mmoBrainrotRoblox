--!strict
-- Owner 2026-12-07 ("animations are boring"): the capes, tabards, stoles and cords of the Blender class kits swing with
-- the character: out backwards when running, up when falling, sideways when strafing, a slow wave when standing.
-- The kit welds such a piece with a Weld tagged "VaelthornCloth" (Util/AvatarBuild.placeKit: attributes Hinge,
-- Side, Amp, and Hem / Inner / Span = the panel around its hinge); this moves its C0 around the hinge, locally on
-- every client, for the nearest characters only (Config.Cloth radius / budget). Looks only.
-- Owner 2026-12-08 ("stroje się bugują"): every piece of one panel (the cloth and its trims, gems, hems) moves as one,
-- with one wave, so the trims never drift off their cloth; and a panel is kept off the legs and the body
-- (Logic/ClothSway.bound): a front flap rides out on a thigh coming up, a cape stops at the calves.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ClothSway = require(ReplicatedStorage.Shared.Logic.ClothSway)
local Config = require(ReplicatedStorage.Shared.Config)

local ClothController = {
	Name = "ClothController",
}

local TAG = "VaelthornCloth"

-- One panel: the pieces of a kit that share a part, a hinge and a side.
type Group = {
	part0: BasePart,
	key: string,
	hinge: Vector3,
	side: string,
	amp: number,
	phase: number,
	pitch: number,
	roll: number,
	panel: ClothSway.Panel?,
	members: { [Weld]: CFrame },
}

local groups: { [BasePart]: { [string]: Group } } = {}
local owner: { [Weld]: Group } = {}
local waiting: { [Weld]: boolean } = {} -- tagged before its Part0 arrived (streaming)

local function num(item: Instance, name: string): number?
	local v = item:GetAttribute(name)
	return if type(v) == "number" then v else nil
end

-- The panel of a group from its pieces' extents (placeKit): the longest hem, the face nearest the body, the widest
-- span. Nil while a piece has no extent (a kit welded by an older server: it swings as before).
local function panelOf(group: Group): ClothSway.Panel?
	local hem, inner, x0, x1 = 0, nil :: number?, math.huge, -math.huge
	for weld in group.members do
		local h, i = num(weld, "Hem"), num(weld, "Inner")
		local span = weld:GetAttribute("Span")
		if h == nil or i == nil or typeof(span) ~= "Vector2" then
			return nil
		end
		hem = math.max(hem, h)
		if inner == nil then
			inner = i
		elseif group.side == "front" then
			inner = math.max(inner :: number, i)
		else
			inner = math.min(inner :: number, i)
		end
		x0, x1 = math.min(x0, span.X), math.max(x1, span.Y)
	end
	if inner == nil or hem <= 0 then
		return nil
	end
	return { y = group.hinge.Y, z = group.hinge.Z, hem = hem, inner = inner :: number, x0 = x0, x1 = x1 }
end

local function add(item: Instance)
	if not item:IsA("Weld") or owner[item] then
		return
	end
	local part0 = item.Part0
	if not part0 then
		waiting[item] = true
		return
	end
	waiting[item] = nil
	local hinge = item:GetAttribute("Hinge")
	local h = if typeof(hinge) == "Vector3" then hinge else Vector3.zero
	local side = (item:GetAttribute("Side") :: string?) or "back"
	local key = string.format("%s|%.2f|%.2f|%.2f", side, h.X, h.Y, h.Z)
	local byKey = groups[part0]
	if not byKey then
		byKey = {}
		groups[part0] = byKey
	end
	local group = byKey[key]
	if not group then
		group = {
			part0 = part0,
			key = key,
			hinge = h,
			side = side,
			amp = num(item, "Amp") or 1,
			phase = math.random() * math.pi * 2,
			pitch = 0,
			roll = 0,
			panel = nil,
			members = {},
		}
		byKey[key] = group
	end
	local g = group :: Group
	g.members[item] = item.C0
	g.panel = panelOf(g)
	owner[item] = g
end

local function remove(item: Instance)
	local weld = item :: Weld
	waiting[weld] = nil
	local group = owner[weld]
	if not group then
		return
	end
	owner[weld] = nil
	group.members[weld] = nil
	if next(group.members) == nil then
		local byKey = groups[group.part0]
		if byKey then
			byKey[group.key] = nil
			if next(byKey) == nil then
				groups[group.part0] = nil
			end
		end
	else
		group.panel = panelOf(group)
	end
end

local function rootOf(part: BasePart): BasePart?
	local model = part:FindFirstAncestorOfClass("Model")
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- The legs and the trunk of a figure in world space: thighs, shins, heels and toes, and the trunk from the neck to the
-- hips (Logic/ClothSway.Limb, before they are put in a panel's frame). Studio round 8 (2026-12-09): a leg is as wide
-- as the kit pieces round it reach (a robe's tube: the leg's attributes ClothSway.REACH_TOP / REACH_BOTTOM), at its top
-- (w, r) and its bottom (wb, rb).
type WorldLimb = { a: Vector3, b: Vector3, w: number, r: number, wb: number?, rb: number? }

local function partOf(model: Instance, name: string): BasePart?
	local p = model:FindFirstChild(name)
	return if p and p:IsA("BasePart") then p else nil
end

local function reachOf(p: BasePart, name: string): Vector2
	local v = p:GetAttribute(name)
	return if typeof(v) == "Vector2" then v else Vector2.zero
end

local function limbsOf(model: Instance): { WorldLimb }
	local out: { WorldLimb } = {}
	local function axis(p: BasePart?)
		if p then
			local half = p.Size.Y / 2
			local top, bottom = reachOf(p, ClothSway.REACH_TOP), reachOf(p, ClothSway.REACH_BOTTOM)
			local w, r = p.Size.X / 2, p.Size.Z / 2
			table.insert(out, {
				a = p.CFrame:PointToWorldSpace(Vector3.new(0, half, 0)),
				b = p.CFrame:PointToWorldSpace(Vector3.new(0, -half, 0)),
				w = math.max(w, top.X),
				r = math.max(r, top.Y),
				wb = math.max(w, bottom.X),
				rb = math.max(r, bottom.Y),
			})
		end
	end
	for _, side in { "Left", "Right" } do
		axis(partOf(model, side .. "UpperLeg"))
		axis(partOf(model, side .. "LowerLeg"))
		local foot = partOf(model, side .. "Foot")
		if foot then
			for _, z in { -foot.Size.Z / 2, foot.Size.Z / 2 } do
				local p = foot.CFrame:PointToWorldSpace(Vector3.new(0, 0, z))
				table.insert(out, { a = p, b = p, w = foot.Size.X / 2, r = foot.Size.Y / 2 })
			end
		end
	end
	local upper, lower = partOf(model, "UpperTorso"), partOf(model, "LowerTorso")
	if upper and lower then
		table.insert(out, {
			a = upper.CFrame:PointToWorldSpace(Vector3.new(0, upper.Size.Y / 2, 0)),
			b = lower.CFrame:PointToWorldSpace(Vector3.new(0, -lower.Size.Y / 2, 0)),
			w = upper.Size.X / 2,
			r = upper.Size.Z / 2,
		})
	end
	return out
end

local function inFrame(part: BasePart, limbs: { WorldLimb }): { ClothSway.Limb }
	local out: { ClothSway.Limb } = {}
	local frame = part.CFrame
	for _, limb in limbs do
		local a, b = frame:PointToObjectSpace(limb.a), frame:PointToObjectSpace(limb.b)
		table.insert(out, {
			ax = a.X,
			ay = a.Y,
			az = a.Z,
			bx = b.X,
			by = b.Y,
			bz = b.Z,
			w = limb.w,
			r = limb.r,
			wb = limb.wb,
			rb = limb.rb,
		})
	end
	return out
end

type Motion = { forward: number, right: number, up: number, limbs: { WorldLimb } }

function ClothController.Start()
	for _, item in CollectionService:GetTagged(TAG) do
		add(item)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)
	local clock = 0
	RunService.RenderStepped:Connect(function(dt)
		clock += dt
		for weld in waiting do
			if weld.Parent == nil then
				waiting[weld] = nil
			elseif weld.Part0 then
				add(weld)
			end
		end
		local camera = Workspace.CurrentCamera
		if not camera or next(groups) == nil then
			return
		end
		local eye = camera.CFrame.Position
		local roots: { [BasePart]: Motion } = {}
		local skipped: { [BasePart]: boolean } = {}
		local count = 0
		for part0, byKey in groups do
			if not part0.Parent then
				continue
			end
			local root = rootOf(part0)
			if not root or skipped[root] then
				continue
			end
			local m = roots[root]
			if m == nil then
				if (root.Position - eye).Magnitude > Config.Cloth.radius or count >= Config.Cloth.budget then
					skipped[root] = true
					continue
				end
				count += 1
				local v = root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
				m = { forward = -v.Z, right = v.X, up = v.Y, limbs = limbsOf(root.Parent :: Instance) }
				roots[root] = m
			end
			local local0: { ClothSway.Limb }? = nil
			for _, group in byKey do
				local pitch, roll =
					ClothSway.target(group.side, group.amp, m.forward, m.right, m.up, clock, group.phase)
				group.pitch = ClothSway.step(group.pitch, pitch, dt)
				group.roll = ClothSway.step(group.roll, roll, dt)
				local panel = group.panel
				if panel then
					local limbs = local0 or inFrame(part0, m.limbs)
					local0 = limbs
					group.pitch = ClothSway.keep(group.side, group.pitch, ClothSway.bound(group.side, panel, limbs))
				end
				local turn = CFrame.new(group.hinge)
					* CFrame.Angles(group.pitch, 0, group.roll)
					* CFrame.new(-group.hinge)
				for weld, base in group.members do
					weld.C0 = turn * base
				end
			end
		end
	end)
end

return ClothController
