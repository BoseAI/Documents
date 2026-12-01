# -*- coding: utf-8 -*-
"""Scenari della specifica pallet v2.0 simulati sugli AOI della fase 2 (fix8539_pallet.py)."""
import io
import contextlib

with contextlib.redirect_stdout(io.StringIO()):
    import fix8539_pallet as FP
from sim_ladder import AOISim

FAIL = []


def ok(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def pulses(s, name, ms, **inp):
    n, prev, first = 0, False, None
    for k in range(ms // 10):
        s.scan(**inp)
        if s.v[name] and not prev:
            n += 1
            first = first if first is not None else k * 10
        prev = s.v[name]
    return n, first


# ------------------------------------------------------------------ PIVS
def pivs():
    s = AOISim(FP.V, {})
    s.v.update(I_DelayPhysicalTrigger=0, I_DurationPhysicalTrigger=100, I_DelayTimeoutDataValid=1000,
               I_DelayFaultStuckHigh=3000, I_xCameraEnable=True, I_xCameraWorking=True)
    s.run(50)
    return s


print("== PIVS: cassa buona / KO (par. 6.2.2.1)")
for pf in (True, False):
    s = pivs()
    s.run(10, I_xCameraRqTrigger=True)
    n, _ = pulses(s, "PQ_HW_xCamTrigger", 150)
    s.run(50, PI_HW_xCamDataValid=True, PI_HW_xCamPassFailResult=pf)
    s.run(50, PI_HW_xCamDataValid=False, PI_HW_xCamPassFailResult=False)
    ok(n == 1 and s.v["iq_xInspectionGood"] == pf and s.v["iq_xInspectionBad"] == (not pf) and not s.v["iq_xPhaseStopRequest"],
       "PF=%d -> esito buono=%d scarto=%d, nessuno stop" % (pf, s.v["iq_xInspectionGood"], s.v["iq_xInspectionBad"]))

print("== PIVS: Data Valid mancante (par. 8.5)")
s = pivs()
s.run(10, I_xCameraRqTrigger=True)
s.run(1200)
ok(s.v["iq_xInspectionBad"] and s.v["Q_WRNG_CamTimingFault"] and not s.v["iq_xPhaseStopRequest"], "scarto + warning, nessuno stop")

print("== PIVS: caduta Station Ready a pallet in costruzione (par. 8.14)")
s = pivs()
s.run(20, I_xPalletBuildInProgress=True)
s.run(20, I_xCameraWorking=False)
ok(s.v["iq_xRqClearPallet"] and s.v["Q_ALRM_StationNotReady"], "Clear Pallet richiesto + Station Not Ready")


# ------------------------------------------------------------------ Palletizer
def pal(mode3=False):
    s = AOISim(FP.B, {})
    s.v.update(I_DurationPulse=150, I_DelayCaseReleased=20, I_DelayTimeoutCommissioning=30000, I_DelayFaultStuckHigh=3000,
               I_xBuildSignalsEnable=True, I_xCommissioningEnable=mode3)
    s.run(50)
    return s


print("== Palletizer: Case Picked / Case On Pallet / Case Released (par. 6.2.1.1-3)")
s = pal()
s.run(10, I_xCasePicked=True)
n, _ = pulses(s, "PQ_HW_xCasePicked", 300, I_xCasePicked=False)
ok(n == 1, "Case Picked: un impulso")
s.run(10, I_xCaseDepositedOnPallet=True)
on_at_rise, rel_n, on_end = None, 0, None
prev = False
for k in range(40):
    s.scan(I_xCaseDepositedOnPallet=False)
    if s.v["PQ_HW_xCaseReleased"] and not prev:
        rel_n += 1
        on_at_rise = s.v["PQ_HW_xCaseOnPallet"]
    prev = s.v["PQ_HW_xCaseReleased"]
ok(rel_n == 1 and on_at_rise and not s.v["PQ_HW_xCaseOnPallet"], "Case Released con Case On Pallet alto al fronte, poi entrambi bassi")
s.run(10, I_xCaseReleasedNotOnPallet=True)
prev, on_at_rise = False, None
for k in range(30):
    s.scan(I_xCaseReleasedNotOnPallet=False)
    if s.v["PQ_HW_xCaseReleased"] and not prev:
        on_at_rise = s.v["PQ_HW_xCaseOnPallet"]
    prev = s.v["PQ_HW_xCaseReleased"]
ok(on_at_rise is False, "cassa allo scarto: Case Released senza Case On Pallet")

print("== Palletizer: Case Dropped (par. 8.6)")
s = pal()
s.run(10, I_xCaseDropped=True)
n, _ = pulses(s, "PQ_HW_xCaseDropped", 300, I_xCaseDropped=False)
ok(n == 1 and s.v["Q_ALRM_CaseDropped"] and s.v["iq_xPhaseStopRequest"], "Case Dropped + allarme + stop")

print("== Palletizer Modo 3: Pallet Complete e commissioning (par. 6.2.1.5, 6.2.2.7-9)")
s = pal(mode3=True)
s.run(10, I_xRqPalletComplete=True)
n, _ = pulses(s, "PQ_HW_xPalletComplete", 300, I_xRqPalletComplete=False)
ok(n == 1 and s.v["Q_xCommWaitingResult"], "Pallet Complete inviato, attesa Data Valid")
s.run(10, I_xRqPalletComplete=True)
n, _ = pulses(s, "PQ_HW_xPalletComplete", 300, I_xRqPalletComplete=False)
ok(n == 0 and s.v["Q_xPalletCompletePending"], "secondo Pallet Complete trattenuto finche' manca il Data Valid")
acc = rej = 0
s.scan(PI_HW_xCommDataValid=True, PI_HW_xCommPassFailResult=True)
for _ in range(3):
    s.scan(PI_HW_xCommDataValid=False, PI_HW_xCommPassFailResult=False)
    acc += s.v["Q_xPalletAccepted"]
s.run(50, PI_HW_xCommDataValid=False, PI_HW_xCommPassFailResult=False)
n, _ = pulses(s, "PQ_HW_xPalletComplete", 300)
ok(acc == 1 and n == 1, "PF alto/MES basso: pallet accettato, poi parte il Pallet Complete trattenuto")
for pf, mes, warn, clear in [(False, True, "Q_WRNG_MESFailure", True), (False, False, "Q_WRNG_AggregationFailure", False)]:
    s = pal(mode3=True)
    s.run(10, I_xRqPalletComplete=True)
    s.run(300, I_xRqPalletComplete=False)
    s.scan(PI_HW_xCommDataValid=True, PI_HW_xCommPassFailResult=pf, PI_HW_xCommMESFailure=mes)
    s.scan(PI_HW_xCommDataValid=False)
    rej = s.v["Q_xPalletRejected"]
    s.run(50, PI_HW_xCommDataValid=False, PI_HW_xCommMESFailure=False)
    ok(rej and s.v[warn] and bool(s.v["iq_xRqClearPallet"]) == clear,
       "PF=%d MES=%d -> pallet scartato, %s, Clear Pallet=%d" % (pf, mes, warn, s.v["iq_xRqClearPallet"]))
s = pal(mode3=True)
s.run(10, I_xRqPalletComplete=True)
s.run(30500, I_xRqPalletComplete=False)
ok(s.v["Q_ALRM_CommTimingFault"] and s.v["iq_xPhaseStopRequest"], "Data Valid mancante: Pallet Commissioning Timing Fault + stop")

print("== Palletizer: Partial Pallet (par. 8.10)")
s = pal()
s.run(10, I_xRqPartialPallet=True)
order = []
pp = pc = False
for _ in range(80):
    s.scan(I_xRqPartialPallet=False)
    if s.v["PQ_HW_xPartialPalletComplete"] and not pp:
        order.append("partial")
    if s.v["PQ_HW_xPalletComplete"] and not pc:
        order.append("complete")
    pp, pc = s.v["PQ_HW_xPartialPalletComplete"], s.v["PQ_HW_xPalletComplete"]
ok(order == ["partial", "complete"], "prima Partial Pallet Complete, poi Pallet Complete: %s" % order)

print("== Palletizer: Clear Pallet (par. 6.2.1.7, 8.15)")
s = pal()
s.run(20, iq_xRqClearPallet=True, I_xCleanPalletZoneNotCompleted=True)
ok(s.v["Q_ALRM_ClearPallet"] and s.v["iq_xMcMovementsInhibit"], "allarme Clear Pallet + inibizione ciclo")
s.run(20, I_xAlarmReset=True)
ok(not s.v["PQ_HW_xClearPallet"], "nessun Clear Pallet finche' pallet e casse non sono rimossi")
s.run(20, I_xAlarmReset=False, I_xCleanPalletZoneNotCompleted=False)
s.run(10, I_xAlarmReset=True)
n, _ = pulses(s, "PQ_HW_xClearPallet", 300, I_xAlarmReset=False)
ok(n == 1 and not s.v["iq_xRqClearPallet"], "Clear Pallet inviato una volta e richiesta resettata")

# ------------------------------------------------------------------ etichetta pallet
print("== Etichetta pallet Modo 1 (par. 6.2.2.6, 8.13)")
for pf, sdf, light in [(True, True, "PQ_HW_xLightGreen"), (True, False, "PQ_HW_xLightRed"), (False, True, "PQ_HW_xLightOrange")]:
    s = AOISim(FP.S, {})
    s.v.update(I_DurationLight=10000, I_DelayWindowDataValid=600000, I_DelayTimingFault=1000, I_DelayFaultStuckHigh=3000,
               I_xEnable=True)
    s.run(20)
    s.run(10, I_xPalletCompleteSent=True)
    s.run(10, I_xPalletCompleteSent=False, I_xFlashClock=True)
    flashing = s.v["PQ_HW_xLightGreen"] and s.v["Q_xLabelPending"]
    s.run(20, PI_HW_xLabelPassFailResult=pf, PI_HW_xLabelSerializationDataFailure=sdf)
    s.run(10, PI_HW_xLabelDataValid=True)
    s.run(50, PI_HW_xLabelDataValid=False, PI_HW_xLabelPassFailResult=False, PI_HW_xLabelSerializationDataFailure=False,
          I_xFlashClock=False)
    on = s.v[light]
    s.run(10100)
    ok(flashing and on and not s.v[light] and not s.v["Q_xLabelPending"],
       "PF=%d SDF=%d -> %s per 10 s (verde lampeggiante in attesa)" % (pf, sdf, light[10:]))

print("\n%d prove fallite" % len(FAIL))
