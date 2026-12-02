import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 2, figsize=(8, 8))
for col, (f, ref, h, lab) in enumerate([("cam_alv_183120.npy", "psf_alv_fizeau.npy", 12, "Alvium (first focus)"), ("cam_gc_183130.npy", "psf_gc_fizeau.npy", 18, "GC (output focus)")]):
    for row, (fn, t) in enumerate([("measure_161146/" + ref if "alv" in ref else "measure_163000/" + ref, "16:1x-16:30, membrane flat, best DM focus"), (fn := f, "18:31, membrane flat, as is")]):
        im = np.load(fn); im = im - np.median(im); py, px = np.unravel_index(np.argmax(im), im.shape); c = im[max(py-h,0):py+h+1, max(px-h,0):px+h+1]
        ax[row, col].imshow(np.log10(np.clip(c / c.max(), 1e-3, 1)), cmap="magma", vmin=-3, vmax=0); ax[row, col].set_title(f"{lab}\n{t}", fontsize=8); ax[row, col].axis("off")
fig.suptitle("PSF, log10 3 decades: afternoon vs now (DM on the membrane flat in both)", fontsize=9); fig.tight_layout(); fig.savefig("fig_psf_1831_vs_1630.png", dpi=100)
