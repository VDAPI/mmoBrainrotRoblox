"""Prints the entry of Data/CosmeticLights for the candles: python3 wpis.py VERSION_pomiary.json"""
import json
import sys

import dane as d

rows = []
for i, at in enumerate(d.seats(json.load(open(sys.argv[1]))["swiece"])):
    rows.append(f"\t\t\tcandle({i}, {{ {at[0]}, {at[1]}, {at[2]} }}, {d.FOLLOW[i]}),")
g = d.GUST
print(f"""-- One of the five candles: they rise and sink one after another, and once in six seconds a gust runs along the row and
-- lays the flames down in turn (the glowing meshes of the model shrink with the beat).
local function candle(i: number, at: {{ number }}, follow: number): Piece
	return {{
		model = `light_swiece_{{i + 1}}`,
		motion = {{
			kind = "hover",
			at = at,
			period = {d.SWAY_PERIOD},
			phase = -0.17 * i,
			sway = {d.SWAY},
			bob = {d.BOB},
			bobPeriod = {d.BOB_PERIOD},
			follow = follow,
			tilt = {d.TILT},
			beat = {{ every = {g['every']}, of = {g['of']}, turn = i, hold = {g['hold']}, glow = {g['glow']} }},
		}},
	}}
end

	-- The Wreath of Candles (postac.swiatlo_swiece): five candles in an arc from shoulder to shoulder over the head.
	light_swiece = {{
		pieces = {{
{chr(10).join(rows)}
		}},
		layers = CosmeticStyles.style({{
			layers = {{
				{{
					at = "core",
					texture = "spark",
					rate = 0.5,
					life = {{ 0.6, 0.9 }},
					speed = 0.3,
					dir = "down",
					spread = 10,
					size = {{ 0.12, 0 }},
					rise = -3,
					color = 2,
				}},
			}} :: {{ any }},
		}}).layers,
		layersOn = 3,
		light = {{ brightness = 1.4, range = 10, color = 1, on = 3 }},
	}},""")
