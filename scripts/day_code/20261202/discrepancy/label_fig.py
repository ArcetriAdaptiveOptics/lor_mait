"""2 Dec 2026: add a plain-words header (date, configuration, instrument; CLAUDE.md rule 13) on top of a figure
copied into a report. usage: python label_fig.py IN.png OUT.png "header text"   (stored figure only, no data)."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
img = plt.imread(sys.argv[1]); h, w = img.shape[:2]; dpi = 110
fig = plt.figure(figsize=(w / dpi, (h + 60) / dpi), dpi=dpi)
ax = fig.add_axes([0, 0, 1, h / (h + 60)]); ax.imshow(img); ax.axis("off")
fig.text(0.5, 1 - 30 / (h + 60), sys.argv[3], ha="center", va="center", fontsize=11)
fig.savefig(sys.argv[2], dpi=dpi); print("written", sys.argv[2])
