--!strict
-- Item names and text helpers. Generated equipment names combine a tier prefix agreeing with the noun's
-- Polish gender ("Żelazny Miecz", "Żelazna Tarcza", "Żelazne Buty") with the base noun; upgrades add "+N".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemName = require(ReplicatedStorage.Shared.Logic.ItemName)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)

local ItemText = {}

function ItemText.nameIn(lang: string, itemId: string, up: number?, element: string?): string
	return ItemName.get(lang, itemId, up, element)
end

-- Name in the current UI language (non-reactive).
function ItemText.name(itemId: string, up: number?, element: string?): string
	return ItemText.nameIn(Fusion.peek(Text.Lang), itemId, up, element)
end

-- Name inside a Computed (subscribes to the language).
function ItemText.get(use: Fusion.Use, itemId: string, up: number?, element: string?): string
	return ItemText.nameIn(use(Text.Lang), itemId, up, element)
end

-- Identity colour of a rarity (grey, yellow, blue, orange, red; S30): 3D light, ground glow, swatches. Never text:
-- names use ItemText.rarityName (audyt-plecak2 P4).
function ItemText.rarityColor(rarity: number?): Color3
	return Rarities.get(rarity or Rarities.COMMON).color
end

-- S135: the rarity frame on a surface. audyt-plecak2 (P3/P4): one colour per rarity on the dark board and on iron
-- alike, Rarities.nightHex (>= 3:1 on every background role, the selected row too; tests/uipalette.spec): Mythic's frame
-- is the same red as its name. `surface` stays for the callers (the parchment variants, Rarities.paperHex / textHex,
-- are the wiki's light pages).
function ItemText.rarityFrame(rarity: number?, _surface: string?): Color3
	return Rarities.get(rarity or Rarities.COMMON).nightColor
end

-- S135: the rarity's name colour. audyt-plecak2 (P3): Rarities.nightHex on the board and on iron (>= 4.5:1 on
-- surface / raised / sunken, >= 3:1 on hover / selected rows), no longer lightened per surface: one red for Mythic.
function ItemText.rarityName(rarity: number?, _surface: string?): Color3
	return Rarities.get(rarity or Rarities.COMMON).nightColor
end

-- audyt-plecak2 (P1): the rarity's diamonds (Unique ◆ ... Mythic ◆◆◆◆, Common ""), the same count as on the slot.
function ItemText.rarityMark(rarity: number?): string
	return string.rep("◆", Rarities.get(rarity or Rarities.COMMON).frame.pips)
end

-- audyt-plecak2 (P1): a name with its rarity's diamonds before it ("◆◆ Name"), as plain text.
function ItemText.marked(name: string, rarity: number?): string
	local mark = ItemText.rarityMark(rarity)
	return if mark == "" then name else `{mark} {name}`
end

-- audyt-plecak2 (P1): the same as RichText in the rarity's colour (escape `name` first when it can hold "<" or "&").
function ItemText.markedRich(name: string, rarity: number?): string
	return `<font color="{Theme.hex(ItemText.rarityName(rarity))}">{ItemText.marked(name, rarity)}</font>`
end

-- Resolves "#item:<id>:<up>" message arguments (announcements) into a localized item name. Audit czat 2026-12-15:
-- "#item:<id>:<up>:<rarity>" (party loot in the chat) is the name in brackets in the rarity's colour (rich text).
function ItemText.resolveArg(value: string): string?
	local id, up, rarity = string.match(value, "^#item:([%w_]+):?(%d*):?(%d*)$")
	if not id then
		return nil
	end
	local name = ItemText.name(id, tonumber(up))
	local r = tonumber(rarity)
	if r then
		return ItemText.chatLink(name, r)
	end
	return name
end

local ESCAPES = { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }

-- An item name as the chat shows it: "[name]" in the rarity's colour on iron (rich text, the name escaped).
function ItemText.chatLink(name: string, rarity: number?): string
	local safe = string.gsub(name, "[<>&]", ESCAPES)
	local color = ItemText.rarityName(rarity, "iron"):ToHex()
	return '<font color="#' .. color .. '"><b>[' .. safe .. "]</b></font>"
end

return ItemText
