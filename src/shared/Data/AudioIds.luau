--!strict
-- Ids of the owner's own sound uploads (owner 2026-12-08, "dźwięki broni i muzyka"): upload name (the file name in
-- Downloads\do_wgrania without its extension, e.g. "vs_w_crossbow_release_1") -> "rbxassetid://<digits>".
-- Written by tools/audio/wgraj_dzwieki.py after it uploads the folder through Open Cloud (one line per file, sorted);
-- a name can also be typed in by hand. A name that is missing here is simply not used: Data/Sfx and Data/Music keep
-- their Creator Store sounds (or silence) for it, so the game works with any part of the pack uploaded.
-- What each name is for: Data/Sfx (UPLOADS, WEAPON_UPLOADS), Data/Music (tracks); the files and their licences:
-- docs/DZWIEKI.md.

local AudioIds: { [string]: string } = {
	-- (generated: tools/audio/wgraj_dzwieki.py)
}

return AudioIds
