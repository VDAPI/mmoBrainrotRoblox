--!strict
-- Owner 2026-12-08: the music (Data/Music) and which track plays where (Logic/MusicPick).

local fs = require("@lune/fs")

local Cutscenes = require("../src/shared/Data/Cutscenes")
local Maps = require("../src/shared/Data/Maps")
local Music = require("../src/shared/Data/Music")
local MusicPick = require("../src/shared/Logic/MusicPick")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Music (owner 2026-12-08)", function()
	it("every track is well formed and named in the pack's list", function()
		local text = fs.readFile("docs/DZWIEKI.md")
		local uploads: { [string]: string } = {}
		for id, track in Music.tracks do
			expect({ id, string.match(track.upload, "^vs_music_[%w_]+$") ~= nil }).toEqual({ id, true })
			expect({ id, track.volume > 0 and track.volume <= 1 }).toEqual({ id, true })
			expect({ id, #track.title > 0 }).toEqual({ id, true })
			expect({ id, string.find(text, track.upload, 1, true) ~= nil }).toEqual({ id, true })
			expect({ id, uploads[track.upload] }).toEqual({ id, nil }) -- one file, one track
			uploads[track.upload] = id
		end
	end)

	it("every map has music: its own id, its map entry or its biome's track", function()
		for id, map in Maps.byId do
			local pick = MusicPick.mapPick(id)
			local ok = pick.id ~= nil or (pick.track ~= nil and Music.tracks[pick.track] ~= nil)
			expect({ id, map.biome, ok }).toEqual({ id, map.biome, true })
		end
		expect(MusicPick.mapPick("arena_pit").track).toBe("arena")
		expect(MusicPick.mapPick("city").track).toBe("city")
		expect(MusicPick.mapPick("meadows_cave").track).toBe("cave")
		expect(MusicPick.mapPick("dungeon_ashen").track).toBe("dungeon")
		expect(MusicPick.mapPick(nil).track).toBe(nil)
		expect(MusicPick.mapPick("no_such_map").track).toBe(nil)
	end)

	it("every cutscene mood is a known scene and a known mood", function()
		for sceneId, mood in Music.SCENE_MOOD do
			expect({ sceneId, Cutscenes.get(sceneId) ~= nil }).toEqual({ sceneId, true })
			expect({ sceneId, Music.MOOD_TRACK[mood] ~= nil }).toEqual({ sceneId, true })
		end
		for _, track in Music.MOOD_TRACK do
			expect({ track, Music.tracks[track] ~= nil }).toEqual({ track, true })
		end
		expect(MusicPick.sceneTrack("ch1_open")).toBe("cutsceneEpic")
		expect(MusicPick.sceneTrack("morvane")).toBe("cutsceneDark")
		expect(MusicPick.sceneTrack("firstSpring")).toBe("cutscene")
	end)

	it("a scene beats a boss fight, a boss fight the world boss, the world boss the map", function()
		local base: MusicPick.Situation = { phase = "playing", map = "meadows" }
		expect(MusicPick.pick(base).track).toBe("meadows")
		expect(MusicPick.pick({ phase = "playing", map = "meadows", worldBossHere = true }).track).toBe("worldboss")
		expect(
			MusicPick.pick({ phase = "playing", map = "dungeon_meadows", bossFight = true, worldBossHere = true }).track
		).toBe("boss")
		expect(MusicPick.pick({ phase = "playing", map = "meadows", bossFight = true, scene = "morvane" }).track).toBe(
			"cutsceneDark"
		)
		expect(MusicPick.pick({ phase = "select", map = "meadows" }).track).toBe("menu")
		expect(MusicPick.pick({ phase = "select", scene = "ch1_open" }).track).toBe("cutsceneEpic")
		expect(MusicPick.same({ track = "city" }, { track = "city" })).toBe(true)
		expect(MusicPick.same({ track = "city" }, { id = "rbxassetid://1" })).toBe(false)
		expect(MusicPick.same({}, {})).toBe(true)
	end)

	it("a boss's own track plays once its file has an id (audit lochy 2026-12-15)", function()
		local fight: MusicPick.Situation =
			{ phase = "playing", map = "dungeon_ashen", bossFight = true, bossId = "azgor" }
		fight.ids = {}
		expect(MusicPick.pick(fight).track).toBe("boss")
		fight.ids = { vs_music_boss_azgor = "rbxassetid://7" }
		expect(MusicPick.pick(fight).track).toBe("boss_azgor")
		for bossId, track in Music.BY_BOSS do
			expect({ bossId, Music.tracks[track] ~= nil }).toEqual({ bossId, true })
		end
	end)

	it("a track without an uploaded id is silence", function()
		expect(Music.idOf("city", {})).toBe(nil)
		expect(Music.idOf("city", { vs_music_city = "rbxassetid://5" })).toBe("rbxassetid://5")
		expect(Music.idOf("nope", { vs_music_city = "rbxassetid://5" })).toBe(nil)
	end)
end)
