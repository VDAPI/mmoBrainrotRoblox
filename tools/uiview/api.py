"""Class API (properties, methods, events per class) for Fake.luau, read from luau-lsp's globalTypes.d.luau."""
import json, re, sys
src = open(sys.argv[1], encoding="utf8").read()
classes = {}
for m in re.finditer(r"^declare extern type (\w+)(?: extends (\w+))? with(.*?)^end$|^declare extern type (\w+)(?: extends (\w+))? with end$", src, re.M | re.S):
    name, sup, body = (m[1], m[2], m[3]) if m[1] else (m[4], m[5], "")
    if name.startswith("Enum"):
        continue
    props, methods, events = {}, [], []
    for line in body.split("\n"):
        line = line.strip()
        f = re.match(r"function (\w+)\(", line)
        p = re.match(r"(?:read |write )?(\w+): (.+)$", line)
        if f:
            methods.append(f[1])
        elif p:
            if "RBXScriptSignal" in p[2]:
                events.append(p[1])
            elif p[2].startswith("(("):
                methods.append(p[1])
            else:
                props[p[1]] = p[2]
    classes[name] = {"super": sup, "props": props, "methods": methods, "events": events}
json.dump(classes, open(sys.argv[2], "w"))
print(len(classes), classes["TextLabel"], classes["GuiObject"]["events"])
