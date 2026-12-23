--!strict
-- Volumes of looped sounds while the scenes they belong to blend (2026-12-23, "dziwne przejścia dźwięków"): the rooms
-- of a cave, the two maps of a walked way, the dark of a tunnel. Pure (AmbienceController, MusicController).
--   * different sounds cross over at equal power (sqrt of the weight): a linear blend is audibly quieter half-way,
--   * a sound both scenes have keeps its volume the whole way instead of dipping or playing twice.

export type Part = { id: string, volume: number }
export type Scene = { weight: number, parts: { Part } }

local SoundMix = {}

-- Volume by sound id. The weights should sum to 1; an empty id and a scene without weight are left out. An id listed
-- twice in one scene counts once (the louder one).
function SoundMix.blend(scenes: { Scene }): { [string]: number }
	local power: { [string]: number } = {}
	for _, scene in scenes do
		if scene.weight > 0 then
			local own: { [string]: number } = {}
			for _, part in scene.parts do
				if part.id ~= "" and part.volume > 0 then
					own[part.id] = math.max(own[part.id] or 0, part.volume)
				end
			end
			for id, volume in own do
				power[id] = (power[id] or 0) + scene.weight * volume * volume
			end
		end
	end
	local out: { [string]: number } = {}
	for id, p in power do
		out[id] = math.sqrt(p)
	end
	return out
end

return SoundMix
