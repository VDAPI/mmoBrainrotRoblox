--!strict
-- The outfits won in the game (Ashen, Duskwood, the seasons, the VIP herald, the starter pack) on body B (2026-12-26,
-- docs/zespol/postac/NAGRODY.md): each is a shop outfit's layers (`base`) without some of its pieces, under a colour map
-- of its own, with one new rigid ornament. A cut like the starting outfits' (Data/StarterOutfits), so it takes the same
-- way through Data/OutfitsB and Util/BodyB; the woman wears the base's woman's cut and the same ornament.
--   id        its body B look (Data/OutfitsB.outfits; added there from this table)
--   cosmetic  its Data/Cosmetics id
--   off       the pieces of the base not worn (`lb_<base>_<piece>`)
--   cloth     the colour of its main cloth: the tint of its map (Util/BodyB.dye) until the player wears a dye
--   normal    its kit brings a normal map for the whole outfit (else the base's), tools/studio/import_dyes.luau
-- In the place: Assets.BodyB.kb_<id> (the ornament, wearing the maps) and dye_<id>, made from it by import_dyes. Until
-- both are there the look is not ready and the outfit's kit stands in, never the shop outfit in its own colours.
-- The numbers come from the pack's <id>.json (tools/postac/nagrody.py pack).

export type Reward = {
	id: string,
	cosmetic: string,
	base: string,
	off: { string },
	cloth: string,
	normal: boolean?,
}

local list: { Reward } = {
	{
		id = "nag_popiol_wojownik",
		cosmetic = "outfit_warrior_ashen",
		base = "zelazny_lord",
		off = { "helm", "peleryna" },
		cloth = "#7E736C",
	},
	{
		id = "nag_popiol_mag",
		cosmetic = "outfit_mage_ashen",
		base = "czarnoksieznik",
		off = { "ciernie", "piora" },
		cloth = "#443936",
	},
	{
		id = "nag_popiol_kaplan",
		cosmetic = "outfit_cleric_ashen",
		base = "kaplan_switu",
		off = { "aureola" },
		cloth = "#837C77",
		normal = true,
	},
	{
		id = "nag_popiol_lowca",
		cosmetic = "outfit_hunter_ashen",
		base = "lowca_nocy",
		off = { "kusza", "chusta" },
		cloth = "#7A361C",
		normal = true,
	},
	{
		id = "nag_bor_wojownik",
		cosmetic = "outfit_warrior_duskwood",
		base = "zakon_lampy",
		off = { "drzewce", "latarnia" },
		cloth = "#2C5342",
		normal = true,
	},
	{
		id = "nag_bor_mag",
		cosmetic = "outfit_mage_duskwood",
		base = "mag_szronu",
		off = { "krysztaly" },
		cloth = "#253F21",
		normal = true,
	},
	{
		id = "nag_bor_kaplan",
		cosmetic = "outfit_cleric_duskwood",
		base = "pielgrzym",
		off = { "kij", "torba" },
		cloth = "#787E61",
	},
	{
		id = "nag_bor_lowca",
		cosmetic = "outfit_hunter_duskwood",
		base = "wydmowy_biegacz",
		off = { "zawoj", "luk", "szarfy" },
		cloth = "#8C753F",
	},
	{
		id = "nag_szron",
		cosmetic = "outfit_s1_frostwarden",
		base = "pan_choragwi",
		off = { "choragiew" },
		cloth = "#3E5585",
		normal = true,
	},
	{
		id = "nag_alfa",
		cosmetic = "outfit_s2_alpha",
		base = "wladca_nocy",
		off = { "kolnierz" },
		cloth = "#2A2A45",
		normal = true,
	},
	{
		id = "nag_tropiciel",
		cosmetic = "outfit_s2_tracker",
		base = "wedrowiec",
		off = { "bagaz", "kapelusz" },
		cloth = "#BDB29D",
		normal = true,
	},
	{
		id = "nag_wilcza_noc",
		cosmetic = "outfit_s2_wolfnight",
		base = "wilcza_skora",
		off = { "leb", "kolczan" },
		cloth = "#3C3D66",
	},
	{
		id = "nag_herold",
		cosmetic = "outfit_vip_herald",
		base = "szlachcic",
		off = { "kolnierz" },
		cloth = "#254085",
	},
	{
		id = "nag_wedrowiec",
		cosmetic = "outfit_wayfarer",
		base = "uczen_akademii",
		off = { "pioro", "torba" },
		cloth = "#7C6849",
		normal = true,
	},
}

local RewardOutfits = { list = table.freeze(list) }

local byId: { [string]: Reward } = {}
for _, entry in list do
	byId[entry.id] = entry
end

function RewardOutfits.get(id: string?): Reward?
	return if id then byId[id] else nil
end

-- The ornament of a reward outfit: its kit in Assets.BodyB, its piece there and the body part it goes on.
function RewardOutfits.ornament(id: string): { kit: string, piece: string, part: string }
	return { kit = `kb_{id}`, piece = `lb_{id}_ozdoba__UpperTorso`, part = "UpperTorso" }
end

return table.freeze(RewardOutfits)
