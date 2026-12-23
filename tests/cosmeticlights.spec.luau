--!strict
-- Worn lights (2026-12-22, docs/zespol/postac/DODATKI.md §4): the data's shape and budget, the one function that moves the
-- pieces in the game and in the preview (Logic/LightMotion), the limit of the lights a player carries
-- (Logic/WornLights), the slot next to the aura, old saves, and that nothing hidden can be bought.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local Config = require("../src/shared/Config")
local CosmeticLights = require("../src/shared/Data/CosmeticLights")
local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local LightMotion = require("../src/shared/Logic/LightMotion")
local Premium = require("../src/shared/Logic/Premium")
local Test = require("./Test")
local VfxTextures = require("../src/shared/Data/VfxTextures")
local WeeklyOffer = require("../src/shared/Logic/WeeklyOffer")
local WornLights = require("../src/shared/Logic/WornLights")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SHAPES = { ball = true, block = true, cylinder = true }
local MATERIALS =
	{ Neon = true, Glass = true, Ice = true, Metal = true, Slate = true, SmoothPlastic = true, Wood = true }
local HEX = "^#%x%x%x%x%x%x$"
local STEP = 1 / 60

local function near(a: number, b: number, eps: number?): boolean
	return math.abs(a - b) <= (eps or 1e-6)
end

describe("CosmeticLights data", function()
	it("every light cosmetic has its pieces and every light its cosmetic", function()
		for id in CosmeticLights.list do
			local def = Cosmetics.get(id)
			expect({ id, def and def.kind }).toEqual({ id, "light" })
		end
		for _, def in Cosmetics.list do
			if def.kind == "light" then
				expect({ def.id, CosmeticLights.get(def.id) ~= nil }).toEqual({ def.id, true })
			end
		end
	end)

	it("pieces are a model or plain parts within the budget, with one light in its limits", function()
		for id, light in CosmeticLights.list do
			expect({ id, #light.pieces >= 1 and #light.pieces <= CosmeticLights.MAX_PIECES }).toEqual({ id, true })
			for _, piece in light.pieces do
				local parts = piece.parts or {}
				expect({ id, piece.model ~= nil or #parts > 0, #parts <= CosmeticLights.MAX_PARTS }).toEqual({
					id,
					true,
					true,
				})
				for _, part in parts do
					expect({ id, SHAPES[part.shape], MATERIALS[part.material], #part.size }).toEqual({
						id,
						true,
						true,
						3,
					})
					expect({ id, string.match(part.color, HEX) ~= nil }).toEqual({ id, true })
				end
				local tails, halos = piece.tails or {}, piece.halos or {}
				expect({ id, #tails <= CosmeticLights.MAX_TAILS, #halos <= CosmeticLights.MAX_HALOS }).toEqual({
					id,
					true,
					true,
				})
				for _, tail in tails do
					expect({ id, (VfxTextures.get(tail.texture) :: any).kind }).toEqual({ id, "trail" })
				end
				for _, halo in halos do
					-- one image, not a flipbook: a BillboardGui and a decal show the whole file
					local texture = VfxTextures.get(halo.texture)
					expect({ id, texture ~= nil and texture.grid == nil and texture.id ~= "" }).toEqual({ id, true })
				end
				local beat = piece.motion.beat
				if beat then
					expect({ id, beat.hold + (beat.catchUp or 0) < beat.every, (beat.turn or 0) < (beat.of or 1) }).toEqual({
						id,
						true,
						true,
					})
				end
				expect({ id, piece.motion.period > 0 }).toEqual({ id, true })
				expect({ id, piece.flame == nil or #piece.flame == 3 }).toEqual({ id, true })
			end
			for _, layer in light.layers or {} do
				expect({ id, VfxTextures.get(layer.texture) ~= nil }).toEqual({ id, true })
			end
			expect({ id, #(light.layers or {}) <= 1 }).toEqual({ id, true })
			if light.layersOn then
				expect({ id, light.pieces[light.layersOn] ~= nil }).toEqual({ id, true })
			end
			local lamp = light.light
			if lamp then
				expect({
					id,
					lamp.brightness <= CosmeticLights.MAX_BRIGHTNESS,
					lamp.range <= CosmeticLights.MAX_RANGE,
					lamp.on == nil or light.pieces[lamp.on] ~= nil,
				}).toEqual({ id, true, true, true })
			end
		end
	end)

	it("Neon parts of a player stay in the limit, whatever the number of pieces", function()
		for id, light in CosmeticLights.list do
			local neon = 0
			for _, piece in light.pieces do
				for _, part in piece.parts or {} do
					neon += if part.material == "Neon" then 1 else 0
				end
			end
			expect({ id, neon <= CosmeticLights.MAX_NEON }).toEqual({ id, true })
		end
	end)

	it("a wisp: the warm ember the brightest, no shell round it, a dark soft edge behind, a visible flare", function()
		local light = CosmeticLights.get("light_ogniki") :: any
		local function luminance(hex: string): number
			local n = tonumber(string.sub(hex, 2), 16) :: number
			return (
				0.299 * bit32.rshift(n, 16)
				+ 0.587 * bit32.band(bit32.rshift(n, 8), 255)
				+ 0.114 * bit32.band(n, 255)
			) / 255
		end
		for _, piece in light.pieces do
			local ember = piece.parts[1]
			for i, part in piece.parts do
				expect(part.material).toBe("Neon") -- Glass takes highlights and hides what is behind it
				if i > 1 then
					-- see-through and duller than the ember, but lighter than the grass of a day (0.57): one drop in grey too
					expect(luminance(part.color) < luminance(ember.color) - 0.05).toBe(true)
					expect(luminance(part.color) > 0.6).toBe(true)
					expect((part.alpha or 0) >= 0.3).toBe(true)
				end
				expect(part.size[1] < 1.5 * ember.size[1]).toBe(true) -- a wider ball reads as a hard shell
			end
			local edge = piece.halos[1]
			for _, halo in piece.halos do
				if luminance(halo.color) < luminance(edge.color) then
					edge = halo
				end
			end
			expect(edge.toward < 0 and luminance(edge.color) < 0.35).toBe(true)
			expect(ember.glow >= 0.5).toBe(true)
			local grown = false
			for _, halo in piece.halos do
				local size, alpha = LightMotion.halo(halo.size, halo.alpha, halo.flare, halo.flash, 1)
				expect(size > halo.size and alpha < halo.alpha).toBe(true)
				grown = grown or size >= 1.5 * halo.size
			end
			expect(grown).toBe(true)
		end
		-- the PointLight in a wisp, never inside the body
		expect(light.light.on ~= nil).toBe(true)
	end)

	it("the wisps need no model, the lantern does", function()
		expect(CosmeticLights.models(CosmeticLights.get("light_ogniki") :: any)).toEqual({})
		expect(CosmeticLights.models(CosmeticLights.get("light_latarnia") :: any)).toEqual({ "light_latarnia" })
	end)
end)

describe("Pieces of one thing (postac.swiatlo_now, swiatlo_sfera)", function()
	it("the bells never part from the moon they hang on", function()
		local pieces = (CosmeticLights.get("light_now") :: any).pieces
		local moon, bells = pieces[1].motion, pieces[2].motion
		for _, key in { "at", "bob", "bobPeriod", "follow", "inward" } do
			expect({ key, bells[key] }).toEqual({ key, moon[key] })
		end
	end)

	it("the sphere's three rings lie in one plane at the top of every flare", function()
		local pieces = (CosmeticLights.get("light_sfera") :: any).pieces
		for _, t in { 0.6, 5.6, 10.6 } do
			expect(near(LightMotion.glow(pieces[4].motion, t), 1, 0.05)).toBe(true)
			for i = 1, 3 do
				local turn = math.deg((select(6, LightMotion.at(pieces[i].motion, t))))
				expect({ i, t, near(math.abs(turn), 180, 1) }).toEqual({ i, t, true }) -- either way: the same plane
			end
		end
	end)
end)

describe("LightMotion", function()
	it("never jumps: every piece moves and turns smoothly, through its beats too", function()
		for id, light in CosmeticLights.list do
			for i, piece in light.pieces do
				local m = piece.motion
				local px, py, pz = LightMotion.at(m, 0)
				local g = LightMotion.glow(m, 0)
				local fastest, flash = 0, 0
				for t = STEP, 60, STEP do
					local x, y, z = LightMotion.at(m, t)
					fastest = math.max(fastest, math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + (z - pz) ^ 2) / STEP)
					px, py, pz = x, y, z
					local now = LightMotion.glow(m, t)
					flash = math.max(flash, math.abs(now - g))
					g = now
				end
				expect({ id, i, fastest < 6, flash < 0.1 }).toEqual({ id, i, true, true })
			end
		end
	end)

	it("an orbit keeps its radius, goes its way round and is back on its place after a beat", function()
		local m: LightMotion.Motion = {
			kind = "orbit",
			radius = 2,
			period = 8,
			beat = { every = 5, hold = 1, catchUp = 1.5, glow = 1 },
		}
		for t = 0, 20, 0.25 do
			local x, _, z = LightMotion.at(m, t)
			expect(near(math.sqrt(x * x + z * z), 2)).toBe(true)
		end
		-- standing in the hold
		local x1, _, z1 = LightMotion.at(m, 5.4)
		local x2, _, z2 = LightMotion.at(m, 5.9)
		expect(near(x1, x2) and near(z1, z2)).toBe(true)
		expect(near(LightMotion.glow(m, 5.5), 1)).toBe(true)
		-- caught up: where it would be without the beat
		local even = table.clone(m) :: any
		even.beat = nil
		local a, _, b = LightMotion.at(m, 8)
		local c, _, d = LightMotion.at(even, 8)
		expect(near(a, c) and near(b, d)).toBe(true)
		-- the other way round mirrors it
		even.dir = -1
		local e, _, f = LightMotion.at(even, 1)
		even.dir = 1
		local g, _, h = LightMotion.at(even, 1)
		expect(near(e, g) and near(f, -h)).toBe(true)
	end)

	it("one wisp of three flares at a time", function()
		local pieces = (CosmeticLights.get("light_ogniki") :: any).pieces
		local seen = { 0, 0, 0 }
		for t = 0, 15 - STEP, STEP do
			local lit = 0
			for i, piece in pieces do
				if LightMotion.glow(piece.motion, t) > 0.01 then
					lit += 1
					seen[i] = math.max(seen[i], LightMotion.glow(piece.motion, t))
				end
			end
			expect(lit <= 1).toBe(true)
		end
		for _, best in seen do
			expect(best > 0.95).toBe(true)
		end
	end)

	it("no wisp passes before the face or into the body", function()
		for i, piece in (CosmeticLights.get("light_ogniki") :: any).pieces do
			for t = 0, 120, 0.05 do
				local x, y, z = LightMotion.at(piece.motion, t)
				expect({ i, z >= 0 or y <= 0.5 }).toEqual({ i, true }) -- with its tip under the chin (0.94)
				expect({ i, math.sqrt(x * x + z * z) >= 1.9 }).toEqual({ i, true })
				expect({ i, y > -2.6 }).toEqual({ i, true }) -- over the ground
			end
		end
	end)

	it("no two wisps hang level side by side like a pair of eyes", function()
		local pieces = (CosmeticLights.get("light_ogniki") :: any).pieces
		for t = 0, 120, 0.1 do
			for i = 1, 3 do
				for j = i + 1, 3 do
					local _, a = LightMotion.at(pieces[i].motion, t)
					local _, b = LightMotion.at(pieces[j].motion, t)
					expect({ i, j, math.abs(a - b) > 0.45 }).toEqual({ i, j, true })
				end
			end
		end
	end)

	it("a ribbon along the camera's axis is gone, one across it whole", function()
		local function at(deg: number): number
			return LightMotion.across(math.sin(math.rad(deg)), 0, math.cos(math.rad(deg)), 0, 0, 30)
		end
		expect({ at(0), at(19), at(161), at(180) }).toEqual({ 0, 0, 0, 0 })
		expect({ at(41), at(90), at(139) }).toEqual({ 1, 1, 1 })
		expect(at(30) > 0.4 and at(30) < 0.6).toBe(true)
		expect(LightMotion.across(0, 0, 0, 1, 0, 0)).toBe(0)
	end)

	it("a ribbon that breaks off the flame's line is gone, and so is one that hardly moves", function()
		local function bent(deg: number, long: number): number
			local a = math.rad(deg)
			return LightMotion.straight(0, 0, 1, math.sin(a) * long, 0, -math.cos(a) * long)
		end
		expect({ bent(0, 0.5), bent(15, 0.5), bent(25, 0.5), bent(90, 0.5), bent(180, 0.5) }).toEqual({ 1, 1, 0, 0, 0 })
		expect({ bent(0, 0), bent(0, 0.2) }).toEqual({ 0, 0 })
	end)

	-- A character that runs as `run` says (studs per second in its frame at a time), wisp `piece` as the controller moves
	-- it, frame by frame: the angle between the flame and the last half stud of the line its ribbon draws, how much of the
	-- ribbon shows, and how far the flame turned since the last frame.
	local function fly(piece: any, from: number, long: number, run: (number) -> (number, number)): { { number } }
		local m, up = piece.motion, piece.tails[1].up
		local out, path = {}, {}
		local fx, fz = run(0)
		local sx, sz, rx, rz, shown = fx, fz, 0, 0, 1
		local lx, ly, lz
		local px, py, pz
		for u = 0, long, STEP do
			local vx, vz = run(u)
			fx, fz, sx, sz = LightMotion.settle(fx, fz, sx, sz, vx, vz, STEP)
			rx, rz = rx + vx * STEP, rz + vz * STEP
			local x, y, z, ax, ay, az = LightMotion.tip(m, from + u, up, fx, fz)
			x, z = x + rx, z + rz
			table.insert(path, { x, y, z })
			local old = path[1]
			for k = #path, 1, -1 do
				old = path[k]
				if math.sqrt((old[1] - x) ^ 2 + (old[2] - y) ^ 2 + (old[3] - z) ^ 2) > 0.5 then
					break
				end
			end
			local function angle(bx: number, by: number, bz: number): number
				local size = math.sqrt(bx * bx + by * by + bz * bz)
				return if size < 1e-3
					then 0
					else math.deg(math.acos(math.clamp((ax * bx + ay * by + az * bz) / size, -1, 1)))
			end
			px, py, pz = LightMotion.rope(x, y, z, px or x, py or y, pz or z)
			if lx then
				local want = LightMotion.straight(ax, ay, az, x - px, y - py, z - pz)
				shown = LightMotion.show(shown, want, STEP)
				table.insert(out, { angle(old[1] - x, old[2] - y, old[3] - z), shown, angle(lx, ly, lz), u, ay })
			end
			lx, ly, lz = ax, ay, az
		end
		return out
	end
	-- the wisp's own beat, the bend it leaves behind included
	local function inBeat(piece: any, t: number): boolean
		local beat = piece.motion.beat
		local since = (t - beat.turn * beat.every) % (beat.every * beat.of)
		return since < beat.hold + beat.catchUp + 0.7
	end

	it(
		"a runner's flames and ribbons are one line: forwards, sideways, back and on the slant, at a walker's pace and over",
		function()
			for i, piece in (CosmeticLights.get("light_ogniki") :: any).pieces do
				for deg = 0, 315, 45 do
					for _, speed in { 14, 16, 22 } do
						local vx, vz = speed * math.sin(math.rad(deg)), -speed * math.cos(math.rad(deg))
						local worst, least = 0, 1
						for _, f in
							fly(piece, 0, 15, function()
								return vx, vz
							end)
						do
							if f[4] > 0.5 then
								worst, least = math.max(worst, f[1]), math.min(least, f[2])
							end
						end
						-- through the beats too: a wisp that flares on the run lies like the others
						expect({ i, deg, speed, worst <= 10, least > 0.95 }).toEqual({ i, deg, speed, true, true })
					end
				end
			end
		end
	)

	it(
		"round a standing character the ribbon goes on in the flame's line, and the beat burns upright without it",
		function()
			for i, piece in (CosmeticLights.get("light_ogniki") :: any).pieces do
				local worst, least, top = 0, 1, 1
				for _, f in
					fly(piece, 0, 45, function()
						return 0, 0
					end)
				do
					if f[4] > 1 and not inBeat(piece, f[4]) then
						worst, least = math.max(worst, f[1]), math.min(least, f[2])
					elseif LightMotion.glow(piece.motion, f[4]) > 0.9 then
						top = math.min(top, f[5])
						expect({ i, f[2] < 0.15 }).toEqual({ i, true })
					end
				end
				expect({ i, worst <= 15, least > 0.8, top > 0.9 }).toEqual({ i, true, true, true })
			end
		end
	)

	it("a flame is not seen end-on from the level of the character, and stands up for it softly", function()
		for i, piece in (CosmeticLights.get("light_ogniki") :: any).pieces do
			for deg = 0, 330, 30 do
				local ex, ez = 30 * math.sin(math.rad(deg)), 30 * math.cos(math.rad(deg))
				local lx, ly, lz
				local on, all = 0, 0
				for t = 0, 15, STEP do
					local x, y, z, ax, ay, az = LightMotion.tip(piece.motion, t, 0, 0, 0, ex, 2, ez)
					local dx, dy, dz = ex - x, 2 - y, ez - z
					local cos = math.abs(ax * dx + ay * dy + az * dz) / math.sqrt(dx * dx + dy * dy + dz * dz)
					all += 1
					on += if cos > math.cos(math.rad(20)) then 1 else 0
					if lx then
						local turn = math.deg(math.acos(math.min(1, ax * lx + ay * ly + az * lz)))
						expect({ i, deg, t, turn <= 17 }).toEqual({ i, deg, t, true })
					end
					lx, ly, lz = ax, ay, az
				end
				expect({ i, deg, on / all < 0.05 }).toEqual({ i, deg, true })
			end
		end
	end)

	it("a start and a stop swing the flame over without a throw, and no broken ribbon shows meanwhile", function()
		for i, piece in (CosmeticLights.get("light_ogniki") :: any).pieces do
			for deg = 0, 315, 45 do
				for from = 0, 14, 2 do
					local vx, vz = 16 * math.sin(math.rad(deg)), -16 * math.cos(math.rad(deg))
					for _, f in
						fly(piece, from, 3, function(u: number)
							if u >= 0.5 and u < 1.75 then
								return vx, vz
							end
							return 0, 0
						end)
					do
						local since = if f[4] >= 1.75 then f[4] - 1.75 else f[4] - 0.5
						local still = f[4] >= 1.75 and not inBeat(piece, from + f[4])
						local seen = {
							f[3] <= 17, -- at most this many degrees in a frame
							since < 0.25 or f[1] <= 30 or f[2] < 0.5, -- a broken ribbon goes in a quarter of a second
							since < 0.45 or f[4] >= 1.75 or f[1] <= 15, -- and a runner's is one line again
							since < 1 or not still or f[1] <= 15,
						}
						expect({ i, deg, from, f[4], seen }).toEqual({ i, deg, from, f[4], { true, true, true, true } })
					end
				end
			end
		end
	end)

	it("a run never pushes the lantern far into the body, and trails it as before the other ways", function()
		local lantern = table.clone((CosmeticLights.get("light_latarnia") :: any).pieces[1].motion)
		lantern.bob, lantern.angle = 0, 0
		expect(lantern.inward <= 0.25 and lantern.inwardTilt <= 12).toBe(true)
		local free = table.clone(lantern)
		free.inward, free.inwardTilt = nil, nil
		local x0, _, z0, pitch0, _, roll0 = LightMotion.at(lantern, 0)
		for deg = 0, 350, 10 do
			local vx = math.cos(math.rad(deg)) * LightMotion.RUN
			local vz = math.sin(math.rad(deg)) * LightMotion.RUN
			local x, _, z, pitch, _, roll = LightMotion.at(lantern, 0, vx, vz)
			-- it hangs at -x, +z: towards the body is +x and -z
			local ix, iz = math.max(0, x - x0), math.max(0, z0 - z)
			expect({ deg, math.sqrt(ix * ix + iz * iz) <= lantern.inward + 1e-6 }).toEqual({ deg, true })
			if vx >= 0 and vz <= 0 then
				local fx, _, fz, fp, _, fr = LightMotion.at(free, 0, vx, vz)
				expect(near(x, fx) and near(z, fz) and near(pitch, fp) and near(roll, fr)).toBe(true)
			elseif vx <= 0 and vz >= 0 then
				local lean = math.sqrt((pitch - pitch0) ^ 2 + (roll - roll0) ^ 2)
				expect(math.deg(lean) <= lantern.inwardTilt + 1e-6).toBe(true)
			end
		end
	end)

	it("the preview's streaks reach back along the way of a flying piece and vanish when it stands", function()
		local piece = (CosmeticLights.get("light_ogniki") :: any).pieces[1]
		local last = 0
		for k, tail in piece.tails do
			local px, py, pz, ux, uy, uz = LightMotion.tip(piece.motion, 4, tail.up)
			local ax, ay, az, bx, by, bz, shown = LightMotion.streak(piece.motion, tail.life, 4, k, tail.up)
			expect({ ax, ay, az }).toEqual({ px, py, pz })
			local long = math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2 + (az - bz) ^ 2)
			expect(long > last and long < tail.most and shown == 1).toBe(true)
			-- in the flame's line
			local bend = math.deg(math.acos(((bx - ax) * ux + (by - ay) * uy + (bz - az) * uz) / long))
			expect(bend <= 15).toBe(true)
			last = long
		end
		local still: LightMotion.Motion = { kind = "hover", at = { 0, 0, 0 }, period = 4 }
		expect((select(7, LightMotion.streak(still, 1, 4, 1)))).toBe(0)
	end)

	it("follow and tilt: left behind by a run forwards, no farther than a full run", function()
		local hover: LightMotion.Motion = { kind = "hover", at = { 1, 2, 3 }, period = 4, follow = 0.8, tilt = 20 }
		local _, _, z0 = LightMotion.at(hover, 0)
		local _, _, z1, pitch = LightMotion.at(hover, 0, 0, -LightMotion.RUN)
		local _, _, z2 = LightMotion.at(hover, 0, 0, -5 * LightMotion.RUN)
		expect(near(z1 - z0, 0.8) and near(z2, z1)).toBe(true)
		expect(pitch > 0).toBe(true) -- the tip leans back (+z)
	end)

	it("a hanging piece keeps its length and trails with its lower end", function()
		local swing: LightMotion.Motion =
			{ kind = "swing", at = { -1, 3, 1 }, period = 3, angle = 12, drop = 0.8, tilt = 25, yaw = 40 }
		for t = 0, 12, 0.1 do
			local x, y, z = LightMotion.at(swing, t, 6, -10)
			expect(near(math.sqrt((x + 1) ^ 2 + (y - 3) ^ 2 + (z - 1) ^ 2), 0.8, 1e-6)).toBe(true)
			expect(y < 3).toBe(true)
		end
		swing.angle = 0
		local x, _, z = LightMotion.at(swing, 0, 0, -LightMotion.RUN)
		expect(z > 1.2 and near(x, -1, 0.06)).toBe(true)
	end)

	it("candles in a row ripple one after another (hover with phases)", function()
		local tops = {}
		for i = 0, 4 do
			local m: LightMotion.Motion = { kind = "hover", at = { 0, 0, 0 }, period = 5, phase = -i * 0.12, bob = 0.2 }
			local best, at = -1, 0
			for t = 0, 4.99, 0.01 do
				local _, y = LightMotion.at(m, t)
				if y > best then
					best, at = y, t
				end
			end
			tops[i + 1] = at
		end
		for i = 2, 5 do
			expect(tops[i] > tops[i - 1]).toBe(true)
		end
	end)
end)

-- Util/LightLook on Lune's own instances: it asks the engine only for ReplicatedStorage and the enums.
local function lightLook(): any
	local source = fs.readFile("src/shared/Util/LightLook.luau")
	local known: { [string]: any } = {
		["../Data/CosmeticLights"] = CosmeticLights,
		["../Data/VfxTextures"] = VfxTextures,
		["../Logic/LightMotion"] = LightMotion,
	}
	return luau.load(source, {
		debugName = "LightLook",
		environment = {
			game = {
				GetService = function(): any
					return nil
				end,
			},
			require = function(path: string): any
				return known[path] or {}
			end,
			typeof = typeof,
			Instance = roblox.Instance,
			Vector3 = roblox.Vector3,
			UDim2 = roblox.UDim2,
		},
	})()
end

describe("LightLook: the light in the flame of a piece", function()
	it("sits at the flame's place under the hook and flares with the beat like one on the piece", function()
		local LightLook = lightLook()
		local light = CosmeticLights.get("light_latarnia") :: any
		local lamp = light.light
		local flame = light.pieces[lamp.on].flame
		expect(flame).toEqual({ 0, -0.59, 0 })
		expect(light.layersOn).toBe(lamp.on) -- the sparks come from the same place
		local centre = roblox.Instance.new("Part") :: any
		local source = LightLook.source(centre, flame)
		expect(source.ClassName).toBe("Attachment")
		expect(near(source.Position.Y, -0.59, 1e-5) and source.Position.X == 0 and source.Position.Z == 0).toBe(true)
		LightLook.source(centre, flame) -- the sparks' turn: the same attachment
		expect(#centre:GetChildren()).toBe(1)
		expect(LightLook.source(centre, nil) == centre).toBe(true)
		local here, there = roblox.Instance.new("PointLight") :: any, roblox.Instance.new("PointLight") :: any
		here.Parent, there.Parent = centre, source
		for _, item in { here, there } do
			item:SetAttribute("GlowBright", lamp.brightness)
		end
		for _, amount in { 0, 1, -0.6 } do
			LightLook.glow(centre, amount)
			local want = lamp.brightness * (1 + 0.5 * amount)
			expect(near(there.Brightness, want, 1e-5) and near(here.Brightness, want, 1e-5)).toBe(true)
		end
	end)
end)

describe("WornLights", function()
	it("at most two, the worn light first and the pet last; one on a weak device", function()
		local slots = { "pet", "weapon", "aura", "outfit", "light" }
		expect(WornLights.pick(slots, Config.WornLights.max)).toEqual({ false, false, false, true, true })
		expect(WornLights.pick(slots, Config.WornLights.maxLow)).toEqual({ false, false, false, false, true })
		expect(WornLights.pick({ "pet", "aura" }, 2)).toEqual({ true, true })
		expect(WornLights.pick({ "outfit", "outfit", "light" }, 2)).toEqual({ true, false, true })
		expect(WornLights.pick({ "?", "pet", "weapon" }, 2)).toEqual({ false, true, true })
		expect(WornLights.pick({}, 2)).toEqual({})
	end)
end)

describe("Worn light: slot, saves, sale", function()
	local owned = { light_ogniki = true, aura_gold = true }

	it("is worn with the aura, only by its owner, and goes into a saved look", function()
		expect(table.find(CosmeticRules.SLOT_KINDS, "light") ~= nil).toBe(true)
		expect({ Premium.canEquip("light", "light_ogniki", owned) }).toEqual({ true, nil })
		expect({ Premium.canEquip("light", "light_ogniki", {}) }).toEqual({ false, "premium.error.notOwned" })
		expect({ Premium.canEquip("aura", "light_ogniki", owned) }).toEqual({ false, "error.badRequest" })
		expect({ Premium.canEquip("light", "aura_gold", owned) }).toEqual({ false, "error.badRequest" })
		expect({ Premium.canEquip("light", nil, {}) }).toEqual({ true, nil })
		local worn = { aura = "aura_gold", light = "light_ogniki" }
		local look = Premium.snapshotOutfit({ equipped = worn }, {})
		expect((Premium.outfitLooks(look, owned, {}))).toEqual(worn)
		expect((Premium.outfitLooks(look, { aura_gold = true }, {}))).toEqual({ aura = "aura_gold" })
	end)

	it("an old save without the slot loads as it was (no schema step) and keeps a light put on later", function()
		local old: any = AccountSchema.accountTemplate()
		old.schema = AccountSchema.CURRENT - 1
		old.cosmetics.owned = { aura_gold = true }
		old.cosmetics.equipped = { aura = "aura_gold", trail = "trail_spark" }
		AccountSchema.migrate(old)
		expect(old.cosmetics.equipped).toEqual({ aura = "aura_gold", trail = "trail_spark" })
		expect(old.cosmetics.equipped.light).toBeNil()
		old.cosmetics.equipped.light = "light_ogniki"
		AccountSchema.migrate(old)
		expect(old.cosmetics.equipped.light).toBe("light_ogniki")
		expect(old.cosmetics.equipped.aura).toBe("aura_gold")
	end)

	it("a hidden cosmetic is never sold and never in the offer of the week", function()
		for _, def in Cosmetics.list do
			if def.hidden == true then
				expect({ def.id, Premium.canBuyCosmetic(def.id, {}, 1e9) }).toEqual({
					def.id,
					false,
					"premium.error.notForSale",
				})
			end
		end
		local base = { id = "x", kind = "light", nameKey = "x", price = 500, weekly = true }
		local held = table.clone(base) :: any
		held.id, held.hidden = "y", true
		expect(WeeklyOffer.pool({ base :: any, held })).toEqual({ "x" })
	end)

	it(
		"a light that needs a model stays out of the offer of the week and the wiki together, until its import",
		function()
			for id, light in CosmeticLights.list do
				local def = Cosmetics.get(id) :: any
				if #CosmeticLights.models(light) == 0 then
					expect({ id, def.weekly }).toEqual({ id, true })
				else
					expect({ id, def.weekly ~= true }).toEqual({ id, def.wiki == false })
				end
			end
		end
	)
end)

return nil
