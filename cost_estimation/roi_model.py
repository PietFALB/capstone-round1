"""ROI model for roi_risk_assessment.md. All inputs from cost_estimation/cost_analysis.md."""
ONE_OFF = 23_100
RUN = {"API": 1.10, "LangSmith": 72, "n8n": 800, "Hosting": 100, "Maintenance": 1_300}
RUN_CE = {**RUN, "n8n": 0, "Maintenance": 1_300 + 325}  # CE: no licence, +0.5 day self-maintenance
RUN_START, VALUE_START = 3, 5           # tooling from pilot (month 3), full value after rollout (month 5)
SCEN = {"Conservative": 6_300, "Base": 10_500, "Optimistic": 14_800}

def run(value, run_cost, months):
    cum_c = cum_v = 0; be = None; rows = []
    for m in range(1, months + 1):
        c = (ONE_OFF if m == 1 else 0) + (run_cost if m >= RUN_START else 0)
        v = value if m >= VALUE_START else 0
        cum_c += c; cum_v += v
        if be is None and cum_v >= cum_c: be = m
        rows.append((m, cum_c, cum_v))
    return cum_c, cum_v, be, rows

if __name__ == "__main__":
    rc, rce = sum(RUN.values()), sum(RUN_CE.values())
    print(f"run {rc:.0f} run_ce {rce:.0f}")
    for label, r in [("Enterprise n8n", rc), ("n8n CE", rce)]:
        for s, v in SCEN.items():
            out = []
            for M in (12, 36):
                c, val, be, _ = run(v, r, 36)
                c, val, be12, rows = run(v, r, M)
                out.append(f"{M}m cost {c:,.0f} value {val:,.0f} net {val-c:,.0f} ROI {(val-c)/c*100:.0f}%")
            print(label, s, "| BE month", run(v, r, 36)[2], "|", " | ".join(out))
    _, _, _, rows = run(SCEN["Base"], rc, 36)
    for m, c, v in rows:
        if m in (1,2,3,4,5,6,7,8,9,12,24,36): print(m, round(c), round(v), round(v-c))
