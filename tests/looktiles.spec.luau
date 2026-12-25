--!strict
-- Data/LookTiles (generated: whatever is in it must be drawable) and Logic/LookTileArt (layers, crop, tint).

local BodyLooks = require("../src/shared/Data/BodyLooks")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local LookShots = require("../src/shared/Logic/LookShots")
local LookTileArt = require("../src/shared/Logic/LookTileArt")
local LookTiles = require("../src/shared/Data/LookTiles")
local T = require("./Test")

local function known(): { [string]: boolean }
	local out: { [string]: boolean } = {}
	for _, list in
		{
			ClassLooks.FACES,
			ClassLooks.HAIRS,
			ClassLooks.BROWS,
			ClassLooks.BEARDS,
			ClassLooks.DETAILS,
			ClassLooks.PAINTS,
			BodyLooks.presets,
		} :: { any }
	do
		for _, entry in list do
			out[entry.id] = true
		end
	end
	return out
end

local function check(layer: LookTiles.Layer, where: string, bad: { string })
	if table.find(LookTiles.SHEETS, layer.sheet) == nil then
		table.insert(bad, `{where}: {layer.sheet} is not in SHEETS`)
	end
	if layer.x < 0 or layer.y < 0 or layer.w <= 0 or layer.h <= 0 then
		table.insert(bad, `{where}: a bad rectangle`)
	end
	if layer.x + layer.w > 1024 or layer.y + layer.h > 1024 then
		table.insert(bad, `{where}: off its sheet`)
	end
	if layer.tint ~= nil and table.find({ "skin", "hair", "paint" }, layer.tint) == nil then
		table.insert(bad, `{where}: tint {layer.tint}`)
	end
end

T.describe("LookTiles", function()
	T.it("every tile is a known choice in a known frame, its layers on the sheets and of one size", function()
		local ids = known()
		local bad: { string } = {}
		for id, tile in LookTiles.tiles do
			if not ids[id] then
				table.insert(bad, `{id}: no such choice`)
			end
			if not LookTiles.frames[tile.frame] then
				table.insert(bad, `{id}: no frame {tile.frame}`)
			end
			local layers = LookTileArt.layers(id) or {}
			for i, layer in layers do
				check(layer, `{id} layer {i}`, bad)
				if layer.w ~= layers[1].w or layer.h ~= layers[1].h then
					table.insert(bad, `{id} layer {i}: {layer.w}x{layer.h}, the first is {layers[1].w}x{layers[1].h}`)
				end
			end
			if #layers == 0 then
				table.insert(bad, `{id}: no picture at all`)
			end
		end
		for tab, layer in LookTiles.tabs do
			check(layer, `tab {tab}`, bad)
			if table.find(LookShots.TABS, tab) == nil then
				table.insert(bad, `no tab {tab}`)
			end
		end
		T.expect(bad).toEqual({})
	end)

	local DATA = {
		frames = {
			beard = {
				under = { { sheet = "a", x = 0, y = 0, w = 146, h = 170, tint = "skin" } },
				over = { { sheet = "a", x = 146, y = 0, w = 146, h = 170, tint = "hair" } },
				focus = 1,
			},
		},
		tiles = {
			beard_none = { frame = "beard", layers = {} },
			beard_long = {
				frame = "beard",
				layers = { { sheet = "b", x = 0, y = 0, w = 146, h = 170, tint = "hair" } },
			},
			lost = { frame = "none", layers = {} },
		},
	}

	T.it("lays the base under a choice and the short hair over it", function()
		local layers, focus = LookTileArt.layers("beard_long", nil, DATA)
		local sheets = {}
		for i, layer in layers or {} do
			sheets[i] = `{layer.sheet}{layer.x}`
		end
		T.expect(sheets).toEqual({ "a0", "b0", "a146" })
		T.expect(focus).toBe(1)
		T.expect(#(LookTileArt.layers("beard_none", nil, DATA) or {})).toBe(2)
		T.expect((LookTileArt.layers("lost", nil, DATA))).toBeNil()
		T.expect((LookTileArt.layers("hair_mane", nil, DATA))).toBeNil()
	end)

	T.it("cuts a tile of another shape out of the picture without stretching it", function()
		local layer = { sheet = "a", x = 146, y = 170, w = 146, h = 170 }
		for _, tile in { { 125, 146 }, { 106, 87 }, { 76, 204 }, { 146, 170 } } do
			for _, focus in { 0, 0.4, 1 } do
				local x, y, w, h = LookTileArt.crop(layer, tile[1], tile[2], focus)
				T.expect(w / h).toBeNear(tile[1] / tile[2], 1e-9)
				T.expect(x >= 146 and y >= 170 and x + w <= 292 + 1e-9 and y + h <= 340 + 1e-9).toBe(true)
			end
		end
		local _, top = LookTileArt.crop(layer, 146, 85, 0)
		local _, low = LookTileArt.crop(layer, 146, 85, 1)
		T.expect(top).toBeNear(170, 1e-9)
		T.expect(low).toBeNear(255, 1e-9)
	end)

	T.it("tints: the skin as it is on the model, the hair a little duller, never over white", function()
		T.expect(LookTileArt.tint(nil, { 0.2, 0.3, 0.4 })).toEqual({ 1, 1, 1 })
		local skin = LookTileArt.tint("skin", { 0.5, 0.95, 0 })
		T.expect(skin[1]).toBeNear(0.5 / (220 / 255), 1e-9)
		T.expect(skin[2]).toBe(1)
		T.expect(skin[3]).toBe(0)
		local hair = LookTileArt.tint("hair", { 0, 0, 0 })
		T.expect(hair[1]).toBeNear(0.28 * 0.57, 1e-9)
		T.expect(hair[3]).toBeNear(0.28 * 0.6, 1e-9)
		T.expect(LookTileArt.tint("hair", { 1, 1, 1 })[1]).toBeNear(0.72 * 255 / 220 + 0.28 * 0.57, 1e-9)
	end)
end)
