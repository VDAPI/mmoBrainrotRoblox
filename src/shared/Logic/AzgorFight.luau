--!strict
-- Azgor's own fight rules (audit lochy 2026-12-15, Entities/BossScripts/azgor). Pure (Lune):
--   * the lava field of phase 3 follows Azgor's health, not a clock: the safe circle shrinks from its start radius at
--     `hpFrom` (35 %) to its end radius at `hpTo` (5 %), so every party meets the tight finale; the first burn waits
--     the warning,
--   * the Chains (Kajdany): three golden runes light up; every rune touched within `window` seconds of the first one
--     binds Azgor (the script stuns him and he takes more damage). A rune stays lit while the window runs; when the
--     window passes before the third rune, the touched ones go dark again and the party may try again until the runes
--     fade.

local AzgorFight = {}

-- The safe circle's radius at the boss's HP share `hp` (0..1): `rStart` at `hpFrom` and above, `rEnd` at `hpTo` and
-- below, straight in between.
function AzgorFight.safeRadius(hp: number, hpFrom: number, hpTo: number, rStart: number, rEnd: number): number
	local t = math.clamp((hpFrom - hp) / math.max(1e-6, hpFrom - hpTo), 0, 1)
	return rStart + (rEnd - rStart) * t
end

-- Whether a point `d` studs from the arena centre burns: past the safe circle and inside the lava's outer edge.
function AzgorFight.burns(d: number, safe: number, outer: number): boolean
	return d > safe and d <= outer
end

export type Spot = { x: number, z: number }

-- The circle of the runes in phase 3: 5 studs inside the safe circle of `safe` studs, at most `most` studs out.
function AzgorFight.runeRing(safe: number, most: number): number
	return math.clamp(safe - 5, 6, most)
end

-- The three rune spots (x, z offsets from the centre) on a circle of `radius`, the first at `angle` radians.
function AzgorFight.runeSpots(radius: number, angle: number): { Spot }
	local spots = {}
	for i = 0, 2 do
		local a = angle + i * math.pi * 2 / 3
		table.insert(spots, { x = math.cos(a) * radius, z = math.sin(a) * radius })
	end
	return spots
end

export type Chains = {
	lit: { boolean }, -- touched runes of the current try
	firstAt: number?, -- when the first rune of this try was touched
	fadesAt: number, -- the runes go out
}

function AzgorFight.newChains(now: number, life: number): Chains
	return { lit = { false, false, false }, firstAt = nil, fadesAt = now + life }
end

-- A fighter stands on rune `index` at `now`. "bound" when it was the last rune of the try within the window.
function AzgorFight.touch(chains: Chains, index: number, now: number, window: number): "bound" | "lit" | nil
	if now >= chains.fadesAt or chains.lit[index] then
		return nil
	end
	if chains.firstAt and now - chains.firstAt > window then
		chains.lit = { false, false, false }
		chains.firstAt = nil
	end
	chains.lit[index] = true
	chains.firstAt = chains.firstAt or now
	for _, on in chains.lit do
		if not on then
			return "lit"
		end
	end
	return "bound"
end

-- The window of the current try ran out: the touched runes go dark (true when something changed).
function AzgorFight.lapse(chains: Chains, now: number, window: number): boolean
	if chains.firstAt and now - chains.firstAt > window then
		chains.lit = { false, false, false }
		chains.firstAt = nil
		return true
	end
	return false
end

return AzgorFight
