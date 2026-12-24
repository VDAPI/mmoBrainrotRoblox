--!strict
-- Owner 2026-12-07: the Blender skill-effect meshes fit the caller's size in studs from the mesh's own size and play
-- on one life curve (Logic/VfxMesh, Data/VfxMeshes).

local Test = require("./Test")
local VfxMesh = require("../src/shared/Logic/VfxMesh")
local VfxMeshes = require("../src/shared/Data/VfxMeshes")

local describe, it, expect = Test.describe, Test.it, Test.expect

local NAMES = {
	"fx_slash",
	"fx_ring",
	"fx_spikes",
	"fx_spiral",
	"fx_flames",
	"fx_shield",
	"fx_pillar",
	"fx_rune",
	"fx_ice",
	"fx_fireorb",
	"fx_burst",
	"fx_star",
	"fx_leaf",
	"fx_feather",
	"fx_crack",
	"fx_meteor",
	"lu_crystal",
}

describe("VfxMesh", function()
	it("describes every mesh with a known axis, anchor, material and timing", function()
		local count = 0
		for _ in VfxMeshes.meshes do
			count += 1
		end
		expect(count).toBe(#NAMES)
		for _, name in NAMES do
			local spec = VfxMeshes.meshes[name]
			expect(spec ~= nil).toBe(true)
			expect(spec.axis == "x" or spec.axis == "z").toBe(true)
			expect(spec.anchor == "centre" or spec.anchor == "base" or spec.anchor == "front").toBe(true)
			expect(spec.span > 0).toBe(true)
			expect(VfxMeshes.timing[spec.timing] ~= nil).toBe(true)
			expect(spec.transparency).toBeBetween(0, 1)
		end
	end)

	it("scales from the mesh's own size, whatever scale it was exported at", function()
		local spec = VfxMeshes.meshes.fx_slash
		-- the arc as described (1.9 x 0.12 x 0.83 at radius 1) and the same mesh exported 10x larger
		for _, k in { 1, 10 } do
			local size, offset = VfxMesh.fit(spec, { x = 1.9 * k, y = 0.12 * k, z = 0.83 * k }, 6)
			expect(size.x).toBeNear(11.4, 1e-6)
			expect(size.y).toBeNear(0.72, 1e-6)
			expect(size.z).toBeNear(4.98, 1e-6)
			-- the -Z face lies the radius ahead of the blow origin
			expect(offset.z - size.z / 2).toBeNear(-6, 1e-6)
			expect(offset.x).toBe(0)
		end
	end)

	it("stands base meshes on their anchor and honours a given height", function()
		local size, offset = VfxMesh.fit(VfxMeshes.meshes.fx_pillar, { x = 2, y = 4, z = 2 }, 3, 20)
		expect(size.x).toBeNear(6, 1e-6)
		expect(size.y).toBe(20)
		expect(offset.y).toBe(10)
		local s2, o2 = VfxMesh.fit(VfxMeshes.meshes.fx_ring, { x = 2.16, y = 0.2, z = 2.16 }, 5)
		expect(s2.x).toBeNear(10.8, 1e-6)
		expect(o2.y).toBe(0)
	end)

	it("measures length meshes along Z", function()
		local size = VfxMesh.fit(VfxMeshes.meshes.fx_ice, { x = 0.4, y = 0.4, z = 1.1 }, 2.2)
		expect(size.z).toBeNear(2.2, 1e-6)
		expect(size.x).toBeNear(0.8, 1e-6)
	end)

	it("keeps a degenerate mesh at its own size", function()
		local size = VfxMesh.fit(VfxMeshes.meshes.fx_star, { x = 0, y = 1, z = 1 }, 4)
		expect(size.y).toBe(1)
	end)

	it("plays the life curve: grows, holds, fades and ends", function()
		local wave = VfxMesh.timing("wave")
		local s0, f0, sink0, done0 = VfxMesh.sample(wave, 1, 0)
		expect(s0).toBeNear(0.15, 1e-6)
		expect(f0).toBe(0)
		expect(sink0).toBe(0)
		expect(done0).toBe(false)
		local s1, f1, _, done1 = VfxMesh.sample(wave, 1, 1)
		expect(s1).toBeNear(1, 1e-6)
		expect(f1).toBeNear(1, 1e-6)
		expect(done1).toBe(true)
		-- scale never shrinks while a wave grows
		local last = 0
		for i = 0, 20 do
			local s = VfxMesh.sample(wave, 1, i / 20)
			expect(s >= last - 1e-9).toBe(true)
			last = s
		end
		local pop = VfxMesh.timing("pop")
		local sEnd = VfxMesh.sample(pop, 0.5, 0.5)
		expect(sEnd).toBeNear(1.15, 1e-6)
	end)

	it("rises from under the ground and sinks back", function()
		local rise = VfxMesh.timing("rise")
		local _, _, sinkStart = VfxMesh.sample(rise, 1, 0)
		local _, _, sinkUp = VfxMesh.sample(rise, 1, 0.5)
		local _, _, sinkEnd = VfxMesh.sample(rise, 1, 1)
		expect(sinkStart).toBe(1)
		expect(sinkUp).toBe(0)
		expect(sinkEnd).toBeNear(0.7, 1e-6)
	end)

	it("falls back to hold for an unknown timing and fades from the mesh's own transparency", function()
		expect(VfxMesh.timing("nope")).toBe(VfxMeshes.timing.hold)
		expect(VfxMesh.timing(nil)).toBe(VfxMeshes.timing.hold)
		expect(VfxMesh.alpha(0.2, 0)).toBeNear(0.2, 1e-9)
		expect(VfxMesh.alpha(0.2, 1)).toBeNear(1, 1e-9)
		expect(VfxMesh.alpha(0.2, 0.5)).toBeNear(0.6, 1e-9)
	end)

	it("covers a sweep with arcs side by side", function()
		local one = VfxMesh.arcs(60, -60, 144)
		expect(#one).toBe(1)
		expect(one[1].angle).toBeNear(0, 1e-9)
		expect(one[1].at).toBe(0)
		local full = VfxMesh.arcs(180, -180, 144)
		expect(#full).toBe(3)
		expect(full[1].angle).toBeNear(120, 1e-9)
		expect(full[3].angle).toBeNear(-120, 1e-9)
		expect(full[2].at).toBeNear(1 / 3, 1e-9)
		-- a little over one arc still takes one
		expect(#VfxMesh.arcs(0, 160, 144)).toBe(1)
	end)
end)
