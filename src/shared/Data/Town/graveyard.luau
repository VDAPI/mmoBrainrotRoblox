--!strict
-- The graveyard by the cathedral (miasto R18, 2026-12-23, art/zespol/miasto/cmentarz v3; Logic/TownGen/Graveyard): what
-- stands inside the plan's `cemetery` plot, in studs off the plot's middle (x east, z south), drawn for the 72 x 40 plot
-- with its gate in the middle of the south edge (the cathedral's side). `ry` in degrees (0: the front to the south).
-- Printed from the art's layout (art/zespol/miasto/cmentarz/uklad.py, version v3: no two graves overlap, rows with a few
-- empty places on purpose). The wall and the gate follow the plot's edges.

export type Spot = { x: number, z: number, ry: number }
export type Grave = { kind: string, x: number, z: number, ry: number }

return table.freeze({
	-- the raven on its pedestal and the crypt in the corner farthest from the gate
	watcher = { x = 0, z = -1.5, ry = 0 },
	crypt = { x = -28, z = -12.2, ry = 0 },
	yews = {
		{ x = 31.2, z = -14.6, ry = 0 },
		{ x = 31.4, z = 14.8, ry = 0 },
		{ x = -14.5, z = -15.4, ry = 0 },
		{ x = -31.6, z = 15.2, ry = 0 },
	},
	-- kind: A headstone, B broken pillar, C standing stone, D ledger with a flame bowl, E roofed board
	graves = {
		{ kind = "B", x = -5.9, z = 14.8, ry = 2 },
		{ kind = "A", x = -10.4, z = 14.5, ry = 2 },
		{ kind = "E", x = -14.5, z = 14.3, ry = -2 },
		{ kind = "A", x = -19.3, z = 14.4, ry = 1 },
		{ kind = "B", x = 5.9, z = 14.6, ry = 1 },
		{ kind = "A", x = 10.3, z = 14.4, ry = 1 },
		{ kind = "E", x = 14.6, z = 14.9, ry = 0 },
		{ kind = "A", x = 19.4, z = 14.8, ry = 1 },
		{ kind = "C", x = 23.7, z = 14.8, ry = -2 },
		{ kind = "E", x = -5.7, z = 9.2, ry = -1 },
		{ kind = "C", x = -10.1, z = 9, ry = 0 },
		{ kind = "A", x = -14.9, z = 9.4, ry = -3 },
		{ kind = "C", x = -23.8, z = 8.9, ry = 1 },
		{ kind = "A", x = -27.9, z = 9, ry = 1 },
		{ kind = "D", x = -32.5, z = 8.9, ry = -3 },
		{ kind = "B", x = 5.9, z = 8.9, ry = 0 },
		{ kind = "D", x = 10.4, z = 9.4, ry = -1 },
		{ kind = "C", x = 14.6, z = 9.3, ry = 2 },
		{ kind = "E", x = 18.9, z = 9.3, ry = 3 },
		{ kind = "C", x = 23.5, z = 9.5, ry = 4 },
		{ kind = "D", x = 32.3, z = 9.4, ry = 2 },
		{ kind = "C", x = -5.7, z = 3.9, ry = 0 },
		{ kind = "C", x = -14.5, z = 3.6, ry = -1 },
		{ kind = "D", x = -19.2, z = 3.7, ry = 0 },
		{ kind = "B", x = -23.7, z = 3.5, ry = 3 },
		{ kind = "D", x = -28.3, z = 4, ry = 2 },
		{ kind = "D", x = 10.4, z = 3.6, ry = 4 },
		{ kind = "C", x = 14.7, z = 3.5, ry = -2 },
		{ kind = "D", x = 18.9, z = 3.6, ry = 2 },
		{ kind = "E", x = 23.8, z = 4.1, ry = -2 },
		{ kind = "A", x = 28.1, z = 4.1, ry = -1 },
		{ kind = "C", x = 32.6, z = 3.5, ry = 2 },
		{ kind = "D", x = -28.1, z = -1.3, ry = 3 },
		{ kind = "A", x = -32.3, z = -1.4, ry = 3 },
		{ kind = "D", x = 15, z = -1.4, ry = 4 },
		{ kind = "C", x = 18.9, z = -1.5, ry = 0 },
		{ kind = "D", x = 28.2, z = -1.9, ry = 1 },
		{ kind = "B", x = 32.5, z = -1.3, ry = 1 },
		{ kind = "D", x = -10.5, z = -7.1, ry = 2 },
		{ kind = "A", x = -14.6, z = -7.3, ry = -2 },
		{ kind = "D", x = 10.1, z = -6.9, ry = 1 },
		{ kind = "C", x = 14.9, z = -7.2, ry = 1 },
		{ kind = "B", x = 19, z = -7.5, ry = -2 },
		{ kind = "D", x = 23.9, z = -6.9, ry = 1 },
		{ kind = "C", x = 32.3, z = -7.5, ry = 4 },
		{ kind = "B", x = -6, z = -13.3, ry = 3 },
		{ kind = "E", x = -10, z = -13.1, ry = 0 },
		{ kind = "D", x = 6, z = -13.3, ry = -4 },
		{ kind = "E", x = 15, z = -13.3, ry = -3 },
		{ kind = "A", x = 23.6, z = -13.7, ry = 3 },
	},
}) :: {
	watcher: Spot,
	crypt: Spot,
	yews: { Spot },
	graves: { Grave },
}
