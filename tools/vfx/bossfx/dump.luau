--!nonstrict
-- Boss effects as a camera sees them (bossy.efekty): plays each scene on stage.luau with the game's own ground telegraph
-- and writes its six moments for render.py. The areas and times come from Data/Bosses and the boss scripts' numbers.
--   lune run tools/vfx/bossfx/dump.luau <out.json> [scene ...]
-- Coordinates: Roblox studs, the boss at the origin looking along -Z.

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local BossTuning = require("../../../src/shared/Data/BossTuning")
local Bosses = require("../../../src/shared/Data/Bosses")
local Config = require("../../../src/shared/Config")
local Stage = require("./stage")
local TelegraphCue = require("../../../src/shared/Logic/TelegraphCue")

local V, C = roblox.Vector3, roblox.CFrame
local hex = roblox.Color3.fromHex
local FIRE, ICE = hex("#FF7A1A"), hex("#7FD4FF") -- CombatFxController ELEMENT_COLORS
local PLAIN = hex(Config.Telegraph.cue.run) -- its TELEGRAPH_COLOR (a blow without an element)

local function attack(boss: string, id: string): any
	for _, a in (Bosses.get(boss) :: any).attacks do
		if a.id == id then
			return a
		end
	end
	error(id)
end

-- Cameras: behind a player at `z` studs in front of the boss (the player's own zoom), looking at the boss.
local function cam(px: number, pz: number, back: number, up: number, ty: number): any
	local d = V.new(px, 0, pz).Unit
	return { from = V.new(px, up, pz) + d * back, to = V.new(0, ty, 0) }
end

type Shot = { t: number, cam: any?, broken: boolean?, note: string }
local PASS = { l = 80, w = 12, windup = 2.2, height = 14, speed = 70 } -- BossScripts/vaelgrath

local function ring(boss: string, id: string, film: string, title: string, color: any, floor: string): any
	local a = attack(boss, id)
	local w = a.windup
	local out = cam(-12, -(a.radius + 5), 19, 17, 5)
	local safe = cam(3, -5.5, 21, 14, 4)
	return {
		boss = boss,
		film = film,
		title = title,
		floor = floor,
		event = { sh = "ring", r = a.radius, ir = a.inner, windup = w },
		color = color,
		fighters = { V.new(3, 0, -5.5), V.new(-12, 0, -(a.radius + 5)), V.new(-18, 0, 10) },
		shots = {
			{ t = w * 0.4, cam = out, note = "zapowiedź 40%" },
			{ t = w * 0.93, cam = out, note = "tuż przed ciosem" },
			{ t = w * 0.93, cam = safe, note = "tuż przed ciosem, gracz w bezpiecznym kręgu" },
			{ t = w + 0.13, cam = out, note = "cios +0,13 s" },
			{ t = w + 0.35, cam = safe, note = "cios +0,35 s, z bezpiecznego kręgu" },
			{ t = w + 0.85, cam = out, note = "cios +0,85 s" },
		},
	}
end

local function channel(boss: string, id: string, film: string, title: string, floor: string, view: any, spots: any): any
	local w = attack(boss, id).windup
	return {
		boss = boss,
		film = film,
		title = title,
		floor = floor,
		event = { r = attack(boss, id).radius, windup = w },
		fighters = spots,
		cam = view,
		shots = {
			{ t = w * 0.25, note = "zbieranie 25%" },
			{ t = w * 0.65, note = "zbieranie 65%" },
			{ t = w * 0.98, note = "zbieranie 98%" },
			{ t = w + 0.18, note = "cios +0,18 s" },
			{ t = w + 0.5, note = "cios +0,50 s" },
			{ t = w * 0.65 + 0.3, broken = true, note = "PRZERWANE przy 65%: +0,30 s" },
		},
	}
end

local function fury(boss: string, film: string, title: string, floor: string): any
	return {
		boss = boss,
		film = film,
		title = title,
		floor = floor,
		event = { r = BossTuning.arenaRadius.dungeon, windup = 0 },
		fighters = { V.new(-8, 0, -24), V.new(12, 0, -15), V.new(-24, 0, 6) },
		cam = cam(-8, -24, 24, 17, 5),
		shots = {
			{ t = 0.05, note = "+0,05 s" },
			{ t = 0.18, note = "+0,18 s" },
			{ t = 0.34, note = "+0,34 s" },
			{ t = 0.55, note = "+0,55 s" },
			{ t = 0.85, note = "+0,85 s" },
			{ t = 1.3, note = "+1,30 s" },
		},
	}
end

local HALL = { V.new(-7, 0, -25), V.new(14, 0, -18), V.new(-22, 0, -8) }
local SCENES: { [string]: any } = {
	deathRing = ring("morvane", "deathRing", "morvane_deathRing", "Pierścień śmierci (Morvane)", PLAIN, "crypt"),
	inferno = ring("azgor", "inferno", "azgor_inferno", "Piekielny krąg (Azgor)", FIRE, "forge"),
	glacialRing = ring(
		"vaelgrath",
		"glacialRing",
		"vaelgrath_glacialRing",
		"Lodowy pierścień (Vaelgrath)",
		ICE,
		"ice"
	),
	requiem = channel(
		"morvane",
		"requiem",
		"morvane_requiem",
		"Requiem Umarłych (Morvane)",
		"crypt",
		cam(-7, -25, 23, 16, 7),
		HALL
	),
	absoluteZero = channel(
		"vaelgrath",
		"absoluteZero",
		"vaelgrath_absoluteZero",
		"Zero Absolutne (Vaelgrath)",
		"ice",
		cam(-7, -25, 23, 14, 8),
		HALL
	),
	endlessWinter = channel(
		"hrimvald",
		"endlessWinter",
		"hrimvald_endlessWinter",
		"Wieczna Zima (Hrimvald)",
		"snow",
		cam(-14, -52, 30, 20, 20),
		{ V.new(-14, 0, -52), V.new(10, 0, -44), V.new(26, 0, -30) }
	),
	furyGrimrok = fury("grimrok", "grimrok_idle", "Szał Grimroka", "pit"),
	furyMorvane = fury("morvane", "morvane_idle", "Szał Morvane", "crypt"),
	furyAzgor = fury("azgor", "azgor_idle", "Szał Azgora", "forge"),
	furyVaelgrath = fury("vaelgrath", "vaelgrath_idle", "Szał Vaelgratha", "ice"),
	landing = {
		boss = "vaelgrath",
		film = "vaelgrath_glacialRing",
		title = "Lądowanie (Vaelgrath)",
		floor = "ice",
		event = { sh = "circle", r = 14, windup = 2.5, mechanic = "avoid" },
		color = ICE,
		drop = true,
		fighters = { V.new(-6, 0, -20), V.new(18, 0, -9), V.new(-20, 0, 4) },
		cam = cam(-6, -20, 24, 16, 5),
		shots = {
			{ t = 1.0, note = "zapowiedź 40%" },
			{ t = 2.35, note = "tuż przed ciosem" },
			{ t = 2.6, note = "cios +0,10 s" },
			{ t = 2.8, note = "cios +0,30 s" },
			{ t = 3.3, note = "cios +0,80 s" },
			{ t = 3.75, note = "cios +1,25 s" },
		},
	},
	flightPass = {
		boss = "vaelgrath",
		film = "vaelgrath_flight",
		title = "Lodowy Przelot (Vaelgrath)",
		floor = "ice",
		event = { sh = "line", l = PASS.l, w = PASS.w, windup = PASS.windup, mechanic = "avoid" },
		color = ICE,
		pass = true,
		fighters = { V.new(-13, 0, -14), V.new(3, 0, 6), V.new(11, 0, -20) },
		cam = { from = V.new(-34, 17, -34), to = V.new(0, 3, 2) },
		shots = {
			{ t = 0.9, note = "zapowiedź 40%" },
			{ t = 2.05, note = "tuż przed ciosem" },
			{ t = 2.3, note = "cios +0,10 s" },
			{ t = 2.65, note = "cios +0,45 s" },
			{ t = 3.05, note = "cios +0,85 s" },
			{ t = 3.6, note = "cios +1,40 s" },
		},
	},
}

local function vec(p: any): { number }
	return { p.X, p.Y, p.Z }
end

local function play(name: string, scene: any, broken: boolean, frames: { [number]: any })
	local ev = scene.event
	local boss, root = Stage.figure(scene.boss, V.zero, 8)
	local fighters = {}
	for _, p in scene.fighters do
		table.insert(fighters, { Character = Stage.figure("player", p, 3) })
	end
	local s = Stage.new({
		fighters = fighters,
		seed = 23,
		floor = hex(if scene.floor == "ice" then "#8FA9BC" else "#4A4650"),
	})
	local Fx = s.load("client/Vfx/BossFx")
	local area = if scene.pass then C.new(0, 0, PASS.l / 2) else C.new(0, 0, 0)
	local event = { cf = area, r = ev.r, ir = ev.ir, l = ev.l, w = ev.w }
	if ev.windup > 0 then
		Fx.wind(name, "k", Fx.ctx(event, ev.windup, boss, false))
	end
	if ev.sh then
		local info = { mechanic = ev.mechanic or "avoid", shape = ev.sh }
		local rim = TelegraphCue.rim(TelegraphCue.of(info))
		s.load("client/Vfx/GroundTelegraph").start({
			shape = ev.sh,
			dims = { r = ev.r, ir = ev.ir, l = ev.l, w = ev.w },
			area = area,
			windup = ev.windup,
			color = scene.color,
			rim = if rim then hex(rim) else nil,
			magic = scene.drop == nil and scene.pass == nil,
			low = false,
			rimWidth = Config.Telegraph.rimWidthAvoid,
		})
	end
	local fired = false
	local total = 0
	for _, shot in scene.shots do
		total = math.max(total, shot.t)
	end
	local breakAt = ev.windup * 0.65
	while s.now < total + 0.05 do
		local at = V.zero
		if scene.pass then
			-- it waits over the start, then flies the strip
			local d = math.clamp((s.now - ev.windup) * PASS.speed, 0, PASS.l)
			at = V.new(0, PASS.height, PASS.l / 2 - d)
		elseif scene.drop then
			at = V.new(0, PASS.height * math.clamp((ev.windup - s.now) / 0.35, 0, 1), 0)
		end
		root.CFrame = C.new(at + V.new(0, 8, 0))
		root.Position = root.CFrame.Position
		if not fired and s.now >= (if broken then breakAt else ev.windup) then
			fired = true
			if broken then
				Fx.cancel("k")
			else
				Fx.blow(name, "k", Fx.ctx(event, 0, boss, false))
			end
		end
		s.step()
		for i, shot in scene.shots do
			if (shot.broken == true) == broken and not frames[i] and s.now >= shot.t then
				local f = s.see()
				local view = shot.cam or scene.cam
				f.cam = { from = vec(view.from), to = vec(view.to) }
				f.note = shot.note
				f.bossAt = vec(at)
				f.pose = if broken
					then breakAt
					elseif scene.pass then s.now % 4
					elseif ev.windup == 0 then s.now
					else s.now
				f.fighters = {}
				for _, p in scene.fighters do
					table.insert(f.fighters, vec(p))
				end
				frames[i] = f
			end
		end
	end
	for _, e in s.errors do
		error(e)
	end
end

local out = process.args[1]
local list = {}
local wanted = {}
for i = 2, #process.args do
	wanted[process.args[i]] = true
end
local names = {}
for name in SCENES do
	table.insert(names, name)
end
table.sort(names)
for _, name in names do
	if next(wanted) == nil or wanted[name] then
		local scene = SCENES[name]
		local frames = {}
		play(name, scene, false, frames)
		for _, shot in scene.shots do
			if shot.broken then
				play(name, scene, true, frames)
				break
			end
		end
		table.insert(list, {
			id = name,
			boss = scene.boss,
			film = scene.film,
			title = scene.title,
			floor = scene.floor,
			fury = scene.event.windup == 0,
			frames = frames,
		})
		print(name, #frames)
	end
end
fs.writeFile(out, serde.encode("json", list))
