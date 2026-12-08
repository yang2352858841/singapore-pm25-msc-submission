"""Presentation-only re-render from saved Phase 2 outputs; no scoring or model access."""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[3]
R=ROOT/"reports/supervisor_feedback_20261014/phase2_minimal"
E=ROOT/"experiments/supervisor_feedback_20261014/phase2_minimal"
os.environ["MPLCONFIGDIR"]=str(R/"mplconfig")
os.environ["TEMP"]=str(E/"scratch")
os.environ["TMP"]=str(E/"scratch")
import tempfile
tempfile.tempdir=str(E/"scratch")
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
title="Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore"
data=pd.read_csv(E/"development_ensemble_predictions.csv",usecols=["horizon_hours","member_spread_sample_sd","ensemble_absolute_error"])
fig,axes=plt.subplots(1,3,figsize=(14,5.5))
fig.subplots_adjust(left=.055,right=.98,bottom=.23,top=.76,wspace=.36)
for ax,h in zip(axes,[1,3,6]):
    g=data[data.horizon_hours.eq(h)]
    hb=ax.hexbin(g.member_spread_sample_sd,g.ensemble_absolute_error,gridsize=38,mincnt=1,bins="log",cmap="viridis")
    ax.set_title(f"{h} h; n={len(g):,}",pad=10)
    ax.set_xlabel("Three-member sample SD\n(µg/m³)")
    fig.colorbar(hb,ax=ax,label="Row count (log scale)",pad=.02)
axes[0].set_ylabel("Ensemble absolute error (µg/m³)")
fig.suptitle(title+"\nMember disagreement and observed error",y=.98,fontsize=12)
fig.text(.5,.035,"All development rows; retrospective descriptive association only; spread is not a calibrated interval",ha="center",fontsize=9)
fig.savefig(R/"figures/member_spread_error_review.png",dpi=160)
plt.close(fig)
