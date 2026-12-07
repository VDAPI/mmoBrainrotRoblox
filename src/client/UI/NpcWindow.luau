--!strict
-- Owner 2026-12-07 ("NPC windows jump and keep changing size when the windows change; they may be fairly large, and
-- scroll when there is no room"): the one size of every NPC window (Shared/Logic/WindowRules.NPC), for the controllers'
-- WindowManager.Register calls (`size = NpcWindow.SIZE`). Logic/WindowFrame.NPC holds the numbers, so
-- tests/uiframe.spec proves the frame fits every screen; WindowManager puts every NPC window on PC at
-- WindowFrame.npcPlace, so the frame neither moves nor resizes between the dialogue, a shop, a tab or a quest page.
-- A touch screen gives every window the whole screen. The content scrolls inside the frame.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local NpcWindow = {}

NpcWindow.SIZE = Vector2.new(WindowFrame.NPC.w, WindowFrame.NPC.h)

return NpcWindow
