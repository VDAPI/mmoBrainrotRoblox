--!strict
-- The other direction of every trail (round R14, not taken), for the sheet of variants: klatki.luau ... VARIANT.
type Any = { [string]: any }

local function with(walk: Any, change: Any): Any
	local out = table.clone(walk)
	for k, v in change do
		out[k] = v
	end
	return out
end

return {
	-- the character's own prints alone
	samotny = function(walk: Any): Any
		local out = with(walk, {})
		out.pack = {}
		return out
	end,
	-- two thin soft bands instead of the curtains
	wstegi = function(walk: Any): Any
		local list = {}
		for i, curtain in walk.curtains do
			list[i] = with(curtain, { ribbon = true, height = 0.45, low = 0.6 })
		end
		return with(walk, { curtains = list })
	end,
	-- the night's: two bands low over the ground, no constellation
	nisko = function(walk: Any): Any
		local list = {}
		for i, side in { -0.5, 0.5 } do
			list[i] = {
				side = side,
				low = 0.15,
				height = 0.45,
				behind = 0.6,
				sway = 0.7,
				wave = 5,
				phase = i / 2,
				texture = "trailSoft",
				tile = 4,
				colors = if i == 1 then { "#FFB8E8", "#D08FE0", "#7A62E0" } else { "#C9A8FF", "#8F7AE0", "#5A48C0" },
				alpha = 0.1,
				light = 0.8,
				life = 0.9,
				clear = 0,
			}
		end
		local out = with(walk, { curtains = list })
		out.links = nil
		return out
	end,
	-- the sparks alone, the ground stays whole
	same = function(walk: Any): Any
		local out = with(walk, {})
		out.marks = {}
		return out
	end,
	-- nothing stands: the snow, the thaw or the mist on the ground alone
	plaski = function(walk: Any): Any
		return with(walk, { stands = {} })
	end,
	-- the Blizzard's first sketches: one side wind, the same for every step ...
	boczny = function(walk: Any): Any
		local list = {}
		for i, stand in walk.stands do
			list[i] =
				with(stand, { across = stand.first % 2 == 1, sweep = if stand.every == 9 then stand.sweep else 25 })
		end
		return with(walk, { stands = list })
	end,
	-- ... and drifting powder alone, wide, nothing over it
	przyziemny = function(walk: Any): Any
		return with(walk, { stands = {}, bands = { with(walk.bands[1], { width = 4.6 }) } })
	end,
} :: { [string]: (walk: Any) -> Any }
