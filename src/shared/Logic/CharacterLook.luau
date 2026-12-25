--!strict
-- Class looks (DESIGN-17 §9a, S132), pure: the procedural garments, the creator choices and their validation, the
-- one place that turns a character (class, face / skin / hair, the class outfit of the account, the dye, the avatar
-- switch) into what Util/AvatarBuild draws (`resolve`), the class outfits of the account, the cost of a look change
-- and the scales of the Roblox avatar. Used by the server (CosmeticService, CharacterService through its description
-- provider), the windows (creator, wardrobe, look window) and AccountSchema (migration 9). Looks only: nothing here
-- changes a number of the game.

local BodyLooks = require("../Data/BodyLooks")
local ClassLooks = require("../Data/ClassLooks")
local ClassKit = require("./ClassKit")
local Config = require("../Config")
local CosmeticRules = require("./CosmeticRules")
local Cosmetics = require("../Data/Cosmetics")
local HairTint = require("./HairTint")
local OutfitDye = require("./OutfitDye")
local StarterOutfits = require("../Data/StarterOutfits")

type Def = Cosmetics.Def
type OutfitSpec = ClassLooks.OutfitSpec

local CharacterLook = {}

-- Slots of the body a garment sits on (the same names the armour layers will use later, Data/ClassLooks.layers).
CharacterLook.SLOTS =
	table.freeze({ "head", "face", "back", "chest", "shoulders", "arms", "hands", "waist", "legs", "feet" })

export type GarmentDef = { slot: string, pieces: number, role: string, hidesHair: boolean? }

local function g(slot: string, pieces: number, role: string, hidesHair: boolean?): GarmentDef
	return table.freeze({ slot = slot, pieces = pieces, role = role, hidesHair = hidesHair })
end

-- Every procedural garment: slot, parts drawn, default colour role, whether it covers the hair.
-- Util/AvatarBuild draws every name here; tests/classlooks.spec checks every look uses only these.
CharacterLook.GARMENTS = table.freeze({
	-- the outfits before S132 (Data/Cosmetics `parts`)
	hood = g("head", 2, "main", true), -- owner 2026-10-21: a round hood and its tail
	crown = g("head", 1, "second"),
	halo = g("head", 1, "second"),
	horns = g("head", 2, "second"),
	mask = g("face", 1, "second"),
	cape = g("back", 1, "second"),
	pauldrons = g("shoulders", 2, "second"),
	-- class looks and class outfits (S132)
	breastplate = g("chest", 2, "metal"),
	plate_pauldrons = g("shoulders", 2, "metal"),
	gauntlets = g("hands", 2, "metal"),
	greaves = g("legs", 2, "metal"),
	belt = g("waist", 1, "leather"),
	robe_skirt = g("legs", 8, "main"), -- owner 2026-10-21: a flared skirt of 8 panels
	holy_symbol = g("chest", 2, "second"),
	sash = g("waist", 1, "trim"),
	stole = g("chest", 2, "second"),
	leather_vest = g("chest", 1, "leather"),
	quiver_back = g("back", 2, "leather"),
	bracers = g("arms", 2, "leather"),
	boots = g("feet", 4, "leather"), -- owner 2026-10-21: shoes and shin cuffs
	high_collar = g("shoulders", 1, "main"),
	belt_book = g("waist", 2, "leather"),
	shoulder_mantle = g("shoulders", 1, "second"),
	helm_crest = g("head", 2, "metal", true),
	fur_mantle = g("shoulders", 1, "second"),
	fur_collar = g("shoulders", 1, "second"),
	spectacles = g("face", 2, "metal"),
	wreath = g("head", 1, "second"),
	frost_crystals = g("shoulders", 2, "trim"),
	glow_seams = g("chest", 2, "trim"),
	ember_arrows = g("back", 1, "trim"),
	amulet = g("chest", 1, "trim"),
	tabard = g("chest", 1, "trim"),
	chain_mail = g("chest", 1, "metal"),
	-- hairstyles (Data/ClassLooks.HAIRS style -> hair_<style>)
	hair_short = g("head", 1, "hair"),
	hair_long = g("head", 2, "hair"),
	hair_ponytail = g("head", 2, "hair"),
	hair_braid = g("head", 2, "hair"),
	hair_topknot = g("head", 2, "hair"),
	hair_curly = g("head", 2, "hair"),
	hair_swept = g("head", 2, "hair"),
	hair_shaved = g("head", 1, "hair"),
} :: { [string]: GarmentDef })

-- Parts of the S122 Cloak of Luring (CosmeticLook.applyLure: the cape and its hem), for the piece budget.
CharacterLook.LURE_PIECES = 2

export type Look = ClassLooks.Look

-- W10: the fields of a look, each with the list of its choices (Data/ClassLooks.FIELDS; owner 2026-12-07: the head
-- detail last).
CharacterLook.FIELDS = ClassLooks.FIELDS

-- Owner 2026-12-07: the order of the look's fields in the arguments of CreateCharacter (after slot, class, name) and
-- SetCharacterLook (Net/Definitions): the W10 fields, the body code, the head detail, the eye colour (owner
-- 2026-12-08), the sex (owner 2026-12-25; a new field goes at the end).
CharacterLook.WIRE = table.freeze({
	"face",
	"skin",
	"hair",
	"hairColor",
	"brows",
	"beard",
	"build",
	"paint",
	"paintColor",
	"body",
	"detail",
	"eyes",
	"sex", -- owner 2026-12-25: "f", nothing for a man
})

-- The look's fields in WIRE order (a list of strings or nils, `n` = #WIRE) for Net.Invoke(..., table.unpack(t, 1, t.n)).
function CharacterLook.toWire(look: any): { n: number, [number]: string? }
	local src: any = if type(look) == "table" then look else {}
	local out: any = { n = #CharacterLook.WIRE }
	for i, key in CharacterLook.WIRE do
		out[i] = if type(src[key]) == "string" then src[key] else nil
	end
	return out
end

-- The look of the arguments in WIRE order (`args[i]`); a missing field is nil (a caller fills it).
function CharacterLook.fromWire(args: { any }): { [string]: any }
	local out: { [string]: any } = {}
	for i, key in CharacterLook.WIRE do
		local value = args[i]
		out[key] = if type(value) == "string" then value else nil
	end
	return out
end

-- Owner 2026-12-25, the man / woman switch ------------------------------------------------------------------------
-- A look's sex is "f" (a woman) or nil (a man, every save from before). The two share nothing of these fields:
CharacterLook.SEX_FIELDS = table.freeze({ "face", "hair", "brows", "beard" })

function CharacterLook.savedSex(look: any): string?
	return if type(look) == "table" and look.sex == "f" then "f" else nil
end

local function choicesOf(sex: string?): { [string]: { any } }
	local out: { [string]: { any } } = {}
	for _, field in ClassLooks.FIELDS do
		if field.key == "beard" and sex == "f" then
			out.beard = table.freeze({ ClassLooks.beardById.beard_none })
		elseif table.find(CharacterLook.SEX_FIELDS, field.key) then
			local list: { any } = {}
			for _, entry in field.list do
				if entry.sex == sex then
					table.insert(list, entry)
				end
			end
			out[field.key] = table.freeze(list)
		else
			out[field.key] = field.list
		end
	end
	return table.freeze(out)
end
local MEN, WOMEN = choicesOf(nil), choicesOf("f")

-- The choices of a field (CharacterLook.FIELDS key) for a man or a woman: the one list the game picks from.
function CharacterLook.choices(field: string, sex: string?): { any }
	return (if sex == "f" then WOMEN else MEN)[field] or {}
end

function CharacterLook.defaultLook(sex: string?): Look
	return if sex == "f" then ClassLooks.DEFAULT_LOOK_F else ClassLooks.DEFAULT_LOOK
end

local function known(field: { key: string, list: { any } }, value: any, sex: string?): boolean
	if type(value) ~= "string" then
		return false
	end
	for _, entry in CharacterLook.choices(field.key, sex) do
		if entry.id == value then
			return true
		end
	end
	return false
end

-- Hair fixes 2026-10-31: the hair colours (Data/ClassLooks.HAIR_COLORS ids, in their order) each hairstyle offers. A
-- Roblox hair whose texture has its own colour (Data/BodyLooks.hairs `tone`: dark, red, pink) is only nudged toward
-- the colour, and a tint only darkens: it offers the colours its texture reaches (Logic/HairTint.REACH). Every other
-- hairstyle offers them all.
local hairColorIds: { [string]: { string } } = {}
for _, hair in ClassLooks.HAIRS do
	local def = BodyLooks.hairs[hair.id]
	local ids: { string } = {}
	for _, c in ClassLooks.HAIR_COLORS do
		if not (def and def.tone) or HairTint.reach(c.color :: string, def.tone) <= HairTint.REACH then
			table.insert(ids, c.id)
		end
	end
	hairColorIds[hair.id] = table.freeze(ids)
end

local allColorIds: { string } = {}
for _, c in ClassLooks.HAIR_COLORS do
	table.insert(allColorIds, c.id)
end
table.freeze(allColorIds)

-- The colours the Roblox hair of a hairstyle reaches (its texture's tone, above).
function CharacterLook.textureHairColors(hairId: string): { string }
	return hairColorIds[hairId] or hairColorIds[ClassLooks.DEFAULT_LOOK.hair]
end

-- Owner 2026-12-08 night: the face kit's hairstyles take any colour (Data/BodyLooks.kitHair), so every hairstyle offers
-- the whole palette; without them the Roblox hairs' limits (textureHairColors).
function CharacterLook.hairColors(hairId: string): { string }
	if BodyLooks.kitHair then
		return allColorIds
	end
	return CharacterLook.textureHairColors(hairId)
end

-- The colour `colorId` when `offered` has it, else the offered one that looks nearest (HairTint.distance).
function CharacterLook.nearestHairColor(offered: { string }, colorId: string): string
	if table.find(offered, colorId) then
		return colorId
	end
	local want = ClassLooks.hairColorById[colorId]
	if not want then
		return offered[1]
	end
	local best, bestDistance = offered[1], math.huge
	for _, id in offered do
		local distance = HairTint.distance(want.color, ClassLooks.hairColorById[id].color)
		if distance < bestDistance then
			best, bestDistance = id, distance
		end
	end
	return best
end

-- The hair colour `colorId` when the hairstyle offers it, else the offered one that looks nearest.
function CharacterLook.fitHairColor(hairId: string, colorId: string): string
	return CharacterLook.nearestHairColor(CharacterLook.hairColors(hairId), colorId)
end

-- Owner 2026-12-07, the body editor ----------------------------------------------------------------------------

-- The body notches of a look (Data/BodyLooks.sliders, in their order): every field a whole number inside its
-- slider's range. The code of the standard body:
local function zeros(): string
	local parts = table.create(#BodyLooks.sliders, "0")
	return table.concat(parts, ",")
end
CharacterLook.BODY_DEFAULT = zeros()
local BODY_MAX_LEN = 60

local function bounds(i: number): (number, number)
	local slider = BodyLooks.sliders[i]
	local steps = BodyLooks.BODY_STEPS
	return slider.min or -steps, slider.max or steps
end

local function clean(n: any, i: number): number
	local v = tonumber(n)
	if v == nil or v ~= v or v == math.huge or v == -math.huge then
		v = 0
	end
	local lo, hi = bounds(i)
	return math.clamp(math.round(v :: number), lo, hi) + 0 -- + 0: never -0
end

-- The notches of `value` (a body code), sanitized: a malformed code is the standard body, a field is rounded and
-- clamped to its slider. Owner 2026-12-08: a code from before (Data/BodyLooks.LEGACY_BODY, five fields) becomes
-- today's notches with the same scales, to the nearest notch. Always a new list of #BodyLooks.sliders numbers.
function CharacterLook.bodyNotches(value: any): { number }
	local out: { number } = table.create(#BodyLooks.sliders, 0)
	if type(value) ~= "string" or #value > BODY_MAX_LEN then
		return out
	end
	local parts = string.split(value, ",")
	local legacy = BodyLooks.LEGACY_BODY
	if #parts == #legacy.ranges and #parts ~= #BodyLooks.sliders then
		for i, range in legacy.ranges do
			local old = tonumber(parts[i])
			if old == nil or old ~= old or old == math.huge or old == -math.huge then
				old = 0
			end
			local scale = math.clamp(math.round(old :: number), -legacy.steps, legacy.steps) * range / legacy.steps
			out[i] = clean(scale * BodyLooks.BODY_STEPS / BodyLooks.sliders[i].range, i)
		end
		return out
	end
	if #parts ~= #BodyLooks.sliders then
		return out
	end
	for i = 1, #BodyLooks.sliders do
		out[i] = clean(parts[i], i)
	end
	return out
end

-- The canonical code of a list of notches (sanitized like bodyNotches; a missing notch is 0).
function CharacterLook.bodyCode(notches: { any }): string
	local parts: { string } = {}
	for i = 1, #BodyLooks.sliders do
		parts[i] = tostring(clean(if type(notches) == "table" then notches[i] else nil, i))
	end
	return table.concat(parts, ",")
end

-- Whether `value` is a body code a client may send: nil (keep / the standard body) or exactly #sliders whole numbers,
-- each inside its slider.
function CharacterLook.bodyValid(value: any): boolean
	if value == nil then
		return true
	end
	if type(value) ~= "string" or #value > BODY_MAX_LEN then
		return false
	end
	local parts = string.split(value, ",")
	if #parts ~= #BodyLooks.sliders then
		return false
	end
	for i, part in parts do
		local n = tonumber(part)
		local lo, hi = bounds(i)
		if n == nil or n ~= math.floor(n) or n < lo or n > hi then
			return false
		end
	end
	return true
end

local function sliderIndex(key: string): number
	for i, slider in BodyLooks.sliders do
		if slider.key == key then
			return i
		end
	end
	error(`CharacterLook: no body slider {key}`)
end
local HEIGHT, WIDTH, DEPTH, HEAD, PROPORTION =
	sliderIndex("height"), sliderIndex("width"), sliderIndex("depth"), sliderIndex("head"), sliderIndex("proportion")
local BODY_TYPE, SLENDER = sliderIndex("bodyType"), sliderIndex("slender")

-- A scale to 4 decimals (1 + 5 x 0.01 is the same number as 1.05 in the data; stable catalog keys).
local function round4(x: number): number
	return math.round(x * 10000) / 10000
end

-- The scale of a notch: 1 + n x range / steps for a two-sided slider, n x range / steps for a one-sided one.
local function factor(notches: { number }, i: number): number
	local slider = BodyLooks.sliders[i]
	local part = notches[i] * slider.range / BodyLooks.BODY_STEPS
	return if slider.min == 0 then part else 1 + part
end

-- `bodyType` / `slender` = the Roblox BodyTypeScale / ProportionScale (0 = the classic block figure).
export type BodyScales = {
	height: number,
	width: number,
	depth: number,
	head: number,
	bodyType: number,
	slender: number,
}

-- The scales of a body code over the standard body: height, width x proportion, depth x proportion (inside
-- BodyLooks.limits), head, and the two shape scales.
function CharacterLook.bodyScales(value: any): BodyScales
	local notches = CharacterLook.bodyNotches(value)
	local proportion = factor(notches, PROPORTION)
	local limits = BodyLooks.limits
	return {
		height = round4(factor(notches, HEIGHT)),
		width = round4(math.clamp(factor(notches, WIDTH) * proportion, limits.width[1], limits.width[2])),
		depth = round4(math.clamp(factor(notches, DEPTH) * proportion, limits.depth[1], limits.depth[2])),
		head = round4(factor(notches, HEAD)),
		bodyType = round4(math.clamp(factor(notches, BODY_TYPE), 0, 1)),
		slender = round4(math.clamp(factor(notches, SLENDER), 0, 1)),
	}
end

-- The three sliders of the look picker (2026-12-23, docs/zespol/kreator/okno/OKNO.md): the height, the build (the width
-- and the depth together) and the head, -BODY_STEPS..BODY_STEPS. The other notches come with a silhouette and stay
-- until the build is moved.
CharacterLook.BODY_SLIDERS = table.freeze({ "height", "build", "head" })

function CharacterLook.bodySlider(body: any, key: string): number
	if key ~= "build" then
		return CharacterLook.bodyNotches(body)[sliderIndex(key)]
	end
	-- the middle of the width and the depth the body really has, the proportion included
	local scales = CharacterLook.bodyScales(body)
	local steps = BodyLooks.BODY_STEPS
	local middle = (scales.width + scales.depth) / 2 - 1
	return math.clamp(math.round(middle * steps / BodyLooks.sliders[WIDTH].range), -steps, steps)
end

function CharacterLook.withBodySlider(body: any, key: string, notch: number): string
	local notches = CharacterLook.bodyNotches(body)
	if key == "build" then
		notches[WIDTH], notches[DEPTH] = notch, notch
		notches[PROPORTION], notches[BODY_TYPE], notches[SLENDER] = 0, 0, 0
	else
		notches[sliderIndex(key)] = notch
	end
	return CharacterLook.bodyCode(notches)
end

-- The body code with an old `build` (W10, Data/BodyLooks.builds) folded into its width and depth notches.
local function foldBuild(code: string, buildId: string): string
	local build = BodyLooks.builds[buildId]
	if not build or (build.width == 1 and build.depth == 1) then
		return code
	end
	local notches = CharacterLook.bodyNotches(code)
	local steps = BodyLooks.BODY_STEPS
	notches[WIDTH] += math.round((build.width - 1) * steps / BodyLooks.sliders[WIDTH].range)
	notches[DEPTH] += math.round((build.depth - 1) * steps / BodyLooks.sliders[DEPTH].range)
	return CharacterLook.bodyCode(notches)
end

-- A valid look: every field an existing id of Data/ClassLooks, else the default one. Always a new table, every field
-- set. W10: a save from before W10 has an S132 hair id (style and colour, Data/ClassLooks.LEGACY_HAIRS) and no
-- beard / paint: the beard and the freckles of its face become those choices; nothing else changes. Hair fixes
-- 2026-10-31: a removed or renamed hairstyle becomes its nearest one (LEGACY_HAIRS), and a hair colour the
-- hairstyle does not offer the nearest offered one (brows and beard follow it). Owner 2026-12-25: a face, a hairstyle,
-- brows or a beard of the other sex becomes the default one of the look's sex.
function CharacterLook.normalize(look: any): Look
	local src: any = if type(look) == "table" then look else {}
	local sex = CharacterLook.savedSex(src)
	local d = CharacterLook.defaultLook(sex) :: any
	local out: any = { sex = sex }
	for _, field in CharacterLook.FIELDS do
		out[field.key] = if known(field, src[field.key], sex) then src[field.key] else d[field.key]
	end
	local legacy = if sex == nil and type(src.hair) == "string" then ClassLooks.LEGACY_HAIRS[src.hair] else nil
	if legacy then
		out.hair = legacy[1]
		if src.hairColor == nil and legacy[2] then
			out.hairColor = legacy[2]
		end
	end
	out.hairColor = CharacterLook.fitHairColor(out.hair, out.hairColor)
	local face = ClassLooks.faceById[out.face]
	if face and src.beard == nil and face.legacyBeard then
		out.beard = face.legacyBeard
	end
	if face and src.paint == nil and face.legacyPaint then
		out.paint = face.legacyPaint
	end
	-- owner 2026-12-07: the body code, sanitized; an old build lives on in the notches (the same scales)
	out.body = foldBuild(CharacterLook.bodyCode(CharacterLook.bodyNotches(src.body)), out.build)
	out.build = d.build
	return out :: Look
end

-- `look` as a man or a woman: the choices the two do not share (SEX_FIELDS) are `picks`, else the default ones; the rest
-- stays (owner 2026-12-25: the switch).
function CharacterLook.withSex(look: any, sex: string?, picks: any?): Look
	local out = table.clone(CharacterLook.normalize(look)) :: any
	local from: any = if type(picks) == "table" then picks else CharacterLook.defaultLook(sex)
	out.sex = if sex == "f" then "f" else nil
	for _, key in CharacterLook.SEX_FIELDS do
		out[key] = from[key]
	end
	return CharacterLook.normalize(out)
end

-- Whether a look sent by a client is valid: a table whose every field (CharacterLook.FIELDS) names an existing entry
-- of the look's sex, the hair colour one its hairstyle offers.
function CharacterLook.isValid(look: any): (boolean, string?)
	if type(look) ~= "table" then
		return false, "look.error.bad"
	end
	if look.sex ~= nil and look.sex ~= "f" then
		return false, "look.error.bad"
	end
	for _, field in CharacterLook.FIELDS do
		if not known(field, look[field.key], look.sex) then
			return false, "look.error.bad"
		end
	end
	if not table.find(CharacterLook.hairColors(look.hair), look.hairColor) then
		return false, "look.error.bad"
	end
	if not CharacterLook.bodyValid(look.body) then
		return false, "look.error.bad"
	end
	return true, nil
end

-- Whether two looks are the same (every field, after normalize).
function CharacterLook.same(a: any, b: any): boolean
	local x, y = CharacterLook.normalize(a) :: any, CharacterLook.normalize(b) :: any
	for _, field in CharacterLook.FIELDS do
		if x[field.key] ~= y[field.key] then
			return false
		end
	end
	return x.body == y.body and x.sex == y.sex
end

-- W10: a random valid look (`roll()` in [0, 1), Logic/Rng in the game): a natural skin tone, a painted face one time
-- in three.
-- Owner 2026-12-07: only free choices (a premium one is bought first). `allow(field, id)` leaves out a choice the place
-- cannot show yet (the creator: Util/AvatarBuild.hairAvailable). Owner 2026-12-25: a man or a woman (`sex`).
function CharacterLook.random(roll: () -> number, allow: ((field: string, id: string) -> boolean)?, sex: string?): Look
	local out: any = { sex = sex }
	for _, field in CharacterLook.FIELDS do
		local list: { any } = {}
		for i, entry in CharacterLook.choices(field.key, sex) do
			local free = entry.cosmetic == nil and (field.key ~= "skin" or i <= CharacterLook.NATURAL_SKINS)
			if free and (allow == nil or allow(field.key, entry.id)) then
				table.insert(list, entry)
			end
		end
		local count = #list
		out[field.key] = list[math.clamp(math.floor(roll() * count) + 1, 1, count)].id
	end
	if roll() >= 1 / 3 then
		out.paint = "paint_none"
	end
	out.hairColor = CharacterLook.fitHairColor(out.hair, out.hairColor)
	-- the rolled build becomes body notches (normalize), the rest of the body stays standard
	return CharacterLook.normalize(out)
end

-- The first skins of Data/ClassLooks.SKINS are natural tones (the fantasy ones follow; owner 2026-12-07: twelve).
CharacterLook.NATURAL_SKINS = 12

-- Owner 2026-12-07 (look shop) ---------------------------------------------------------------------------------

local choiceIndex: { [string]: { [string]: any } } = {}
for _, field in ClassLooks.FIELDS do
	local byId: { [string]: any } = {}
	for _, entry in field.list do
		byId[entry.id] = entry
	end
	choiceIndex[field.key] = byId
end

-- The "look" cosmetic that unlocks the choice `id` of `field` (Data/ClassLooks `paid`), nil for a free choice.
function CharacterLook.choiceCosmetic(field: string, id: any): Def?
	local byId = choiceIndex[field]
	local entry = if byId and type(id) == "string" then byId[id] else nil
	local cosmetic = if entry then entry.cosmetic else nil
	return if type(cosmetic) == "string" then Cosmetics.get(cosmetic) else nil
end

export type Locked = { field: string, choice: string, cosmetic: string }

-- The premium choices of `look` the account does not own (`owned` = account.cosmetics.owned), in FIELDS order.
-- `keep` (the character's current look): a choice it wears already stays allowed (a save from before the choice was
-- premium keeps it). A premium choice whose cosmetic is missing counts as locked.
function CharacterLook.locked(look: any, owned: { [string]: boolean }?, keep: any?): { Locked }
	local src: any = if type(look) == "table" then look else {}
	local current: any = if type(keep) == "table" then CharacterLook.normalize(keep) else nil
	local out: { Locked } = {}
	for _, field in CharacterLook.FIELDS do
		local id = src[field.key]
		local byId = choiceIndex[field.key]
		local entry = if type(id) == "string" then byId[id] else nil
		if entry and type(entry.cosmetic) == "string" and not (current and current[field.key] == id) then
			local def = Cosmetics.get(entry.cosmetic)
			if not def or not CosmeticRules.ownsIn(def, owned) then
				table.insert(out, { field = field.key, choice = id, cosmetic = entry.cosmetic })
			end
		end
	end
	return out
end

-- `look` (normalized) with every locked choice (CharacterLook.locked) set back to the default one.
function CharacterLook.unlocked(look: any, owned: { [string]: boolean }?, keep: any?): Look
	local out = table.clone(CharacterLook.normalize(look)) :: any
	local d = CharacterLook.defaultLook(CharacterLook.savedSex(out)) :: any
	for _, lock in CharacterLook.locked(out, owned, keep) do
		out[lock.field] = d[lock.field]
	end
	out.hairColor = CharacterLook.fitHairColor(out.hair, out.hairColor)
	return out :: Look
end

-- 2026-12-25: man or woman (character.look.sex); a look without the field is a man's.
function CharacterLook.sexOf(look: any): Cosmetics.Sex
	return if type(look) == "table" and look.sex == "f" then "f" else "m"
end

-- The sex the outfits of `look` have to fit; nil (every outfit fits) while the game has no switch (Config.SexSwitch;
-- `on` stands in for it in tests).
function CharacterLook.fitOf(look: any, on: boolean?): Cosmetics.Sex?
	local switched: boolean = if on ~= nil then on else Config.SexSwitch
	return if switched then CharacterLook.sexOf(look) else nil
end

-- The branch of account.cosmetics with the outfits worn per class: the woman's are her own, the man's (and everybody's
-- without a sex) stay where they were since S132.
function CharacterLook.outfitBranch(sex: string?): "classOutfits" | "classOutfitsF"
	return if sex == "f" then "classOutfitsF" else "classOutfits"
end

-- Whether `def` is an outfit the class `classId` may wear (a shared one, or one of that class); with `sex` (fitOf) also
-- cut for that sex.
function CharacterLook.allowed(def: Def?, classId: string?, sex: string?): boolean
	return def ~= nil
		and def.kind == "outfit"
		and (def.class == nil or def.class == classId)
		and (sex == nil or def.body == nil or def.body == sex)
end

-- The parts each outfit before S132 coloured (Util/CosmeticLook BODY_MAIN / BODY_SECOND); hands are "skin".
local LEGACY_BODY: { [string]: string } = {
	UpperTorso = "main",
	LowerTorso = "main",
	LeftUpperArm = "main",
	RightUpperArm = "main",
	LeftLowerArm = "second",
	RightLowerArm = "second",
	LeftHand = "skin",
	RightHand = "skin",
	LeftUpperLeg = "second",
	RightUpperLeg = "second",
	LeftLowerLeg = "second",
	RightLowerLeg = "second",
	LeftFoot = "second",
	RightFoot = "second",
}

-- The full outfit of a cosmetic: its `outfit`, or one built from the fields of the outfits before S132 (colour,
-- second colour, accessory parts).
function CharacterLook.outfitSpec(def: Def): OutfitSpec
	if def.outfit then
		return def.outfit
	end
	local garments: { ClassLooks.Garment } = {}
	for _, name in (def.parts or {}) :: { string } do
		table.insert(garments, { g = name })
	end
	return {
		colors = { main = def.color, second = def.color2 or def.color },
		body = LEGACY_BODY,
		garments = garments,
		shirt = 0,
		pants = 0,
	}
end

-- The class outfit the account wears on class `classId` and `sex` (fitOf of the character's look): the saved one when it
-- exists, is owned and allowed, else nil (= the default outfit of the class).
function CharacterLook.outfitOf(account: any, classId: string?, sex: string?): string?
	if type(account) ~= "table" or type(classId) ~= "string" then
		return nil
	end
	local cosmetics = account.cosmetics
	local worn = if type(cosmetics) == "table" then cosmetics[CharacterLook.outfitBranch(sex)] else nil
	local saved = if type(worn) == "table" then worn[classId] else nil
	local def = if type(saved) == "string" then Cosmetics.get(saved) else nil
	if not def or not CharacterLook.allowed(def, classId, sex) then
		return nil
	end
	if not CosmeticRules.ownsIn(def, if type(cosmetics.owned) == "table" then cosmetics.owned else nil) then
		return nil
	end
	return def.id
end

-- The body B look (Data/OutfitsB id) of the outfit `outfitId` on class `classId` (nil or not allowed = the class's own
-- outfit); nil for a look of the kits, which every dye recolours.
function CharacterLook.bodyBOf(outfitId: string?, classId: string?): string?
	local def = if outfitId then Cosmetics.get(outfitId) else nil
	if def and def.kind == "outfit" and CharacterLook.allowed(def, classId) then
		return if def.outfit then def.outfit.bodyB else nil
	end
	local classLook = if classId then ClassLooks.get(classId) else nil
	return if classLook then classLook.outfit.bodyB else nil
end

-- Catalog clothing 2026-11-01: a catalog item as a description wears it (Enum.AccessoryType name; `order` = the
-- layering order of a layered type, nil for a rigid one).
export type CatalogPiece = { id: number, type: string, layered: boolean, order: number? }
-- Dev try-on (/trylook, CosmeticService): catalog items over the look, procedural garments taken off, another body.
export type Trial = {
	pieces: { CatalogPiece }?, -- worn after the look's own items
	hide: { string }?, -- garments (`g` names) of the outfit not worn
	bare: boolean?, -- no garment of the outfit is worn (nor the plain shoes)
	hideHair: boolean?, -- no hairstyle
	body: { [string]: number }?, -- HumanoidDescription body part fields -> ids (a Head goes over the face's head)
}

export type LookInput = {
	classId: string,
	look: any,
	outfitId: string?,
	sex: string?, -- the sex `outfitId` has to fit, nil = the look's (fitOf); a try-on gives the outfit's own
	dye: any?,
	robloxAvatar: boolean,
	lure: boolean?,
	-- an outfit given directly (tests, tools) instead of `outfitId` / the class's default; used as it is
	spec: OutfitSpec?,
	trial: Trial?,
}
-- W10: the face of the look: the dynamic head and lashes (Data/BodyLooks.heads), the brows, the facial hair and the
-- face paint; `hair` = the hair colour (brows and beard take it)
export type FaceSpec = {
	id: string,
	head: number,
	lashes: number,
	brows: string,
	browsId: number,
	beard: string,
	paint: string,
	paintColor: string,
	hair: string,
	-- owner 2026-12-07: the head detail (Data/ClassLooks.DETAILS id; "detail_none" under a hood for a `top` one)
	detail: string,
	-- owner 2026-12-08: the eye colour (hex, Data/ClassLooks.EYE_COLORS), the tint of the face's iris image
	eyes: string,
}
-- `hooded`: under the hood or helmet of garments an outfit's Blender kit replaces; worn only while the kit is
-- (Util/AvatarBuild), the place without the kit's model draws the hood instead.
export type HairSpec = {
	id: string,
	catalog: number,
	asset: string?,
	style: string,
	color: string,
	hooded: boolean?,
}
-- `hidden`: not worn (covered by a catalog item of the outfit, `Garment.hides`, or taken off by a trial); previews still
-- draw it, as they draw the procedural garment of every catalog item.
export type GarmentSpec = { g: string, color: string, catalog: number, asset: string?, hidden: boolean? }
export type LookSpec = {
	mode: "class" | "avatar",
	sex: string?, -- owner 2026-12-25: "f" = a woman, on the woman's body B (Util/BodyB); nil in avatar mode
	skin: string?, -- hex; nil in avatar mode (the avatar keeps its own)
	-- `hair` = the hair colour (a beard takes it)
	face: FaceSpec?,
	hair: HairSpec?, -- nil = avatar mode or covered by a hood / helmet
	body: { [string]: string }, -- R15 part -> hex (empty in avatar mode)
	garments: { GarmentSpec }, -- procedural or catalog / asset pieces, hats hide hair
	shirt: number,
	pants: number, -- catalog clothing (0 = none)
	-- catalog items of the description: the garments' (with their `also`), the hair's, a trial's, in that order
	accessories: { CatalogPiece },
	catalogKey: string, -- stable text of every catalog id: the server re-applies the description only when it changes
	pieces: number, -- procedural parts drawn (Config.CharacterLook.maxPieces)
	-- W10: width and depth of the body; owner 2026-12-07: the body editor's scales (CharacterLook.bodyScales, the old
	-- build folded in), all 1 in avatar mode
	build: BodyScales,
	shoes: boolean, -- plain shoes drawn (owner 2026-10-21: a class look without boots or catalog shoes)
	bodyParts: { [string]: number }?, -- a trial's body (nil = the game's body, Data/BodyLooks.parts)
	-- owner 2026-12-07: the outfit's Blender kit (Data/ClassKits), its role colours and the catalog ids of the garments
	-- it replaces (dropped from the description while the kit's model is in the place)
	kit: string?,
	kitColors: { [string]: string }?,
	kitDrop: { [number]: boolean }?,
	-- owner 2026-12-16: the outfit's body B look (Data/OutfitsB id; Util/AvatarBuild wears it once it is in the place)
	bodyB: string?,
	bodyBTint: string?, -- R11: the worn dye on its main cloth (Logic/OutfitDye.tint; drawn once its dye map is in the place)
}

local function int(n: any): number
	return if type(n) == "number" and n == n then math.max(0, math.floor(n)) else 0
end

-- Catalog clothing 2026-11-01 ----------------------------------------------------------------------------------

local typeByLower: { [string]: string } = {}
for name in ClassLooks.CATALOG_TYPES do
	typeByLower[string.lower(name)] = name
end
-- names the catalog uses for some types
local TYPE_ALIASES: { [string]: string } = {
	shoulders = "Shoulder",
	dress = "DressSkirt",
	skirt = "DressSkirt",
	["t-shirt"] = "TShirt",
}

-- The Enum.AccessoryType name of `name` (Data/ClassLooks.CATALOG_TYPES) in any case, also as the catalog writes it
-- ("JacketAcc", "PantsAccessory", "Shoulders"); nil when unknown.
function CharacterLook.catalogType(name: any): string?
	if type(name) ~= "string" then
		return nil
	end
	local key = string.lower(name)
	key = (string.gsub(key, "accessory$", ""))
	key = (string.gsub(key, "acc$", ""))
	return typeByLower[key] or TYPE_ALIASES[key]
end

-- A catalog item as a description wears it, nil for id 0: its type (catalogType; nil or unknown = the rigid
-- ClassLooks.DEFAULT_CATALOG_TYPE), for a layered type the layering order (`order`, else the type's default).
function CharacterLook.catalogPiece(id: any, typeName: any?, order: any?): CatalogPiece?
	local n = int(id)
	if n == 0 then
		return nil
	end
	local name = CharacterLook.catalogType(typeName) or ClassLooks.DEFAULT_CATALOG_TYPE
	local def = ClassLooks.CATALOG_TYPES[name]
	local o: number? = nil
	if def.layered then
		o = if type(order) == "number" and order == order then int(order) else def.order
	end
	return { id = n, type = name, layered = def.layered, order = o }
end

-- The catalog items a garment wears: its own and its `also` items, none while its `catalog` is 0.
function CharacterLook.garmentPieces(item: ClassLooks.Garment): { CatalogPiece }
	local out: { CatalogPiece } = {}
	local own = CharacterLook.catalogPiece(item.catalog, item.type, item.order)
	if own then
		table.insert(out, own)
		for _, ref in (item.also or {}) :: { ClassLooks.CatalogRef } do
			local piece = CharacterLook.catalogPiece(ref.catalog, ref.type, ref.order)
			if piece then
				table.insert(out, piece)
			end
		end
	end
	return out
end

-- The stable text of everything a look takes from its description: the face (head, lashes, brows), the build, the
-- classic clothing, every catalog item with its type and order, a trial's body. The server re-applies the description
-- only when it changes.
function CharacterLook.catalogKey(spec: LookSpec): string
	local face = spec.face
	local faceKey = if face then `{face.head}.{face.lashes}.{face.browsId}` else "0"
	local items = {}
	for _, piece in spec.accessories do
		table.insert(
			items,
			if piece.layered then `{piece.id}:{piece.type}@{piece.order}` else `{piece.id}:{piece.type}`
		)
	end
	local key =
		`f{faceKey}|w{spec.build.width},{spec.build.depth}|s{spec.shirt}|p{spec.pants}|a{table.concat(items, ",")}`
	if spec.build.height ~= 1 or spec.build.head ~= 1 then
		key ..= `|h{spec.build.height},{spec.build.head}` -- owner 2026-12-07 (the key of a standard body is unchanged)
	end
	if spec.build.bodyType ~= 0 or spec.build.slender ~= 0 then
		key ..= `|t{spec.build.bodyType},{spec.build.slender}` -- owner 2026-12-08: the shape scales
	end
	local body = spec.bodyParts
	if body then
		local ids = {}
		for _, field in BodyLooks.PART_FIELDS do
			table.insert(ids, tostring(body[field] or 0))
		end
		key ..= `|b{table.concat(ids, ".")}`
	end
	-- R10: a body B outfit wears none of its kit's classic clothes and catalog pieces (Util/AvatarBuild.description)
	if spec.bodyB and (spec.shirt ~= 0 or spec.pants ~= 0 or (spec.kitDrop and next(spec.kitDrop) ~= nil)) then
		key ..= `|B{spec.bodyB}`
	end
	return key
end

-- What a model marks with the description it wears (mode and catalog key; the server sets it, the wardrobe compares).
function CharacterLook.lookKey(spec: LookSpec): string
	return `{spec.mode}|{spec.catalogKey}`
end

-- An entry of HumanoidDescription:SetAccessories with the AccessoryType by name (Util/AvatarBuild turns it into the
-- enum). A rigid entry has no Order: SetAccessories reads an entry without one as a rigid accessory.
export type AccessoryEntry = {
	AssetId: number,
	AccessoryType: string,
	IsLayered: boolean,
	Order: number?,
	Puffiness: number?,
}

-- Layered clothing categories: a new item of one takes the place of every item of it (Roblox's own try-on).
local CATEGORY: { [string]: string } = {
	Shirt = "top",
	TShirt = "top",
	Sweater = "top",
	Pants = "bottom",
	Shorts = "bottom",
	DressSkirt = "bottom",
}

-- The accessory list of a description: `existing` (what it has, GetAccessories(true)) and then every catalog item of
-- the look. `replace` (avatar mode): a layered item takes the place of the description's layered clothing of the same
-- type or category, so an outfit's jacket is not layered over the avatar's own.
function CharacterLook.accessoryList(
	existing: { AccessoryEntry },
	pieces: { CatalogPiece },
	replace: boolean?
): { AccessoryEntry }
	local types: { [string]: boolean } = {}
	local categories: { [string]: boolean } = {}
	if replace == true then
		for _, piece in pieces do
			if piece.layered then
				types[piece.type] = true
				local category = CATEGORY[piece.type]
				if category then
					categories[category] = true
				end
			end
		end
	end
	local out: { AccessoryEntry } = {}
	for _, entry in existing do
		local category = CATEGORY[entry.AccessoryType]
		local taken = entry.IsLayered and (types[entry.AccessoryType] or (category ~= nil and categories[category]))
		if not taken then
			table.insert(out, entry)
		end
	end
	for _, piece in pieces do
		local entry: AccessoryEntry = { AssetId = piece.id, AccessoryType = piece.type, IsLayered = piece.layered }
		if piece.layered then
			entry.Order = piece.order
		end
		table.insert(out, entry)
	end
	return out
end

local function colorOf(colors: ClassLooks.Colors, role: string, skin: string?, hairColor: string?): string?
	if role == "skin" then
		return skin
	elseif role == "hair" then
		return hairColor or colors.second
	end
	local c = (colors :: any)[role]
	if type(c) == "string" then
		return c
	end
	-- trim, leather and metal fall back to the second colour (outfits before S132 have only two)
	return if role == "main" then colors.main else colors.second
end

-- How far a dye pulls the outfit's own metal and trim colours towards its colours (owner 2026-12-12: every outfit
-- shows its dye, armour too).
CharacterLook.DYE_METAL = 0.45
CharacterLook.DYE_TRIM = 0.7

-- `a` moved `t` of the way towards `b` (hex colours).
local function mixHex(a: string, b: string, t: number): string
	local function channel(hex: string, i: number): number
		return tonumber(string.sub(hex, i, i + 1), 16) or 128
	end
	local ha: string = (string.gsub(a, "#", ""))
	local hb: string = (string.gsub(b, "#", ""))
	local out = "#"
	for i = 1, 5, 2 do
		local v = channel(ha, i) + (channel(hb, i) - channel(ha, i)) * t
		out ..= string.format("%02X", math.clamp(math.floor(v + 0.5), 0, 255))
	end
	return out
end

-- What a character looks like (the only source of the outfit's colours: the dye is already in it). The input is
-- never changed. Owner 2026-12-11 ("own Roblox avatar or the game's outfit, picked with a switch"): avatar mode wears
-- nothing of the game's look, no outfit, kit, garment, body colour or shoes (a dev trial and the lure cape still go
-- over it); the outfit and the dye stay saved for the switch back.
function CharacterLook.resolve(input: LookInput): LookSpec
	local avatar = input.robloxAvatar == true
	local outfitDef = if input.outfitId then Cosmetics.get(input.outfitId) else nil
	if
		outfitDef and not CharacterLook.allowed(outfitDef, input.classId, input.sex or CharacterLook.fitOf(input.look))
	then
		outfitDef = nil
	end
	local spec: OutfitSpec? = nil
	if avatar then
		spec = nil
	elseif input.spec then
		spec = input.spec
	elseif outfitDef then
		spec = CharacterLook.outfitSpec(outfitDef)
	else
		local classLook = ClassLooks.get(input.classId)
		spec = if classLook then classLook.outfit else nil
	end

	local look = CharacterLook.normalize(input.look) :: any
	local skinHex: string? = nil
	local face: FaceSpec? = nil
	local hairDef: ClassLooks.Hair? = nil
	local hairHex = ClassLooks.hairColorById[look.hairColor].color :: string
	local build = CharacterLook.bodyScales(look.body)
	if not avatar then
		local skin = ClassLooks.skinById[look.skin]
		skinHex = skin and skin.color
		hairDef = ClassLooks.hairById[look.hair]
		-- owner 2026-12-07: a face without a dynamic head (added with its block face only) takes the default face's
		local head = BodyLooks.heads[look.face] or BodyLooks.heads[ClassLooks.DEFAULT_LOOK.face]
		if head then
			face = {
				id = look.face,
				head = head.head,
				lashes = head.lashes,
				brows = look.brows,
				browsId = BodyLooks.brows[look.brows] or 0,
				beard = look.beard,
				paint = look.paint,
				paintColor = ClassLooks.paintColorById[look.paintColor].color :: string,
				hair = hairHex,
				detail = look.detail,
				eyes = ClassLooks.eyeColorById[look.eyes].color :: string,
			}
		end
	else
		build = CharacterLook.bodyScales(nil)
	end

	-- colours of the roles, the dye over main and second (S123 rule, CosmeticRules.dyed)
	local colors: ClassLooks.Colors = { main = "#808080", second = "#808080" }
	local dyeMain: string? = nil
	if spec then
		colors = table.clone(spec.colors)
		local dyeDef = if type(input.dye) == "string" then Cosmetics.get(input.dye) else nil
		local main, second =
			CosmeticRules.dyed({ kind = "outfit", color = colors.main, color2 = colors.second } :: any, dyeDef)
		if main then
			dyeMain = if dyeDef and dyeDef.dye then OutfitDye.colorOf(dyeDef.dye) else main
			colors.main = main
			colors.second = second or colors.second
			-- owner 2026-12-12 ("can every outfit be dyed?"): armour kits wear little cloth, so a dye also tints the
			-- outfit's own metal and trim (enamelled plates, dyed trims); every outfit then shows its dye
			if colors.metal then
				colors.metal = mixHex(colors.metal, main, CharacterLook.DYE_METAL)
			end
			if colors.trim then
				colors.trim = mixHex(colors.trim, second or main, CharacterLook.DYE_TRIM)
			end
		end
	end

	local trial = input.trial
	local bare = trial ~= nil and trial.bare == true
	local body: { [string]: string } = {}
	local garments: { GarmentSpec } = {}
	local accessories: { CatalogPiece } = {}
	local pieces = 0
	local hidesHair = false
	local shod = false
	local shirt, pants = 0, 0
	local kitDrop: { [number]: boolean } = {}
	if spec then
		local roles = spec.body
		for part, defaultRole in ClassLooks.BODY_ROLES do
			local role = if roles and roles[part] then roles[part] else defaultRole
			local c = colorOf(colors, role, skinHex, nil)
			if c then
				body[part] = c
			end
		end
		-- a garment is not worn when a worn catalog item covers it (`hides`) or a trial takes it off
		local hidden: { [string]: boolean } = {}
		for _, name in ((if trial then trial.hide else nil) or {}) :: { string } do
			hidden[name] = true
		end
		for _, item in spec.garments do
			if int(item.catalog) ~= 0 then
				for _, name in (item.hides or {}) :: { string } do
					hidden[name] = true
				end
			end
		end
		for _, item in spec.garments do
			local def = CharacterLook.GARMENTS[item.g]
			if def then
				local off = bare or hidden[item.g] == true
				local catalog = int(item.catalog)
				local color = colorOf(colors, item.role or def.role, skinHex, nil) or colors.main
				table.insert(garments, {
					g = item.g,
					color = color,
					catalog = catalog,
					asset = item.asset,
					hidden = if off then true else nil,
				})
				if not off then
					local worn = CharacterLook.garmentPieces(item)
					for _, piece in worn do
						table.insert(accessories, piece)
						kitDrop[piece.id] = true
					end
					if #worn == 0 then
						pieces += def.pieces
					end
					-- a hood or helmet worn (drawn or as its catalog item) covers the hair
					if def.hidesHair then
						hidesHair = true
					end
				end
				if item.g == "boots" and not bare then
					shod = true
				end
			end
		end
		shirt, pants = int(spec.shirt), int(spec.pants)
	end

	-- owner 2026-12-08 night (Studio review: 22 outfits left the character bald): an outfit's Blender kit replaces its
	-- garments and no class kit has its hood up, so the hood or helmet of the replaced garments hides the hair only
	-- where the kit is not worn (`hooded`); a kit with its own piece on the head (the NPC hats and helmets,
	-- Logic/ClassKit.coversHair) covers it as before. A body B outfit says itself what its headwear leaves of the hair
	-- (Logic/HeadPieces.hairMode), whatever its stand-in kit has on the head; Util/AvatarBuild hides it under that kit
	local hooded = false
	if
		hidesHair
		and spec
		and not bare
		and ClassKit.known(spec.kit)
		and (spec.bodyB ~= nil or not ClassKit.coversHair(spec.kit))
	then
		hidesHair = false
		hooded = true
	end
	-- owner 2026-12-07: a detail on the crown of the head is not drawn under a hood or a helmet
	local detail = ClassLooks.detailById[look.detail]
	if face and hidesHair and detail and detail.top then
		face.detail = ClassLooks.DEFAULT_LOOK.detail :: string
	end
	local hair: HairSpec? = nil
	if hairDef and not hidesHair and not (trial ~= nil and trial.hideHair == true) then
		local h: HairSpec = {
			id = hairDef.id,
			catalog = int(hairDef.catalog),
			asset = hairDef.asset,
			style = hairDef.style,
			color = hairHex,
			hooded = if hooded then true else nil,
		}
		hair = h
		local piece = CharacterLook.catalogPiece(h.catalog, "Hair")
		if piece then
			table.insert(accessories, piece)
		elseif not hooded then
			-- (a hooded hair is drawn only in the place of the hood, counted with the garments)
			local def = CharacterLook.GARMENTS[`hair_{hairDef.style}`]
			pieces += if def then def.pieces else 0
		end
	end
	if input.lure == true then
		pieces += CharacterLook.LURE_PIECES
	end
	local bodyParts: { [string]: number }? = nil
	if trial then
		for _, piece in (trial.pieces or {}) :: { CatalogPiece } do
			table.insert(accessories, table.clone(piece))
		end
		bodyParts = if trial.body then table.clone(trial.body) else nil
	end
	for _, piece in accessories do
		if piece.type == "LeftShoe" or piece.type == "RightShoe" then
			shod = true
		end
	end
	local out: LookSpec = {
		mode = if avatar then "avatar" else "class",
		sex = if avatar then nil else look.sex,
		skin = skinHex,
		face = face,
		hair = hair,
		body = body,
		garments = garments,
		shirt = shirt,
		pants = pants,
		accessories = accessories,
		catalogKey = "",
		pieces = pieces,
		build = build,
		shoes = not avatar and not shod and not bare,
		bodyParts = bodyParts,
	}
	local kit = if spec and not bare and ClassKit.known(spec.kit) then spec.kit else nil
	if kit then
		out.kit = kit
		out.kitColors = ClassKit.colors(colors :: any)
		out.kitDrop = kitDrop
	end
	if spec and not bare and spec.bodyB then
		out.bodyB = spec.bodyB
		local starter = StarterOutfits.get(spec.bodyB)
		local cloth = dyeMain or (if starter then starter.cloth else nil) -- a starting outfit's own colour is a tint
		out.bodyBTint = if cloth then OutfitDye.tint(cloth) else nil
	end
	-- the head, lashes and brows come from the description too: a change re-applies it
	out.catalogKey = CharacterLook.catalogKey(out)
	return out
end

local function sortedIds(match: (def: Def) -> boolean): { string }
	local out: { string } = {}
	for _, def in Cosmetics.list do
		if match(def) then
			table.insert(out, def.id)
		end
	end
	table.sort(out)
	return out
end

-- Outfits given to a character of `classId` that hands in the quest `questId` (obtain.quest; shared or of the class).
function CharacterLook.questOutfits(questId: string, classId: string): { string }
	return sortedIds(function(def: Def): boolean
		return def.kind == "outfit"
			and def.obtain ~= nil
			and def.obtain.quest == questId
			and (def.class == nil or def.class == classId)
	end)
end

-- Outfits given to a character of `classId` among the winners of the boss `bossId` (obtain.bossWin).
function CharacterLook.bossWinOutfits(bossId: string, classId: string): { string }
	return sortedIds(function(def: Def): boolean
		return def.kind == "outfit"
			and def.obtain ~= nil
			and def.obtain.bossWin == bossId
			and (def.class == nil or def.class == classId)
	end)
end

-- Outfits a character of `classId` has earned already (given back when it enters the world): `questDone(id)` and
-- `bossWon(id)` answer from the save, only with a lasting proof.
function CharacterLook.earnedOutfits(
	classId: string,
	questDone: (questId: string) -> boolean,
	bossWon: (bossId: string) -> boolean
): { string }
	return sortedIds(function(def: Def): boolean
		local obtain = def.obtain
		if def.kind ~= "outfit" or obtain == nil or (def.class ~= nil and def.class ~= classId) then
			return false
		end
		return (obtain.quest ~= nil and questDone(obtain.quest)) or (obtain.bossWin ~= nil and bossWon(obtain.bossWin))
	end)
end

-- Owner 2026-12-09 ("you can change the hair for free at the NPC in town"): the barber cuts hair for nothing. A change
-- of only these fields (the hairstyle, its colour, the brows, the beard) costs no gold at the barber and keeps the free
-- change; a premium beard still needs its cosmetic (CharacterLook.locked).
CharacterLook.BARBER_FIELDS = table.freeze({ hair = true, hairColor = true, brows = true, beard = true })

-- Whether `newLook` differs from the character's look only in CharacterLook.BARBER_FIELDS (and in something).
function CharacterLook.hairOnly(character: any, newLook: any): boolean
	if newLook == nil then
		return false
	end
	local x = CharacterLook.normalize(if type(character) == "table" then character.look else nil) :: any
	local y = CharacterLook.normalize(newLook) :: any
	if x.body ~= y.body or x.sex ~= y.sex then
		return false
	end
	local changed = false
	for _, field in CharacterLook.FIELDS do
		if x[field.key] ~= y[field.key] then
			if not CharacterLook.BARBER_FIELDS[field.key] then
				return false
			end
			changed = true
		end
	end
	return changed
end

-- The gold of a look change: 0 (free, true) while the character has its free change, else
-- max(goldMin, goldPerLevel x level). With `newLook`: a hair-only change (CharacterLook.hairOnly) is 0 and keeps the
-- free change (0, false, true).
function CharacterLook.changeCost(character: any, newLook: any?): (number, boolean, boolean)
	if CharacterLook.hairOnly(character, newLook) then
		return 0, false, true
	end
	if type(character) == "table" and character.lookFree == true then
		return 0, true, false
	end
	local level = if type(character) == "table" then math.max(1, math.floor(tonumber(character.level) or 1)) else 1
	local cfg = Config.LookChange
	return math.max(cfg.goldMin, cfg.goldPerLevel * level), false, false
end

-- Whether `character` may change its look to `newLook` now (`nearBarber`: next to an NPC with the "look" service).
-- Errors in order: bad id, the same look, a paid (or hair-only) change away from the barber, not enough gold.
function CharacterLook.canChange(character: any, newLook: any, nearBarber: boolean): (boolean, string?, number)
	local valid = CharacterLook.isValid(newLook)
	local cost, free = CharacterLook.changeCost(character, if valid then newLook else nil)
	if not valid then
		return false, "look.error.bad", cost
	end
	if CharacterLook.same(if type(character) == "table" then character.look else nil, newLook) then
		return false, "look.error.same", cost
	end
	-- the free change works anywhere (a hair-only one while it is left too, without using it up)
	local anywhere = free or (type(character) == "table" and character.lookFree == true)
	if not anywhere and not nearBarber then
		return false, "look.error.barber", cost
	end
	local gold = if type(character) == "table" then tonumber(character.gold) or 0 else 0
	if gold < cost then
		return false, "look.error.gold", cost
	end
	return true, nil, cost
end

-- Scales of the class look (standard R15) and the avatar's scales clamped to Config.CharacterLook.avatarScale.
CharacterLook.STANDARD =
	table.freeze({ height = 1, width = 1, depth = 1, head = 1, bodyType = 0, proportion = 0 } :: { [string]: number })

function CharacterLook.clampScales(scales: any): { [string]: number }
	local out: { [string]: number } = {}
	local limits = Config.CharacterLook.avatarScale :: { [string]: { number } }
	for key, standard in CharacterLook.STANDARD do
		local value = if type(scales) == "table" then scales[key] else nil
		local range = limits[key]
		if type(value) ~= "number" or value ~= value or not range then
			out[key] = standard
		else
			out[key] = math.clamp(value, range[1], range[2])
		end
	end
	return out
end

return CharacterLook
