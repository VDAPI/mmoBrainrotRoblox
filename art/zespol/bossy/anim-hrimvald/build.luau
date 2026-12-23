--!strict
-- bossy.anim-hrimvald: solves the poses of poses.luau (each fist's wrist given as a point in studs at the game's scale:
-- x + his right, y up from the ground, z - ahead) into the arm controls of Logic/BipedPose on his own skeleton
-- (tools/anim/rigs/hrimvald.json) and writes src/shared/Data/HrimvaldStyle.luau.
--   lune run art/zespol/bossy/anim-hrimvald/build.luau && stylua src/shared/Data/HrimvaldStyle.luau

local fs = require("@lune/fs")
local BipedPose = require("../../../../src/shared/Logic/BipedPose")
local NpcPose = require("../../../../src/shared/Logic/NpcPose")
local Rigs = require("../../../../tools/anim/bossfilm/rigs")
local Spec: any = require("./poses")

local skel = Rigs.load("hrimvald").skel
local mul = NpcPose.mul
local function apply(m: any, v: any): any
	return {
		m[1] * v[1] + m[2] * v[2] + m[3] * v[3],
		m[4] * v[1] + m[5] * v[2] + m[6] * v[3],
		m[7] * v[1] + m[8] * v[2] + m[9] * v[3],
	}
end
local SIDE = { R = "Right", L = "Left" }
-- (the elbow stays short of straight, the arm within what the mesh's shoulder bears)
local RANGE = { p = { -1.4, 3.1 }, o = { -0.35, 1.75 }, y = { -1.1, 1.5 }, e = { 0.06, 2.1 } }
local START = {
	{ 0.4, 0.4, 0.1, 0.7 },
	{ 1.3, 0.4, 0.2, 0.8 },
	{ 2.5, 0.5, 0.1, 0.8 },
	{ -0.4, 0.6, 0, 0.7 },
	{ 1.5, 1.2, -0.3, 0.6 },
	{ 0.4, 1.4, 0, 0.5 },
}

local function solve(c: any, s: string, at: any, elbow: any?, near: any?): (any, number)
	local m = if s == "R" then 1 else -1
	local pole = elbow or { 0.8, -0.5, 0.35 }
	local names = { "a" .. s .. "p", "a" .. s .. "o", "a" .. s .. "y", "e" .. s }
	local lims = { RANGE.p, RANGE.o, RANGE.y, RANGE.e }
	-- (the arm's chain on a fixed body, as BipedPose.world poses it)
	for _, n in names do
		c[n] = 0
	end
	local world, shift = BipedPose.world(skel, c)
	local up = BipedPose.jointAt(skel, world, shift, SIDE[s] .. "Arm") :: any
	local clav = world[SIDE[s] .. "Shoulder"]
	local bones = skel.bones
	local function link(from: string, to: string): any
		local p, q = bones[SIDE[s] .. from].pos, bones[SIDE[s] .. to].pos
		return { q[1] - p[1], q[2] - p[2], q[3] - p[3] }
	end
	local upper = apply(skel.armFit[s], link("Arm", "ForeArm"))
	local lowerArm = apply(skel.foreFit[s], link("ForeArm", "Hand"))
	local function cost(v: { number }): (number, number)
		local bad = 0
		for i in names do
			local lo, hi = lims[i][1], lims[i][2]
			bad += math.max(0, lo - v[i], v[i] - hi) ^ 2 * 900
		end
		local a = mul(clav, mul(mul(BipedPose.ry(m * v[3]), BipedPose.rz(m * v[2])), BipedPose.rx(v[1])))
		local f, g = apply(a, upper), apply(mul(a, BipedPose.rx(v[4])), lowerArm)
		local fore = { up[1] + f[1], up[2] + f[2], up[3] + f[3] }
		local hand = { fore[1] + g[1], fore[2] + g[2], fore[3] + g[3] }
		local d = (hand[1] - at[1]) ^ 2 + (hand[2] - at[2]) ^ 2 + (hand[3] - at[3]) ^ 2
		local bend = 0
		local px, py, pz = pole[1] * m, pole[2], pole[3]
		bend = (fore[1] - (up[1] + hand[1]) / 2) * px
			+ (fore[2] - (up[2] + hand[2]) / 2) * py
			+ (fore[3] - (up[3] + hand[3]) / 2) * pz
		local far = 0
		if near then
			for i, n in names do
				far += (v[i] - near[n]) ^ 2
			end
		end
		return d + bad - 0.12 * bend + 0.35 * far, math.sqrt(d)
	end
	local best, bestCost, miss = nil, math.huge, 0
	local starts = table.clone(START)
	if near then
		table.insert(starts, 1, { near[names[1]], near[names[2]], near[names[3]], near[names[4]] })
	end
	for _, start in starts do
		local v = table.clone(start)
		local at0 = cost(v)
		local step = 0.3
		while step > 0.0008 do
			local moved = false
			for i = 1, 4 do
				for _, sign in { 1, -1 } do
					v[i] += sign * step
					local now = cost(v)
					if now < at0 - 1e-6 then
						at0 = now
						moved = true
					else
						v[i] -= sign * step
					end
				end
			end
			if not moved then
				step *= 0.6
			end
		end
		if at0 < bestCost then
			best, bestCost = v, at0
			_, miss = cost(v)
		end
	end
	local out = {}
	for i, n in names do
		out[n] = math.clamp((best :: any)[i], lims[i][1], lims[i][2])
		c[n] = out[n]
	end
	return out, miss
end

local NUMBER = "%.3f"
local function num(x: number): string
	local s = string.gsub(string.format(NUMBER, x), "0+$", "")
	s = string.gsub(s, "%.$", "")
	return if s == "-0" then "0" else s
end

local ORDER: { [string]: number } = {}
for i, k in { "tremble", "air", "px", "py", "pz", "pyaw", "ppitch", "proll" } do
	ORDER[k] = i
end
for i, k in BipedPose.CONTROLS do
	ORDER[k] = ORDER[k] or 20 + i
end

local function literal(pose: any): string
	local keys = {}
	for k, v in pose do
		if math.abs(v) > 5e-4 then
			table.insert(keys, k)
		end
	end
	table.sort(keys, function(a, b)
		return (ORDER[a] or 99) < (ORDER[b] or 99)
	end)
	local out = {}
	for _, k in keys do
		table.insert(out, `{k} = {num(pose[k])}`)
	end
	return "{ " .. table.concat(out, ", ") .. " }"
end

local function pose(spec: any, base: any, near: any, tag: string): any
	local c = table.clone(base)
	for k, v in spec do
		if type(v) == "number" then
			c[k] = v
		end
	end
	for _, s in { "R", "L" } do
		if spec[s] then
			local arm, miss = solve(c, s, spec[s], spec[s .. "e"], near)
			for k, v in arm do
				c[k] = v
			end
			if miss > 1.2 then
				print(string.format("%s %s: %.1f studs short of its point", tag, s, miss))
			end
		end
	end
	return c
end

local GUARD = pose(Spec.guard, {}, nil, "guard")
local body = {}
for k, v in GUARD do
	body[k] = v
end

local lines = { Spec.head }
local function add(s: string)
	table.insert(lines, s)
end
add("local GUARD: Pose = " .. literal(GUARD))
add("")
add("-- Out of the fight: upright, the arms hanging, the weight even.")
add("local REST: Pose = " .. literal(pose(Spec.rest, {}, nil, "rest")))
add("")
add(Spec.style)
add("\nlocal A: { [string]: Action } = HRIMVALD.actions\n")
for _, a in Spec.actions do
	for _, line in string.split(a.what, "\n") do
		add("-- " .. line)
	end
	add(`A.{a.name} = \{`)
	for _, k in { "strike", "follow", "recover", "legs", "full", "hold", "channel", "turnFeet" } do
		if a[k] ~= nil then
			add(`{k} = {if type(a[k]) == "number" then num(a[k]) else tostring(a[k])},`)
		end
	end
	if a.lag then
		add("lag = " .. literal(a.lag) .. ",")
	end
	add("keys = {")
	local near = GUARD
	for i, k in a.keys do
		local seg, u, kind, spec = k[1], k[2], k[3], k[4]
		local p = if spec == "guard" then GUARD else pose(spec, body, near, `{a.name} {seg}{u}`)
		add(`key("{seg}", {num(u)}, "{kind}", {if spec == "guard" then "GUARD" else literal(p)}),`)
		near = p
	end
	add("},\n}\n")
end
add("-- Enraged: bowed at the fighters, the fists low and wide before him, the feet set apart.")
add("HRIMVALD.boss.rage = " .. literal(pose(Spec.rage, body, GUARD, "rage")))
add("")
add(Spec.tail)
fs.writeFile("src/shared/Data/HrimvaldStyle.luau", table.concat(lines, "\n"))
