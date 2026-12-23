--!strict
-- walka-B (audits walka-trafienia P1-P5 and walka-reakcje P1, P4, SPOJNE 4, 5, 9): the hit recipe in numbers. Which of
-- Data/HitFx.tiers a damage event plays (an ordinary hit, a strong one = a critical, the killing blow, a blow on us),
-- the "Hit feel" option (settings.shake 0..HitFx.feelMax, default 1), how long a freeze lasts (never under
-- HitFx.minFrames frames of the device, at most HitFx.maxHitstop s) and how a blow on us glows the screen's edge. One
-- look for an attack and a skill alike. Pure: CombatFxController, AnimationController and Vfx/CameraShake read it.

local HitFx = require("../Data/HitFx")

local HitFeel = {}

export type Tier = HitFx.Tier

-- The "Hit feel" option as a factor: 0..HitFx.feelMax; nil or not a number = 1.
function HitFeel.feel(setting: any): number
	return if type(setting) == "number" and setting == setting then math.clamp(setting, 0, HitFx.feelMax) else 1
end

-- The row of a damage event `event` (the server's "dmg": `kb` the killing blow, `c` a critical, `dot` a tick) on a
-- target that is us (`onMe`): "hurt" (a blow on us), "kill", "strong", "normal"; nil for a tick or a blow that did
-- nothing (no recipe: no freeze, no flash).
function HitFeel.tierOf(event: { [string]: any }, amount: number, onMe: boolean): string?
	if amount <= 0 or event.dot then
		return nil
	end
	if onMe then
		return "hurt"
	end
	if event.kb == true then
		return "kill"
	end
	if event.c == true then
		return "strong"
	end
	return "normal"
end

-- The recipe of a row (unknown = "normal").
function HitFeel.recipe(tier: string?): Tier
	return HitFx.tiers[tier or "normal"] or HitFx.tiers.normal
end

-- Seconds the bodies freeze for a row: the row's `hitstop` (`heavy` for a heavy weapon when the row has one; a skill's
-- own `skillHitstop` instead on an ordinary hit, the larger of the two on a critical or the kill), times the option `feel` (0..feelMax) and `share` (a quiet
-- kill: HitFx.quietKill), at least HitFx.minFrames frames of `frameSeconds` (the device's frame; nil = 1/30) and at
-- most HitFx.maxHitstop. 0 when the option or the row gives none.
function HitFeel.hitstop(
	tier: string?,
	weaponType: string?,
	feel: number,
	share: number?,
	skillHitstop: number?,
	frameSeconds: number?
): number
	local row = HitFeel.recipe(tier)
	local base = row.hitstop
	if weaponType and row.heavy and HitFx.heavyWeapons[weaponType] then
		base = row.heavy
	end
	if skillHitstop then
		-- 2026-12-23: a skill's ordinary hit stops for its weight alone (a light one less than a basic attack)
		base = if tier == "normal" then skillHitstop else math.max(base, skillHitstop)
	end
	local seconds = base * feel * (share or 1)
	if seconds <= 0 then
		return 0
	end
	local frame = if frameSeconds and frameSeconds > 0 then frameSeconds else 1 / 30
	return math.min(math.max(seconds, HitFx.minFrames * frame), HitFx.maxHitstop)
end

-- Whether a body whose last stop began at `last` (nil: never) may stand still again at `now`: once in HitFx.stopEvery s,
-- a critical or the killing blow (`strong`) always.
function HitFeel.mayStop(last: number?, now: number, strong: boolean): boolean
	return strong or last == nil or now - last >= HitFx.stopEvery
end

-- Scales a freeze by the option and the same frame floor.
function HitFeel.scaleHitstop(seconds: number, feel: number, frameSeconds: number?): number
	local scaled = seconds * feel
	if scaled <= 0 then
		return 0
	end
	local frame = if frameSeconds and frameSeconds > 0 then frameSeconds else 1 / 30
	return math.min(math.max(scaled, HitFx.minFrames * frame), HitFx.maxHitstop)
end

export type Edge = { alpha: number, seconds: number, shake: number }

-- The warm edge of a blow on us that took `taken` of `maxHp` and left `hp`: nil under HitFx.hurt.minPct of max HP;
-- else its alpha (low..high by the blow's share up to fullPct, times the option), fade seconds and the jolt's strength.
-- At or under the low-HP vignette's line `lowLinePct` (Config.LowHp.onPct) only a short flash capped at lowAlpha, so the
-- edge never adds up over the vignette.
function HitFeel.hurtEdge(taken: number, maxHp: number, hp: number, feel: number, lowLinePct: number): Edge?
	local cfg = HitFx.hurt
	if maxHp <= 0 or taken <= 0 or feel <= 0 then
		return nil
	end
	local pct = taken / maxHp * 100
	if pct < cfg.minPct then
		return nil
	end
	local u = math.clamp((pct - cfg.minPct) / math.max(1e-6, cfg.fullPct - cfg.minPct), 0, 1)
	local alpha = (cfg.low + (cfg.high - cfg.low) * u) * feel
	local seconds = cfg.seconds
	if hp / maxHp * 100 <= lowLinePct then
		alpha = math.min(alpha, cfg.lowAlpha)
		seconds = cfg.lowSeconds
	end
	local base = HitFx.tiers.hurt.shake
	return {
		alpha = math.clamp(alpha, 0, 1),
		seconds = seconds,
		shake = base + (cfg.shakeFull - base) * u,
	}
end

return HitFeel
