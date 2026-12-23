"""beard_chinstrap: a narrow, close-cut band along the jaw from ear to ear, the cheeks, the lip and the front of the chin
bare. A few long flat locks lie in it, combed forward to the chin."""
import wlosy as w
from zarost.beard_stubble import curve, shell, tuft

TOP = curve({0: -31.0, 14: -30.5, 28: -26.0, 42: -19.0, 55: -9.0, 63: 4.0, 68: 17.0, 73: 29.0, 82: 32.0})
LOW = curve({0: -46.5, 20: -46.5, 40: -43.0, 60: -32.0, 74: -21.0, 82: -12.0})
COLS = (0, 7, 14, 21, 28, 35, 42, 49, 56, 62, 67, 72, 77, 82)


def build(seed=7):
    k = w.Kit(seed)
    shell(k, TOP, LOW, lambda a, t: 0.022 + 0.016 * (4 * t * (1 - t)), None, COLS, (3, 4), "hair", rim=4.0,
          along=True, v=(0.75, 0.30))
    # long thin locks lying in the band: (from azimuth, share of the band, to azimuth, share)
    for s in (1, -1):
        for a0, t0, a1, t1, wd, role in ((78, 0.10, 52, 0.36, 0.085, "hair"), (78, 0.55, 46, 0.70, 0.095, "hairdark"),
                                         (60, 0.30, 20, 0.34, 0.075, "hairlight"), (55, 0.72, 12, 0.76, 0.095, "hair"),
                                         (30, 0.38, 1, 0.50, 0.085, "hair")):
            def at(q, lift):
                a, t = a0 + (a1 - a0) * q, t0 + (t1 - t0) * q
                return s * a, float(TOP(a) + (LOW(a) - TOP(a)) * t), lift
            tuft(k, [at(0, 0.008), at(0.3, 0.030), at(0.7, 0.030), at(1, 0.012)], wd, 0.018, role, n=8, prof=3, tip=0.1,
                 belly=0.4)
    return k
