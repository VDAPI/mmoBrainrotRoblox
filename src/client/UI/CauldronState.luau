--!strict
-- alchemia: kociol (2026-12-15): the client side of a brew at the Cauldron of Experiments, shared by the window
-- (UI/Screens/CauldronWindow) and Controllers/CauldronController: the ingredients picked, the brew bubbling now (its
-- result is kept back until the cauldron is done, Data/Experiments.BREW_SECONDS) and the last revealed result.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

export type Result = {
	id: string?, -- the recipe found (nil: the Murky Brew)
	found: boolean,
	page: boolean, -- a new page of the book
	first: boolean, -- the first on this server
}

export type Brewing = { endsAt: number, seconds: number } -- os.clock()

local CauldronState = {}

CauldronState.Picked = scope:Value({} :: { string })
CauldronState.Brewing = scope:Value(nil :: Brewing?)
CauldronState.Result = scope:Value(nil :: Result?)
CauldronState.Tab = scope:Value("brew")
-- a page the book should show first (the one just found)
CauldronState.Focus = scope:Value(nil :: string?)

return CauldronState
