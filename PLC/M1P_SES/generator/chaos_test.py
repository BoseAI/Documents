# -*- coding: utf-8 -*-
"""Prova di abuso: ingressi casuali (rumore, sequenze impossibili, first scan, disabilitazioni) sugli AOI del progetto L5X,
poi ritorno alla calma e reset. Verifica: impulsi in uscita mai piu' lunghi del previsto, passi sempre validi,
ritorno a riposo senza allarmi bloccati."""
import random
import sys

from sim_l5x import Sim, AOIRunner, new_string

L5X = sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V03_Visione.L5X"
SIM = Sim(L5X)

CFG = {
    "VisionSystem_Cam1": dict(
        par=dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DurationLayerConfirmSignal=150,
                 I_DelayFaultTimeoutLayerDataValid=3000, I_DelayFaultTimeoutPackingCase=3000, I_DurationCasePassedWindow=200,
                 I_DelayFaultStuckHigh=3000, I_DurationClearPendingCase=150, I_DurationClearFormedCase=150,
                 I_DurationClearCasepacker=150, I_iMaxConsecutiveBadChec=3, I_NumberRetry=2),
        pulses={"PQ_HW_xCamTrigger": 100, "PQ_HW_xRowConfirm": 150, "PQ_HW_xClearPendingCaseZone": 150,
                "PQ_HW_xClearFormedCaseZone": 150, "PQ_HW_xClearCasepacker": 150},
        step="iStepInspection", steps={0, 1, 2, 3, 4, 5, 6, 10}, enable="I_xCameraEnable",
        idle_inputs=dict(I_xCameraEnable=True, I_xTeTActive=True, I_xZoneManagementActive=True)),
    "VisionSystem_Cam2": dict(
        par=dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=3000, I_DelayFaultStuckHigh=3000,
                 I_DurationClearFormedCase=150, I_iMaxConsecutiveBadChec=3),
        pulses={"PQ_HW_xCamTrigger": 100, "PQ_HW_xClearFormedCase": 150}, step="i_StepInspection", steps={0, 1, 2},
        enable="I_xCameraEnable", idle_inputs=dict(I_xCameraEnable=True, I_xCameraWorking=True, I_xTeTActive=True,
                                                   I_xZoneManagementActive=True)),
    "VisionSystem_CamRobot": dict(
        par=dict(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=1000, I_DelayFaultStuckHigh=3000),
        pulses={"PQ_HW_xCamTrigger": 100}, step="i_StepInspection", steps={0, 1, 2}, enable="I_xCameraEnable",
        idle_inputs=dict(I_xCameraEnable=True, I_xCameraWorking=True)),
    "VisionSystem_Palletizer": dict(
        par=dict(I_DurationPulse=150, I_DelayCaseReleased=20, I_DelayTimeoutCommissioning=30000, I_DelayFaultStuckHigh=3000),
        pulses={"PQ_HW_xCasePicked": 150, "PQ_HW_xCaseReleased": 150, "PQ_HW_xCaseDropped": 150, "PQ_HW_xPartialPalletComplete": 150,
                "PQ_HW_xPalletComplete": 150, "PQ_HW_xClearPallet": 150, "PQ_HW_xCaseOnPallet": 220},
        step="iStepCommissioning", steps={0, 1, 2}, enable="I_xBuildSignalsEnable",
        idle_inputs=dict(I_xBuildSignalsEnable=True, I_xCommissioningEnable=True)),
    "VisionSystem_PalletLabel": dict(
        par=dict(I_DurationLight=10000, I_DelayWindowDataValid=600000, I_DelayTimingFault=1000, I_DelayFaultStuckHigh=3000),
        pulses={"PQ_HW_xLightOrange": 10000, "PQ_HW_xLightRed": 10000}, step=None, steps=None, enable="I_xEnable",
        idle_inputs=dict(I_xEnable=True)),
    "VisionSystem_PalletID": dict(
        par=dict(I_DelayPalletReady=500, I_DurationPalletReady=150, I_DelayWindowPalletReady=5000, I_HeartbeatPeriod=1000,
                 I_DelayTimeoutHeartbeat=2000),
        pulses={"PQ_HW_xPalletReady": 150}, step="iStepPalletID", steps={0, 1, 2}, enable="I_xEnable",
        idle_inputs=dict(I_xEnable=True)),
}


def chaos(name, seed, seconds=120):
    rnd = random.Random(seed)
    cfg = CFG[name]
    a = AOIRunner(SIM, name)
    d = SIM.aois[name]
    bools = [n for (n, u, t, r) in d.params if u == "Input" and t == "BOOL"]
    inouts = [n for (n, u, t, r) in d.params if u == "InOut" and t == "BOOL"]
    if name == "VisionSystem_PalletID":
        a["iq_PalOEM"] = {"HB1_PLC": False, "HB2_PLC": False, "Pallet_LC_LU1": new_string("A"), "Pallet_LC_LU2": new_string()}
    state = {n: False for n in bools}
    high_since = {k: None for k in cfg["pulses"]}
    errs = []
    t = 0
    while t < seconds * 1000:
        dt = rnd.choice([1, 2, 5, 10, 15, 30, 45])
        t += dt
        # rumore: ogni ingresso cambia con una certa probabilita'
        for n in bools:
            if rnd.random() < 0.02:
                state[n] = not state[n]
        state["I_xFirstScan"] = rnd.random() < 0.001 if "I_xFirstScan" in state else False
        for n in inouts:
            if rnd.random() < 0.003:
                a[n] = not a[n]            # la macchina scrive anche le richieste condivise
        if name == "VisionSystem_PalletID":
            oem = a["iq_PalOEM"]
            if rnd.random() < 0.05:
                oem["HB2_PLC"] = oem["HB1_PLC"]
            if rnd.random() < 0.01:
                oem["Pallet_LC_LU2"] = new_string(rnd.choice(["A", "B", ""]))
        a.scan(dt=dt, **state, **cfg["par"])
        for k, lim in cfg["pulses"].items():
            if a[k]:
                high_since[k] = high_since[k] if high_since[k] is not None else t
                if t - high_since[k] > lim + 60:
                    errs.append("%s: %s alto da %d ms (max %d)" % (name, k, t - high_since[k], lim))
                    high_since[k] = t
            else:
                high_since[k] = None
        if cfg["step"] and a[cfg["step"]] not in cfg["steps"]:
            errs.append("%s: passo non valido %s" % (name, a[cfg["step"]]))
    # calma: ingressi SES bassi, macchina abilitata e ferma, reset allarmi, power cycle logico
    calm = {n: False for n in bools}
    calm.update(cfg["idle_inputs"])
    for n in inouts:
        if "PhaseStop" in n or "Inhibit" in n or n.startswith("iq_MSG"):
            a[n] = False
    pc_prev, dv_at = False, None
    n_calm = 3600 if name == "VisionSystem_Palletizer" else 1400      # commissioning: finestra 30 s, poi A477
    for k in range(n_calm):
        calm["I_xAlarmReset"] = k in (n_calm - 600, n_calm - 200) if "I_xAlarmReset" in calm else False
        if name == "VisionSystem_Palletizer":          # il SES risponde a ogni Pallet Complete
            if a["PQ_HW_xPalletComplete"] and not pc_prev:
                dv_at = k + 30
            pc_prev = a["PQ_HW_xPalletComplete"]
            calm["PI_HW_xCommDataValid"] = dv_at is not None and dv_at <= k < dv_at + 3
            calm["PI_HW_xCommPassFailResult"] = calm["PI_HW_xCommDataValid"]
        a.scan(dt=10, **calm, **cfg["par"])
        if name == "VisionSystem_PalletID":
            oem = a["iq_PalOEM"]
            oem["HB2_PLC"] = oem["HB1_PLC"]
    alarms = [p[0] for p in d.params if p[1] == "Output" and ("ALRM" in p[0] or "WRNG" in p[0]) and a[p[0]]]
    alarms = [x for x in alarms if x not in ("Q_ALRM_RemoveCaseFromPackingPos", "Q_ALRM_RemoveCaseFromFormedArea",
                                             "Q_ALRM_ClearCasepacker", "Q_ALRM_ClearPallet")]
    if alarms:
        errs.append("%s: allarmi non resettabili dopo la calma: %s" % (name, alarms))
    if cfg["step"] and a[cfg["step"]] != 0:
        errs.append("%s: sequenza non torna a riposo (passo %s)" % (name, a[cfg["step"]]))
    owner = {"VisionSystem_Cam2": ["iq_xRqClearCasepacker"], "VisionSystem_CamRobot": ["iq_xRqClearPallet"],
             "VisionSystem_PalletID": ["iq_xRqClearPallet"]}.get(name, [])     # richieste inviate da un altro AOI
    clears = [n for n in inouts if ("RqClean" in n or "RqClear" in n) and a[n] and n not in owner]
    if clears:
        errs.append("%s: richiesta di clear rimasta attiva con zona vuota e reset: %s" % (name, clears))
    return errs


if __name__ == "__main__":
    tot = 0
    for name in CFG:
        e_all = []
        for seed in range(4):
            e_all += chaos(name, seed)
        tot += len(e_all)
        print("%-26s %s" % (name, "OK (4 x 120 s di ingressi casuali)" if not e_all else "ERRORE"))
        for e in sorted(set(e_all))[:6]:
            print("     ", e)
    print("\nerrori totali:", tot)
