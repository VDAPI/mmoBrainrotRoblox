--!strict
-- Reactive localization for UI. Text.T(scope, "key", { name = someValue }) -> Computed<string> that
-- re-renders when the language or any argument state changes.

local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local State = require(script.Parent.State)

local Text = {}

local moduleScope = Fusion.scoped(Fusion)
local savedLang = State.Value({ "account", "settings", "lang" })
-- Language before the profile arrived (or when the saved one is empty): the saved language the server put on the
-- player as "VaelLang" (SettingsService, owner 2026-12-10), else the Roblox locale.
local LANG_ATTRIBUTE = "VaelLang"
local robloxLang = Locale.fromRobloxLocale(LocalizationService.RobloxLocaleId)
local localPlayer = Players.LocalPlayer
local function attributeLang(): string?
	local lang = if localPlayer then localPlayer:GetAttribute(LANG_ATTRIBUTE) else nil
	return if type(lang) == "string" and Locale.isSupported(lang) then lang else nil
end
local fallbackLang = moduleScope:Value(attributeLang() or robloxLang)
if localPlayer then
	localPlayer:GetAttributeChangedSignal(LANG_ATTRIBUTE):Connect(function()
		fallbackLang:set(attributeLang() or robloxLang)
	end)
end
-- Language chosen in this session: applies instantly, before the server echoes the saved setting.
local preferredLang = moduleScope:Value(nil :: string?)

-- A film scene speaks its own language until it ends (FilmController, 2026-12-25): never saved, so leaving in the middle
-- of a scene changes nothing.
local filmLang = moduleScope:Value(nil :: string?)

-- The effective UI language.
Text.Lang = moduleScope:Computed(function(use): string
	local film = use(filmLang)
	if film then
		return film
	end
	local preferred = use(preferredLang)
	if preferred then
		return preferred
	end
	local lang = use(savedLang)
	if type(lang) == "string" and Locale.isSupported(lang) then
		return lang
	end
	return use(fallbackLang)
end)

moduleScope:Observer(Text.Lang):onBind(function()
	Locale.setLanguage(Fusion.peek(Text.Lang))
end)

function Text.setPreferred(lang: string)
	if Locale.isSupported(lang) then
		preferredLang:set(lang)
	end
end

-- nil = the player's own language again.
function Text.setFilm(lang: string?)
	filmLang:set(if lang and Locale.isSupported(lang) then lang else nil)
end

export type ArgsIn = { [string]: any }

function Text.T(scope: Fusion.Scope<any>, key: Fusion.UsedAs<string>, args: ArgsIn?): Fusion.UsedAs<string>
	return scope:Computed(function(use): string
		local lang = use(Text.Lang)
		local resolved: { [string]: any }? = nil
		if args then
			local out = {}
			for name, value in args do
				out[name] = use(value :: any)
			end
			resolved = out
		end
		return Locale.T(use(key :: any), resolved, lang)
	end)
end

-- Lookup inside a Computed: subscribes to the language through `use` without creating new state objects.
-- Owner 2026-12-13 ("+table: 0xbec7…% szansy na kryt."): an argument may be a state object (a Computed, as in
-- Text.T); it is read through `use` here too, so a tooltip never prints a table's address.
function Text.get(use: Fusion.Use, key: string, args: { [string]: any }?): string
	local resolved = args
	if args then
		for _, value in args do
			if type(value) == "table" then
				local out = {}
				for name, v in args do
					out[name] = use(v :: any)
				end
				resolved = out
				break
			end
		end
	end
	return Locale.T(key, resolved, use(Text.Lang))
end

-- Non-reactive lookup in the current UI language (for one-off strings like system messages).
function Text.now(key: string, args: { [string]: any }?): string
	return Locale.T(key, args, Fusion.peek(Text.Lang))
end

return Text
