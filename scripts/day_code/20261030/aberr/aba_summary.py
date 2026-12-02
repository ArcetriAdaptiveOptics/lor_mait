"""Summary of the 30 Oct interleaved A/B/A (membrane flat vs GC flat). Usage: python aba_summary.py measure_<HHMMSS>"""
import json, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m = sys.argv[1]; r = json.load(open(f"{m}/result.json"))["results"]; labs = list(r)
fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
for a_, key, ttl in ((ax[0], "alv", "Alvium (first focus): SR"), (ax[1], "gc", "GC1350 (output focus): SR")):
    for i, l in enumerate(labs):
        c = "#6b6a63" if l.startswith("fz") else "#eb6834"
        a_.errorbar(i, r[l][key]["SR"], r[l][key]["SR_std"], fmt="o", color=c, ms=7, capsize=3)
    a_.set_xticks(range(len(labs))); a_.set_xticklabels(labs); a_.set_title(ttl, fontsize=9); a_.set_ylim(0, 0.85); a_.grid(alpha=.3)
for i, l in enumerate(labs):
    ax[2].plot(i, r[l]["shs"]["rms_pttf_nm"], "o", color="#6b6a63" if l.startswith("fz") else "#eb6834", ms=7)
ax[2].set_xticks(range(len(labs))); ax[2].set_xticklabels(labs); ax[2].set_title("SHS WFE, PTT + focus removed [nm]", fontsize=9); ax[2].grid(alpha=.3); ax[2].set_ylim(0, 170)
fig.suptitle("30 Oct 13:04-13:06: membrane flat (fz, grey) vs GC flat (gc, orange), interleaved; each camera at its best DM focus; SR own model", fontsize=9)
fig.tight_layout(); fig.savefig(f"{m}/aba_summary.png", dpi=105)
for key in ("alv", "gc"):
    fz = [r[l][key]["SR"] for l in labs if l.startswith("fz")]; gc = [r[l][key]["SR"] for l in labs if l.startswith("gc")]
    print("%s fz mean %.3f sd %.3f | gc mean %.3f sd %.3f" % (key, np.mean(fz), np.std(fz, ddof=1), np.mean(gc), np.std(gc, ddof=1)))
