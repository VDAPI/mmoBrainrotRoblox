--!strict
-- The figures of a film scene (Data/FilmScenes), pure: `figures` makes the crowd up from its seed (outfits, weapons,
-- mounts, pets, lanes, speeds, casts), the same list on the server that builds the bodies and on the client that moves
-- them; `at` says where a figure is at second t of the action. Nobody walks in step: every walker has its own lane
-- offset, speed and starting point, every fighter its own rhythm. Randomness only from Logic/Rng.

local Cosmetics = require("../Data/Cosmetics")
local FilmScenes = require("../Data/FilmScenes")
local Rng = require("./Rng")

type Scene = FilmScenes.Scene
type Figure = FilmScenes.Figure
type Kit = FilmScenes.Kit
type Point = FilmScenes.Point

export type Pose = { x: number, z: number, dx: number, dz: number, speed: number }

local FilmStage = {}

local function distance(a: Point, b: Point): number
	return math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
end

function FilmStage.pathLength(path: { Point }): number
	local total = 0
	for i = 2, #path do
		total += distance(path[i - 1], path[i])
	end
	return total
end

-- The point `s` studs along the path (held at its ends).
function FilmStage.along(path: { Point }, s: number): (number, number)
	local left = math.max(s, 0)
	for i = 2, #path do
		local a, b = path[i - 1], path[i]
		local d = distance(a, b)
		if left <= d and d > 0 then
			return a[1] + (b[1] - a[1]) * left / d, a[2] + (b[2] - a[2]) * left / d
		end
		left -= d
	end
	local last = path[#path]
	return last[1], last[2]
end

-- How far along its path a figure is at t, its way (1 there, -1 back) and whether it moves. Heroes and riders stop at
-- the end; strollers (`turns`) pause and come back.
local function progress(figure: Figure, length: number, t: number, turns: boolean): (number, number, boolean)
	local go = t - figure.wait
	if figure.speed <= 0 or length <= 0 or go <= 0 then
		return math.min(figure.start, length), 1, false
	end
	local run = figure.start + go * figure.speed
	if not turns then
		return math.min(run, length), 1, run < length
	end
	local pause = FilmScenes.PAUSE * figure.speed
	local s = run % (2 * (length + pause))
	if s < length then
		return s, 1, true
	elseif s < length + pause then
		return length, 1, false
	elseif s < 2 * length + pause then
		return 2 * length + pause - s, -1, true
	end
	return 0, -1, false
end

-- Where a figure with a path is at second t of the action: the point, the way it faces and its speed.
function FilmStage.at(figure: Figure, t: number, turns: boolean?): Pose
	local path = figure.path
	local length = FilmStage.pathLength(path)
	local s, way, moving = progress(figure, length, t, turns == true)
	local x, z = FilmStage.along(path, s)
	local dx, dz = 0, -1
	if length > 0 then
		-- the way over a few studs of path: a corner is a turn, not a snap
		local half = FilmScenes.TURN / 2
		local ax, az = FilmStage.along(path, math.max(0, math.min(s, length) - half))
		local bx, bz = FilmStage.along(path, math.min(length, s + half))
		dx, dz = (bx - ax) * way, (bz - az) * way
	elseif figure.face then
		dx, dz = figure.face[1] - x, figure.face[2] - z
	end
	local size = math.sqrt(dx * dx + dz * dz)
	if size < 1e-3 then
		dx, dz, size = 0, -1, 1
	end
	return { x = x, z = z, dx = dx / size, dz = dz / size, speed = if moving then figure.speed else 0 }
end

-- A spot round a boss at (0, 0) whose owner's way is the unit (fx, fz): `polar` = degrees off that way, studs off the
-- body of `radius`.
function FilmStage.round(polar: { number }, radius: number, fx: number, fz: number): (number, number)
	local a = math.rad(polar[1])
	local r = radius + polar[2]
	return (fx * math.cos(a) - fz * math.sin(a)) * r, (fx * math.sin(a) + fz * math.cos(a)) * r
end

-- The same for a hero of a `win` take (Data/FilmScenes.WIN): `spot` = studs to the side, studs off the body.
function FilmStage.abreast(spot: { number }, radius: number, fx: number, fz: number): (number, number)
	local r = radius + spot[2]
	return fx * r - fz * spot[1], fz * r + fx * spot[1]
end

-- The second hero `i` cheers at in a `win` take that began at `from`: one after another.
function FilmStage.cheers(from: number, i: number): number
	return from + 0.7 + (i - 1) * 0.25
end

-- The crowd ---------------------------------------------------------------------------------------------------------

-- Deals `list` out in a shuffled order and starts over only when all of it went.
local function dealer<T>(rng: Rng.Rng, list: { T }): () -> T
	local order: { T } = {}
	return function(): T
		if #order == 0 then
			order = rng:shuffle(table.clone(list))
		end
		return table.remove(order) :: T
	end
end

-- The same for outfits, asked for a sex ("f" / "m"): the next one cut for it (one without a sex fits both), all of
-- them dealt before one comes again.
local function tailor(rng: Rng.Rng, list: { string }): (string) -> string
	local order: { string } = {}
	return function(sex: string): string
		for _ = 1, 2 do
			for i = #order, 1, -1 do
				local def = Cosmetics.get(order[i])
				local body = if def then def.body else nil
				if body == nil or body == sex then
					return table.remove(order, i) :: string
				end
			end
			order = rng:shuffle(table.clone(list))
		end
		return list[1]
	end
end

-- A weapon effect for three in ten; not at the head of a staff, where it hides the face (trial 2026-12-30). The dice fall
-- the same for every class, so the rest of the crowd stays as it was.
local function glow(rng: Rng.Rng, class: string): string?
	local fx = if rng:chance(0.3) then rng:pick(FilmScenes.WEAPON_FX) else nil
	return if class == "Warrior" or class == "Hunter" then fx else nil
end

local function kits(rng: Rng.Rng, count: number, pets: number, mounted: (number) -> boolean): { Kit }
	local class = dealer(rng, FilmScenes.CLASSES)
	local names = { m = dealer(rng, FilmScenes.NAMES.m), f = dealer(rng, FilmScenes.NAMES.f) }
	local pet = dealer(rng, FilmScenes.PETS)
	local mount = dealer(rng, FilmScenes.MOUNTS)
	-- men and women by turns
	local faces: { [string]: { number } } = { m = {}, f = {} }
	for i = FilmScenes.HERO_LOOKS + 1, #FilmScenes.LOOKS do
		table.insert(faces[FilmScenes.sexOf(i)], i)
	end
	local face = { m = dealer(rng, faces.m), f = dealer(rng, faces.f) }
	local outfits: { [string]: (string) -> string } = {}
	local arms: { [string]: () -> { string } } = {}
	-- (by the list, not by the dictionary: its order must not change the crowd)
	for _, id in FilmScenes.CLASSES do
		outfits[id] = tailor(rng, FilmScenes.WARDROBE[id].outfits)
		arms[id] = dealer(rng, FilmScenes.WARDROBE[id].arms)
	end
	local out: { Kit } = {}
	for i = 1, count do
		local id = class()
		local arm = arms[id]()
		local ride = if mounted(i) then mount() else nil
		local sex = if i % 2 == 0 then "m" else "f"
		local who = if sex == "f" then face.f() else face.m()
		table.insert(out, {
			class = id,
			name = if sex == "f" then names.f() else names.m(),
			outfit = outfits[id](sex),
			weapon = arm[1],
			offhand = arm[2],
			level = rng:pick(FilmScenes.LEVELS),
			rarity = rng:pick(FilmScenes.RARITIES),
			fx = glow(rng, id),
			mount = if ride then ride[1] else nil,
			skin = if ride then ride[2] else nil,
			pet = if not ride and rng:chance(pets) then pet() else nil,
			face = who,
		})
	end
	return out
end

local function plain(kit: Kit, path: { Point }): Figure
	return { kit = kit, path = path, speed = 0, start = 0, wait = 0, casts = {}, emotes = {} }
end

-- A fighter's casts over `seconds`, in its own rhythm.
local function rhythm(rng: Rng.Rng, class: string, seconds: number, target: { [string]: any }): { FilmScenes.Cast }
	local skills = FilmScenes.FIGHT[class].skills
	local out = {}
	local t = rng:float(0.2, 1.8)
	local i = rng:int(1, #skills)
	while t < seconds do
		local cast: any = { at = t, skill = skills[(i - 1) % #skills + 1] }
		for key, value in target do
			cast[key] = value
		end
		table.insert(out, cast)
		i += 1
		t += rng:float(FilmScenes.CAST_GAP[1], FilmScenes.CAST_GAP[2])
	end
	return out
end

local function stroll(rng: Rng.Rng, crowd: FilmScenes.Crowd, seconds: number): { Figure }
	local lanes = crowd.lanes or {}
	local spots = crowd.spots or {}
	local standing = if #spots > 0 then math.floor(crowd.count * (crowd.idle or 0) + 0.5) else 0
	local riding = crowd.mounts or 0
	local walkers = crowd.count - standing
	local people = kits(rng, crowd.count, crowd.pets or 0, function(i)
		return i > standing and i <= standing + math.floor(walkers * riding + 0.5)
	end)
	local out = {}
	for i, kit in people do
		if i <= standing then
			-- twos and threes: the people of one spot stand round it and look at each other
			local spot = spots[(i - 1) % #spots + 1]
			local round = math.floor((i - 1) / #spots)
			local a = math.rad(120 * round + 37 * ((i - 1) % #spots) + rng:float(-20, 20))
			local r = rng:float(2.6, 3.6)
			local figure = plain(kit, { { spot[1] + math.cos(a) * r, spot[2] + math.sin(a) * r } })
			figure.face = spot
			local t = rng:float(0.5, 5)
			while t < seconds do
				table.insert(figure.emotes, { at = t, id = rng:pick(FilmScenes.TALK) })
				t += rng:float(5, 11)
			end
			table.insert(out, figure)
		else
			local lane = lanes[(i - standing - 1) % #lanes + 1]
			local a, b = lane.a, lane.b
			if rng:chance(0.5) then
				a, b = b, a
			end
			local length = distance(a, b)
			local side = rng:float(-lane.width / 2, lane.width / 2)
			local nx, nz = -(b[2] - a[2]) / length * side, (b[1] - a[1]) / length * side
			local bend = rng:float(-2, 2)
			local figure = plain(kit, {
				{ a[1] + nx, a[2] + nz },
				{ (a[1] + b[1]) / 2 + nx + bend, (a[2] + b[2]) / 2 + nz + bend },
				{ b[1] + nx, b[2] + nz },
			})
			figure.speed = if kit.mount
				then rng:float(14, 20)
				elseif rng:chance(0.4) then rng:float(14, 16)
				else rng:float(6, 8)
			figure.start = rng:float(0, length * 0.8)
			table.insert(out, figure)
		end
	end
	return out
end

local COLUMN_GAP = 13 -- studs between two pairs
local COLUMN_SIDE = 6 -- studs off the middle

local function column(rng: Rng.Rng, crowd: FilmScenes.Crowd): { Figure }
	local path: { Point } = crowd.path or {}
	local out = {}
	for i, kit in
		kits(rng, crowd.count, 0, function()
			return true
		end)
	do
		local pair = math.floor((i - 1) / 2)
		local side = (if i % 2 == 1 then 1 else -1) * ((crowd.side or COLUMN_SIDE) + rng:float(-0.4, 0.8))
		local shifted = {}
		for j, p in path do
			local from = path[math.max(j - 1, 1)]
			local to = path[math.min(j + 1, #path)]
			local size = math.max(distance(from, to), 1e-3)
			table.insert(shifted, {
				p[1] - (to[2] - from[2]) / size * side,
				p[2] + (to[1] - from[1]) / size * side,
			})
		end
		local figure = plain(kit, shifted)
		figure.speed = (crowd.speed or 40) * rng:float(0.98, 1.02)
		-- the leader (a hero) starts 26 studs in, the pairs behind it
		figure.start = math.max(0, 20 - pair * COLUMN_GAP + rng:float(-3, 3))
		-- a pair that would start before the path sets off that much later
		figure.wait = math.max(0, (pair * COLUMN_GAP - 20) / figure.speed)
		table.insert(out, figure)
	end
	return out
end

local function ring(rng: Rng.Rng, crowd: FilmScenes.Crowd, seconds: number): { Figure }
	local out = {}
	local people = kits(rng, crowd.count, crowd.pets or 0, function()
		return false
	end)
	for i, kit in people do
		local fight = FilmScenes.FIGHT[kit.class]
		-- the heroes hold the front (within 60 degrees); the crowd the rest of the ring
		local share = (i - 0.5) / #people
		local figure = plain(kit, {})
		figure.polar = { 72 + share * 216 + rng:float(-7, 7), fight.off + rng:float(0, 4) }
		figure.casts = rhythm(rng, kit.class, seconds, { boss = true })
		table.insert(out, figure)
	end
	return out
end

local function hunt(rng: Rng.Rng, crowd: FilmScenes.Crowd, scene: Scene, seconds: number): { Figure }
	local packs = scene.packs or {}
	local use = crowd.packs or {}
	local out = {}
	local people = kits(rng, crowd.count, crowd.pets or 0, function()
		return false
	end)
	for i, kit in people do
		local n = use[(i - 1) % #use + 1]
		local pack = packs[n]
		local fight = FilmScenes.FIGHT[kit.class]
		local turn = math.floor((i - 1) / #use)
		-- the party of one pack spreads over the side the camera's hero stands on
		local a = math.rad(55 + turn * 55 + (n * 23) % 40 + rng:float(-12, 12))
		local r = math.min(fight.off, 15) + pack.spread * 0.7 + rng:float(0, 2)
		local figure = plain(kit, { { pack.at[1] + math.cos(a) * r, pack.at[2] + math.sin(a) * r } })
		figure.face = pack.at
		figure.casts = rhythm(rng, kit.class, seconds, { pack = n })
		table.insert(out, figure)
	end
	-- the first fighter of a pack no hero kills ends it: once near the end, again and again in a long hud scene
	if scene.hud then
		for i = 1, math.min(#use, #out) do
			for j, cast in out[i].casts do
				if j % 4 == 0 then
					cast.kill = true
				end
			end
		end
	end
	return out
end

-- Every figure of the scene: its heroes first (the first one is what the cameras are about), then the crowd.
function FilmStage.figures(scene: Scene): { Figure }
	local out: { Figure } = {}
	for _, hero in scene.heroes do
		table.insert(out, hero)
	end
	local crowd = scene.crowd
	if not crowd then
		return out
	end
	local rng = Rng.new(crowd.seed)
	local seconds = FilmScenes.length(scene)
	local made: { Figure }
	if crowd.plan == "stroll" then
		made = stroll(rng, crowd, seconds)
	elseif crowd.plan == "column" then
		made = column(rng, crowd)
	elseif crowd.plan == "ring" then
		made = ring(rng, crowd, seconds)
	else
		made = hunt(rng, crowd, scene, seconds)
	end
	for _, figure in made do
		table.insert(out, figure)
	end
	return out
end

-- Whether the figures of the scene turn round at the end of their path (strollers).
function FilmStage.turns(scene: Scene, figure: Figure): boolean
	return figure.hero ~= true and scene.crowd ~= nil and scene.crowd.plan == "stroll"
end

function FilmStage.visible(figure: Figure, t: number): boolean
	local window = figure.window
	return window == nil or (t >= window[1] and t < window[2])
end

-- The casts whose time lies in (from, to] of the action.
function FilmStage.due(figure: Figure, from: number, to: number): { FilmScenes.Cast }
	local out = {}
	for _, cast in figure.casts do
		if cast.at > from and cast.at <= to then
			table.insert(out, cast)
		end
	end
	return out
end

return FilmStage
