--!strict
-- A trail with a shape of its own in the world (Data/CosmeticStyles `walk`): what Logic/TrailWalk says a running character
-- leaves behind, drawn by every client for the characters near it (Controllers/TrailController). The same numbers as the
-- wardrobe's preview (Vfx/PreviewTrail) and the review renders (tools/postac/slady, Logic/TrailPieces):
--   a mark on the ground   a flat Beam along the run, lying on the slope
--   a picture that stands  an upright Beam that grows out of the ground; turned to the camera every frame
--   a strip between steps  the same from one step to the next, its ends seen as much as their own steps
--   a splinter             a Beam with its picture, turned to the camera, and a short Trail
--   a constellation        thin Beams between the stars, upright Beams for the veil on them, one particle a star
--   a curtain of light     an upright Trail (FaceCamera off) whose two ends sway behind the calves: it stays in the world
--                          where it was drawn, so it folds like an aurora
--   dust, motes, flashes   the emitters of its layers (Util/CosmeticLook.emitterOf), a burst at a time
-- Nothing here is made per step: the beams, parts and emitters are taken from the character's own spare ones.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local TrailPieces = require(ReplicatedStorage.Shared.Logic.TrailPieces)
local TrailWalk = require(ReplicatedStorage.Shared.Logic.TrailWalk)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local TrailFx = {}

local FOLDER = "Vaelthorn_TrailFx"
-- Which edge of an upright Beam gets the top of its picture: 1 or -1, turn it over if the bright hem of the night
-- aurora's veil ever shows at its top (the curtains of the other aurora: TOP_END).
local BEAM_TOP = 1
-- Which end of a Trail gets the top of its picture: 1 = Attachment0, 2 = Attachment1.
local TOP_END = 1
local STEP_ALPHA, STEP_TINT = 0.03, 0.05 -- a transparency or a colour changes by no less
local JUMP = 14 -- studs in a frame: a teleport
local HOP = 3.5 -- studs under the soles the ground may be for a mark or a curtain on it (a rider, a step down)
local LOOK = 0.1 -- seconds between two looks for that ground
local SEGMENTS = 12 -- of a beam that is not evenly seen: its transparency is worked out at their ends only
local LEANS = 1 / 30 - 0.002 -- seconds between two looks of a grown gust at the camera and the wind
local PARTS = 3 -- places the flashes of the bounces take in turn

type Line = {
	beam: Beam,
	a0: Attachment,
	a1: Attachment,
	alpha: number,
	tone: number,
	size: number,
	thin: number,
	shape: { number }?, -- of `profile`
}
type Splinter = { line: Line, ends: { Attachment }, trail: Trail }
type Drawn = {
	marks: { { mark: TrailWalk.Mark, line: Line } },
	stands: { { stand: TrailWalk.Stand, line: Line } },
	bands: { { band: TrailWalk.Band, line: Line } },
	tie: Line?,
	veil: Line?,
	branch: Line?,
}
type Curtain = { spec: TrailWalk.Curtain, trail: Trail, top: Attachment, hem: Attachment }

export type Trail_ = {
	update: (dt: number, root: BasePart, feet: number, running: boolean) -> (),
	low: (low: boolean) -> (),
	stop: () -> (),
}

local function folder(): Instance
	local found = Workspace:FindFirstChild(FOLDER)
	if found then
		return found
	end
	local made = Instance.new("Folder")
	made.Name = FOLDER
	made.Parent = Workspace
	return made
end
TrailFx.folder = folder

local function bare(name: string, size: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	return part
end

local function v3(p: { x: number, y: number, z: number }): Vector3
	return Vector3.new(p.x, p.y, p.z)
end

local function colorOf(rgb: { number }): Color3
	return Color3.new(rgb[1], rgb[2], rgb[3])
end

local function sequence(colors: { string }): ColorSequence
	local points = {}
	for i, hex in colors do
		table.insert(points, ColorSequenceKeypoint.new((i - 1) / math.max(1, #colors - 1), Color3.fromHex(hex)))
	end
	return if #points == 1 then ColorSequence.new(Color3.fromHex(colors[1])) else ColorSequence.new(points)
end

-- A NumberSequence of `n` even moments of `f`.
local function curve(n: number, f: (u: number) -> number): NumberSequence
	local points = {}
	for i = 0, n do
		table.insert(points, NumberSequenceKeypoint.new(i / n, math.clamp(f(i / n), 0, 10)))
	end
	return NumberSequence.new(points)
end

-- The trail `id` of one character. `ground(at)` = the ground under a point (its position and normal), nil without any.
function TrailFx.new(
	walk: TrailWalk.Walk,
	c1: Color3,
	c2: Color3,
	seed: number,
	ground: (at: Vector3) -> (Vector3?, Vector3?)
): Trail_
	local state = TrailWalk.new(walk, seed)
	local home = Instance.new("Folder")
	home.Name = "Trail"
	-- the attachments of everything that is not a part of its own: their places are the world's
	local holder = bare("Holder", Vector3.one * 0.2)
	holder.CFrame = CFrame.identity
	holder.Parent = home
	home.Parent = folder()

	-- Beams ------------------------------------------------------------------------------------------------------
	local spare: { [string]: { Line } } = {}
	local function line(key: string, dress: (Beam) -> ()): Line
		local list = spare[key]
		local old = list and table.remove(list)
		if old then
			old.beam.Enabled = true
			old.alpha, old.tone, old.size, old.thin, old.shape = -1, -1, -1, 1, nil
			return old
		end
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Parent, a1.Parent = holder, holder
		local beam = Instance.new("Beam")
		beam.Name = key
		beam.Attachment0, beam.Attachment1 = a0, a1
		beam.Segments = 1
		beam.LightInfluence = 0
		beam.TextureSpeed = 0
		beam.Transparency = NumberSequence.new(1)
		dress(beam)
		beam.Parent = holder
		return { beam = beam, a0 = a0, a1 = a1, alpha = -1, tone = -1, size = -1, thin = 1 }
	end
	local function put(key: string, l: Line?)
		if l then
			l.beam.Enabled = false
			local list = spare[key] or {}
			spare[key] = list
			table.insert(list, l)
		end
	end
	-- `thin` = the share of it at the band's far end
	local function seen(l: Line, much: number, thin: number?)
		local alpha, far = 1 - math.clamp(much, 0, 1), thin or 1
		if
			math.abs(alpha - l.alpha) >= STEP_ALPHA
			or (alpha == 1 and l.alpha ~= 1)
			or math.abs(far - l.thin) >= STEP_ALPHA
			or (far == 1 and l.thin ~= 1)
		then
			l.alpha, l.thin = alpha, far
			l.beam.Transparency = if far == 1
				then NumberSequence.new(alpha)
				else NumberSequence.new(alpha, 1 - (1 - alpha) * far)
		end
	end
	-- A beam seen `s0` at its start and `s1` at its end, thinned out by them (Logic/TrailPieces Piece.rims).
	local function profile(l: Line, s0: number, s1: number, rims: { number })
		local new = { s0, s1, rims[1], rims[2], rims[4] }
		local old = l.shape
		if s0 == 0 and s1 == 0 and old and old[1] == 0 and old[2] == 0 then
			return
		elseif old then
			local same = (s0 > 0 or old[1] == 0) and (s1 > 0 or old[2] == 0)
			for i, v in new do
				same = same and math.abs(v - old[i]) < STEP_ALPHA
			end
			if same then
				return
			end
		end
		l.shape = new
		local function at(u: number, share: number): NumberSequenceKeypoint
			return NumberSequenceKeypoint.new(u, math.clamp(1 - (s0 + (s1 - s0) * u) * share, 0, 1))
		end
		l.beam.Transparency = NumberSequence.new({ at(0, rims[3]), at(rims[1], 1), at(1 - rims[2], 1), at(1, rims[4]) })
	end

	-- A stand going to pieces from its tip: whole to `whole` of its length, nothing of it past `far` (TrailWalk.torn).
	local function worn(l: Line, much: number, whole: number, far: number)
		local old = l.shape
		if old and math.abs(old[1] - much) < STEP_ALPHA and math.abs(old[2] - far) < STEP_ALPHA then
			return
		end
		l.shape = { much, far }
		l.alpha = if far <= 0.02 then 1 else 1 - much
		if far <= 0.02 then
			l.beam.Transparency = NumberSequence.new(1)
			return
		end
		local from, to = math.clamp(whole, 0.01, 0.97), math.clamp(far, 0.02, 0.98)
		-- where the clear end lies past the tip, the tip is as clear as that share of the way there
		local tip = if far > 1 then much * math.clamp((far - 1) / (far - whole), 0, 1) else 0
		local root = if whole < 0 then much * far / (far - whole) else much
		l.beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1 - root),
			NumberSequenceKeypoint.new(from, 1 - root),
			NumberSequenceKeypoint.new(math.max(to, from + 0.01), 1 - tip),
			NumberSequenceKeypoint.new(1, 1 - tip),
		})
	end

	-- Emitters ---------------------------------------------------------------------------------------------------
	local lowNow = false
	local function burstHost(l: any, size: Vector3, color: string?): (Part, ParticleEmitter)
		local part = bare("Burst", size)
		local own = if color then Color3.fromHex(color) else nil
		local e = CosmeticLook.emitterOf(l, own or c1, own or c2, "Burst")
		e.Rate = 0
		e:SetAttribute("OwnRate", true) -- Controllers/SettingsController: only bursts, counted here
		e.Parent = part
		part.Parent = home
		return part, e
	end
	-- [burst][runner + 1]: the prints of the pack come down in one frame, so each runner has its own
	local bursts: { { { part: Part, emitter: ParticleEmitter } } } = {}
	local function burst(index: number, step: TrailWalk.Step)
		local spec = walk.bursts[index]
		if not spec or not TrailWalk.throws(spec, step) then
			return
		end
		bursts[index] = bursts[index] or {}
		local made = bursts[index][step.runner + 1]
		if not made then
			local part, e = burstHost(spec.layer, Vector3.new(0.9, 0.1, 0.9), spec.color)
			made = { part = part, emitter = e }
			bursts[index][step.runner + 1] = made
		end
		local x, y, z, lx, lz = TrailWalk.throwAt(spec, step)
		made.part.CFrame = CFrame.lookAlong(Vector3.new(x, y, z), Vector3.new(lx, 0, lz))
		made.emitter:Emit(if lowNow or step.runner > 0 then math.floor(spec.count / 2) else spec.count)
	end
	local flashes: { { part: Part, emitter: ParticleEmitter } } = {}
	local turn = 0
	local function flash(l: any, at: Vector3)
		turn = turn % PARTS + 1
		local made = flashes[turn]
		if not made then
			local part, e = burstHost(l, Vector3.one * 0.05)
			made = { part = part, emitter = e }
			flashes[turn] = made
		end
		made.part.CFrame = CFrame.new(at)
		made.emitter:Emit(1)
	end
	-- a star and its glow: one particle each, sized and faded by TrailWalk.star
	type Star = { at: Attachment, emitters: { ParticleEmitter } }
	local function starHost(links: TrailWalk.Links, share: number): Star
		local at = Instance.new("Attachment")
		at.Parent = holder
		local emitters = {}
		for _, part in
			{
				{ "glow", links.star.glow, links.star.glowColor, TrailPieces.GLOW },
				{ "star", links.star.size, links.star.color, 1 },
			} :: { { any } }
		do
			local e = Instance.new("ParticleEmitter")
			e.Rate = 0
			e:SetAttribute("OwnRate", true)
			e.Texture = VfxTextures.idOf(part[1]) or ""
			e.Lifetime = NumberRange.new(walk.life)
			e.Speed = NumberRange.new(0)
			e.LightEmission = 1
			e.LightInfluence = 0
			e.ZOffset = TrailPieces.STAR_NEAR
			e.Color = ColorSequence.new(Color3.fromHex(part[3]))
			e.Size = curve(18, function(u: number): number
				local grow = TrailWalk.star(walk.life, u * walk.life)
				return grow * part[2] * share
			end)
			e.Transparency = curve(18, function(u: number): number
				local _, much = TrailWalk.star(walk.life, u * walk.life)
				return 1 - much * part[4]
			end)
			e.Parent = at
			table.insert(emitters, e)
		end
		return { at = at, emitters = emitters }
	end
	-- one of every size: a burst has the size of its emitter
	local starAt: { [number]: Star }, branchAt: { [number]: Star } = {}, {}
	if walk.links then
		for _, share in walk.links.sizes do
			starAt[share] = starAt[share] or starHost(walk.links, share)
			branchAt[share] = branchAt[share] or starHost(walk.links, share * TrailPieces.BRANCH)
		end
	end
	local function shine(host: Star?, at: { x: number, y: number, z: number }?)
		if host and at then
			host.at.WorldPosition = v3(at)
			for _, e in host.emitters do
				e:Emit(1)
			end
		end
	end

	-- Curtains ---------------------------------------------------------------------------------------------------
	local curtains: { Curtain } = {}
	for _, spec in walk.curtains do
		local top, hem = Instance.new("Attachment"), Instance.new("Attachment")
		top.Parent, hem.Parent = holder, holder
		local trail = Instance.new("Trail")
		trail.Name = "Curtain"
		trail.Attachment0 = if TOP_END == 1 then top else hem
		trail.Attachment1 = if TOP_END == 1 then hem else top
		trail.FaceCamera = false
		trail.Lifetime = spec.life
		trail.MinLength = 0.05 -- a point every frame: its folds are round
		trail.Texture = VfxTextures.idOf(spec.texture) or ""
		trail.TextureMode = Enum.TextureMode.Static -- the rays stay where they were lit
		trail.TextureLength = spec.tile
		trail.LightEmission = spec.light
		trail.LightInfluence = 0
		trail.Color = sequence(spec.colors)
		local gone = { NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(spec.clear, 1) }
		for i = 1, 12 do
			local _, much = TrailWalk.fold(spec, i / 12)
			table.insert(gone, NumberSequenceKeypoint.new(i / 12, 1 - much))
		end
		trail.Transparency = NumberSequence.new(gone)
		trail.WidthScale = curve(12, function(u: number): number
			local tall = TrailWalk.fold(spec, u)
			return tall
		end)
		trail.Enabled = false
		trail.Parent = holder
		table.insert(curtains, { spec = spec, trail = trail, top = top, hem = hem })
	end

	-- Splinters --------------------------------------------------------------------------------------------------
	local spareSplinters: { Splinter } = {}
	local flying: { [TrailWalk.Spark]: Splinter } = {}
	local function splinter(spec: TrailWalk.Sparks): Splinter
		local l = line("splinter", function(beam: Beam)
			beam.Texture = VfxTextures.idOf(spec.texture) or ""
			beam.TextureMode = Enum.TextureMode.Stretch
			beam.TextureLength = 1
			beam.FaceCamera = true
			beam.LightEmission = 0.8
		end)
		local old = table.remove(spareSplinters)
		if old then
			old.line = l
			return old
		end
		local ends = { Instance.new("Attachment"), Instance.new("Attachment") }
		ends[1].Parent, ends[2].Parent = holder, holder
		local trail = Instance.new("Trail")
		trail.Attachment0, trail.Attachment1 = ends[1], ends[2]
		trail.FaceCamera = true
		trail.Lifetime = spec.tail.life
		trail.MinLength = 0.05
		trail.Texture = VfxTextures.idOf("trailSoft") or ""
		trail.LightEmission = 1
		trail.LightInfluence = 0
		trail.Color = ColorSequence.new(Color3.fromHex(spec.tail.color))
		trail.WidthScale = NumberSequence.new(1, 0)
		trail.Enabled = false
		trail.Parent = holder
		return { line = l, ends = ends, trail = trail }
	end
	local function park(s: Splinter)
		s.trail.Enabled = false
		s.trail:Clear()
		put("splinter", s.line)
		table.insert(spareSplinters, s)
	end

	-- Steps ------------------------------------------------------------------------------------------------------
	local drawn: { [TrailWalk.Step]: Drawn } = {}
	local function dressPicture(texture: string): (Beam) -> ()
		return function(beam: Beam)
			beam.Texture = VfxTextures.idOf(texture) or ""
			beam.TextureMode = Enum.TextureMode.Stretch
			beam.TextureLength = 1
			beam.FaceCamera = false
		end
	end
	local function dressBand(band: TrailWalk.Band): (Beam) -> ()
		return function(beam: Beam)
			beam.Texture = VfxTextures.idOf(band.texture) or ""
			beam.TextureMode = Enum.TextureMode.Wrap -- it is laid out as it grows, not stretched
			beam.FaceCamera = false
			beam.Segments = SEGMENTS
			beam.Width0, beam.Width1 = band.width, band.width
			beam.LightEmission = band.light
			beam.LightInfluence = band.influence or 0
			beam.ZOffset = band.lift
			beam.TextureSpeed = 0
		end
	end
	local function dressLine(links: TrailWalk.Links): (Beam) -> ()
		return function(beam: Beam)
			beam.Texture = VfxTextures.idOf(links.line.texture) or ""
			beam.TextureMode = Enum.TextureMode.Stretch
			beam.TextureLength = 1
			beam.FaceCamera = true
			beam.Width0, beam.Width1 = links.line.width, links.line.width
			beam.Color = ColorSequence.new(Color3.fromHex(links.line.color))
			beam.LightEmission = links.line.light
		end
	end
	local function erase(step: TrailWalk.Step)
		local d = drawn[step]
		if d then
			for _, m in d.marks do
				put(m.mark.texture, m.line)
			end
			for _, m in d.stands do
				put(m.stand.texture, m.line)
			end
			for _, m in d.bands do
				put(m.band.texture, m.line)
			end
			put("tie", d.tie)
			put("tie", d.branch)
			put("veil", d.veil)
			drawn[step] = nil
		end
	end
	local function show(step: TrailWalk.Step)
		local d: Drawn = { marks = {}, stands = {}, bands = {}, tie = nil, veil = nil, branch = nil }
		drawn[step] = d
		for _, mark in walk.marks do
			if TrailPieces.leaves(mark, step, lowNow) then
				local l = line(mark.texture, dressPicture(mark.texture))
				l.beam.LightEmission = mark.light
				l.beam.LightInfluence = mark.influence or 0
				l.beam.ZOffset = mark.lift -- the higher layer over the lower one
				table.insert(d.marks, { mark = mark, line = l })
			end
		end
		for _, stand in walk.stands do
			if TrailWalk.stands(stand, step, lowNow) then
				local l = line(stand.texture, dressPicture(stand.texture))
				l.beam.LightEmission = stand.light
				l.beam.LightInfluence = stand.influence or 0
				l.beam.ZOffset = 0
				l.beam.Brightness = 1
				l.beam.Segments = if stand.tear then SEGMENTS else 1
				table.insert(d.stands, { stand = stand, line = l })
			end
		end
		if step.before then
			for _, band in walk.bands do
				if not (band.soft and lowNow) then
					local l = line(band.texture, dressBand(band))
					-- its picture goes on from the strip before; an offset runs the way of TextureSpeed, forwards
					l.beam:SetTextureOffset(-TrailWalk.start(band, step, state.clock) % 1)
					table.insert(d.bands, { band = band, line = l })
				end
			end
		end
		local links = walk.links
		if links and step.star then
			shine(starAt[TrailWalk.sized(links, step, false)], step.star)
			if step.tied then
				d.tie = line("tie", dressLine(links))
				local veil = links.veil
				if veil then
					d.veil = line("veil", function(beam: Beam)
						beam.Texture = VfxTextures.idOf(veil.texture) or ""
						beam.TextureMode = Enum.TextureMode.Wrap
						beam.TextureLength = veil.tile
						beam.FaceCamera = false
						beam.Segments = SEGMENTS
						beam.Width0, beam.Width1 = veil.height, veil.height
						beam.Color = ColorSequence.new(Color3.fromHex(veil.color))
						beam.LightEmission = veil.light
						beam.Brightness = veil.bright
					end)
				end
			end
			if step.branch and not lowNow then
				shine(branchAt[TrailWalk.sized(links, step, true)], step.branch)
				d.branch = line("tie", dressLine(links))
			end
		end
	end

	local function moveMarks(step: TrailWalk.Step, d: Drawn, age: number)
		if #d.marks == 0 then
			return
		end
		local normal = Vector3.new(step.nx, step.ny, step.nz)
		local at = Vector3.new(step.x, step.y, step.z)
		for _, m in d.marks do
			local mark, l = m.mark, m.line
			local size, much, bright = TrailWalk.mark(mark, walk.life, age)
			seen(l, much * step.seen)
			local tone = age / walk.life
			if l.tone < 0 or tone - l.tone >= STEP_TINT then
				l.tone = tone
				l.beam.Color = ColorSequence.new(colorOf(TrailPieces.tint(mark.colors, tone)))
			end
			local wide = size * step.size
			if wide ~= l.size or mark.spin then
				l.size = wide
				local along = v3((TrailPieces.lay(step, (mark.spin or 0) * age / walk.life)))
				local half = wide * (mark.long or 1) / 2
				local mid = at + normal * mark.lift
				-- the band lies along X with its face along Y (as the ribbons, Util/RibbonLook)
				local frame = CFrame.fromMatrix(mid, along, normal, along:Cross(normal))
				l.a0.WorldCFrame = frame * CFrame.new(-half, 0, 0)
				l.a1.WorldCFrame = frame * CFrame.new(half, 0, 0)
				l.beam.Width0, l.beam.Width1 = wide, wide
			end
			bright *= step.dull
			if bright ~= l.beam.Brightness then
				l.beam.Brightness = bright
			end
		end
	end

	local function moveBands(step: TrailWalk.Step, d: Drawn, age: number)
		local before = step.before
		if #d.bands == 0 or not before then
			return
		end
		local old = state.clock - before.born
		local from = Vector3.new(TrailWalk.middle(walk, before))
		local way = Vector3.new(TrailWalk.middle(walk, step)) - from
		if way.Magnitude < 0.1 then
			return
		end
		for _, m in d.bands do
			local band, l = m.band, m.line
			local reach, open, tip = TrailWalk.reach(band, age)
			reach *= 1 + band.ends -- into the next one
			profile(
				l,
				TrailWalk.lies(band, walk.life, old) * open,
				TrailWalk.lies(band, walk.life, age) * open,
				TrailPieces.ends(band, way.Magnitude, way.Magnitude * reach, tip)
			)
			if l.beam.Width1 ~= band.width * tip then
				l.beam.Width1 = band.width * tip
			end
			local tone = (age + old) / 2 / walk.life
			if l.tone < 0 or tone - l.tone >= STEP_TINT then
				l.tone = tone
				l.beam.Color = ColorSequence.new(colorOf(TrailPieces.tint(band.colors, tone)))
			end
			if band.flow then
				l.beam:SetTextureOffset(-TrailWalk.start(band, step, state.clock) % 1)
			end
			if reach == l.size then
				continue
			end
			local along = way.Unit
			local normal = Vector3.new(step.nx + before.nx, step.ny + before.ny, step.nz + before.nz).Unit
			local across = along:Cross(normal).Unit
			normal = across:Cross(along)
			local frame = CFrame.fromMatrix(from + normal * band.lift, along, normal, across)
			l.beam.TextureLength = way.Magnitude * (band.tile or 1)
			l.size = reach
			l.a0.WorldCFrame = frame
			l.a1.WorldCFrame = frame + way * math.max(0.01, reach)
		end
	end

	local function moveStands(step: TrailWalk.Step, d: Drawn, age: number)
		if #d.stands == 0 then
			return
		end
		local camera = Workspace.CurrentCamera
		local right = if camera then camera.CFrame.RightVector else Vector3.xAxis -- flat: a camera does not roll
		for _, m in d.stands do
			local stand, l = m.stand, m.line
			if stand.sweep then
				if age > stand.delay + stand.grow and age >= l.size and age - l.size < LEANS then
					continue -- it lies still but for a slow drift: half the frames are enough
				end
				l.size = age
			end
			local tall, wide, much, float = TrailWalk.stand(stand, walk.life, age)
			local whole, far = TrailWalk.torn(stand, walk.life, age)
			if far and tall > 0.02 then
				worn(l, much, whole or 0, far)
			else
				seen(l, if tall > 0.02 then much else 0)
			end
			if tall <= 0.02 or l.alpha == 1 then
				continue
			end
			local tone = age / walk.life
			if l.tone < 0 or tone - l.tone >= STEP_TINT then
				l.tone = tone
				l.beam.Color = ColorSequence.new(colorOf(TrailPieces.tint(stand.colors, tone)))
			end
			local size, tilt, length = TrailWalk.built(stand, step)
			local x, y, z, ux, uz = TrailWalk.place(stand, walk.life, step, age)
			tall *= stand.height * size
			if stand.sweep then
				-- it lies in the wind, held by its root, and only leans up to the camera
				local long = wide * stand.width * length
				local along, mid = Vector3.new(ux, 0, uz), Vector3.new(x + ux * long / 2, y + float, z + uz * long / 2)
				local eye = (if camera then camera.CFrame.Position else mid + Vector3.yAxis) - mid
				local high = Vector3.new(TrailPieces.lean(ux, uz, eye.X, eye.Y, eye.Z))
				local face = high:Cross(along) * BEAM_TOP
				local frame = CFrame.fromMatrix(mid + high * tall / 2, along, face, along:Cross(face))
				l.a0.WorldCFrame = frame * CFrame.new(-long / 2, 0, 0)
				l.a1.WorldCFrame = frame * CFrame.new(long / 2, 0, 0)
				l.beam.Width0, l.beam.Width1 = tall, tall
				continue
			end
			local way = if right.X * ux + right.Z * uz < 0 then -right else right
			local up = Vector3.yAxis * math.cos(tilt) + way * math.sin(tilt) -- it leans round its foot
			way = way * math.cos(tilt) - Vector3.yAxis * math.sin(tilt)
			local face = up:Cross(way) * BEAM_TOP
			local frame = CFrame.fromMatrix(Vector3.new(x, y + float, z) + up * tall / 2, way, face, way:Cross(face))
			local half = wide * stand.width * size / 2
			l.a0.WorldCFrame = frame * CFrame.new(-half, 0, 0)
			l.a1.WorldCFrame = frame * CFrame.new(half, 0, 0)
			l.beam.Width0, l.beam.Width1 = tall, tall
		end
	end

	local function moveTies(step: TrailWalk.Step, d: Drawn, age: number)
		local links, star = walk.links, step.star
		if not links or not star then
			return
		end
		local tied = step.tied
		local l = d.tie
		if l and tied and tied.star then
			local old = state.clock - tied.born
			local reach, much, thin = TrailWalk.tie(links, walk.life, age, old)
			much = if old < walk.life then much else 0
			seen(l, (1 - links.line.alpha) * much, thin)
			l.beam.Width1 = links.line.width * thin
			local from, to = v3(tied.star), v3(star)
			local veil, v = links.veil, d.veil
			if v and veil then
				local all = (1 - veil.alpha) * much
				profile(v, all, all, TrailPieces.rims((to - from).Magnitude * reach, thin))
			end
			if l.size ~= reach then
				l.size = reach
				local tip = from:Lerp(to, math.max(0.01, reach))
				l.a0.WorldPosition, l.a1.WorldPosition = from, tip
				if v and veil then
					local x = (to - from).Unit
					local face = Vector3.new(0, 1, 0):Cross(x).Unit * BEAM_TOP
					local up = Vector3.yAxis * veil.height * TrailPieces.VEIL_UP
					local frame = CFrame.fromMatrix(from + up, x, face, x:Cross(face))
					v.a0.WorldCFrame = frame
					v.a1.WorldCFrame = frame + (tip - from)
				end
			end
		end
		local b = d.branch
		if b and step.branch then
			local reach, much, thin = TrailWalk.tie(links, walk.life, age, age)
			seen(b, (1 - links.line.alpha) * much, thin)
			b.beam.Width1 = links.line.width * thin
			if b.size ~= reach then
				b.size = reach
				local from, to = v3(star), v3(step.branch)
				b.a0.WorldPosition, b.a1.WorldPosition = from, from:Lerp(to, math.max(0.01, reach))
			end
		end
	end

	-- Frames -----------------------------------------------------------------------------------------------------
	local last: Vector3? = nil
	local hem, untilLook, soles = 0, 0, 0
	local function probe(x: number, z: number): (number?, number?, number?, number?)
		local at, normal = ground(Vector3.new(x, (last or Vector3.zero).Y, z))
		-- far under the soles: it jumps or falls and leaves nothing
		if not at or not normal or at.Y < soles - HOP then
			return nil
		end
		return at.Y, normal.X, normal.Y, normal.Z
	end

	local self = {} :: Trail_
	-- `feet` = the height of the soles; `running` = its particles are on (Controllers/CosmeticFxController's rule)
	function self.update(dt: number, root: BasePart, feet: number, running: boolean)
		local at = root.Position
		soles = feet
		if last and (at - last).Magnitude > JUMP then
			for step in drawn do
				erase(step)
			end
			for _, s in flying do
				park(s)
			end
			table.clear(flying)
			for _, c in curtains do
				c.trail.Enabled = false
				c.trail:Clear()
			end
			for _, hosts in { starAt, branchAt } do
				for _, host in hosts do
					for _, e in host.emitters do
						e:Clear()
					end
				end
			end
			TrailWalk.cut(state)
			untilLook = 0
		end
		last = at
		local v = if running then root.AssemblyLinearVelocity else Vector3.zero
		local came = TrailWalk.advance(state, dt, at.X, at.Z, v.X, v.Z, probe)
		for _, step in came do
			show(step)
		end
		if
			#state.steps == 0
			and #curtains == 0
			and #state.sparks == 0
			and next(drawn) == nil
			and next(flying) == nil
		then
			return -- it stands and all it left has gone
		end
		local alive: { [TrailWalk.Step]: boolean } = {}
		for _, step in state.steps do
			alive[step] = true
			local d = drawn[step]
			if d then
				local age = state.clock - step.born
				moveBands(step, d, age)
				moveMarks(step, d, age)
				moveStands(step, d, age)
				moveTies(step, d, age)
				for i, spec in walk.bursts do
					if TrailWalk.due(spec, age, dt) then
						burst(i, step)
					end
				end
				if not step.faded and age >= walk.life * TrailWalk.LAST then
					step.faded = true
					for i, spec in walk.bursts do
						if spec.at == "fade" then
							burst(i, step)
						end
					end
				end
			end
		end
		for step in drawn do
			if not alive[step] then
				erase(step)
			end
		end

		local sparks = walk.sparks
		if sparks then
			local up: { [TrailWalk.Spark]: boolean } = {}
			local camera = Workspace.CurrentCamera
			local eye = if camera then camera.CFrame.Position else at
			for _, spark in state.sparks do
				up[spark] = true
				local age = state.clock - spark.born
				local x, y, z, vx, vy, vz, left, flare = TrailWalk.fly(sparks, spark, age)
				local s = flying[spark]
				local new = s == nil
				if not s then
					s = splinter(sparks)
					flying[spark] = s
				end
				local here, way = Vector3.new(x, y, z), Vector3.new(vx, vy, vz)
				way = if way.Magnitude > 0.1 then way.Unit else Vector3.yAxis
				local l = s.line
				-- its tail begins under it, LEAD ahead of its middle, across to the camera
				local long = sparks.size[2]
				local across = way:Cross(eye - here)
				across = if across.Magnitude > 1e-3 then across.Unit else Vector3.xAxis
				s.ends[1].WorldPosition = here + across * sparks.tail.width / 2
				s.ends[2].WorldPosition = here - across * sparks.tail.width / 2
				l.a0.WorldPosition = here - way * long * (0.5 + TrailPieces.LEAD)
				l.a1.WorldPosition = here + way * long * (0.5 - TrailPieces.LEAD)
				l.beam.Width0, l.beam.Width1 = sparks.size[1] * flare, sparks.size[1] * flare
				local before = l.alpha
				seen(l, if left > 0.02 then left else 0)
				if l.alpha ~= before then -- the tail goes out with it
					s.trail.Transparency = NumberSequence.new(1 - (1 - sparks.tail.alpha) * (1 - l.alpha), 1)
				end
				local tone = age / spark.life
				if l.tone < 0 or tone - l.tone >= STEP_TINT then
					l.tone = tone
					l.beam.Color = ColorSequence.new(colorOf(TrailPieces.tint(sparks.colors, tone)))
				end
				if new then
					s.trail:Clear()
					s.trail.Enabled = true
				end
				if sparks.hit and not spark.hit and age >= spark.first then
					spark.hit = true
					local hx, hy, hz = TrailWalk.fly(sparks, spark, spark.first)
					flash(sparks.hit, Vector3.new(hx, hy + 0.1, hz))
				end
			end
			for spark, s in flying do
				if not up[spark] then
					flying[spark] = nil
					park(s)
				end
			end
		end

		if #curtains > 0 then
			local flat = Vector3.new(v.X, 0, v.Z)
			local on = running and flat.Magnitude > TrailWalk.RUN_SPEED
			untilLook -= dt
			if on and untilLook <= 0 then
				local first = untilLook < -LOOK * 3
				untilLook = LOOK
				local under = ground(at)
				local floor = if under and math.abs(under.Y - feet) <= HOP then under.Y else feet
				hem = if first or math.abs(floor - hem) > HOP then floor else hem + (floor - hem) * 0.5
			end
			local way = if on then flat.Unit else root.CFrame.LookVector
			for _, c in curtains do
				local spec = c.spec
				local show_ = on and not (spec.soft and lowNow)
				if show_ then
					local side = TrailWalk.sway(spec, state.run)
					local mid = Vector3.new(at.X, hem + spec.low, at.Z)
						+ Vector3.new(-way.Z, 0, way.X) * side
						- way * spec.behind
					c.hem.WorldPosition = mid
					c.top.WorldPosition = mid + Vector3.yAxis * spec.height
				end
				if c.trail.Enabled ~= show_ then
					c.trail.Enabled = show_
				end
			end
		end
	end

	function self.low(low: boolean)
		lowNow = low
		state.low = low
	end

	function self.stop()
		home:Destroy()
	end
	return self
end

return TrailFx
