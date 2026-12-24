--!strict
-- The trails with a shape of their own (Data/CosmeticStyles `walk`, Logic/TrailWalk, Logic/TrailPieces, 2026-12-23): the
-- old particles until the textures are uploaded, the steps left and right on the ground and nowhere else, sparks that
-- bounce, and the budget of a phone (docs/zespol/postac/DODATKI.md, part 2).

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local TrailPieces = require("../src/shared/Logic/TrailPieces")
local TrailWalk = require("../src/shared/Logic/TrailWalk")
local VfxTextures = require("../src/shared/Data/VfxTextures")

local describe, it, expect = Test.describe, Test.it, Test.expect

local KNEE = 1.35 -- studs over the ground (body B)

local function flat(): (number?, number?, number?, number?)
	return 0, 0, 1, 0
end

local function walks(): { { id: string, walk: TrailWalk.Walk } }
	local out = {}
	for id, style in CosmeticStyles.list do
		if style.walk then
			table.insert(out, { id = id, walk = style.walk })
		end
	end
	table.sort(out, function(a, b)
		return a.id < b.id
	end)
	return out
end

-- Runs `seconds` at `speed`, calling `each` a frame.
local function run(
	walk: TrailWalk.Walk,
	speed: number,
	seconds: number,
	low: boolean,
	each: (state: TrailWalk.State, came: { TrailWalk.Step }, paths: { TrailPieces.Path }) -> ()
)
	local state = TrailWalk.new(walk, 3, low)
	local paths = {}
	local z = 0
	for _ = 1, seconds * 60 do
		z -= speed / 60
		local came = TrailWalk.advance(state, 1 / 60, 0, z, 0, -speed, flat)
		TrailPieces.track(state, paths, 0, 0, z, 0, -1)
		each(state, came, paths)
	end
end

describe("TrailWalk", function()
	it("seven trails have one, drawn only once their textures are in the game", function()
		local ids = {}
		for _, entry in walks() do
			table.insert(ids, entry.id)
			expect((Cosmetics.get(entry.id) :: any).kind).toBe("trail")
			local style = CosmeticStyles.list[entry.id]
			expect(#style.layers >= 2).toBe(true) -- the look until then
			expect(CosmeticStyles.walkOf(style, function()
				return false
			end)).toBe(nil)
			expect(CosmeticStyles.walkOf(style, function()
				return true
			end)).toBe(entry.walk)
			expect(#entry.walk.needs >= 1).toBe(true)
		end
		expect(ids).toEqual({
			"trail_mist",
			"trail_s1_aurora",
			"trail_s1_snowdrift",
			"trail_s2_aurora",
			"trail_s2_pawprints",
			"trail_spark",
			"trail_vip_thaw",
		})
	end)

	it("every texture it draws is known, and one that waits for its upload is in `needs`", function()
		for _, entry in walks() do
			local walk = entry.walk
			local used: { string } = {}
			for _, l in walk.layers do
				table.insert(used, l.texture)
			end
			for _, burst in walk.bursts do
				table.insert(used, burst.layer.texture)
			end
			for _, mark in walk.marks do
				table.insert(used, mark.texture)
			end
			for _, stand in walk.stands do
				table.insert(used, stand.texture)
			end
			for _, band in walk.bands do
				table.insert(used, band.texture)
			end
			if walk.sparks then
				table.insert(used, walk.sparks.texture)
			end
			for _, curtain in walk.curtains do
				table.insert(used, curtain.texture)
			end
			if walk.links then
				table.insert(used, walk.links.line.texture)
				if walk.links.veil then
					table.insert(used, walk.links.veil.texture)
				end
			end
			for _, key in used do
				local texture = VfxTextures.get(key)
				expect({ entry.id, key, texture ~= nil }).toEqual({ entry.id, key, true })
				if (texture :: any).id == "" then
					expect({ entry.id, key, table.find(walk.needs, key) ~= nil }).toEqual({ entry.id, key, true })
				end
			end
		end
	end)

	it("no colour of it reads as blood", function()
		local function look(value: any, where: string)
			if type(value) == "table" then
				for _, v in value do
					look(v, where)
				end
			elseif type(value) == "string" and string.match(value, "^#%x%x%x%x%x%x$") then
				local r = tonumber(string.sub(value, 2, 3), 16) :: number
				local g = tonumber(string.sub(value, 4, 5), 16) :: number
				local b = tonumber(string.sub(value, 6, 7), 16) :: number
				expect({ where, value, r > 1.6 * g and r > 1.6 * b and math.max(r, g, b) < 204 }).toEqual({
					where,
					value,
					false,
				})
			end
		end
		for _, entry in walks() do
			look(entry.walk, entry.id)
		end
	end)

	it("the feet come down in turn, a stride apart, and nothing without ground, on a wall or standing", function()
		local walk = (CosmeticStyles.list.trail_s2_pawprints :: any).walk
		local own: { TrailWalk.Step } = {}
		run(walk, 16, 4, true, function(_, came)
			for _, step in came do
				table.insert(own, step)
			end
		end)
		expect(#own >= 12).toBe(true)
		for i = 2, #own do
			expect(own[i].side).toBe(-own[i - 1].side)
			expect(math.abs((own[i - 1].z - own[i].z) - TrailWalk.stride(16)) < 0.6).toBe(true)
			expect(own[i].x * own[i].side > 0).toBe(true) -- the right foot on the right of a run along -z
		end
		for _, ground in
			{
				function(): (number?, number?, number?, number?)
					return nil
				end,
				function(): (number?, number?, number?, number?)
					return 0, 1, 0.1, 0
				end,
			}
		do
			local state = TrailWalk.new(walk, 1)
			for i = 1, 120 do
				expect(#TrailWalk.advance(state, 1 / 60, 0, -i / 4, 0, -16, ground)).toBe(0)
			end
		end
		local state = TrailWalk.new(walk, 1)
		for _ = 1, 120 do
			expect(#TrailWalk.advance(state, 1 / 60, 0, 0, 0, -1, flat)).toBe(0)
		end
	end)

	it("the pack joins one by one on an unbroken run and leaves with it", function()
		local walk = (CosmeticStyles.list.trail_s2_pawprints :: any).walk
		local pack = walk.pack
		local first: { number } = {}
		run(walk, 16, 5, false, function(state, came)
			for _, step in came do
				first[step.runner + 1] = first[step.runner + 1] or state.n
			end
		end)
		expect(first).toEqual({ 1, pack[1].after + 1, pack[2].after + 1 })
		run(walk, 16, 5, true, function(_, came)
			for _, step in came do
				expect(step.runner).toBe(0)
			end
		end)
	end)

	it("no two splinters of a step fly side by side", function()
		local walk = (CosmeticStyles.list.trail_spark :: any).walk
		run(walk, 16, 5, false, function(state, came)
			if #came == 0 then
				return
			end
			local ways: { number } = {}
			for _, spark in state.sparks do
				if spark.born == state.clock then
					table.insert(ways, math.atan2(spark.vx / walk.sparks.side, spark.vz / walk.sparks.back[2]))
				end
			end
			for i, a in ways do
				for k = i + 1, #ways do
					expect(math.abs((a - ways[k] + math.pi) % (2 * math.pi) - math.pi) > math.rad(20)).toBe(true)
				end
			end
		end)
	end)

	it("a splinter bounces once, never sinks and stays under the knee", function()
		local walk = (CosmeticStyles.list.trail_spark :: any).walk
		local spec = walk.sparks
		run(walk, 16, 1, false, function(state)
			for _, spark in state.sparks do
				local last, falls, turns = -1, false, 0
				for k = 0, 60 do
					local _, y = TrailWalk.fly(spec, spark, spark.life * k / 60)
					expect(y >= 0).toBe(true)
					expect(y <= KNEE + 0.1).toBe(true)
					if y > last + 1e-6 and falls then
						falls, turns = false, turns + 1
					elseif y < last - 1e-6 then
						falls = true
					end
					last = y
				end
				expect(turns).toBe(1)
			end
		end)
	end)

	it(
		"the Blizzard's gusts are swept back to no even beat: a step without one, two on one side, none as long",
		function()
			local walk = (CosmeticStyles.list.trail_s1_snowdrift :: any).walk
			local look, ways, longs = {}, {}, {}
			run(walk, 16, 6, false, function(_, came)
				for _, step in came do
					local own, small, side = 0, 0, 0
					for _, stand in walk.stands do
						if not TrailWalk.stands(stand, step, false) then
							continue
						end
						local _, _, _, ux, uz = TrailWalk.place(stand, walk.life, step, 0.4)
						expect(ux * step.side * (if stand.across then -1 else 1) > 0).toBe(true) -- outwards
						local back = math.deg(math.asin(uz)) -- the run goes along -z
						expect(back >= 10 and back <= 60).toBe(true)
						if stand.soft then
							small += 1
							expect(TrailWalk.stands(stand, step, true)).toBe(false) -- fewer of them on a phone
							continue
						end
						own += 1
						side = if ux > 0 then 1 else -1
						if stand.first ~= 4 then
							local high, _, long = TrailWalk.built(stand, step)
							expect(math.abs(long - 1) <= 0.36 and math.abs(high - 1) <= 0.25).toBe(true)
							table.insert(longs, long)
							table.insert(ways, back)
						end
					end
					expect(own).toBe(if step.n % 9 == 1 then 0 elseif step.n % 9 == 4 then 3 else 1)
					expect(small <= 1).toBe(true)
					look[step.n] = side
				end
			end)
			table.sort(ways)
			table.sort(longs)
			expect(ways[#ways] - ways[1] >= 18 and longs[#longs] - longs[1] >= 0.45).toBe(true)
			-- never more than five turns from side to side in a row
			local turns = 0
			for n = 2, #look do
				turns = if look[n] == -look[n - 1] and look[n] ~= 0 then turns + 1 else 0
				expect(turns <= 5).toBe(true)
			end
		end
	)

	it("every 2 to 3 s a gust twice as long is torn off in 0.35 to 0.45 s, from its tip to its root", function()
		local walk = (CosmeticStyles.list.trail_s1_snowdrift :: any).walk
		local links: { any } = {}
		for _, stand in walk.stands do
			if stand.first == 4 then
				table.insert(links, stand)
			end
		end
		local seconds = 9 * TrailWalk.stride(16) / 16
		expect(#links == 3 and seconds >= 2 and seconds <= 3).toBe(true)
		local step = { side = 1, x = 0, y = 0, z = 0, nx = 0, ny = 1, nz = 0, dx = 0, dz = -1, n = 4, size = 1 } :: any
		local function ends(stand: any): (number, number, number, number)
			local _, wide = TrailWalk.stand(stand, walk.life, 0.4)
			local x, _, z, ux, uz = TrailWalk.place(stand, walk.life, step, 0.4)
			wide *= stand.width
			return x, z, x + ux * wide, z + uz * wide
		end
		local x0, z0 = ends(links[1])
		local _, _, x1, z1 = ends(links[3])
		local a, b, c, d = ends(walk.stands[2])
		expect(math.sqrt((x1 - x0) ^ 2 + (z1 - z0) ^ 2) >= 2 * math.sqrt((c - a) ^ 2 + (d - b) ^ 2)).toBe(true)
		for i = 2, 3 do -- each grows out of the one before, and goes first
			local _, _, tipX, tipZ = ends(links[i - 1])
			local x, z = ends(links[i])
			expect(math.sqrt((tipX - x) ^ 2 + (tipZ - z) ^ 2) < 0.6 * links[i].width).toBe(true)
			expect(links[i].tear[1] < links[i - 1].tear[1] and links[i].tear[2] < links[i - 1].tear[2]).toBe(true)
		end
		local first, last = links[3], links[1]
		local took = (last.delay + last.tear[2] * (walk.life - last.delay))
			- (first.delay + first.tear[1] * (walk.life - first.delay))
		expect(took >= 0.35 and took <= 0.45).toBe(true)
		-- tip first, and nothing is left at the end
		expect((TrailWalk.torn(first, walk.life, first.delay + 0.1))).toBe(nil)
		local far = math.huge
		for k = 0, 20 do
			local u = first.tear[1] + (first.tear[2] - first.tear[1]) * k / 20 + 1e-6
			local whole, now = TrailWalk.torn(first, walk.life, first.delay + u * (walk.life - first.delay))
			expect(whole ~= nil and now ~= nil and (now :: number) < far and (whole :: number) < now).toBe(true)
			far = now :: number
		end
		expect(math.abs(far) < 1e-3).toBe(true)
	end)

	it("the clumps of a torn gust fly out along its whole length, the ones at its tip first, once", function()
		local walk = (CosmeticStyles.list.trail_s1_snowdrift :: any).walk
		local pieces, times, last = 0, {}, { out = math.huge, after = 0 }
		for _, burst in walk.bursts do
			if burst.out then
				expect(burst.out < last.out and burst.after > last.after).toBe(true)
				last = burst
			end
		end
		run(walk, 16, 5, false, function(state)
			for _, step in state.steps do
				for i, burst in walk.bursts do
					if
						burst.out
						and TrailWalk.throws(burst, step)
						and TrailWalk.due(burst, state.clock - step.born, 1 / 60)
					then
						local x, _, _, lx = TrailWalk.throwAt(burst, step)
						expect(x * step.side > 1 and lx * step.side < 0).toBe(true)
						pieces += burst.count
						local key = `{step.n}:{i}`
						expect(times[key]).toBe(nil)
						times[key] = true
					end
				end
			end
		end)
		expect(pieces).toBe(22) -- the 4th step and the 13th
	end)

	it("the powder on the ground runs backwards under every strip alike", function()
		local walk = (CosmeticStyles.list.trail_s1_snowdrift :: any).walk
		local band = walk.bands[1]
		local a = TrailWalk.start(band, { n = 3 } :: any, 1)
		expect(math.abs(TrailWalk.start(band, { n = 4 } :: any, 1) - a - 1 / band.tile) < 1e-9).toBe(true)
		expect(math.abs(TrailWalk.start(band, { n = 3 } :: any, 2) - a - band.flow) < 1e-9).toBe(true)
		expect(TrailWalk.start((CosmeticStyles.list.trail_mist :: any).walk.bands[1], { n = 3 } :: any, 5)).toBe(
			TrailWalk.start((CosmeticStyles.list.trail_mist :: any).walk.bands[1], { n = 3 } :: any, 0)
		)
	end)

	it("a swept stand leans up to the camera and its foot stays on the ground", function()
		for _, eye in { { 0, 20, 28 }, { 30, 6, 0 }, { -9, 1, -20 } } do
			local x, y, z = TrailPieces.lean(0.8, 0.6, eye[1], eye[2], eye[3])
			expect(y > 0 and math.abs(x * x + y * y + z * z - 1) < 1e-6).toBe(true)
			expect(math.abs(x * 0.8 + z * 0.6) < 1e-6).toBe(true)
			expect(math.abs(x * eye[1] + y * eye[2] + z * eye[3]) < 1e-6).toBe(true)
		end
	end)

	it("lilac petals blow off the crocuses, white ones off the snowdrops", function()
		local walk = (CosmeticStyles.list.trail_vip_thaw :: any).walk
		for n = 1, 4 do
			local thrown = {}
			for _, burst in walk.bursts do
				if burst.at == "fade" and TrailWalk.throws(burst, { n = n } :: any) then
					table.insert(thrown, burst.color)
				end
			end
			expect(thrown).toEqual({ if n % 2 == 0 then "#B79AE2" else "#EEF4F2" })
		end
	end)

	it("a struck step is turned 40 to 140 degrees from the one before", function()
		local walk = (CosmeticStyles.list.trail_spark :: any).walk
		local last: number? = nil
		run(walk, 16, 5, false, function(_, came)
			for _, step in came do
				if last then
					local by = math.deg(math.abs((step.turn - last + math.pi) % (2 * math.pi) - math.pi))
					expect(by >= 39.9 and by <= 140.1).toBe(true)
				end
				last = step.turn
			end
		end)
	end)

	it("a constellation ties a star to the one before it, never across a teleport", function()
		local walk = (CosmeticStyles.list.trail_s2_aurora :: any).walk
		local tied = 0
		run(walk, 16, 3, false, function(state, came)
			for _, step in came do
				tied += if step.tied then 1 else 0
				expect(step.star ~= nil).toBe(true)
			end
			if #came > 0 and state.n == 5 then
				TrailWalk.cut(state)
			elseif #came > 0 and state.n == 6 then
				expect(came[1].tied).toBe(nil)
			end
		end)
		expect(tied >= 6).toBe(true)
	end)

	it("the curtains stay at the calves and end clear", function()
		for _, curtain in (CosmeticStyles.list.trail_s1_aurora :: any).walk.curtains do
			-- the picture is clear over 0.78 of its height
			expect(curtain.low + 0.78 * curtain.height <= KNEE + 0.15).toBe(true)
			local _, born = TrailWalk.fold(curtain, 0)
			local _, gone = TrailWalk.fold(curtain, 1)
			expect({ born, gone }).toEqual({ 0, 0 })
			for s = 0, 40 do
				expect(math.abs(TrailWalk.sway(curtain, s) - curtain.side) <= curtain.sway + 1e-6).toBe(true)
			end
		end
	end)

	it(
		"the budget: 30 particles, 30 pictures lying or standing, 15 splinters, running and riding, less at low quality",
		function()
			for _, entry in walks() do
				local walk = entry.walk
				for _, speed in { 16, 32 } do
					local most = { 0, 0 }
					for k, low in { false, true } do
						run(walk, speed, 6, low, function(state, _, paths)
							local lying, splinters = 0, 0
							for _, piece in TrailPieces.list(state, paths) do
								lying += if piece.kind == "ground" or piece.kind == "stand" then 1 else 0
								splinters += if piece.shard then 1 else 0
							end
							expect({ entry.id, speed, lying, lying <= 30 }).toEqual({ entry.id, speed, lying, true })
							expect(splinters <= 15).toBe(true)
							most[k] = math.max(most[k], lying + splinters)
						end)
					end
					if most[1] > 0 then
						-- fewer on a phone, but for a trail that has few enough as it is
						expect(most[2] < most[1] or most[1] <= 16).toBe(true)
					end
					-- the particles alive at once, a splinter counted as one
					local alive = TrailWalk.particles(walk, speed, false)
					expect({ entry.id, speed, alive, alive <= 30 }).toEqual({ entry.id, speed, alive, true })
					expect(TrailWalk.particles(walk, speed, true) < alive).toBe(true)
				end
			end
		end
	)

	it("what stands is under the knee, but the shades and the flowers, which are behind the runner", function()
		-- art/zespol/postac/slady_ksztalt/WPISY.md: they hide nothing of the outfit
		local taller = { trail_mist = 3.4, trail_vip_thaw = 2.4 }
		for _, entry in walks() do
			local loose = entry.walk.loose
			local most = 1 + (if loose then loose.size else 0)
			for _, stand in entry.walk.stands do
				local size = most * (1 + (stand.vary or 0))
				local high = 0
				for k = 0, 60 do
					local tall, _, seen, float = TrailWalk.stand(stand, entry.walk.life, entry.walk.life * k / 60)
					high = math.max(high, if seen > 0.05 then tall * stand.height * size + float else 0)
				end
				expect({ entry.id, high, high <= (taller[entry.id] or KNEE) }).toEqual({ entry.id, high, true })
			end
		end
	end)

	it("a band joins every two steps, each end as seen as its step, and never a gap or a teleport", function()
		for _, entry in walks() do
			local walk = entry.walk
			if #walk.bands == 0 then
				continue
			end
			run(walk, 16, 4, false, function(state, came)
				if #came > 0 and state.n > 1 then
					expect(came[1].before == nil).toBe(false)
				end
				local kept = 0
				for _, step in state.steps do
					kept += if step.before then 1 else 0
					-- nothing hangs on to more than one step that is gone
					local before = step.before
					if before and not table.find(state.steps, before) then
						expect(before.before).toBe(nil)
					end
				end
				expect(kept <= #state.steps).toBe(true)
			end)
			for _, band in walk.bands do
				expect({ TrailWalk.lies(band, walk.life, 0), TrailWalk.lies(band, walk.life, walk.life) }).toEqual({
					0,
					0,
				})
				expect((TrailWalk.reach(band, band.draw))).toBe(1)
				-- never a bar across the run: while it is shorter than a third of its width it is not seen, and its new end is
				-- narrow and goes out softly
				for k = 1, 60 do
					local reach, open, tip = TrailWalk.reach(band, band.draw * k / 60)
					local long = reach * TrailWalk.stride(16)
					-- the Blizzard's powder thins out from 0.35 of its strip's width: the rest is scraps
					local wide = band.width * (if band.texture == "snowBand" then 0.7 else 1)
					if long < wide / 3 then
						expect({ entry.id, k, open < 0.15 }).toEqual({ entry.id, k, true })
						expect(tip < 0.6).toBe(true)
					end
					local rims = TrailPieces.ends(band, TrailWalk.stride(16), long, tip)
					expect(rims[1] + rims[2] <= 1 + 1e-6).toBe(true)
					expect(rims[2] * long >= math.min(0.5, 0.8 * long) - 1e-6).toBe(true)
				end
				do -- where one goes out the next comes up: together never under two thirds of the picture
					local way = TrailWalk.stride(16)
					local rims = TrailPieces.ends(band, way, way * (1 + band.ends), 1)
					local piece = { rims = rims } :: any
					for k = 0, 20 do
						local past = band.ends * k / 20
						local a = TrailPieces.along(piece, (1 + past) / (1 + band.ends))
						local b = TrailPieces.along(piece, past / (1 + band.ends))
						expect(1 - (1 - a) * (1 - b) > 0.66).toBe(true)
					end
				end
			end
		end
		local state = TrailWalk.new((CosmeticStyles.list.trail_mist :: any).walk, 1)
		for i = 1, 60 do
			TrailWalk.advance(state, 1 / 60, 0, -i / 4, 0, -16, flat)
		end
		TrailWalk.cut(state)
		local came = TrailWalk.advance(state, 1 / 60, 0, -300, 0, -16, flat)
		expect(#came).toBe(1)
		expect(came[1].before).toBe(nil)
	end)

	it("a piece cut for the wardrobe covers the same ground and thins out at its ends", function()
		local piece = {
			kind = "ground",
			x = 0,
			y = 0,
			z = -2,
			a = { x = 0, y = 0, z = -4 },
			b = { x = 1, y = 0, z = 0 },
			u = { 0, 1 },
			seen = 1,
			over = { 0.5, 1 },
			rims = { 0.25, 0.25, 0, 0 },
		} :: any
		local parts = TrailPieces.cut(piece, 8)
		expect(#parts).toBe(8)
		expect(math.abs(parts[1].z + 0.25) < 1e-6 and math.abs(parts[8].z + 3.75) < 1e-6).toBe(true)
		expect(parts[1].seen < parts[3].seen and parts[8].seen < parts[6].seen).toBe(true)
	end)

	it("the end of a veil still on its way goes out over half a stud", function()
		local rims = TrailPieces.rims(4, 0.12)
		expect({ rims[2] * 4, rims[4] }).toEqual({ TrailPieces.EDGE, 0 })
		expect(math.abs(TrailPieces.rims(4, 1)[4] - TrailPieces.ENDS[2]) < 1e-6).toBe(true)
	end)

	it("the mist shows no glow at low quality", function()
		local walk = (CosmeticStyles.list.trail_mist :: any).walk
		run(walk, 16, 3, true, function(state, _, paths)
			for _, piece in TrailPieces.list(state, paths) do
				expect(piece.texture == "glow").toBe(false)
			end
		end)
	end)

	it("a stand grows out of the ground beside the run and is gone at the end of its step", function()
		for _, entry in walks() do
			for _, stand in entry.walk.stands do
				local life = entry.walk.life
				local tall, _, seen = TrailWalk.stand(stand, life, stand.delay)
				expect({ tall, seen }).toEqual({ 0, 0 })
				local _, _, gone = TrailWalk.stand(stand, life, life)
				expect(math.abs(gone) < 1e-6).toBe(true)
				local best = 0
				for k = 0, 40 do
					best = math.max(best, (TrailWalk.stand(stand, life, life * k / 40)))
				end
				expect(best >= 0.99 and best <= 1.25).toBe(true)
				for _, side in { -1, 1 } do
					-- up a slope along the run (-z): 1 stud a stud
					local n = math.sqrt(0.5)
					local step =
						{ side = side, x = 0, y = 0, z = 0, nx = 0, ny = n, nz = n, dx = 0, dz = -1, n = 1 } :: any
					local x, y, z, ux = TrailWalk.place(stand, life, step, life / 2)
					local out = if stand.across then -side else side
					-- a gust is held by its root, which is in the middle of the run
					expect((x + (if stand.sweep then ux * stand.width / 2 else 0)) * out > 0).toBe(true)
					expect(math.abs(y + z) < 1e-6).toBe(true)
					expect(ux * out * (if stand.inwards then -1 else 1) > 0).toBe(true)
				end
			end
		end
	end)

	it("the line of a constellation reaches its star within 0.1 s, thin at its tip until then", function()
		local walk = (CosmeticStyles.list.trail_s2_aurora :: any).walk
		local half, _, thin = TrailWalk.tie(walk.links, walk.life, 0.05, 0.3)
		expect(half < 1 and thin < 0.2).toBe(true)
		expect((TrailWalk.tie(walk.links, walk.life, 0.1, 0.3))).toBe(1)
	end)

	it("a mark lies in the ground of its slope, square to it", function()
		local step = { dx = 0, dz = -1, nx = 0, ny = 0.8, nz = 0.6, turn = 0, side = 1 } :: any
		local a, b = TrailPieces.lay(step)
		for _, side in { a, b } do
			expect(math.abs(side.x * step.nx + side.y * step.ny + side.z * step.nz) < 1e-6).toBe(true)
			expect(math.abs(math.sqrt(side.x ^ 2 + side.y ^ 2 + side.z ^ 2) - 1) < 1e-6).toBe(true)
		end
		expect(a.z < 0 and b.x > 0.9).toBe(true) -- along the run, to its right
	end)
end)
