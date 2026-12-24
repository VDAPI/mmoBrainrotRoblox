"""beard_twinbraids ("Broda w dwa warkocze"): the dwarf's beard: a broad beard ending in two heavy braids bound in silver
and gold, a great moustache falling over them."""
import wlosy as w
from wlosy import V

from .beard_braided import band, plait
from .beard_forked import bulk, cheeks, layer, moustache, shell
from ._skorupa import mouth


def build(seed=6):
    k = w.Kit(seed)
    mouth(k)
    shell(k, bulk, n=15)
    for s in (1, -1):
        lay = layer(k, s)
        cheeks(k, lay, s, ([(0.330, 0.395, -0.51), (0.275, 0.510, -0.63), (0.240, 0.600, -0.76)],
                           [(0.265, 0.520, -0.53), (0.235, 0.590, -0.64), (0.225, 0.640, -0.76)],
                           [(0.180, 0.580, -0.51), (0.185, 0.625, -0.63), (0.205, 0.650, -0.76)]), lit=-1, full=False,
               back=[(0.300, 0.350, -0.53), (0.245, 0.470, -0.65), (0.225, 0.590, -0.77)])
        at = plait(k, [V(s * 0.215, 0.550, -0.66), V(s * 0.220, 0.625, -0.77), V(s * 0.245, 0.710, -0.89),
                       V(s * 0.255, 0.760, -1.02), V(s * 0.245, 0.780, -1.15)], 0.27, 1.35 * s, (0.13, 1.0), 0.15, n=13,
                   tn=4, prof=3, hold=0.45)
        c, a, r = at(0.13)
        band(k, c, a, 0.122, 0.105, "gold", 8)
        c, a, r = at(0.97)
        band(k, c, a, 0.084, 0.095, "silver", 8, rims=False)
    # the short middle of the beard, between the braids
    layer(k, 1)([(0, -0.370, -0.02), (0, -0.45, 0.055)], [(0.0, 0.590, -0.57), (0.0, 0.620, -0.69), (0.0, 0.640, -0.79)],
                0.24, 0.055, n=7, tip=0.06, under=True)
    moustache(k, [(0.3, -0.212, 0.004), (6, -0.205, 0.026), (14, -0.232, 0.038), (20, -0.30, 0.052), (22, -0.38, 0.075)],
              [(0.205, 0.595, -0.47), (0.210, 0.665, -0.59), (0.200, 0.730, -0.71), (0.225, 0.780, -0.82)],
              width=0.150, thick=0.050, n=11)
    return k
