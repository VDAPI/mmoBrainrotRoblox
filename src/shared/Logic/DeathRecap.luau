--!strict
-- walka-F (audyt walka-smierc P1): the "Defeated by..." card of the death screen. DeathService keeps the last blows a
-- player took (a small ring per player, Config.DeathRecap.hits within .window seconds), and at death this module turns
-- them into the card: who (the last named attacker), the finishing blow (the last blow), one tip (by the kind of
-- attacker and blow) and the last blows for the (i). Pure: no Roblox API (Lune tests).

local DeathRecap = {}

export type Kind = "monster" | "player" | "effect" | "fall" | "other"
export type Rank = "normal" | "elite" | "elite2" | "boss"

-- One blow taken. `at` is a server time; `who` identifies the attacker (distinct attackers for the "crowd" tip).
export type Hit = {
	at: number,
	amount: number,
	kind: Kind,
	who: string?,
	nameKey: string?, -- a monster's name key
	name: string?, -- a player's character name
	level: number?,
	rank: Rank?,
	blowKey: string?, -- the localized name of a named blow (an ability, a boss attack, an effect)
	area: boolean?, -- a telegraphed area blow (a red circle / cone on the ground)
}

-- What the death screen gets (the `death.recap` branch).
export type Recap = {
	kind: Kind,
	nameKey: string?,
	name: string?,
	level: number?,
	rank: Rank?,
	gap: number?, -- the attacker's level minus the player's (only when above)
	blowKey: string?,
	amount: number, -- the finishing blow's damage (0 for a fall)
	tip: string,
	tipArgs: { [string]: any }?,
	-- the last blows, oldest first: seconds before death, damage, the blow's or attacker's key / name
	hits: { { s: number, a: number, k: string?, n: string? } },
}

export type Cfg = { hits: number, window: number, levelGap: number, crowd: number }

-- Adds `hit` to `ring` (oldest first), dropping blows older than `cfg.window` and keeping at most `cfg.hits`.
function DeathRecap.push(ring: { Hit }, hit: Hit, cfg: Cfg)
	table.insert(ring, hit)
	DeathRecap.prune(ring, hit.at, cfg)
end

function DeathRecap.prune(ring: { Hit }, now: number, cfg: Cfg)
	while #ring > 0 and (now - ring[1].at > cfg.window or #ring > cfg.hits) do
		table.remove(ring, 1)
	end
end

-- The tip for a death. Order: what the player could have done right now first (leave the circle, the fall), then the
-- choice of fight (too high a level, a boss, an elite, a crowd), then the potion as the general advice.
function DeathRecap.tip(recap: Recap, attackers: number, cfg: Cfg): (string, { [string]: any }?)
	if recap.kind == "fall" then
		return "death.tip.fall", nil
	end
	local last = recap.hits[#recap.hits]
	local area = last ~= nil and (last :: any).area == true
	if area then
		return "death.tip.circle", nil
	end
	if recap.kind == "effect" then
		return "death.tip.effect", nil
	end
	if recap.kind == "player" then
		return "death.tip.pvp", nil
	end
	if recap.gap and recap.gap >= cfg.levelGap then
		return "death.tip.level", { gap = recap.gap }
	end
	if recap.rank == "boss" then
		return "death.tip.boss", nil
	end
	if recap.rank == "elite" or recap.rank == "elite2" then
		return "death.tip.party", nil
	end
	if attackers >= cfg.crowd then
		return "death.tip.crowd", nil
	end
	return "death.tip.potion", nil
end

-- Builds the card from the blows of the last `cfg.window` seconds before `diedAt`. `source` is the death's source
-- (ResourceService.Died): "world" with no blow = a fall into the void. `myLevel` = the dead player's level.
function DeathRecap.build(ring: { Hit }, diedAt: number, source: string, myLevel: number, cfg: Cfg): Recap
	local recent: { Hit } = {}
	for _, hit in ring do
		if diedAt - hit.at <= cfg.window then
			table.insert(recent, hit)
		end
	end
	local last = recent[#recent]
	-- the attacker: the last blow with a name (a poison tick names the monster that hit before it)
	local named: Hit? = nil
	for i = #recent, 1, -1 do
		local hit = recent[i]
		if hit.nameKey or hit.name then
			named = hit
			break
		end
	end
	local seen: { [string]: boolean } = {}
	local attackers = 0
	for _, hit in recent do
		if hit.who and not seen[hit.who] then
			seen[hit.who] = true
			attackers += 1
		end
	end
	local kind: Kind = if last then last.kind elseif source == "world" then "fall" else "other"
	local hits = {}
	for _, hit in recent do
		table.insert(hits, {
			s = math.max(0, math.floor((diedAt - hit.at) * 10 + 0.5) / 10),
			a = math.floor(hit.amount + 0.5),
			k = hit.blowKey or hit.nameKey,
			n = if hit.blowKey or hit.nameKey then nil else hit.name,
			area = if hit.area then true else nil,
		})
	end
	local level = if named then named.level else nil
	local recap: Recap = {
		kind = kind,
		nameKey = if named then named.nameKey else nil,
		name = if named then named.name else nil,
		level = level,
		rank = if named then named.rank else nil,
		gap = if level and level > myLevel then level - myLevel else nil,
		blowKey = if last then last.blowKey else nil,
		amount = if last then math.floor(last.amount + 0.5) else 0,
		tip = "",
		tipArgs = nil,
		hits = hits :: any,
	}
	local tip, args = DeathRecap.tip(recap, attackers, cfg)
	recap.tip = tip
	recap.tipArgs = args
	-- the client needs no `area` flag
	for _, hit in recap.hits do
		(hit :: any).area = nil
	end
	return recap
end

return DeathRecap
