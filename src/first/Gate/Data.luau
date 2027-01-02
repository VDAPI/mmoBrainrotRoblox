--!strict
-- The data of the "Gate" look (start-R02 wczytywanie, audit P1-P7): asset ids, colours, text sizes and the tip pools
-- shared by the join screen (ReplicatedFirst/Loading) and the travel screen (WorldController). It lives in
-- ReplicatedFirst because the join screen runs before ReplicatedStorage.Shared has replicated; pure data, so Lune
-- tests read it (tests/gate.spec.luau keeps the copied ids equal to Data/MapLooks and Data/AudioIds).

local Data = {}

-- Hooks: 0 = not uploaded yet. LOGO is the owner's logo.png (docs/ASSETS.md "Ikona gry i miniatury"); LOGO_ASPECT its
-- width / height. BACKDROP is the style C render (the city gate in the evening, "C_wjazd"). With 0 the
-- title is drawn in the display font and the backdrop is FALLBACK_BACKDROP.
Data.LOGO = 106293970572063
Data.LOGO_ASPECT = 4
Data.BACKDROP = 132650071741591
-- The front face of the painted sky "miastoNoc" (Data/MapLooks.paintedSkies): the city's evening sky, the closest
-- uploaded picture to the cool dusk of docs/wyglad/STYL.md.
Data.FALLBACK_BACKDROP = 102369609065402
Data.FALLBACK_SKY = "miastoNoc"

-- The menu theme (Data/AudioIds vs_music_menu, Data/Music menu volume), quiet from the first second; MusicController's
-- own menu track takes over where it is (Loading hands the time position over).
Data.MUSIC = "rbxassetid://138723722836935"
Data.MUSIC_UPLOAD = "vs_music_menu"
Data.MUSIC_VOLUME = 0.4

-- Colours (hex): the cool dusk of STYL.md "UI: granat i łupek jako tło", gold accents, cream text.
Data.COLOR = (
	{
		night = "#0B1120", -- the shade over the backdrop, the screen's base
		panel = "#141D33",
		sunken = "#0E1526",
		text = "#F3EAD3",
		muted = "#C9C3B3",
		frame = "#B08A4E",
		gold = "#E8C25A",
		goldLight = "#FFF1C2",
		goldDeep = "#B8862E",
		ember = "#FF9A3C",
		emberLight = "#FFD27A",
	}
) :: { [string]: string }

-- Fixed text sizes in pixels (P5, docs/UI-ZASADY.md "Bez TextScaled"; Theme.TextSize Body 20, Small 17). A screen
-- larger than 1280 x 720 scales the whole block up (Gate), a phone never goes under these.
Data.SIZE = {
	title = 72, -- VAELTHORN
	mapTitle = 40, -- a map's name
	titleMin = 30, -- a long name shrinks down to this
	tagline = 22,
	status = 20,
	tip = 17,
	panelWidth = 760,
}

-- Timings (seconds)
Data.TRAVEL_SAFETY = 12 -- P3: the travel screen gives up only after the server's ground hold (Placement 10 s)
Data.TRAVEL_TIP_AFTER = 1.2 -- P6: a quick trip shows the map's name only; the tip comes after this
Data.TRAVEL_TIP_HOLD = 1.5 -- ...and once it shows it stays at least this long
-- 2027-01-01 (lagi: a second at 19 frames/s right after the cave's way out): the screen waits for SETTLE_CALM seconds
-- without a frame over SETTLE_FRAME (or twice the device's fastest one meanwhile, so a slow device does not wait for
-- nothing), SETTLE_MAX at the most. The next wave came up to 0.6 s after the last one (Studio, 2027-01-02).
Data.SETTLE_CALM = 0.6
Data.SETTLE_FRAME = 0.045
Data.SETTLE_MAX = 2.5
-- The world's entry under the join screen: the longest wait for the character and the end of its map transition
-- (ScreenController), and the life of the transition flag without its "done" (WorldController).
Data.ENTRY_SAFETY = 30
Data.TIP_EVERY = 6 -- the join screen's tips change

-- P4: two pools of tips. Up to BEGINNER_MAX_LEVEL the first steps (movement, quests, the map, the backpack, loot);
-- above it the later systems. A key listed in KEYED names a PC key: on a touch screen its "<key>.touch" twin shows,
-- or the tip is skipped when it has none.
Data.BEGINNER_MAX_LEVEL = 15
Data.TIPS_BEGINNER = {
	"tip.start.1",
	"tip.start.2",
	"tip.start.3",
	"tip.start.4",
	"tip.start.5",
	"tip.start.6",
	"tip.start.7",
	"tip.start.8",
	"tip.start.9",
}
Data.TIPS_LATE = { "tip.1", "tip.2", "tip.3", "tip.4", "tip.5", "tip.6", "tip.7", "tip.8", "tip.9", "tip.10" }
Data.KEYED = {
	["tip.start.3"] = true,
	["tip.start.4"] = true,
	["tip.start.5"] = true,
	["tip.start.9"] = true,
	["tip.7"] = true,
}

-- The pool for a level (nil = not known yet: a new player, the beginner pool).
function Data.pool(level: number?): { string }
	if level == nil or level <= Data.BEGINNER_MAX_LEVEL then
		return Data.TIPS_BEGINNER
	end
	return Data.TIPS_LATE
end

-- The key to show for a pool entry on this device: the entry, its touch twin, or nil (skip it). `has` says whether a
-- key exists (Util/Locale.has).
function Data.tipKey(entry: string, touch: boolean, has: (key: string) -> boolean): string?
	if not touch or not Data.KEYED[entry] then
		return entry
	end
	local twin = `{entry}.touch`
	return if has(twin) then twin else nil
end

return Data
