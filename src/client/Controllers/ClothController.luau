--!strict
-- Owner 2026-12-07 ("animations are boring"): the capes, tabards, stoles and cords of the Blender class kits swing with
-- the character: out backwards when running, up when falling, sideways when strafing, a slow wave when standing.
-- The kit welds such a piece with a Weld tagged "VaelthornCloth" (Util/AvatarBuild.placeKit: attributes Hinge,
-- Side, Amp, and Hem / Inner / Span = the panel around its hinge); this moves its C0 around the hinge, locally on
-- every client, for the nearest characters only (Config.Cloth radius / budget). Looks only.
-- Owner 2026-12-08 ("stroje się bugują"): every piece of one panel (the cloth and its trims, gems, hems) moves as one,
-- with one wave, so the trims never drift off their cloth; and a panel is kept off the legs and the body
-- (Logic/ClothSway.bound): a front flap rides out on a thigh coming up, a cape stops at the calves.
-- 2026-12-09 (capes and tabards "like boards"): a panel cut at its folds (weld attributes Segment, Fold) bends: each
-- segment hangs from where the one above left its fold (Logic/ClothSway.chain), a cape curves out when running and a
-- tabard folds at the knee. The panels round the waist go first, and a panel hung from higher up on the same side (a
-- cape over a back tabard) then stays at least as far out as they are at its heights.
-- Postac R03 (2026-12-16): the rigid pieces of body B outfits on bones of their own (lanterns, scarf ends; Util/AvatarBuild
-- swingWeld) use the same welds, with a Most attribute (the widest swing either way).

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ClothSway = require(ReplicatedStorage.Shared.Logic.ClothSway)
local Config = require(ReplicatedStorage.Shared.Config)

local ClothController = {
	Name = "ClothController",
}

local TAG = ClothSway.TAG

-- One panel: the pieces of a kit that share a part, a hinge and a side; segment k (1 = the top) of a panel cut at its
-- folds hangs from pivots[k] (the hinge for the top).
type Group = {
	part0: BasePart,
	key: string,
	hinge: Vector3,
	side: string,
	amp: number,
	most: number?,
	phase: number,
	pitch: { number },
	roll: number,
	segs: { ClothSway.Seg }?,
	pivots: { Vector3 },
	members: { [Weld]: CFrame },
	segment: { [Weld]: number },
}

local groups: { [BasePart]: { [string]: Group } } = {}
local owner: { [Weld]: Group } = {}
local waiting: { [Weld]: boolean } = {} -- tagged before its Part0 arrived (streaming)

local function num(item: Instance, name: string): number?
	local v = item:GetAttribute(name)
	return if type(v) == "number" then v else nil
end

-- The segments of a group from its pieces' extents (placeKit): per segment the longest hem, the face nearest the body,
-- the widest span, measured from its pivot. Nil while a piece has no extent (a kit welded by an older server: it swings
-- as before, without limits) or a segment has no piece.
local function refresh(group: Group)
	local pivots: { Vector3 } = { group.hinge }
	local found: { [number]: ClothSway.Seg } = {}
	local count, ok = 1, true
	for weld in group.members do
		local k = group.segment[weld]
		count = math.max(count, k)
		local fold = weld:GetAttribute("Fold")
		if k > 1 and typeof(fold) == "Vector3" then
			pivots[k] = fold
		end
		local h, i = num(weld, "Hem"), num(weld, "Inner")
		local span = weld:GetAttribute("Span")
		if h == nil or i == nil or typeof(span) ~= "Vector2" then
			ok = false
			continue
		end
		local seg = found[k]
		if not seg then
			found[k] = { y = 0, z = 0, hem = h, inner = i, x0 = span.X, x1 = span.Y }
		else
			seg.hem = math.max(seg.hem, h)
			seg.inner = if group.side == "front" then math.max(seg.inner, i) else math.min(seg.inner, i)
			seg.x0, seg.x1 = math.min(seg.x0, span.X), math.max(seg.x1, span.Y)
		end
	end
	local segs: { ClothSway.Seg } = {}
	for k = 1, count do
		pivots[k] = pivots[k] or pivots[k - 1] or group.hinge
		local seg = found[k]
		if seg == nil or seg.hem <= 0 then
			ok = false
		else
			seg.y, seg.z = pivots[k].Y, pivots[k].Z
			segs[k] = seg
		end
		group.pitch[k] = group.pitch[k] or 0
	end
	for k = count + 1, #group.pitch do
		group.pitch[k] = nil
	end
	group.pivots = pivots
	group.segs = if ok then segs else nil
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
			most = num(item, "Most"),
			phase = math.random() * math.pi * 2,
			pitch = {},
			roll = 0,
			segs = nil,
			pivots = { h },
			members = {},
			segment = {},
		}
		byKey[key] = group
	end
	local g = group :: Group
	g.members[item] = item.C0
	item:SetAttribute(ClothSway.REST, item.C0) -- 2026-12-09: a copy of the character puts it back (Anim/PreviewRig)
	g.segment[item] = (num(item, "Segment") or 0) + 1
	refresh(g)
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
	group.segment[weld] = nil
	if next(group.members) == nil then
		local byKey = groups[group.part0]
		if byKey then
			byKey[group.key] = nil
			if next(byKey) == nil then
				groups[group.part0] = nil
			end
		end
	else
		refresh(group)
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
-- (w, r) and its bottom (wb, rb); 2026-12-12: as deep behind it as they reach there (k, kb).
type WorldLimb = {
	a: Vector3,
	b: Vector3,
	w: number,
	r: number,
	wb: number?,
	rb: number?,
	k: number?,
	kb: number?,
}

local function partOf(model: Instance, name: string): BasePart?
	local p = model:FindFirstChild(name)
	return if p and p:IsA("BasePart") then p else nil
end

-- (across, in front, behind) of a reach attribute (Util/AvatarBuild); a Vector2 of an older server reaches as far
-- behind as in front
local function reachOf(p: BasePart, name: string): Vector3
	local v = p:GetAttribute(name)
	if typeof(v) == "Vector3" then
		return v
	elseif typeof(v) == "Vector2" then
		return Vector3.new(v.X, v.Y, v.Y)
	end
	return Vector3.zero
end

local function limbsOf(model: Instance): { WorldLimb }
	local out: { WorldLimb } = {}
	local function axis(p: BasePart?)
		if p then
			local half = p.Size.Y / 2
			local top, bottom = reachOf(p, ClothSway.REACH_TOP), reachOf(p, ClothSway.REACH_BOTTOM)
			local past = p:GetAttribute(ClothSway.REACH_PAST)
			local w, r = p.Size.X / 2, p.Size.Z / 2
			table.insert(out, {
				a = p.CFrame:PointToWorldSpace(Vector3.new(0, half, 0)),
				b = p.CFrame:PointToWorldSpace(Vector3.new(0, -half - (if type(past) == "number" then past else 0), 0)),
				w = math.max(w, top.X),
				r = math.max(r, top.Y),
				wb = math.max(w, bottom.X),
				rb = math.max(r, bottom.Y),
				k = math.max(r, top.Z),
				kb = math.max(r, bottom.Z),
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
			k = limb.k,
			kb = limb.kb,
		})
	end
	return out
end

-- A panel round the waist on one side of a figure, for the panels hung from higher up (ClothSway.chain floors): the
-- heights of one of its segments in the root's frame and its pitch against the root.
type Under = { side: string, top: number, bottom: number, pitch: number }

type Motion = { forward: number, right: number, up: number, limbs: { WorldLimb }, under: { Under }, dt: number }

local WAIST = "LowerTorso"
-- 2026-12-25 (lagi): the parts with panels of the figures round the camera and their roots, listed anew every NEAR_EVERY
-- seconds; the rest (every NPC of the map wears cloth) costs nothing between two rebuilds.
local NEAR_EVERY = 0.25
local NEAR_PAD = 30 -- studs the camera and a figure may close in between two rebuilds
type Near = { part: BasePart, root: BasePart }

local function rebuildNear(eye: Vector3, waist: { Near }, upper: { Near })
	table.clear(waist)
	table.clear(upper)
	local reach = Config.Cloth.radius + NEAR_PAD
	for part0 in groups do
		if not part0.Parent or (part0.Position - eye).Magnitude > reach then
			continue
		end
		local root = rootOf(part0)
		if root then
			table.insert(if part0.Name == WAIST then waist else upper, { part = part0, root = root })
		end
	end
end

local waits: { [BasePart]: number } = setmetatable({}, { __mode = "k" }) :: any -- s since a far figure's last swing

-- The part's own pitch against the root (around the root's X axis, as a panel's).
local function tiltOf(root: BasePart, part: BasePart): number
	local up = root.CFrame:VectorToObjectSpace(part.CFrame.UpVector)
	return math.atan2(up.Z, up.Y)
end

-- Moves every piece of `group` for this frame: the spring towards the target, kept off the limbs (in the part's frame)
-- and over the waist's panels, each segment turned about its pivot from where the one above left it.
local function swing(group: Group, m: Motion, root: BasePart, limbs: { ClothSway.Limb }, clock: number, dt: number)
	local part0 = group.part0
	local n = #group.pitch
	local springs: { number } = table.create(n, 0)
	local roll = 0
	local tilt = tiltOf(root, part0)
	-- 2026-12-12: every segment hangs plumb as the part leans (its pitches are against the part)
	local hang = ClothSway.hang(tilt)
	for k = 1, n do
		local pitch, r = ClothSway.target(group.side, group.amp, m.forward, m.right, m.up, clock, group.phase, k - 1)
		springs[k] = ClothSway.step(group.pitch[k], pitch + hang, dt)
		if k == 1 then
			roll = r
		end
	end
	group.roll = ClothSway.step(group.roll, roll, dt)
	local angles = springs
	local segs = group.segs
	local waist = part0.Name == WAIST
	if segs then
		local floors: { [number]: number } = {}
		if not waist then
			for k, seg in segs do
				local top = root.CFrame:PointToObjectSpace(part0.CFrame:PointToWorldSpace(group.pivots[k])).Y
				local bottom = top - seg.hem
				for _, under in m.under do
					if under.side == group.side and under.top > bottom and under.bottom < top then
						local floor = under.pitch - tilt
						local was = floors[k]
						floors[k] = if was then ClothSway.keep(group.side, was, floor) else floor
					end
				end
			end
		end
		angles = ClothSway.chain(group.side, segs, limbs, springs, floors)
		if waist then
			for k, seg in segs do
				local top = root.CFrame:PointToObjectSpace(part0.CFrame:PointToWorldSpace(group.pivots[k])).Y
				table.insert(
					m.under,
					{ side = group.side, top = top, bottom = top - seg.hem, pitch = angles[k] + tilt }
				)
			end
		end
	end
	-- postac R03: a rigid piece on a bone of its own (a lantern, a scarf's end) swings at most `Most` either way
	local most = group.most
	if most then
		for k = 1, n do
			angles[k] = math.clamp(angles[k], -most, most)
		end
	end
	local turns: { CFrame } = table.create(n)
	local h = group.hinge
	turns[1] = CFrame.new(h) * CFrame.Angles(angles[1], 0, group.roll) * CFrame.new(-h)
	for k = 2, n do
		local f = group.pivots[k]
		turns[k] = turns[k - 1] * CFrame.new(f) * CFrame.Angles(angles[k] - angles[k - 1], 0, 0) * CFrame.new(-f)
	end
	for k = 1, n do
		group.pitch[k] = angles[k]
	end
	for weld, base in group.members do
		weld.C0 = turns[group.segment[weld]] * base
	end
end

function ClothController.Start()
	for _, item in CollectionService:GetTagged(TAG) do
		add(item)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)
	local clock = 0
	local nearClock = math.huge
	local waist: { Near }, upper: { Near } = {}, {}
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
		local eye, look = camera.CFrame.Position, camera.CFrame.LookVector
		nearClock += dt
		if nearClock >= NEAR_EVERY then
			nearClock = 0
			rebuildNear(eye, waist, upper)
		end
		local roots: { [BasePart]: Motion } = {}
		local skipped: { [BasePart]: boolean } = {}
		local count = 0
		-- the panels round the waist first (their pitches are the floors of the ones hung from higher up)
		for _, list in { waist, upper } do
			for _, entry in list do
				local part0, root = entry.part, entry.root
				local byKey = groups[part0]
				-- gone since the last rebuild, or a figure on its way out
				if not byKey or skipped[root] or not root.Parent then
					continue
				end
				local m = roots[root]
				if m == nil then
					local to = root.Position - eye
					local far = to.Magnitude
					-- 2026-12-24: a figure behind the camera keeps its last pose (it swings on when it comes into view)
					local hidden = far > Config.Cloth.hiddenFrom and to:Dot(look) < 0
					if hidden or far > Config.Cloth.radius or count >= Config.Cloth.budget then
						skipped[root] = true
						continue
					end
					count += 1
					-- 2026-12-24 (lagi): farther figures swing on a slower beat, over the seconds they waited
					local spent = (waits[root] or 0) + dt
					local rate = if far > Config.Cloth.farFrom
						then Config.Cloth.farRate
						elseif far > Config.Cloth.midFrom then Config.Cloth.midRate
						elseif root.AssemblyLinearVelocity.Magnitude < 0.5 then Config.Cloth.calmRate
						else nil
					if rate and spent + dt / 2 < 1 / rate then
						waits[root] = spent
						skipped[root] = true
						continue
					end
					waits[root] = nil
					local v = root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
					m = {
						forward = -v.Z,
						right = v.X,
						up = v.Y,
						limbs = limbsOf(root.Parent :: Instance),
						under = {},
						dt = math.min(spent, 0.25),
					}
					roots[root] = m
				end
				local motion = m :: Motion
				local limbs = inFrame(part0, motion.limbs)
				for _, group in byKey do
					swing(group, motion, root, limbs, clock, motion.dt)
				end
			end
		end
	end)
end

return ClothController
