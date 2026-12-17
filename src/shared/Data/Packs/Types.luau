--!strict
-- Types of the region pack data (Data/Packs/<map>, Logic/FrostPacks).

-- One pack of an area.
export type PackDef = {
	kinds: { string }, -- a subset of the area's kinds (the first is the pack's main kind)
	size: { number }, -- { min, max } members
	reach: number, -- studs from the home to the route's rest points (at most)
	points: number, -- rest points of the loop (1 = a pack that keeps to its home)
}

-- A region's pack data.
export type RegionPacks = {
	speed: number, -- studs per second of a walking pack (under the members' idle walk, so they keep up)
	pause: { number }, -- { min, max } seconds of rest at every rest point
	respawn: { number }, -- { min, max } seconds, the whole pack after its last member died
	spacing: number, -- studs between the members of the formation
	areas: { [string]: { PackDef } },
}

return nil
