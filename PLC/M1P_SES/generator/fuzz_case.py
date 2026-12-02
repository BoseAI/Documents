# -*- coding: utf-8 -*-
"""Prove casuali (fuzz) su VisionSystem_Cam1 e VisionSystem_Cam2 letti dal progetto L5X generato.

Il SES e' simulato al millisecondo con tempi casuali dentro la specifica (impulsi 20-100 ms, Layer Passed / Pass-Fail
sfasati di qualche ms rispetto al Data Valid); il PLC scansiona con durata casuale. Con stretch=True gli ingressi
passano dal task veloce (campionamento 5 ms, mantenimento 50 ms) come nel programma CPH2_RP4_OM_TeT_FastInput."""
import random
import sys

from sim_l5x import Sim, AOIRunner


class Line:
    """Segnale del SES: somma di impulsi [inizio, fine) e livello."""

    def __init__(self):
        self.p, self.level = [], False

    def pulse(self, s, w):
        self.p.append((s, s + w))

    def at(self, t):
        return self.level or any(s <= t < e for s, e in self.p)


class Plant:
    def __init__(self, names, stretch, smin, smax, rnd):
        self.L = {n: Line() for n in names}
        self.stretch, self.smin, self.smax, self.rnd = stretch, smin, smax, rnd
        self.last_hi = {n: -10 ** 9 for n in names}
        self.t, self.next_scan, self.last_scan = 0, 0, 0

    def inputs(self):
        out = {}
        for n, l in self.L.items():
            if self.stretch:
                out[n] = self.t - self.last_hi[n] < 50 or l.at(self.t)
            else:
                out[n] = l.at(self.t)
        return out

    def tick(self):
        """Avanza di 1 ms; ritorna True se in questo ms c'e' una scansione."""
        self.t += 1
        if self.stretch and self.t % 5 == 0:
            for n, l in self.L.items():
                if l.at(self.t):
                    self.last_hi[n] = self.t
        if self.t >= self.next_scan:
            dt = self.t - self.last_scan
            self.last_scan = self.t
            self.next_scan = self.t + self.rnd.randint(self.smin, self.smax)
            return dt
        return 0


def run_cam1(seed, n_cases, stretch, smin, smax, retries):
    rnd = random.Random(seed)
    sim = Sim(sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V03_Visione.L5X")
    a = AOIRunner(sim, "VisionSystem_Cam1")
    base = dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DurationLayerConfirmSignal=150,
                I_DelayFaultTimeoutLayerDataValid=3000, I_DelayFaultTimeoutPackingCase=3000, I_DurationCasePassedWindow=200,
                I_DelayFaultStuckHigh=3000, I_DurationClearPendingCase=150, I_DurationClearFormedCase=150,
                I_DurationClearCasepacker=150, I_xCameraEnable=True, I_xTeTActive=True, I_xZoneManagementActive=True,
                I_iMaxConsecutiveBadChec=0, I_NumberRetry=retries)
    pl = Plant(["PI_HW_xCamLayerDataValid", "PI_HW_xCamLayerPassed", "PI_HW_xPackingCase", "PI_HW_xCasePassed"],
               stretch, smin, smax, rnd)
    # avvio: Clear Casepacker con reset
    for k in range(60):
        a.scan(dt=10, I_xAlarmReset=(k == 30), **base)
    errors, stats = [], {"good": 0, "bad": 0, "abort": 0, "triggers": 0, "retries": 0}
    prev_trig = prev_conf = False
    for case in range(n_cases):
        layers = rnd.randint(1, 4)
        p_fail = rnd.choice([0.0, 0.1, 0.4])
        pl.L["PI_HW_xPackingCase"].level = True
        layer, attempts, aborted, all_ok = 0, 0, False, True
        req = False
        t_req = pl.t + rnd.randint(50, 300)
        expected_triggers = 0
        confirms = triggers = 0
        state = "wait_req"
        t_end = pl.t + 60000
        result = None
        while pl.t < t_end:
            dt = pl.tick()
            # ---------------- macchina
            if state == "wait_req" and pl.t >= t_req:
                req, state = True, "inspect"
            # ---------------- PLC
            if dt:
                inp = pl.inputs()
                a.scan(dt=dt, I_xCameraRqTrigger=req, I_xProcessingLastRow=(layer == layers - 1),
                       I_xCaseFilled=(state == "collect"), I_xAlarmReset=False, **inp, **base)
                trig, conf = a["PQ_HW_xCamTrigger"], a["PQ_HW_xRowConfirm"]
                if trig and not prev_trig:          # SES vede il trigger
                    triggers += 1
                    attempts += 1
                    ok = rnd.random() >= p_fail
                    d = rnd.randint(30, 400)
                    w = rnd.randint(20, 100)
                    pl.L["PI_HW_xCamLayerDataValid"].pulse(pl.t + d, w)
                    if ok:
                        skew = rnd.randint(-5, min(5, w - 5))
                        pl.L["PI_HW_xCamLayerPassed"].pulse(pl.t + d + skew, rnd.randint(25, 100))
                    cur_ok = ok
                if conf and not prev_conf:          # Layer Confirmed
                    confirms += 1
                    if not cur_ok:
                        all_ok = False
                        aborted = True
                    req = False
                    layer += 1
                    attempts = 0
                    if layer < layers and not aborted:
                        state, t_req = "wait_req", pl.t + rnd.randint(200, 600)
                    else:
                        # SES: caduta Packing e Case Passed (solo se cassa buona)
                        d = rnd.randint(20, 200)
                        if all_ok:
                            pl.L["PI_HW_xCasePassed"].pulse(pl.t + d + rnd.randint(-15, 5), rnd.randint(20, 100))
                        drop_at = pl.t + d
                        state = "drop"
                prev_trig, prev_conf = trig, conf
                if a["Q_xCam_CaseFinal_Ok"] or a["Q_xCam_CaseFinal_NotOk"]:
                    result = "good" if a["Q_xCam_CaseFinal_Ok"] else "bad"
                if any(a[k] for k in ("Q_ALRM_CamTimeoutLayerDataValid", "Q_ALRM_CamLayerDataValidUnexpected",
                                      "Q_ALRM_CamLayerPassedStuckHigh", "Q_ALRM_CamLayerDataValidStuckHigh",
                                      "Q_ALRM_CamCasePassedStuckHigh", "Q_ALRM_CamTimeoutPackingCase", "Q_ALRM_CamTooMuchErrors")) \
                        or a["iq_xPhaseStopRequest"]:
                    errors.append("caso %d: allarme/stop inatteso %s" % (case, {k: v for k, v in a.c.v.items() if k.startswith("xAlm") and v}))
                    break
            if state == "drop" and pl.t >= drop_at:
                pl.L["PI_HW_xPackingCase"].level = False
                state, t_col = "after_drop", pl.t + 400
            if state == "after_drop" and pl.t >= t_col:
                state = "collect"
            if result:
                break
        exp = "good" if all_ok else "bad"
        if result != exp:
            errors.append("caso %d: atteso %s, ottenuto %s (strati %d, step %s)" % (case, exp, result, layers, a["iStepInspection"]))
            break
        stats[exp] += 1
        stats["abort"] += aborted
        stats["triggers"] += triggers
        stats["retries"] += triggers - confirms
        if aborted and confirms > layer:
            errors.append("caso %d: Layer Confirmed in piu'" % case)
        # pausa fra le casse
        for _ in range(300):
            dt = pl.tick()
            if dt:
                a.scan(dt=dt, I_xCameraRqTrigger=False, I_xCaseFilled=False, **pl.inputs(), **base)
        pl.L = {n: Line() for n in pl.L}
        if a["iStepInspection"] != 0:
            errors.append("caso %d: sequenza non tornata a riposo (step %s)" % (case, a["iStepInspection"]))
            break
    return errors, stats


def run_cam2(seed, n_cases, stretch, smin, smax):
    rnd = random.Random(seed)
    sim = Sim(sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V03_Visione.L5X")
    a = AOIRunner(sim, "VisionSystem_Cam2")
    base = dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=3000, I_DelayFaultStuckHigh=3000,
                I_DurationClearFormedCase=150, I_xCameraEnable=True, I_xTeTActive=True, I_xZoneManagementActive=True,
                I_iMaxConsecutiveBadChec=0)
    pl = Plant(["PI_HW_xCamDataValid", "PI_HW_xCamPassFailResult", "PI_HW_xCamSerializationDataFailure", "I_xCameraWorking"],
               stretch, smin, smax, rnd)
    pl.L["I_xCameraWorking"].level = True
    for _ in range(30):
        a.scan(dt=10, **pl.inputs(), **base)
    errors, stats = [], {"good": 0, "eject": 0, "sdf_stop": 0}
    for case in range(n_cases):
        pf, sdf = rnd.choice([(1, 1), (1, 1), (1, 0), (0, 0), (0, 1)])
        prev_trig, good, bad = False, 0, 0
        t_end = pl.t + 2500
        req_at = pl.t + rnd.randint(20, 200)
        while pl.t < t_end:
            dt = pl.tick()
            if dt:
                a.scan(dt=dt, I_xCameraRqTrigger=(req_at <= pl.t < req_at + 300), I_xAlarmReset=False, **pl.inputs(), **base)
                trig = a["PQ_HW_xCamTrigger"]
                if trig and not prev_trig:
                    d, w = rnd.randint(30, 400), rnd.randint(20, 100)
                    pl.L["PI_HW_xCamDataValid"].pulse(pl.t + d, w)
                    if pf:
                        pl.L["PI_HW_xCamPassFailResult"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), rnd.randint(25, 100))
                    if sdf:
                        pl.L["PI_HW_xCamSerializationDataFailure"].pulse(pl.t + d + rnd.randint(-5, min(5, w - 5)), rnd.randint(25, 100))
                prev_trig = trig
                good += a["Q_xCam_CaseFinal_Ok"]
                bad += a["Q_xCam_CaseFinal_NotOk"]
        exp_good = 1 if (pf and sdf) else 0
        exp_stop = bool(pf and not sdf)
        stop = bool(a["iq_xPhaseStopRequest"])
        if good != exp_good or bad != 1 - exp_good or stop != exp_stop or a["Q_WRNG_CamTimingFault"] \
                or a["Q_ALRM_CamDataValidUnexpected"]:
            errors.append("caso %d PF=%d SDF=%d: buona=%d scarto=%d stop=%d warning=%d" % (
                case, pf, sdf, good, bad, stop, a["Q_WRNG_CamTimingFault"]))
            break
        stats["good" if exp_good else "eject"] += 1
        stats["sdf_stop"] += exp_stop
        # reset come farebbe l'operatore
        a["iq_xPhaseStopRequest"] = False
        a.scan(dt=10, I_xAlarmReset=True, I_xCameraRqTrigger=False, **pl.inputs(), **base)
        pl.L = {n: Line() for n in pl.L}
        pl.L["I_xCameraWorking"].level = True
    return errors, stats


if __name__ == "__main__":
    tot = 0
    for name, fn, cfgs in [
        ("Cam1 (strati)", run_cam1, [dict(stretch=False, smin=1, smax=15, retries=0), dict(stretch=False, smin=1, smax=15, retries=2),
                                     dict(stretch=True, smin=5, smax=45, retries=1), dict(stretch=True, smin=20, smax=45, retries=3)]),
        ("Cam2 (etichetta)", run_cam2, [dict(stretch=False, smin=1, smax=15), dict(stretch=True, smin=5, smax=45)])]:
        for i, cfg in enumerate(cfgs):
            errs, st = fn(seed=100 + i, n_cases=150, **cfg)
            tot += len(errs)
            print("%-18s %s -> %s %s" % (name, cfg, "OK" if not errs else "ERRORE", st))
            for e in errs[:3]:
                print("     ", e)
    print("\nerrori totali:", tot)
