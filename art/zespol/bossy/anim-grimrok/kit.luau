--!strict
-- Grimrok's poses by what the hands do (bossy.anim-grimrok): a pose names the body's controls and where the cleaver is
-- (grip and blade direction) and where the free hand is; the arms' controls are found on his real skeleton. Written as
-- Data/GrimrokStyle writes him: the cleaver in the RIGHT hand (the game mirrors the whole style).
-- Vectors are { right, up, forward } studs over the root on the ground (his leg is about 6 studs, the blade 11).
local BipedPose: any = require("../../../../src/shared/Logic/BipedPose")
local Rigs: any = require("../../../../tools/anim/bossfilm/rigs")

local Kit = {}
local rig = Rigs.load("grimrok")
local skel, W = rig.skel, rig.weapon
local L = skel.legLength
-- The weapon measured on his mesh (2026-12-23, tools/anim/film's meshes; bossfilm/rigs has an estimate 27 degrees off):
-- not a cleaver with a side edge but a hewing axe: a crescent on the FAR end, its cutting edge across the tip, a horn on
-- either side. `dir` along the shaft, `wide` from horn to horn (the crescent's plane), dump units in the export's axes.
do
	local S = rig.scale
	local function turned(v: { number }): { number }
		return if skel.fix then Rigs.apply(skel.fix.turn, v) else v
	end
	local wide = { 0.322, -0.939, 0.125 }
	local flat = turned({ -0.798, -0.198, 0.569 })
	W.dir, W.wide = turned({ -0.509, -0.283, -0.813 }), turned(wide)
	W.length = 2.75 * S
	-- (the shaft runs 0.2 beside the middle of the fist)
	for i = 1, 3 do
		W.grip[i] += (0.2 * W.wide[i] - 0.18 * flat[i]) * S
	end
	W.horns = { 0.72 * S, -0.55 * S, 2.35 * S } -- off the shaft either way, along it
	W.back = 0.8 * S
end
Kit.L, Kit.weapon = L, W

local SIGN = { px = true, pyaw = true, proll = true, syaw = true, sroll = true, hyaw = true, hroll = true }
local function mirror(pose: any): any
	local out = {}
	for key, value in pose do
		local head, side, tail = string.match(key, "^([acefwt])([LR])(.*)$")
		if head then
			local foot = head == "f" and (tail == "x" or tail == "yaw" or tail == "r")
			out[`{head}{if side == "L" then "R" else "L"}{tail}`] = if foot then -value else value
		else
			out[key] = if (SIGN :: any)[key] then -value else value
		end
	end
	return out
end

local function sub(a, b)
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end
local function len(a)
	return math.sqrt(a[1] ^ 2 + a[2] ^ 2 + a[3] ^ 2)
end
local function unit(a)
	local l = len(a)
	return { a[1] / l, a[2] / l, a[3] / l }
end
-- root space (mirrored) <-> { right, up, forward } as written
local function out(p)
	return { -p[1], p[2], -p[3] }
end

-- What a written pose looks like: joints, grip, blade direction, tip.
function Kit.look(pose: any): any
	local world, shift = BipedPose.world(skel, mirror(pose))
	local at = BipedPose.positions(skel, world, shift)
	local h, w = at[W.hand], world[W.hand]
	local g0 = Rigs.apply(w, sub(W.grip, skel.bones[W.hand].pos))
	local g = { h[1] + g0[1], h[2] + g0[2], h[3] + g0[3] }
	local d = Rigs.apply(w, W.dir)
	local wd = Rigs.apply(w, W.wide)
	local function at3(along: number, side: number): { number }
		return out({
			g[1] + d[1] * along + wd[1] * side,
			g[2] + d[2] * along + wd[2] * side,
			g[3] + d[3] * along + wd[3] * side,
		})
	end
	local air = (pose.air or 0) * L
	local j = {}
	for k, p in at do
		-- (named as written: the sides swapped)
		local name = if string.sub(k, 1, 4) == "Left"
			then "Right" .. string.sub(k, 5)
			elseif string.sub(k, 1, 5) == "Right" then "Left" .. string.sub(k, 6)
			else k
		j[name] = out(p)
	end
	return {
		j = j,
		grip = out(g),
		dir = out(d),
		wide = out(wd),
		horns = { at3(W.horns[3], W.horns[1]), at3(W.horns[3], W.horns[2]) },
		butt = at3(-W.back, 0),
		tip = out({ g[1] + d[1] * W.length, g[2] + d[2] * W.length, g[3] + d[3] * W.length }),
		air = air,
	}
end

local torsoR = len(sub(skel.bones.LeftArm.pos, skel.bones.RightArm.pos)) * 0.36
local headR = len(sub(skel.bones.Head.pos, skel.bones.Neck.pos)) * 0.9
local function depth(j, p): number
	local a, b = j.Hips, j.Neck
	local ab, ap = sub(b, a), sub(p, a)
	local k = math.clamp((ap[1] * ab[1] + ap[2] * ab[2] + ap[3] * ab[3]) / len(ab) ^ 2, 0, 1)
	return math.max(0, torsoR - len(sub(ap, { ab[1] * k, ab[2] * k, ab[3] * k })), headR - len(sub(p, j.Head)))
end

local RANGE: { [string]: { number } } = {
	aRp = { -1.2, 3.3 },
	aRo = { -0.15, 1.6 },
	aRy = { -1.1, 1.45 },
	aRt = { -0.9, 0.9 },
	eR = { 0.05, 2.25 },
	wRp = { -0.95, 0.95 },
	wRy = { -0.5, 0.5 },
	wRr = { -0.7, 0.7 },
}
local ARM_R = { "aRp", "aRo", "aRy", "aRt", "eR", "wRp", "wRy", "wRr" }
local ARM_L = { "aLp", "aLo", "aLy", "aLt", "eL" }

local function minimize(names: { string }, x: { number }, cost: ({ number }) -> { number }): { number }
	local n = #names
	local lambda = 1e-2
	local r = cost(x)
	local function sum(v)
		local s = 0
		for _, q in v do
			s += q * q
		end
		return s
	end
	local best = sum(r)
	for _ = 1, 60 do
		local J = {}
		for i = 1, n do
			local y = table.clone(x)
			y[i] += 1e-4
			local r2 = cost(y)
			local col = {}
			for k = 1, #r do
				col[k] = (r2[k] - r[k]) / 1e-4
			end
			J[i] = col
		end
		local A, g = {}, {}
		for i = 1, n do
			A[i] = {}
			for j = 1, n do
				local s = 0
				for k = 1, #r do
					s += J[i][k] * J[j][k]
				end
				A[i][j] = s
			end
			local s = 0
			for k = 1, #r do
				s += J[i][k] * r[k]
			end
			g[i] = -s
			A[i][i] += lambda * (1 + A[i][i])
		end
		for i = 1, n do
			local p = i
			for k = i + 1, n do
				if math.abs(A[k][i]) > math.abs(A[p][i]) then
					p = k
				end
			end
			A[i], A[p], g[i], g[p] = A[p], A[i], g[p], g[i]
			for k = i + 1, n do
				local f = A[k][i] / A[i][i]
				for j = i, n do
					A[k][j] -= f * A[i][j]
				end
				g[k] -= f * g[i]
			end
		end
		local step = {}
		for i = n, 1, -1 do
			local s = g[i]
			for j = i + 1, n do
				s -= A[i][j] * step[j]
			end
			step[i] = s / A[i][i]
		end
		local y = {}
		for i = 1, n do
			y[i] = x[i] + math.clamp(step[i], -0.4, 0.4)
		end
		local r2 = cost(y)
		local c = sum(r2)
		if c < best then
			local done = best - c < 1e-7
			x, r, best = y, r2, c
			lambda = math.max(1e-5, lambda * 0.4)
			if done then
				break
			end
		else
			lambda *= 4
			if lambda > 1e5 then
				break
			end
		end
	end
	return x
end

local function range(name: string, v: number): number
	local q = RANGE[(string.gsub(name, "L", "R"))]
	return 12 * (math.max(0, v - q[2]) + math.max(0, q[1] - v))
end

export type Hands = {
	g: { number }?, -- the grip
	d: { number }?, -- the blade's direction
	l: any?, -- the free hand: a spot, or a number (studs behind the fist along the handle: both hands on it)
	w: { number }?, -- the crescent's plane: horn to horn along this (either way round)
	low: number?, -- how low the edge may go (studs over the floor, default 0.3; the free hand never under 0.7)
	near1: boolean?, -- only the way next to the pose before (no far-off solution)
	near: number?, -- pull to the reference (default 0.12)
	pole: { number }?, -- the cleaver elbow's side (a direction from the shoulder)
	lpole: { number }?,
}

-- `pose` (complete, written) with its arms put on the cleaver's and the free hand's spots, starting near `ref`.
function Kit.solve(pose: any, hands: Hands, ref: any, label: string): any
	local p = table.clone(pose)
	local near = hands.near or 0.12
	if hands.g or hands.d then
		local x, x0 = {}, {}
		for i, k in ARM_R do
			x[i] = ref[k] or 0
			x0[i] = if k == "aRt" or k == "wRy" or k == "wRr" then 0 else x[i]
		end
		local target = hands.g
		local dir = if hands.d then unit(hands.d) else nil
		local function cost(v)
			for i, k in ARM_R do
				p[k] = v[i]
			end
			local s = Kit.look(p)
			local r = {}
			if target then
				for i = 1, 3 do
					table.insert(r, s.grip[i] - target[i])
				end
			end
			if dir then
				for i = 1, 3 do
					table.insert(r, 5 * (s.dir[i] - dir[i]))
				end
			end
			for i, k in ARM_R do
				table.insert(r, near * (v[i] - x0[i]) * (if string.sub(k, 1, 1) == "w" then 2 else 1))
				table.insert(r, range(k, v[i]))
			end
			local floor = (hands.low or 0.3) - s.air
			for _, q in { s.tip, s.horns[1], s.horns[2], s.butt } do
				table.insert(r, 1.5 * math.max(0, floor - q[2]))
			end
			if hands.w then
				local e = unit(hands.w)
				table.insert(r, 2.5 * (1 - math.abs(s.wide[1] * e[1] + s.wide[2] * e[2] + s.wide[3] * e[3])))
			end
			for _, q in s.horns do
				table.insert(r, 0.8 * depth(s.j, q))
			end
			table.insert(r, 1.2 * depth(s.j, s.grip))
			for _, u in { 0.3, 0.55, 0.8, 1 } do
				local q = {}
				for i = 1, 3 do
					q[i] = s.grip[i] + (s.tip[i] - s.grip[i]) * u
				end
				table.insert(r, 0.8 * depth(s.j, q))
			end
			if hands.pole then
				local e = unit(sub(s.j.RightForeArm, s.j.RightArm))
				local q = unit(hands.pole)
				table.insert(r, 1.0 * (1 - (e[1] * q[1] + e[2] * q[2] + e[3] * q[3])))
			end
			return r
		end
		-- (also from arms forward and low, and from overhead: the pose before can lead into a dead end)
		local best, bestCost = nil, math.huge
		for _, from in
			if hands.near1
				then { x }
				else { x, { 1.1, 0.1, 0.4, 0, 0.4, -0.3, 0, 0 }, { 2.6, 0.2, 0.2, 0, 1.2, 0.2, 0, 0 } }
		do
			local y = minimize(ARM_R, table.clone(from), cost)
			local c = 0
			for _, q in cost(y) do
				c += q * q
			end
			-- (a far-off solution must be worth it: the arm travels there between the keys)
			for i, k in ARM_R do
				c += (if string.sub(k, 1, 1) == "w" then 0.3 else 0.5) * (y[i] - (ref[k] or 0)) ^ 2
			end
			if c < bestCost - 0.05 then
				best, bestCost = y, c
			end
		end
		x = best :: { number }
		for i, k in ARM_R do
			p[k] = x[i]
		end
	end
	if hands.l then
		local s = Kit.look(p)
		local target = hands.l
		if type(target) == "number" then
			local back = target
			target = { s.grip[1] - s.dir[1] * back, s.grip[2] - s.dir[2] * back, s.grip[3] - s.dir[3] * back }
		end
		local x, x0 = {}, {}
		for i, k in ARM_L do
			x[i] = ref[k] or 0
			x0[i] = if k == "aLt" then 0 else x[i]
		end
		local function cost(v)
			for i, k in ARM_L do
				p[k] = v[i]
			end
			local s2 = Kit.look(p)
			local r = {}
			for i = 1, 3 do
				table.insert(r, s2.j.LeftHand[i] - target[i])
			end
			for i, k in ARM_L do
				table.insert(r, near * (v[i] - x0[i]))
				table.insert(r, range(k, v[i]))
			end
			table.insert(r, 1.2 * depth(s2.j, s2.j.LeftHand))
			table.insert(r, 1.5 * math.max(0, 0.9 - s2.air - s2.j.LeftHand[2]))
			if hands.lpole then
				local e = unit(sub(s2.j.LeftForeArm, s2.j.LeftArm))
				local q = unit(hands.lpole)
				table.insert(r, 1.0 * (1 - (e[1] * q[1] + e[2] * q[2] + e[3] * q[3])))
			end
			return r
		end
		x = minimize(ARM_L, x, cost)
		for i, k in ARM_L do
			p[k] = x[i]
		end
	end
	for k, v in p do
		p[k] = math.round(v * 100) / 100
	end
	local s = Kit.look(p)
	-- (halfway from the pose before: a way through the floor or his body shows here)
	local half = {}
	for _, set in { ref, p } do
		for k in set do
			half[k] = ((ref[k] or 0) + (p[k] or 0)) / 2
		end
	end
	local h = Kit.look(half)
	local through = 0
	for _, u in { 0.4, 0.6, 0.8, 1 } do
		local q = {}
		for i = 1, 3 do
			q[i] = h.grip[i] + (h.tip[i] - h.grip[i]) * u
		end
		through = math.max(through, depth(h.j, q))
	end
	local halfLow = math.min(h.tip[2], h.horns[1][2], h.horns[2][2]) + h.air
	if through > 0.3 or halfLow < 0 then
		print(string.format("    ! halfway to %s: blade %.1f in the body, low %.1f", label, through, halfLow))
	end
	local miss = if hands.g then len(sub(s.grip, hands.g)) else 0
	local off = if hands.d
		then math.deg(
			math.acos(
				math.clamp(
					s.dir[1] * unit(hands.d)[1] + s.dir[2] * unit(hands.d)[2] + s.dir[3] * unit(hands.d)[3],
					-1,
					1
				)
			)
		)
		else 0
	local function f(v)
		return string.format("%.1f %.1f %.1f", v[1], v[2], v[3])
	end
	print(
		string.format(
			"  %-7s grip %s (miss %.1f)  blade off %2.0f  tip %s  low %.1f  free %s (miss %.1f)",
			label,
			f(s.grip),
			miss,
			off,
			f(s.tip),
			math.min(s.tip[2], s.horns[1][2], s.horns[2][2], s.butt[2]) + s.air,
			f(s.j.LeftHand),
			if type(hands.l) == "table" then len(sub(s.j.LeftHand, hands.l)) else 0
		)
	)
	return p
end
return Kit
