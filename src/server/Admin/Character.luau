--!strict
-- Admin commands: character (S23). Metadata (arguments, usage) in Shared.Data.AdminCommands; AdminService runs
-- them for the chat and the dev panel. Required from AdminService.Init, after Context has the services.

local AssetService = game:GetService("AssetService")
local Shared = game:GetService("ReplicatedStorage").Shared

local CharacterLook = require(Shared.Logic.CharacterLook)
local ClassLooks = require(Shared.Data.ClassLooks)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local FullElixir = require(Shared.Logic.FullElixir)
local Luck = require(Shared.Logic.Luck)
local MountData = require(Shared.Data.Mounts)
local Mounts = require(Shared.Logic.Mounts)
local LuckData = require(Shared.Data.Luck)
local PartyBonus = require(Shared.Logic.PartyBonus)
local Rarities = require(Shared.Data.Rarities)
local Time = require(Shared.Logic.Time)
local TitleData = require(Shared.Data.Titles)
local TryLook = require(Shared.Logic.TryLook)
local Tutorial = require(Shared.Logic.Tutorial)
local UseBlocks = require(Shared.Logic.UseBlocks)

local UseGuards = require(script.Parent.Parent.UseGuards)

local Context = require(script.Parent.Context)

local reply = Context.reply
local withCharacter = Context.withCharacter
local parseAmount = Context.parseAmount

local PlayerStateService = Context.services.PlayerStateService
local LevelService = Context.services.LevelService
local ResourceService = Context.services.ResourceService
local StatService = Context.services.StatService
local SkillService = Context.services.SkillService
local PathService = Context.services.PathService
local PartyService = Context.services.PartyService
local MountService = Context.services.MountService
local TitleService = Context.services.TitleService
local CosmeticService = Context.services.CosmeticService

local commands: { [string]: (player: Player, args: { string }) -> ...any } = {}

-- S125: a timed title for tests (0 days takes it away).
commands.timedtitle = function(player, args)
	local id = args[1] or ""
	local days = math.floor(tonumber(args[2]) or 7)
	local def = TitleData.get(id)
	if not def or def.req.kind ~= "timed" then
		reply(player, "admin.title.notTimed")
		return
	end
	withCharacter(player, function()
		if days <= 0 then
			TitleService.RemoveTimed(player, id)
			reply(player, "admin.title.removed", { id = id })
			return
		end
		local untilTs = math.floor(Clock.now()) + days * 86400
		TitleService.GrantTimed(player, id, untilTs)
		local year, month, day = Time.civil(untilTs)
		reply(player, "admin.title.timed", { id = id, ["until"] = string.format("%d-%02d-%02d", year, month, day) })
	end)
end

commands.lvl = function(player, args)
	local level = parseAmount(args[1])
	if level == nil or level < 1 then
		reply(player, "admin.usage.lvl")
		return
	end
	withCharacter(player, function()
		LevelService.SetLevel(player, level)
		reply(player, "admin.lvl.ok", { level = PlayerStateService.Get(player, { "character", "level" }) })
	end)
end

commands.exp = function(player, args)
	local amount = parseAmount(args[1])
	if amount == nil or amount <= 0 then
		reply(player, "admin.usage.exp")
		return
	end
	withCharacter(player, function()
		local levels = LevelService.GiveExp(player, amount, "admin")
		reply(player, "admin.exp.ok", { amount = amount, levels = levels })
	end)
end

commands.stats = function(player, args)
	if args[1] ~= "reset" then
		reply(player, "admin.usage.stats")
		return
	end
	withCharacter(player, function()
		LevelService.ResetStats(player)
		reply(player, "admin.stats.ok")
	end)
end

commands.heal = function(player)
	withCharacter(player, function()
		if ResourceService.IsDead(player) then
			reply(player, "admin.heal.dead")
			return
		end
		ResourceService.Restore(player)
		reply(player, "admin.heal.ok")
	end)
end

-- S122: the character's Elixir of Wholeness counter (Logic/FullElixir).
commands.elixir = function(player, args)
	withCharacter(player, function()
		local now = os.time()
		if args[1] == "reset" then
			PlayerStateService.Set(player, { "character", "fullElixir" }, table.clone(FullElixir.EMPTY))
			reply(player, "admin.elixir.reset")
		elseif args[1] == "info" then
			local state = PlayerStateService.Get(player, { "character", "fullElixir" })
			reply(player, "admin.elixir.info", {
				used = FullElixir.usedToday(state, now),
				max = Config.FullElixir.dailyLimit,
				ready = FullElixir.readyIn(state, now),
			})
		else
			reply(player, "admin.usage.elixir")
		end
	end)
end

-- S122: what blocks the elixir and the cloak for the caller right now (src/server/UseGuards) and what waits; S134d: Auto
-- Potions and Auto Hunt too (every UseBlocks feature).
commands.useblocks = function(player)
	local pending: { string } = {}
	for reason, session in UseBlocks.PENDING do
		table.insert(pending, `{reason} ({session})`)
	end
	table.sort(pending)
	for _, feature in UseBlocks.FEATURES do
		local list = UseBlocks.LISTS[feature]
		local active = UseGuards.active(player, list)
		reply(player, "admin.useblocks.line", {
			feature = feature,
			active = if #active > 0 then table.concat(active, ", ") else "-",
			pending = if #pending > 0 then table.concat(pending, ", ") else "-",
		})
	end
	for _, reason in UseBlocks.reasons() do
		local err = UseGuards.lastError(reason)
		if err then
			reply(player, "admin.useblocks.error", { reason = reason, err = err })
		end
	end
end

commands.god = function(player)
	withCharacter(player, function()
		local enabled = not ResourceService.IsGod(player)
		ResourceService.SetGod(player, enabled)
		reply(player, if enabled then "admin.god.on" else "admin.god.off")
	end)
end

commands.sprint = function(player)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	reply(player, "admin.sprint.info", {
		on = if StatService.IsSprinting(player) then "ON" else "OFF",
		speed = if humanoid then string.format("%.1f", humanoid.WalkSpeed) else "-",
	})
end

-- S28: /nocd [on|off]: no cooldowns and no costs together.
commands.nocd = function(player, args)
	local on = args[1] ~= "off"
	SkillService.SetNoCooldowns(player, on)
	SkillService.SetInfiniteResources(player, on)
	reply(player, if on then "admin.nocd.on" else "admin.nocd.off")
end

commands.cd = function(player, args)
	if args[1] ~= "off" and args[1] ~= "on" then
		reply(player, "admin.usage.cd")
		return
	end
	SkillService.SetNoCooldowns(player, args[1] == "off")
	reply(player, if args[1] == "off" then "admin.cd.off" else "admin.cd.on")
end

commands.res = function(player, args)
	if args[1] ~= "inf" and args[1] ~= "off" then
		reply(player, "admin.usage.res")
		return
	end
	SkillService.SetInfiniteResources(player, args[1] == "inf")
	reply(player, if args[1] == "inf" then "admin.res.on" else "admin.res.off")
end

-- S23 -------------------------------------------------------------------------------------------------

commands.statpoints = function(player, args)
	local n = parseAmount(args[1])
	if n == nil or n < 0 then
		reply(player, "admin.usage.statpoints")
		return
	end
	withCharacter(player, function()
		PlayerStateService.Set(player, { "character", "statPoints" }, n)
		reply(player, "admin.statpoints.ok", { n = n })
	end)
end

commands.speed = function(player, args)
	local value = args[1]
	if value == "off" then
		StatService.SetSpeedOverride(player, nil)
		reply(player, "admin.speed.off")
		return
	end
	local speed = tonumber(value)
	if not speed or speed ~= speed or speed < 1 or speed > 300 then
		reply(player, "admin.usage.speed")
		return
	end
	StatService.SetSpeedOverride(player, speed)
	reply(player, "admin.speed.ok", { speed = speed })
end

-- S96: /mount info | give [id] | take [id] | lvl <1-5> | ride | off
commands.mount = function(player, args)
	local action = args[1]
	withCharacter(player, function()
		local character = PlayerStateService.GetCharacter(player)
		local state = (character and character.mounts) or { owned = {}, riding = false }
		local active, lvl = Mounts.activeOf(state)
		if action == "info" then
			local owned: { string } = {}
			for id, entry in state.owned do
				table.insert(owned, `{id} {entry.lvl}`)
			end
			table.sort(owned)
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			reply(player, "admin.mount.info", {
				owned = if #owned > 0 then table.concat(owned, ", ") else "-",
				active = active or "-",
				riding = if MountService.IsRiding(player) then "ON" else "OFF",
				speed = if humanoid then string.format("%.1f", humanoid.WalkSpeed) else "-",
				mul = string.format("%.2f", Mounts.speedMul(active, lvl)),
				time = tostring(Mounts.mountTime(lvl)),
			})
		elseif action == "give" then
			local id = args[2] or "mount_horse"
			if not MountData.get(id) then
				reply(player, "admin.mount.unknown", { id = id })
			elseif MountService.Grant(player, id, "admin") then
				reply(player, "admin.mount.given", { id = id })
			else
				reply(player, "admin.mount.already", { id = id })
			end
		elseif action == "take" then
			local id = args[2] or active
			if id and MountService.Take(player, id) then
				reply(player, "admin.mount.taken", { id = id })
			else
				reply(player, "admin.mount.unknown", { id = id or "-" })
			end
		elseif action == "lvl" then
			local n = parseAmount(args[2])
			if not n or not active then
				reply(player, "admin.usage.mount")
				return
			end
			MountService.SetLevel(player, active, n)
			local entry = (PlayerStateService.Get(player, { "character", "mounts", "owned", active }) or {}) :: any
			reply(player, "admin.mount.lvl", { id = active, lvl = entry.lvl or n })
		elseif action == "ride" then
			local ok, err = MountService.Ride(player, true)
			if not ok then
				reply(player, err or "admin.usage.mount", { level = Config.Mount.minLevel })
			end
		elseif action == "off" then
			MountService.Interrupt(player)
			MountService.Dismount(player, "admin")
		else
			reply(player, "admin.usage.mount")
		end
	end)
end

-- S97: every mount at its start level (premium too: admins test everything).
commands.mountall = function(player)
	withCharacter(player, function()
		local n = 0
		for _, def in MountData.list do
			if MountService.Grant(player, def.id, "admin") then
				n += 1
			end
		end
		reply(player, "admin.mount.all", { n = n })
	end)
end

-- S132: the look of the character without a cost and without touching the free change; "reset" = the default look.
commands.charlook = function(player, args)
	withCharacter(player, function()
		local look: ClassLooks.Look
		if args[1] == "reset" then
			look = CharacterLook.normalize(nil)
		else
			-- W10: face, skin and hair given; the other fields keep the character's value
			local char: any = PlayerStateService.GetCharacter(player)
			look = CharacterLook.normalize(char and char.look)
			look.face, look.skin, look.hair = args[1] or "", args[2] or "", args[3] or ""
			for _, id in { look.face, look.skin, look.hair } do
				if not (ClassLooks.faceById[id] or ClassLooks.skinById[id] or ClassLooks.hairById[id]) then
					reply(player, "admin.charlook.bad", { id = id })
					return
				end
			end
			-- owner 2026-12-25: the face says whether it is a man or a woman
			local face = ClassLooks.faceById[look.face]
			look.sex = if face then face.sex else nil
			-- hair fixes 2026-10-31: a hairstyle with its own colour range takes the nearest colour it offers
			look = CharacterLook.normalize(look)
		end
		if not CosmeticService.AdminSetLook(player, look) then
			reply(player, "admin.usage.charlook")
			return
		end
		reply(player, "admin.charlook.set", {
			face = `@look.face.{look.face}`,
			skin = look.skin,
			hair = `@look.hair.{look.hair}`,
		})
	end)
end

-- S132: the free look change again (the creator's one).
commands.lookfree = function(player)
	withCharacter(player, function()
		PlayerStateService.Set(player, { "character", "lookFree" }, true)
		reply(player, "admin.lookfree.ok")
	end)
end

-- S132: "Show my Roblox avatar" like the options window (CosmeticService.SetRobloxAvatar).
commands.avatarmode = function(player, args)
	if args[1] ~= "on" and args[1] ~= "off" then
		reply(player, "admin.usage.avatarmode")
		return
	end
	CosmeticService.SetRobloxAvatar(player, args[1] == "on")
	reply(player, "admin.avatarmode.ok", { mode = args[1] })
end

-- Catalog clothing 2026-11-01 (docs/WYGLAD-KLAS.md §3): catalog items tried on the live character over its look
-- (layered ones fitted), procedural garments taken off, another body; kept through respawns until "clear".
local function bundleBody(bundleId: number): { [string]: number }?
	local ok, details = pcall(function()
		return AssetService:GetBundleDetailsAsync(bundleId)
	end)
	return if ok and type(details) == "table" then TryLook.bodyFromBundle(details.Items) else nil
end

commands.trylook = function(player, args)
	local parsed, err, errArgs = TryLook.parse(args)
	if not parsed then
		reply(player, err or "admin.usage.trylook", errArgs)
		reply(player, "admin.usage.trylook")
		return
	end
	withCharacter(player, function()
		local trial = CosmeticService.GetTrial(player)
		if parsed.kind == "show" then
			local text = TryLook.describe(trial)
			reply(player, if text ~= "" then "admin.trylook.now" else "admin.trylook.none", { text = text })
			return
		elseif parsed.kind == "clear" then
			CosmeticService.SetTrial(player, nil)
			reply(player, "admin.trylook.cleared")
			return
		end
		if parsed.kind == "body" and parsed.bundle then
			local body = bundleBody(parsed.bundle)
			if not body then
				reply(player, "admin.trylook.bundle", { id = parsed.bundle })
				return
			end
			parsed.body = body
		end
		local nextTrial = TryLook.merge(trial, parsed)
		CosmeticService.SetTrial(player, nextTrial)
		local text = TryLook.describe(nextTrial)
		reply(player, if text ~= "" then "admin.trylook.now" else "admin.trylook.cleared", { text = text })
	end)
end

-- Level + the full gear set of the character's class at that level (Logic/DevPreset), rolled at `rarity` with
-- upgrade `up`, equipped through the normal Equip path (old pieces go to the backpack). Owner 2026-10-23: item level =
-- the chosen level and every piece rolled best for the class (Context.giveBestSet).
commands.preset = function(player, args)
	local level = parseAmount(args[1])
	local rarity = Rarities.parse(args[2])
	local up = math.clamp(parseAmount(args[3]) or 0, 0, 9)
	if not level or not rarity then
		reply(player, "admin.usage.preset")
		return
	end
	withCharacter(player, function()
		local ilvl = math.clamp(level, 1, Config.MaxLevel)
		LevelService.SetLevel(player, ilvl)
		local equipped, full = Context.giveBestSet(player, ilvl, rarity, up)
		if full then
			reply(player, "inventory.full")
		end
		reply(player, "admin.preset.ok", { level = ilvl, rarity = rarity, up = up, n = equipped })
	end)
end

-- S57: class paths -----------------------------------------------------------------------------------------------

commands.node = function(player, args)
	local id = args[1]
	local rank = if args[2] then tonumber(args[2]) else nil
	if not id or (args[2] and rank == nil) then
		reply(player, "admin.usage.node")
		return
	end
	withCharacter(player, function()
		if not PathService.AdminSetNode(player, id, rank) then
			reply(player, "admin.node.unknown", { id = id })
			return
		end
		local now = PlayerStateService.Get(player, { "character", "path", "nodes", id }) or 0
		reply(player, "admin.node.ok", { id = id, rank = now })
	end)
end

commands.pathmax = function(player, args)
	withCharacter(player, function()
		local bought, err = PathService.AdminMax(player, args[1])
		if err == "admin.path.unknown" then
			reply(player, err, { id = args[1] })
			return
		end
		if bought == 0 then
			reply(player, "admin.pathmax.noPath")
			return
		end
		reply(player, "admin.pathmax.ok", { bought = bought })
	end)
end

commands.bp = function(player, args)
	local skillId, rank, option = args[1], tonumber(args[2]), args[3]
	if not skillId or (rank ~= 5 and rank ~= 10) or (option ~= "a" and option ~= "b") then
		reply(player, "admin.usage.bp")
		return
	end
	withCharacter(player, function()
		local ok, err = PathService.AdminChooseBp(player, skillId, rank :: number, option)
		if not ok then
			reply(player, err or "admin.usage.bp")
			return
		end
		reply(player, "admin.bp.ok", { key = `{skillId}:{rank}`, option = string.upper(option) })
	end)
end

commands.resetskills = function(player)
	withCharacter(player, function()
		PathService.AdminReset(player)
		reply(player, "admin.resetskills.ok")
	end)
end

-- S137 (DESIGN-18 §11): /skillrank <skillId> <rank> [pool] (no points, no limit), /skillmax [pool] (buys like a
-- player), /skillreset (free), /pool (the active pool and the free points), /respecfree [on|off].
commands.skillrank = function(player, args)
	local skillId, rank, pool = args[1], tonumber(args[2]), args[3]
	if not skillId or rank == nil then
		reply(player, "admin.usage.skillrank")
		return
	end
	withCharacter(player, function()
		local ok, err = PathService.AdminSkillRank(player, skillId, rank :: number, pool)
		if not ok then
			reply(player, err or "admin.usage.skillrank")
			return
		end
		reply(player, "admin.skillrank.ok", { skill = skillId, rank = math.floor(rank :: number) })
	end)
end

commands.skillmax = function(player, args)
	withCharacter(player, function()
		local bought, err = PathService.AdminSkillMax(player, args[1])
		if err then
			reply(player, err)
			return
		end
		reply(player, "admin.skillmax.ok", { n = bought })
	end)
end

commands.skillreset = function(player)
	withCharacter(player, function()
		PathService.AdminSkillReset(player)
		reply(player, "admin.skillreset.ok")
	end)
end

commands.pool = function(player)
	withCharacter(player, function()
		local info = PathService.AdminPoolInfo(player)
		if not info then
			return
		end
		local parts: { string } = {}
		for id, n in info.free do
			table.insert(parts, `{id} {n}`)
		end
		table.sort(parts)
		reply(player, "admin.pool.info", {
			active = info.active,
			bar = if info.barPool ~= "" then info.barPool else "-",
			free = table.concat(parts, ", "),
			respec = if info.respecFree then "1" else "0",
		})
	end)
end

commands.respecfree = function(player, args)
	withCharacter(player, function()
		local on = args[1] ~= "off"
		PathService.AdminRespecFree(player, on)
		reply(player, "admin.respecfree.ok", { mode = if on then "on" else "off" })
	end)
end

-- S58: /buildset <1|2|copy> (ROZWOJ 3.3): everywhere, no place, combat, death or cooldown checks.
commands.buildset = function(player, args)
	local action = args[1]
	if action ~= "1" and action ~= "2" and action ~= "copy" then
		reply(player, "admin.usage.buildset")
		return
	end
	withCharacter(player, function()
		local slot = if PlayerStateService.Get(player, { "character", "buildSlot" }) == 2 then 2 else 1
		if action == "copy" then
			PathService.AdminCopy(player)
			reply(player, "admin.buildset.copied", { from = slot, to = 3 - slot })
		elseif tonumber(action) == slot then
			reply(player, "admin.buildset.same", { n = slot })
		else
			PathService.AdminSwitch(player)
			reply(player, "admin.buildset.ok", { n = 3 - slot })
		end
	end)
end

-- S60: /luck: own luck, the party's (no range) and the class variety bonus (read only).
local function pct(value: number): number
	return math.floor(value + 0.5)
end

local function mul(value: number): string
	return string.format("%.2f", value)
end

commands.luck = function(player)
	withCharacter(player, function()
		local own = PathService.GetLuck(player)
		reply(player, "admin.luck.self", {
			drop = pct(StatService.GetValue(player, "dropBonus")),
			item = pct(Luck.capped("monsterItem", own.monsterItem)),
			elite2 = pct(Luck.capped("elite2", own.elite2)),
			gold = pct(Luck.capped("gold", own.gold)),
			mul = mul(1 + Luck.capped("bossLegendary", own.bossLegendary) / 100),
			upgrade = pct(Luck.capped("bossUpgrade", own.bossUpgrade)),
			extra = pct(Luck.capped("bossExtra", own.bossExtra)),
		})
		local members: { Luck.Member } = {}
		local classes: { string } = {}
		for _, member in PartyService.Members(player) do
			local data = PlayerStateService.GetCharacter(member)
			table.insert(members, {
				name = if data then data.name else member.Name,
				dropBonus = StatService.GetValue(member, "dropBonus"),
				luck = PathService.GetLuck(member),
			})
			table.insert(classes, if data then data.class else "")
		end
		local monster = Luck.monster(members)
		local boss = Luck.boss(members)
		reply(player, "admin.luck.group", {
			n = #members,
			itemBonus = pct(monster.itemBonus),
			personal = pct(monster.personal),
			fortune = pct(monster.fortune),
			cap = LuckData.monsterItemCap,
			gold = pct(monster.gold),
			elite2 = mul(monster.elite2Mul),
			mul = mul(boss.legendaryMul),
			upgrade = pct(boss.upgrade * 100),
			extra = pct(boss.extra * 100),
			from = boss.from or "-",
		})
		local distinct: { [string]: boolean } = {}
		local count = 0
		for _, id in classes do
			if id ~= "" and not distinct[id] then
				distinct[id] = true
				count += 1
			end
		end
		reply(player, "admin.luck.variety", { pct = PartyBonus.variety(classes), classes = count })
	end)
end

-- S151: /ach list [player] | give <id> [player] | reset <id|all> [player] | counter <counter> <value> [player] |
-- backfill [player]: achievements of the caller or of a named player (AchievementService). Reset keeps paid shards.
commands.ach = function(player, args)
	local AchievementService = Context.services.AchievementService
	local action = args[1]
	-- the player is the argument after the action's own ones
	local own = if action == "list" or action == "backfill"
		then 0
		elseif action == "counter" or action == "best" then 2
		else 1
	local name = args[2 + own]
	local target = player
	if name and name ~= "" then
		local found = Context.services.AdminService.FindPlayer(name)
		if not found then
			reply(player, "admin.player.none")
			return
		end
		target = found
	end
	if not PlayerStateService.GetCharacter(target) then
		reply(player, "admin.player.none")
		return
	end
	if action == "list" then
		local lines = AchievementService.List(target) or {}
		local done = 0
		for _, line in lines do
			if string.find(line, "✓", 1, true) then
				done += 1
			end
		end
		for _, line in lines do
			reply(player, "admin.ach.line", { line = line })
		end
		reply(player, "admin.ach.summary", { name = target.Name, done = done, total = #lines })
	elseif action == "give" then
		local id = args[2] or ""
		if AchievementService.Give(target, id) then
			reply(player, "admin.ach.given", { id = id, name = target.Name })
		else
			reply(player, "admin.ach.notGiven", { id = id })
		end
	elseif action == "reset" then
		local n = AchievementService.Reset(target, args[2] or "")
		if n == nil then
			reply(player, "admin.ach.notGiven", { id = args[2] or "" })
		else
			reply(player, "admin.ach.reset", { n = n, name = target.Name })
		end
	elseif action == "counter" then
		local counter = args[2] or ""
		local value = tonumber(args[3])
		if value and AchievementService.SetCounter(target, counter, value) then
			reply(player, "admin.ach.counter", { counter = counter, value = math.floor(value), name = target.Name })
		else
			reply(player, "admin.ach.badCounter", { counter = counter })
		end
	elseif action == "backfill" then
		reply(player, "admin.ach.backfill", { n = AchievementService.Backfill(target), name = target.Name })
	elseif action == "best" then
		-- S151c: bestiary kills
		local id = args[2] or ""
		local value = tonumber(args[3])
		local kills = if value then AchievementService.AddBestiaryKills(target, id, value) else nil
		if kills then
			reply(player, "admin.ach.best", { id = id, n = kills, name = target.Name })
		else
			reply(player, "admin.ach.badBest", { id = id })
		end
	else
		reply(player, "admin.usage.ach")
	end
end

-- S153: the caller's returning bonus and "What has changed" letter (account.returning, account.stats.lastSeen).
-- info | grant [seconds] | clear | away <days> (the check now as after `days` away) | letter (the letter again)
commands.returning = function(player, args)
	local ReturningService = Context.services.ReturningService
	local action, value = args[1], tonumber(args[2])
	if action == "info" then
		local info = ReturningService.Info(player)
		if not info then
			reply(player, "admin.usage.returning")
			return
		end
		local now = Clock.now()
		reply(player, "admin.returning.info", {
			left = math.ceil(info.left / 60),
			bonus = info.bonus,
			days = if info.lastSeen > 0 then string.format("%.1f", (now - info.lastSeen) / 86400) else "-",
			since = if info.at > 0 then string.format("%.1f", (now - info.at) / 86400) else "-",
			seen = info.seen,
			level = info.maxLevel,
		})
	elseif action == "grant" then
		local seconds = if value and value > 0 then math.floor(value) else nil
		if ReturningService.Grant(player, seconds) then
			reply(player, "admin.returning.granted")
		else
			reply(player, "admin.usage.returning")
		end
	elseif action == "clear" then
		if ReturningService.Clear(player) then
			reply(player, "admin.returning.cleared")
		else
			reply(player, "admin.usage.returning")
		end
	elseif action == "away" then
		if not value or value < 0 then
			reply(player, "admin.usage.returning")
			return
		end
		local granted = ReturningService.Away(player, value)
		if granted == nil then
			reply(player, "admin.usage.returning")
		else
			reply(player, if granted then "admin.returning.granted" else "admin.returning.notGranted")
		end
	elseif action == "letter" then
		if ReturningService.ResetLetter(player) then
			reply(player, "admin.returning.letter")
		else
			reply(player, "admin.usage.returning")
		end
	else
		reply(player, "admin.usage.returning")
	end
end

-- S155: the caller's hands-on tutorial (character.tutorial, Logic/Tutorial).
-- info | reset (step 1, the reward waits again) | step <id> | done
commands.tutorial = function(player, args)
	local TutorialService = Context.services.TutorialService
	local action = args[1]
	withCharacter(player, function()
		if action == "info" then
			local state = TutorialService.Info(player)
			if not state then
				reply(player, "admin.usage.tutorial")
				return
			end
			local pending = {}
			for id in state.pending or {} do
				table.insert(pending, id)
			end
			table.sort(pending)
			local current = Tutorial.STEPS[state.step]
			reply(player, "admin.tutorial.info", {
				step = state.step,
				id = if current then current.id else "-",
				done = tostring(state.done),
				skipped = tostring(state.skipped),
				reward = tostring(state.reward),
				pending = if #pending > 0 then table.concat(pending, ", ") else "-",
			})
		elseif action == "reset" then
			TutorialService.Reset(player)
			reply(player, "admin.tutorial.reset")
		elseif action == "step" then
			if TutorialService.SetStep(player, args[2] or "") then
				reply(player, "admin.tutorial.step", { id = args[2] })
			else
				reply(player, "admin.usage.tutorial")
			end
		elseif action == "done" then
			TutorialService.Finish(player)
			reply(player, "admin.tutorial.done")
		else
			reply(player, "admin.usage.tutorial")
		end
	end)
end

return commands
