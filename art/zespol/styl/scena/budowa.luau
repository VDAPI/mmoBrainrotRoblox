-- Style-guide test scene (docs/zespol/styl): village houses, city gate with walls, lamps, pines, rocks, props.
-- Run in Studio Edit through the MCP after teren.luau. Every part carries attribute Role; kierunki.luau colours
-- them per style direction. Everything lives in workspace._StylTest (deleted after the review renders).
local O = Vector3.new(3000, 0, 0)
local old = workspace:FindFirstChild("_StylTest")
if old then old:Destroy() end
local root = Instance.new("Folder")
root.Name = "_StylTest"
local KIT = game.ReplicatedStorage.Assets.Kit
local rp = RaycastParams.new()
rp.FilterType = Enum.RaycastFilterType.Include
rp.FilterDescendantsInstances = { workspace.Terrain }
local function ground(x: number, z: number): (number, Enum.Material?, Vector3?)
	local r = workspace:Raycast(O + Vector3.new(x, 900, z), Vector3.new(0, -1000, 0), rp)
	if r then
		return r.Position.Y, r.Material, r.Normal
	end
	return 0, nil, nil
end
local function pathX(z: number): number
	return 10 * math.sin(z / 90)
end

local function P(parent: Instance, cls: string?, size: Vector3, cf: CFrame, role: string): BasePart
	local p = Instance.new(cls or "Part") :: BasePart
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p:SetAttribute("Role", role)
	p.Parent = parent
	return p
end
local function glow(p: BasePart, range: number, bright: number)
	local l = Instance.new("PointLight")
	l.Range = range
	l.Brightness = bright
	l.Color = Color3.fromRGB(255, 186, 110)
	l.Shadows = true
	l.Parent = p
end

-- timber frame on one storey of a box (half sizes hx, hz, from y0 height h), in house frame cf
local function frame(m: Model, cf: CFrame, hx: number, hz: number, y0: number, h: number, skipDoor: boolean)
	local ym = y0 + h / 2
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			P(m, nil, Vector3.new(1, h, 1), cf * CFrame.new(sx * (hx + 0.1), ym, sz * (hz + 0.1)), "timber")
		end
	end
	-- long faces (front -Z, back +Z)
	for _, sz in { -1, 1 } do
		local n = math.max(2, math.floor(hx * 2 / 5.5))
		local step = hx * 2 / n
		for i = 1, n - 1 do
			local x = -hx + i * step
			P(m, nil, Vector3.new(0.8, h, 0.4), cf * CFrame.new(x, ym, sz * (hz + 0.15)), "timber")
		end
		P(m, nil, Vector3.new(hx * 2, 0.6, 0.4), cf * CFrame.new(0, y0 + h * 0.42, sz * (hz + 0.15)), "timber")
		-- braces in the end bays
		for _, side in { -1, 1 } do
			local xa = side * hx
			local xb = side * (hx - step)
			local dx, dy = xb - xa, h * 0.42
			local L = math.sqrt(dx * dx + dy * dy)
			P(m, nil, Vector3.new(L, 0.6, 0.35), cf * CFrame.new((xa + xb) / 2, y0 + dy / 2, sz * (hz + 0.15)) * CFrame.Angles(0, 0, math.atan2(dy, dx)), "timber")
		end
	end
	-- short faces (sides)
	for _, sx in { -1, 1 } do
		P(m, nil, Vector3.new(0.4, h, 0.8), cf * CFrame.new(sx * (hx + 0.15), ym, 0), "timber")
		P(m, nil, Vector3.new(0.4, 0.6, hz * 2), cf * CFrame.new(sx * (hx + 0.15), y0 + h * 0.42, 0), "timber")
		for _, side in { -1, 1 } do
			local za, zb = side * hz, 0
			local dz, dy = zb - za, h * 0.42
			local L = math.sqrt(dz * dz + dy * dy)
			P(m, nil, Vector3.new(0.35, 0.6, L), cf * CFrame.new(sx * (hx + 0.15), y0 + dy / 2, (za + zb) / 2) * CFrame.Angles(-math.atan2(dy, dz), 0, 0), "timber")
		end
	end
end

local function window(m: Model, cf: CFrame, lit: boolean)
	-- cf at window centre on the wall surface, -Z out
	local g = P(m, nil, Vector3.new(2.4, 3, 0.2), cf * CFrame.new(0, 0, -0.05), "glass")
	if lit then
		glow(g, 10, 0.8)
	end
	P(m, nil, Vector3.new(3.2, 0.5, 0.5), cf * CFrame.new(0, 1.7, -0.2), "timber")
	P(m, nil, Vector3.new(3.4, 0.5, 0.7), cf * CFrame.new(0, -1.7, -0.3), "timber")
	P(m, nil, Vector3.new(0.4, 3, 0.4), cf * CFrame.new(-1.4, 0, -0.2), "timber")
	P(m, nil, Vector3.new(0.4, 3, 0.4), cf * CFrame.new(1.4, 0, -0.2), "timber")
	P(m, nil, Vector3.new(0.25, 3, 0.3), cf * CFrame.new(0, 0, -0.15), "timber")
	P(m, nil, Vector3.new(2.4, 0.25, 0.3), cf * CFrame.new(0, 0.2, -0.15), "timber")
	P(m, nil, Vector3.new(1.1, 3.1, 0.2), cf * CFrame.new(-2.2, 0, -0.2), "shutter")
	P(m, nil, Vector3.new(1.1, 3.1, 0.2), cf * CFrame.new(2.2, 0, -0.2), "shutter")
end

local function flowerBox(m: Model, cf: CFrame, rng: Random)
	P(m, nil, Vector3.new(3, 0.7, 0.9), cf * CFrame.new(0, -2.3, -0.6), "timber")
	for i = -1, 1 do
		local f = P(m, "Part", Vector3.new(0.8, 0.8, 0.8), cf * CFrame.new(i * 0.95, -1.7, -0.6), rng:NextNumber() < 0.5 and "flowerA" or "flowerB")
		f.Shape = Enum.PartType.Ball
	end
end

local function house(name: string, pos: Vector3, look: Vector3, W: number, D: number, roofRole: string, rng: Random, opts: { [string]: any }?)
	local o = opts or {}
	local m = Instance.new("Model")
	m.Name = name
	local cf = CFrame.lookAt(pos, pos + look)
	local hx, hz = W / 2, D / 2
	P(m, nil, Vector3.new(W + 1.2, 2.6, D + 1.2), cf * CFrame.new(0, 0.7, 0), "stone")
	P(m, nil, Vector3.new(W, 9, D), cf * CFrame.new(0, 2 + 4.5, 0), "plaster")
	frame(m, cf, hx, hz, 2, 9, true)
	P(m, nil, Vector3.new(W + 2.6, 1, D + 2.6), cf * CFrame.new(0, 11.5, 0), "timber")
	-- joist ends under the overhang
	for i = -hx + 1, hx - 1, 2 do
		P(m, nil, Vector3.new(0.6, 0.6, 0.8), cf * CFrame.new(i, 10.8, -hz - 0.6), "timber")
	end
	local two = o.storeys ~= 1
	local roofBase = 12
	local hx2, hz2 = hx, hz
	if two then
		hx2, hz2 = hx + 1, hz + 1
		P(m, nil, Vector3.new(W + 2, 8, D + 2), cf * CFrame.new(0, 16, 0), "plaster")
		frame(m, cf, hx2, hz2, 12, 8, false)
		P(m, nil, Vector3.new(W + 2.8, 0.8, D + 2.8), cf * CFrame.new(0, 20.4, 0), "timber")
		roofBase = 20.8
	end
	-- door (front = -Z)
	local doorX = o.doorX or 0
	P(m, nil, Vector3.new(3.6, 6.4, 0.3), cf * CFrame.new(doorX, 2 + 3.2, -hz - 0.1), "door")
	P(m, nil, Vector3.new(0.9, 7, 0.9), cf * CFrame.new(doorX - 2.2, 2 + 3.5, -hz - 0.3), "stoneTrim")
	P(m, nil, Vector3.new(0.9, 7, 0.9), cf * CFrame.new(doorX + 2.2, 2 + 3.5, -hz - 0.3), "stoneTrim")
	P(m, nil, Vector3.new(5.4, 1, 1), cf * CFrame.new(doorX, 9.4, -hz - 0.3), "stoneTrim")
	P(m, nil, Vector3.new(6, 0.8, 2.6), cf * CFrame.new(doorX, 0.4 + 1.6, -hz - 1.6), "stone")
	-- door canopy
	P(m, nil, Vector3.new(7, 0.5, 3.4), cf * CFrame.new(doorX, 10.3, -hz - 1.6) * CFrame.Angles(math.rad(-18), 0, 0), roofRole)
	-- lantern by the door
	local lan = P(m, nil, Vector3.new(0.9, 1.3, 0.9), cf * CFrame.new(doorX + 3.4, 8, -hz - 0.8), "glass")
	glow(lan, 14, 1.2)
	P(m, nil, Vector3.new(1.3, 0.3, 1.3), cf * CFrame.new(doorX + 3.4, 8.8, -hz - 0.8), "metal")
	P(m, nil, Vector3.new(0.3, 0.3, 1.2), cf * CFrame.new(doorX + 3.4, 9.1, -hz - 0.3), "metal")
	-- windows: ground floor front (skip the door bay), upper floor all around
	for _, x in { -hx + 3.2, hx - 3.2 } do
		if math.abs(x - doorX) > 4.5 then
			local wcf = cf * CFrame.new(x, 6.6, -hz)
			window(m, wcf, rng:NextNumber() < 0.6)
			flowerBox(m, wcf, rng)
		end
	end
	if two then
		local n = math.max(2, math.floor(W / 6))
		for i = 1, n do
			local x = -hx2 + i * (W + 2) / (n + 1)
			window(m, cf * CFrame.new(x, 16.2, -hz2), rng:NextNumber() < 0.5)
			window(m, cf * CFrame.new(-x, 16.2, hz2) * CFrame.Angles(0, math.pi, 0), false)
		end
		for _, sx in { -1, 1 } do
			window(m, cf * CFrame.new(sx * hx2, 16.2, hz2 * 0.45) * CFrame.Angles(0, -sx * math.pi / 2, 0), false)
		end
	end
	for _, sx in { -1, 1 } do
		window(m, cf * CFrame.new(sx * hx, 6.6, -hz * 0.45) * CFrame.Angles(0, -sx * math.pi / 2, 0), rng:NextNumber() < 0.4)
	end
	-- roof (ridge along X)
	local Dh0 = hz2
	local over = 1.8
	local Dh = Dh0 + over
	local Hr = (o.pitch or 1.05) * Dh0
	local a = math.atan(Hr / Dh0)
	local Hro = Dh * math.tan(a)
	local L = math.sqrt(Dh * Dh + Hro * Hro)
	local Wr = hx2 * 2 + 2.4
	local yTop = roofBase + Hr
	for _, sz in { -1, 1 } do
		local scf = cf * CFrame.new(0, yTop, 0) * CFrame.Angles(sz * a, 0, 0) * CFrame.new(0, 0.5, sz * L / 2)
		-- this rotates so the slab hangs down from the ridge toward its side
		P(m, nil, Vector3.new(Wr, 1, L), scf, roofRole)
		-- shingle rows
		for r = 1, 5 do
			local t = r / 6
			P(m, nil, Vector3.new(Wr + 0.1, 0.35, 0.6), scf * CFrame.new(0, 0.55, sz * (-L / 2 + t * L)), "roofTrim")
		end
		-- eave board
		P(m, nil, Vector3.new(Wr + 0.2, 0.8, 0.5), scf * CFrame.new(0, 0, sz * (L / 2 - 0.1)), "roofTrim")
		-- verge boards
		for _, sx in { -1, 1 } do
			P(m, nil, Vector3.new(0.5, 1.3, L + 0.2), scf * CFrame.new(sx * (Wr / 2 + 0.1), 0.1, 0), "timber")
		end
		-- gable triangle (wedge high toward the ridge)
		for _, sx in { -1, 1 } do
			local wcf = cf * CFrame.new(sx * (hx2 - 0.2), roofBase + Hr / 2, sz * Dh0 / 2)
			if sz > 0 then
				wcf = wcf * CFrame.Angles(0, math.pi, 0)
			end
			P(m, "WedgePart", Vector3.new(0.6, Hr, Dh0), wcf * CFrame.new(0, 0, 0), "plaster")
		end
	end
	-- the slab rotation sign: make sure slabs slope down outward
	P(m, nil, Vector3.new(Wr + 0.6, 1.1, 1.4), cf * CFrame.new(0, yTop + 0.9, 0) * CFrame.Angles(math.rad(45), 0, 0), "roofTrim")
	-- gable king post + gable window
	for _, sx in { -1, 1 } do
		P(m, nil, Vector3.new(0.5, Hr - 1, 0.8), cf * CFrame.new(sx * (hx2 + 0.15), roofBase + (Hr - 1) / 2, 0), "timber")
		window(m, cf * CFrame.new(sx * (hx2 - 0.1), roofBase + Hr * 0.3, -2.6) * CFrame.Angles(0, -sx * math.pi / 2, 0), false)
	end
	-- chimney
	local ch = P(m, nil, Vector3.new(2.6, Hr + 5, 2.6), cf * CFrame.new(hx2 - 3.5, roofBase + (Hr + 5) / 2, 2.5), "stone")
	P(m, nil, Vector3.new(3.2, 0.7, 3.2), ch.CFrame * CFrame.new(0, ch.Size.Y / 2 + 0.3, 0), "stoneDark")
	m.Parent = root
	return m
end

local function lamp(x: number, z: number)
	local y = ground(x, z)
	local m = Instance.new("Model")
	m.Name = "Lamp"
	local b = CFrame.new(O + Vector3.new(x, y, z))
	P(m, nil, Vector3.new(1.6, 1.2, 1.6), b * CFrame.new(0, 0.4, 0), "stoneDark")
	P(m, nil, Vector3.new(0.6, 7, 0.6), b * CFrame.new(0, 4, 0), "metal")
	P(m, nil, Vector3.new(1.8, 0.35, 1.8), b * CFrame.new(0, 7.6, 0), "metal")
	local g = P(m, nil, Vector3.new(1.3, 1.7, 1.3), b * CFrame.new(0, 8.6, 0), "glass")
	glow(g, 20, 1.6)
	for _, s in { { -1, -1 }, { -1, 1 }, { 1, -1 }, { 1, 1 } } do
		P(m, nil, Vector3.new(0.25, 1.8, 0.25), b * CFrame.new(s[1] * 0.7, 8.6, s[2] * 0.7), "metal")
	end
	P(m, nil, Vector3.new(2, 0.4, 2), b * CFrame.new(0, 9.6, 0), "metal")
	P(m, nil, Vector3.new(1, 0.6, 1), b * CFrame.new(0, 10.1, 0) * CFrame.Angles(0, math.rad(45), 0), "metal")
	m.Parent = root
end

local function gate(z: number)
	local x0 = pathX(z)
	local y = ground(x0, z)
	local m = Instance.new("Model")
	m.Name = "Gate"
	local cf = CFrame.new(O + Vector3.new(x0, y - 0.5, z))
	for _, sx in { -1, 1 } do
		local t = cf * CFrame.new(sx * 15.5, 0, 0)
		P(m, nil, Vector3.new(12, 4, 12), t * CFrame.new(0, 1.5, 0), "stoneDark")
		P(m, nil, Vector3.new(11, 31, 11), t * CFrame.new(0, 3.5 + 15.5, 0), "stone")
		P(m, nil, Vector3.new(11.8, 1.4, 11.8), t * CFrame.new(0, 34.6, 0), "stoneTrim")
		P(m, nil, Vector3.new(12.4, 5, 12.4), t * CFrame.new(0, 37.8, 0), "stone")
		P(m, nil, Vector3.new(13, 1, 13), t * CFrame.new(0, 40.6, 0), "stoneTrim")
		for _, side in { 0, 1, 2, 3 } do
			local r = t * CFrame.Angles(0, side * math.pi / 2, 0)
			for i = -1, 1 do
				P(m, nil, Vector3.new(2.6, 2.6, 1.4), r * CFrame.new(i * 4.6, 42.4, -5.8), "stone")
			end
		end
		-- slits + banner on the front and back
		for _, sz in { -1, 1 } do
			for _, yy in { 9, 26 } do
				P(m, nil, Vector3.new(0.8, 3.4, 0.3), t * CFrame.new(0, yy, sz * 5.55), "dark")
			end
			P(m, nil, Vector3.new(5.6, 0.6, 0.8), t * CFrame.new(0, 31.4, sz * 5.9), "metal")
			P(m, nil, Vector3.new(5, 12, 0.3), t * CFrame.new(0, 25, sz * 5.75), "banner")
			P(m, nil, Vector3.new(2.2, 2.2, 0.3), t * CFrame.new(0, 26, sz * 5.95) * CFrame.Angles(0, 0, math.rad(45)), "gold")
			P(m, nil, Vector3.new(0.5, 7, 0.3), t * CFrame.new(0, 22.5, sz * 5.95), "gold")
		end
	end
	-- arch ring
	local spring, rin, rout = 15, 10, 12.4
	local n = 13
	for i = 0, n - 1 do
		local th = math.pi * (i + 0.5) / n
		local rm = (rin + rout) / 2
		local seg = 2 * rm * math.sin(math.pi / n / 2) * 2 + 0.2
		local isKey = i == math.floor(n / 2)
		P(m, nil, Vector3.new(rout - rin + (isKey and 0.8 or 0), seg, isKey and 7.4 or 7), cf * CFrame.new(math.cos(th) * rm, spring + math.sin(th) * rm, 0) * CFrame.Angles(0, 0, th), "stoneTrim")
	end
	P(m, nil, Vector3.new(1.8, 1.8, 0.3), cf * CFrame.new(0, spring + rout - 0.4, -3.85) * CFrame.Angles(0, 0, math.rad(45)), "gold")
	P(m, nil, Vector3.new(1.8, 1.8, 0.3), cf * CFrame.new(0, spring + rout - 0.4, 3.85) * CFrame.Angles(0, 0, math.rad(45)), "gold")
	-- spandrels
	for yy = spring + 0.75, spring + rout, 1.5 do
		local dy = yy - spring
		local xa = math.sqrt(math.max(0, rout * rout - dy * dy)) - 0.3
		if xa < 10 then
			for _, sx in { -1, 1 } do
				P(m, nil, Vector3.new(10 - xa, 1.5, 6), cf * CFrame.new(sx * (xa + 10) / 2, yy, 0), "stone")
			end
		end
	end
	local topY = spring + rout
	P(m, nil, Vector3.new(20, 4, 6), cf * CFrame.new(0, topY + 2, 0), "stone")
	P(m, nil, Vector3.new(21, 1, 7), cf * CFrame.new(0, topY + 4.5, 0), "stoneTrim")
	for i = -2, 2 do
		for _, sz in { -1, 1 } do
			P(m, nil, Vector3.new(2, 2.2, 1.2), cf * CFrame.new(i * 4, topY + 6.1, sz * 2.9), "stone")
		end
	end
	-- side walls running off into the hill (west) and the lake shore (east)
	for _, sx in { -1, 1 } do
		local len = 46
		local wcf = cf * CFrame.new(sx * (21.5 + len / 2), 0, 0)
		P(m, nil, Vector3.new(len, 16, 5), wcf * CFrame.new(0, 7, 0), "stone")
		P(m, nil, Vector3.new(len, 0.8, 5.8), wcf * CFrame.new(0, 15.2, 0), "stoneTrim")
		for i = 0, math.floor(len / 4) - 1 do
			for _, sz in { -1, 1 } do
				P(m, nil, Vector3.new(2, 2, 1), wcf * CFrame.new(-len / 2 + 2 + i * 4, 16.6, sz * 2.4), "stone")
			end
		end
		-- small end tower
		local et = cf * CFrame.new(sx * (21.5 + len + 4), 0, 0)
		P(m, "Part", Vector3.new(22, 9, 9), et * CFrame.new(0, 11, 0) * CFrame.Angles(0, 0, math.pi / 2), "stone").Shape = Enum.PartType.Cylinder
		P(m, "Part", Vector3.new(1.4, 10.5, 10.5), et * CFrame.new(0, 22.4, 0) * CFrame.Angles(0, 0, math.pi / 2), "stoneTrim").Shape = Enum.PartType.Cylinder
		P(m, "Part", Vector3.new(7, 6, 7), et * CFrame.new(0, 26, 0), "roof").Shape = Enum.PartType.Ball
	end
	m.Parent = root
	-- lanterns at the gate
	for _, sx in { -1, 1 } do
		local g = P(m, nil, Vector3.new(1.2, 1.8, 1.2), cf * CFrame.new(sx * 9.4, 11, -6.4), "glass")
		glow(g, 22, 1.8)
		P(m, nil, Vector3.new(1.6, 0.4, 1.6), cf * CFrame.new(sx * 9.4, 12.1, -6.4), "metal")
		P(m, nil, Vector3.new(0.3, 0.3, 1.6), cf * CFrame.new(sx * 9.4, 12.2, -5.6), "metal")
	end
end

local function pine(parent: Instance, x: number, z: number, h: number, rng: Random)
	local y, mat, nrm = ground(x, z)
	if not nrm or mat == Enum.Material.Water or nrm.Y < 0.78 then
		return false
	end
	local m = Instance.new("Model")
	m.Name = "Pine"
	local b = CFrame.new(O + Vector3.new(x, y - 0.6, z)) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0) * CFrame.Angles(rng:NextNumber(-0.04, 0.04), 0, rng:NextNumber(-0.04, 0.04))
	local trunk = P(m, nil, Vector3.new(h * 0.4, h * 0.07 + 0.6, h * 0.07 + 0.6), b * CFrame.new(0, h * 0.2, 0) * CFrame.Angles(0, 0, math.pi / 2), "trunk")
	trunk.Shape = Enum.PartType.Cylinder
	local shade = rng:NextInteger(0, 2)
	local tiers = h > 30 and 5 or 4
	for t = 0, tiers - 1 do
		local k = t / tiers
		local by = h * 0.16 + k * h * 0.66
		local th = h * 0.3 * (1 - k * 0.25)
		local r = h * 0.27 * (1 - k * 0.72)
		local tcf = b * CFrame.new(0, by, 0) * CFrame.Angles(0, (t % 2) * math.pi / 4, 0)
		for q = 0, 3 do
			local w = P(m, "CornerWedgePart", Vector3.new(r, th, r), tcf * CFrame.Angles(0, q * math.pi / 2, 0) * CFrame.new(-r / 2, th / 2, r / 2), "leaves" .. shade)
			w.CastShadow = true
		end
	end
	m.Parent = parent
	return true
end

local function clone(parent: Instance, kitPath: { string }, x: number, z: number, scale: number, yaw: number, sink: number?)
	local src: Instance? = KIT
	for _, s in kitPath do
		src = src and src:FindFirstChild(s)
	end
	if not src or not src:IsA("Model") then
		return nil
	end
	local c = (src :: Model):Clone()
	c:ScaleTo(c:GetScale() * scale)
	local y = ground(x, z)
	local _, size = c:GetBoundingBox()
	c:PivotTo(CFrame.new(O + Vector3.new(x, y + size.Y / 2 - (sink or 0.3), z)) * CFrame.Angles(0, yaw, 0))
	-- re-seat: bounding box bottom to ground
	local bcf, bs = c:GetBoundingBox()
	c:PivotTo(c:GetPivot() + Vector3.new(0, (y - (sink or 0.3)) - (bcf.Position.Y - bs.Y / 2), 0))
	for _, d in c:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
		end
	end
	c.Parent = parent
	return c
end

local function build()
	local rng = Random.new(15)
	workspace:SetAttribute("StylBuild", "houses")
	local function hs(name, x, z, look, W, D, roof, opts)
		local y = ground(x, z)
		house(name, O + Vector3.new(x, y - 0.3, z), look, W, D, roof, rng, opts)
	end
	hs("H1", -30, 104, Vector3.new(1, 0, 0), 18, 14, "roof", { doorX = -3 })
	hs("H2", -34, 50, Vector3.new(1, 0, 0.15), 22, 15, "roofAlt", {})
	hs("H3", 32, 88, Vector3.new(-1, 0, 0), 20, 14, "roof", { doorX = 3 })
	hs("H4", 33, 36, Vector3.new(-1, 0, -0.1), 14, 12, "roofAlt", { storeys = 1, pitch = 1.2 })
	hs("H5", -66, 140, Vector3.new(1, 0, -0.4), 16, 13, "roofAlt", {})
	hs("H6", 66, 138, Vector3.new(-1, 0, -0.3), 18, 13, "roof", { storeys = 1, pitch = 1.25 })
	hs("H7", -70, 82, Vector3.new(1, 0, 0.3), 16, 12, "roof", { storeys = 1 })
	hs("H8", -30, 8, Vector3.new(1, 0, 0), 18, 13, "roofAlt", { doorX = 2 })
	hs("H9", 33, -6, Vector3.new(-1, 0, 0), 16, 13, "roof", {})
	hs("H10", -64, 30, Vector3.new(1, 0, -0.2), 14, 12, "roof", { storeys = 1, pitch = 1.2 })
	hs("H11", 68, 72, Vector3.new(-1, 0, 0.2), 16, 12, "roofAlt", {})
	task.wait()
	workspace:SetAttribute("StylBuild", "gate")
	gate(-58)
	task.wait()
	workspace:SetAttribute("StylBuild", "lamps")
	local side = 1
	for z = 170, -40, -24 do
		lamp(pathX(z) + side * 12, z)
		side = -side
	end
	for z = -90, -400, -40 do
		lamp(pathX(z) + side * 12, z)
		side = -side
	end
	-- props from the kit
	local props = Instance.new("Folder")
	props.Name = "Props"
	props.Parent = root
	clone(props, { "common", "common_well_01" }, 16, 62, 1, 0.4)
	clone(props, { "common", "common_barrel_01" }, -19, 96, 1, 0)
	clone(props, { "common", "common_barrel_02" }, -19, 99, 1, 1)
	clone(props, { "common", "common_crate_01" }, 20, 80, 1, 0.3)
	clone(props, { "common", "common_crate_02" }, 21, 77, 1, 1.2)
	clone(props, { "city", "city_stall_01" }, 20, 30, 1, -math.pi / 2)
	clone(props, { "common", "common_signpost_01" }, 14, 180, 1, 0.2)
	for z = 200, 300, 6 do
		clone(props, { "common", "common_fencewattle_01" }, pathX(z) - 17, z, 1, math.pi / 2)
		clone(props, { "common", "common_fencewattle_01" }, pathX(z) + 17, z, 1, math.pi / 2)
	end
	task.wait()
	workspace:SetAttribute("StylBuild", "pines")
	local trees = Instance.new("Folder")
	trees.Name = "Pines"
	trees.Parent = root
	local placed, tries = 0, 0
	while placed < 1100 and tries < 9000 do
		tries += 1
		local x = rng:NextNumber(-750, 850)
		local z = rng:NextNumber(-1150, 480)
		local okSpot = true
		if math.abs(x - pathX(z)) < 22 then
			okSpot = false
		end
		if ((x - 0) / 115) ^ 2 + ((z - 70) / 150) ^ 2 < 1 then
			okSpot = false
		end
		if math.abs(z + 58) < 16 and math.abs(x) < 90 then
			okSpot = false
		end
		if okSpot and math.noise(x / 160, z / 160, 3.3) < -0.25 then
			okSpot = false
		end
		if okSpot then
			local y = ground(x, z)
			if y < 230 and y > 0.8 then
				local d = math.sqrt(x * x + (z - 50) ^ 2)
				local h = rng:NextNumber(20, 34) * (d > 300 and 1.25 or 1)
				if pine(trees, x, z, h, rng) then
					placed += 1
					if placed % 60 == 0 then
						workspace:SetAttribute("StylBuild", "pines " .. placed)
						task.wait()
					end
				end
			end
		end
	end
	workspace:SetAttribute("StylBuild", "rocks")
	local rocks = Instance.new("Folder")
	rocks.Name = "Rocks"
	rocks.Parent = root
	for i = 1, 90 do
		local x = rng:NextNumber(-450, 600)
		local z = rng:NextNumber(-700, 350)
		if math.abs(x - pathX(z)) > 16 and ((x / 105) ^ 2 + ((z - 70) / 140) ^ 2 > 1) then
			local y, mat = ground(x, z)
			if mat ~= Enum.Material.Water and y > -1 then
				clone(rocks, { "common", "common_rock_0" .. rng:NextInteger(1, 6) }, x, z, rng:NextNumber(0.8, 2.2), rng:NextNumber() * 6.28, 1)
			end
		end
		if i % 30 == 0 then
			task.wait()
		end
	end
	workspace:SetAttribute("StylBuild", "done")
end

root.Parent = workspace
task.spawn(function()
	local ok, err = pcall(build)
	if not ok then
		workspace:SetAttribute("StylBuild", "ERR " .. tostring(err))
	end
end)
return "started"
