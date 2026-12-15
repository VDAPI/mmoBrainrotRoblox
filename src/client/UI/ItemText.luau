--!strict
-- Item names and text helpers. Generated equipment names combine a tier prefix agreeing with the noun's
-- Polish gender ("Żelazny Miecz", "Żelazna Tarcza", "Żelazne Buty") with the base noun; upgrades add "+N".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemName = require(ReplicatedStorage.Shared.Logic.ItemName)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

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

-- Frame colour of a rarity (grey, yellow, blue, orange, red; S30).
function ItemText.rarityColor(rarity: number?): Color3
	return Rarities.get(rarity or Rarities.COMMON).color
end

-- S135: the rarity frame on a surface: the identity colour on iron. Owner 2026-12-09: the window board is dark brown
-- now, so a frame there is the night colour made readable on it (>= 3:1 on every board background); the parchment
-- variant (Rarities.paperHex) stays for the wiki's light pages.
function ItemText.rarityFrame(rarity: number?, surface: string?): Color3
	local r = Rarities.get(rarity or Rarities.COMMON)
	return if surface == "iron" then r.color else Theme.readable(r.nightHex, "paper", UiPalette.MIN_EDGE)
end

-- S135: the rarity's name colour on a surface: nightHex on iron (>= 4.5:1). Owner 2026-12-09: on the dark board the
-- night colour made readable there (>= 4.5:1 on every board background; Rarities.textHex is the wiki's parchment one).
function ItemText.rarityName(rarity: number?, surface: string?): Color3
	local r = Rarities.get(rarity or Rarities.COMMON)
	return if surface == "iron" then r.nightColor else Theme.readable(r.nightHex, "paper")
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
