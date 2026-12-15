--!strict
-- Mage paths: drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md §0, §9). Since 2026-12-15 the Mage is in the new model: this
-- file returns the TreeDef of Data/Paths/MageTree (variant A v2 "Three oaths": Destroyer, Arcanist, Runist). The old
-- list of PathDefs (two mixable directions on the shared ROWS) is gone; players get their Mage nodes back once
-- (TreeDef.version, PathService migration).

return require("./MageTree")
