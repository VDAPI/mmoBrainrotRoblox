"""Wstawia Lodową Warownię do świata: cztery wpisy w Data/WorldModels i w tests/fixtures/preparedModels.luau.

    python3 art/zespol/swiat/lodowa-warownia/wstaw.py [--x -1502] [--z -4300] [--y 40] [--rot 270] [--root .]

x, z: punkt początku modelu w studach świata (lądu `rimewilds`), y: poziom dziedzińców nad poziomem lądu, rot 270: brama
na wschód. Ponowne uruchomienie podmienia poprzedni blok. Uruchamiać na gałęzi, na której jest już ląd `rimewilds`."""
import argparse
import os
import re

A = argparse.ArgumentParser()
A.add_argument('--x', type=float, default=-1502)
A.add_argument('--z', type=float, default=-4300)
A.add_argument('--y', type=float, default=40)
A.add_argument('--rot', type=float, default=270)
A.add_argument('--root', default='.')
a = A.parse_args()
num = lambda v: ('%g' % v)

BLOCK = '''-- prepared: lodowa-warownia
-- 2026-12-25: the frozen knights' hold (frostpeak_icehold, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) east to the road (art/zespol/swiat/lodowa-warownia)
for _, part in { "gate", "yard", "hall", "keep" } do
	local model = `world_ice_hold_{part}_01`
	table.insert(PLACEMENTS, {
		id = `ice_hold_{part}`,
		model = model,
		map = "frostpeak",
		land = "rimewilds",
		role = "landmark",
		world = { x = %s, z = %s },
		rot = %s,
		ground = { y = %s },
		pads = {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "iceHold" },
	})
end
GEO.world_ice_hold_gate_01 = require("@self/Models/world_ice_hold_gate_01") :: any
GEO.world_ice_hold_yard_01 = require("@self/Models/world_ice_hold_yard_01") :: any
GEO.world_ice_hold_hall_01 = require("@self/Models/world_ice_hold_hall_01") :: any
GEO.world_ice_hold_keep_01 = require("@self/Models/world_ice_hold_keep_01") :: any
-- (end lodowa-warownia)

''' % (num(a.x), num(a.z), num(a.rot), num(a.y))

FIX = '''-- prepared: lodowa-warownia
PREPARED.ice_hold_gate = {} -- four files of one art at one origin (tests/world_ice_hold.spec)
PREPARED.ice_hold_yard = {}
PREPARED.ice_hold_hall = {}
PREPARED.ice_hold_keep = {}
-- (end lodowa-warownia)

'''


def put(path, block, before):
    p = os.path.join(a.root, path)
    s = open(p).read()
    s = re.sub(r'-- prepared: lodowa-warownia\n.*?-- \(end lodowa-warownia\)\n\n', '', s, flags=re.S)
    assert s.count(before) == 1, path
    open(p, 'w').write(s.replace(before, block + before))
    print('OK', path)


put('src/shared/Data/WorldModels/init.luau', BLOCK, "-- 2026-12-24: the seats' props (swiat.ozdoby-siedzib)")
put('tests/fixtures/preparedModels.luau', FIX, 'return PREPARED\n')
