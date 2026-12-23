"""Puts the solved moves into Data/GrimrokStyle (between the marks) and formats the file."""
import re, subprocess, sys
S = "src/shared/Data/GrimrokStyle.luau"
src = open(S).read()
new = open(sys.argv[1]).read()
stance, acts = [], []
for part in re.split(r"(?m)^(?=-- )", new):
    (stance if "local GR_" in part and "GA." not in part else acts).append(part)
def put(src, tag, body):
    a, b = f"-- <{tag}>\n", f"-- </{tag}>\n"
    i, j = src.index(a) + len(a), src.index(b)
    return src[:i] + body + src[j:]
src = put(src, "grimrok poses", "\n".join(acts))
src = put(src, "grimrok stances", "\n".join(stance))
open(S, "w").write(src)
subprocess.run(["stylua", S], check=True)
