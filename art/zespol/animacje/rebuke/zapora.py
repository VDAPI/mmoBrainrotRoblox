"""Arms of the rebuke specs: judgement/wyrok.py (hand / elbow / aim targets, the cleanest path between the keys), plus bar():
the left palm braced on the shaft of the mace that the right hand holds; stand(): a foot whose ankle stays exactly where it is
said, as flat as the leg allows (noga.leg may choose the raised heel instead).

    python3 art/zespol/animacje/rebuke/zapora.py SPEC.py [r|l]    solves the arms and writes ARMS into the spec; then kin.py build"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../judgement"))
import wyrok  # noqa: E402

keys = wyrok.keys


def bar(right, along=0.95):
    """The point `along` studs up the shaft from the right hand's target: a left target {hand}."""
    d = wyrok.burza.direction(*right["aim"])
    return dict(hand=tuple(round(p + q * along, 3) for p, q in zip(right["hand"], d)))


def stand(root, s, x, z, out):
    """The foot target with the ankle at x, z, at the height where the sole touches the ground and lies the flattest."""
    noga = wyrok.burza.noga

    def cost(y):
        pose = {"root": list(root), "waist": [0, 0, 0]}
        miss = noga.leg(pose, s, dict(air=(x, y, z), out=out))
        h = [p[1] - noga.GROUND for p in noga.sole(pose, s)]
        return 20 * abs(min(h)) + max(h) + 20 * miss

    return dict(air=(x, min((-1.99 + i * 0.002 for i in range(250)), key=cost), z), out=out)


if __name__ == "__main__":
    runpy.run_path(os.path.join(HERE, "../judgement/wyrok.py"), run_name="__main__")
