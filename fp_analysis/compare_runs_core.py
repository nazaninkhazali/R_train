"""Common pipeline for comparing FP titration plates (same blank rule, same G, same model, same fit).
Blank matched to each well per channel (VLP-only wells at the same VLP amount; aptamer buffer for the aptamer-alone wells), G on the parallel channel, outlier flag 25 %,
depletion-aware one-site model, closed-form baseline/window for every K, 95 % interval from the F criterion."""
import numpy as np, sys
from scipy import stats
from make_plate_template import read_raw
UP = '/root/.claude/uploads/91b504f5-2674-5852-a1ef-8e73b2c457e3/'
LET = 'ABCDEFGH'
SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]
NM_PER_UG = 17.14
PLATES = [  # id, label, aptamer, date, file, apt nM, gain (Optimal, from file), G in file header, temp, note
    dict(id='Buf-2 16 Nov', apt='Buf-2', date='2026-11-16', file='493cb904-Method_buf-2_full_series_20261116_205301.xlsx', apt_nM=5, gain=178, g_file=1.059, temp=25.1, apt_src='Settings in the earlier 16 Nov report'),
    dict(id='Buf-2 19 Nov', apt='Buf-2', date='2026-11-19', file='966475ca-Method_fp_nazanin_new_buf-2_full_series_20261116201000970_20261119_200205.xlsx', apt_nM=5, gain=188, g_file=1.062, temp=25.1, apt_src='Template example'),
    dict(id='AP4-11 19 Nov', apt='AP4-11', date='2026-11-19', file='e0b5e81d-Method_fp_nazanin_new_AP4-11_20261116201000970_20261119_204048.xlsx', apt_nM=5, gain=179, g_file=1.061, temp=25.7, apt_src='ASSUMED: same map and method as the Buf-2 plate of the same day; please confirm'),
    dict(id='AP17-4 19 Nov', apt='AP17-4', date='2026-11-19', file='1add91b2-Method_fp_nazanin_new_AP17-4_20261116201000970_20261119_205119.xlsx', apt_nM=5, gain=189, g_file=1.033, temp=25.8, apt_src='ASSUMED: same map and method as the Buf-2 plate of the same day; please confirm'),
    dict(id='Beier 1 Dec', apt='Beier', date='2026-12-01', file='88045bdf-Method_beier_full_series_20261201_140214.xlsx', apt_nM=10, gain=176, g_file=1.033, temp=26.5, apt_src='Stated by the user (10 nM)'),
]
def role(r, c):
    if r <= 2: return 'S'
    if r in (3, 4): return 'B'
    if r == 5: return 'F' if c < 3 else 'FB' if c < 6 else 'AB' if c < 9 else 'A'
    if r == 6: return 'VB' if c < 3 else '-'
    return '-'
def conc(r, c):
    if r <= 2: return SERIES[r * 4 + c // 3]
    if r in (3, 4): return SERIES[(r - 3) * 6 + c // 2]
    return 0.0 if (r == 5 and c >= 9) else None

def load(plate):
    p, q = read_raw(UP + plate['file'])
    wells = []
    for r in range(8):
        for c in range(12):
            if (r, c) not in p: continue
            ro = role(r, c)
            if ro == '-': continue
            wells.append(dict(well=f'{LET[r]}{c+1}', r=r, c=c, role=ro, conc=conc(r, c), par=p[(r, c)], perp=q[(r, c)]))
    return wells

def process(wells, G, tol=0.25):
    pool = {k: np.median([w[k] for w in wells if w['role'] == 'B']) for k in ('par', 'perp')}
    fb = {k: np.mean([w[k] for w in wells if w['role'] == 'FB']) for k in ('par', 'perp')}
    ab = ({k: np.mean([w[k] for w in wells if w['role'] == 'AB']) for k in ('par', 'perp')}
          if any(w['role'] == 'AB' for w in wells) else pool)
    matched = {}
    for w in wells:
        if w['role'] == 'B':
            matched.setdefault(w['conc'], []).append(w)
    matched = {c: {k: np.mean([x[k] for x in v]) for k in ('par', 'perp')} for c, v in matched.items()}
    for w in wells:
        # the control that matches the well: VLP-only wells at its own VLP amount for the
        # titration, aptamer buffer for the aptamer-alone wells, NaOH for fluorescein
        if w['role'] == 'F':
            b = fb
        elif w['role'] == 'A':
            b = ab
        elif w['role'] == 'S':
            b = matched.get(w['conc'], pool)
        else:
            b = pool
        w['npar'] = w['par'] - b['par']; w['nperp'] = w['perp'] - b['perp']
        gp = G * w['npar']
        w['mP'] = 1000 * (gp - w['nperp']) / (gp + w['nperp']) if w['role'] in ('S', 'A', 'F') else np.nan
        w['net'] = gp + 2 * w['nperp']; w['gross'] = G * w['par'] + 2 * w['perp']
    for w in wells:
        if w['role'] in ('S', 'A'):
            grp = [x['gross'] for x in wells if x['role'] == w['role'] and x['conc'] == w['conc']]
            w['median'] = np.median(grp); w['flag'] = abs(w['gross'] - w['median']) > tol * w['median']
        else: w['median'] = np.nan; w['flag'] = False
        w['use'] = int(w['role'] in ('S', 'A') and not w['flag'])
    return pool, fb

def fbound(S, A, K):
    a = A + S + K; return 2 * S / (a + np.sqrt(a * a - 4 * A * S))

def scan_fit(wells, A, window=None, logK=np.arange(0, 5.0001, 0.002)):
    fw = [w for w in wells if w['use']]
    S = np.array([w['conc'] for w in fw]) * NM_PER_UG; y = np.array([w['mP'] for w in fw]); n = len(y)
    sse = []; par = []
    for lk in logK:
        f = fbound(S, A, 10 ** lk)
        if window is None:
            M = np.vstack([np.ones(n), f]).T; b = np.linalg.lstsq(M, y, rcond=None)[0]; base, win = b
        else:
            win = window; base = np.mean(y - win * f)
        sse.append(((y - base - win * f) ** 2).sum()); par.append((base, win))
    sse = np.array(sse); i = int(sse.argmin()); df = n - (3 if window is None else 2)
    thr = sse[i] * (1 + stats.f.ppf(0.95, 1, df) / df)
    ok = np.where(sse <= thr)[0]
    return dict(K=10 ** logK[i], base=par[i][0], win=par[i][1], sse=sse[i], df=df, n=n, thr=thr, lo=10 ** logK[ok.min()], hi=10 ** logK[ok.max()],
                lo_edge=ok.min() == 0, hi_edge=ok.max() == len(logK) - 1, sse_curve=sse, logK=logK)

def descr(wells):
    free = [w['mP'] for w in wells if w['role'] == 'A' and w['use']]
    levels = sorted({w['conc'] for w in wells if w['role'] == 'S'})
    mean = {c: np.mean([w['mP'] for w in wells if w['role'] == 'S' and w['conc'] == c and w['use']]) for c in levels}
    top2 = [w for w in wells if w['role'] == 'S' and w['conc'] in levels[-2:] and w['use']]
    free_m, free_sd = np.mean(free), np.std(free, ddof=1)
    t = np.array([w['mP'] for w in top2]); shift = t.mean() - free_m
    se = np.sqrt(t.var(ddof=1) / len(t) + free_sd ** 2 / len(free))
    return dict(free=free_m, free_sd=free_sd, shift=shift, se=se, top=t.mean(), levels=levels, mean=mean)

if __name__ == '__main__':
    G = float(sys.argv[1]) if len(sys.argv) > 1 else 1.062
    out = {}
    for P in PLATES:
        wl = load(P); pool, fb = process(wl, G)
        d = descr(wl)
        fl = [w['mP'] for w in wl if w['role'] == 'F']
        nflag = sum(w['flag'] for w in wl)
        r = scan_fit(wl, P['apt_nM'])
        print(f"{P['id']:14s} free {d['free']:.1f}±{d['free_sd']:.1f}  top2 {d['top']:.1f}  shift {d['shift']:+.1f}±{d['se']:.1f}  fluor mP {np.mean(fl):.1f}  flagged {nflag}  "
              f"free-fit K {r['K']:.1f} nM ({r['K']/NM_PER_UG:.2f} ug/mL)  CI {r['lo']/NM_PER_UG:.2f}-{r['hi']/NM_PER_UG:.2f} base {r['base']:.1f} win {r['win']:.1f}  edges {r['lo_edge']},{r['hi_edge']}")
