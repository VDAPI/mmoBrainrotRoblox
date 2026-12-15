--!strict
-- The intro moments of a new character (start-R02, audit "pierwsza godzina": wow P1 / P7, samouczek P5, godzina P3;
-- data Data/Cutscenes.INTRO, rules Logic/Cutscenes). The server decides and saves; IntroController plays.
-- On entering the world it decides once per character (character.quests.scenes under INTRO.flags; no key = not decided):
-- a fresh character (Cutscenes.isFresh) owes the arrival flight, the omen on the road, the first kill and the first
-- skill (false); any other has them all seen (true), so an old character never gets them. The player attribute
-- INTRO.attribute ("VaelIntroDone") tells the tutorial when the arrival is over: false while it is owed, true once the
-- client reports it played or skipped (IntroSeen "arrival"), at once for a character that does not owe it, and after
-- INTRO.serverWait seconds anyway (a client that never reports; the scene stays owed for the next entry). nil between
-- characters. The first kill (CombatService.MonsterKilled, every credited player) and the first skill
-- (SkillService.Casted) are marked here and sent as IntroMoment; the omen is sent after INTRO.omen.kills kills on its
-- map in one session and marked seen when the client reports it (IntroSeen "frostOmen").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local CutsceneData = require(Shared.Data.Cutscenes)
local Cutscenes = require(Shared.Logic.Cutscenes)
local Net = require(Shared.Net)

local IntroService = {
	Name = "IntroService",
	Deps = { "PlayerStateService", "CharacterService", "CombatService", "SkillService" },
}

local INTRO = CutsceneData.INTRO
local FLAGS = INTRO.flags
-- IntroSeen ids -> flags the client may report
local REPORTED: { [string]: string } = { arrival = FLAGS.arrival, frostOmen = FLAGS.omen }

local PlayerStateService: any
local CharacterService: any
local CombatService: any
local SkillService: any

type Session = { token: number, omenKills: number, omenSent: boolean }
local sessions: { [Player]: Session } = {}
local tokens = 0

local function scenesOf(player: Player): { [string]: boolean }?
	local character = PlayerStateService.GetCharacter(player)
	local quests = character and character.quests
	local scenes = quests and quests.scenes
	return if type(scenes) == "table" then scenes else nil
end

local function setFlag(player: Player, flag: string, value: boolean)
	PlayerStateService.Set(player, { "character", "quests", "scenes", flag }, value)
end

-- Whether a moment is owed (false); not decided (nil) and seen (true) are not.
local function owed(player: Player, flag: string): boolean
	local scenes = scenesOf(player)
	return scenes ~= nil and scenes[flag] == false
end

local function onEntered(player: Player, character: any)
	tokens += 1
	local session: Session = { token = tokens, omenKills = 0, omenSent = false }
	sessions[player] = session
	local scenes = scenesOf(player)
	if not scenes then
		player:SetAttribute(INTRO.attribute, true)
		return
	end
	if scenes[FLAGS.arrival] == nil then
		local value = not Cutscenes.isFresh(character)
		for _, flag: string in FLAGS :: { [string]: string } do
			if scenes[flag] == nil then
				setFlag(player, flag, value)
			end
		end
	end
	local done = scenes[FLAGS.arrival] == true
	player:SetAttribute(INTRO.attribute, done)
	if not done then
		task.delay(INTRO.serverWait, function()
			if sessions[player] == session and player:GetAttribute(INTRO.attribute) == false then
				player:SetAttribute(INTRO.attribute, true)
			end
		end)
	end
end

local function onLeaving(player: Player)
	sessions[player] = nil
	player:SetAttribute(INTRO.attribute, nil)
end

local function onKilled(info: any, credit: { Player })
	for _, player in credit do
		if owed(player, FLAGS.kill) then
			setFlag(player, FLAGS.kill, true)
			Net.Fire(player, "IntroMoment", "firstKill", info.position)
		end
		local session = sessions[player]
		if session and not session.omenSent and info.mapId == INTRO.omen.map and owed(player, FLAGS.omen) then
			session.omenKills += 1
			if session.omenKills >= INTRO.omen.kills then
				session.omenSent = true
				Net.Fire(player, "IntroMoment", "frostOmen")
			end
		end
	end
end

local function onCasted(player: Player, skillId: string)
	if owed(player, FLAGS.skill) then
		setFlag(player, FLAGS.skill, true)
		Net.Fire(player, "IntroMoment", "firstSkill", skillId)
	end
end

local function introSeen(player: Player, id: string): (boolean, string?)
	local flag = REPORTED[id]
	local scenes = scenesOf(player)
	if not flag or not scenes then
		return false, "error.badRequest"
	end
	if scenes[flag] == false then
		setFlag(player, flag, true)
	end
	if id == "arrival" then
		player:SetAttribute(INTRO.attribute, true)
	end
	return true, nil
end

function IntroService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	CombatService = registry.Get("CombatService")
	SkillService = registry.Get("SkillService")
end

function IntroService.Start()
	CharacterService.CharacterEntered:Connect(onEntered)
	CharacterService.CharacterLeaving:Connect(onLeaving)
	CombatService.MonsterKilled:Connect(function(info: any, credit: { Player })
		onKilled(info, credit or {})
	end)
	SkillService.Casted:Connect(onCasted)
	Net.Handle("IntroSeen", introSeen)
	game:GetService("Players").PlayerRemoving:Connect(function(player: Player)
		sessions[player] = nil
	end)
end

return IntroService
