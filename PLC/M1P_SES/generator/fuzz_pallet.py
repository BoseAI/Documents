# -*- coding: utf-8 -*-
"""Prove casuali sugli AOI pallet letti dal progetto L5X generato (SES simulato al millisecondo)."""
import random
import sys

from sim_l5x import Sim, AOIRunner, new_string
from fuzz_case import Line, Plant

L5X = sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V03_Visione.L5X"


def run_pivs(seed, n, stretch, smin, smax):
    rnd = random.Random(seed)
    a = AOIRunner(Sim(L5X), "VisionSystem_CamRobot")
    base = dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=1000, I_DelayFaultStuckHigh=3000,
                I_xCameraEnable=True, I_xPalletBuildInProgress=True)
    pl = Plant(["PI_HW_xCamDataValid", "PI_HW_xCamPassFailResult", "I_xCameraWorking"], stretch, smin, smax, rnd)
    pl.L["I_xCameraWorking"].level = True
    errs, st = [], {"good": 0, "bad": 0, "timeout": 0}
    for case in range(n):
        a["iq_xInspectionGood"] = a["iq_xInspectionBad"] = False          # robot: passo 0 resetta l'esito
        kind = rnd.choice(["good", "good", "bad", "timeout"])
        req_at, prev, t_end = pl.t + rnd.randint(20, 200), False, pl.t + 3000
        while pl.t < t_end:
            dt = pl.tick()
            if dt:
                req = pl.t >= req_at and not (a["iq_xInspectionGood"] or a["iq_xInspectionBad"])
                a.scan(dt=dt, I_xCameraRqTrigger=req, I_xAlarmReset=False, **pl.inputs(), **base)
                if a["PQ_HW_xCamTrigger"] and not prev and kind != "timeout":
                    d, w = rnd.randint(30, 600), rnd.randint(20, 100)
                    pl.L["PI_HW_xCamDataValid"].pulse(pl.t + d, w)
                    if kind == "good":
                        pl.L["PI_HW_xCamPassFailResult"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), 100)
                prev = a["PQ_HW_xCamTrigger"]
        g, b = a["iq_xInspectionGood"], a["iq_xInspectionBad"]
        ok = (g and not b) if kind == "good" else (b and not g)
        ok = ok and not a["iq_xPhaseStopRequest"] and (a["Q_WRNG_CamTimingFault"] == (kind == "timeout"))
        if not ok:
            errs.append("caso %d %s: buono=%s scarto=%s stop=%s" % (case, kind, g, b, a["iq_xPhaseStopRequest"]))
            break
        st[kind] += 1
        a.scan(dt=10, I_xAlarmReset=True, I_xCameraRqTrigger=False, **pl.inputs(), **base)
        pl.L = {k: Line() for k in pl.L}
        pl.L["I_xCameraWorking"].level = True
    return errs, st


def pulses_of(trace, name):
    """[(inizio, fine)] dagli istanti di scansione registrati."""
    out, on = [], None
    for t, v in trace:
        if v[name] and on is None:
            on = t
        if not v[name] and on is not None:
            out.append((on, t))
            on = None
    return out


def run_palletizer(seed, n_pallets, stretch, smin, smax):
    rnd = random.Random(seed)
    a = AOIRunner(Sim(L5X), "VisionSystem_Palletizer")
    base = dict(I_DurationPulse=150, I_DelayCaseReleased=20, I_DelayTimeoutCommissioning=30000, I_DelayFaultStuckHigh=3000,
                I_xBuildSignalsEnable=True, I_xCommissioningEnable=True)
    pl = Plant(["PI_HW_xCommPassFailResult", "PI_HW_xCommDataValid", "PI_HW_xCommMESFailure"], stretch, smin, smax, rnd)
    outs = ["PQ_HW_xCasePicked", "PQ_HW_xCaseOnPallet", "PQ_HW_xCaseReleased", "PQ_HW_xPalletComplete", "PQ_HW_xClearPallet"]
    for k in range(30):
        a.scan(dt=10, I_xAlarmReset=(k == 10), **base)       # Clear Pallet di avvio
    trace, events = [], []
    exp = {"picked": 0, "onpallet": 0, "reject": 0, "complete": 0, "accepted": 0, "rejected": 0}
    got_acc = got_rej = 0
    pending_dv = []                 # (t, pf, mes)
    waiting = False
    pc_sent_times = []
    errs = []

    def step(ms, **inp):
        nonlocal got_acc, got_rej, waiting
        end = pl.t + ms
        scanned = False
        while pl.t < end or not scanned:
            dt = pl.tick()
            if dt:
                scanned = True
                ev = dict(I_xCasePicked=False, I_xCaseDepositedOnPallet=False, I_xCaseReleasedNotOnPallet=False,
                          I_xRqPalletComplete=False, I_xAlarmReset=False)
                ev.update(inp)
                a.scan(dt=dt, **pl.inputs(), **ev, **base)
                trace.append((pl.t, {o: a[o] for o in outs}))
                got_acc += a["Q_xPalletAccepted"]
                got_rej += a["Q_xPalletRejected"]
                if a["PQ_HW_xPalletComplete"] and (not trace[-2][1]["PQ_HW_xPalletComplete"] if len(trace) > 1 else True):
                    pc_sent_times.append(pl.t)
                    if waiting:
                        errs.append("Pallet Complete inviato mentre si attendeva il Data Valid del pallet precedente")
                    waiting = True
                    pf, mes = rnd.choice([(1, 0), (1, 0), (0, 1), (0, 0)])
                    d = rnd.randint(200, 3000)
                    w = rnd.randint(20, 100)
                    pl.L["PI_HW_xCommDataValid"].pulse(pl.t + d, w)
                    if pf:
                        pl.L["PI_HW_xCommPassFailResult"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), 100)
                    if mes:
                        pl.L["PI_HW_xCommMESFailure"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), 100)
                    exp["accepted" if (pf and not mes) else "rejected"] += 1
                    pending_dv.append(pl.t + d)
                if pending_dv and pl.t > pending_dv[0]:
                    pending_dv.pop(0)
                    waiting = False

    for p in range(n_pallets):
        for c in range(rnd.randint(1, 6)):
            step(rnd.randint(1, 100), I_xCasePicked=True)
            exp["picked"] += 1
            step(rnd.randint(200, 800))
            if rnd.random() < 0.8:
                step(rnd.randint(1, 50), I_xCaseDepositedOnPallet=True)
                exp["onpallet"] += 1
            else:
                step(rnd.randint(1, 50), I_xCaseReleasedNotOnPallet=True)
                exp["reject"] += 1
            step(rnd.randint(300, 900))
        step(rnd.randint(1, 50), I_xRqPalletComplete=True)
        exp["complete"] += 1
        step(rnd.randint(100, 2000))          # pallet successivo puo' arrivare prima del Data Valid
    step(8000)
    pk = pulses_of(trace, "PQ_HW_xCasePicked")
    rel = pulses_of(trace, "PQ_HW_xCaseReleased")
    pc = pulses_of(trace, "PQ_HW_xPalletComplete")
    on_at_rel = []
    for s, e in rel:
        v = [x for t, x in trace if t == s][0]
        on_at_rel.append(v["PQ_HW_xCaseOnPallet"])
    # Case On Pallet deve salire prima di Case Released (>= 20 ms) e restare alto fino alla fine
    onp = pulses_of(trace, "PQ_HW_xCaseOnPallet")
    for (s, e) in onp:
        r = [x for x in rel if s <= x[0] <= e]
        if not r or r[0][0] - s < 20 or e < r[0][1]:
            errs.append("Case On Pallet %s non avvolge Case Released %s" % ((s, e), r[:1]))
            break
    widths = [e - s for s, e in pk + rel + pc]
    if len(pk) != exp["picked"]:
        errs.append("Case Picked %d, attesi %d" % (len(pk), exp["picked"]))
    if sum(on_at_rel) != exp["onpallet"] or len(rel) != exp["onpallet"] + exp["reject"]:
        errs.append("Case Released %d (on pallet %d), attesi %d/%d" % (len(rel), sum(on_at_rel), exp["onpallet"] + exp["reject"], exp["onpallet"]))
    if len(pc) != exp["complete"]:
        errs.append("Pallet Complete %d, attesi %d" % (len(pc), exp["complete"]))
    if widths and (min(widths) < 100 or max(widths) > 200 + smax):
        errs.append("durata impulsi fuori 100-200 ms: %d..%d" % (min(widths), max(widths)))
    if got_acc != exp["accepted"] or got_rej != exp["rejected"]:
        errs.append("esiti commissioning %d/%d, attesi %d/%d" % (got_acc, got_rej, exp["accepted"], exp["rejected"]))
    if a["Q_ALRM_CommTimingFault"] or a["Q_ALRM_CommDataValidUnexpected"]:
        errs.append("allarme commissioning inatteso")
    return errs, dict(exp, impulsi_ms="%d-%d" % (min(widths), max(widths)))


def run_pallet_id(seed, n, stretch, smin, smax):
    rnd = random.Random(seed)
    a = AOIRunner(Sim(L5X), "VisionSystem_PalletID")
    oem = {"HB1_PLC": False, "HB2_PLC": False, "Pallet_LC_LU1": new_string(), "Pallet_LC_LU2": new_string()}
    a["iq_PalOEM"] = oem
    base = dict(I_DelayPalletReady=500, I_DurationPalletReady=150, I_DelayWindowPalletReady=5000, I_HeartbeatPeriod=1000,
                I_DelayTimeoutHeartbeat=2000, I_xEnable=True)
    pl = Plant([], stretch, smin, smax, rnd)
    hb_echo_at, errs, st = None, [], {"good": 0, "mismatch": 0, "timeout": 0}
    prev_ready = False
    echo = None

    def step(ms, **inp):
        nonlocal hb_echo_at, prev_ready, echo
        end = pl.t + ms
        scanned = False
        while pl.t < end or not scanned:
            dt = pl.tick()
            scanned = scanned or bool(dt)
            # SES: eco heartbeat 50-500 ms dopo
            if oem["HB1_PLC"] != oem["HB2_PLC"] and hb_echo_at is None:
                hb_echo_at = pl.t + rnd.randint(50, 500)
            if hb_echo_at is not None and pl.t >= hb_echo_at:
                oem["HB2_PLC"], hb_echo_at = oem["HB1_PLC"], None
            if echo and pl.t >= echo[0]:
                oem["Pallet_LC_LU2"] = new_string(echo[1])
                echo = None
            if dt:
                ev = dict(I_xRFIDReadOK=False, I_xRFIDReadFailed=False, I_xAlarmReset=False)
                ev.update(inp)
                a.scan(dt=dt, **ev, **base)
                oem.update(a["iq_PalOEM"])
                if a["PQ_HW_xPalletReady"] and not prev_ready and kind != "timeout":
                    lu1 = oem["Pallet_LC_LU1"]["DATA"]
                    echo = (pl.t + rnd.randint(50, 2000), lu1 if kind == "good" else lu1 + "X")
                prev_ready = a["PQ_HW_xPalletReady"]

    for case in range(n):
        kind = rnd.choice(["good", "good", "mismatch", "timeout"])
        oem["Pallet_LC_LU1"] = new_string("PAL%06d" % rnd.randint(0, 999999))   # scritto dalla routine RFID
        step(rnd.randint(1, 30), I_xRFIDReadOK=True)
        step(7000)
        good, bad = a["iq_xPalletIDGood"], a["iq_xPalletIDBad"]
        ok = {"good": good and not bad, "mismatch": bad and a["Q_ALRM_PalletIDMismatch"],
              "timeout": bad and a["Q_WRNG_PalletIDTimeout"] and not a["Q_ALRM_PalletIDMismatch"]}[kind]
        if not ok or a["Q_ALRM_HeartbeatTimeout"]:
            errs.append("caso %d %s: good=%s bad=%s mismatch=%s timeout=%s hb=%s" % (
                case, kind, good, bad, a["Q_ALRM_PalletIDMismatch"], a["Q_WRNG_PalletIDTimeout"], a["Q_ALRM_HeartbeatTimeout"]))
            break
        st[kind] += 1
        a["iq_xPhaseStopRequest"] = False
        a["iq_xRqClearPallet"] = False
        step(20, I_xAlarmReset=True)
        step(20)
    # guasto: il SES smette di rispondere all'heartbeat
    hb_dead = True
    t0 = pl.t
    while pl.t < t0 + 4000:
        dt = pl.tick()
        if dt:
            a.scan(dt=dt, I_xAlarmReset=False, **base)
    if not a["Q_ALRM_HeartbeatTimeout"]:
        errs.append("heartbeat: SES muto ma nessun allarme")
    return errs, st


def run_label(seed, n, stretch, smin, smax):
    rnd = random.Random(seed)
    a = AOIRunner(Sim(L5X), "VisionSystem_PalletLabel")
    base = dict(I_DurationLight=10000, I_DelayWindowDataValid=600000, I_DelayTimingFault=1000, I_DelayFaultStuckHigh=3000,
                I_xEnable=True)
    pl = Plant(["PI_HW_xLabelPassFailResult", "PI_HW_xLabelDataValid", "PI_HW_xLabelSerializationDataFailure"],
               stretch, smin, smax, rnd)
    errs, st = [], {"verde": 0, "arancio": 0, "rosso": 0}
    for case in range(n):
        pf, sdf = rnd.choice([(1, 1), (1, 0), (0, 1), (0, 0)])
        exp = "PQ_HW_xLightGreen" if pf and sdf else ("PQ_HW_xLightRed" if pf else "PQ_HW_xLightOrange")
        t = pl.t
        seen = set()
        first_scan_done = False
        while pl.t < t + 12000:
            dt = pl.tick()
            if pl.t == t + 50:
                d = rnd.randint(1000, 5000)
                w = rnd.randint(20, 100)
                pl.L["PI_HW_xLabelDataValid"].pulse(pl.t + d, w)
                if pf:
                    pl.L["PI_HW_xLabelPassFailResult"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), 100)
                if sdf:
                    pl.L["PI_HW_xLabelSerializationDataFailure"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), 100)
            if dt:
                a.scan(dt=dt, I_xPalletCompleteSent=not first_scan_done, I_xFlashClock=(pl.t // 500) % 2 == 0, I_xAlarmReset=False,
                       **pl.inputs(), **base)
                first_scan_done = True
                if not a["Q_xLabelPending"] and pl.t > t + 100:
                    lit = [k for k in ("PQ_HW_xLightGreen", "PQ_HW_xLightOrange", "PQ_HW_xLightRed") if a[k]]
                    if len(lit) > 1:
                        seen.add("DUE LUCI")
                    for k in ("PQ_HW_xLightGreen", "PQ_HW_xLightOrange", "PQ_HW_xLightRed"):
                        if a[k]:
                            seen.add(k)
        if seen != {exp} or a["Q_ALRM_TimingFault"] or a["iq_xPhaseStopRequest"]:
            errs.append("caso %d PF=%d SDF=%d: luci %s, attesa %s" % (case, pf, sdf, seen, exp))
            break
        st[{"PQ_HW_xLightGreen": "verde", "PQ_HW_xLightOrange": "arancio", "PQ_HW_xLightRed": "rosso"}[exp]] += 1
        for _ in range(rnd.choice([500, 3000, 11000])):
            dt = pl.tick()
            if dt:
                a.scan(dt=dt, **pl.inputs(), **base)
        pl.L = {k: Line() for k in pl.L}
    return errs, st


if __name__ == "__main__":
    tot = 0
    for name, fn, n, cfgs in [
        ("PIVS camera robot", run_pivs, 150, [dict(stretch=False, smin=1, smax=15), dict(stretch=True, smin=5, smax=45)]),
        ("Pallettizzazione", run_palletizer, 25, [dict(stretch=False, smin=1, smax=15), dict(stretch=True, smin=5, smax=45)]),
        ("Pallet ID / HB", run_pallet_id, 40, [dict(stretch=False, smin=1, smax=15), dict(stretch=False, smin=20, smax=45)]),
        ("Etichetta pallet", run_label, 30, [dict(stretch=False, smin=1, smax=15), dict(stretch=True, smin=5, smax=45)])]:
        for i, cfg in enumerate(cfgs):
            errs, st = fn(200 + i, n, **cfg)
            tot += len(errs)
            print("%-18s %s -> %s %s" % (name, cfg, "OK" if not errs else "ERRORE", st))
            for e in errs[:3]:
                print("     ", e)
    print("\nerrori totali:", tot)
