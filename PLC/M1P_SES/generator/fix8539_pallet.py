# -*- coding: utf-8 -*-
"""PLC 8539 (K0600) - correzione software visione, FASE 2: pallettizzatore (specifica pallet v2.0).

Estende fix8539_case.py (fase 1): riscrive VisionSystem_CamRobot e VisionSystem_Palletizer, aggiunge
VisionSystem_PalletLabel e VisionSystem_PalletID, rifa' la routine VisionSystem_Pallet e collega i punti
della macchina (sequenza robot, lettore RFID, registro pallet).

Uso: python fix8539_pallet.py <progetto_originale.L5X> <progetto_modificato.L5X>
"""
import sys

import fix8539_case as F
from l5xgen import AOI

REF_P = "Rif. SRL-BP-IDAP-M1P-PALLET-OEM-INTERFACE-SPEC v2.0"
REV = "V02: 02-12-2026 - "


def filters(a, names):
    for n in names:
        a.loc(n, "InputFilter", "")


# =====================================================================================================
# AOI 1 - VisionSystem_CamRobot : Pallet Infeed Vision System (PIVS) - cassa in presa robot
# =====================================================================================================
V = AOI("VisionSystem_CamRobot",
        "Pallet Infeed Vision System (PIVS): trigger con robot in posizione di controllo, Data Valid, Pass/Fail Result, "
        "Station Ready. Esito su OUT_Pal.xPosProd1CheckOK/NoOK letto dalla sequenza robot. " + REF_P)
V.inp("PI_HW_xCamDataValid", "BOOL", "Physical Input - DATA VALID (Pallet Infeed Vision System)")
V.inp("PI_HW_xCamPassFailResult", "BOOL", "Physical Input - PASS/FAIL RESULT (Pallet Infeed Vision System)")
V.inp("I_DelayPhysicalTrigger", "DINT", "TON delay physical signal \"Trigger Camera\" (Trigger Delay Preset) [ms]")
V.inp("I_DurationPhysicalTrigger", "DINT", "TOFF duration physical signal \"Trigger Camera\" (100) [ms]")
V.inp("I_DelayTimeoutDataValid", "DINT", "TON Data Valid Window Pallet Infeed Vision System [ms]")
V.inp("I_DelayFaultStuckHigh", "DINT", "TON signal stuck high (Fail Safe) [ms]")
V.inp("I_xCameraEnable", "BOOL", "Cam Enable (Pallet Mode 1..4)")
V.inp("I_xCameraWorking", "BOOL", "Cam Working: physical input STATION READY")
V.inp("I_xCameraRqTrigger", "BOOL", "Robot in posizione di controllo con la cassa: richiesta foto")
V.inp("I_xPalletBuildInProgress", "BOOL", "Pallet in costruzione")
V.inp("I_xFirstScan", "BOOL", "First scan")
V.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
V.io("iq_xInspectionGood", "BOOL", "Esito ispezione buono (letto dal robot, resettato dal robot)")
V.io("iq_xInspectionBad", "BOOL", "Esito ispezione KO o Data Valid mancante: cassa allo scarto (resettato dal robot)")
V.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet (Station Ready drop)")
V.io("iq_xResetCameraRq", "BOOL", "Rq Reset Camera")
V.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
V.out("PQ_HW_xCamTrigger", "BOOL", "Physical Output - PALLET INFEED VISION SYSTEM TRIGGER")
V.out("Q_xCameraEnabled", "BOOL", "Camera Enabled")
V.out("Q_xCamElaborationInProgress", "BOOL", "Camera inspection In Progress")
V.out("Q_xCaseInspected", "BOOL", "Pulse: result received from SES (good or bad) -> Case Picked (par. 8.2-8.4)")
V.out("Q_ALRM_StationNotReady", "BOOL", "ALRM: Pallet Infeed Vision System Station Not Ready")
V.out("Q_WRNG_CamTimingFault", "BOOL", "WRNG: Pallet Infeed Vision System Timing Fault")
V.out("Q_ALRM_CamPassFailStuckHigh", "BOOL", "ALRM: Pallet Infeed Vision System Result Stuck High")
V.out("Q_ALRM_CamDataValidStuckHigh", "BOOL", "ALRM: Pallet Infeed Vision System Timing Fault Stuck High")
V.out("Q_ALRM_CamDataValidUnexpected", "BOOL", "ALRM: \"Data Valid\" unexpected")
V.loc("i_StepInspection", "DINT", "Sequence step: 0 idle, 1 wait Data Valid, 2 wait signals low")
V.loc("Impulsi", "BOOL", "", 32)
for n in ["xRqTriggerMem", "xPassFailSeen", "xAlmTimingFault", "xAlmPassFailStuckHigh", "xAlmDataValidStuckHigh", "xAlmDataValidUnexpected"]:
    V.loc(n, "BOOL", "")
filters(V, ["TON_DelayPhysicalTrigger", "TOFF_PhysicalTrigger", "TON_TimeoutDataValid", "TON_StuckHighDataValid",
            "TON_StuckHighPassFail"])
R = V.rung
R("NOP();", REV + REF_P + " - par. 6.2.2.1-3, 6.4.1, 8.5, 8.14")
R("OTU(Q_xCaseInspected);", "Reset uscita impulsiva")
R("XIC(I_xCameraEnable)XIO(I_xCameraWorking)[OTE(Q_ALRM_StationNotReady) ,OTL(iq_xPhaseStopRequest) ];",
  "Camera non pronta: \"Station Ready\" basso, macchina ferma (par. 6.2.2.3)")
R("XIC(I_xCameraEnable)XIO(I_xCameraWorking)ONS(Impulsi[0])XIO(I_xFirstScan)XIC(I_xPalletBuildInProgress)OTL(iq_xRqClearPallet);",
  "Caduta \"Station Ready\" a pallet in costruzione -> Clear Pallet (par. 8.14)")
R("XIC(iq_xResetCameraRq)[MOVE(0,i_StepInspection) ,OTU(xRqTriggerMem) ,OTU(iq_xResetCameraRq) ];", "Rq Reset Camera")
R("XIC(I_xCameraRqTrigger)ONS(Impulsi[1])XIC(I_xCameraEnable)[OTL(xRqTriggerMem) ,OTU(iq_xInspectionGood) ,OTU(iq_xInspectionBad) ];",
  "Richiesta foto dal robot (fronte)")
R("XIC(xRqTriggerMem)EQ(i_StepInspection,0)XIC(I_xCameraEnable)OTE(TON_DelayPhysicalTrigger.I_xSensor);", "Trigger Delay Preset")
R("InputFilter(TON_DelayPhysicalTrigger,I_DelayPhysicalTrigger,0);")
R("XIC(TON_DelayPhysicalTrigger.Q_xSensor)ONS(Impulsi[2])[OTE(TOFF_PhysicalTrigger.I_xSensor) ,OTU(xRqTriggerMem) "
  ",MOVE(1,i_StepInspection) ];")
R("InputFilter(TOFF_PhysicalTrigger,0,I_DurationPhysicalTrigger);")
R("XIC(TOFF_PhysicalTrigger.Q_xSensor)OTE(PQ_HW_xCamTrigger);", "Physical Output - TRIGGER (par. 6.4.1)")
R("XIC(I_xCameraEnable)XIC(PI_HW_xCamDataValid)ONS(Impulsi[5])NE(i_StepInspection,1)XIO(I_xFirstScan)"
  "[OTL(xAlmDataValidUnexpected) ,OTL(iq_xPhaseStopRequest) ];", "Camera segnale \"Data Valid\" inaspettato")
R("EQ(i_StepInspection,1)XIC(PI_HW_xCamDataValid)[OTU(xPassFailSeen) ,MOVE(2,i_StepInspection) ];",
  "STEP 1: fronte di salita di \"Data Valid\" (par. 6.2.2.1-2)")
R("EQ(i_StepInspection,2)XIC(PI_HW_xCamPassFailResult)OTL(xPassFailSeen);", "STEP 2: Pass/Fail raccolto per tutta la durata di \"Data Valid\"")
R("EQ(i_StepInspection,2)XIO(PI_HW_xCamDataValid)XIO(PQ_HW_xCamTrigger)[XIC(xPassFailSeen) OTL(iq_xInspectionGood) "
  ",XIO(xPassFailSeen) OTL(iq_xInspectionBad) ,OTL(Q_xCaseInspected) ,MOVE(0,i_StepInspection) ];",
  "Esito alla fine di \"Data Valid\": la cassa e' ispezionata (buona o KO) -> Case Picked verso il SES")
R("XIC(I_xCameraEnable)EQ(i_StepInspection,1)XIO(PI_HW_xCamDataValid)OTE(TON_TimeoutDataValid.I_xSensor);",
  "Data Valid mancante: warning e scarto, nessun arresto (par. 8.5)")
R("InputFilter(TON_TimeoutDataValid,I_DelayTimeoutDataValid,0);")
R("XIC(TON_TimeoutDataValid.Q_xSensor)ONS(Impulsi[4])[OTL(xAlmTimingFault) ,OTL(iq_xInspectionBad) ,MOVE(0,i_StepInspection) ];")
R("XIC(PI_HW_xCamDataValid)OTE(TON_StuckHighDataValid.I_xSensor);", "Fail Safe: segnali bloccati alti (par. 8.14)")
R("InputFilter(TON_StuckHighDataValid,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCamPassFailResult)OTE(TON_StuckHighPassFail.I_xSensor);")
R("InputFilter(TON_StuckHighPassFail,I_DelayFaultStuckHigh,0);")
R("XIC(I_xCameraEnable)[XIC(TON_StuckHighDataValid.Q_xSensor) OTL(xAlmDataValidStuckHigh) ,XIC(TON_StuckHighPassFail.Q_xSensor) "
  "OTL(xAlmPassFailStuckHigh) ];", "La cassa in ispezione va allo scarto e la macchina si ferma")
R("[XIC(xAlmDataValidStuckHigh) ,XIC(xAlmPassFailStuckHigh) ][OTL(iq_xPhaseStopRequest) ,NE(i_StepInspection,0) "
  "[OTL(iq_xInspectionBad) ,MOVE(0,i_StepInspection) ] ];")
R("XIC(I_xAlarmReset)[OTU(xAlmTimingFault) ,XIO(TON_StuckHighDataValid.Q_xSensor) OTU(xAlmDataValidStuckHigh) "
  ",XIO(TON_StuckHighPassFail.Q_xSensor) OTU(xAlmPassFailStuckHigh) ,XIO(PI_HW_xCamDataValid) OTU(xAlmDataValidUnexpected) ];",
  "Reset allarmi")
R("[XIC(xAlmTimingFault) OTE(Q_WRNG_CamTimingFault) ,XIC(xAlmPassFailStuckHigh) OTE(Q_ALRM_CamPassFailStuckHigh) "
  ",XIC(xAlmDataValidStuckHigh) OTE(Q_ALRM_CamDataValidStuckHigh) ,XIC(xAlmDataValidUnexpected) OTE(Q_ALRM_CamDataValidUnexpected) ];",
  "Uscite allarmi e warning")
R("XIC(I_xCameraEnable)OTE(Q_xCameraEnabled);", "Camera abilitata")
R("[NE(i_StepInspection,0) ,XIC(xRqTriggerMem) ]OTE(Q_xCamElaborationInProgress);", "Ispezione in corso")
R("[[XIO(I_xCameraEnable) ,XIC(I_xFirstScan) ] OTL(iq_xResetCameraRq) ,XIO(I_xCameraEnable) [OTU(iq_xInspectionGood) "
  ",OTU(iq_xInspectionBad) ] ];", "Rq Reset Camera")

# =====================================================================================================
# AOI 2 - VisionSystem_Palletizer : segnali di pallettizzazione + commissioning pallet (Modo 3)
# =====================================================================================================
B = AOI("VisionSystem_Palletizer",
        "Segnali verso il SES: Case Picked, Case On Pallet, Case Released, Case Dropped, Partial Pallet Complete, "
        "Pallet Complete, Clear Pallet. Esito commissioning (Pass/Fail, Data Valid, MES Failure - Modo 3). " + REF_P)
B.inp("PI_HW_xCommPassFailResult", "BOOL", "Physical Input - PASS/FAIL RESULT (Commissioned Pallet)")
B.inp("PI_HW_xCommDataValid", "BOOL", "Physical Input - DATA VALID (Commissioned Pallet)")
B.inp("PI_HW_xCommMESFailure", "BOOL", "Physical Input - MES FAILURE (Commissioned Pallet)")
B.inp("I_DurationPulse", "DINT", "TOFF duration signals to SES (100-200) [ms]")
B.inp("I_DelayCaseReleased", "DINT", "Delay \"Case Released\" after \"Case On Pallet\" (20) [ms]")
B.inp("I_DelayTimeoutCommissioning", "DINT", "Pallet Commissioning Window Timeout [ms]")
B.inp("I_DelayFaultStuckHigh", "DINT", "TON signal stuck high (Fail Safe) [ms]")
B.inp("I_xBuildSignalsEnable", "BOOL", "Segnali di pallettizzazione abilitati (Pallet Mode 1 / 3)")
B.inp("I_xCommissioningEnable", "BOOL", "Commissioning via SES abilitato (Pallet Mode 3)")
B.inp("I_xCasePicked", "BOOL", "Cassa presa dal robot nella stazione di prelievo (impulso)")
B.inp("I_xCaseDepositedOnPallet", "BOOL", "Cassa depositata sul pallet (impulso)")
B.inp("I_xCaseReleasedNotOnPallet", "BOOL", "Cassa rilasciata allo scarto / campionamento (impulso)")
B.inp("I_xCaseDropped", "BOOL", "Cassa persa dal robot, non verra' messa sul pallet")
B.inp("I_xRqPartialPallet", "BOOL", "HMI: Partial Pallet (macchina ferma)")
B.inp("I_xRqPalletComplete", "BOOL", "Pallet completo (robot) o HMI Release In Process Pallet")
B.inp("I_xPalletCompleteBlocked", "BOOL", "Pallet Complete non ammesso (etichetta pallet precedente non ancora scansionata)")
B.inp("I_xCleanPalletZoneNotCompleted", "BOOL", "Pallet in lavorazione / casse in area pallettizzatore non ancora rimossi")
B.inp("I_xFirstScan", "BOOL", "First scan (power strike / reboot)")
B.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
B.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
B.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
B.io("iq_xMcMovementsInhibit", "BOOL", "Inhibition machine automatic cycle")
B.out("PQ_HW_xCasePicked", "BOOL", "Physical Output - CASE PICKED")
B.out("PQ_HW_xCaseOnPallet", "BOOL", "Physical Output - CASE ON PALLET")
B.out("PQ_HW_xCaseReleased", "BOOL", "Physical Output - CASE RELEASED")
B.out("PQ_HW_xCaseDropped", "BOOL", "Physical Output - CASE DROPPED")
B.out("PQ_HW_xPartialPalletComplete", "BOOL", "Physical Output - PARTIAL PALLET COMPLETE")
B.out("PQ_HW_xPalletComplete", "BOOL", "Physical Output - PALLET COMPLETE")
B.out("PQ_HW_xClearPallet", "BOOL", "Physical Output - CLEAR PALLET")
B.out("Q_xPalletCompletePending", "BOOL", "Pallet Complete richiesto, non ancora inviato")
B.out("Q_xPalletCompleteSent", "BOOL", "Impulso: Pallet Complete inviato")
B.out("Q_xCommWaitingResult", "BOOL", "In attesa del Data Valid (Commissioned Pallet)")
B.out("Q_xPalletAccepted", "BOOL", "Impulso: pallet commissionato, inventario creato in MES")
B.out("Q_xPalletRejected", "BOOL", "Impulso: pallet da scartare")
B.out("Q_ALRM_CaseDropped", "BOOL", "ALRM: Case Dropped")
B.out("Q_ALRM_ClearPallet", "BOOL", "ALRM: Clear Pallet - remove in-process pallet and cases")
B.out("Q_ALRM_CommTimingFault", "BOOL", "ALRM: Pallet Commissioning Timing Fault")
B.out("Q_WRNG_MESFailure", "BOOL", "WRNG: MES Failure: Communication/Pallet Inventory Creation")
B.out("Q_WRNG_AggregationFailure", "BOOL", "WRNG: Pallet Aggregation failure. Remove inventory from MES")
B.out("Q_ALRM_CommPassFailStuckHigh", "BOOL", "ALRM: Commissioned Pallet System Result Stuck High")
B.out("Q_ALRM_CommDataValidStuckHigh", "BOOL", "ALRM: Commissioned Pallet System Timing Fault Stuck High")
B.out("Q_ALRM_CommMESFailureStuckHigh", "BOOL", "ALRM: Pallet MES Failure Stuck High")
B.out("Q_ALRM_CommDataValidUnexpected", "BOOL", "ALRM: \"Data Valid (Commissioned Pallet)\" unexpected")
B.loc("iPalletCompletePending", "DINT", "Pallet Complete requested and not yet sent")
for n in ["iCasePickedPending", "iReleaseOnPalletPending", "iReleaseNotOnPalletPending", "iCaseDroppedPending"]:
    B.loc(n, "DINT", "Events waiting to be pulsed to SES")
B.loc("xSendNotOnPallet", "BOOL", "Case Released without Case On Pallet being sent")
B.loc("iStepCommissioning", "DINT", "Sequence step commissioning: 0 idle, 1 wait Data Valid, 2 Data Valid high (result collection)")
B.loc("Impulsi", "BOOL", "", 32)
for n in ["xCommPassFailSeen", "xCommMESFailureSeen", "xCaseOnPalletMem", "xPartialPalletMem", "xPalletCompleteAfterPartial", "xClearPalletSending",
          "xAlmCaseDropped", "xAlmCommTimingFault", "xAlmMESFailure", "xAlmAggregationFailure", "xAlmCommPassFailStuckHigh",
          "xAlmCommDataValidStuckHigh", "xAlmCommMESFailureStuckHigh", "xAlmCommDataValidUnexpected"]:
    B.loc(n, "BOOL", "")
filters(B, ["TON_GapPalletComplete", "TON_GapCasePicked", "TON_GapCaseReleased", "TON_GapCaseDropped", "TOFF_CasePicked", "TON_DelayCaseReleased", "TOFF_CaseReleased", "TOFF_CaseDropped", "TOFF_PartialPalletComplete",
            "TOFF_PalletComplete", "TOFF_ClearPallet", "TON_TimeoutCommissioning", "TON_StuckHighCommPassFail",
            "TON_StuckHighCommDataValid", "TON_StuckHighCommMESFailure"])
R = B.rung
R("NOP();", REV + REF_P + " - par. 6.2.1, 6.2.2.7-9, 8.2-8.12, 8.15")
R("[OTU(Q_xPalletCompleteSent) ,OTU(Q_xPalletAccepted) ,OTU(Q_xPalletRejected) ];", "Reset uscite impulsive")
R("XIO(I_xBuildSignalsEnable)[OTU(xCaseOnPalletMem) ,OTU(xSendNotOnPallet) ,MOVE(0,iPalletCompletePending) ,MOVE(0,iCasePickedPending) "
  ",MOVE(0,iReleaseOnPalletPending) ,MOVE(0,iReleaseNotOnPalletPending) ,MOVE(0,iCaseDroppedPending) ,OTU(xPartialPalletMem) "
  ",OTU(xPalletCompleteAfterPartial) ];")
R("XIC(I_xFirstScan)XIC(I_xBuildSignalsEnable)OTL(iq_xRqClearPallet);", "Clear Pallet dopo mancanza rete / reboot")
R("XIC(I_xCasePicked)ONS(Impulsi[0])XIC(I_xBuildSignalsEnable)ADD(iCasePickedPending,1,iCasePickedPending);",
  "Case Picked (par. 6.2.1.1). Eventi in coda: impulsi sempre separati anche se due eventi arrivano ravvicinati")
R("XIO(TOFF_CasePicked.Q_xSensor)OTE(TON_GapCasePicked.I_xSensor);", "Pausa minima fra due impulsi")
R("InputFilter(TON_GapCasePicked,50,0);")
R("GT(iCasePickedPending,0)XIC(TON_GapCasePicked.Q_xSensor)[OTE(TOFF_CasePicked.I_xSensor) ,SUB(iCasePickedPending,1,iCasePickedPending) ];")
R("InputFilter(TOFF_CasePicked,0,I_DurationPulse);")
R("XIC(TOFF_CasePicked.Q_xSensor)OTE(PQ_HW_xCasePicked);", "Physical Output - CASE PICKED")
R("XIC(I_xCaseDepositedOnPallet)ONS(Impulsi[1])XIC(I_xBuildSignalsEnable)ADD(iReleaseOnPalletPending,1,iReleaseOnPalletPending);",
  "Case Released con Case On Pallet (cassa sul pallet) o senza (cassa scartata) - par. 6.2.1.2-3")
R("XIC(I_xCaseReleasedNotOnPallet)ONS(Impulsi[3])XIC(I_xBuildSignalsEnable)ADD(iReleaseNotOnPalletPending,1,iReleaseNotOnPalletPending);")
R("XIO(TOFF_CaseReleased.Q_xSensor)XIO(xCaseOnPalletMem)XIO(xSendNotOnPallet)OTE(TON_GapCaseReleased.I_xSensor);",
  "Pausa minima fra due Case Released")
R("InputFilter(TON_GapCaseReleased,50,0);")
R("XIC(TON_GapCaseReleased.Q_xSensor)GT(iReleaseOnPalletPending,0)[OTL(xCaseOnPalletMem) ,SUB(iReleaseOnPalletPending,1,iReleaseOnPalletPending) ];",
  "Case On Pallet alto 20 ms prima di Case Released e fino alla sua fine")
R("XIC(TON_GapCaseReleased.Q_xSensor)XIO(xCaseOnPalletMem)EQ(iReleaseOnPalletPending,0)GT(iReleaseNotOnPalletPending,0)"
  "[OTL(xSendNotOnPallet) ,SUB(iReleaseNotOnPalletPending,1,iReleaseNotOnPalletPending) ];")
R("XIC(xCaseOnPalletMem)OTE(TON_DelayCaseReleased.I_xSensor);")
R("InputFilter(TON_DelayCaseReleased,I_DelayCaseReleased,0);")
R("[XIC(TON_DelayCaseReleased.Q_xSensor) ONS(Impulsi[2]) ,XIC(xSendNotOnPallet) ONS(Impulsi[21]) ]OTE(TOFF_CaseReleased.I_xSensor);")
R("InputFilter(TOFF_CaseReleased,0,I_DurationPulse);")
R("XIC(TOFF_CaseReleased.Q_xSensor)[OTE(PQ_HW_xCaseReleased) ,OSF(Impulsi[4],Impulsi[5]) ];", "Physical Output - CASE RELEASED")
R("XIC(Impulsi[5])[OTU(xCaseOnPalletMem) ,OTU(xSendNotOnPallet) ];", "Case On Pallet tolto alla fine di Case Released")
R("XIC(xCaseOnPalletMem)OTE(PQ_HW_xCaseOnPallet);", "Physical Output - CASE ON PALLET")
R("XIC(I_xCaseDropped)ONS(Impulsi[20])XIC(I_xBuildSignalsEnable)[ADD(iCaseDroppedPending,1,iCaseDroppedPending) ,OTL(xAlmCaseDropped) "
  ",OTL(iq_xPhaseStopRequest) ];", "Case Dropped: cycle stop, l'operatore rimuove la cassa (par. 8.6)")
R("XIO(TOFF_CaseDropped.Q_xSensor)OTE(TON_GapCaseDropped.I_xSensor);")
R("InputFilter(TON_GapCaseDropped,50,0);")
R("GT(iCaseDroppedPending,0)XIC(TON_GapCaseDropped.Q_xSensor)[OTE(TOFF_CaseDropped.I_xSensor) ,SUB(iCaseDroppedPending,1,iCaseDroppedPending) ];")
R("InputFilter(TOFF_CaseDropped,0,I_DurationPulse);")
R("XIC(TOFF_CaseDropped.Q_xSensor)OTE(PQ_HW_xCaseDropped);", "Physical Output - CASE DROPPED")
R("XIC(I_xRqPartialPallet)ONS(Impulsi[6])XIC(I_xBuildSignalsEnable)OTL(xPartialPalletMem);",
  "Partial Pallet Complete solo da pulsante HMI, poi Pallet Complete (par. 6.2.1.6, 8.10)")
R("XIC(I_xRqPalletComplete)ONS(Impulsi[7])XIC(I_xBuildSignalsEnable)ADD(iPalletCompletePending,1,iPalletCompletePending);",
  "Pallet Complete in coda (contatore: due richieste ravvicinate non si perdono)")
R("XIO(TOFF_PartialPalletComplete.Q_xSensor)XIO(TOFF_PalletComplete.Q_xSensor)OTE(TON_GapPalletComplete.I_xSensor);",
  "Pausa minima fra Partial Pallet Complete e Pallet Complete")
R("InputFilter(TON_GapPalletComplete,50,0);")
R("XIC(xPartialPalletMem)XIO(I_xPalletCompleteBlocked)XIO(Q_xCommWaitingResult)XIC(TON_GapPalletComplete.Q_xSensor)[OTE(TOFF_PartialPalletComplete.I_xSensor) ,OTU(xPartialPalletMem) "
  ",OTL(xPalletCompleteAfterPartial) ];")
R("InputFilter(TOFF_PartialPalletComplete,0,I_DurationPulse);")
R("XIC(TOFF_PartialPalletComplete.Q_xSensor)OTE(PQ_HW_xPartialPalletComplete);",
  "Physical Output - PARTIAL PALLET COMPLETE")
R("XIC(xPalletCompleteAfterPartial)XIO(TOFF_PartialPalletComplete.Q_xSensor)XIO(TOFF_PartialPalletComplete.I_xSensor)"
  "[ADD(iPalletCompletePending,1,iPalletCompletePending) ,OTU(xPalletCompleteAfterPartial) ];")
R("GT(iPalletCompletePending,0)XIO(I_xPalletCompleteBlocked)XIO(Q_xCommWaitingResult)XIO(xPalletCompleteAfterPartial)"
  "XIC(TON_GapPalletComplete.Q_xSensor)[OTE(TOFF_PalletComplete.I_xSensor) "
  ",SUB(iPalletCompletePending,1,iPalletCompletePending) ,OTL(Q_xPalletCompleteSent) ];",
  "Pallet Complete solo dopo il Data Valid del pallet precedente (par. 6.2.1.5)")
R("InputFilter(TOFF_PalletComplete,0,I_DurationPulse);")
R("XIC(TOFF_PalletComplete.Q_xSensor)OTE(PQ_HW_xPalletComplete);", "Physical Output - PALLET COMPLETE")
R("[GT(iPalletCompletePending,0) ,XIC(xPartialPalletMem) ,XIC(xPalletCompleteAfterPartial) ]OTE(Q_xPalletCompletePending);")
R("NOP();", "*** COMMISSIONING PALLET (Pallet Mode 3): tabella 6.2.2.9 ***")
R("[XIC(I_xFirstScan) ,XIO(I_xCommissioningEnable) ]MOVE(0,iStepCommissioning);")
R("XIC(I_xCommissioningEnable)XIC(PI_HW_xCommDataValid)ONS(Impulsi[9])NE(iStepCommissioning,1)XIO(I_xFirstScan)"
  "[OTL(xAlmCommDataValidUnexpected) ,OTL(iq_xPhaseStopRequest) ];", "\"Data Valid (Commissioned Pallet)\" inatteso")
R("EQ(iStepCommissioning,0)XIC(I_xCommissioningEnable)XIC(Q_xPalletCompleteSent)MOVE(1,iStepCommissioning);",
  "Pallet Complete inviato: attesa esito commissioning")
R("EQ(iStepCommissioning,1)XIC(PI_HW_xCommDataValid)[OTU(xCommPassFailSeen) ,OTU(xCommMESFailureSeen) ,MOVE(2,iStepCommissioning) ];",
  "Fronte di salita di \"Data Valid (Commissioned Pallet)\"")
R("EQ(iStepCommissioning,2)[XIC(PI_HW_xCommPassFailResult) OTL(xCommPassFailSeen) ,XIC(PI_HW_xCommMESFailure) OTL(xCommMESFailureSeen) ];",
  "Pass/Fail e MES Failure raccolti per tutta la durata di \"Data Valid\"")
R("EQ(iStepCommissioning,2)XIO(PI_HW_xCommDataValid)[XIC(xCommPassFailSeen) XIO(xCommMESFailureSeen) "
  "OTL(Q_xPalletAccepted) ,XIC(xCommPassFailSeen) XIC(xCommMESFailureSeen) OTL(Q_xPalletRejected) "
  ",XIO(xCommPassFailSeen) XIC(xCommMESFailureSeen) [OTL(Q_xPalletRejected) ,OTL(xAlmMESFailure) ,OTL(iq_xRqClearPallet) ] "
  ",XIO(xCommPassFailSeen) XIO(xCommMESFailureSeen) [OTL(Q_xPalletRejected) ,OTL(xAlmAggregationFailure) ] "
  ",MOVE(0,iStepCommissioning) ];",
  "PF alto/MES basso = pallet accettato; PF basso/MES alto = scarto + warning MES + Clear Pallet (par. 8.15); "
  "PF basso/MES basso = scarto + warning aggregazione; PF alto/MES alto = scarto")
R("EQ(iStepCommissioning,1)XIO(PI_HW_xCommDataValid)OTE(TON_TimeoutCommissioning.I_xSensor);",
  "Pallet Commissioning Timing Fault: scarto pallet e arresto (par. 8.12)")
R("InputFilter(TON_TimeoutCommissioning,I_DelayTimeoutCommissioning,0);")
R("XIC(TON_TimeoutCommissioning.Q_xSensor)ONS(Impulsi[11])[OTL(xAlmCommTimingFault) ,OTL(Q_xPalletRejected) "
  ",OTL(iq_xPhaseStopRequest) ,MOVE(0,iStepCommissioning) ];")
R("NE(iStepCommissioning,0)OTE(Q_xCommWaitingResult);", "In attesa dell'esito (anche mentre Data Valid e' alto): blocca il Pallet Complete successivo")
R("XIC(PI_HW_xCommPassFailResult)OTE(TON_StuckHighCommPassFail.I_xSensor);", "Fail Safe: segnali bloccati alti (par. 8.14)")
R("InputFilter(TON_StuckHighCommPassFail,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCommDataValid)OTE(TON_StuckHighCommDataValid.I_xSensor);")
R("InputFilter(TON_StuckHighCommDataValid,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCommMESFailure)OTE(TON_StuckHighCommMESFailure.I_xSensor);")
R("InputFilter(TON_StuckHighCommMESFailure,I_DelayFaultStuckHigh,0);")
R("XIC(I_xCommissioningEnable)[XIC(TON_StuckHighCommPassFail.Q_xSensor) OTL(xAlmCommPassFailStuckHigh) "
  ",XIC(TON_StuckHighCommDataValid.Q_xSensor) OTL(xAlmCommDataValidStuckHigh) ,XIC(TON_StuckHighCommMESFailure.Q_xSensor) "
  "OTL(xAlmCommMESFailureStuckHigh) ];")
R("[XIC(xAlmCommPassFailStuckHigh) ,XIC(xAlmCommDataValidStuckHigh) ,XIC(xAlmCommMESFailureStuckHigh) ]OTL(iq_xPhaseStopRequest);")
R("NOP();", "*** CLEAR PALLET (par. 6.2.1.7, 8.15) ***")
R("XIC(iq_xRqClearPallet)[OTE(Q_ALRM_ClearPallet) ,OTL(iq_xMcMovementsInhibit) ];",
  "Il segnale parte quando pallet e casse sono stati rimossi e l'operatore resetta l'allarme")
R("XIC(iq_xRqClearPallet)XIO(I_xCleanPalletZoneNotCompleted)XIC(I_xAlarmReset)XIO(xClearPalletSending)"
  "[OTL(xClearPalletSending) ,OTE(TOFF_ClearPallet.I_xSensor) ];")
R("InputFilter(TOFF_ClearPallet,0,I_DurationPulse);")
R("XIC(TOFF_ClearPallet.Q_xSensor)OTE(PQ_HW_xClearPallet);", "Physical Output - CLEAR PALLET")
R("XIC(xClearPalletSending)XIO(TOFF_ClearPallet.Q_xSensor)XIO(TOFF_ClearPallet.I_xSensor)[OTU(xClearPalletSending) "
  ",OTU(iq_xRqClearPallet) ,MOVE(0,iPalletCompletePending) ,OTU(xPartialPalletMem) ,OTU(xPalletCompleteAfterPartial) ];")
R("XIO(I_xBuildSignalsEnable)XIO(I_xCommissioningEnable)OTU(iq_xRqClearPallet);")
R("XIC(I_xAlarmReset)[OTU(xAlmCaseDropped) ,OTU(xAlmCommTimingFault) ,OTU(xAlmMESFailure) ,OTU(xAlmAggregationFailure) "
  ",XIO(TON_StuckHighCommPassFail.Q_xSensor) OTU(xAlmCommPassFailStuckHigh) ,XIO(TON_StuckHighCommDataValid.Q_xSensor) "
  "OTU(xAlmCommDataValidStuckHigh) ,XIO(TON_StuckHighCommMESFailure.Q_xSensor) OTU(xAlmCommMESFailureStuckHigh) "
  ",XIO(PI_HW_xCommDataValid) OTU(xAlmCommDataValidUnexpected) ];", "Reset allarmi")
R("[XIC(xAlmCaseDropped) OTE(Q_ALRM_CaseDropped) ,XIC(xAlmCommTimingFault) OTE(Q_ALRM_CommTimingFault) ,XIC(xAlmMESFailure) "
  "OTE(Q_WRNG_MESFailure) ,XIC(xAlmAggregationFailure) OTE(Q_WRNG_AggregationFailure) ,XIC(xAlmCommPassFailStuckHigh) "
  "OTE(Q_ALRM_CommPassFailStuckHigh) ,XIC(xAlmCommDataValidStuckHigh) OTE(Q_ALRM_CommDataValidStuckHigh) "
  ",XIC(xAlmCommMESFailureStuckHigh) OTE(Q_ALRM_CommMESFailureStuckHigh) ,XIC(xAlmCommDataValidUnexpected) "
  "OTE(Q_ALRM_CommDataValidUnexpected) ];", "Uscite allarmi e warning")

# =====================================================================================================
# AOI 3 - VisionSystem_PalletLabel : etichetta pallet con scanner manuale + stacklight (Pallet Mode 1)
# =====================================================================================================
S = AOI("VisionSystem_PalletLabel",
        "Pallet Label Vision System (scanner manuale): Pass/Fail Result, Data Valid, Serialization Data Failure "
        "(tabella 6.2.2.6) e stacklight verde/arancio/rosso (par. 8.13). " + REF_P)
S.inp("PI_HW_xLabelPassFailResult", "BOOL", "Physical Input - PASS/FAIL RESULT (Pallet Label Vision System)")
S.inp("PI_HW_xLabelDataValid", "BOOL", "Physical Input - DATA VALID (Pallet Label Vision System)")
S.inp("PI_HW_xLabelSerializationDataFailure", "BOOL", "Physical Input - SERIALIZATION DATA FAILURE (Pallet Label Vision System)")
S.inp("I_DurationLight", "DINT", "Durata luce esito stacklight (10000) [ms]")
S.inp("I_DelayWindowDataValid", "DINT", "Pallet Label Vision System Window Timeout [ms]")
S.inp("I_DelayTimingFault", "DINT", "Pass/Fail o SDF ricevuti senza Data Valid [ms]")
S.inp("I_DelayFaultStuckHigh", "DINT", "TON signal stuck high (Fail Safe) [ms]")
S.inp("I_xEnable", "BOOL", "Etichetta pallet abilitata (Pallet Mode 1)")
S.inp("I_xPalletCompleteSent", "BOOL", "Impulso Pallet Complete inviato: etichetta in attesa di scansione")
S.inp("I_xFlashClock", "BOOL", "Clock per verde lampeggiante")
S.inp("I_xFirstScan", "BOOL", "First scan")
S.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
S.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
S.out("PQ_HW_xLightGreen", "BOOL", "Physical Output - PALLET LABEL STACKLIGHT GREEN")
S.out("PQ_HW_xLightOrange", "BOOL", "Physical Output - PALLET LABEL STACKLIGHT ORANGE")
S.out("PQ_HW_xLightRed", "BOOL", "Physical Output - PALLET LABEL STACKLIGHT RED")
S.out("Q_xLabelPending", "BOOL", "Etichetta pallet in attesa di scansione")
S.out("Q_xLabelGood", "BOOL", "Impulso: Good Pallet Label")
S.out("Q_xLabelBad", "BOOL", "Impulso: Pallet Label - Inspection Failed")
S.out("Q_xLabelSerializationFailure", "BOOL", "Impulso: Pallet Label - Serialization Data Failure")
S.out("Q_MSG_WaitingScan", "BOOL", "MSG: Pallet Label waiting to be scanned")
S.out("Q_MSG_GoodLabel", "BOOL", "MSG: Good Pallet Label")
S.out("Q_MSG_InspectionFailed", "BOOL", "MSG: Pallet Label - Inspection Failed")
S.out("Q_MSG_SerializationFailure", "BOOL", "MSG: Pallet Label - Serialization Data Failure")
S.out("Q_WRNG_WindowTimeout", "BOOL", "WRNG: Pallet Label not scanned within the window")
S.out("Q_ALRM_TimingFault", "BOOL", "ALRM: Pallet Label Vision System Timing Fault")
S.out("Q_ALRM_PassFailStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Result Stuck High")
S.out("Q_ALRM_DataValidStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Timing Fault Stuck High")
S.out("Q_ALRM_SerializationStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Serialization Data Failure Stuck High")
S.loc("Impulsi", "BOOL", "", 32)
for n in ["xPassFailSeen", "xSerializationSeen", "xAlmWindowTimeout", "xAlmTimingFault", "xAlmPassFailStuckHigh",
          "xAlmDataValidStuckHigh", "xAlmSerializationStuckHigh", "xGreenRq", "xOrangeRq", "xRedRq", "xLastGreen", "xLastOrange",
          "xLastRed"]:
    S.loc(n, "BOOL", "")
filters(S, ["TOFF_LightGreen", "TOFF_LightOrange", "TOFF_LightRed", "TON_WindowDataValid", "TON_TimingFault",
            "TON_StuckHighPassFail", "TON_StuckHighDataValid", "TON_StuckHighSerialization"])
R = S.rung
R("NOP();", REV + REF_P + " - par. 6.2.2.4-6, 8.13")
R("[OTU(Q_xLabelGood) ,OTU(Q_xLabelBad) ,OTU(Q_xLabelSerializationFailure) ,OTU(xGreenRq) ,OTU(xOrangeRq) ,OTU(xRedRq) ];",
  "Reset uscite impulsive")
R("[XIC(I_xFirstScan) ,XIO(I_xEnable) ][OTU(Q_xLabelPending) ,OTU(xPassFailSeen) ,OTU(xSerializationSeen) ];")
R("XIC(I_xEnable)XIC(I_xPalletCompleteSent)OTL(Q_xLabelPending);",
  "Pallet Complete: verde lampeggiante fino alla scansione dell'etichetta (par. 8.13.2)")
R("XIC(I_xEnable)[XIC(PI_HW_xLabelPassFailResult) ONS(Impulsi[5]) OTL(xPassFailSeen) ,XIC(PI_HW_xLabelSerializationDataFailure) "
  "ONS(Impulsi[6]) OTL(xSerializationSeen) ];", "Pass/Fail e SDF memorizzati sul fronte di salita (la coda dell'impulso dopo il Data Valid non conta)")
R("XIC(PI_HW_xLabelDataValid)OSF(Impulsi[0],Impulsi[1]);", "Esito alla fine di \"Data Valid\" (Pass/Fail e SDF raccolti finche' Data Valid e' alto)")
R("XIC(I_xEnable)XIC(Impulsi[1])[XIC(xPassFailSeen) XIC(xSerializationSeen) [OTL(Q_xLabelGood) "
  ",OTL(xGreenRq) ,OTL(xLastGreen) ,OTU(xLastOrange) ,OTU(xLastRed) ] ,XIC(xPassFailSeen) XIO(xSerializationSeen) "
  "[OTL(Q_xLabelSerializationFailure) ,OTL(xRedRq) ,OTU(xLastGreen) ,OTU(xLastOrange) ,OTL(xLastRed) ] ,XIO(xPassFailSeen) "
  "[OTL(Q_xLabelBad) ,OTL(xOrangeRq) ,OTU(xLastGreen) ,OTL(xLastOrange) ,OTU(xLastRed) ] ,OTU(Q_xLabelPending) ,OTU(xPassFailSeen) ,OTU(xSerializationSeen) ];",
  "Tabella 6.2.2.6: PF alto + SDF alto = verde; PF alto + SDF basso = rosso; PF basso = arancio")
R("XIC(xGreenRq)OTE(TOFF_LightGreen.I_xSensor);", "Luci esito per I_DurationLight")
R("InputFilter(TOFF_LightGreen,0,I_DurationLight);")
R("XIC(xOrangeRq)OTE(TOFF_LightOrange.I_xSensor);")
R("InputFilter(TOFF_LightOrange,0,I_DurationLight);")
R("XIC(xRedRq)OTE(TOFF_LightRed.I_xSensor);")
R("InputFilter(TOFF_LightRed,0,I_DurationLight);")
R("[XIC(TOFF_LightGreen.Q_xSensor) XIC(xLastGreen) XIO(Q_xLabelPending) ,XIC(Q_xLabelPending) XIC(I_xFlashClock) ]"
  "OTE(PQ_HW_xLightGreen);", "Stacklight (par. 8.13.1): resta accesa solo la luce dell'ultimo esito")
R("[XIC(TOFF_LightOrange.Q_xSensor) XIC(xLastOrange) XIO(Q_xLabelPending) OTE(PQ_HW_xLightOrange) ,XIC(TOFF_LightRed.Q_xSensor) "
  "XIC(xLastRed) XIO(Q_xLabelPending) OTE(PQ_HW_xLightRed) ];")
R("XIC(I_xEnable)[XIC(xPassFailSeen) ,XIC(xSerializationSeen) ]XIO(PI_HW_xLabelDataValid)OTE(TON_TimingFault.I_xSensor);",
  "Pass/Fail o SDF ricevuti senza Data Valid: Pallet Label Vision System Timing Fault")
R("InputFilter(TON_TimingFault,I_DelayTimingFault,0);")
R("XIC(TON_TimingFault.Q_xSensor)[OTL(xAlmTimingFault) ,OTL(iq_xPhaseStopRequest) ,OTU(xPassFailSeen) ,OTU(xSerializationSeen) ];")
R("XIC(Q_xLabelPending)OTE(TON_WindowDataValid.I_xSensor);", "Finestra di scansione scaduta (par. 6.2.2.5)")
R("InputFilter(TON_WindowDataValid,I_DelayWindowDataValid,0);")
R("XIC(TON_WindowDataValid.Q_xSensor)[OTL(xAlmWindowTimeout) ,OTU(Q_xLabelPending) ];")
R("XIC(PI_HW_xLabelPassFailResult)OTE(TON_StuckHighPassFail.I_xSensor);", "Fail Safe: segnali bloccati alti (par. 8.14)")
R("InputFilter(TON_StuckHighPassFail,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xLabelDataValid)OTE(TON_StuckHighDataValid.I_xSensor);")
R("InputFilter(TON_StuckHighDataValid,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xLabelSerializationDataFailure)OTE(TON_StuckHighSerialization.I_xSensor);")
R("InputFilter(TON_StuckHighSerialization,I_DelayFaultStuckHigh,0);")
R("XIC(I_xEnable)[XIC(TON_StuckHighPassFail.Q_xSensor) OTL(xAlmPassFailStuckHigh) ,XIC(TON_StuckHighDataValid.Q_xSensor) "
  "OTL(xAlmDataValidStuckHigh) ,XIC(TON_StuckHighSerialization.Q_xSensor) OTL(xAlmSerializationStuckHigh) ];")
R("[XIC(xAlmPassFailStuckHigh) ,XIC(xAlmDataValidStuckHigh) ,XIC(xAlmSerializationStuckHigh) ]OTL(iq_xPhaseStopRequest);")
R("XIC(I_xAlarmReset)[OTU(xAlmWindowTimeout) ,OTU(xAlmTimingFault) ,XIO(TON_StuckHighPassFail.Q_xSensor) "
  "OTU(xAlmPassFailStuckHigh) ,XIO(TON_StuckHighDataValid.Q_xSensor) OTU(xAlmDataValidStuckHigh) "
  ",XIO(TON_StuckHighSerialization.Q_xSensor) OTU(xAlmSerializationStuckHigh) ];", "Reset allarmi")
R("[XIC(Q_xLabelPending) OTE(Q_MSG_WaitingScan) ,XIC(PQ_HW_xLightGreen) XIO(Q_xLabelPending) OTE(Q_MSG_GoodLabel) "
  ",XIC(PQ_HW_xLightOrange) OTE(Q_MSG_InspectionFailed) ,XIC(PQ_HW_xLightRed) OTE(Q_MSG_SerializationFailure) "
  ",XIC(xAlmWindowTimeout) OTE(Q_WRNG_WindowTimeout) ,XIC(xAlmTimingFault) OTE(Q_ALRM_TimingFault) "
  ",XIC(xAlmPassFailStuckHigh) OTE(Q_ALRM_PassFailStuckHigh) ,XIC(xAlmDataValidStuckHigh) OTE(Q_ALRM_DataValidStuckHigh) "
  ",XIC(xAlmSerializationStuckHigh) OTE(Q_ALRM_SerializationStuckHigh) ];", "Messaggi, warning e allarmi")

# =====================================================================================================
# AOI 4 - VisionSystem_PalletID : Pallet Ready, eco OPC LU1/LU2, heartbeat HB1/HB2 (Pallet Mode 3 / 4)
# =====================================================================================================
D = AOI("VisionSystem_PalletID",
        "Pallet ID: dopo la lettura RFID (PAL_OEM.Pallet_LC_LU1 scritto dalla routine RFID) invia Pallet Ready, attende "
        "l'eco PAL_OEM.Pallet_LC_LU2 e confronta. Heartbeat HB1 (PLC) / HB2 (eco SES). " + REF_P + " par. 6.2.1.8, 6.3, 8.8")
D.inp("I_DelayPalletReady", "DINT", "Ritardo Pallet Ready dopo la lettura RFID [ms]")
D.inp("I_DurationPalletReady", "DINT", "TOFF duration physical signal \"Pallet Ready\" (100-200) [ms]")
D.inp("I_DelayWindowPalletReady", "DINT", "Pallet Ready Window: attesa eco LU2 [ms]")
D.inp("I_HeartbeatPeriod", "DINT", "Periodo heartbeat HB1 [ms]")
D.inp("I_DelayTimeoutHeartbeat", "DINT", "Timeout eco HB2 (2000) [ms]")
D.inp("I_xEnable", "BOOL", "Pallet ID abilitato (Pallet Mode 3 / 4)")
D.inp("I_xRFIDReadOK", "BOOL", "Lettura RFID riuscita, Pallet ID scritto in PAL_OEM.Pallet_LC_LU1")
D.inp("I_xRFIDReadFailed", "BOOL", "Lettura RFID fallita")
D.inp("I_xFirstScan", "BOOL", "First scan")
D.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
D.io("iq_PalOEM", "UDT_PAL_OEM", "Tag OPC PAL_OEM scambiati con il SES")
D.io("iq_xPalletIDGood", "BOOL", "Pallet ID verificato: si puo' pallettizzare")
D.io("iq_xPalletIDBad", "BOOL", "Pallet ID KO: pallet vuoto da scartare")
D.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
D.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
D.out("PQ_HW_xPalletReady", "BOOL", "Physical Output - PALLET READY")
D.out("Q_xPalletIDCheckInProgress", "BOOL", "Verifica Pallet ID in corso")
D.out("Q_ALRM_HeartbeatTimeout", "BOOL", "ALRM: Pallet Level Machine to SES Heartbeat Timing Fault")
D.out("Q_ALRM_PalletIDMismatch", "BOOL", "ALRM: Pallet ID OPC Mismatch")
D.out("Q_WRNG_PalletIDTimeout", "BOOL", "WRNG: Pallet ID Timeout")
D.loc("iStepPalletID", "DINT", "Sequence step: 0 idle, 1 delay Pallet Ready, 2 wait LU2 echo")
D.loc("Impulsi", "BOOL", "", 32)
for n in ["xAlmHeartbeat", "xAlmMismatch", "xAlmTimeout", "xHeartbeatTick"]:
    D.loc(n, "BOOL", "")
filters(D, ["TON_DelayPalletReady", "TOFF_PalletReady", "TON_WindowPalletReady", "TON_HeartbeatPeriod", "TON_TimeoutHeartbeat"])
R = D.rung
R("NOP();", REV + REF_P + " - par. 6.2.1.8, 6.3, 8.8, 8.15")
R("[XIC(I_xFirstScan) ,XIO(I_xEnable) ]MOVE(0,iStepPalletID);")
R("XIC(I_xRFIDReadOK)ONS(Impulsi[0])XIC(I_xEnable)EQ(iStepPalletID,0)[MOVE(0,iq_PalOEM.Pallet_LC_LU2.LEN) ,OTU(iq_xPalletIDGood) "
  ",OTU(iq_xPalletIDBad) ,MOVE(1,iStepPalletID) ];", "Lettura RFID OK: eco LU2 azzerata, poi Pallet Ready (par. 6.3.2)")
R("XIC(I_xRFIDReadFailed)ONS(Impulsi[1])XIC(I_xEnable)EQ(iStepPalletID,0)[OTL(iq_xPalletIDBad) ,OTL(xAlmTimeout) ];",
  "Lettura RFID fallita: pallet vuoto scartato, nessun Pallet Ready (par. 8.8, 8.15)")
R("EQ(iStepPalletID,1)OTE(TON_DelayPalletReady.I_xSensor);")
R("InputFilter(TON_DelayPalletReady,I_DelayPalletReady,0);")
R("XIC(TON_DelayPalletReady.Q_xSensor)ONS(Impulsi[2])[OTE(TOFF_PalletReady.I_xSensor) ,MOVE(2,iStepPalletID) ];")
R("InputFilter(TOFF_PalletReady,0,I_DurationPalletReady);")
R("XIC(TOFF_PalletReady.Q_xSensor)OTE(PQ_HW_xPalletReady);", "Physical Output - PALLET READY (par. 6.2.1.8)")
R("EQ(iStepPalletID,2)GT(iq_PalOEM.Pallet_LC_LU2.LEN,0)[EQ(iq_PalOEM.Pallet_LC_LU1,iq_PalOEM.Pallet_LC_LU2) OTL(iq_xPalletIDGood) "
  ",NE(iq_PalOEM.Pallet_LC_LU1,iq_PalOEM.Pallet_LC_LU2) [OTL(iq_xPalletIDBad) ,OTL(xAlmMismatch) ,OTL(iq_xPhaseStopRequest) "
  ",OTL(iq_xRqClearPallet) ] ,MOVE(0,iStepPalletID) ];",
  "Confronto LU1/LU2: uguali = pallettizzazione; diversi = stop, allarme, scarto pallet e Clear Pallet (par. 8.8)")
R("EQ(iStepPalletID,2)OTE(TON_WindowPalletReady.I_xSensor);", "Pallet Ready Window")
R("InputFilter(TON_WindowPalletReady,I_DelayWindowPalletReady,0);")
R("XIC(TON_WindowPalletReady.Q_xSensor)[OTL(iq_xPalletIDBad) ,OTL(xAlmTimeout) ,MOVE(0,iStepPalletID) ];",
  "LU2 non ricevuto: Pallet ID Timeout, pallet scartato (par. 6.3.2)")
R("XIC(I_xEnable)XIO(iq_PalOEM.HB2_PLC)XIO(iq_PalOEM.HB1_PLC)XIO(xAlmHeartbeat)OTE(TON_HeartbeatPeriod.I_xSensor);",
  "Heartbeat: HB1 pubblicato dal PLC, eco HB2 dal SES (par. 6.3.1)")
R("InputFilter(TON_HeartbeatPeriod,I_HeartbeatPeriod,0);")
R("XIC(TON_HeartbeatPeriod.Q_xSensor)OTL(iq_PalOEM.HB1_PLC);")
R("XIC(I_xEnable)[XIC(iq_PalOEM.HB1_PLC) XIO(iq_PalOEM.HB2_PLC) ,XIO(iq_PalOEM.HB1_PLC) XIC(iq_PalOEM.HB2_PLC) ]"
  "OTE(TON_TimeoutHeartbeat.I_xSensor);")
R("InputFilter(TON_TimeoutHeartbeat,I_DelayTimeoutHeartbeat,0);")
R("XIC(TON_TimeoutHeartbeat.Q_xSensor)[OTL(xAlmHeartbeat) ,OTL(iq_xPhaseStopRequest) ];")
R("[XIC(iq_PalOEM.HB2_PLC) ,XIC(I_xFirstScan) ,XIO(I_xEnable) ]OTU(iq_PalOEM.HB1_PLC);")
R("XIC(I_xAlarmReset)[XIO(TON_TimeoutHeartbeat.Q_xSensor) OTU(xAlmHeartbeat) ,OTU(xAlmMismatch) ,OTU(xAlmTimeout) ];",
  "Reset allarmi")
R("[XIC(xAlmHeartbeat) OTE(Q_ALRM_HeartbeatTimeout) ,XIC(xAlmMismatch) OTE(Q_ALRM_PalletIDMismatch) ,XIC(xAlmTimeout) "
  "OTE(Q_WRNG_PalletIDTimeout) ,NE(iStepPalletID,0) OTE(Q_xPalletIDCheckInProgress) ];")
D.locals = [l for l in D.locals if l[0] != "xHeartbeatTick"]

# =====================================================================================================
# Chiamate e routine VisionSystem_Pallet
# =====================================================================================================
P, Q, CM, POS4 = "OM_TeT.Physical_Input.", "OM_TeT.Physical_Output.", "CM_VisionSystem.", "OM_ShiftPalChange_HMI.Pos4_Palletizing."

CALL_V = V.call("VisionSystem_CamRobot", {
    "PI_HW_xCamDataValid": P + "xCamPalDataValid", "PI_HW_xCamPassFailResult": P + "xCamPalPassFailResult",
    "I_DelayPhysicalTrigger": "diPar_PIVS_TriggerDelay", "I_DurationPhysicalTrigger": "100",
    "I_DelayTimeoutDataValid": "diPar_PIVS_DataValidWindow", "I_DelayFaultStuckHigh": "diPar_SignalStuckHighTime",
    "I_xCameraEnable": CM + "xCamPalEnable", "I_xCameraWorking": CM + "xCamPalWorking",
    "I_xCameraRqTrigger": "OM_TeT.IN_Pal.xRqTriggerCam1", "I_xPalletBuildInProgress": CM + "xPalletInBuild",
    "I_xFirstScan": "BB.FirstScan", "I_xAlarmReset": "BB.Alarm_ResetRisingEdge",
    "iq_xInspectionGood": "OM_TeT.OUT_Pal.xPosProd1CheckOK", "iq_xInspectionBad": "OM_TeT.OUT_Pal.xPosProd1CheckNoOK",
    "iq_xRqClearPallet": "OM_TeT.IN_Pal.xRqCleanPalletZone", "iq_xResetCameraRq": CM + "xCamPalRqReset",
    "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop", "PQ_HW_xCamTrigger": Q + "xCamPalTrigger",
    "Q_xCameraEnabled": "OM_TeT.OUT_Pal.xCameraEnabled", "Q_xCamElaborationInProgress": "OM_TeT.OUT_Pal.xCameraInspectionInProgress",
    "Q_xCaseInspected": CM + "xCasePickedEvent",
    "Q_ALRM_StationNotReady": "ALRM[471]", "Q_WRNG_CamTimingFault": "WRNG[21]", "Q_ALRM_CamPassFailStuckHigh": "ALRM[475]",
    "Q_ALRM_CamDataValidStuckHigh": "ALRM[476]", "Q_ALRM_CamDataValidUnexpected": "ALRM[487]"})

CALL_B = B.call("VisionSystem_Palletizer", {
    "PI_HW_xCommPassFailResult": P + "xCommPalPassFailResult", "PI_HW_xCommDataValid": P + "xCommPalDataValid",
    "PI_HW_xCommMESFailure": P + "xCommPalMESFailure", "I_DurationPulse": "150", "I_DelayCaseReleased": "20",
    "I_DelayTimeoutCommissioning": "diPar_CommissioningWindow", "I_DelayFaultStuckHigh": "diPar_SignalStuckHighTime",
    "I_xBuildSignalsEnable": "OM_TeT.OUT_Machine.xPalletBuildSignalsEnabled",
    "I_xCommissioningEnable": "OM_TeT.OUT_Machine.xPalletCommissioningEnabled", "I_xCasePicked": CM + "xCasePickedEvent",
    "I_xCaseDepositedOnPallet": CM + "xCaseOnPalletEvent", "I_xCaseReleasedNotOnPallet": CM + "xCaseReleasedNotOnPallet",
    "I_xCaseDropped": "OM_TeT.IN_Pal.xCaseLost", "I_xRqPartialPallet": CM + "xRqPartialPalletHMI",
    "I_xRqPalletComplete": CM + "xRqPalletComplete", "I_xPalletCompleteBlocked": "OM_TeT.OUT_Pal.xPalletLabelPending",
    "I_xCleanPalletZoneNotCompleted": CM + "xPalletZoneCleanNotCompleted", "I_xFirstScan": "BB.FirstScan",
    "I_xAlarmReset": "BB.Alarm_ResetRisingEdge", "iq_xRqClearPallet": "OM_TeT.IN_Pal.xRqCleanPalletZone",
    "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop", "iq_xMcMovementsInhibit": CM + "xRqAutomaticCycleInhibition",
    "PQ_HW_xCasePicked": Q + "xCasePicked", "PQ_HW_xCaseOnPallet": Q + "xCaseOnPallet", "PQ_HW_xCaseReleased": Q + "xCaseReleased",
    "PQ_HW_xCaseDropped": Q + "xCaseDropped", "PQ_HW_xPartialPalletComplete": Q + "xPartialPalletComplete",
    "PQ_HW_xPalletComplete": Q + "xPalletComplete", "PQ_HW_xClearPallet": Q + "xClearPallet",
    "Q_xPalletCompletePending": "OM_TeT.OUT_Pal.xPalletCompletePending", "Q_xPalletCompleteSent": CM + "xPalletCompleteSent",
    "Q_xCommWaitingResult": "OM_TeT.OUT_Pal.xPalletAggregationInProgress", "Q_xPalletAccepted": "OM_TeT.OUT_Pal.xPalletAccepted",
    "Q_xPalletRejected": "OM_TeT.OUT_Pal.xPalletRejected", "Q_ALRM_CaseDropped": "ALRM[472]", "Q_ALRM_ClearPallet": "ALRM[473]",
    "Q_ALRM_CommTimingFault": "ALRM[477]", "Q_WRNG_MESFailure": "WRNG[23]", "Q_WRNG_AggregationFailure": "WRNG[24]",
    "Q_ALRM_CommPassFailStuckHigh": "ALRM[479]", "Q_ALRM_CommDataValidStuckHigh": "ALRM[481]",
    "Q_ALRM_CommMESFailureStuckHigh": "ALRM[486]", "Q_ALRM_CommDataValidUnexpected": "ALRM[488]"})

CALL_S = S.call("VisionSystem_PalletLabel", {
    "PI_HW_xLabelPassFailResult": P + "xPalLabelPassFailResult", "PI_HW_xLabelDataValid": P + "xPalLabelDataValid",
    "PI_HW_xLabelSerializationDataFailure": P + "xPalLabelSerializationDataFailure", "I_DurationLight": "10000",
    "I_DelayWindowDataValid": "diPar_PalletLabelWindow", "I_DelayTimingFault": "1000",
    "I_DelayFaultStuckHigh": "diPar_SignalStuckHighTime", "I_xEnable": "OM_TeT.OUT_Machine.xPalletLabelEnabled",
    "I_xPalletCompleteSent": CM + "xPalletCompleteSent", "I_xFlashClock": "BB.Clock_500ms", "I_xFirstScan": "BB.FirstScan",
    "I_xAlarmReset": "BB.Alarm_ResetRisingEdge", "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop",
    "PQ_HW_xLightGreen": "OUT.P8062_02_1", "PQ_HW_xLightOrange": "OUT.P8062_02_2", "PQ_HW_xLightRed": "OUT.P8062_02_3",
    "Q_xLabelPending": "OM_TeT.OUT_Pal.xPalletLabelPending", "Q_xLabelGood": CM + "xPalLabelGood",
    "Q_xLabelBad": CM + "xPalLabelBad", "Q_xLabelSerializationFailure": CM + "xPalLabelSerializationBad",
    "Q_MSG_WaitingScan": "MSG[33]", "Q_MSG_GoodLabel": "MSG[28]", "Q_MSG_InspectionFailed": "MSG[32]",
    "Q_MSG_SerializationFailure": "MSG[30]", "Q_WRNG_WindowTimeout": "WRNG[25]", "Q_ALRM_TimingFault": "ALRM[482]",
    "Q_ALRM_PassFailStuckHigh": "ALRM[483]", "Q_ALRM_DataValidStuckHigh": "ALRM[484]",
    "Q_ALRM_SerializationStuckHigh": "ALRM[485]"})

CALL_D = D.call("VisionSystem_PalletID", {
    "I_DelayPalletReady": "500", "I_DurationPalletReady": "150", "I_DelayWindowPalletReady": "diPar_PalletReadyWindow",
    "I_HeartbeatPeriod": "1000", "I_DelayTimeoutHeartbeat": "2000", "I_xEnable": "OM_TeT.OUT_Machine.xPalletIDEnabled",
    "I_xRFIDReadOK": "OM_Interface.xPalChange_RFID_BuildingDetectedOK", "I_xRFIDReadFailed": CM + "xRFIDReadFailed",
    "I_xFirstScan": "BB.FirstScan", "I_xAlarmReset": "BB.Alarm_ResetRisingEdge", "iq_PalOEM": "PAL_OEM",
    "iq_xPalletIDGood": POS4 + "St_xPalletRFIDGood", "iq_xPalletIDBad": POS4 + "St_xPalletRFIDBad",
    "iq_xRqClearPallet": "OM_TeT.IN_Pal.xRqCleanPalletZone", "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop",
    "PQ_HW_xPalletReady": Q + "xPalletReady", "Q_xPalletIDCheckInProgress": CM + "xPalletIDCheckInProgress",
    "Q_ALRM_HeartbeatTimeout": "ALRM[478]", "Q_ALRM_PalletIDMismatch": "ALRM[474]", "Q_WRNG_PalletIDTimeout": "WRNG[22]"})

SH = "OM_ShiftPalChange_HMI."


def mark(pos, extra=""):
    return ("XIO(%s%s.St_xPalletGood) XIO(%s%s.St_xPalletBad) [XIC(%sxPalResultGood) OTL(%s%s.St_xPalletGood) "
            ",XIC(%sxPalResultBad) OTL(%s%s.St_xPalletBad) ,OTE(%s%s.St_xPalletInspectionInProgress) ]"
            % (SH, pos, SH, pos, CM, SH, pos, CM, SH, pos, SH, pos))


def free(pos):
    return "[XIO(%s%s.St_xPalletCompleteFull) ,XIC(%s%s.St_xPalletGood) ,XIC(%s%s.St_xPalletBad) ]" % (SH, pos, SH, pos, SH, pos)


ROUT_PALLET = [
    ("*** VISION SYSTEM - ZONA 3: PALLETTIZZATORE (" + REF_P + ") ***  Pulsante HMI Clear Pallet: solo a macchina ferma (par. 9.1.2)",
     "[XIC(xHMI_RqClearPallet) [XIC(BB.Automatic_CycleActive) ,XIO(OM_TeT.OUT_Machine.xPalletSESEnabled) ] [OTL(MSG[12]) "
     ",OTU(xHMI_RqClearPallet) ] ,XIC(xHMI_RqClearPallet) [OTL(OM_TeT.IN_Pal.xRqCleanPalletZone) ,OTU(xHMI_RqClearPallet) ] ];"),
    ("Pulsante HMI Release In Process Pallet -> Pallet Complete (macchina ferma, pallet non vuoto)",
     "[XIC(xHMI_RqReleasePalletInProcess) [XIC(BB.Automatic_CycleActive) ,XIO(OM_TeT.OUT_Machine.xPalletBuildSignalsEnabled) "
     ",EQ(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0) EQ(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0) ] [OTL(MSG[12]) "
     ",OTU(xHMI_RqReleasePalletInProcess) ] ,XIC(xHMI_RqReleasePalletInProcess) [OTL(" + CM + "xRqPalletCompleteHMI) "
     ",OTE(OM_TeT.OUT_Pal.xHMIReleasePalletInProcessActive) ,OTU(xHMI_RqReleasePalletInProcess) ] ];"),
    ("Pulsante HMI Partial Pallet -> Partial Pallet Complete + Pallet Complete (macchina ferma, pallet non vuoto)",
     "[XIC(xHMI_RqPartialPallet) [XIC(BB.Automatic_CycleActive) ,XIO(OM_TeT.OUT_Machine.xPalletBuildSignalsEnabled) "
     ",EQ(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0) EQ(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0) ] [OTL(MSG[12]) "
     ",OTU(xHMI_RqPartialPallet) ] ,XIC(xHMI_RqPartialPallet) [OTL(" + CM + "xRqPartialPalletHMI) ,OTU(xHMI_RqPartialPallet) ] ];"),
    ("Inizio lotto -> Clear Pallet",
     "XIC(OM_BatchManagement_HMI_PB.St_StartBatch)ONS(" + CM + "axTrig[3])XIC(OM_TeT.OUT_Machine.xPalletSESEnabled)"
     "OTL(OM_TeT.IN_Pal.xRqCleanPalletZone);"),
    ("Pallet Infeed Vision System enable (Pallet Mode 1..4)",
     "XIC(OM_TeT.OUT_Machine.xPalletSESEnabled)[XIC(" + P + "xCamPalStationReady) OTE(" + CM + "xCamPalWorking) ,OTE(" + CM
     + "xCamPalEnable) ];"),
    ("Pallet in costruzione / area pallettizzatore da svuotare per il Clear Pallet",
     "[[NE(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0) ,NE(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0) ,XIC(OM_TeT.IN_Pal.xRbtCasePicked) ] "
     "OTE(" + CM + "xPalletInBuild) ,[XIC(" + CM + "xPalletInBuild) ,XIC(OM_ShiftCases_HMI.Pos_Robot.St_xCasePresence) ] OTE("
     + CM + "xPalletZoneCleanNotCompleted) ];"),
    ("Case Released solo per casse note al SES (Case Picked gia' inviato dopo l'esito della camera ingresso pallet). "
     "Una cassa senza esito (Data Valid mancante, campionamento senza ispezione) viene scartata senza segnali al SES (par. 8.5)",
     "[XIC(OM_TeT.IN_Pal.xCaseOnPallet) XIC(" + CM + "xCaseKnownToSES) OTE(" + CM + "xCaseOnPalletEvent) ,[XIC(OM_TeT.IN_Pal.xCaseRejected) "
     ",XIC(OM_TeT.IN_Pal.xCaseInSampling) ] ONS(" + CM + "axTrig[13]) XIC(" + CM + "xCaseKnownToSES) OTE(" + CM
     + "xCaseReleasedNotOnPallet) ];"),
    ("Pallet completo: dal robot (DO.x81) o da pulsante Release In Process Pallet",
     "[XIC(OM_TeT.IN_Pal.xPalletComplete) ,XIC(" + CM + "xRqPalletCompleteHMI) ]OTE(" + CM + "xRqPalletComplete);"),
    ("Segnali di pallettizzazione + commissioning (Pallet Mode 1 / 3)", CALL_B),
    ("Richieste consumate", "[XIC(" + CM + "xRqPalletComplete) [OTU(OM_TeT.IN_Pal.xPalletComplete) ,OTU(" + CM
     + "xRqPalletCompleteHMI) ] ,XIC(" + CM + "xCaseReleasedNotOnPallet) OTU(OM_TeT.IN_Pal.xCaseRejected) ,XIC(" + CM
     + "xPalletCompleteSent) OTU(" + CM + "xRqPartialPalletHMI) ];"),
    ("Pallet Infeed Vision System (PIVS): foto con robot in posizione di controllo (Cycle_AutoRobot passo 35), "
     "esito su OUT_Pal.xPosProd1CheckOK/NoOK (passi 36-37)", CALL_V),
    ("Cassa nota al SES: da Case Picked (esito camera) fino a Case Released / Case Dropped",
     "[XIC(" + CM + "xCasePickedEvent) OTL(" + CM + "xCaseKnownToSES) ,[XIC(" + CM + "xCaseOnPalletEvent) ,XIC(" + CM
     + "xCaseReleasedNotOnPallet) ,XIC(OM_TeT.IN_Pal.xCaseLost) ,XIO(OM_TeT.OUT_Machine.xPalletBuildSignalsEnabled) ] OTU(" + CM
     + "xCaseKnownToSES) ];"),
    ("Etichetta pallet con scanner manuale + stacklight (Pallet Mode 1)", CALL_S),
    ("Pallet ID: pallet vuoto gia' presente in Pos4 da (ri)verificare (first scan, cambio modo, dopo Clear Pallet)",
     "[XIC(BB.FirstScan) ,XIC(" + CM + "xWorkingModeChanged) ,XIC(" + Q + "xClearPallet) ONS(" + CM + "axTrig[16]) ]XIC(" + POS4
     + "St_xPalletPresence)EQ(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0)EQ(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0)XIO("
     + POS4 + "St_xPalletCompleteFull)XIC(OM_Interface.PalOutfeed_xPalletBPresent)OTE(" + CM + "xRFIDPalToBeChecked);"),
    ("Pallet ID: richiesta lettura RFID all'arrivo del pallet vuoto in Pos4 (Pallet Mode 3 / 4)",
     "[XIC(" + POS4 + "St_xPalletPresence) ONS(" + CM + "axTrig[15]) XIO(" + POS4 + "St_xUnexpected) ,XIC(" + CM
     + "xRFIDPalToBeChecked) ][XIC(OM_TeT.OUT_Machine.xPalletIDEnabled) ,XIC(BB.NoLoadRun_Enable) ]"
     "[OTL(OM_Interface.xPalChange_RFID_RqBuildingCheckDetection) ,OTU(" + POS4 + "St_xPalletRFIDGood) ,OTU(" + POS4
     + "St_xPalletRFIDBad) ];"),
    ("Pallet ID da rileggere: azzera LU1 (la routine RFID scarta un ID uguale al precedente)",
     "[XIO(OM_TeT.OUT_Machine.xPalletIDEnabled) ,XIC(" + CM + "xRFIDPalToBeChecked) ]COP(PAL_OEMEmptyString,PAL_OEM.Pallet_LC_LU1,1);"),
    ("Lettura RFID fallita (allarmi A810/A820/A822 della routine RFID)",
     "XIC(" + POS4 + "St_xPalletRFIDBad)ONS(" + CM + "axTrig[14])XIO(" + CM + "xPalletIDCheckInProgress)OTE(" + CM + "xRFIDReadFailed);"),
    ("Pallet ID: Pallet Ready, eco LU1/LU2, heartbeat", CALL_D),
    ("Robot non entra sul pallet finche' il Pallet ID non e' verificato",
     "XIC(" + POS4 + "St_xPalletPresence)XIO(" + POS4 + "St_xPalletRFIDGood)XIO(" + POS4 + "St_xPalletRFIDBad)"
     "XIC(OM_TeT.OUT_Machine.xPalletIDEnabled)OTL(OM_Interface.PalOutfeed_xRobot_InhibAccessPalletB);"),
    ("Esito pallet: commissioning (Pallet Mode 3) o scansione etichetta (Pallet Mode 1)",
     "[XIC(OM_TeT.OUT_Pal.xPalletAccepted) ,XIC(" + CM + "xPalLabelGood) ]OTE(" + CM + "xPalResultGood);"),
    ("", "[XIC(OM_TeT.OUT_Pal.xPalletRejected) ,XIC(" + CM + "xPalLabelBad) ,XIC(" + CM + "xPalLabelSerializationBad) ]OTE("
     + CM + "xPalResultBad);"),
    ("Esito assegnato al pallet completo piu' vecchio senza esito: Pos_Prod_1 (uscito), poi Pos6 (uscita), poi Pos4 "
     "(il registro pallet scorre Pos4 -> Pos6 -> Pos_Prod_1)",
     "[XIC(OM_TeT.OUT_Pal.xMode1Active) ,XIC(OM_TeT.OUT_Pal.xMode3Active) ][XIC(" + SH + "Pos_Prod_1.St_xPalletCompleteFull) "
     + mark("Pos_Prod_1") + " ,XIC(" + SH + "Pos6_Outfeed_Barrier.St_xPalletCompleteFull) " + free("Pos_Prod_1") + " "
     + mark("Pos6_Outfeed_Barrier") + " ,XIC(" + SH + "Pos4_Palletizing.St_xPalletCompleteFull) " + free("Pos_Prod_1") + " "
     + free("Pos6_Outfeed_Barrier") + " " + mark("Pos4_Palletizing") + " ];"),
    ("Luci uscita pallet (Pos6): verde = pallet buono e Pallet ID buono, rosso = pallet scarto o Pallet ID KO",
     "XIC(" + SH + "Pos6_Outfeed_Barrier.St_xPalletPresence)XIO(" + SH + "Pos6_Outfeed_Barrier.St_xPalletInspectionInProgress)"
     "[[XIC(" + SH + "Pos6_Outfeed_Barrier.St_xPalletGood) XIO(" + SH + "Pos6_Outfeed_Barrier.St_xPalletBad) "
     ",XIO(OM_TeT.OUT_Pal.xMode1Active) XIO(OM_TeT.OUT_Pal.xMode3Active) ] [XIC(" + SH
     + "Pos6_Outfeed_Barrier.St_xPalletRFIDGood) XIO(" + SH + "Pos6_Outfeed_Barrier.St_xPalletRFIDBad) "
     ",XIO(OM_TeT.OUT_Machine.xPalletIDEnabled) ] OTE(" + Q + "xPalletExitLightGreen) ,[XIC(" + SH
     + "Pos6_Outfeed_Barrier.St_xPalletBad) ,XIC(" + SH + "Pos6_Outfeed_Barrier.St_xPalletRFIDBad) ] OTE(" + Q
     + "xPalletExitLightRed) ];"),
    ("Ultima cassa del pallet non prelevata finche' il pallet precedente e' in attesa dell'esito",
     "XIC(OM_TeT.OUT_Pal.xPalletAggregationInProgress)XIC(OM_Interface.Pal_xLastCaseForPallet)"
     "OTE(OM_TeT.OUT_Pal.xLastPalletCasePickUpByRobotInhibition);"),
    ("Passaggio a un modo pallet serializzato con pallet B iniziato: il pallet va rimosso",
     "[XIC(OM_TeT.OUT_Pal.xMode1Active) ONS(" + CM + "axTrig[0]) ,XIC(OM_TeT.OUT_Pal.xMode3Active) ONS(" + CM + "axTrig[1]) ]"
     "XIO(BB.FirstScan)XIC(OM_Interface.Pal_xPalletBActive)[NE(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0) "
     ",NE(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0) ]OTL(OM_TeT.OUT_Pal.xRemovePalletNecessary);"),
    ("", "[XIO(OM_TeT.OUT_Pal.xMode1Active) XIO(OM_TeT.OUT_Pal.xMode3Active) ,XIO(" + SH + "Pos4_Palletizing.St_xPalletPresence) "
         "XIO(" + SH + "Pos5_Outfeed_Wait.St_xPalletPresence) XIO(" + SH + "Pos6_Outfeed_Barrier.St_xPalletPresence) XIO(" + SH
     + "Pos7_Outfeed_Exit.St_xPalletPresence) XIO(" + SH + "Pos8_AGV_Outfeed.St_xPalletPresence) ]OTU(OM_TeT.OUT_Pal.xRemovePalletNecessary);"),
    ("", "XIC(OM_TeT.OUT_Pal.xRemovePalletNecessary)[OTL(BB.Automatic_CycleInhibition) ,OTL(MSG[27]) ];"),
]

# ---------------------------------------------------------------------------------- estensione della fase 1
F.AOIS[:] = [a for a in F.AOIS] + [V, B]
F.NEW_AOIS[:] = [S, D]
F.PALLET_ROUTINE = ROUT_PALLET
F.STRIP_TAGS += ["VisionSystem_CamRobot", "VisionSystem_Palletizer"]

# modi pallet: abilitazioni per funzione (tolta la copia su OUT_Machine.xMode1..4Active)
F.ROUT_MODES[:] = [r for r in F.ROUT_MODES if "OUT_Machine.xMode1Active" not in r[1]] + [
    ("Protezione parametri HMI pallet",
     "[LT(diPar_PIVS_DataValidWindow,100) MOVE(1000,diPar_PIVS_DataValidWindow) ,LT(diPar_PalletReadyWindow,500) "
     "MOVE(5000,diPar_PalletReadyWindow) ,LT(diPar_CommissioningWindow,1000) MOVE(30000,diPar_CommissioningWindow) "
     ",LT(diPar_PalletLabelWindow,1000) MOVE(600000,diPar_PalletLabelWindow) ,LT(diPar_PIVS_TriggerDelay,0) "
     "MOVE(0,diPar_PIVS_TriggerDelay) ];"),
    ("Pallet: segnali di pallettizzazione (Modo 1 / 3), etichetta + stacklight (Modo 1), commissioning MES (Modo 3), "
     "Pallet ID RFID/OPC (Modo 3 / 4)",
     "[[XIC(OM_TeT.OUT_Pal.xMode1Active) ,XIC(OM_TeT.OUT_Pal.xMode3Active) ] OTE(OM_TeT.OUT_Machine.xPalletBuildSignalsEnabled) "
     ",XIC(OM_TeT.OUT_Pal.xMode1Active) OTE(OM_TeT.OUT_Machine.xPalletLabelEnabled) ,XIC(OM_TeT.OUT_Pal.xMode3Active) "
     "OTE(OM_TeT.OUT_Machine.xPalletCommissioningEnabled) ,[XIC(OM_TeT.OUT_Pal.xMode3Active) ,XIC(OM_TeT.OUT_Pal.xMode4Active) ] "
     "OTE(OM_TeT.OUT_Machine.xPalletIDEnabled) ];"),
    ("Cambio modo con SES pallet attivo -> Clear Pallet",
     "XIC(CM_VisionSystem.xWorkingModeChanged)XIO(BB.FirstScan)XIC(OM_TeT.OUT_Machine.xPalletSESEnabled)"
     "OTL(OM_TeT.IN_Pal.xRqCleanPalletZone);"),
]

F.UDT_ADD["UDT_OM_TeT_Physical_Input"] = [
    ("xPalLabelPassFailResult", "BOOL", "Physical Input - PAL LABEL PASS/FAIL RESULT (hand scanner)"),
    ("xPalLabelDataValid", "BOOL", "Physical Input - PAL LABEL DATA VALID (hand scanner)"),
    ("xPalLabelSerializationDataFailure", "BOOL", "Physical Input - PAL LABEL SERIALIZATION DATA FAILURE (hand scanner)"),
    ("xCommPalPassFailResult", "BOOL", "Physical Input - COMMISSIONED PALLET PASS/FAIL RESULT"),
    ("xCommPalDataValid", "BOOL", "Physical Input - COMMISSIONED PALLET DATA VALID"),
    ("xCommPalMESFailure", "BOOL", "Physical Input - COMMISSIONED PALLET MES FAILURE")]
F.UDT_ADD["UDT_OM_TeT_Physical_Output"] = [
    ("xCamPalTrigger", "BOOL", "Physical Output - PALLET INFEED VISION SYSTEM TRIGGER"),
    ("xCasePicked", "BOOL", "Physical Output - CASE PICKED"),
    ("xCaseOnPallet", "BOOL", "Physical Output - CASE ON PALLET"),
    ("xCaseReleased", "BOOL", "Physical Output - CASE RELEASED"),
    ("xCaseDropped", "BOOL", "Physical Output - CASE DROPPED"),
    ("xPalletComplete", "BOOL", "Physical Output - PALLET COMPLETE"),
    ("xPartialPalletComplete", "BOOL", "Physical Output - PARTIAL PALLET COMPLETE"),
    ("xClearPallet", "BOOL", "Physical Output - CLEAR PALLET"),
    ("xPalletReady", "BOOL", "Physical Output - PALLET READY"),
    ("xPalletExitLightGreen", "BOOL", "Physical Output - AGV EXIT LIGHT GREEN (pallet good)"),
    ("xPalletExitLightRed", "BOOL", "Physical Output - AGV EXIT LIGHT RED (pallet to be ejected)")]
F.UDT_ADD["UDT_OM_TeT_OUT_Machine"] += [
    ("xPalletBuildSignalsEnabled", "BOOL", "Palletizing signals to SES enabled (Pallet Mode 1 / 3)"),
    ("xPalletLabelEnabled", "BOOL", "Pallet label hand scanner + stacklight enabled (Pallet Mode 1)"),
    ("xPalletCommissioningEnabled", "BOOL", "Pallet commissioning to MES via SES enabled (Pallet Mode 3)"),
    ("xPalletIDEnabled", "BOOL", "Pallet ID RFID / OPC / heartbeat enabled (Pallet Mode 3 / 4)")]
F.UDT_ADD["UDT_OM_TeT_OUT_Pal"] = [
    ("xPalletCompletePending", "BOOL", "Pallet Complete requested, not yet sent to SES"),
    ("xPalletAccepted", "BOOL", "Pulse: pallet commissioned (MES inventory created)"),
    ("xPalletRejected", "BOOL", "Pulse: pallet to be ejected"),
    ("xPalletLabelPending", "BOOL", "Pallet label waiting to be scanned")]
F.UDT_ADD["UDT_OM_PalChange_SingleStationShift"] = [
    ("St_xPalletGood", "BOOL", "Pallet good (commissioning / pallet label)"),
    ("St_xPalletBad", "BOOL", "Pallet to be ejected (commissioning / pallet label)"),
    ("St_xPalletRFIDGood", "BOOL", "Pallet ID verified by SES (LU1 = LU2)")]
F.UDT_ADD["UDT_CM_VisionSystem"] += [(n, "BOOL", d) for n, d in [
    ("xCamPalRqReset", "Rq reset Pallet Infeed Vision System"), ("xPalletInBuild", "Pallet in build"),
    ("xPalletZoneCleanNotCompleted", "Pallet area not yet cleared (Clear Pallet)"),
    ("xCasePickedEvent", "Case inspected by Pallet Infeed Vision System -> Case Picked (pulse)"),
    ("xCaseOnPalletEvent", "Case deposited on pallet, known to SES (pulse)"),
    ("xCaseKnownToSES", "Case on robot head already signalled to SES with Case Picked"), ("xCaseReleasedNotOnPallet", "Case released to reject/sampling (pulse)"),
    ("xRqPalletComplete", "Pallet complete request"), ("xRqPalletCompleteHMI", "HMI Release In Process Pallet"),
    ("xRqPartialPalletHMI", "HMI Partial Pallet"), ("xPalletCompleteSent", "Pallet Complete sent (pulse)"),
    ("xPalLabelGood", "Pallet label good (pulse)"), ("xPalLabelBad", "Pallet label inspection failed (pulse)"),
    ("xPalLabelSerializationBad", "Pallet label serialization data failure (pulse)"),
    ("xPalResultGood", "Pallet result good (pulse)"), ("xPalResultBad", "Pallet result bad (pulse)"),
    ("xRFIDReadFailed", "RFID read failed (pulse)"), ("xRFIDPalToBeChecked", "Empty pallet already in Pos4 to be checked"),
    ("xPalletIDCheckInProgress", "Pallet ID check in progress")]]

F.PROG_TAGS += [
    ("xHMI_RqClearPallet", "BOOL", "0", "HMI button Clear Pallet (machine stopped)"),
    ("xHMI_RqPartialPallet", "BOOL", "0", "HMI button Partial Pallet (machine stopped)"),
    ("xHMI_RqReleasePalletInProcess", "BOOL", "0", "HMI button Release In Process Pallet (machine stopped)"),
    ("diPar_PIVS_TriggerDelay", "DINT", "0", "Trigger Delay Preset Pallet Infeed Vision System [ms]"),
    ("diPar_PIVS_DataValidWindow", "DINT", "1000", "Data Valid Window Pallet Infeed Vision System [ms]"),
    ("diPar_PalletReadyWindow", "DINT", "5000", "Pallet Ready Window: LU2 echo timeout [ms]"),
    ("diPar_CommissioningWindow", "DINT", "30000", "Pallet Commissioning Window Timeout [ms]"),
    ("diPar_PalletLabelWindow", "DINT", "600000", "Pallet Label Vision System Window Timeout [ms]"),
    ("VisionSystem_CamRobot", "VisionSystem_CamRobot", None, "Pallet Infeed Vision System"),
    ("VisionSystem_Palletizer", "VisionSystem_Palletizer", None, "Palletizing signals + commissioning"),
    ("VisionSystem_PalletLabel", "VisionSystem_PalletLabel", None, "Pallet label hand scanner + stacklight"),
    ("VisionSystem_PalletID", "VisionSystem_PalletID", None, "Pallet ID RFID / OPC / heartbeat")]

F.ALRM_TXT.update({
    471: "A471-Pallet Infeed Vision System Station Not Ready",
    472: "A472-Case Dropped",
    473: "A473-Clear Pallet: remove in-process pallet and cases from palletizer (Unexpected product present)",
    474: "A474-Pallet ID OPC Mismatch",
    475: "A475-Pallet Infeed Vision System Result Stuck High",
    476: "A476-Pallet Infeed Vision System Timing Fault Stuck High",
    477: "A477-Pallet Commissioning Timing Fault",
    478: "A478-Pallet Level Machine to SES Heartbeat Timing Fault",
    479: "A479-Commissioned Pallet System Result Stuck High",
    481: "A481-Commissioned Pallet System Timing Fault Stuck High",
    482: "A482-Pallet Label Vision System Timing Fault",
    483: "A483-Pallet Label Vision System Result Stuck High",
    484: "A484-Pallet Label Vision System Timing Fault Stuck High",
    485: "A485-Pallet Label Vision System Serialization Data Failure Stuck High",
    486: "A486-Pallet MES Failure Stuck High",
    487: "A487-Pallet Infeed Vision System: 'Data Valid' signal unexpected",
    488: "A488-Commissioned Pallet: 'Data Valid' signal unexpected",
    489: "A489-", 490: "A490-", 491: "A491-", 492: "A492-"})
F.WRNG_TXT.update({
    21: "W021-Pallet Infeed Vision System Timing Fault ('Data Valid' not received, case ejected)",
    22: "W022-Pallet ID Timeout",
    23: "W023-MES Failure: Communication/Pallet Inventory Creation",
    24: "W024-Pallet Aggregation failure. Remove inventory from MES",
    25: "W025-Pallet Label not scanned within the Pallet Label Vision System window"})
F.MSG_TXT.update({
    27: "M027-Remove pallet from palletizing area (vision system working mode changed)",
    28: "M028-Good Pallet Label",
    30: "M030-Pallet Label - Serialization Data Failure",
    32: "M032-Pallet Label - Inspection Failed",
    33: "M033-Pallet Label waiting to be scanned"})

F.TEXT_REPLACE += [
    ("CPH2_RP4_EM_PAL_Infeed_T121", "OM_TeT.OUT_Machine.xTeTMode3_Aggregation3Levels := 0;",
     "OM_TeT.OUT_Machine.xTeTMode3_Aggregation3Levels := OM_TeT.OUT_Machine.xPalletSESEnabled; // robot -> camera ingresso pallet", 1),
    ("CPH2_RP4_EM_PAL_T102", "OM_TeT.OUT_Machine.xTeTEnabled", "OM_TeT.OUT_Machine.xPalletSESEnabled", 3),
    ("CPH2_RP4_OM_Option", "[XIC(OM_TeT.OUT_Machine.xMode1Active) ,XIC(OM_TeT.OUT_Machine.xMode2Active) ]",
     "XIC(OM_TeT.OUT_Machine.xPalletIDEnabled)", None),
]

# ---------------------------------------------------------------------------------- cattura veloce ingressi SES
SES_INPUTS = [
    ("xCamInfeedPackingCase", "PACKING (Case Infeed Vision System)"),
    ("xCamInfeedLayerDataValid", "LAYER DATA VALID (Case Infeed Vision System)"),
    ("xCamInfeedLayerPassed", "LAYER PASSED (Case Infeed Vision System)"),
    ("xCamInfeedCasePassed", "CASE PASSED (Case Infeed Vision System)"),
    ("xCaseLabelStationReady", "STATION READY (Case Label Vision System)"),
    ("xCamLabelDataValid", "DATA VALID (Case Label Vision System)"),
    ("xCamLabelPassFailResult", "PASS/FAIL RESULT (Case Label Vision System)"),
    ("xCamLabelSerializationDataFailure", "SERIALIZATION DATA FAILURE (Case Label Vision System)"),
    ("xCamPalStationReady", "STATION READY (Pallet Infeed Vision System)"),
    ("xCamPalDataValid", "DATA VALID (Pallet Infeed Vision System)"),
    ("xCamPalPassFailResult", "PASS/FAIL RESULT (Pallet Infeed Vision System)"),
    ("xPalLabelPassFailResult", "PASS/FAIL RESULT (Pallet Label Vision System)"),
    ("xPalLabelDataValid", "DATA VALID (Pallet Label Vision System)"),
    ("xPalLabelSerializationDataFailure", "SERIALIZATION DATA FAILURE (Pallet Label Vision System)"),
    ("xCommPalPassFailResult", "PASS/FAIL RESULT (Commissioned Pallet)"),
    ("xCommPalDataValid", "DATA VALID (Commissioned Pallet)"),
    ("xCommPalMESFailure", "MES FAILURE (Commissioned Pallet)")]
FAST_PROG = "CPH2_RP4_OM_TeT_FastInput"
# Ingressi SES: segnale -> (tag IN.*, situazione sullo schema elettrico 4500 rev. 0.3 del 04/11/2026)
# L'associazione IN.* <- Local:x:I.Data.n la fa Mattia (UM_Machine/MemInput o, meglio, nel task veloce)
SES_IO_IN = {
    "xCamInfeedPackingCase": ("IN.TeT_CP_INFEED_PACKING", "MANCA sullo schema"),
    "xCamInfeedLayerDataValid": ("IN.TeT_CP_INFEED_DATAVALID", "schema: CASEPACKER INFEED VISION SYSTEM DATA VALID - Local:1:I.Data.21"),
    "xCamInfeedLayerPassed": ("IN.TeT_CP_INFEED_PASSFAIL", "schema: CASEPACKER INFEED VISION PASS/FAIL RESULT - Local:1:I.Data.25"),
    "xCamInfeedCasePassed": ("IN.TeT_CP_INFEED_CASEPASSED", "MANCA sullo schema"),
    "xCaseLabelStationReady": ("IN.TeT_CP_LABEL_READY", "schema: CASE LABEL STATION READY - Local:3:I.Data.10"),
    "xCamLabelDataValid": ("IN.TeT_CP_LABEL_DATAVALID", "schema: CASE LABEL DATA VALID - Local:3:I.Data.9"),
    "xCamLabelPassFailResult": ("IN.TeT_CP_LABEL_PASSFAIL", "schema: CASE LABEL PASS/FAIL RESULT - Local:1:I.Data.2"),
    "xCamLabelSerializationDataFailure": ("IN.TeT_CP_LABEL_SER_DATAFAILURE", "schema: CASE LABEL SERIALIZATION DATA FAILURE - Local:3:I.Data.12"),
    "xCamPalStationReady": ("IN.TeT_PAL_INFEED_READY", "schema: PALLET INFEED STATION READY - Local:1:I.Data.24 (in MemInput oggi su _TeTReserved)"),
    "xCamPalDataValid": ("IN.TeT_PAL_INFEED_DATAVALID", "schema: PALLET INFEED DATA VALID - Local:1:I.Data.22"),
    "xCamPalPassFailResult": ("IN.TeT_PAL_INFEED_PASSFAIL", "schema: PALLET INFEED PASS/FAIL RESULT - Local:1:I.Data.26"),
    "xCommPalDataValid": ("IN.TeT_PAL_COMMIS_DATAVALID", "schema: COMMISSIONED PALLET - DATA VALID - Local:1:I.Data.28"),
    "xCommPalPassFailResult": ("IN.TeT_PAL_COMMIS_PASSFAIL", "schema: PALLET PASS/FAIL RESULT - Local:2:I.Data.3 (in MemInput oggi su _TeTReserved)"),
    "xCommPalMESFailure": ("IN.TeT_PAL_COMMIS_MESFAILURE", "schema: COMMISSIONED PALLET - MES FAILURE - Local:2:I.Data.5"),
    "xPalLabelPassFailResult": ("IN.TeT_PAL_LABEL_PASSFAIL", "MANCA sullo schema (scanner etichetta pallet, Modo 1)"),
    "xPalLabelDataValid": ("IN.TeT_PAL_LABEL_DATAVALID", "MANCA sullo schema (scanner etichetta pallet, Modo 1)"),
    "xPalLabelSerializationDataFailure": ("IN.TeT_PAL_LABEL_SER_DATAFAILURE", "MANCA sullo schema (scanner etichetta pallet, Modo 1)"),
}
FAST_MAP = [("Associazione ingressi SES: scrivere qui IN.TeT_* := Local:x:I.Data.n (o XIC(Local...)OTE(IN.TeT_...)) per i segnali "
             "letti da Stretch_SES_Inputs, e toglierli da UM_Machine/MemInput: cosi' sono campionati ogni 5 ms e gli impulsi "
             "da 20 ms non si perdono. Elenco segnali e indirizzi schema 4500 nei commenti di Stretch_SES_Inputs", "NOP();")]
FAST_STRETCH = [("Allungamento impulsi SES: i segnali possono durare 20 ms (specifica cassa par. 6.2.2, pallet par. 6.2.2); "
                 "questo task a 5 ms li cattura e li tiene alti almeno diPar_InputStretch, cosi' la MainTask non li perde mai",
                 "[LT(diPar_InputStretch,30) MOVE(30,diPar_InputStretch) ,GT(diPar_InputStretch,200) MOVE(200,diPar_InputStretch) ];")]
for n, d in SES_INPUTS:
    tag, where = SES_IO_IN[n]
    FAST_STRETCH.append((d + " - " + where, "XIC(%s)OTE(Filter_%s.I_xSensor);" % (tag, n)))
    FAST_STRETCH.append(("", "InputFilter(Filter_%s,0,diPar_InputStretch);" % n))
    FAST_STRETCH.append(("", "XIC(Filter_%s.Q_xSensor)OTE(OM_TeT.Physical_Input.%s);" % (n, n)))
FAST_MAIN = [("Task TeT_FastTask (periodico 5 ms): cattura ingressi dal SES Systech", "JSR(Map_SES_Inputs,0);"),
             ("", "JSR(Stretch_SES_Inputs,0);")]


def _fast(txt):
    from l5xgen import desc_xml, cdata, routine_xml
    tags = ('<Tag Name="diPar_InputStretch" TagType="Base" DataType="DINT" Radix="Decimal" Constant="false" '
            'ExternalAccess="Read/Write" OpcUaAccess="None">\n%s<Data Format="L5K">\n%s\n</Data>\n</Tag>\n'
            % (desc_xml("Minimum high time of SES input pulses as seen by MainTask [ms] (>= 2 x MainTask max scan)"), cdata("50")))
    for n, d in SES_INPUTS:
        tags += ('<Tag Name="Filter_%s" TagType="Base" DataType="InputFilter" Constant="false" ExternalAccess="Read/Write" '
                 'OpcUaAccess="None">\n</Tag>\n' % n)
    prog = ('<Program Name="%s" TestEdits="false" MainRoutineName="Main" Disabled="false" Class="Standard" UseAsFolder="false">\n'
            '%s<Tags>\n%s</Tags>\n<Routines>\n%s</Routines>\n</Program>\n'
            % (FAST_PROG, desc_xml("Cattura veloce degli ingressi dal SES Systech (impulsi da 20 ms)"), tags,
               routine_xml("Main", FAST_MAIN) + routine_xml("Map_SES_Inputs", FAST_MAP)
               + routine_xml("Stretch_SES_Inputs", FAST_STRETCH)))
    s, e = F.find_block(txt, r'<Program Name="CPH2_RP4_OM_TeT"', "Program")
    txt = txt[:e] + "\r\n" + F.crlf(prog).rstrip("\r\n") + txt[e:]
    task = ('<Task Name="TeT_FastTask" Type="PERIODIC" Rate="5" Priority="11" Watchdog="50" DisableUpdateOutputs="false" '
            'InhibitTask="false" Class="Standard">\r\n<ScheduledPrograms>\r\n<ScheduledProgram Name="%s"/>\r\n'
            '</ScheduledPrograms>\r\n</Task>\r\n' % FAST_PROG)
    i = txt.index("</Tasks>")
    return txt[:i] + task + txt[i:]


F.POST.append(_fast)

# ---------------------------------------------------------------------------------- uscite verso OUT.* (schema 4500)
QO = "OM_TeT.Physical_Output."
ROUT_OUTPUTS = [
    ("*** VISION SYSTEM - USCITE VERSO OUT.* (schema elettrico 4500 rev. 0.3; UM_Machine/MemOutput le porta sulle schede) ***",
     "[XIC(" + QO + "xCaseLabelDownload) OTE(OUT.TeT_PRINT_DATATRANSF_TRIGGER) ,XIC(" + QO + "xCamRowTrigger) OTE(OUT.K4500_02) "
     ",XIC(" + QO + "xCamLabelTrigger) OTE(OUT.K4500_03) ];"),
    ("Cartonatrice - uscite che MANCANO sullo schema 4500 (spec. cassa 6.2.1): Ready to Pack, Layer Confirmed, Clear Pending Case, "
     "Clear Formed Case, Clear Casepacker. OUT.TeT_* da associare a un'uscita (libere: Local:5:O.Data.16, .18, .21)",
     "[XIC(" + QO + "xReadyToPackCase) OTE(OUT.TeT_READY_TO_PACK) ,XIC(" + QO + "xLayerConfirm) OTE(OUT.TeT_LAYER_CONFIRMED) ,XIC(" + QO
     + "xClearPendingCaseZone) OTE(OUT.TeT_CLEAR_PENDING_CASE) ,XIC(" + QO + "xClearFormedCaseZone) OTE(OUT.TeT_CLEAR_FORMED_CASE) "
     ",XIC(" + QO + "xClearCasePacker) OTE(OUT.TeT_CLEAR_CASEPACKER) ];"),
    ("Pallettizzatore: trigger camera ingresso pallet sul rele' K4500.04 (Local:4:O.Data.0), Pallet Ready, Pallet Complete, "
     "Partial Pallet Complete, Clear Pallet",
     "[XIC(" + QO + "xCamPalTrigger) OTE(OUT.K4500_04) ,XIC(" + QO + "xPalletReady) OTE(OUT.TeT_PALLET_READY) ,XIC(" + QO
     + "xPalletComplete) OTE(OUT.TeT_PICK_SET_PALLETCOMPLETE) ,XIC(" + QO + "xPartialPalletComplete) "
     "OTE(OUT.TeT_PICK_SET_PARTIALPALLETCOMPLETE) ,XIC(" + QO + "xClearPallet) OTE(OUT.TeT_CLEAR_PALLET) ];"),
    ("Segnali spec. v2.0 sui fili 'Pick Set' dello schema: Case Picked -> PICK SET QTY1 (una cassa per presa), "
     "Case On Pallet -> PICK SET ON PALLET, Case Released -> PICK SET RELEASED, Case Dropped -> PICK SET DROPPED. "
     "Da confermare con Systech la configurazione dei VIK",
     "[XIC(" + QO + "xCasePicked) OTE(OUT.TeT_PICK_SET_QTY1) ,XIC(" + QO + "xCaseOnPallet) OTE(OUT.TeT_PICK_SET_ONPALLET) "
     ",XIC(" + QO + "xCaseReleased) OTE(OUT.TeT_PICK_SET_RELEASED) ,XIC(" + QO + "xCaseDropped) OTE(OUT.TeT_PICK_SET_DROPPED) ];"),
    ("Luci uscita pallet (Pos6): MANCANO sullo schema 4500 - OUT.TeT_* da associare a un'uscita",
     "[XIC(" + QO + "xPalletExitLightGreen) OTE(OUT.TeT_PAL_EXIT_LIGHT_GREEN) ,XIC(" + QO + "xPalletExitLightRed) "
     "OTE(OUT.TeT_PAL_EXIT_LIGHT_RED) ];"),
]
F.EXTRA_ROUTINES.append(("VisionSystem_Outputs", ROUT_OUTPUTS))
F.ROUT_MAIN.append(("", "JSR(VisionSystem_Outputs,0);"))
F.UDT_ADD["UDT_UM_IN"] = [
    ("TeT_PAL_INFEED_READY", "BOOL", "SES: PALLET INFEED STATION READY (schema 4500: Local:1:I.Data.24)"),
    ("TeT_PAL_COMMIS_PASSFAIL", "BOOL", "SES: PALLET PASS/FAIL RESULT - commissioned pallet (schema 4500: Local:2:I.Data.3)"),
    ("TeT_CP_INFEED_PACKING", "BOOL", "SES: PACKING - Case Infeed Vision System (manca sullo schema 4500)"),
    ("TeT_CP_INFEED_CASEPASSED", "BOOL", "SES: CASE PASSED - Case Infeed Vision System (manca sullo schema 4500)"),
    ("TeT_PAL_LABEL_PASSFAIL", "BOOL", "SES: PASS/FAIL RESULT - Pallet Label Vision System (manca sullo schema 4500)"),
    ("TeT_PAL_LABEL_DATAVALID", "BOOL", "SES: DATA VALID - Pallet Label Vision System (manca sullo schema 4500)"),
    ("TeT_PAL_LABEL_SER_DATAFAILURE", "BOOL", "SES: SERIALIZATION DATA FAILURE - Pallet Label Vision System (manca sullo schema 4500)")]
F.UDT_ADD["UDT_UM_OUT"] = [
    ("TeT_READY_TO_PACK", "BOOL", "SES: READY TO PACK (manca sullo schema 4500)"),
    ("TeT_LAYER_CONFIRMED", "BOOL", "SES: LAYER CONFIRMED (manca sullo schema 4500)"),
    ("TeT_CLEAR_PENDING_CASE", "BOOL", "SES: CLEAR PENDING CASE (manca sullo schema 4500)"),
    ("TeT_CLEAR_FORMED_CASE", "BOOL", "SES: CLEAR FORMED CASE (manca sullo schema 4500)"),
    ("TeT_CLEAR_CASEPACKER", "BOOL", "SES: CLEAR CASEPACKER (manca sullo schema 4500)"),
    ("TeT_PAL_EXIT_LIGHT_GREEN", "BOOL", "Luce verde uscita pallet (manca sullo schema 4500)"),
    ("TeT_PAL_EXIT_LIGHT_RED", "BOOL", "Luce rossa uscita pallet (manca sullo schema 4500)")]


def _io_fix(txt):
    """MemInput / MemOutput allineati allo schema 4500 rev. 0.3."""
    s, e = F.find_block(txt, r'<Program Name="CPH2_RP4_UM_Machine"', "Program")
    blk = txt[s:e]
    for a, b in [("IN._TeTReserved\t\t            := Local:1:I.Data.24;", "IN.TeT_PAL_INFEED_READY\t        := Local:1:I.Data.24;"),
                 ("IN._TeTReserved\t \t            := Local:2:I.Data.3;", "IN.TeT_PAL_COMMIS_PASSFAIL\t    := Local:2:I.Data.3;"),
                 ("Local:4:O.Data.5 \t:= OUT.TeT_PICK_SET_QTY4;", "Local:4:O.Data.5 \t:= OUT.TeT_PICK_SET_ONPALLET;\t// schema 4500: DO05"),
                 ("Local:4:O.Data.9 \t:= OUT.TeT_PICK_SET_ONPALLET;", "Local:4:O.Data.9 \t:= OUT.TeT_PICK_SET_QTY4;\t\t// schema 4500: DO09")]:
        assert blk.count(a) == 1, a
        blk = blk.replace(a, b)
    return txt[:s] + blk + txt[e:]



if __name__ == "__main__":
    F.build(sys.argv[1], sys.argv[2])
    print("scritto", sys.argv[2], "| tag con dati aggiornati:", F.build.touched)
