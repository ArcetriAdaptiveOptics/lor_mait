# -*- coding: utf-8 -*-
"""Light budget of the DSM_LAS bench for the alignment sensors and the IR check.

usage: python scripts/throughput.py

All inputs are listed in ASSUMPTIONS; numbers are order-of-magnitude
(Gaussian fiber modes, uniform LED radiance, no ghost reflections).
"""

import math

H, C = 6.626e-34, 2.998e8

ASSUMPTIONS = {
    # Zemax DIAM is a SEMI-diameter: the stop is 18.44 mm across, NA = 9.22 / 133.98
    "NA accepted by the 18.4 mm stop": 9.22 / 133.98,   # fiber -> OAP1 segment centre
    "mirror reflectance": 0.95,
    "50/50 plate, per channel": 0.50,
    "HeNe -> SM600 launch efficiency": 0.40,
    "pellicle BP108 R / T": (0.08, 0.92),
    "hole obscuration (1 - 0.094^2)": 1 - 0.094 ** 2,
    "AR-coated lens": 0.99,
    "field lens (BK7, 2 surfaces)": 0.98,
}


def gaussian_fraction(na, wavelength_um, mfd_um):
    """Fraction of a single-mode fiber output inside a cone of half-angle na."""
    theta = wavelength_um / (math.pi * mfd_um / 2)          # 1/e^2 half angle
    return 1 - math.exp(-2 * (na / theta) ** 2)


def led_into_sm(p_mm_w, core_um, na_mm, wavelength_um):
    """Power an LED-filled multimode fiber can hand to a single-mode fiber
    (etendue ratio, 2 polarizations of the single spatial mode)."""
    g_mm = math.pi * (core_um * 1e-6 / 2) ** 2 * math.pi * na_mm ** 2
    g_sm = 2 * (wavelength_um * 1e-6) ** 2
    return p_mm_w * g_sm / g_mm


def peak_pixel_fraction(pixel_um, wavelength_um, fnum):
    """Fraction of a focused Airy PSF falling on the central pixel."""
    return math.pi / 4 * (pixel_um / (wavelength_um * fnum)) ** 2


def photons(p_w, wavelength_um):
    return p_w / (H * C / (wavelength_um * 1e-6))


def main():
    a = ASSUMPTIONS
    na, r = a["NA accepted by the 18.4 mm stop"], a["mirror reflectance"]
    print("Assumptions:")
    for k, v in a.items():
        print(f"  {k:36s} {v}")

    # ---- HeNe alignment configuration ------------------------------------
    f_he = gaussian_fraction(na, 0.6328, 4.3)
    p_fib = 10e-3 * a["HeNe -> SM600 launch efficiency"]
    p_oap1 = p_fib * f_he * a["50/50 plate, per channel"]
    p_trap = p_oap1 * r ** 3                                  # OAP1, DM, OAP2
    p_cam1 = p_trap * a["pellicle BP108 R / T"][0]
    p_shs = (p_trap * a["pellicle BP108 R / T"][1] * r ** 2   # sphere, holed flat
             * a["hole obscuration (1 - 0.094^2)"] * a["AR-coated lens"])
    n_lenslets = math.pi / 4 * 37.6 ** 2
    print("\nHeNe 10 mW, 632.8 nm, alignment configuration (per fiber)")
    print(f"  in the fiber                     {p_fib * 1e3:8.2f} mW")
    print(f"  inside the stop NA ({f_he:.0%})       {p_fib * f_he * 1e3:8.2f} mW")
    print(f"  at the trapped focus             {p_trap * 1e6:8.1f} uW")
    pk1 = photons(p_cam1, 0.6328) * peak_pixel_fraction(5.5, 0.6328, 7.27)
    print(f"  camera 1 (Manta G-419, 8% pellicle) {p_cam1 * 1e6:5.1f} uW, "
          f"peak pixel {pk1:.1e} ph/s -> needs OD ~5 to expose in ms")
    print(f"  SHS (5 mirrors, pellicle T)      {p_shs * 1e6:8.1f} uW, "
          f"{p_shs / n_lenslets * 1e9:.0f} nW per lenslet (~{n_lenslets:.0f} lit)")

    # ---- IR check of the LO channel with the field lens -------------------
    print("\nIR check at the final focus (Goldeye G-130, 5 um pixels, F/17.74), "
          "SMF-28 as LO fiber, 50/50 plate, field lens in")
    sys_t = (gaussian_fraction(na, 1.5, 10.4) * a["50/50 plate, per channel"] * r ** 5
             * a["hole obscuration (1 - 0.094^2)"] * a["field lens (BK7, 2 surfaces)"])
    sources = {
        "S1FC1550 laser, 1.5 mW SM (benchtop)": (1.5e-3, 1.55),
        "M1450F1 LED, 1.34 mW in 400 um/0.39 NA -> SMF-28":
            (led_into_sm(1.34e-3, 400, 0.39, 1.45), 1.45),
        "M1450F1 LED, 0.44 mW in 200 um/0.22 NA -> SMF-28":
            (led_into_sm(0.44e-3, 200, 0.22, 1.45), 1.45),
        "halogen lamp + 1500/20 nm filter, ideal condenser -> SM":
            (lamp_into_sm(3000, 1.5, 0.02, 0.4), 1.5),
    }
    print(f"  system transmission fiber -> camera: {sys_t:.3f}")
    for name, (p, wl) in sources.items():
        p_cam = p * sys_t
        pk = photons(p_cam, wl) * 0.7 * peak_pixel_fraction(5.0, wl, 17.74)
        print(f"  {name:52s} in SM {p * 1e9:9.1f} nW -> camera {p_cam * 1e9:9.2f} nW, "
              f"peak pixel {pk:.1e} e-/s")


def lamp_into_sm(t_k, wl_um, bw_um, emissivity):
    """Best case: filament imaged onto the SM core (blackbody radiance x etendue)."""
    lam = wl_um * 1e-6
    b = 2 * H * C ** 2 / lam ** 5 / (math.exp(H * C / (lam * 1.381e-23 * t_k)) - 1)
    return emissivity * b * bw_um * 1e-6 * 2 * lam ** 2


if __name__ == "__main__":
    main()
