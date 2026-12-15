--!strict
-- The look of a champion on the Champions' Square (audit arena_wyglad P7, owner 2026-12-15: the statues are the real
-- champions of the arena season and of the tournament in their own outfit, in marble). A small table the server keeps
-- in a DataStore (Arena/StatueLooks) and hands to the statue builder (World/FameStatues) as the plinth attribute
-- `Statue` (JSON): the class, the creator look, the class outfit and the dye of the account, and the weapon and the
-- off-hand the champion showed (their transmog look when one was worn). Pure (no Roblox API).

local CharacterLook = require("./CharacterLook")
local Classes = require("../Data/Classes")
local Items = require("../Data/Items")
local Transmog = require("./Transmog")
local WeaponLooks = require("../Data/WeaponLooks")

local StatueLook = {}

-- c = class id, l = the creator look (CharacterLook.WIRE fields), o = the class outfit (Data/Cosmetics id), d = the dye,
-- w / h = the weapon / off-hand (a Transmog look key or an item id), wt / ht = their types (Data/WeaponLooks).
export type Look = {
	c: string,
	l: { [string]: string },
	o: string?,
	d: string?,
	w: string?,
	wt: string?,
	h: string?,
	ht: string?,
}

local MAX_TEXT = 48

local function text(v: any): string?
	return if type(v) == "string" and v ~= "" and #v <= MAX_TEXT then v else nil
end

-- A class id from a class name or a leaderboard class key ("Warrior", "@class.Warrior.name"); nil when unknown.
function StatueLook.classOf(value: any): string?
	if type(value) ~= "string" then
		return nil
	end
	local id = string.match(value, "^@class%.([%w_]+)%.name$") or value
	local ok, def = pcall(Classes.get, id)
	return if ok and type(def) == "table" and (def :: any).id == id then id else nil
end

-- What a held item shows: the Transmog look key worn on it, else the item's id; and its type. nil for no item or a
-- type without a held look.
local function held(item: any): (string?, string?)
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return nil, nil
	end
	local ok, def = pcall(Transmog.displayDef, item)
	if not ok or not def or not WeaponLooks.get(def.type) then
		return nil, nil
	end
	return Transmog.current(item) or item.id, def.type
end

-- The look of `char` (the character data) with the account's outfit and dye (`account`, may be nil).
function StatueLook.capture(char: any, account: any): Look?
	if type(char) ~= "table" then
		return nil
	end
	local class = StatueLook.classOf(char.class)
	if not class then
		return nil
	end
	local look: { [string]: string } = {}
	local normal = CharacterLook.normalize(char.look) :: any
	for _, key in CharacterLook.WIRE do
		local v = text(normal[key])
		if v then
			look[key] = v
		end
	end
	local cosmetics = if type(account) == "table" then account.cosmetics else nil
	local equipped = if type(cosmetics) == "table" then cosmetics.equipped else nil
	local equipment = if type(char.equipment) == "table" then char.equipment else {}
	local w, wt = held(equipment.weapon)
	local h, ht = held(equipment.offhand)
	return {
		c = class,
		l = look,
		o = CharacterLook.outfitOf(account, class),
		d = if type(equipped) == "table" then text(equipped.dye) else nil,
		w = w,
		wt = wt,
		h = h,
		ht = ht,
	}
end

-- A look read back from a store or an attribute: a clean copy, or nil when it is not one.
function StatueLook.clean(value: any): Look?
	if type(value) ~= "table" then
		return nil
	end
	local class = StatueLook.classOf(value.c)
	if not class then
		return nil
	end
	local look: { [string]: string } = {}
	if type(value.l) == "table" then
		for _, key in CharacterLook.WIRE do
			local v = text(value.l[key])
			if v then
				look[key] = v
			end
		end
	end
	local wt, ht = text(value.wt), text(value.ht)
	return {
		c = class,
		l = look,
		o = text(value.o),
		d = text(value.d),
		w = if wt and WeaponLooks.get(wt) then text(value.w) else nil,
		wt = if wt and WeaponLooks.get(wt) then wt else nil,
		h = if ht and WeaponLooks.get(ht) then text(value.h) else nil,
		ht = if ht and WeaponLooks.get(ht) then ht else nil,
	}
end

-- The item definition a look's weapon or off-hand id names (a Transmog look key or an item id), or nil.
function StatueLook.itemDef(id: string?): any
	if type(id) ~= "string" then
		return nil
	end
	local def = Transmog.lookDef(id)
	if def then
		return def
	end
	local ok, item = pcall(Items.get, id)
	return if ok then item else nil
end

-- Store keys (Arena/StatueLooks): the last look of a character in ranked 1 vs 1 matches of an arena season (by the
-- name the arena boards show; names are unique) and the look of a tournament's champion (by the tournament and the
-- character key).
function StatueLook.arenaKey(season: string, name: string): string
	return `a_{season}_{string.lower(name)}`
end

function StatueLook.tourneyKey(tourneyId: string, charKey: string): string
	return `t_{tourneyId}_{charKey}`
end

return StatueLook
