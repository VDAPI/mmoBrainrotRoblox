--!strict
-- Player profiles (S15): what anyone may see about another character on the same server — name, class,
-- level, guild, PvP and duel records and the equipped items (with their rolls, like inspecting in Margonem).
-- S123: the shown title with the account context (VIP and bought titles) and the portrait frame (cosmetic id); nothing
-- else of the account (no owned cosmetics, no shards).
-- S151b, powroty-kronika: `ach` = { glory, done, total, show = { { id, at } } }: the account's Glory, its deeds and the
-- proudest ones (Logic/AchievementView.showcase); nothing in progress.
-- AUD-postac2 (audyt R01 postac-okno P6; owner 2026-12-15, questions 1 and 3 by the recommendation): the profile also
-- carries the character power (`power`, the server's derived.power), the few numbers of its tiles (`vals`,
-- Logic/ProfileCompare.vals), the leading direction (`dir`, Logic/Paths.mainOf) and the account's slot key. A player on
-- another server (a friend, a guild mate, a ranking row) opens the last saved state: every playing character's profile
-- goes to the DataStore Config.Profile.store (key "p_<userId>" = { last = slot, chars = { [slot] = profile } }) every
-- Config.Profile.saveEvery s while it changed and when the character leaves the world; such a profile comes back with
-- `at` (when it was saved). A deleted character's state goes too. `PlayerProfile(userId, slot?)`: `slot` names one
-- character of the account (a ranking row), else the one online or the last one played.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local KeyStore = require(script.Parent.Parent.Market.KeyStore)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local Net = require(ReplicatedStorage.Shared.Net)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local ProfileCompare = require(ReplicatedStorage.Shared.Logic.ProfileCompare)
local Titles = require(ReplicatedStorage.Shared.Logic.Titles)
local Types = require(ReplicatedStorage.Shared.Types)

local log = Log.new("ProfileService")

local ProfileService = {
	Name = "ProfileService",
	-- S121: the VIP title; S123: DataService for the target's account (bought titles, portrait frame); AUD-postac2:
	-- CharacterService for the save on leaving and the cleanup after a delete
	Deps = {
		"PlayerStateService",
		"GuildService",
		"MonetizationService",
		"DataService",
		"CharacterService",
	},
}

local PlayerStateService: any
local GuildService: any
local MonetizationService: any
local DataService: any
local CharacterService: any

local store: KeyStore.KeyStore? = nil
local written: { [Player]: string } = {} -- the JSON of the last saved profile (nothing new, no write)

local function slotOf(player: Player): string?
	local slot = PlayerStateService.Get(player, { "session", "slot" })
	return if slot ~= nil then tostring(slot) else nil
end

-- The profile of the character `target` plays now (nil outside the world).
local function build(target: Player, given: Types.CharacterData?): { [string]: any }?
	local char: Types.CharacterData? = given or PlayerStateService.GetCharacter(target)
	if not char then
		return nil
	end
	local guild = GuildService.Data(target)
	local account: Types.AccountData? = DataService.GetData(target)
	local frame = account and account.cosmetics.equipped.frame
	local st = AchievementView.read(account, char)
	local summary = AchievementView.summary(st)
	local ctx = Titles.contextOf(account, MonetizationService.HasVip(target))
	local shown = Titles.shown(char, nil, ctx)
	local args = if shown then Titles.argsOf(char, shown) else nil
	local derived = PlayerStateService.Get(target, { "derived" })
	local class = Classes.get(char.class)
	local magic = class ~= nil and class.basicAttack.kind == "magic"
	return {
		userId = target.UserId,
		slot = slotOf(target),
		name = char.name,
		class = char.class,
		level = char.level,
		guild = if guild then `[{guild.tag}] {guild.name}` else nil,
		pvp = table.clone(char.pvp),
		equipment = table.clone(char.equipment),
		createdAt = char.createdAt,
		title = shown,
		-- S128: the season of an arena season title (ProfileWindow, UI/TitleText)
		titleSeason = if args then args.season else nil,
		frame = if type(frame) == "string" then frame else nil,
		ach = {
			glory = summary.glory,
			done = summary.done,
			total = summary.total,
			show = AchievementView.showcase(st, Config.Achievements.profileShow),
		},
		-- AUD-postac2 (P6)
		power = if type(derived) == "table" and type(derived.power) == "number" then derived.power else 0,
		vals = ProfileCompare.vals(if type(derived) == "table" then derived.values else nil, magic),
		dir = if class then Paths.mainOf(char) else nil,
	}
end

local function keyOf(userId: number): string
	return `p_{math.floor(userId)}`
end

-- Saves `profile` as its slot's last state (and the account's last character), unless nothing changed.
local function save(player: Player, profile: { [string]: any })
	local slot = profile.slot
	local keyStore = store
	if not keyStore or type(slot) ~= "string" then
		return
	end
	local ok, json = pcall(HttpService.JSONEncode, HttpService, profile)
	if not ok or written[player] == json then
		return
	end
	written[player] = json
	local userId = player.UserId
	local saved = table.clone(profile)
	saved.at = os.time()
	task.spawn(function()
		local done = keyStore:update(keyOf(userId), function(current: any?): (any?, string?)
			local record = if type(current) == "table" then current else {}
			record.chars = if type(record.chars) == "table" then record.chars else {}
			record.chars[slot] = saved
			record.last = slot
			return record, nil
		end)
		if not done then
			log:warn("profile save of %d failed", userId)
			if written[player] == json then
				written[player] = nil -- try again next round
			end
		end
	end)
end

-- The last saved state of an account's character (`slot`, else the last one played): (profile?, failed).
local function load(userId: number, slot: string?): (any?, boolean)
	local keyStore = store
	if not keyStore then
		return nil, false
	end
	local ok, record = keyStore:get(keyOf(userId))
	if not ok then
		return nil, true
	end
	if type(record) ~= "table" or type(record.chars) ~= "table" then
		return nil, false
	end
	local pick = if slot and record.chars[slot] then slot else record.last
	local saved = if type(pick) == "string" then record.chars[pick] else nil
	return if type(saved) == "table" then saved else nil, false
end

local function profile(_viewer: Player, userId: number, slot: string?): (boolean, any)
	local want = if type(slot) == "string" and #slot <= 8 then slot else nil
	local target = Players:GetPlayerByUserId(userId)
	if target and (want == nil or want == slotOf(target)) then
		local live = build(target)
		if live then
			return true, live
		end
	end
	local saved, failed = load(userId, want)
	if saved then
		saved.userId = userId
		return true, saved
	end
	-- a ranking row's other character with nothing saved while the player is online: the one online
	if target then
		local live = build(target)
		if live then
			return true, live
		end
	end
	return false, if failed then "profile.error.store" else "profile.error.notFound"
end

function ProfileService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	GuildService = registry.Get("GuildService")
	MonetizationService = registry.Get("MonetizationService")
	DataService = registry.Get("DataService")
	CharacterService = registry.Get("CharacterService")
end

function ProfileService.Start()
	store = KeyStore.new(Config.Profile.store, DataService.HasDataStoreAccess)
	Net.Handle("PlayerProfile", profile)
	CharacterService.CharacterLeaving:Connect(function(player: Player, character: Types.CharacterData)
		local ok, built = pcall(build, player, character)
		if ok and built then
			save(player, built)
		end
		written[player] = nil
	end)
	CharacterService.CharacterDeleted:Connect(function(player: Player, _character: any, slotKey: string?)
		local keyStore = store
		if type(slotKey) ~= "string" or not keyStore then
			return
		end
		local userId = player.UserId
		task.spawn(function()
			keyStore:update(keyOf(userId), function(current: any?): (any?, string?)
				if type(current) ~= "table" or type(current.chars) ~= "table" or current.chars[slotKey] == nil then
					return nil, nil -- nothing saved for it: no write
				end
				current.chars[slotKey] = nil
				if current.last == slotKey then
					current.last = next(current.chars)
				end
				return current, nil
			end)
		end)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		written[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(Config.Profile.saveEvery)
			for _, player in Players:GetPlayers() do
				if PlayerStateService.GetPhase(player) == "playing" then
					local ok, built = pcall(build, player)
					if ok and built then
						save(player, built)
					end
				end
			end
		end
	end)
end

return ProfileService
