--!strict
-- The film scenes of /film <number> (Data/FilmScenes, Logic/FilmStage): everything they name exists and fits its class,
-- the crowd is the same on both sides, never a row of clones and never walks through walls.
local fs = require("@lune/fs")
local T = require("./Test")
local AdminArgs = require("../src/shared/Logic/AdminArgs")
local AdminCommands = require("../src/shared/Data/AdminCommands")
local Bosses = require("../src/shared/Data/Bosses")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local Classes = require("../src/shared/Data/Classes")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Emotes = require("../src/shared/Data/Emotes")
local FilmScenes = require("../src/shared/Data/FilmScenes")
local FilmShots = require("../src/shared/Data/FilmShots")
local FilmStage = require("../src/shared/Logic/FilmStage")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local HeadB = require("../src/shared/Data/HeadB")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local Mounts = require("../src/shared/Data/Mounts")
local MountsLogic = require("../src/shared/Logic/Mounts")
local Rarities = require("../src/shared/Data/Rarities")
local Skills = require("../src/shared/Data/Skills")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local en = require("../src/shared/Data/Localization/en") :: any
local pl = require("../src/shared/Data/Localization/pl") :: any

local function kitProblem(kit: FilmScenes.Kit): string?
	local class = Classes.get(kit.class)
	if not class then
		return `class {kit.class}`
	end
	if not table.find(class.weaponTypes, kit.weapon) then
		return `{kit.class} holds {kit.weapon}`
	end
	if kit.offhand and not table.find(class.offhandTypes, kit.offhand) then
		return `{kit.class} off-hand {kit.offhand}`
	end
	if kit.outfit and not CharacterLook.allowed(Cosmetics.get(kit.outfit) :: any, kit.class) then
		return `{kit.class} wears {kit.outfit}`
	end
	local cut = if kit.outfit then (Cosmetics.get(kit.outfit) :: any).body else nil
	if cut and cut ~= FilmScenes.sexOf(kit.face or FilmScenes.HEROES[kit.class].face) then
		return `{kit.outfit} is cut for {cut}`
	end
	for kind, id in { weapon = kit.fx, pet = kit.pet, mountskin = kit.skin, aura = kit.aura } :: { [string]: string } do
		local def = Cosmetics.get(id)
		if not def or def.kind ~= kind then
			return `{kind} {id}`
		end
	end
	if kit.mount and not Mounts.get(kit.mount) then
		return `mount {kit.mount}`
	end
	if kit.skin then
		local def = Cosmetics.get(kit.skin) :: any
		if def.mount and def.mount ~= kit.mount then
			return `{kit.skin} on {tostring(kit.mount)}`
		end
	end
	if kit.rarity and not Rarities.get(kit.rarity) then
		return "rarity"
	end
	return nil
end

T.describe("FilmScenes", function()
	T.it("numbers the scenes 1..n, found by number, by id and in turn", function()
		for i, scene in FilmScenes.list do
			T.expect(scene.n).toBe(i)
			T.expect(FilmScenes.get(tostring(i))).toBe(scene)
			T.expect(FilmScenes.get(scene.id)).toBe(scene)
			T.expect(FilmScenes.next(i)).toBe(FilmScenes.list[i % #FilmScenes.list + 1])
			T.expect(en[`film.scene.{i}`] ~= nil and pl[`film.scene.{i}`] ~= nil).toBe(true)
			-- a scene's word never hides a shot or a set of the older /film
			T.expect(FilmShots.resolve(scene.id, "Warrior")).toBe(nil)
		end
		T.expect(FilmScenes.get("0")).toBe(nil)
		T.expect(FilmScenes.get("world")).toBe(nil)
	end)

	T.it("plays a hud scene in Polish, then in English, a camera scene once", function()
		local played = {}
		local n, lang = 0, nil :: string?
		for _ = 1, 23 do
			local scene, l = FilmScenes.after(n, lang)
			n, lang = scene.n, l
			table.insert(played, `{n}{l or ""}`)
		end
		T.expect(table.concat(played, " "))
			.toBe("1 2 3 4 5 6 7 8 9 10 11 12 13pl 13en 14pl 14en 15pl 15en 16 17 18 19 20")
		T.expect((FilmScenes.after(20)).n).toBe(1)
	end)

	T.it("runs through every camera scene with /film all", function()
		local played = {}
		local scene = FilmScenes.selfFrom(1)
		while scene do
			table.insert(played, scene.n)
			scene = FilmScenes.selfFrom(scene.n + 1)
		end
		T.expect(table.concat(played, " ")).toBe("1 2 3 4 5 6 7 8 9 10 11 12 16 17 18 19 20")
		T.expect(FilmScenes.get(FilmScenes.ALL)).toBe(nil)
		T.expect(FilmShots.resolve(FilmScenes.ALL, "Warrior")).toBe(nil)
	end)

	T.it("plays every crowd scene also without its crowd", function()
		for _, scene in FilmScenes.list do
			local solo = FilmScenes.solo(scene)
			T.expect(FilmScenes.get(solo.id)).toBe(solo)
			T.expect(solo.n).toBe(scene.n)
			T.expect(#FilmStage.figures(solo)).toBe(#scene.heroes)
			T.expect(#solo.takes).toBe(#scene.takes)
			T.expect(FilmScenes.solo(solo)).toBe(solo)
		end
	end)

	T.it("names only what the game has", function()
		for _, scene in FilmScenes.list do
			if scene.boss then
				T.expect(Bosses.get(scene.boss) ~= nil).toBe(true)
			else
				T.expect(Maps.get(scene.map :: string) ~= nil).toBe(true)
				T.expect(scene.stand ~= nil).toBe(true)
			end
			for _, pack in scene.packs or {} :: { FilmScenes.Pack } do
				T.expect(Monsters.get(pack.monster) ~= nil).toBe(true)
			end
			for i, figure in FilmStage.figures(scene) do
				local problem = kitProblem(figure.kit)
				if problem then
					error(`scene {scene.n} figure {i}: {problem}`)
				end
				for _, cast in figure.casts do
					local skill = Skills.get(cast.skill) :: any
					if not skill or skill.type == "passive" then
						error(`scene {scene.n}: skill {cast.skill}`)
					end
					if cast.pack then
						T.expect((scene.packs :: any)[cast.pack] ~= nil).toBe(true)
					end
				end
				for _, emote in figure.emotes do
					T.expect(Emotes.get(emote.id) ~= nil).toBe(true)
				end
			end
		end
	end)

	T.it("ends a boss scene with its heroes abreast, nobody hidden behind another", function()
		for _, scene in FilmScenes.list do
			for i, take in scene.takes do
				if take.win then
					T.expect(scene.boss ~= nil and i == #scene.takes).toBe(true)
					T.expect(#scene.heroes).toBe(#FilmScenes.WIN)
				end
			end
		end
		for _, radius in { 3, 8, 16 } do
			for i, spot in FilmScenes.WIN do
				local x, z = FilmStage.abreast(spot, radius, 0, 1)
				T.expect(math.abs(x) - math.abs(spot[1]) < 0.01 and math.abs(z - radius - spot[2]) < 0.01).toBe(true)
				for k = 1, i - 1 do
					T.expect(math.abs(spot[1] - FilmScenes.WIN[k][1]) >= 1.7).toBe(true)
				end
			end
		end
	end)

	T.it("gives every camera scene takes with a camera and every played scene none", function()
		for _, scene in FilmScenes.list do
			if scene.hud then
				T.expect(#scene.takes).toBe(0)
				T.expect(FilmScenes.length(scene) >= 60).toBe(true)
			else
				T.expect(#scene.takes >= 1).toBe(true)
				T.expect(#scene.heroes >= 1).toBe(true)
			end
			for _, take in scene.takes do
				local camera = take.camera
				local keyed = camera.pos ~= nil and camera.look ~= nil
				T.expect(keyed or camera.orbit ~= nil or camera.follow ~= nil).toBe(true)
				T.expect(camera.focus ~= "boss" or scene.boss ~= nil).toBe(true)
			end
		end
	end)
end)

T.describe("FilmStage", function()
	T.it("makes the same crowd every time, no bigger than the picture stays smooth with", function()
		for _, scene in FilmScenes.list do
			local a, b = FilmStage.figures(scene), FilmStage.figures(scene)
			T.expect(a).toEqual(b)
			T.expect(#a - #scene.heroes <= FilmScenes.MAX_CROWD).toBe(true)
		end
	end)

	T.it("never makes clones: no two of a crowd share outfit and weapon, a name or a face", function()
		for _, scene in FilmScenes.list do
			local seen: { [any]: boolean } = {}
			for i, figure in FilmStage.figures(scene) do
				if i > #scene.heroes then
					local kit = figure.kit
					for _, key in { `{kit.outfit}/{kit.weapon}`, kit.name :: any, kit.face :: any } do
						if seen[key] then
							error(`scene {scene.n}: {key} twice`)
						end
						seen[key] = true
					end
				end
			end
		end
	end)

	T.it("gives everyone a whole face the game has, and no two of a scene the same", function()
		for i in FilmScenes.LOOKS do
			local look = FilmScenes.look(i) :: any
			local clean = CharacterLook.normalize(look) :: any
			for _, field in CharacterLook.FIELDS do
				if field.key ~= "body" and field.key ~= "build" and clean[field.key] ~= look[field.key] then
					error(`look {i}: {field.key} {tostring(look[field.key])}`)
				end
			end
			T.expect(HeadB.faces[look.face] ~= nil).toBe(true)
		end
		for _, scene in FilmScenes.list do
			for i, figure in FilmStage.figures(scene) do
				local face = figure.kit.face
				T.expect(face ~= nil and FilmScenes.LOOKS[face] ~= nil).toBe(true)
				T.expect((face :: number <= FilmScenes.HERO_LOOKS) == (i <= #scene.heroes)).toBe(true)
			end
		end
	end)

	T.it("fills a crowd with men and women", function()
		for _, scene in FilmScenes.list do
			local women, all = 0, 0
			for i, figure in FilmStage.figures(scene) do
				if i > #scene.heroes then
					all += 1
					women += if FilmScenes.sexOf(figure.kit.face) == "f" then 1 else 0
				end
			end
			if all >= 8 then
				T.expect(women >= all * 0.25 and women <= all * 0.75).toBe(true)
			end
		end
	end)

	T.it("moves without jumps and not in step", function()
		for _, scene in FilmScenes.list do
			local speeds: { [number]: number } = {}
			for i, figure in FilmStage.figures(scene) do
				if #figure.path > 0 then
					local turns = FilmStage.turns(scene, figure)
					local last = FilmStage.at(figure, 0, turns)
					for step = 1, 200 do
						local pose = FilmStage.at(figure, step * 0.1, turns)
						local moved = math.sqrt((pose.x - last.x) ^ 2 + (pose.z - last.z) ^ 2)
						if moved > figure.speed * 0.1 + 0.01 then
							error(`scene {scene.n} figure {i} jumps {moved} at {step * 0.1}`)
						end
						T.expect(pose.dx * pose.dx + pose.dz * pose.dz).toBeNear(1, 1e-6)
						last = pose
					end
					if not figure.hero and figure.speed > 0 then
						T.expect(speeds[figure.speed]).toBe(nil)
						speeds[figure.speed] = i
					end
				end
			end
		end
	end)

	T.it("keeps figures apart when an action starts", function()
		for _, scene in FilmScenes.list do
			local figures = FilmStage.figures(scene)
			for i, a in figures do
				for j = i + 1, #figures do
					local b = figures[j]
					if #a.path > 0 and #b.path > 0 and not a.window and not b.window then
						local p, q = FilmStage.at(a, 0), FilmStage.at(b, 0)
						-- (a rider that sets off later waits off the picture's side of the path)
						if a.wait == 0 and b.wait == 0 then
							local away = math.sqrt((p.x - q.x) ^ 2 + (p.z - q.z) ^ 2)
							if away < 1.5 then
								error(`scene {scene.n}: figures {i} and {j} stand in each other ({away})`)
							end
						end
					end
				end
			end
		end
	end)

	T.it("keeps everyone on open, gentle ground", function()
		for _, scene in FilmScenes.list do
			local map = scene.map
			if map and MapTerrain.has(map) then
				for i, figure in FilmStage.figures(scene) do
					if #figure.path > 0 then
						local turns = FilmStage.turns(scene, figure)
						local before: number? = nil
						for step = 0, 24 do
							local pose = FilmStage.at(figure, step * 0.25, turns)
							local open = if map == "city"
								then TownTerrain.isOpen(pose.x, pose.z)
								else MapTerrain.walkable(map, pose.x, pose.z, 1)
							if not open then
								error(`scene {scene.n} figure {i} walks into something at {pose.x}, {pose.z}`)
							end
							local height = MapTerrain.height(map, pose.x, pose.z) or 0
							if before and math.abs(height - before) > math.max(figure.speed * 0.25, 1) * 0.7 then
								error(`scene {scene.n} figure {i} meets a cliff at {pose.x}, {pose.z}`)
							end
							before = height
						end
					end
				end
			end
		end
	end)

	T.it("shows one figure at a time where a scene swaps them", function()
		for _, n in { 11, 12, 17 } do
			local scene = FilmScenes.get(n) :: FilmScenes.Scene
			local figures = FilmStage.figures(scene)
			for t = 0, FilmScenes.length(scene), 0.05 do
				local shown = 0
				for _, figure in figures do
					shown += if FilmStage.visible(figure, t) then 1 else 0
				end
				T.expect(shown).toBe(1)
			end
		end
	end)

	T.it("stands a figure round the boss on the owner's side at 0 degrees", function()
		local x, z = FilmStage.round({ 0, 3 }, 5, 0, 1)
		T.expect(x).toBeNear(0, 1e-9)
		T.expect(z).toBeNear(8, 1e-9)
		local bx, bz = FilmStage.round({ 180, 3 }, 5, 0, 1)
		T.expect(bx).toBeNear(0, 1e-9)
		T.expect(bz).toBeNear(-8, 1e-9)
	end)

	T.it("hands out every cast once", function()
		local scene = FilmScenes.get(5) :: FilmScenes.Scene
		local figure = scene.heroes[1]
		local n = 0
		for step = 0, 99 do
			n += #FilmStage.due(figure, step * 0.1, (step + 1) * 0.1)
		end
		T.expect(n).toBe(#figure.casts)
	end)
end)

-- (the mount looks a scene names are made for their mount)
T.describe("FilmScenes mounts", function()
	T.it("puts only looks made for a mount on it", function()
		for _, pair in FilmScenes.MOUNTS do
			if pair[2] then
				T.expect(MountsLogic.skinFits(pair[2], pair[1], { [pair[2]] = true })).toBe(true)
			end
		end
	end)

	-- Trial 5 (2027-01-01): a fourth argument the command did not know made the server refuse every "go": no damage
	-- numbers, no pack that attacks.
	T.it("sends only steps the /film command takes", function()
		local command = AdminCommands.get("film")
		local source = fs.readFile("src/client/Controllers/FilmController.luau")
		local sent = 0
		for list in string.gmatch(source, 'Net%.Invoke%("AdminRun", "film", (%b{})%)') do
			sent += 1
			local args = {}
			for _ in string.gmatch(string.sub(list, 2, -2) .. ",", "[^,]+,") do
				table.insert(args, "x")
			end
			local ok, _, err = AdminArgs.validate((command :: any).args, args)
			T.expect(if ok then "" else `{list}: {err}`).toBe("")
		end
		T.expect(sent >= 5).toBe(true)
	end)
end)
