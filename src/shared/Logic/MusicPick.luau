--!strict
-- Which music plays now (owner 2026-12-08, Data/Music). Pure (Lune): MusicController gathers the situation, this picks
-- the track id (a key of Data/Music.tracks) or a map's own asset id, nil = silence.
--
-- Order: a cutscene (its mood's track) > a dungeon boss fight (the boss bar is up) > the world boss fight while the
-- player stands in its circle > the character screen > the map (its own `music` id, else Music.BY_MAP, else the
-- biome's track).

local Maps = require("../Data/Maps")
local Music = require("../Data/Music")

export type Situation = {
	phase: string?, -- State session.phase ("select" | "playing")
	map: string?, -- character.location.map
	scene: string?, -- the cutscene on screen (Data/Cutscenes id)
	bossFight: boolean?, -- a dungeon boss fight (State `boss`)
	bossId: string?, -- audit lochy 2026-12-15: that boss (its own track, Music.BY_BOSS)
	ids: { [string]: string }?, -- the uploaded ids (default Data/AudioIds; tests)
	worldBossHere: boolean?, -- the world boss is up and the player stands in its circle
}

-- What to play: `track` (Data/Music.tracks key) or `id` (a map's own rbxassetid); both nil = silence.
export type Pick = { track: string?, id: string? }

local MusicPick = {}

-- The track of a cutscene by its mood (Music.SCENE_MOOD, default calm).
function MusicPick.sceneTrack(sceneId: string): string
	return Music.MOOD_TRACK[Music.SCENE_MOOD[sceneId] or "calm"]
end

-- The music of a map: its own id, else its map entry, else its biome's track.
function MusicPick.mapPick(mapId: string?): Pick
	local map = if mapId then Maps.get(mapId) else nil
	if not map then
		return {}
	end
	if map.music ~= "" then
		return { id = map.music }
	end
	return { track = Music.BY_MAP[map.id] or Music.BY_BIOME[map.biome] }
end

function MusicPick.pick(s: Situation): Pick
	if s.scene then
		return { track = MusicPick.sceneTrack(s.scene) }
	end
	if s.phase ~= nil and s.phase ~= "playing" then
		return { track = "menu" }
	end
	if s.bossFight then
		local own = if s.bossId then Music.BY_BOSS[s.bossId] else nil
		return { track = if own and Music.idOf(own, s.ids) then own else "boss" }
	end
	if s.worldBossHere then
		return { track = "worldboss" }
	end
	return MusicPick.mapPick(s.map)
end

-- The same pick (no change of music).
function MusicPick.same(a: Pick, b: Pick): boolean
	return a.track == b.track and a.id == b.id
end

return MusicPick
