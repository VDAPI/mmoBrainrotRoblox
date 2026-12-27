-- HUD states for the critic: hud_calm, hud_fight (target, effects, party, casting), hud_boss, hud_dead.
local PS = H.server.registry.Get("PlayerStateService")
local function set(path, value)
	PS.Set(H.player, path, value)
end
local Fake = C.Fake
local now = Fake.game:GetService("Workspace"):GetServerTimeNow()
Fake.task.spawn(function()
	C.require(C.RS.Shared.Net).Send("TutorialSkip")
end)
H.admin("pathmax")
H.run(3)
local SKILLS = { "mightyStrike", "shieldSweep", "charge", "shieldBash", "taunt", "crushingBlow", "earthquake", "battleCry", "shieldWall" }
for slot, id in SKILLS do
	H.invoke("AllocateSkills", "onehand", { [id] = 1 })
	H.run(0.6)
	print(id, H.invoke("SetHotbar", slot, id))
end
set({ "character", "exp" }, 61000)
wm().CloseAll()
H.run(20)
shot("hud_calm", BACK)

-- a target: an Elite with effects, two party members, our own effects, the health at 55%
local world = Fake.game:GetService("Workspace")
local V3 = require("@lune/roblox").Vector3
local function figure(name, x)
	local model = Fake.new("Model")
	model.Name = name
	local root = Fake.new("Part")
	root.Name = "HumanoidRootPart"
	root.Position = V3.new(x, 3, -8)
	root.Parent = model
	model.PrimaryPart = root
	model.Parent = world
	return model
end
local mob = figure("mob", 6)
for key, value in {
	MonsterId = MONSTER or "bog_witch",
	Variant = "elite",
	Level = 44,
	Hp = 18400,
	MaxHp = 31000,
	AggroUserId = 1,
	Effects = `slow:{now + 6}:30;bleed:{now + 9}::3;armorBreak:{now + 12}:15`,
} do
	mob:SetAttribute(key, value)
end
local me = Fake.game:GetService("Players").LocalPlayer.Character
me:SetAttribute("Effects", `statBuff/warcry:{now + 48};haste:{now + 21};poison:{now + 7}::2;shield:{now + 9}`)
local function member(id, name, class, level, hp, mana)
	return {
		id = id,
		name = name,
		class = class,
		level = level,
		hp = hp,
		maxHp = 2400,
		mana = mana,
		maxMana = 900,
		map = "city",
		x = 10,
		z = 10,
		dead = hp == 0,
	}
end
set({ "party" }, {
	leader = 1,
	members = {
		member(1, "Dawidek", "Warrior", 42, 1560, 120),
		member(2, "Neppo", "Cleric", 39, 2210, 640),
		member(3, "Zimorodek_77", "Hunter", 44, 610, 210),
	},
})
set({ "character", "hp" }, 1560)
C.Fake.task.spawn(function()
	C.require(C.client.Controllers.TargetController).SetTarget(mob)
end)
H.run(3)
shot("hud_fight", BACK)

set({ "boss" }, {
	id = "morvane",
	nameKey = "boss.morvane.name",
	hp = 812000,
	maxHp = 1450000,
	phase = 2,
	endsAt = now + 600,
	enrageAt = now + 214,
	enraged = false,
	shielded = false,
	staggered = false,
	shieldAdds = 0,
	returns = 2,
	maxReturns = 3,
	furyPulses = 0,
})
H.run(2)
shot("hud_boss", BACK)
set({ "boss" }, nil)
set({ "party" }, nil)
set({ "character", "hp" }, 0)
set({ "death" }, {
	diedAt = now + 25,
	respawnAt = now + 35,
	deadline = now + 60,
	cost = 25,
	dungeon = false,
	hereCost = 12,
	place = "city",
	stays = false,
})
H.run(3)
shot("hud_dead", BACK)
report(500)
