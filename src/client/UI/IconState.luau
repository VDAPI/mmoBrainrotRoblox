--!strict
-- Item icon atlases on the client (S35, S52): which sheets (Data/ItemIconSheets) are uploaded and loaded, and the
-- admin switch between pictures and the old glyphs (/icons art | glyph, not saved). Components draw the atlas only
-- when IconState.Art is true (some sheet loaded); an icon whose sheet did not load stays a glyph. Picture
-- sheets (S52, after the code-drawn ones) count one by one: an icon uses its picture once that sheet is loaded and
-- the code-drawn icon until then (IconState.readyIn).

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcons = require(ReplicatedStorage.Shared.Logic.ItemIcons)
local Items = require(ReplicatedStorage.Shared.Data.Items)

local scope = Fusion.scoped(Fusion)

local IconState = {}

-- At least one sheet loaded (each icon still waits for its own sheets, Logic/ItemIcons.iconOf).
IconState.Ok = scope:Value(false)
-- Sheets that loaded, by number (code-drawn and picture sheets).
IconState.Loaded = scope:Value({} :: { [number]: boolean })
-- "art" (pictures when loaded) or "glyph" (admin switch).
IconState.Mode = scope:Value("art")
-- Draw pictures now.
IconState.Art = scope:Computed(function(use): boolean
	return use(IconState.Ok) and use(IconState.Mode) == "art"
end)
-- Result of the last preload per sheet ("Success", "Failure", ...; "none" before an upload).
IconState.Status = {} :: { [number]: string }

-- Readiness of the sheets for ItemIcons.resolve / named inside a Computed (re-runs when a sheet loads).
function IconState.readyIn(use: Fusion.Use): ItemIcons.Ready
	local loaded = use(IconState.Loaded)
	return function(n: number): boolean
		return loaded[n] == true
	end
end

-- S118: the one place where the client decides what an item looks like: nil (glyph) in glyph mode or before the
-- code-drawn sheets load, else the picture (its sheet loaded) or the code-drawn icon (Logic/ItemIcons.resolve).
function IconState.picture(use: Fusion.Use, def: Items.ItemDef?, element: string?): ItemIcons.Resolved?
	if not def or not use(IconState.Art) then
		return nil
	end
	return ItemIcons.resolve(def, element, IconState.readyIn(use))
end

-- S118: picture of a quest objective item ("quest/<item>") once its sheet is loaded, else nil (text only).
function IconState.questPicture(use: Fusion.Use, item: string?): ItemIcons.Resolved?
	if not item or use(IconState.Mode) ~= "art" then
		return nil
	end
	return ItemIcons.questItem(item, IconState.readyIn(use))
end

local loading = false

-- Preloads the sheets once. Without asset ids of the code-drawn sheets it stays silent (glyphs); a sheet that does
-- not load gives one warning (a code-drawn one keeps glyphs everywhere, a picture sheet only its code-drawn icons).
function IconState.load()
	if loading then
		return
	end
	loading = true
	local ids: { [number]: string } = {}
	for n = 1, ItemIcons.SHEETS do
		local id = ItemIcons.sheet(n)
		IconState.Status[n] = if id then "pending" else "none"
		if id then
			ids[n] = id
		end
	end
	if not ItemIcons.ready() then
		return
	end
	-- Preload ImageLabels, not the id strings: PreloadAsync on a bare "rbxassetid://" string reports Failure for
	-- images that load fine (checked in Studio for these sheets and public assets); an instance fetches the image.
	-- (owner 2026-12-07, "items lost their pictures": one sheet that failed once used to switch every icon of the
	-- session to glyphs. Now every sheet counts on its own (Logic/ItemIcons checks each layer's sheet) and a failed
	-- sheet is tried again a few times.)
	local loaded: { [number]: boolean } = {}
	local function attempt(wanted: { [number]: string })
		local labels: { Instance } = {}
		for _, id in wanted do
			local label = Instance.new("ImageLabel")
			label.Image = id
			table.insert(labels, label)
		end
		local ok, err = pcall(function()
			ContentProvider:PreloadAsync(labels, function(contentId: string, status: Enum.AssetFetchStatus)
				for n, id in wanted do
					if id == contentId then
						IconState.Status[n] = status.Name
						if status == Enum.AssetFetchStatus.Success then
							loaded[n] = true
						end
					end
				end
			end)
		end)
		for _, label in labels do
			label:Destroy()
		end
		if not ok then
			warn(`[ItemIcons] preload: {err}`)
		end
		IconState.Loaded:set(table.clone(loaded))
		IconState.Ok:set(next(loaded) ~= nil)
	end
	local waits = { 0, 4, 12, 30, 90 }
	for round, delay in waits do
		local wanted: { [number]: string } = {}
		for n, id in ids do
			if not loaded[n] then
				wanted[n] = id
			end
		end
		if next(wanted) == nil then
			return
		end
		if delay > 0 then
			task.wait(delay)
		end
		attempt(wanted)
		if round == #waits then
			for n in wanted do
				if not loaded[n] then
					warn(`[ItemIcons] sheet {n}: {IconState.Status[n]}`)
				end
			end
		end
	end
end

return IconState
