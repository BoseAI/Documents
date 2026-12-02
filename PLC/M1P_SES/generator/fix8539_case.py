# -*- coding: utf-8 -*-
"""PLC 8539 (K0600) - correzione software visione, FASE 1: cartonatrice (zone Infeed e Label) + gestione modi.

Legge il progetto completo esportato (L5X), sostituisce gli AOI VisionSystem_Cam1, VisionSystem_Cam2,
VisionSystem_GeneralManagement, divide la routine VisionSystem del programma CPH2_RP4_OM_TeT per zone,
aggiunge i membri UDT necessari, aggiorna i commenti ALRM/WRNG (in inglese) e scrive il progetto modificato.

Uso: python fix8539_case.py <progetto_originale.L5X> <progetto_modificato.L5X>
"""
import re
import sys
import xml.etree.ElementTree as ET

from l5xgen import AOI, cdata, desc_xml, routine_xml, split_ops

REF_C = "Rif. SRL-BP-IDAP-M1P-CASE-PBL-OEM-INTERFACE-SPEC v1.0"
REV = "V02: 01-12-2026 - "

# =====================================================================================================
# AOI 1 - VisionSystem_Cam1 : Case Infeed Vision System (CIVS) - Pack By Layer
# =====================================================================================================
C1 = AOI("VisionSystem_Cam1",
         "Case Infeed Vision System (CIVS) - Pack By Layer: trigger strato con retry, Layer Passed/Layer Data Valid, "
         "Layer Confirmed, Case Passed, Clear Pending Case / Clear Formed Case / Clear Casepacker. " + REF_C)
C1.inp("PI_HW_xCamLayerDataValid", "BOOL", "Physical Input - LAYER DATA VALID")
C1.inp("PI_HW_xCamLayerPassed", "BOOL", "Physical Input - LAYER PASSED")
C1.inp("PI_HW_xPackingCase", "BOOL", "Physical Input - PACKING")
C1.inp("PI_HW_xCasePassed", "BOOL", "Physical Input - CASE PASSED")
C1.inp("I_DelayPhysicalTrigger", "DINT", "TON delay physical signal \"Trigger Camera\" (Trigger Delay Preset) [ms]")
C1.inp("I_DurationPhysicalTrigger", "DINT", "TOFF duration physical signal \"Trigger Camera\" (20-100) [ms]")
C1.inp("I_DurationLayerConfirmSignal", "DINT", "TOFF duration physical signal \"Layer Confirmed\" (>=100) [ms]")
C1.inp("I_DelayFaultTimeoutLayerDataValid", "DINT", "TON Fault Timeout signal \"Layer Data Valid\" (Data Valid Timer Preset) [ms]")
C1.inp("I_DelayFaultTimeoutPackingCase", "DINT", "TON Fault Timeout \"Packing\" not dropped after last \"Layer Confirmed\" [ms]")
C1.inp("I_DurationCasePassedWindow", "DINT", "Window to read \"Case Passed\" after the falling edge of \"Packing\" [ms]")
C1.inp("I_DelayFaultStuckHigh", "DINT", "TON signal stuck high (Fail Safe, par. 8.3.3) [ms]")
C1.inp("I_DurationClearPendingCase", "DINT", "TOFF duration physical signal \"Clear Pending Case\" (100) [ms]")
C1.inp("I_DurationClearFormedCase", "DINT", "TOFF duration physical signal \"Clear Formed Case\" (100) [ms]")
C1.inp("I_DurationClearCasepacker", "DINT", "TOFF duration physical signal \"Clear Casepacker\" (100-200) [ms]")
C1.inp("I_xCameraEnable", "BOOL", "Cam Enable (Case Mode 1 / Case Mode 2)")
C1.inp("I_xTeTActive", "BOOL", "T&T Active")
C1.inp("I_xZoneManagementActive", "BOOL", "Zones Management Active")
C1.inp("I_xCameraRqTrigger", "BOOL", "Request Trigger Camera (layer pushed inside case, pusher withdrawn)")
C1.inp("I_xCaseFilled", "BOOL", "Case filled in filling position")
C1.inp("I_xFillingClosingZoneGuardsOpen", "BOOL", "Guards open of Filling/Closing Zone")
C1.inp("I_xConditionProductPresenceInFIllingZone", "BOOL", "Condiz per cui e' presente prodotto in Filling Zone")
C1.inp("I_xCleaningFillingZoneNotCompleted", "BOOL", "Conditions for Filling Zone cleaning not completed")
C1.inp("I_xConditionProductPresenceInClosingZone", "BOOL", "Condiz per cui e' presente prodotto in Closing Zone")
C1.inp("I_xCleaningClosingZoneNotCompleted", "BOOL", "Conditions for Closing Zone cleaning not completed")
C1.inp("I_xCleaningCasepackerNotCompleted", "BOOL", "Conditions for Casepacker cleaning (all zones) not completed")
C1.inp("I_xManualResetRowCountExecuted", "BOOL", "Manual reset row counter executed")
C1.inp("I_xProcessingLastRow", "BOOL", "Processing last row")
C1.inp("I_xFirstScan", "BOOL", "First scan bit (power strike / reboot)")
C1.inp("I_xChangeFormatInProgress", "BOOL", "Change format in progress")
C1.inp("I_xEmergencyStop", "BOOL", "Emergency stop active -> Clear Casepacker (par. 8.3.1)")
C1.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
C1.inp("I_iMaxConsecutiveBadChec", "DINT", "Number of consecutive bad cases for alarm (0 = function disabled)")
C1.inp("I_NumberRetry", "INT", "Case Infeed Retry Input: number of retries on a failed layer (0 = no retry)")
C1.io("iq_xRqCleanFillingZone", "BOOL", "Rq Clean Filling Zone -> Clear Pending Case")
C1.io("iq_MSGRemoveProductsFromFillingZone", "BOOL", "MSG: Remove rows inspected, cases full in Filling zone and reset case shift and row counter")
C1.io("iq_xRqCleanClosingZone", "BOOL", "Rq Clean Closing Zone -> Clear Formed Case")
C1.io("iq_MSGRemoveProductsFromClosingZone", "BOOL", "MSG: Remove case in Closing zone and reset case shift")
C1.io("iq_xRqClearCasepacker", "BOOL", "Rq Clear Casepacker (all pending and formed cases)")
C1.io("iq_xResetCameraRq", "BOOL", "Rq Reset Camera")
C1.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
C1.io("iq_xMcMovementsInhibit", "BOOL", "Inhibition machine movements")
C1.out("PQ_HW_xCamTrigger", "BOOL", "Physical Output - CASE INFEED VISION SYSTEM TRIGGER")
C1.out("PQ_HW_xRowConfirm", "BOOL", "Physical Output - LAYER CONFIRMED")
C1.out("PQ_HW_xClearPendingCaseZone", "BOOL", "Physical Output - CLEAR PENDING CASE")
C1.out("PQ_HW_xClearFormedCaseZone", "BOOL", "Physical Output - CLEAR FORMED CASE")
C1.out("PQ_HW_xClearCasepacker", "BOOL", "Physical Output - CLEAR CASEPACKER")
C1.out("Q_xCameraEnabled", "BOOL", "Camera Enabled")
C1.out("Q_xCamElaborationInProgress", "BOOL", "Camera result elaboration In Progress")
C1.out("Q_xCaseReadyForResultCollection", "BOOL", "Case Ready for Result Collection")
C1.out("Q_xCam_CaseFinal_Ok", "BOOL", "Inspection Good from Camera")
C1.out("Q_xCam_CaseFinal_NotOk", "BOOL", "Inspection Bad from Camera")
C1.out("Q_xExpectingPackingCaseSignalToDrop", "BOOL", "Waiting for \"Packing\" to drop (Case Passed reading)")
C1.out("Q_xCaseAborted", "BOOL", "Layer failed after retries: forward process the case without the remaining layers (par. 8.1.4)")
C1.out("Q_ALRM_CamTimeoutLayerDataValid", "BOOL", "ALRM: Case Infeed Vision System Timing Fault")
C1.out("Q_ALRM_CamLayerDataValidUnexpected", "BOOL", "ALRM: \"Layer Data Valid\" unexpected")
C1.out("Q_ALRM_CamLayerPassedStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Layer Passed Result Signal Error")
C1.out("Q_ALRM_CamLayerDataValidStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Layer Data Valid Signal Error")
C1.out("Q_ALRM_CamCasePassedStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Case Passed Signal Error")
C1.out("Q_ALRM_CamTimeoutPackingCase", "BOOL", "ALRM: \"Packing\" not dropped after last \"Layer Confirmed\"")
C1.out("Q_ALRM_CamTooMuchErrors", "BOOL", "ALRM: Case Infeed Vision System Consecutive Faults")
C1.out("Q_ALRM_RemoveCaseFromPackingPos", "BOOL", "ALRM: Remove Case from Packing Position (Clear Pending Case)")
C1.out("Q_ALRM_RemoveCaseFromFormedArea", "BOOL", "ALRM: Remove Case from Formed Case area (Clear Formed Case)")
C1.out("Q_ALRM_ClearCasepacker", "BOOL", "ALRM: Clear Casepacker")

C1.loc("iStepInspection", "DINT", "Sequence step: 0 idle, 1 wait Layer Data Valid, 2 Layer Data Valid high (result collection), 3 Layer Confirmed, "
       "4 wait Packing drop, 5 wait end Layer Confirmed, 6 Case Passed window, 10 retry")
C1.loc("Impulsi", "BOOL", "", 32)
for n, d in [("xRqTriggerMem", "Trigger request memorized (machine request or retry)"),
             ("xCaseFinal_GOOD", "Case GOOD"), ("xCaseFinal_BAD", "Case BAD (layer failed / Case Passed missing)"),
             ("xCamReadyForResultCollect", "Cam Ready for Result Collection"),
             ("xLastRowInspection", "Last row inspection"), ("xCasePassedSeen", "\"Case Passed\" seen"),
             ("xRqResetConsecErr", "Rq Reset consecutive Rejects"), ("xRqIncrementConsecErr", "Rq increment consecutive Rejects"),
             ("xResetCounter", ""), ("xZoneGuardOpen", ""),
             ("xResetFillingZoneInhibition", "Inhibition signal \"Clear Pending Case\""),
             ("xResetClosingZoneInhibition", "Inhibition signal \"Clear Formed Case\""),
             ("xResetCasepackerInhibition", "Inhibition signal \"Clear Casepacker\""),
             ("xClearPendingSending", "Clear Pending Case being sent"), ("xClearFormedSending", "Clear Formed Case being sent"),
             ("xClearCasepackerSending", "Clear Casepacker being sent"),
             ("xAlmTimeoutLayerDataValid", "Memory alarm"), ("xAlmLayerDataValidUnexpected", "Memory alarm"),
             ("xAlmLayerPassedStuckHigh", "Memory alarm"), ("xAlmLayerDataValidStuckHigh", "Memory alarm"),
             ("xAlmCasePassedStuckHigh", "Memory alarm"), ("xAlmTimeoutPackingCase", "Memory alarm"),
             ("xAlmTooMuchErrors", "Memory alarm")]:
    C1.loc(n, "BOOL", d)
C1.loc("ConsecErrCamera", "CounterOnWard", "")
C1.loc("ConsecErrNumCamera", "DINT", "Consecutive bad cases")
C1.loc("iRetryCounter", "INT", "Retries executed on the current layer")
C1.loc("xLayerPassedSeen", "BOOL", "\"Layer Passed\" seen while \"Layer Data Valid\" high")
for n in ["TON_DelayPhysicalTrigger", "TOFF_PhysicalTrigger", "TOFF_LayerConfirm", "TON_TimeoutLayerDataValid",
          "TON_TimeoutPackingCaseDrop", "TON_WindowCasePassed", "TON_StuckHighLayerPassed", "TON_StuckHighLayerDataValid",
          "TON_StuckHighCasePassed", "TOFF_ClearPendingCase", "TOFF_ClearFormedCase", "TOFF_ClearCasepacker"]:
    C1.loc(n, "InputFilter", "")

R = C1.rung
R("NOP();", REV + REF_C + " - par. 6.2, 8.1, 8.3")
R("XIC(iq_xResetCameraRq)[MOVE(0,iStepInspection) ,OTU(xCaseFinal_GOOD) ,OTU(xCaseFinal_BAD) ,OTU(xCamReadyForResultCollect) "
  ",OTU(Q_xCaseReadyForResultCollection) ,OTU(xLastRowInspection) ,OTU(xRqTriggerMem) ,OTU(xCasePassedSeen) ,OTU(Q_xCaseAborted) "
  ",MOVE(0,iRetryCounter) ,OTU(iq_xResetCameraRq) ];", "Rq Reset Camera")
R("XIC(I_xCameraRqTrigger)ONS(Impulsi[0])XIC(I_xCameraEnable)XIO(Q_xCaseAborted)OTL(xRqTriggerMem);",
  "Richiesta trigger dalla macchina (fronte): strato inserito e spintore arretrato")
R("XIC(xRqTriggerMem)EQ(iStepInspection,0)XIC(I_xCameraEnable)OTE(TON_DelayPhysicalTrigger.I_xSensor);",
  "Trigger Cam: ritardo trigger (Trigger Delay Preset)")
R("InputFilter(TON_DelayPhysicalTrigger,I_DelayPhysicalTrigger,0);")
R("XIC(TON_DelayPhysicalTrigger.Q_xSensor)ONS(Impulsi[1])[OTE(TOFF_PhysicalTrigger.I_xSensor) ,OTU(xRqTriggerMem) "
  ",MOVE(1,iStepInspection) ,XIC(I_xProcessingLastRow) OTL(xLastRowInspection) ];")
R("InputFilter(TOFF_PhysicalTrigger,0,I_DurationPhysicalTrigger);")
R("XIC(TOFF_PhysicalTrigger.Q_xSensor)OTE(PQ_HW_xCamTrigger);", "Physical Output - TRIGGER (par. 6.5.1)")
R("XIC(I_xCameraEnable)XIC(PI_HW_xCamLayerDataValid)ONS(Impulsi[5])NE(iStepInspection,1)XIO(I_xFirstScan)"
  "[OTL(xAlmLayerDataValidUnexpected) ,OTL(iq_xPhaseStopRequest) ,XIC(I_xZoneManagementActive) XIC(I_xTeTActive) "
  "OTL(iq_xRqCleanFillingZone) ];", "Camera segnale \"Layer Data Valid\" inatteso")
R("EQ(iStepInspection,1)XIC(PI_HW_xCamLayerDataValid)[OTU(xLayerPassedSeen) ,MOVE(2,iStepInspection) ];",
  "STEP 1: fronte di salita di \"Layer Data Valid\" (par. 6.2.2.2-3)")
R("EQ(iStepInspection,2)XIC(PI_HW_xCamLayerPassed)OTL(xLayerPassedSeen);",
  "STEP 2: \"Layer Passed\" raccolto per tutta la durata di \"Layer Data Valid\" (tollera sfasamenti di una scansione fra i due ingressi)")
R("EQ(iStepInspection,2)XIO(PI_HW_xCamLayerDataValid)XIO(PQ_HW_xCamTrigger)[XIC(xLayerPassedSeen) MOVE(3,iStepInspection) "
  ",XIO(xLayerPassedSeen) GE(iRetryCounter,I_NumberRetry) [OTL(xCaseFinal_BAD) ,OTL(Q_xCaseAborted) ,MOVE(3,iStepInspection) ] "
  ",XIO(xLayerPassedSeen) LT(iRetryCounter,I_NumberRetry) [ADD(iRetryCounter,1,iRetryCounter) ,MOVE(10,iStepInspection) ] ];",
  "STEP 2: esito alla fine di \"Layer Data Valid\". Strato KO: retry finche' iRetryCounter < I_NumberRetry (par. 8.1.3), "
  "poi Layer Confirmed e cassa abortita (par. 8.1.2, 8.1.4)")
R("EQ(iStepInspection,10)XIO(PQ_HW_xCamTrigger)XIO(PI_HW_xCamLayerDataValid)[OTL(xRqTriggerMem) ,MOVE(0,iStepInspection) ];",
  "STEP 10: retry - nuovo trigger sullo stesso strato senza Layer Confirmed (par. 8.1.3)")
R("EQ(iStepInspection,3)ONS(Impulsi[3])[OTE(TOFF_LayerConfirm.I_xSensor) ,MOVE(0,iRetryCounter) "
  ",[XIC(xLastRowInspection) ,XIC(Q_xCaseAborted) ] MOVE(4,iStepInspection) ,XIO(xLastRowInspection) XIO(Q_xCaseAborted) "
  "MOVE(5,iStepInspection) ];", "STEP 3: Layer Confirmed (par. 6.2.1.2)")
R("InputFilter(TOFF_LayerConfirm,0,I_DurationLayerConfirmSignal);")
R("XIC(TOFF_LayerConfirm.Q_xSensor)OTE(PQ_HW_xRowConfirm);", "Physical Output - LAYER CONFIRMED")
R("EQ(iStepInspection,5)XIO(PQ_HW_xRowConfirm)MOVE(0,iStepInspection);", "STEP 5: fine Layer Confirmed, pronto per lo strato successivo")
R("EQ(iStepInspection,4)XIO(PI_HW_xPackingCase)MOVE(6,iStepInspection);",
  "STEP 4: ultimo strato o cassa abortita - attesa caduta \"Packing\"")
R("[EQ(iStepInspection,4) ,EQ(iStepInspection,6) ]XIC(PI_HW_xCasePassed)OTL(xCasePassedSeen);",
  "\"Case Passed\" letto sul fronte di discesa di \"Packing\" (par. 6.2.2.4)")
R("EQ(iStepInspection,6)OTE(TON_WindowCasePassed.I_xSensor);", "STEP 6: finestra lettura Case Passed")
R("InputFilter(TON_WindowCasePassed,I_DurationCasePassedWindow,0);")
R("XIC(TON_WindowCasePassed.Q_xSensor)[XIC(xCasePassedSeen) XIO(xCaseFinal_BAD) [OTL(xCaseFinal_GOOD) ,OTL(xRqResetConsecErr) ] "
  ",[XIO(xCasePassedSeen) ,XIC(xCaseFinal_BAD) ] [OTU(xCaseFinal_GOOD) ,OTL(xCaseFinal_BAD) ,OTL(xRqIncrementConsecErr) ] "
  ",OTL(xCamReadyForResultCollect) ,OTU(xCasePassedSeen) ,OTU(Q_xCaseAborted) ,OTU(xLastRowInspection) ,MOVE(0,iStepInspection) ];",
  "Esito cassa: buona solo con Case Passed e nessuno strato KO")
R("XIC(I_xCameraEnable)EQ(iStepInspection,1)XIO(PI_HW_xCamLayerDataValid)OTE(TON_TimeoutLayerDataValid.I_xSensor);",
  "Camera Timeout segnale \"Layer Data Valid\" - Case Infeed Vision System Timing Fault (par. 8.1.5)")
R("InputFilter(TON_TimeoutLayerDataValid,I_DelayFaultTimeoutLayerDataValid,0);")
R("XIC(TON_TimeoutLayerDataValid.Q_xSensor)ONS(Impulsi[4])[OTL(xAlmTimeoutLayerDataValid) ,OTL(iq_xPhaseStopRequest) "
  ",OTL(xCaseFinal_BAD) ,MOVE(0,iStepInspection) ,XIC(I_xZoneManagementActive) XIC(I_xTeTActive) OTL(iq_xRqCleanFillingZone) ];",
  "L'operatore deve liberare la stazione di riempimento -> Clear Pending Case")
R("XIC(I_xCameraEnable)EQ(iStepInspection,4)XIC(PI_HW_xPackingCase)OTE(TON_TimeoutPackingCaseDrop.I_xSensor);",
  "Camera Timeout caduta \"Packing\" dopo l'ultimo Layer Confirmed")
R("InputFilter(TON_TimeoutPackingCaseDrop,I_DelayFaultTimeoutPackingCase,0);")
R("XIC(TON_TimeoutPackingCaseDrop.Q_xSensor)ONS(Impulsi[6])[OTL(xAlmTimeoutPackingCase) ,OTL(iq_xPhaseStopRequest) "
  ",XIC(I_xZoneManagementActive) XIC(I_xTeTActive) OTL(iq_xRqCleanFillingZone) ];")
R("XIC(PI_HW_xCamLayerPassed)OTE(TON_StuckHighLayerPassed.I_xSensor);", "Fail Safe: segnali bloccati alti (par. 8.3.3)")
R("InputFilter(TON_StuckHighLayerPassed,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCamLayerDataValid)OTE(TON_StuckHighLayerDataValid.I_xSensor);")
R("InputFilter(TON_StuckHighLayerDataValid,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCasePassed)OTE(TON_StuckHighCasePassed.I_xSensor);")
R("InputFilter(TON_StuckHighCasePassed,I_DelayFaultStuckHigh,0);")
R("XIC(I_xCameraEnable)[XIC(TON_StuckHighLayerPassed.Q_xSensor) OTL(xAlmLayerPassedStuckHigh) "
  ",XIC(TON_StuckHighLayerDataValid.Q_xSensor) OTL(xAlmLayerDataValidStuckHigh) ,XIC(TON_StuckHighCasePassed.Q_xSensor) "
  "OTL(xAlmCasePassedStuckHigh) ];")
R("[XIC(xAlmLayerPassedStuckHigh) ,XIC(xAlmLayerDataValidStuckHigh) ,XIC(xAlmCasePassedStuckHigh) ]OTL(iq_xPhaseStopRequest);")
R("[[XIC(xRqResetConsecErr) ,XIC(xAlmTooMuchErrors) ,XIO(I_xCameraEnable) ,XIC(I_xFirstScan) ] OTE(xResetCounter) "
  ",CounterOnWard(ConsecErrCamera,xRqIncrementConsecErr,xResetCounter,ConsecErrNumCamera) ,XIC(I_xCameraEnable) "
  "GT(I_iMaxConsecutiveBadChec,0) GE(ConsecErrNumCamera,I_iMaxConsecutiveBadChec) [OTL(xAlmTooMuchErrors) "
  ",OTL(iq_xPhaseStopRequest) ] ];", "Case Infeed Vision System Consecutive Faults (casse KO consecutive)")
R("[OTU(xRqIncrementConsecErr) ,OTU(xRqResetConsecErr) ];", "Rq incremento/reset scarti consecutivi")
R("XIC(I_xAlarmReset)[XIO(TON_TimeoutLayerDataValid.Q_xSensor) OTU(xAlmTimeoutLayerDataValid) ,XIO(PI_HW_xCamLayerDataValid) "
  "OTU(xAlmLayerDataValidUnexpected) ,XIO(TON_StuckHighLayerPassed.Q_xSensor) OTU(xAlmLayerPassedStuckHigh) "
  ",XIO(TON_StuckHighLayerDataValid.Q_xSensor) OTU(xAlmLayerDataValidStuckHigh) ,XIO(TON_StuckHighCasePassed.Q_xSensor) "
  "OTU(xAlmCasePassedStuckHigh) ,XIO(TON_TimeoutPackingCaseDrop.Q_xSensor) OTU(xAlmTimeoutPackingCase) ,OTU(xAlmTooMuchErrors) ];",
  "Reset allarmi (condizione rientrata + reset operatore)")
R("[XIC(xAlmTimeoutLayerDataValid) OTE(Q_ALRM_CamTimeoutLayerDataValid) ,XIC(xAlmLayerDataValidUnexpected) "
  "OTE(Q_ALRM_CamLayerDataValidUnexpected) ,XIC(xAlmLayerPassedStuckHigh) OTE(Q_ALRM_CamLayerPassedStuckHigh) "
  ",XIC(xAlmLayerDataValidStuckHigh) OTE(Q_ALRM_CamLayerDataValidStuckHigh) ,XIC(xAlmCasePassedStuckHigh) "
  "OTE(Q_ALRM_CamCasePassedStuckHigh) ,XIC(xAlmTimeoutPackingCase) OTE(Q_ALRM_CamTimeoutPackingCase) ,XIC(xAlmTooMuchErrors) "
  "OTE(Q_ALRM_CamTooMuchErrors) ];", "Uscite allarmi")
R("NOP();", "*** GESTIONE ZONE: Clear Pending Case / Clear Formed Case / Clear Casepacker (par. 6.2.1.4-6, 8.3.1) ***")
R("[XIC(I_xCameraEnable) ONS(Impulsi[8]) ,XIC(I_xChangeFormatInProgress) ONS(Impulsi[9]) ,XIC(I_xFirstScan) "
  ",XIC(I_xEmergencyStop) ONS(Impulsi[10]) ]XIC(I_xCameraEnable)XIC(I_xZoneManagementActive)OTL(iq_xRqClearCasepacker);",
  "Clear Casepacker: abilitazione camera / cambio formato / power strike - reboot / emergenza")
R("XIC(I_xFillingClosingZoneGuardsOpen)[OTE(xZoneGuardOpen) ,ONS(Impulsi[11]) XIC(I_xTeTActive) XIC(I_xZoneManagementActive) "
  "[XIC(I_xConditionProductPresenceInFIllingZone) OTL(iq_xRqCleanFillingZone) ,XIC(I_xConditionProductPresenceInClosingZone) "
  "OTL(iq_xRqCleanClosingZone) ] ];", "Apertura porte con prodotto in zona (par. 8.3.1, ultimo capoverso)")
R("XIC(iq_xRqClearCasepacker)[OTU(iq_xRqCleanFillingZone) ,OTU(iq_xRqCleanClosingZone) ];",
  "Clear Casepacker comprende Clear Pending e Clear Formed")
R("[XIC(iq_xRqCleanFillingZone) [OTL(iq_MSGRemoveProductsFromFillingZone) ,OTL(iq_xMcMovementsInhibit) ] "
  ",XIC(iq_xRqCleanClosingZone) [OTL(iq_MSGRemoveProductsFromClosingZone) ,OTL(iq_xMcMovementsInhibit) ] "
  ",XIC(iq_xRqClearCasepacker) [OTL(iq_MSGRemoveProductsFromFillingZone) ,OTL(iq_MSGRemoveProductsFromClosingZone) "
  ",OTL(iq_xMcMovementsInhibit) ] ];", "Inibizione movimenti macchina")
R("[[XIC(xZoneGuardOpen) ,XIC(I_xCleaningFillingZoneNotCompleted) ] OTE(xResetFillingZoneInhibition) "
  ",[XIC(xZoneGuardOpen) ,XIC(I_xCleaningClosingZoneNotCompleted) ] OTE(xResetClosingZoneInhibition) "
  ",[XIC(xZoneGuardOpen) ,XIC(I_xCleaningCasepackerNotCompleted) ] OTE(xResetCasepackerInhibition) ];",
  "Inibizione dei segnali di clear al sistema di visione (zona non ancora svuotata o porte aperte)")
R("[XIC(iq_xRqCleanFillingZone) OTE(Q_ALRM_RemoveCaseFromPackingPos) ,XIC(iq_xRqCleanClosingZone) "
  "OTE(Q_ALRM_RemoveCaseFromFormedArea) ,XIC(iq_xRqClearCasepacker) OTE(Q_ALRM_ClearCasepacker) ];",
  "Allarmi di svuotamento: il segnale di clear parte quando la zona e' vuota e l'operatore resetta l'allarme")
R("XIC(iq_xRqCleanFillingZone)XIO(xResetFillingZoneInhibition)XIC(I_xAlarmReset)XIO(xClearPendingSending)"
  "[OTL(xClearPendingSending) ,OTE(TOFF_ClearPendingCase.I_xSensor) ];", "Clear Pending Case")
R("InputFilter(TOFF_ClearPendingCase,0,I_DurationClearPendingCase);")
R("XIC(TOFF_ClearPendingCase.Q_xSensor)OTE(PQ_HW_xClearPendingCaseZone);", "Physical Output - CLEAR PENDING CASE")
R("XIC(xClearPendingSending)XIO(TOFF_ClearPendingCase.Q_xSensor)XIO(TOFF_ClearPendingCase.I_xSensor)"
  "[OTU(xClearPendingSending) ,OTU(iq_xRqCleanFillingZone) ,OTL(iq_xResetCameraRq) ];")
R("XIC(iq_xRqCleanClosingZone)XIO(xResetClosingZoneInhibition)XIC(I_xAlarmReset)XIO(xClearFormedSending)"
  "[OTL(xClearFormedSending) ,OTE(TOFF_ClearFormedCase.I_xSensor) ];", "Clear Formed Case")
R("InputFilter(TOFF_ClearFormedCase,0,I_DurationClearFormedCase);")
R("XIC(TOFF_ClearFormedCase.Q_xSensor)OTE(PQ_HW_xClearFormedCaseZone);", "Physical Output - CLEAR FORMED CASE")
R("XIC(xClearFormedSending)XIO(TOFF_ClearFormedCase.Q_xSensor)XIO(TOFF_ClearFormedCase.I_xSensor)"
  "[OTU(xClearFormedSending) ,OTU(iq_xRqCleanClosingZone) ];")
R("XIC(iq_xRqClearCasepacker)XIO(xResetCasepackerInhibition)XIC(I_xAlarmReset)XIO(xClearCasepackerSending)"
  "[OTL(xClearCasepackerSending) ,OTE(TOFF_ClearCasepacker.I_xSensor) ];", "Clear Casepacker")
R("InputFilter(TOFF_ClearCasepacker,0,I_DurationClearCasepacker);")
R("XIC(TOFF_ClearCasepacker.Q_xSensor)OTE(PQ_HW_xClearCasepacker);", "Physical Output - CLEAR CASEPACKER")
R("XIC(xClearCasepackerSending)XIO(TOFF_ClearCasepacker.Q_xSensor)XIO(TOFF_ClearCasepacker.I_xSensor)"
  "[OTU(xClearCasepackerSending) ,OTU(iq_xRqClearCasepacker) ,OTU(iq_xRqCleanFillingZone) ,OTU(iq_xRqCleanClosingZone) "
  ",OTL(iq_xResetCameraRq) ];")
R("NOP();", "*** STATI E RISULTATI ***")
R("XIC(I_xCameraEnable)OTE(Q_xCameraEnabled);", "Camera abilitata")
R("NE(iStepInspection,0)OTE(Q_xCamElaborationInProgress);", "Elaborazione risultato Cassa buona/scarto da Camera in corso")
R("[EQ(iStepInspection,4) ,EQ(iStepInspection,6) ]OTE(Q_xExpectingPackingCaseSignalToDrop);",
  "Waiting for \"Packing\" signal to Drop")
R("XIC(I_xCaseFilled)ONS(Impulsi[12])XIC(I_xCameraEnable)OTL(Q_xCaseReadyForResultCollection);", "Case Ready for Result Collection")
R("XIO(I_xCaseFilled)ONS(Impulsi[13])OTU(Q_xCaseReadyForResultCollection);")
R("XIC(Q_xCaseReadyForResultCollection)XIC(xCamReadyForResultCollect)ONS(Impulsi[14])XIC(I_xCameraEnable)"
  "[XIO(xCaseFinal_BAD) XIC(xCaseFinal_GOOD) OTE(Q_xCam_CaseFinal_Ok) ,[XIC(xCaseFinal_BAD) ,XIO(xCaseFinal_GOOD) ] "
  "OTE(Q_xCam_CaseFinal_NotOk) ,OTU(xCaseFinal_GOOD) ,OTU(xCaseFinal_BAD) ,OTU(xCamReadyForResultCollect) "
  ",OTU(Q_xCaseReadyForResultCollection) ];", "Cassa buona / scarto da Camera")
R("[[XIC(I_xManualResetRowCountExecuted) ,XIO(I_xCameraEnable) ,XIC(I_xFirstScan) ] OTL(iq_xResetCameraRq) "
  ",[XIO(I_xCameraEnable) ,XIO(I_xZoneManagementActive) ,XIO(I_xTeTActive) ] [OTU(iq_xRqCleanFillingZone) "
  ",OTU(iq_xRqCleanClosingZone) ,OTU(iq_xRqClearCasepacker) ] ];", "Cam Rq Reset Camera")

# =====================================================================================================
# AOI 2 - VisionSystem_Cam2 : Case Label Vision System (CLVS)
# =====================================================================================================
C2 = AOI("VisionSystem_Cam2",
         "Case Label Vision System (CLVS): trigger, Data Valid, Pass/Fail Result, Serialization Data Failure "
         "(tabella 6.2.2.8), Station Ready, Clear Formed Case zona etichettatura. " + REF_C)
C2.inp("PI_HW_xCamDataValid", "BOOL", "Physical Input - DATA VALID")
C2.inp("PI_HW_xCamPassFailResult", "BOOL", "Physical Input - PASS/FAIL RESULT")
C2.inp("PI_HW_xCamSerializationDataFailure", "BOOL", "Physical Input - SERIALIZATION DATA FAILURE (High with Pass/Fail High = good)")
C2.inp("I_DelayPhysicalTrigger", "DINT", "TON delay physical signal \"Trigger Camera\" (Trigger Delay Preset) [ms]")
C2.inp("I_DurationPhysicalTrigger", "DINT", "TOFF duration physical signal \"Trigger Camera\" (20-100) [ms]")
C2.inp("I_DelayTimeoutDataValid", "DINT", "TON Timeout signal \"Data Valid\" (Data Valid Timer Preset) [ms]")
C2.inp("I_DelayFaultStuckHigh", "DINT", "TON signal stuck high (Fail Safe, par. 8.3.3) [ms]")
C2.inp("I_DurationClearFormedCase", "DINT", "TOFF duration physical signal \"Clear Formed Case\" (100) [ms]")
C2.inp("I_xCameraEnable", "BOOL", "Cam Enable (Case Mode 1)")
C2.inp("I_xCameraWorking", "BOOL", "Cam Working: physical input STATION READY")
C2.inp("I_xTeTActive", "BOOL", "T&T Active")
C2.inp("I_xZoneManagementActive", "BOOL", "Zones Management Active")
C2.inp("I_xCameraRqTrigger", "BOOL", "Richiesta di Trigger per foto da Camera")
C2.inp("I_xLabelingZoneGuardsOpen", "BOOL", "Guards open of Labeling Zone")
C2.inp("I_xCondProductPresenceInZone", "BOOL", "Condizioni per cui sono presenti prodotti, eventualmente da rimuovere, all'interno della zona")
C2.inp("I_xCleanLabelingZoneNotCompletedCondi", "BOOL", "Conditions for Labeling Zone cleaning not completed")
C2.inp("I_xCasesInMachine", "BOOL", "Cases in process between packing position and CLVS")
C2.inp("I_xFirstScan", "BOOL", "First scan")
C2.inp("I_xAlarmReset", "BOOL", "Alarm reset (rising edge)")
C2.inp("I_iMaxConsecutiveBadChec", "DINT", "Number consecutive errors from camera (0 = function disabled)")
C2.io("iq_xRqCleanLabelingZone", "BOOL", "Rq Clean Labeling Zone -> Clear Formed Case")
C2.io("iq_MSGRemoveProductsFromLabelingZone", "BOOL", "MSG: Remove Full cases, label in Labeling Zone and Reset case shift")
C2.io("iq_xRqClearCasepacker", "BOOL", "Rq Clear Casepacker (Station Ready drop)")
C2.io("iq_xResetCameraRq", "BOOL", "Rq Reset Camera")
C2.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
C2.io("iq_xMcMovementsInhibit", "BOOL", "Inhibition machine movements")
C2.out("PQ_HW_xCamTrigger", "BOOL", "Physical Output - CASE LABEL VISION SYSTEM TRIGGER")
C2.out("PQ_HW_xClearFormedCase", "BOOL", "Physical Output - CLEAR FORMED CASE (cases in labeling zone)")
C2.out("Q_xCameraEnabled", "BOOL", "Camera Enabled")
C2.out("Q_xCamElaborationInProgress", "BOOL", "Camera inspection In Progress")
C2.out("Q_xCam_CaseFinal_Ok", "BOOL", "Inspection Good from Camera")
C2.out("Q_xCam_CaseFinal_NotOk", "BOOL", "Inspection Bad from Camera (case to be ejected)")
C2.out("Q_ALRM_StationNotReady", "BOOL", "ALRM: Case Label Vision System Not Ready")
C2.out("Q_WRNG_CamTimingFault", "BOOL", "WRNG: Case Label Vision System Timing Fault")
C2.out("Q_ALRM_CamDataValidStuckHigh", "BOOL", "ALRM: Case Label Vision System Data Valid Signal Error")
C2.out("Q_ALRM_CamDataValidUnexpected", "BOOL", "ALRM: \"Data Valid\" unexpected")
C2.out("Q_ALRM_CamPassFailStuckHigh", "BOOL", "ALRM: Case Label Vision System Pass/Fail Result Signal Error")
C2.out("Q_ALRM_CamSerializationDataFailure", "BOOL", "ALRM: Case Label Serialization Data Failure")
C2.out("Q_ALRM_CamSerializationStuckHigh", "BOOL", "ALRM: Case Label Vision System Serialization Data Failure Signal Error")
C2.out("Q_ALRM_CamTooMuchErrors", "BOOL", "ALRM: Case Label Vision System Consecutive Faults")
C2.out("Q_ALRM_RemoveCaseFromFormedArea", "BOOL", "ALRM: Remove Case from Formed Case area (labeling zone)")
C2.loc("i_StepInspection", "DINT", "Sequence step: 0 idle, 1 wait Data Valid, 2 Data Valid high (result collection)")
C2.loc("Impulsi", "BOOL", "", 32)
for n, d in [("xRqTriggerMem", "Trigger request memorized"), ("xInspection_GOOD", "Cam Inspection Good"),
             ("xInspection_BAD", "Cam Inspection Bad"), ("xPassFailSeen", "Pass/Fail seen while Data Valid high"),
             ("xSerializationSeen", "Serialization Data Failure (high = data OK) seen while Data Valid high"), ("xRqResetConsecErr", ""), ("xRqIncrementConsecErr", ""),
             ("xResetCounter", ""), ("xZoneGuardOpen", ""),
             ("xResetLabelingZoneInhibition", "Inhibition signal \"Clear Formed Case\" to vision system"),
             ("xClearFormedSending", "Clear Formed Case being sent"),
             ("xAlmTimingFault", "Memory warning"), ("xAlmDataValidStuckHigh", "Memory alarm"),
             ("xAlmDataValidUnexpected", "Memory alarm"), ("xAlmPassFailStuckHigh", "Memory alarm"),
             ("xAlmSerializationDataFailure", "Memory alarm"), ("xAlmSerializationStuckHigh", "Memory alarm"),
             ("xAlmTooMuchErrors", "Memory alarm")]:
    C2.loc(n, "BOOL", d)
C2.loc("ConsecErrCamera", "CounterOnWard", "")
C2.loc("ConsecErrNumCamera", "DINT", "Consecutive errors from camera")
for n in ["TON_DelayPhysicalTrigger", "TOFF_PhysicalTrigger", "TON_TimeoutDataValid", "TON_StuckHighDataValid",
          "TON_StuckHighPassFail", "TON_StuckHighSerialization", "TOFF_ClearFormedCase"]:
    C2.loc(n, "InputFilter", "")
R = C2.rung
R("NOP();", REV + REF_C + " - par. 6.2.2.5-8, 6.5.2, 8.2, 8.3")
R("XIC(I_xCameraEnable)XIO(I_xCameraWorking)[OTE(Q_ALRM_StationNotReady) ,OTL(iq_xPhaseStopRequest) ];",
  "Camera non pronta: \"Station Ready\" basso, la macchina non parte (par. 6.2.2.7)")
R("XIC(I_xCameraEnable)XIO(I_xCameraWorking)ONS(Impulsi[0])XIO(I_xFirstScan)XIC(I_xCasesInMachine)XIC(I_xZoneManagementActive)"
  "OTL(iq_xRqClearCasepacker);", "Caduta inattesa di \"Station Ready\" con casse in macchina -> Clear Casepacker (par. 8.3.1.1)")
R("XIC(iq_xResetCameraRq)[MOVE(0,i_StepInspection) ,OTU(xRqTriggerMem) ,OTU(iq_xResetCameraRq) ];", "Rq Reset Camera")
R("XIC(I_xCameraRqTrigger)ONS(Impulsi[1])XIC(I_xCameraEnable)[NE(i_StepInspection,0) [OTL(xAlmTimingFault) ,OTL(xInspection_BAD) "
  ",MOVE(0,i_StepInspection) ] ,OTL(xRqTriggerMem) ];",
  "Richiesta trigger: se la cassa precedente non ha ancora il Data Valid viene scartata con warning (par. 6.2.2.6)")
R("XIC(xRqTriggerMem)EQ(i_StepInspection,0)XIC(I_xCameraEnable)OTE(TON_DelayPhysicalTrigger.I_xSensor);",
  "Physical Output - Trigger Cam: ritardo trigger (Trigger Delay Preset)")
R("InputFilter(TON_DelayPhysicalTrigger,I_DelayPhysicalTrigger,0);")
R("XIC(TON_DelayPhysicalTrigger.Q_xSensor)ONS(Impulsi[2])[OTE(TOFF_PhysicalTrigger.I_xSensor) ,OTU(xRqTriggerMem) "
  ",MOVE(1,i_StepInspection) ];")
R("InputFilter(TOFF_PhysicalTrigger,0,I_DurationPhysicalTrigger);")
R("XIC(TOFF_PhysicalTrigger.Q_xSensor)OTE(PQ_HW_xCamTrigger);", "Physical Output - TRIGGER (par. 6.5.2)")
R("XIC(I_xCameraEnable)XIC(PI_HW_xCamDataValid)ONS(Impulsi[5])NE(i_StepInspection,1)XIO(I_xFirstScan)"
  "[OTL(xAlmDataValidUnexpected) ,OTL(iq_xPhaseStopRequest) ,XIC(I_xZoneManagementActive) XIC(I_xTeTActive) "
  "OTL(iq_xRqCleanLabelingZone) ];", "Camera segnale \"Data Valid\" inaspettato")
R("EQ(i_StepInspection,1)XIC(PI_HW_xCamDataValid)[OTU(xPassFailSeen) ,OTU(xSerializationSeen) ,MOVE(2,i_StepInspection) ];",
  "STEP 1: fronte di salita di \"Data Valid\" (par. 6.2.2.6)")
R("EQ(i_StepInspection,2)[XIC(PI_HW_xCamPassFailResult) OTL(xPassFailSeen) ,XIC(PI_HW_xCamSerializationDataFailure) "
  "OTL(xSerializationSeen) ];", "STEP 2: Pass/Fail e SDF raccolti per tutta la durata di \"Data Valid\"")
R("EQ(i_StepInspection,2)XIO(PI_HW_xCamDataValid)XIO(PQ_HW_xCamTrigger)[XIC(xPassFailSeen) "
  "XIC(xSerializationSeen) [OTL(xInspection_GOOD) ,OTL(xRqResetConsecErr) ] ,XIC(xPassFailSeen) "
  "XIO(xSerializationSeen) [OTL(xInspection_BAD) ,OTL(xAlmSerializationDataFailure) ,OTL(iq_xPhaseStopRequest) "
  ",OTL(xRqIncrementConsecErr) ] ,XIO(xPassFailSeen) [OTL(xInspection_BAD) ,OTL(xRqIncrementConsecErr) ] "
  ",MOVE(0,i_StepInspection) ];",
  "STEP 2: tabella 6.2.2.8 alla fine di \"Data Valid\": PF alto + SDF alto = buona; "
  "PF alto + SDF basso = stop + allarme Serialization Data Failure + scarto; PF basso = scarto")
R("XIC(I_xCameraEnable)EQ(i_StepInspection,1)XIO(PI_HW_xCamDataValid)OTE(TON_TimeoutDataValid.I_xSensor);",
  "Camera Timeout segnale \"Data Valid\" - Case Label Vision System Timing Fault (par. 8.2.4)")
R("InputFilter(TON_TimeoutDataValid,I_DelayTimeoutDataValid,0);")
R("XIC(TON_TimeoutDataValid.Q_xSensor)ONS(Impulsi[4])[OTL(xAlmTimingFault) ,OTL(xInspection_BAD) ,MOVE(0,i_StepInspection) ];",
  "Warning + scarto della cassa, nessuno stop")
R("XIC(PI_HW_xCamDataValid)OTE(TON_StuckHighDataValid.I_xSensor);", "Fail Safe: segnali bloccati alti (par. 8.3.3)")
R("InputFilter(TON_StuckHighDataValid,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCamPassFailResult)OTE(TON_StuckHighPassFail.I_xSensor);")
R("InputFilter(TON_StuckHighPassFail,I_DelayFaultStuckHigh,0);")
R("XIC(PI_HW_xCamSerializationDataFailure)OTE(TON_StuckHighSerialization.I_xSensor);")
R("InputFilter(TON_StuckHighSerialization,I_DelayFaultStuckHigh,0);")
R("XIC(I_xCameraEnable)[XIC(TON_StuckHighDataValid.Q_xSensor) OTL(xAlmDataValidStuckHigh) ,XIC(TON_StuckHighPassFail.Q_xSensor) "
  "OTL(xAlmPassFailStuckHigh) ,XIC(TON_StuckHighSerialization.Q_xSensor) OTL(xAlmSerializationStuckHigh) ];")
R("[XIC(xAlmDataValidStuckHigh) ,XIC(xAlmPassFailStuckHigh) ,XIC(xAlmSerializationStuckHigh) ]OTL(iq_xPhaseStopRequest);")
R("[[XIC(xRqResetConsecErr) ,XIC(xAlmTooMuchErrors) ,XIO(I_xCameraEnable) ,XIC(I_xFirstScan) ] OTE(xResetCounter) "
  ",CounterOnWard(ConsecErrCamera,xRqIncrementConsecErr,xResetCounter,ConsecErrNumCamera) ,XIC(I_xCameraEnable) "
  "GT(I_iMaxConsecutiveBadChec,0) GE(ConsecErrNumCamera,I_iMaxConsecutiveBadChec) [OTL(xAlmTooMuchErrors) "
  ",OTL(iq_xPhaseStopRequest) ] ];", "Case Label Vision System Consecutive Faults: la cassa viene scartata e la macchina si ferma")
R("[OTU(xRqIncrementConsecErr) ,OTU(xRqResetConsecErr) ];")
R("XIC(I_xAlarmReset)[OTU(xAlmTimingFault) ,XIO(TON_StuckHighDataValid.Q_xSensor) OTU(xAlmDataValidStuckHigh) "
  ",XIO(PI_HW_xCamDataValid) OTU(xAlmDataValidUnexpected) ,XIO(TON_StuckHighPassFail.Q_xSensor) OTU(xAlmPassFailStuckHigh) "
  ",OTU(xAlmSerializationDataFailure) ,XIO(TON_StuckHighSerialization.Q_xSensor) OTU(xAlmSerializationStuckHigh) "
  ",OTU(xAlmTooMuchErrors) ];", "Reset allarmi")
R("[XIC(xAlmTimingFault) OTE(Q_WRNG_CamTimingFault) ,XIC(xAlmDataValidStuckHigh) OTE(Q_ALRM_CamDataValidStuckHigh) "
  ",XIC(xAlmDataValidUnexpected) OTE(Q_ALRM_CamDataValidUnexpected) ,XIC(xAlmPassFailStuckHigh) OTE(Q_ALRM_CamPassFailStuckHigh) "
  ",XIC(xAlmSerializationDataFailure) OTE(Q_ALRM_CamSerializationDataFailure) ,XIC(xAlmSerializationStuckHigh) "
  "OTE(Q_ALRM_CamSerializationStuckHigh) ,XIC(xAlmTooMuchErrors) OTE(Q_ALRM_CamTooMuchErrors) ];", "Uscite allarmi e warning")
R("NOP();", "*** GESTIONE ZONA ETICHETTATURA: Clear Formed Case (par. 6.2.1.5) ***")
R("XIC(I_xLabelingZoneGuardsOpen)[OTE(xZoneGuardOpen) ,ONS(Impulsi[11]) XIC(I_xTeTActive) XIC(I_xZoneManagementActive) "
  "XIC(I_xCondProductPresenceInZone) OTL(iq_xRqCleanLabelingZone) ];", "Apertura porte con casse in zona etichettatura")
R("XIC(iq_xRqClearCasepacker)OTU(iq_xRqCleanLabelingZone);", "Clear Casepacker comprende la zona etichettatura")
R("XIC(iq_xRqCleanLabelingZone)[OTL(iq_MSGRemoveProductsFromLabelingZone) ,OTL(iq_xMcMovementsInhibit) "
  ",OTE(Q_ALRM_RemoveCaseFromFormedArea) ];", "Inibizione movimenti macchina")
R("XIC(iq_xRqCleanLabelingZone)[XIC(xZoneGuardOpen) ,XIC(I_xCleanLabelingZoneNotCompletedCondi) ]OTE(xResetLabelingZoneInhibition);",
  "Inibizione del segnale di clear al sistema di visione")
R("XIC(iq_xRqCleanLabelingZone)XIO(xResetLabelingZoneInhibition)XIC(I_xAlarmReset)XIO(xClearFormedSending)"
  "[OTL(xClearFormedSending) ,OTE(TOFF_ClearFormedCase.I_xSensor) ];", "Clear Formed Case: zona vuota + reset operatore")
R("InputFilter(TOFF_ClearFormedCase,0,I_DurationClearFormedCase);")
R("XIC(TOFF_ClearFormedCase.Q_xSensor)OTE(PQ_HW_xClearFormedCase);", "Physical Output - CLEAR FORMED CASE")
R("XIC(xClearFormedSending)XIO(TOFF_ClearFormedCase.Q_xSensor)XIO(TOFF_ClearFormedCase.I_xSensor)"
  "[OTU(xClearFormedSending) ,OTU(iq_xRqCleanLabelingZone) ,OTL(iq_xResetCameraRq) ];")
R("NOP();", "*** STATI E RISULTATI ***")
R("XIC(I_xCameraEnable)OTE(Q_xCameraEnabled);", "Camera abilitata")
R("[NE(i_StepInspection,0) ,XIC(xRqTriggerMem) ]OTE(Q_xCamElaborationInProgress);",
  "Elaborazione risultato Cassa buona/scarto da Camera in corso")
R("XIC(xInspection_GOOD)[OTE(Q_xCam_CaseFinal_Ok) ,OTU(xInspection_GOOD) ];", "Cassa buona da Camera")
R("XIC(xInspection_BAD)[OTE(Q_xCam_CaseFinal_NotOk) ,OTU(xInspection_BAD) ];", "Cassa NON buona da Camera (scarto)")
R("[[XIO(I_xCameraEnable) ,XIC(I_xFirstScan) ] OTL(iq_xResetCameraRq) ,[XIO(I_xCameraEnable) ,XIO(I_xZoneManagementActive) ] "
  "OTU(iq_xRqCleanLabelingZone) ];", "Rq Reset Camera")

# =====================================================================================================
# AOI 3 - VisionSystem_GeneralManagement : modi di funzionamento cartonatrice + pallettizzatore
# =====================================================================================================
MODE_TABLE = ("Selettore unico OM_TeT_HMI_PB.iSelSerializationMode: "
              "0 = SES disabilitato (Cassa Modo 3 + Pallet Modo 5); "
              "1 = Cassa Modo 1 + Pallet Modo 1; 2 = Cassa Modo 1 + Pallet Modo 3; "
              "3 = Cassa Modo 2 + Pallet Modo 1; 4 = Cassa Modo 2 + Pallet Modo 3; "
              "5 = prodotto non serializzato: Cassa Modo 3 + Pallet Modo 2; "
              "6 = prodotto non serializzato: Cassa Modo 3 + Pallet Modo 4. "
              "Cassa: Modo 1 = CIVS + stampante + CLVS, Modo 2 = CIVS + stampante senza CLVS, Modo 3 = SES disabilitato. "
              "Pallet: Modo 1 = serializzato + scanner etichetta, Modo 2 = non serializzato, Modo 3 = serializzato + RFID/aggregazione MES, "
              "Modo 4 = non serializzato + RFID, Modo 5 = SES disabilitato.")
G = AOI("VisionSystem_GeneralManagement", "Gestione modi di funzionamento SES (cartonatrice 3 modi + pallettizzatore 5 modi, "
        "selettore unico 0..6 - tabella nel commento del rung 0) e Print Data Transfer Trigger.")
G.inp("I_iSelectedWorkingMode", "INT", "Working mode selected from HMI (0..6)")
G.inp("I_xAutomaticCycleActive", "BOOL", "Machine Automatic cycle active (mode change accepted only with cycle not active)")
G.inp("I_xRqPrintDataTransfer", "BOOL", "Rq Print Data Transfer: case left the packing position (Ready to Pack dropped)")
G.inp("I_DelayPrintDataTransfer", "DINT", "Delay Print Data Transfer Trigger after Ready to Pack drop (>=1000) [ms]")
G.inp("I_DurationPrintDataTransfer", "DINT", "TOFF duration physical signal \"Print Data Transfer Trigger\" (100) [ms]")
G.io("iq_MSG_VisionSystemDisabled", "BOOL", "WRNG: Vision system disabled")
G.io("iq_xPhaseStopRequest", "BOOL", "Request emergency with movement phase stop")
G.out("Q_xVisionSystemActive", "BOOL", "Vision system active (case or pallet)")
G.out("Q_xLabelerActiveFromVisionSystem", "BOOL", "Case label printer enabled from vision system (Case Mode 1 / 2)")
G.out("PQ_HW_xPrintDataTransferTrigger", "BOOL", "Physical Output - PRINT DATA TRANSFER TRIGGER (Case Label Download)")
G.out("Q_xTeTActive", "BOOL", "T&T active at case level (Case Mode 1 / 2)")
G.out("Q_xZoneManagementActive", "BOOL", "Zones management active (Case Mode 1 / 2)")
G.out("Q_xCaseMode1Active", "BOOL", "Case Mode 1: CIVS + case label printer + CLVS")
G.out("Q_xCaseMode2Active", "BOOL", "Case Mode 2: CIVS + case label printer, CLVS disabled")
G.out("Q_xCaseMode3Active", "BOOL", "Case Mode 3: SES disabled at case level")
G.out("Q_xCaseInfeedVisionEnabled", "BOOL", "Case Infeed Vision System enabled")
G.out("Q_xCaseLabelVisionEnabled", "BOOL", "Case Label Vision System enabled")
G.out("Q_xSerializedProduct", "BOOL", "Serialized product")
G.out("Q_xPalMode1Active", "BOOL", "Pallet Mode 1: serialized, pallet label hand scanner")
G.out("Q_xPalMode2Active", "BOOL", "Pallet Mode 2: non serialized")
G.out("Q_xPalMode3Active", "BOOL", "Pallet Mode 3: serialized, RFID pallet ID, aggregation to MES")
G.out("Q_xPalMode4Active", "BOOL", "Pallet Mode 4: non serialized, RFID pallet ID")
G.out("Q_xPalMode5Active", "BOOL", "Pallet Mode 5: SES disabled at pallet level")
G.out("Q_xPalletSESEnabled", "BOOL", "SES enabled at pallet level (Pallet Mode 1..4)")
G.out("Q_iActualWorkingMode", "INT", "Working mode active")
G.out("Q_xWorkingModeChanged", "BOOL", "Pulse: working mode changed")
G.out("Q_ALRM_InvalidWorkingMode", "BOOL", "ALRM: invalid working mode selection")
G.loc("Impulsi", "BOOL", "", 32)
G.loc("iPrevWorkingMode", "INT", "Working mode previous scan")
G.loc("xRqPrintDataTransferMem", "BOOL", "Print Data Transfer request memorized")
G.loc("TON_DelayPrintDataTransfer", "InputFilter", "")
G.loc("TOFF_PrintDataTransfer", "InputFilter", "")
R = G.rung
R("NOP();", REV + MODE_TABLE)
R("XIO(I_xAutomaticCycleActive)MOVE(I_iSelectedWorkingMode,Q_iActualWorkingMode);",
  "Il modo selezionato diventa attivo solo a ciclo automatico fermo")
R("[LT(Q_iActualWorkingMode,0) ,GT(Q_iActualWorkingMode,6) ][OTE(Q_ALRM_InvalidWorkingMode) ,OTL(iq_xPhaseStopRequest) ];",
  "Modo non valido: tutto disabilitato")
R("NE(Q_iActualWorkingMode,iPrevWorkingMode)[OTE(Q_xWorkingModeChanged) ,MOVE(Q_iActualWorkingMode,iPrevWorkingMode) ];",
  "Cambio modo")
R("[EQ(Q_iActualWorkingMode,1) ,EQ(Q_iActualWorkingMode,2) ]OTE(Q_xCaseMode1Active);", "Cassa Modo 1")
R("[EQ(Q_iActualWorkingMode,3) ,EQ(Q_iActualWorkingMode,4) ]OTE(Q_xCaseMode2Active);", "Cassa Modo 2")
R("XIO(Q_xCaseMode1Active)XIO(Q_xCaseMode2Active)OTE(Q_xCaseMode3Active);", "Cassa Modo 3 (SES disabilitato)")
R("[EQ(Q_iActualWorkingMode,1) ,EQ(Q_iActualWorkingMode,3) ]OTE(Q_xPalMode1Active);", "Pallet Modo 1")
R("EQ(Q_iActualWorkingMode,5)OTE(Q_xPalMode2Active);", "Pallet Modo 2")
R("[EQ(Q_iActualWorkingMode,2) ,EQ(Q_iActualWorkingMode,4) ]OTE(Q_xPalMode3Active);", "Pallet Modo 3")
R("EQ(Q_iActualWorkingMode,6)OTE(Q_xPalMode4Active);", "Pallet Modo 4")
R("XIO(Q_xPalMode1Active)XIO(Q_xPalMode2Active)XIO(Q_xPalMode3Active)XIO(Q_xPalMode4Active)OTE(Q_xPalMode5Active);",
  "Pallet Modo 5 (SES disabilitato)")
R("[XIC(Q_xCaseMode1Active) ,XIC(Q_xCaseMode2Active) ][OTE(Q_xCaseInfeedVisionEnabled) ,OTE(Q_xLabelerActiveFromVisionSystem) "
  ",OTE(Q_xTeTActive) ,OTE(Q_xZoneManagementActive) ,OTE(Q_xSerializedProduct) ];",
  "Cassa Modo 1 / 2: CIVS, stampante etichette, gestione zone")
R("XIC(Q_xCaseMode1Active)OTE(Q_xCaseLabelVisionEnabled);", "CLVS solo in Cassa Modo 1")
R("XIO(Q_xPalMode5Active)OTE(Q_xPalletSESEnabled);")
R("[XIC(Q_xTeTActive) ,XIC(Q_xPalletSESEnabled) ]OTE(Q_xVisionSystemActive);", "Vision system active")
R("XIC(I_xAutomaticCycleActive)XIO(Q_xVisionSystemActive)OTE(iq_MSG_VisionSystemDisabled);", "WRNG: Vision system disabled")
R("XIC(I_xRqPrintDataTransfer)XIC(Q_xLabelerActiveFromVisionSystem)OTL(xRqPrintDataTransferMem);",
  "Print Data Transfer Trigger: almeno 1 s dopo la caduta di Ready to Pack, prima della chiudicartoni (par. 6.2.1.3)")
R("XIC(xRqPrintDataTransferMem)OTE(TON_DelayPrintDataTransfer.I_xSensor);")
R("InputFilter(TON_DelayPrintDataTransfer,I_DelayPrintDataTransfer,0);")
R("XIC(TON_DelayPrintDataTransfer.Q_xSensor)ONS(Impulsi[0])[OTE(TOFF_PrintDataTransfer.I_xSensor) ,OTU(xRqPrintDataTransferMem) ];")
R("InputFilter(TOFF_PrintDataTransfer,0,I_DurationPrintDataTransfer);")
R("XIC(TOFF_PrintDataTransfer.Q_xSensor)OTE(PQ_HW_xPrintDataTransferTrigger);", "Physical Output - PRINT DATA TRANSFER TRIGGER")
R("XIO(Q_xLabelerActiveFromVisionSystem)OTU(xRqPrintDataTransferMem);")

AOIS = [C1, C2, G]

# =====================================================================================================
# Chiamate e routine del programma CPH2_RP4_OM_TeT
# =====================================================================================================
P = "OM_TeT.Physical_Input."
Q = "OM_TeT.Physical_Output."
CM = "CM_VisionSystem."

CALL_G = G.call("VisionSystem_GeneralManagement", {
    "I_iSelectedWorkingMode": "OM_TeT_HMI_PB.iSelSerializationMode", "I_xAutomaticCycleActive": "BB.Automatic_CycleActive",
    "I_xRqPrintDataTransfer": CM + "xRqPrintDataTransfer", "I_DelayPrintDataTransfer": "diPar_PrintDataTransferDelay",
    "I_DurationPrintDataTransfer": "100", "iq_MSG_VisionSystemDisabled": "WRNG[50]",
    "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop", "Q_xVisionSystemActive": "OM_TeT.OUT_Machine.xVisionSystemActive",
    "Q_xLabelerActiveFromVisionSystem": "OM_TeT.OUT_Machine.xLabellerEnableFromVisionSystem",
    "PQ_HW_xPrintDataTransferTrigger": Q + "xCaseLabelDownload", "Q_xTeTActive": "OM_TeT.OUT_Machine.xTeTEnabled",
    "Q_xZoneManagementActive": "OM_TeT.OUT_Machine.xZonesManagementActive",
    "Q_xCaseMode1Active": "OM_TeT.OUT_Machine.xCaseMode1Active", "Q_xCaseMode2Active": "OM_TeT.OUT_Machine.xCaseMode2Active",
    "Q_xCaseMode3Active": "OM_TeT.OUT_Machine.xCaseMode3Active",
    "Q_xCaseInfeedVisionEnabled": "OM_TeT.OUT_Machine.xCaseInfeedVisionEnabled",
    "Q_xCaseLabelVisionEnabled": "OM_TeT.OUT_Machine.xCaseLabelVisionEnabled",
    "Q_xSerializedProduct": "OM_TeT.OUT_Machine.xSerializedProduct",
    "Q_xPalMode1Active": "OM_TeT.OUT_Pal.xMode1Active", "Q_xPalMode2Active": "OM_TeT.OUT_Pal.xMode2Active",
    "Q_xPalMode3Active": "OM_TeT.OUT_Pal.xMode3Active", "Q_xPalMode4Active": "OM_TeT.OUT_Pal.xMode4Active",
    "Q_xPalMode5Active": "OM_TeT.OUT_Pal.xMode5Active", "Q_xPalletSESEnabled": "OM_TeT.OUT_Machine.xPalletSESEnabled",
    "Q_iActualWorkingMode": "OM_TeT.OUT_Machine.iActualWorkingMode", "Q_xWorkingModeChanged": CM + "xWorkingModeChanged",
    "Q_ALRM_InvalidWorkingMode": "ALRM[470]"})

CALL_C1 = C1.call("VisionSystem_Cam1", {
    "PI_HW_xCamLayerDataValid": P + "xCamInfeedLayerDataValid", "PI_HW_xCamLayerPassed": P + "xCamInfeedLayerPassed",
    "PI_HW_xPackingCase": P + "xCamInfeedPackingCase", "PI_HW_xCasePassed": P + "xCamInfeedCasePassed",
    "I_DelayPhysicalTrigger": "diPar_CIVS_TriggerDelay", "I_DurationPhysicalTrigger": "diPar_CIVS_TriggerDuration",
    "I_DurationLayerConfirmSignal": "150", "I_DelayFaultTimeoutLayerDataValid": "diPar_CIVS_DataValidTimeout",
    "I_DelayFaultTimeoutPackingCase": "3000", "I_DurationCasePassedWindow": "200",
    "I_DelayFaultStuckHigh": "diPar_SignalStuckHighTime", "I_DurationClearPendingCase": "150",
    "I_DurationClearFormedCase": "150", "I_DurationClearCasepacker": "150",
    "I_xCameraEnable": CM + "xCamRowEnable", "I_xTeTActive": "OM_TeT.OUT_Machine.xTeTEnabled",
    "I_xZoneManagementActive": "OM_TeT.OUT_Machine.xZonesManagementActive", "I_xCameraRqTrigger": "OM_TeT.IN_CaseF.xRqTriggerCamRow",
    "I_xCaseFilled": "xCaseFilled", "I_xFillingClosingZoneGuardsOpen": CM + "xFillingClosingZoneGuardsOpen",
    "I_xConditionProductPresenceInFIllingZone": CM + "xFillingZoneProductPresence",
    "I_xCleaningFillingZoneNotCompleted": CM + "xFillingZoneCleanNotCompleted",
    "I_xConditionProductPresenceInClosingZone": CM + "xClosingZoneProductPresence",
    "I_xCleaningClosingZoneNotCompleted": CM + "xClosingZoneCleanNotCompleted",
    "I_xCleaningCasepackerNotCompleted": CM + "xCasepackerCleanNotCompleted",
    "I_xManualResetRowCountExecuted": "OM_TeT.IN_CaseF.xRowsResetDone", "I_xProcessingLastRow": "OM_TeT.IN_CaseF.xLastRow",
    "I_xFirstScan": "BB.FirstScan", "I_xChangeFormatInProgress": "BB.SizeChange_InProgress",
    "I_xEmergencyStop": "BB.Rq_EmergencyImmediateStop", "I_xAlarmReset": "BB.Alarm_ResetRisingEdge",
    "I_iMaxConsecutiveBadChec": "SYS.N[54]", "I_NumberRetry": "iPar_CIVS_NumberRetry",
    "iq_xRqCleanFillingZone": "OM_TeT.IN_CaseF.xRqCleanFillingZone", "iq_MSGRemoveProductsFromFillingZone": "MSG[31]",
    "iq_xRqCleanClosingZone": "OM_TeT.IN_CaseF.xRqCleanFormedCaseZone", "iq_MSGRemoveProductsFromClosingZone": "MSG[31]",
    "iq_xRqClearCasepacker": "OM_TeT.IN_CaseF.xRqClearCasepacker", "iq_xResetCameraRq": CM + "xCam1RqReset",
    "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop", "iq_xMcMovementsInhibit": CM + "xRqAutomaticCycleInhibition",
    "PQ_HW_xCamTrigger": Q + "xCamRowTrigger", "PQ_HW_xRowConfirm": Q + "xLayerConfirm",
    "PQ_HW_xClearPendingCaseZone": Q + "xClearPendingCaseZone", "PQ_HW_xClearFormedCaseZone": CM + "xCam1ClearFormedCase",
    "PQ_HW_xClearCasepacker": Q + "xClearCasePacker", "Q_xCameraEnabled": "OM_TeT.OUT_CaseP.xPos1Enabled",
    "Q_xCamElaborationInProgress": "OM_TeT.OUT_CaseF.xCameraRowElaborationInProgress",
    "Q_xCaseReadyForResultCollection": CM + "xCaseReadyForResultCollection",
    "Q_xCam_CaseFinal_Ok": "OM_TeT.OUT_CaseP.xPos1CheckOK", "Q_xCam_CaseFinal_NotOk": "OM_TeT.OUT_CaseP.xPos1CheckNoOK",
    "Q_xExpectingPackingCaseSignalToDrop": "OM_TeT.IN_CaseF.xExpectingPackingCaseSignalToDrop",
    "Q_xCaseAborted": "OM_TeT.OUT_CaseF.xCaseAbortedForwardProcess",
    "Q_ALRM_CamTimeoutLayerDataValid": "ALRM[453]", "Q_ALRM_CamLayerDataValidUnexpected": "ALRM[454]",
    "Q_ALRM_CamLayerPassedStuckHigh": "ALRM[455]", "Q_ALRM_CamLayerDataValidStuckHigh": "ALRM[463]",
    "Q_ALRM_CamCasePassedStuckHigh": "ALRM[456]", "Q_ALRM_CamTimeoutPackingCase": "ALRM[465]",
    "Q_ALRM_CamTooMuchErrors": "ALRM[457]", "Q_ALRM_RemoveCaseFromPackingPos": "ALRM[467]",
    "Q_ALRM_RemoveCaseFromFormedArea": CM + "xAuxALRMRemoveFormedCase1", "Q_ALRM_ClearCasepacker": "ALRM[469]"})

CALL_C2 = C2.call("VisionSystem_Cam2", {
    "PI_HW_xCamDataValid": P + "xCamLabelDataValid", "PI_HW_xCamPassFailResult": P + "xCamLabelPassFailResult",
    "PI_HW_xCamSerializationDataFailure": P + "xCamLabelSerializationDataFailure",
    "I_DelayPhysicalTrigger": "diPar_CLVS_TriggerDelay", "I_DurationPhysicalTrigger": "diPar_CLVS_TriggerDuration",
    "I_DelayTimeoutDataValid": "diPar_CLVS_DataValidTimeout", "I_DelayFaultStuckHigh": "diPar_SignalStuckHighTime",
    "I_DurationClearFormedCase": "150", "I_xCameraEnable": CM + "xCamLabelEnable", "I_xCameraWorking": CM + "xCamLabelWorking",
    "I_xTeTActive": "OM_TeT.OUT_Machine.xTeTEnabled", "I_xZoneManagementActive": "OM_TeT.OUT_Machine.xZonesManagementActive",
    "I_xCameraRqTrigger": CM + "xCameraLabelRqTrigger", "I_xLabelingZoneGuardsOpen": CM + "xLabelingZoneGuardsOpen",
    "I_xCondProductPresenceInZone": CM + "xConditionCleaningLabelingArea",
    "I_xCleanLabelingZoneNotCompletedCondi": CM + "xLabelingZoneCleanNotCompleted",
    "I_xCasesInMachine": CM + "xCasesInCaseMachine", "I_xFirstScan": "BB.FirstScan",
    "I_xAlarmReset": "BB.Alarm_ResetRisingEdge", "I_iMaxConsecutiveBadChec": "SYS.N[128]",
    "iq_xRqCleanLabelingZone": "OM_TeT.IN_Outfeed.xRqCleanLabellerZone", "iq_MSGRemoveProductsFromLabelingZone": "MSG[29]",
    "iq_xRqClearCasepacker": "OM_TeT.IN_CaseF.xRqClearCasepacker", "iq_xResetCameraRq": CM + "xCam2RqReset",
    "iq_xPhaseStopRequest": "BB.Rq_EmergencyPhaseStop", "iq_xMcMovementsInhibit": CM + "xRqAutomaticCycleInhibition",
    "PQ_HW_xCamTrigger": Q + "xCamLabelTrigger", "PQ_HW_xClearFormedCase": CM + "xCam2ClearFormedCase",
    "Q_xCameraEnabled": "OM_TeT.OUT_Outfeed.xPos4Enabled",
    "Q_xCamElaborationInProgress": "OM_TeT.OUT_Outfeed.xCameraLabelElaborationInProgress",
    "Q_xCam_CaseFinal_Ok": "OM_TeT.OUT_Outfeed.xPos4CheckOK", "Q_xCam_CaseFinal_NotOk": "OM_TeT.OUT_Outfeed.xPos4CheckNoOK",
    "Q_ALRM_StationNotReady": "ALRM[458]", "Q_WRNG_CamTimingFault": "WRNG[26]", "Q_ALRM_CamDataValidStuckHigh": "ALRM[459]",
    "Q_ALRM_CamDataValidUnexpected": "ALRM[460]", "Q_ALRM_CamPassFailStuckHigh": "ALRM[461]",
    "Q_ALRM_CamSerializationDataFailure": "ALRM[462]", "Q_ALRM_CamSerializationStuckHigh": "ALRM[466]",
    "Q_ALRM_CamTooMuchErrors": "ALRM[464]", "Q_ALRM_RemoveCaseFromFormedArea": CM + "xAuxALRMRemoveFormedCase2"})

TT = "OM_TeT."
ROUT_MODES = [
    ("Protezione parametri HMI: un timeout a 0 farebbe scattare subito l'allarme/scarto",
     "[LT(diPar_CIVS_DataValidTimeout,100) MOVE(3000,diPar_CIVS_DataValidTimeout) ,LT(diPar_CLVS_DataValidTimeout,100) "
     "MOVE(3000,diPar_CLVS_DataValidTimeout) ,LT(diPar_SignalStuckHighTime,500) MOVE(3000,diPar_SignalStuckHighTime) "
     ",LT(diPar_PrintDataTransferDelay,1000) MOVE(1000,diPar_PrintDataTransferDelay) ,LT(diPar_CIVS_TriggerDelay,0) "
     "MOVE(0,diPar_CIVS_TriggerDelay) ,LT(diPar_CLVS_TriggerDelay,0) MOVE(0,diPar_CLVS_TriggerDelay) ,LT(iPar_CIVS_NumberRetry,0) "
     "MOVE(0,iPar_CIVS_NumberRetry) ,GT(iPar_CIVS_NumberRetry,10) MOVE(10,iPar_CIVS_NumberRetry) ,LT(diPar_CIVS_TriggerDuration,20) "
     "MOVE(100,diPar_CIVS_TriggerDuration) ,LT(diPar_CLVS_TriggerDuration,20) MOVE(100,diPar_CLVS_TriggerDuration) ];"),
    ("*** VISION SYSTEM - MODI DI FUNZIONAMENTO ***  " + MODE_TABLE,
     "XIO(" + Q + "xReadyToPackCase)ONS(" + CM + "axTrig[10])XIO(BB.FirstScan)XIO(OM_TeT.IN_CaseF.xRqCleanFillingZone)"
     "XIO(OM_TeT.IN_CaseF.xRqClearCasepacker)OTE(" + CM + "xRqPrintDataTransfer);"),
    ("", CALL_G),
    ("Bit modi pallet anche in OUT_Machine (usati da RFID e logiche pallet esistenti)",
     "[XIC(OM_TeT.OUT_Pal.xMode1Active) OTE(OM_TeT.OUT_Machine.xMode1Active) ,XIC(OM_TeT.OUT_Pal.xMode2Active) "
     "OTE(OM_TeT.OUT_Machine.xMode2Active) ,XIC(OM_TeT.OUT_Pal.xMode3Active) OTE(OM_TeT.OUT_Machine.xMode3Active) "
     ",XIC(OM_TeT.OUT_Pal.xMode4Active) OTE(OM_TeT.OUT_Machine.xMode4Active) ];"),
    ("Cambio modo con SES cassa attivo -> Clear Casepacker",
     "XIC(" + CM + "xWorkingModeChanged)XIO(BB.FirstScan)XIC(OM_TeT.OUT_Machine.xZonesManagementActive)"
     "OTL(OM_TeT.IN_CaseF.xRqClearCasepacker);"),
]

ROUT_INFEED = [
    ("*** VISION SYSTEM - ZONA 1: INFEED (Case Infeed Vision System) ***",
     "MOVE(Timers.N[75].PRE,TON_DelaySignalReadyToPackCase.PRE)MOVE(Timers.N[76].PRE,TON_TimeoutSignalPackingCase.PRE);"),
    ("A480-Case Infeed Vision System: 'Packing' signal unexpectedly low -> Clear Casepacker (par. 8.3.1.1)",
     "XIO(" + P + "xCamInfeedPackingCase)ONS(OM_TeT.axPTrig[9])XIO(BB.FirstScan)XIC(OM_TeT.IN_Machine.xRqSignalReadyToPackCase)"
     "XIO(OM_TeT.IN_CaseF.xExpectingPackingCaseSignalToDrop)XIC(OM_TeT.OUT_Machine.xTeTEnabled)[OTL(" + CM + "xAlmPackingDropUnexpected) "
     ",OTL(BB.Rq_EmergencyPhaseStop) ,XIC(OM_TeT.OUT_Machine.xZonesManagementActive) OTL(OM_TeT.IN_CaseF.xRqClearCasepacker) ];"),
    ("", "XIC(BB.Alarm_ResetRisingEdge)OTU(" + CM + "xAlmPackingDropUnexpected);"),
    ("", "XIC(" + CM + "xAlmPackingDropUnexpected)OTE(ALRM[480]);"),
    ("SET Rq singal \"Ready to Pack Case\"",
     "XIO(OM_TeT.IN_Machine.xRqSignalReadyToPackCase)XIC(OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal)"
     "XIO(" + P + "xCamInfeedPackingCase)XIC(OM_TeT.OUT_Machine.xTeTEnabled)OTL(OM_TeT.IN_Machine.xRqSignalReadyToPackCase);"),
    None,  # RESET Ready to Pack: rung originale 4
    None,  # Physical Output READY TO PACK: rung originale 5
    None,  # A452: rung originale 6
    None,  # A451: rung originale 7
    ("Case Infeed Vision System enable (Case Mode 1 / 2)",
     "XIC(OM_TeT.OUT_Machine.xCaseInfeedVisionEnabled)[OTE(" + CM + "xCamRowWorking) ,OTE(" + CM + "xCamRowEnable) ];"),
    None,  # porte zona riempimento/chiusura: rung originale 11
    ("Prodotto presente in zona di riempimento (cassa pendente)",
     "[XIC(OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull) ,GE(UM_HMI.MachineWorkData.St_iActualRowsNumber,1) "
     ",XIC(OM_TeT.IN_CaseF.xRqTriggerCamRow) ,XIC(OM_TeT.IN_CaseF.xPusherCycleInsideFillingZone) "
     ",XIC(OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal) ]OTE(" + CM + "xFillingZoneProductPresence);"),
    ("Prodotto presente in zona di chiusura (cassa formata)",
     "XIC(OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull)OTE(" + CM + "xClosingZoneProductPresence);"),
    ("Conditions to open guard an clean CP",
     "[XIC(" + CM + "xFillingZoneProductPresence) ,XIC(" + CM + "xClosingZoneProductPresence) ]OTE(" + CM
     + "xConditionCleaningFillingClosingArea);"),
    ("Pulizia zona riempimento / chiusura / intera cartonatrice non completa",
     "[[XIC(" + CM + "xFillingZoneProductPresence) ,XIO(" + P + "xCaseLabelStationReady) ] OTE(" + CM + "xFillingZoneCleanNotCompleted) "
     ",[XIC(" + CM + "xClosingZoneProductPresence) ,XIO(" + P + "xCaseLabelStationReady) ] OTE(" + CM + "xClosingZoneCleanNotCompleted) "
     ",[XIC(" + CM + "xFillingZoneCleanNotCompleted) ,XIC(" + CM + "xClosingZoneCleanNotCompleted) ,XIC(" + CM
     + "xLabelingZoneCleanNotCompleted) ] OTE(" + CM + "xCasepackerCleanNotCompleted) ,[XIC(" + CM
     + "xConditionCleaningFillingClosingArea) ,XIC(" + CM + "xConditionCleaningLabelingArea) ] OTE(" + CM + "xCasesInCaseMachine) ];"),
    None,  # xCaseFilled: rung originale 14
    ("Case Infeed Vision System (CIVS)", CALL_C1),
    ("Consenso discesa elevatore dopo il Layer Confirmed (atteso dalla riempitrice con UM_Config.CP.TeTWithFeedbackEachLayer): "
     "si toglie alla richiesta di trigger dello strato successivo",
     "[XIC(" + Q + "xLayerConfirm) OTL(OM_TeT.OUT_CaseF.xLifterDescentConsent) ,XIC(OM_TeT.IN_CaseF.xRqTriggerCamRow) ONS("
     + CM + "axTrig[11]) OTU(OM_TeT.OUT_CaseF.xLifterDescentConsent) ,XIO(OM_TeT.OUT_Machine.xCaseInfeedVisionEnabled) "
     "OTU(OM_TeT.OUT_CaseF.xLifterDescentConsent) ];"),
    ("m156.2",
     "XIC(OM_TeT.OUT_CaseP.xPos1Enabled)[XIC(" + CM + "xCaseReadyForResultCollection) OTL(OM_Interface.CaseP_xRqTransferInhibition) "
     ",[XIC(OM_TeT.OUT_CaseF.xCameraRowElaborationInProgress) ,XIC(OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull) "
     ",XIC(OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull) ,XIO(" + P + "xCamInfeedPackingCase) ,XIC(OM_TeT.OUT_CaseF.xCaseAbortedForwardProcess) ] "
     "OTE(OM_TeT.OUT_CaseF.xCamRowTriggerInhibition) ];"),
]
ORIG_INFEED = {5: 4, 6: 5, 7: 6, 8: 7, 10: 11, 15: 14}  # posizione in ROUT_INFEED -> rung originale VisionSystem

ROUT_LABEL = [
    None,  # filtro fotocellula B7101: rung originale 17
    None,  # richiesta trigger camera etichetta: rung originale 18
    ("Case Label Vision System enable (Case Mode 1)",
     "XIC(OM_TeT.OUT_Machine.xCaseLabelVisionEnabled)[XIC(" + P + "xCaseLabelStationReady) OTE(" + CM + "xCamLabelWorking) "
     ",OTE(" + CM + "xCamLabelEnable) ];"),
    None, None, None,  # porte / condizioni pulizia etichettatura: rung originali 20, 21, 22
    ("A450-Vision system: Anomaly presence data inside labeler's data buffer",
     "XIC(" + Q + "xCaseLabelDownload)ONS(OM_TeT.axPTrig[6])XIO(BB.FirstScan)XIC(IN.P7050_01_LABELLER_READY)"
     "XIC(OM_TeT.OUT_Machine.xTeTEnabled)[OTL(" + CM + "xAlmLabelerBufferNotEmpty) ,OTL(BB.Rq_EmergencyPhaseStop) "
     ",XIC(OM_TeT.OUT_Machine.xZonesManagementActive) OTL(OM_TeT.IN_Outfeed.xRqCleanLabellerZone) ];"),
    ("", "XIC(BB.Alarm_ResetRisingEdge)OTU(" + CM + "xAlmLabelerBufferNotEmpty);"),
    ("", "XIC(" + CM + "xAlmLabelerBufferNotEmpty)OTE(ALRM[450]);"),
    ("Case Label Vision System (CLVS)", CALL_C2),
    ("", "XIC(OM_TeT.OUT_Outfeed.xPos4Enabled)[XIC(OM_TeT.OUT_Outfeed.xCameraLabelElaborationInProgress) "
         "OTE(OM_TeT.OUT_Outfeed.xPos4_CycleInhibition) ,XIC(MSG[29]) XIC(IN.P7050_01_LABELLER_PAD) OTL(MSG[37]) ];"),
    ("Physical Output - CLEAR FORMED CASE (zona chiusura da CIVS + zona etichettatura da CLVS)",
     "[XIC(" + CM + "xCam1ClearFormedCase) ,XIC(" + CM + "xCam2ClearFormedCase) ]OTE(" + Q + "xClearFormedCaseZone);"),
    ("A468-Remove Case from Formed Case area",
     "[XIC(" + CM + "xAuxALRMRemoveFormedCase1) ,XIC(" + CM + "xAuxALRMRemoveFormedCase2) ]OTE(ALRM[468]);"),
]
ORIG_LABEL = {0: 17, 1: 18, 3: 20, 4: 21, 5: 22}

ROUT_MAIN = [
    ("Call", "JSR(VisionSystem_Modes,0);"),
    ("", "JSR(VisionSystem_Infeed,0);"),
    ("", "JSR(VisionSystem_Label,0);"),
    ("", "JSR(VisionSystem_Pallet,0);"),
    ("", "JSR(VisionSystem_CounterSignal,0);"),
]

# membri UDT da aggiungere (BIT se tipo BOOL)
UDT_ADD = {
    "UDT_OM_TeT_OUT_Machine": [
        ("xCaseMode1Active", "BOOL", "Case Mode 1 active: CIVS + case label printer + CLVS"),
        ("xCaseMode2Active", "BOOL", "Case Mode 2 active: CIVS + case label printer, no CLVS"),
        ("xCaseMode3Active", "BOOL", "Case Mode 3 active: SES disabled at case level"),
        ("xCaseInfeedVisionEnabled", "BOOL", "Case Infeed Vision System enabled"),
        ("xCaseLabelVisionEnabled", "BOOL", "Case Label Vision System enabled"),
        ("xSerializedProduct", "BOOL", "Serialized product"),
        ("xPalletSESEnabled", "BOOL", "SES enabled at pallet level (Pallet Mode 1..4)"),
        ("iActualWorkingMode", "INT", "Vision system working mode active (0..6)")],
    "UDT_OM_TeT_IN_CaseF": [
        ("xRqCleanFormedCaseZone", "BOOL", "Rq Clean Formed Case zone (closing) -> Clear Formed Case"),
        ("xRqClearCasepacker", "BOOL", "Rq Clear Casepacker (E-stop, power strike, Station Ready drop, Packing drop)")],
    "UDT_OM_TeT_OUT_CaseF": [
        ("xCaseAbortedForwardProcess", "BOOL", "Layer failed after retries: forward process the case without the remaining layers")],
    "UDT_CM_VisionSystem": [
        ("xCasepackerCleanNotCompleted", "BOOL", "Casepacker (all zones) cleaning not completed"),
        ("xCasesInCaseMachine", "BOOL", "Cases in process between packing position and CLVS"),
        ("xCam1ClearFormedCase", "BOOL", "Clear Formed Case from CIVS (closing zone)"),
        ("xCam2ClearFormedCase", "BOOL", "Clear Formed Case from CLVS (labeling zone)"),
        ("xAuxALRMRemoveFormedCase1", "BOOL", "Aux ALRM Remove case from formed case area (closing zone)"),
        ("xAuxALRMRemoveFormedCase2", "BOOL", "Aux ALRM Remove case from formed case area (labeling zone)"),
        ("xAlmPackingDropUnexpected", "BOOL", "Memory ALRM Packing unexpectedly low"),
        ("xAlmLabelerBufferNotEmpty", "BOOL", "Memory ALRM data inside labeler's buffer"),
        ("xRqPrintDataTransfer", "BOOL", "Rq Print Data Transfer (Ready to Pack falling edge)"),
        ("xWorkingModeChanged", "BOOL", "Working mode changed")],
}
UDT_RENAME = {"UDT_CM_VisionSystem": {"xFillingClosingZoneProductPresence": "xFillingZoneProductPresence",
                                       "xFillingClosingZoneCleanNotCompleted": "xFillingZoneCleanNotCompleted"}}
UDT_DESC = {"UDT_CM_VisionSystem": {"xFillingZoneProductPresence": "Product presence in filling zone (pending case)",
                                     "xClosingZoneProductPresence": "Product presence in closing zone (formed case)",
                                     "xFillingZoneCleanNotCompleted": "Filling zone cleaning not completed",
                                     "xClosingZoneCleanNotCompleted": "Closing zone cleaning not completed"}}

# tag di programma nuovi (parametri, modificabili da HMI come Program:CPH2_RP4_OM_TeT.<nome>)
PROG_TAGS = [
    ("iPar_CIVS_NumberRetry", "INT", "0", "Case Infeed Retry Input (par. 9.1.2): retries on a failed layer, 0 = no retry"),
    ("diPar_CIVS_TriggerDelay", "DINT", "0", "Trigger Delay Preset Case Infeed Vision System [ms]"),
    ("diPar_CIVS_TriggerDuration", "DINT", "100", "Case Infeed Vision System trigger pulse duration (TOFF) [ms] - spec 20-100"),
    ("diPar_CIVS_DataValidTimeout", "DINT", "3000", "Data Valid Timer Preset Case Infeed Vision System [ms]"),
    ("diPar_CLVS_TriggerDelay", "DINT", "0", "Trigger Delay Preset Case Label Vision System [ms]"),
    ("diPar_CLVS_TriggerDuration", "DINT", "100", "Case Label Vision System trigger pulse duration (TOFF) [ms] - spec 20-100"),
    ("diPar_CLVS_DataValidTimeout", "DINT", "3000", "Data Valid Timer Preset Case Label Vision System [ms]"),
    ("diPar_SignalStuckHighTime", "DINT", "3000", "Time for SES signal stuck high alarm (Fail Safe, par. 8.3.3) [ms]"),
    ("diPar_PrintDataTransferDelay", "DINT", "1000", "Delay Print Data Transfer Trigger after Ready to Pack drop (>=1000) [ms]"),
]

ALRM_TXT = {
    450: "A450-Vision system: Anomaly presence data inside labeler's data buffer",
    451: "A451-Case Infeed Vision System Station Not Ready ('Packing' not received after 'Ready to Pack')",
    452: "A452-Case Infeed Vision System: 'Packing' signal went unexpectedly high",
    453: "A453-Case Infeed Vision System Timing Fault ('Layer Data Valid' not received)",
    454: "A454-Case Infeed Vision System: 'Layer Data Valid' signal unexpected",
    455: "A455-Case Infeed Vision System Layer Passed Result Signal Error (stuck high)",
    456: "A456-Case Infeed Vision System Case Passed Signal Error (stuck high)",
    457: "A457-Case Infeed Vision System Consecutive Faults",
    458: "A458-Case Label Vision System Not Ready",
    459: "A459-Case Label Vision System Data Valid Signal Error (stuck high)",
    460: "A460-Case Label Vision System: 'Data Valid' signal unexpected",
    461: "A461-Case Label Vision System Pass/Fail Result Signal Error (stuck high)",
    462: "A462-Case Label Serialization Data Failure",
    463: "A463-Case Infeed Vision System Layer Data Valid Signal Error (stuck high)",
    464: "A464-Case Label Vision System Consecutive Faults",
    465: "A465-Case Infeed Vision System: 'Packing' not dropped after last 'Layer Confirmed'",
    466: "A466-Case Label Vision System Serialization Data Failure Signal Error (stuck high)",
    467: "A467-Remove Case from Packing Position (Clear Pending Case)",
    468: "A468-Remove Case from Formed Case area (Clear Formed Case)",
    469: "A469-Clear Casepacker: remove all in-process and formed cases",
    470: "A470-Vision system: invalid working mode selection",
    480: "A480-Case Infeed Vision System: 'Packing' signal went unexpectedly low (Clear Casepacker)",
}
WRNG_TXT = {26: "W026-Case Label Vision System Timing Fault ('Data Valid' not received, case ejected)",
            50: "W050-Vision system disabled"}

# indici usati dalla routine pallet (fase 2) che collidevano con la cartonatrice: spostati su indici liberi
PAL_ALRM_MOVE = {451: 482, 453: 483, 454: 484, 455: 485, 458: 486, 459: 487, 460: 488, 462: 489, 465: 490, 466: 491,
                 480: 492}
PAL_MSG_MOVE = {29: 33}

# righe ST da aggiornare in altri programmi (selettore modi)
ST_REPLACE = [("(OM_TeT_HMI_PB.iSelSerializationMode = 3)", "OM_TeT.OUT_Machine.xSerializedProduct")]

# --- estensioni usate dalla fase 2 (fix8539_pallet.py)
MSG_TXT = {}
NEW_AOIS = []            # AOI nuovi, inseriti dopo VisionSystem_Palletizer
PALLET_ROUTINE = None    # rung della routine VisionSystem_Pallet (None = rung originali spostati)
STRIP_TAGS = ["VisionSystem_Cam1", "VisionSystem_Cam2", "VisionSystem_GeneralManagement"]
TEXT_REPLACE = []        # (nome programma, testo vecchio, testo nuovo, occorrenze attese)
POST = []                # funzioni txt -> txt applicate prima di scrivere il file
EXTRA_ROUTINES = []      # (nome, rung) routine aggiuntive del programma CPH2_RP4_OM_TeT


# =====================================================================================================
# Patch del file L5X (chirurgia sul testo per non toccare il resto del progetto)
# =====================================================================================================
def find_block(txt, open_pat, tag, start=0):
    m = re.compile(open_pat).search(txt, start)
    if not m:
        raise SystemExit("blocco non trovato: " + open_pat)
    s = m.start()
    depth, pos = 0, s
    otag, ctag = re.compile(r"<%s[\s>]" % tag), "</%s>" % tag
    while True:
        o = otag.search(txt, pos + 1)
        c = txt.find(ctag, pos + 1)
        if o and o.start() < c:
            # tag autochiuso?
            gt = txt.find(">", o.start())
            if txt[gt - 1] != "/":
                depth += 1
            pos = o.start()
        else:
            if depth == 0:
                return s, c + len(ctag)
            depth -= 1
            pos = c


def crlf(s):
    return s.replace("\r\n", "\n").replace("\n", "\r\n")


def aoi_xml(a):
    x = a.xml().replace('SoftwareRevision="v36.00"', 'SoftwareRevision="v38.02"')
    x = x.replace('CreatedBy="Claude"', 'CreatedBy="DESKTOP-UQ3E5KA\\admin"').replace('EditedBy="Claude"', 'EditedBy="DESKTOP-UQ3E5KA\\admin"')
    x = x.replace("2026-11-26T12:00:00.000Z", "2026-12-01T16:00:00.000Z")
    # default dei locali di tipo AOI (InputFilter / CounterOnWard)
    x = re.sub(r'(<LocalTag Name="\w+" DataType="InputFilter"[^>]*>\n(?:<Description>\n.*?\n</Description>\n)?<DefaultData Format="L5K">\n)'
               r'<!\[CDATA\[0\]\]>', r'\1<![CDATA[[1,0,0,[0,0,0],[0,0,0]]]]>', x, flags=re.S)
    x = re.sub(r'(<LocalTag Name="\w+" DataType="CounterOnWard"[^>]*>\n(?:<Description>\n.*?\n</Description>\n)?<DefaultData Format="L5K">\n)'
               r'<!\[CDATA\[0\]\]>', r'\1<![CDATA[[1,0]]]>', x, flags=re.S)
    x = x.replace('DataType="InputFilter" Radix="Decimal"', 'DataType="InputFilter"').replace(
        'DataType="CounterOnWard" Radix="Decimal"', 'DataType="CounterOnWard"')
    # in un export di progetto completo gli AOI non hanno l'elemento <Dependencies>
    return re.sub(r"<Dependencies>.*?</Dependencies>\n", "", x, flags=re.S)


def orig_rungs(txt_prog, routine):
    """Rung originali (commento, testo) di una routine del programma originale."""
    s, e = find_block(txt_prog, r'<Routine Name="%s"' % routine, "Routine")
    blk = txt_prog[s:e]
    out = []
    for m in re.finditer(r'<Rung Number="\d+" Type="N">(.*?)</Rung>', blk, re.S):
        body = m.group(1)
        c = re.search(r"<Comment>\s*<!\[CDATA\[(.*?)\]\]>\s*</Comment>", body, re.S)
        t = re.search(r"<Text>\s*<!\[CDATA\[(.*?)\]\]>\s*</Text>", body, re.S)
        out.append((c.group(1).replace("\r\n", "\n") if c else "", t.group(1).strip()))
    return out


def add_udt_members(txt, udt, members, renames, descs):
    s, e = find_block(txt, r'<DataType Name="%s"' % udt, "DataType")
    blk = txt[s:e]
    for old, new in renames.items():
        blk, n = re.subn(r'<Member Name="%s"' % old, '<Member Name="%s"' % new, blk)
        assert n == 1, (udt, old)
    for name, d in descs.items():
        m = re.search(r'(<Member Name="%s"[^>]*?)(/>|>)' % name, blk)
        assert m, (udt, name)
        if m.group(2) == "/>":
            blk = blk[:m.start()] + m.group(1) + ">\r\n" + crlf(desc_xml(d)) + "</Member>" + blk[m.end():]
        else:
            e2 = blk.find("</Member>", m.end())
            inner = blk[m.end():e2]
            inner = re.sub(r"<Description>.*?</Description>\r?\n?", "", inner, flags=re.S)
            blk = blk[:m.end()] + "\r\n" + crlf(desc_xml(d)) + inner.lstrip("\r\n") + blk[e2:]
    hosts = re.findall(r'<Member Name="(ZZZZZZZZZZ\w+?)(\d+)" DataType="SINT"', blk)
    prefix = hosts[0][0] if hosts else "ZZZZZZZZZZ" + udt[:10]
    idx = max(int(h[1]) for h in hosts) + 1 if hosts else 0
    new, bit, host = [], 8, None
    esistenti = set(re.findall(r'<Member Name="([^"]+)"', blk))
    for (n, t, d) in members:
        assert n not in esistenti, "%s: il membro %s esiste gia'" % (udt, n)
        esistenti.add(n)
        if t == "BOOL":
            if bit >= 8:
                host = "%s%d" % (prefix, idx)
                idx += 1
                bit = 0
                new.append('<Member Name="%s" DataType="SINT" Dimension="0" Radix="Decimal" Hidden="true" '
                           'ExternalAccess="Read/Write"/>\n' % host)
            new.append('<Member Name="%s" DataType="BIT" Dimension="0" Radix="Decimal" Hidden="false" Target="%s" '
                       'BitNumber="%d" ExternalAccess="Read/Write">\n%s</Member>\n' % (n, host, bit, desc_xml(d)))
            bit += 1
        else:
            bit = 8
            new.append('<Member Name="%s" DataType="%s" Dimension="0" Radix="Decimal" Hidden="false" '
                       'ExternalAccess="Read/Write">\n%s</Member>\n' % (n, t, desc_xml(d)))
    blk = blk.replace("</Members>", crlf("".join(new)) + "</Members>")
    return txt[:s] + blk + txt[e:]


def strip_tag_data(txt, tagname, scope_start=0, scope_end=None):
    """Toglie i valori (Data) di un tag la cui struttura cambia: all'import valgono i default."""
    seg_end = scope_end if scope_end is not None else len(txt)
    m = re.compile(r'<Tag Name="%s" ' % re.escape(tagname)).search(txt, scope_start, seg_end)
    assert m, tagname
    s, e = find_block(txt, r'<Tag Name="%s" ' % re.escape(tagname), "Tag", m.start())
    blk = re.sub(r'<Data Format="[^"]+">.*?</Data>\r\n', "", txt[s:e], flags=re.S)
    return txt[:s] + blk + txt[e:]


def update_decorated(txt, changes):
    """Aggiorna i dati Decorated dei tag che contengono le UDT modificate (membri aggiunti / rinominati)
    e toglie il loro formato L5K (posizionale, non piu' valido). I valori esistenti restano."""
    pat = re.compile(r'<(Structure|StructureMember)(?: Name="[^"]*")? DataType="(%s)">' % "|".join(map(re.escape, changes)))
    hits = list(pat.finditer(txt))
    touched = set()
    for m in reversed(hits):
        s, e = find_block(txt, re.escape(m.group(0)), m.group(1), m.start())
        blk = txt[s:e]
        adds, ren = changes[m.group(2)]
        for old, new in ren.items():
            blk = blk.replace('<DataValueMember Name="%s"' % old, '<DataValueMember Name="%s"' % new)
        close = "</%s>" % m.group(1)
        ins = "".join('<DataValueMember Name="%s" DataType="%s"%s Value="0"/>\r\n'
                      % (n, t, "" if t == "BOOL" else ' Radix="Decimal"') for (n, t, d) in adds)
        blk = blk[:len(blk) - len(close)] + ins + close
        txt = txt[:s] + blk + txt[e:]
        tpos = txt.rfind('<Tag Name="', 0, s)
        touched.add(re.match(r'<Tag Name="([^"]+)"', txt[tpos:]).group(1))
    for t in touched:
        tpos = 0
        while True:
            tpos = txt.find('<Tag Name="%s" ' % t, tpos)
            if tpos < 0:
                break
            s, e = find_block(txt, re.escape('<Tag Name="%s" ' % t), "Tag", tpos)
            blk = re.sub(r'<Data Format="L5K">.*?</Data>\r\n', "", txt[s:e], flags=re.S)
            txt = txt[:s] + blk + txt[e:]
            tpos = s + len(blk)
    return txt, touched


def set_comment(txt, tagname, idx, text):
    s, e = find_block(txt, r'<Tag Name="%s" ' % tagname, "Tag")
    blk = txt[s:e]
    pat = re.compile(r'(<Comment Operand="\[%d\]">\r\n<!\[CDATA\[)(.*?)(\]\]>)' % idx, re.S)
    if pat.search(blk):
        blk = pat.sub(lambda m: m.group(1) + text + m.group(3), blk, count=1)
    else:
        blk = blk.replace("<Comments>\r\n", "<Comments>\r\n<Comment Operand=\"[%d]\">\r\n<![CDATA[%s]]>\r\n</Comment>\r\n"
                          % (idx, text), 1)
    return txt[:s] + blk + txt[e:]


def build(src, dst):
    raw = open(src, "rb").read().decode("utf-8-sig")
    txt = raw

    # --- AOI
    for a in AOIS:
        s, e = find_block(txt, r'<AddOnInstructionDefinition Name="%s"' % a.name, "AddOnInstructionDefinition")
        txt = txt[:s] + crlf(aoi_xml(a)).rstrip("\r\n") + txt[e:]
    if NEW_AOIS:
        s, e = find_block(txt, r'<AddOnInstructionDefinition Name="VisionSystem_Palletizer"', "AddOnInstructionDefinition")
        txt = txt[:e] + "\r\n" + crlf("".join(aoi_xml(a) for a in NEW_AOIS)).rstrip("\r\n") + txt[e:]

    # --- UDT
    for u in set(UDT_ADD) | set(UDT_RENAME):
        txt = add_udt_members(txt, u, UDT_ADD.get(u, []), UDT_RENAME.get(u, {}), UDT_DESC.get(u, {}))

    # --- programma CPH2_RP4_OM_TeT
    ps, pe = find_block(txt, r'<Program Name="CPH2_RP4_OM_TeT"', "Program")
    prog = txt[ps:pe]
    old_vs = orig_rungs(prog, "VisionSystem")
    old_main = orig_rungs(prog, "Main_VisionSystem")

    def fill(spec, orig):
        out = []
        for i, r in enumerate(spec):
            out.append(old_vs[orig[i]] if r is None else r)
        return out
    r_infeed = fill(ROUT_INFEED, ORIG_INFEED)
    r_label = fill(ROUT_LABEL, ORIG_LABEL)
    r_pallet = [(c, re.sub(r"\b(ALRM|MSG)\[(\d+)\]", lambda m: "%s[%d]" % (
        m.group(1), (PAL_ALRM_MOVE if m.group(1) == "ALRM" else PAL_MSG_MOVE).get(int(m.group(2)), int(m.group(2)))), t))
        for c, t in old_vs[25:]]
    r_pallet[0] = ("*** VISION PALLETIZER *** - FASE 2: da correggere (logica non ancora integrata, vedi rapporto di analisi)",
                   r_pallet[0][1])
    if PALLET_ROUTINE is not None:
        r_pallet = PALLET_ROUTINE
    r_main = ROUT_MAIN + old_main[2:]
    routines = [("Main_VisionSystem", r_main), ("VisionSystem_Modes", ROUT_MODES), ("VisionSystem_Infeed", r_infeed),
                ("VisionSystem_Label", r_label), ("VisionSystem_Pallet", r_pallet)] + EXTRA_ROUTINES
    new_rt = "".join(routine_xml(n, r) for n, r in routines)
    rs, re_ = find_block(prog, r"<Routines>", "Routines")
    rblk = prog[rs:re_]
    cs, ce = find_block(rblk, r'<Routine Name="VisionSystem_CounterSignal"', "Routine")
    counter = rblk[cs:ce]
    prog = prog[:rs] + "<Routines>\r\n" + crlf(new_rt) + counter + "\r\n</Routines>" + prog[re_:]
    # tag di programma
    tg = ""
    for (n, t, v, d) in PROG_TAGS:
        if v is None:   # istanza AOI / struttura: nessun valore, all'import valgono i default
            tg += ('<Tag Name="%s" TagType="Base" DataType="%s" Constant="false" ExternalAccess="Read/Write" '
                   'OpcUaAccess="None">\n%s</Tag>\n' % (n, t, desc_xml(d)))
            continue
        tg += ('<Tag Name="%s" TagType="Base" DataType="%s" Radix="Decimal" Constant="false" ExternalAccess="Read/Write" '
               'OpcUaAccess="None">\n%s<Data Format="L5K">\n%s\n</Data>\n</Tag>\n' % (n, t, desc_xml(d), cdata(v)))
    prog = prog.replace("<Tags>\r\n", "<Tags>\r\n" + crlf(tg), 1)
    for t in STRIP_TAGS:
        if re.search(r'<Tag Name="%s" ' % t, prog):
            prog = strip_tag_data(prog, t)
    txt = txt[:ps] + prog + txt[pe:]

    # --- tag con struttura cambiata: dati Decorated aggiornati, valori esistenti mantenuti
    changes = {u: (UDT_ADD.get(u, []), UDT_RENAME.get(u, {})) for u in set(UDT_ADD) | set(UDT_RENAME)}
    txt, touched = update_decorated(txt, changes)
    build.touched = sorted(touched)

    # --- sostituzioni puntuali in altri programmi
    for prog_name, a, b, n in TEXT_REPLACE:
        ps, pe = find_block(txt, r'<Program Name="%s"' % prog_name, "Program")
        blk = txt[ps:pe]
        assert (n is None and blk.count(a) > 0) or blk.count(a) == n, (prog_name, a, blk.count(a))
        txt = txt[:ps] + blk.replace(a, b) + txt[pe:]

    # --- commenti allarmi / warning
    for i, t in ALRM_TXT.items():
        txt = set_comment(txt, "ALRM", i, t)
    for i, t in WRNG_TXT.items():
        txt = set_comment(txt, "WRNG", i, t)
    for i, t in MSG_TXT.items():
        txt = set_comment(txt, "MSG", i, t)

    # --- ST in altri programmi
    for a, b in ST_REPLACE:
        n = txt.count(a)
        assert n == 2, (a, n)
        txt = txt.replace(a, b)

    for fn in POST:
        txt = fn(txt)
    open(dst, "wb").write(("\ufeff" + txt).encode("utf-8"))
    return routines


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
    print("scritto", sys.argv[2])
