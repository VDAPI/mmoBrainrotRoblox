local O = Vector3.new(3000, 0, 0)
local T = workspace.Terrain
local RES = 4
local X0, X1, Z0, Z1 = -1900, 1900, -2100, 1100
local noise = math.noise
local function ss(a, b, x)
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end
local function pathX(z) return 10 * math.sin(z / 90) end
local function riverX(z) return 260 + 70 * math.sin(z / 210) end
-- distinct snowy peaks on a ring around the valley (owner reference: separate pointed peaks, not a wall)
local PEAKS = {}
do
	local r = Random.new(42)
	local n = 18
	for i = 1, n do
		local ang = (i / n) * math.pi * 2 + r:NextNumber(-0.12, 0.12)
		local south = math.cos(ang) -- +z side behind the start of the road
		local dist = 1000 + r:NextNumber(0, 380)
		local hgt = (south > 0.4 and 0.55 or 1) * r:NextNumber(330, 600)
		table.insert(PEAKS, { x = math.sin(ang) * dist, z = -150 + math.cos(ang) * dist, h = hgt, rb = r:NextNumber(380, 520) })
	end
	for i = 1, 14 do
		local ang = r:NextNumber(0, math.pi * 2)
		local dist = 850 + r:NextNumber(0, 600)
		table.insert(PEAKS, { x = math.sin(ang) * dist, z = -150 + math.cos(ang) * dist, h = r:NextNumber(180, 330), rb = r:NextNumber(220, 330) })
	end
end
local function column(x, z)
	local h = 3 + noise(x / 180, z / 180, 0.1) * 7 + noise(x / 55, z / 55, 3.7) * 2
	h += ss(160, 480, -x) * (45 + 30 * noise(x / 140, z / 140, 9.1))
	local dx, dz = x, z + 150
	local d = math.sqrt(dx * dx + dz * dz)
	local f = ss(380, 700, d)
	h += f * (35 + 30 * noise(x / 160, z / 160, 5.5))
	-- base ridge so the ring closes between the peaks
	local m = ss(750, 1200, d)
	if z > 300 then m *= 1 - 0.5 * ss(300, 900, z) end
	local base = m * (110 + 60 * noise(x / 200, z / 200, 1.3))
	local pk = 0
	for _, p in PEAKS do
		local pd = math.sqrt((x - p.x) ^ 2 + (z - p.z) ^ 2)
		if pd < p.rb then
			local t = 1 - pd / p.rb
			local v = p.h * t ^ 1.35 * (1 + 0.12 * noise(x / 70, z / 70, p.h))
			if v > pk then pk = v end
		end
	end
	h += math.max(base, pk + base * 0.4)
	h += m * noise(x / 45, z / 45, 2.9) * 10
	local vx, vz = x / 150, (z - 60) / 170
	local vm = 1 - ss(0.7, 1.15, math.sqrt(vx * vx + vz * vz))
	h = h + (2.5 - h) * vm * 0.85
	local mat = "Grass"
	local rx = riverX(z)
	local lx, lz = (x - 250) / 150, (z - 10) / 230
	local ld = math.sqrt(lx * lx + lz * lz)
	local lake = 1 - ss(0.75, 1.05, ld)
	local river = 0
	if z < -150 and z > -1200 then river = (1 - ss(28, 50, math.abs(x - rx))) * (1 - ss(-1100, -1200, z)) end
	local water = math.max(lake, river)
	if water > 0 then h = h + (-12 - h) * water end
	local shore = math.max(1 - ss(0.75, 1.15, ld), (z < -150 and z > -1200) and 1 - ss(28, 62, math.abs(x - rx)) or 0)
	if h < 1.8 and shore > 0 then mat = "Sand" end
	local px = math.abs(x - pathX(z))
	if z > -700 and z < 320 and water < 0.2 then
		local pm = 1 - ss(8, 18, px)
		if pm > 0 then
			local target = math.max(h * 0.6 + 1.5, 1.5)
			h = h + (target - h) * pm
			if px < 9 then mat = "Cobblestone" elseif px < 13 then mat = "Ground" end
		end
	end
	return h, mat
end
local function build()
	local nx = math.floor((X1 - X0) / RES)
	local nz = math.floor((Z1 - Z0) / RES)
	local CH = 48
	local done, total = 0, math.ceil(nx / CH) * math.ceil(nz / CH)
	for cx = 0, nx - 1, CH do
		for cz = 0, nz - 1, CH do
			local w = math.min(CH, nx - cx)
			local dpt = math.min(CH, nz - cz)
			local H, M = {}, {}
			local maxH = 4
			for i = 0, w + 1 do
				H[i] = {} M[i] = {}
				for k = 0, dpt + 1 do
					local x = X0 + (cx + i - 0.5) * RES
					local z = Z0 + (cz + k - 0.5) * RES
					local h, mat = column(x, z)
					H[i][k] = h M[i][k] = mat
					if h > maxH then maxH = h end
				end
			end
			local y0 = -24
			local ny = math.ceil((maxH - y0) / RES) + 1
			local mats, occs = {}, {}
			for i = 1, w do
				mats[i], occs[i] = {}, {}
				for j = 1, ny do mats[i][j], occs[i][j] = {}, {} end
				for k = 1, dpt do
					local h = H[i][k]
					local gx = (H[i + 1][k] - H[i - 1][k]) / (2 * RES)
					local gz = (H[i][k + 1] - H[i][k - 1]) / (2 * RES)
					local slope = math.deg(math.atan(math.sqrt(gx * gx + gz * gz)))
					local x = X0 + (cx + i - 0.5) * RES
					local z = Z0 + (cz + k - 0.5) * RES
					local top = M[i][k]
					local snowLine = 235 + noise(x / 90, z / 90, 7.7) * 40
					if h > snowLine and slope < 58 then top = "Snow"
					elseif top == "Grass" and (slope > 40 or h > snowLine - 50) then top = "Rock"
					elseif top == "Grass" and slope > 30 then top = "Slate"
					elseif top == "Grass" and h > 25 and noise(x / 70, z / 70, 6.1) > 0.1 then top = "LeafyGrass"
					elseif top == "Grass" and noise(x / 40, z / 40, 2.2) > 0.4 then top = "LeafyGrass" end
					local topMat = Enum.Material[top]
					for j = 1, ny do
						local bottom = y0 + (j - 1) * RES
						local occ = math.clamp((h - bottom) / RES, 0, 1)
						local mat = Enum.Material.Air
						if occ > 0 then
							if h - bottom > 8 and top ~= "Snow" then mat = Enum.Material.Rock else mat = topMat end
						elseif bottom + RES <= 0.01 and h < 0 then
							mat = Enum.Material.Water occ = 1
						end
						mats[i][j][k] = mat
						occs[i][j][k] = occ
					end
				end
			end
			local minV = O + Vector3.new(X0 + cx * RES, y0, Z0 + cz * RES)
			T:WriteVoxels(Region3.new(minV, minV + Vector3.new(w * RES, ny * RES, dpt * RES)), RES, mats, occs)
			done += 1
			workspace:SetAttribute("StylTerrain", done .. "/" .. total)
			task.wait()
		end
	end
	workspace:SetAttribute("StylTerrain", "done")
end
workspace.Terrain:Clear()
task.spawn(function()
	local ok, err = pcall(build)
	if not ok then workspace:SetAttribute("StylTerrain", "ERR " .. tostring(err)) end
end)
return "started"
