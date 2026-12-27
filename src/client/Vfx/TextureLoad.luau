--!strict
-- An effect texture shows only once it has loaded (2026-12-24, owner's Play: the running trails were opaque squares for
-- 1-3 s when first put on). A ParticleEmitter, Beam or Trail whose image is still on its way is drawn by the engine as a
-- plain square or strip of its colour, so it is hidden until its image is here:
--   hold   what a client makes itself (Vfx/Textures, Vfx/TrailFx, the wardrobe's previews): clear by
--          LocalTransparencyModifier, which nothing else in Vfx writes
--   watch  what the server puts on a character (Data/VfxTextures.TAG, Util/CosmeticLook): Enabled off. The camera of
--          Roblox writes LocalTransparencyModifier on everything a character wears, so that would not hold there; whoever
--          switches such an effect on (Controllers/CosmeticFxController) asks `held` first
-- Every image is asked for once a session, in a task of its own: no caller waits, nothing runs per frame. One that does not
-- load is tried again a few times, then what shows it stays hidden and Textures.id gives the caller's old look; a few late
-- tries follow (2026-12-27: a worn aura was gone for the whole session after one bad minute).
-- (ImageLabels and BillboardGuis need none of this: they are clear until their image is here.)

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local TextureLoad = {}

type Item = Beam | Trail | ParticleEmitter | Decal
type List = { [Instance]: { worn: boolean, enabled: boolean } }

local WAITS = { 0, 3, 10, 30 } -- seconds before every try
local LATER = { 60, 120, 300, 600 } -- seconds before the tries after it was given up: a bad link gets better
local DRAWN = 2 -- seconds at most that a fetched image is given to be ready to draw
local CLEAR = 0.996 -- of an item that waits: not to be seen, yet drawn, so the engine gets its image ready

local status: { [string]: "loading" | "ready" | "failed" } = {}
-- By image: what waits for it, and for an item of `watch` whether it was enabled.
local waiting: { [string]: List } = {}
local imageOf: { [Instance]: string } = {} -- the image an item waits for now
local gui: ScreenGui? = nil

local function own(id: string?): boolean
	return id ~= nil and string.sub(id, 1, 13) == "rbxassetid://"
end

local function show(item: Item)
	imageOf[item :: any] = nil
	local any = item :: any
	if any.LocalTransparencyModifier ~= 0 then
		any.LocalTransparencyModifier = 0
	end
end

-- One try: the image fetched and drawn once, on a dot of the screen nobody sees. An ImageLabel, not the id: PreloadAsync
-- on a bare string reports Failure for good images (UI/IconState).
local function fetch(id: string): boolean
	local screen = gui
	if not screen then
		local made = Instance.new("ScreenGui")
		made.Name = "VaelthornTextureLoad"
		made.ResetOnSpawn = false
		made.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
		gui, screen = made, made
	end
	local label = Instance.new("ImageLabel")
	label.Size = UDim2.fromOffset(1, 1)
	label.BackgroundTransparency = 1
	label.ImageTransparency = 0.99
	label.Image = id
	label.Parent = screen
	local result: Enum.AssetFetchStatus? = nil
	local ok = pcall(function()
		ContentProvider:PreloadAsync({ label }, function(_content: string, got: Enum.AssetFetchStatus)
			result = got
		end)
	end)
	local loaded = label.IsLoaded or (ok and result == Enum.AssetFetchStatus.Success)
	local left = DRAWN
	while loaded and not label.IsLoaded and left > 0 do -- (a hidden screen never draws it: then the fetch is enough)
		left -= task.wait(0.1)
	end
	label:Destroy()
	return loaded
end

-- A sparse layer that carries an effect (CosmeticStyles `keep`: the sign, the mark on the ground) starts with one particle:
-- its first would come only after 1 / Rate seconds, so an aura just put on seemed to do nothing.
local function begin(item: Instance)
	if item:IsA("ParticleEmitter") and item.Enabled and item:GetAttribute("OwnRate") == true then
		item:Emit(1)
	end
end

local function release(id: string)
	local list: List = waiting[id] or {}
	waiting[id] = nil
	for item, was in list do
		if imageOf[item] ~= id then
			continue -- it shows another image by now
		elseif was.worn then
			imageOf[item] = nil
			(item :: any).Enabled = was.enabled
			begin(item)
		else
			show(item :: any)
		end
	end
end

local function load(id: string)
	for _, wait in WAITS do
		if wait > 0 then
			task.wait(wait)
		end
		if fetch(id) then
			status[id] = "ready"
			release(id)
			return
		end
	end
	status[id] = "failed"
	local list: List = waiting[id] or {}
	for item, was in list do
		if not was.worn then -- (a worn one stays `held`)
			list[item] = nil
			if imageOf[item] == id then
				imageOf[item] = nil
			end
		end
	end
	warn(`[TextureLoad] {id}: not loaded, what shows it stays hidden for now`)
	for _, wait in LATER do
		task.wait(wait)
		if status[id] ~= "failed" then
			return -- asked for anew in the meantime (clearFailed)
		elseif fetch(id) then
			status[id] = "ready"
			release(id) -- the worn ones that still wait
			return
		end
	end
end

-- Starts loading an image, once a session. Never waits.
function TextureLoad.ensure(id: string?)
	if id and own(id) and not status[id] then
		status[id] = "loading"
		task.defer(load, id)
	end
end

-- The same for keys of Data/VfxTextures.
function TextureLoad.ensureKeys(keys: { string })
	for _, key in keys do
		TextureLoad.ensure(VfxTextures.idOf(key))
	end
end

function TextureLoad.failed(id: string): boolean
	return status[id] == "failed"
end

-- Lets the images that failed be tried again (AnimLab `vfx tex on`).
function TextureLoad.clearFailed()
	for id, state in status do
		if state == "failed" then
			status[id] = nil
		end
	end
end

-- Call it after giving `item` the texture `id`: hidden until that image is here. Nil or a file of the client: it shows.
function TextureLoad.hold(item: Item, id: string?)
	if not id or not own(id) or status[id] == "ready" then
		show(item)
		return
	end
	TextureLoad.ensure(id);
	(item :: any).LocalTransparencyModifier = CLEAR
	if status[id] == "loading" then
		imageOf[item :: any] = id
		waiting[id] = waiting[id] or {}
		waiting[id][item :: any] = { worn = false, enabled = false }
	end
end

-- Whether a worn effect must stay off: its image is not here.
function TextureLoad.held(item: Instance): boolean
	return imageOf[item] ~= nil
end

local function wear(item: Instance)
	if not (item:IsA("ParticleEmitter") or item:IsA("Beam") or item:IsA("Trail")) or imageOf[item] then
		return
	end
	local worn = item :: any
	local id: string = worn.Texture
	if not own(id) or status[id] == "ready" then
		begin(item)
		return
	end
	TextureLoad.ensure(id)
	imageOf[item] = id
	waiting[id] = waiting[id] or {}
	waiting[id][item] = { worn = true, enabled = worn.Enabled }
	worn.Enabled = false
end

-- Looks after everything tagged VfxTextures.TAG, on every character.
function TextureLoad.watch()
	CollectionService:GetInstanceAddedSignal(VfxTextures.TAG):Connect(wear)
	CollectionService:GetInstanceRemovedSignal(VfxTextures.TAG):Connect(function(item: Instance)
		local id = imageOf[item]
		if id then
			local list = waiting[id]
			local was = list and list[item]
			if list and was then
				list[item] = nil
				(item :: any).Enabled = was.enabled -- streamed out: it may come back
			end
			imageOf[item] = nil
		end
	end)
	for _, item in CollectionService:GetTagged(VfxTextures.TAG) do
		wear(item)
	end
end

return TextureLoad
