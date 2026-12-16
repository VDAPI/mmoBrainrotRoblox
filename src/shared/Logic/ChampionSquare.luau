--!strict
-- 2026-12-16: the Champions' Square (pvp.plac v04, owner: 100/100) as the arena's and the tournament's Hall of Fame.
-- The model (Data/Town/models.luau "placCzempionow", geometry and the `fame` spots in Data/Town/Models/
-- city_champions_01) has two boards by its stair and eight plinths round the Champions' Fire: four for the 1v1
-- winners of the arena brackets (west), four for the tournament champions (east), in Data/Arena BRACKETS order. Each
-- plinth carries the bronze statue of its champion's class (Assets.Kit.city.city_champion_<class>) with the name on a
-- carved plaque, or stands empty ("Czeka na czempiona"). World/ChampionSquare builds it; this is the pure part.

local Classes = require("../Data/Classes")
local Town = require("../Data/Town")

local ChampionSquare = {}

ChampionSquare.ID = "placCzempionow"

-- The hall names World/Layouts/city gives the Hall of Fame surfaces (tags `<name>Board`, `<name>Plinth`), by the
-- square's hall ids.
ChampionSquare.HALLS = { arena = "ArenaFame", tourney = "TourneyFame" } :: { [string]: string }

-- The banner on an empty plinth: the arena's bronze, the tournament's gold (Logic/TownGen/Props fameHall emblems).
local HALL_COLOR: { [string]: string } = { arena = "#B07A4A", tourney = "#F2C14E" }

-- The square's model placement and its Hall of Fame data (nil if the plan has no square model).
function ChampionSquare.model(): Town.TownModel?
	return Town.model(ChampionSquare.ID)
end

-- The class id (Data/Classes: "Warrior", "Hunter", "Mage", "Cleric") of a plaque's `ClassKey`: the arena writes the
-- leaderboard key ("@class.Warrior.name", Logic/Leaderboard.classKey), the tournament the raw class ("warrior" or
-- "Warrior"). Nil for anything else.
function ChampionSquare.classOf(key: any): string?
	if type(key) ~= "string" or key == "" then
		return nil
	end
	local lower = string.lower(key)
	for _, id in Classes.order do
		local low = string.lower(id)
		if lower == low or string.find(lower, "class." .. low .. ".", 1, true) or lower == "@class." .. low then
			return id
		end
	end
	return nil
end

-- Where the statue of `class` stands on a plinth: the Blender point of its box's bottom centre (the statue's feet on
-- the plinth's top, its box offset turned with it) and the turn about z (degrees, the plinth's own: the figure looks
-- the way the plinth's front does, at the fire). Nil without the class's statue data.
function ChampionSquare.statueSpot(
	fame: Town.TownModelFame,
	plinth: { p: { number }, rot: number, top: number },
	class: string
): ({ number }?, number)
	local statue = fame.statues[class]
	if not statue then
		return nil, 0
	end
	local r = math.rad(plinth.rot)
	local c, s = math.cos(r), math.sin(r)
	local cx, cy = statue.centre[1], statue.centre[2]
	return {
		plinth.p[1] + cx * c - cy * s,
		plinth.p[2] + cx * s + cy * c,
		plinth.top + statue.centre[3],
	},
		plinth.rot
end

-- The banner colour under a plaque: the champion's class colour, the hall's own on an empty plinth.
function ChampionSquare.bannerColor(hall: string, class: string?): string
	local def = class and Classes.get(class)
	if def then
		return def.color
	end
	return HALL_COLOR[hall] or "#8A8A8A"
end

return ChampionSquare
