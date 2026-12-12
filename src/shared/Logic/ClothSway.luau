--!strict
-- Owner 2026-12-07: the swing of the hanging pieces of a class kit (Data/ClassKits.SWAY) from the character's motion.
-- Pure: speeds in the character's frame (forward = -Z), angles in radians; Controllers/ClothController applies them.

local Config = require("../Config")

local ClothSway = {}

local C = Config.Cloth

-- Target (pitch, roll) of a piece: pitch < 0 swings the bottom backwards (around the torso's X axis), roll tilts it
-- sideways. `forward`, `right` and `up` are the root's velocity in its own frame (studs/s), `t` the clock, `phase` a
-- per-panel offset (every piece of one panel shares it, so trims stay on their cloth). 2026-12-09: `k` is the segment of
-- a panel cut at its folds (0 = the top, Data/ClassKits.SWAY folds): a lower segment of a cape trails further out (it
-- bends instead of standing out like a board), of a front flap less (it hangs), and its wave comes a little later and
-- wider (the wave runs down the cloth).
function ClothSway.target(
	side: string,
	amp: number,
	forward: number,
	right: number,
	up: number,
	t: number,
	phase: number,
	k: number?
): (number, number)
	local seg = k or 0
	local run = math.clamp(forward / C.runSpeed, -0.4, 1)
	local fall = math.clamp(-up / C.fallSpeed, 0, 1)
	local share = if side == "front" then C.front else 1
	local follow = (if side == "front" then C.fold.follow else C.fold.trail) ^ seg
	local speed = math.clamp(math.sqrt(forward * forward + right * right) / C.runSpeed, 0, 1)
	local flutter = math.sin(t * C.flutterHz * math.pi * 2 + phase - seg * C.fold.lag)
		* C.flutter
		* (0.4 + speed)
		* C.fold.flap ^ seg
	local pitch = -(run * C.pitch + fall * C.fall) * share * amp * follow + flutter * amp
	local roll = -math.clamp(right / C.runSpeed, -1, 1) * C.roll * amp -- trails the side move
	return pitch, roll
end

-- 2026-12-12 (owner: the cape "like cardboard on my back"): the pitch that keeps a hanging panel plumb while the part
-- it hangs on leans by `tilt` (its pitch against the upright root, Controllers/ClothController): a warrior leaning
-- into his stance no longer carries his cape out behind him like a board. Config.Cloth.gravity of the lean is made
-- up, at most Config.Cloth.maxSwing either way.
function ClothSway.hang(tilt: number): number
	return math.clamp(-tilt * C.gravity, -C.maxSwing, C.maxSwing)
end

-- One spring step from `current` towards `target` over `dt` seconds.
function ClothSway.step(current: number, target: number, dt: number): number
	return current + (target - current) * math.min(1, dt * C.stiffness)
end

-- Owner 2026-12-08 ("stroje się bugują"): a rigid tabard, skirt or cape must not let the legs through when they swing.
-- A panel hangs `hem` studs below its hinge (y, z) in the frame of the part it hangs on (+Y up, -Z forward), its face
-- towards the body `inner` studs (z) from the hinge, across x0..x1. A limb is a segment a -> b along its axis (a leg: its
-- top to its bottom), `w` half its width (x) and `r` half its depth (z) at a, `wb` and `rb` at b (a robe's tube widening
-- down the leg; nil = as at a). 2026-12-12 (a tasset in front of the thigh pushed a cape off the back of it): `r` is how
-- deep it is in front of its axis, `k` and `kb` behind it at a and b (nil = as deep as in front).
export type Panel = { y: number, z: number, hem: number, inner: number, x0: number, x1: number }
export type Limb = {
	ax: number,
	ay: number,
	az: number,
	bx: number,
	by: number,
	bz: number,
	w: number,
	r: number,
	wb: number?,
	rb: number?,
	k: number?,
	kb: number?,
}

local SAMPLES = 6

-- The tag of a swinging kit piece's Weld (Util/AvatarBuild puts it on, Controllers/ClothController moves the weld's C0)
-- and the weld's attribute holding its own C0 (CFrame), set before the weld first swings: a copy of the character (the
-- wardrobe's preview, 2026-12-09) puts its cloth back at rest instead of freezing it mid-swing.
ClothSway.TAG = "VaelthornCloth"
ClothSway.REST = "ClothRest"

-- Studio round 8 (2026-12-09): attributes of a leg (Vector2: half width across, half depth front to back) when kit
-- pieces round it reach further than the leg itself, at its top and bottom end (Util/AvatarBuild, Logic/ClassKit.legReach):
-- a limb's w, r and wb, rb (Controllers/ClothController).
ClothSway.REACH_TOP = "ClothReachTop"
ClothSway.REACH_BOTTOM = "ClothReachBottom"
-- 2026-12-09: how far they reach past the leg's bottom end along it (a robe's tube past the ankle; number, studs): the
-- limb's axis goes on that far (Controllers/ClothController).
ClothSway.REACH_PAST = "ClothReachPast"

-- The widest swing of segment `k` of a panel (0 = the top or a panel without folds): a lower segment may bend further.
function ClothSway.most(k: number?): number
	return C.maxSwing * (1 + C.fold.reach * (k or 0))
end

-- How far a limb may push segment `k` out: the top segment rides out on a leg up to Config.Cloth.push times its own
-- swing; a lower one that cannot clear a leg within its own swing swings the ones above it out instead
-- (ClothSway.chain), so a cape bends from the shoulders rather than kinking at a fold.
function ClothSway.widest(k: number?): number
	local seg = k or 0
	return ClothSway.most(seg) * (if seg == 0 then C.push else 1)
end

local EDGES = { -1, 1 }

-- The pitch limit that keeps the panel off every limb (no limb: it may swing in by `most`), before it is held to the
-- widest push (a limb the panel cannot clear within it asks for more). 2026-12-09: a limb is a tube r thick square to its axis in the panel's (y, z)
-- plane, so a leg kicked back level under a cape is as tall as its tube there (it was taken as thin as its axis and
-- sampled at one end only), and a robe's tube reaching past the foot (Logic/ClassKit.legReach `past`) is part of it.
local function need(side: string, panel: Panel, limbs: { Limb }, most: number): number
	local front = side == "front"
	local top = panel.y - 0.05
	local bottom = panel.y - panel.hem
	local face = panel.z + panel.inner
	local limit = if front then -most else most
	for _, limb in limbs do
		local ay, by = limb.ay, limb.by
		local kTop = limb.k or limb.r
		local kBottom = limb.kb or limb.k or limb.rb or limb.r
		local thick = math.max(limb.r, limb.rb or limb.r, kTop, kBottom)
		if math.max(ay, by) + thick < bottom or math.min(ay, by) - thick > top then
			continue
		end
		-- the stretch of the axis within reach of the panel's heights (all of a level limb)
		local span, dz = by - ay, limb.bz - limb.az
		local t0, t1 = 0, 1
		if math.abs(span) > 1e-6 then
			local ta, tb = (bottom - thick - ay) / span, (top + thick - ay) / span
			t0, t1 = math.max(0, math.min(ta, tb)), math.min(1, math.max(ta, tb))
		end
		-- square to the axis in (y, z); a point limb (a heel) is r deep front to back
		local len = math.sqrt(span * span + dz * dz)
		local ey, ez = 0, 1
		if len > 1e-6 then
			ey, ez = -dz / len, span / len
		end
		for i = 0, SAMPLES do
			local t = t0 + (t1 - t0) * i / SAMPLES
			local x = limb.ax + (limb.bx - limb.ax) * t
			local w = limb.w + ((limb.wb or limb.w) - limb.w) * t
			if x + w < panel.x0 - C.margin or x - w > panel.x1 + C.margin then
				continue
			end
			local r = limb.r + ((limb.rb or limb.r) - limb.r) * t
			local k = kTop + (kBottom - kTop) * t
			local cy, cz = ay + span * t, limb.az + dz * t
			for _, edge in EDGES do
				-- edge 1 is the limb's front (a leg's -Z), -1 its back, whichever way it swings
				local d = if edge == 1 then r else k
				local y, z = cy + edge * d * ey, cz + edge * d * ez
				if y > top or y < bottom then
					continue
				end
				local dy = panel.y - y
				if front then
					-- the face must stay in front of the limb: face - dy * tan(pitch) <= z - margin
					limit = math.max(limit, math.atan2(face - z + C.margin, dy))
				else
					-- behind it: face + dy * tan(-pitch) >= z + margin
					limit = math.min(limit, -math.atan2(z + C.margin - face, dy))
				end
			end
		end
	end
	return limit
end

-- The pitch limit that keeps the panel off every limb (Config.Cloth.margin): a front panel needs pitch >= the bound
-- (it swings forward, out of the way of a thigh coming up), a back panel pitch <= the bound (a cape stops at the
-- calves and the back instead of passing through them). No limb under the panel = no limit (the widest swing).
-- `k`: the panel is segment k of a folded one (ClothSway.most); a limb pushes it out by at most ClothSway.widest.
function ClothSway.bound(side: string, panel: Panel, limbs: { Limb }, k: number?): number
	local widest = ClothSway.widest(k)
	return math.clamp(need(side, panel, limbs, ClothSway.most(k)), -widest, widest)
end

-- The pitch a panel takes: its spring value, kept off the limbs by `bound`.
function ClothSway.keep(side: string, pitch: number, bound: number): number
	if side == "front" then
		return math.max(pitch, bound)
	end
	return math.min(pitch, bound)
end

-- Owner 2026-12-08/09 (capes and tabards "like boards"): a long panel is cut at its folds (Data/ClassKits.SWAY folds,
-- tools/kits/fold_parts.py) into segments; the first hangs from the hinge, each other one from its fold (y, z in the
-- part's frame, where the segment above ends). Its hem and face are measured from that pivot, as a panel's from its
-- hinge.
export type Seg = Panel

-- Where segment `k`'s pivot is once the segments above it turned to their pitches `angles` (in the part's frame): each
-- turns about its own pivot by its pitch less the pitch of the one above it (a chain; Controllers/ClothController
-- builds the same turns as CFrames).
function ClothSway.pivot(segs: { Seg }, angles: { number }, k: number): (number, number)
	local y, z = segs[k].y, segs[k].z
	for j = k - 1, 1, -1 do
		local a = angles[j] - (if j > 1 then angles[j - 1] else 0)
		local py, pz = segs[j].y, segs[j].z
		local dy, dz = y - py, z - pz
		local c, s = math.cos(a), math.sin(a)
		y, z = py + dy * c - dz * s, pz + dy * s + dz * c
	end
	return y, z
end

local BISECT = 8

-- The pitch of every segment of a panel (segs[1] hangs from the hinge), from the top: its spring pitch `pitches[k]`
-- (within ClothSway.most) kept off the limbs from where the segments above left its pivot, and at least `floors[k]`
-- out (a cape over a back tabard). A segment that cannot clear a limb within its widest push (a heel kicked back into
-- a cape's lower half, right under its fold) swings the segments above it out, the nearest first, just far enough: the
-- cape then bends from the shoulders round the leg, as the one-piece cape did.
function ClothSway.chain(
	side: string,
	segs: { Seg },
	limbs: { Limb },
	pitches: { number },
	floors: { [number]: number }?
): { number }
	local n = #segs
	local out = if side == "front" then 1 else -1
	local angles = table.create(n, 0)
	local least: { [number]: number } = {}
	local pushed: { [number]: boolean } = {}
	local function at(k: number): Panel
		local y, z = ClothSway.pivot(segs, angles, k)
		local seg = segs[k]
		return { y = y, z = z, hem = seg.hem, inner = seg.inner, x0 = seg.x0, x1 = seg.x1 }
	end
	local function clears(k: number): boolean
		return need(side, at(k), limbs, ClothSway.most(k - 1)) * out <= ClothSway.widest(k - 1) + 1e-3
	end
	local k, steps = 1, 0
	while k <= n and steps < 4 * n do
		steps += 1
		local most, push = ClothSway.most(k - 1), ClothSway.widest(k - 1)
		local raw = need(side, at(k), limbs, most)
		local b = math.clamp(raw, -push, push)
		local floor = floors and floors[k]
		if floor then
			b = ClothSway.keep(side, b, floor)
		end
		local l = least[k]
		if l then
			b = ClothSway.keep(side, b, l)
		end
		local spring = math.clamp(pitches[k] or 0, -most, most)
		angles[k] = math.clamp(ClothSway.keep(side, spring, b), -push, push)
		if raw * out > push + 1e-3 and k > 1 and not pushed[k] then
			pushed[k] = true
			local j = k - 1
			while j >= 1 do
				local widest = ClothSway.widest(j - 1) * out
				local was = angles[j]
				angles[j] = widest
				if clears(k) then
					local lo, hi = was, widest
					for _ = 1, BISECT do
						local mid = (lo + hi) / 2
						angles[j] = mid
						if clears(k) then
							hi = mid
						else
							lo = mid
						end
					end
					angles[j] = hi
					least[j] = hi
					break
				end
				least[j] = widest -- even at its widest it is not enough: the one above helps too
				j -= 1
			end
			k = math.max(j, 1)
		else
			k += 1
		end
	end
	return angles
end

return ClothSway
