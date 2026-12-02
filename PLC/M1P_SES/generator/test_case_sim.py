# -*- coding: utf-8 -*-
"""Scenari della specifica cassa simulati sugli AOI generati (fix8539_case.py)."""
import fix8539_case as F
from sim_ladder import AOISim

FAIL = []


def ok(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def cam1(retry=0):
    s = AOISim(F.C1, {})
    s.v.update(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DurationLayerConfirmSignal=150,
               I_DelayFaultTimeoutLayerDataValid=3000, I_DelayFaultTimeoutPackingCase=3000, I_DurationCasePassedWindow=200,
               I_DelayFaultStuckHigh=3000, I_DurationClearPendingCase=150, I_DurationClearFormedCase=150,
               I_DurationClearCasepacker=150, I_xCameraEnable=True, I_xTeTActive=True, I_xZoneManagementActive=True,
               I_iMaxConsecutiveBadChec=3, I_NumberRetry=retry, PI_HW_xPackingCase=True)
    s.run(50)
    s.run(20, I_xAlarmReset=True)      # primo avvio: Clear Casepacker richiesto (enable/first scan) -> zona vuota + reset
    s.run(300, I_xAlarmReset=False)
    return s


def trace_out(s, name, ms, **inp):
    seen, n = False, 0
    for _ in range(ms // 10):
        s.scan(**inp)
        if s.v[name] and not seen:
            n += 1
        seen = s.v[name]
    return n


def layer(s, passed, rows_left_last):
    """Macchina chiede foto; SES risponde con Layer Data Valid (+ Layer Passed)."""
    s.run(10, I_xCameraRqTrigger=True, I_xProcessingLastRow=rows_left_last)
    trig = trace_out(s, "PQ_HW_xCamTrigger", 100)
    s.run(50, PI_HW_xCamLayerDataValid=True, PI_HW_xCamLayerPassed=passed)
    s.run(10, PI_HW_xCamLayerDataValid=False, PI_HW_xCamLayerPassed=False)
    return trig


print("== Cam1: inizializzazione (Clear Casepacker all'avvio)")
s = cam1()
ok(not s.v["iq_xRqClearCasepacker"], "Clear Casepacker inviato dopo reset con macchina vuota")

print("== Cam1: cassa da 2 strati, tutto buono (par. 8.1.1)")
lc = 0
for i, last in enumerate([False, True]):
    t = layer(s, True, last)
    ok(t == 1, "strato %d: un trigger" % (i + 1))
    lc += trace_out(s, "PQ_HW_xRowConfirm", 300, I_xCameraRqTrigger=False)
ok(lc == 2, "due Layer Confirmed")
ok(s.v["iStepInspection"] == 4, "attesa caduta Packing (step 4)")
s.run(30, PI_xdummy=False, PI_HW_xCasePassed=True)
s.run(30, PI_HW_xPackingCase=False, PI_HW_xCasePassed=True)
s.run(300, PI_HW_xCasePassed=False)
s.run(20, I_xCaseFilled=True)
ok(s.v["Q_xCam_CaseFinal_Ok"] or s.v["xCaseFinal_GOOD"] is False and s.v["iStepInspection"] == 0, "cassa buona, step 0")

print("== Cam1: retry = 2, primo tentativo KO, secondo OK (par. 8.1.3)")
s = cam1(retry=2)
s.run(10, I_xCameraRqTrigger=True, I_xProcessingLastRow=True)
n = trace_out(s, "PQ_HW_xCamTrigger", 100)
s.run(50, PI_HW_xCamLayerDataValid=True, PI_HW_xCamLayerPassed=False)
s.run(10, PI_HW_xCamLayerDataValid=False)
n += trace_out(s, "PQ_HW_xCamTrigger", 100)
ok(n == 2, "retry: secondo trigger senza Layer Confirmed (trigger=%d)" % n)
s.run(50, PI_HW_xCamLayerDataValid=True, PI_HW_xCamLayerPassed=True)
s.run(10, PI_HW_xCamLayerDataValid=False, PI_HW_xCamLayerPassed=False)
c = trace_out(s, "PQ_HW_xRowConfirm", 300, I_xCameraRqTrigger=False)
ok(c == 1 and not s.v["xCaseFinal_BAD"] and not s.v["Q_xCaseAborted"], "retry riuscito: Layer Confirmed, cassa non KO")

print("== Cam1: retry = 1, strato KO due volte (par. 8.1.4)")
s = cam1(retry=1)
s.run(10, I_xCameraRqTrigger=True, I_xProcessingLastRow=False)
for _ in range(2):
    trace_out(s, "PQ_HW_xCamTrigger", 100)
    s.run(50, PI_HW_xCamLayerDataValid=True, PI_HW_xCamLayerPassed=False)
    s.run(10, PI_HW_xCamLayerDataValid=False)
c = trace_out(s, "PQ_HW_xRowConfirm", 300, I_xCameraRqTrigger=False)
ok(c == 1, "Layer Confirmed dopo retry esauriti")
ok(s.v["Q_xCaseAborted"], "cassa abortita: forward process senza altri strati")
ok(s.v["iStepInspection"] == 4, "attesa caduta Packing")
s.run(10, I_xCameraRqTrigger=True)
ok(s.v["xRqTriggerMem"] is False, "nessun nuovo trigger con cassa abortita")
s.run(300, PI_HW_xPackingCase=False, I_xCameraRqTrigger=False)
s.run(20, I_xCaseFilled=True)
ok(s.v["Q_xCam_CaseFinal_NotOk"] or s.v["iStepInspection"] == 0, "cassa KO, step 0")

print("== Cam1: Layer Data Valid mancante (par. 8.1.5)")
s = cam1()
s.run(10, I_xCameraRqTrigger=True)
s.run(3200, I_xCameraRqTrigger=False)
ok(s.v["Q_ALRM_CamTimeoutLayerDataValid"] and s.v["iq_xPhaseStopRequest"], "Timing Fault + stop")
ok(s.v["iq_xRqCleanFillingZone"] and s.v["Q_ALRM_RemoveCaseFromPackingPos"], "richiesta svuotamento posizione di riempimento")
s.v["iq_xPhaseStopRequest"] = False
s.run(20, I_xCleaningFillingZoneNotCompleted=True, I_xAlarmReset=True)
ok(not s.v["PQ_HW_xClearPendingCaseZone"], "nessun Clear Pending finche' la zona non e' vuota")
s.run(20, I_xCleaningFillingZoneNotCompleted=False, I_xAlarmReset=False)
s.run(10, I_xAlarmReset=True)
p = trace_out(s, "PQ_HW_xClearPendingCaseZone", 300, I_xAlarmReset=False)
ok(p == 1 and not s.v["iq_xRqCleanFillingZone"], "Clear Pending Case inviato una volta e richiesta resettata")
ok(not s.v["Q_ALRM_CamTimeoutLayerDataValid"], "allarme rientrato dopo reset")

print("== Cam1: segnale Layer Passed bloccato alto")
s = cam1()
s.run(3200, PI_HW_xCamLayerPassed=True)
ok(s.v["Q_ALRM_CamLayerPassedStuckHigh"], "Layer Passed Result Signal Error")

print("== Cam1: 3 casse KO consecutive")
s = cam1()
for k in range(3):
    s.run(10, I_xCameraRqTrigger=True, I_xProcessingLastRow=True)
    trace_out(s, "PQ_HW_xCamTrigger", 100)
    s.run(50, PI_HW_xCamLayerDataValid=True, PI_HW_xCamLayerPassed=False)
    s.run(10, PI_HW_xCamLayerDataValid=False)
    s.run(300, I_xCameraRqTrigger=False)
    s.run(300, PI_HW_xPackingCase=False)
    s.run(20, I_xCaseFilled=True)
    s.run(20, I_xCaseFilled=False, PI_HW_xPackingCase=True)
ok(s.v["Q_ALRM_CamTooMuchErrors"], "Consecutive Faults")


# ------------------------------------------------------------------ Cam2
def cam2():
    s = AOISim(F.C2, {})
    s.v.update(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=3000,
               I_DelayFaultStuckHigh=3000, I_DurationClearFormedCase=150, I_xCameraEnable=True, I_xCameraWorking=True,
               I_xTeTActive=True, I_xZoneManagementActive=True, I_iMaxConsecutiveBadChec=3)
    s.run(50)
    return s


def label(s, pf, sdf):
    s.run(10, I_xCameraRqTrigger=True)
    trace_out(s, "PQ_HW_xCamTrigger", 100, I_xCameraRqTrigger=False)
    good = bad = 0
    s.scan(PI_HW_xCamDataValid=True, PI_HW_xCamPassFailResult=pf, PI_HW_xCamSerializationDataFailure=sdf)
    for _ in range(6):
        good += s.v["Q_xCam_CaseFinal_Ok"]
        bad += s.v["Q_xCam_CaseFinal_NotOk"]
        s.scan()
    for _ in range(3):
        s.scan(PI_HW_xCamDataValid=False, PI_HW_xCamPassFailResult=False, PI_HW_xCamSerializationDataFailure=False)
        good += s.v["Q_xCam_CaseFinal_Ok"]
        bad += s.v["Q_xCam_CaseFinal_NotOk"]
    return good, bad


print("== Cam2: tabella Serialization Data Failure (par. 6.2.2.8)")
for pf, sdf, exp_g, exp_alarm in [(True, True, 1, False), (True, False, 0, True), (False, False, 0, False),
                                   (False, True, 0, False)]:
    s = cam2()
    g, b = label(s, pf, sdf)
    ok(g == exp_g and b == 1 - exp_g and bool(s.v["Q_ALRM_CamSerializationDataFailure"]) == exp_alarm
       and bool(s.v["iq_xPhaseStopRequest"]) == exp_alarm,
       "PF=%d SDF=%d -> buona=%d scarto=%d allarme SDF=%d stop=%d" % (pf, sdf, g, b, s.v["Q_ALRM_CamSerializationDataFailure"],
                                                                     s.v["iq_xPhaseStopRequest"]))

print("== Cam2: Data Valid mancante (par. 8.2.4)")
s = cam2()
s.run(10, I_xCameraRqTrigger=True)
bad = 0
for _ in range(320):
    s.scan(I_xCameraRqTrigger=False)
    bad += s.v["Q_xCam_CaseFinal_NotOk"]
ok(bad == 1 and s.v["Q_WRNG_CamTimingFault"] and not s.v["iq_xPhaseStopRequest"], "warning + scarto, nessuno stop")

print("== Cam2: caduta Station Ready con casse in macchina (par. 8.3.1.1)")
s = cam2()
s.run(20, I_xCasesInMachine=True)
s.run(20, I_xCameraWorking=False)
ok(s.v["iq_xRqClearCasepacker"] and s.v["Q_ALRM_StationNotReady"], "Clear Casepacker richiesto + Not Ready")

# ------------------------------------------------------------------ modi
print("== GeneralManagement: tabella modi")
g = AOISim(F.G, {})
exp = {0: ("3", "5"), 1: ("1", "1"), 2: ("1", "3"), 3: ("2", "1"), 4: ("2", "3"), 5: ("3", "2"), 6: ("3", "4")}
for m, (cm, pm) in exp.items():
    g.run(20, I_iSelectedWorkingMode=m, I_DelayPrintDataTransfer=1000, I_DurationPrintDataTransfer=100)
    case = [k for k in "123" if g.v["Q_xCaseMode%sActive" % k]]
    pal = [k for k in "12345" if g.v["Q_xPalMode%sActive" % k]]
    ok(case == [cm] and pal == [pm], "selettore %d -> Cassa Modo %s, Pallet Modo %s (CIVS %d CLVS %d)" % (
        m, case, pal, g.v["Q_xCaseInfeedVisionEnabled"], g.v["Q_xCaseLabelVisionEnabled"]))
g.run(20, I_iSelectedWorkingMode=9)
ok(g.v["Q_ALRM_InvalidWorkingMode"] and g.v["Q_xCaseMode3Active"] and g.v["Q_xPalMode5Active"], "modo 9 non valido: tutto disabilitato")
g.run(20, I_iSelectedWorkingMode=1)
g.run(20, I_xAutomaticCycleActive=True, I_iSelectedWorkingMode=4)
ok(g.v["Q_iActualWorkingMode"] == 1, "cambio modo ignorato a ciclo automatico attivo")
g.run(20, I_xAutomaticCycleActive=False)
g.run(10, I_xRqPrintDataTransfer=True)
t0 = None
for k in range(200):
    g.scan(I_xRqPrintDataTransfer=False)
    if g.v["PQ_HW_xPrintDataTransferTrigger"] and t0 is None:
        t0 = (k + 1) * 10
ok(t0 is not None and t0 >= 1000, "Print Data Transfer Trigger dopo %s ms dalla caduta di Ready to Pack" % t0)

print("\n%d prove fallite" % len(FAIL))
