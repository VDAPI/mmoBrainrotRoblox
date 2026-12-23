--!strict
-- 2026-12-23, the mammoth: blows that read, the death (it used to sink into the ground). Built on the style in Data/QuadStyles (`base`), which stays as it is: `a` goes to the
-- game, `b` is the other version shown for rating.
type Style = { [string]: any }

return function(base: Style, _mirrored: (any) -> any): { a: Style, b: Style }
	local a = table.clone(base)
	a.actions = table.clone(base.actions)
	local b = table.clone(a)
	b.actions = table.clone(a.actions)
	return { a = a, b = b }
end
