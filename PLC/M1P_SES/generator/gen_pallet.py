# -*- coding: utf-8 -*-
"""SES_Pallet_M1P - Pallet Level (SRL-BP-IDAP-M1P-PALLET-OEM-INTERFACE-SPEC v2.0)."""
import sys
from l5xgen import UDT, AOI, program_l5x, check_aoi, check_program

REF = "Rif. SRL-BP-IDAP-M1P-PALLET-OEM-INTERFACE-SPEC v2.0"

# =====================================================================================
# AOI 1 - SES_PalletInfeed : Pallet Infeed Vision System (PIVS)
# =====================================================================================
V = AOI("SES_PalletInfeed",
        "Pallet Infeed Vision System (PIVS): trigger, Pass/Fail Result, Data Valid, Station Ready. "
        + REF + " par. 6.2.2.1-3, 6.4.1, 8.1, 8.5, 8.14")
V.inp("PI_HW_xPassFail", "BOOL", "Physical Input - PASS/FAIL RESULT PIVS (SES)")
V.inp("PI_HW_xDataValid", "BOOL", "Physical Input - DATA VALID PIVS (SES)")
V.inp("PI_HW_xStationReady", "BOOL", "Physical Input - STATION READY PIVS (SES)")
V.inp("I_xEnable", "BOOL", "PIVS abilitata (Modi 1-4)")
V.inp("I_xRqTrigger", "BOOL", "Macchina: cassa in posizione di ispezione -> richiesta foto")
V.inp("I_xPalletBuildInProgress", "BOOL", "Macchina: pallet in costruzione (almeno una cassa sul pallet o in arrivo)")
V.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
V.inp("I_xFirstScan", "BOOL", "First scan")
V.inp("I_diDelayTrigger", "DINT", "Trigger Delay Preset PIVS [ms]")
V.inp("I_diDurationTrigger", "DINT", "Durata impulso trigger [ms] (100)")
V.inp("I_diTimeoutDataValid", "DINT", "Data Valid Window PIVS [ms]")
V.inp("I_diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]")
V.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
V.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
V.out("PQ_HW_xPIVSTrigger", "BOOL", "Physical Output - PALLET INFEED VISION SYSTEM TRIGGER")
V.out("Q_xInspectionInProgress", "BOOL", "Ispezione in corso")
V.out("Q_xTriggered", "BOOL", "Impulso: trigger inviato")
V.out("Q_xCaseGood", "BOOL", "Impulso: cassa buona -> verso il pallet")
V.out("Q_xCaseBad", "BOOL", "Impulso: cassa KO -> scarto PIVS")
V.out("Q_xDVTimeout", "BOOL", "Impulso: Data Valid non ricevuto -> scarto PIVS")
V.out("Q_xRqEject", "BOOL", "Impulso: cassa da scartare (KO o timeout)")
V.out("Q_xALRM_StationNotReady", "BOOL", "ALRM: Pallet Infeed Vision System Station Not Ready")
V.out("Q_xALRM_StationReadyDropped", "BOOL", "ALRM: caduta Station Ready a pallet in costruzione -> Clear Pallet")
V.out("Q_xWRNG_TimingFault", "BOOL", "WRNG: Pallet Infeed Vision System Timing Fault")
V.out("Q_xALRM_PassFailStuckHigh", "BOOL", "ALRM: Pallet Infeed Vision System Result Stuck High")
V.out("Q_xALRM_DataValidStuckHigh", "BOOL", "ALRM: Pallet Infeed Vision System Timing Fault Stuck High")
V.out("Q_xALRM_DataValidUnexpected", "BOOL", "ALRM: Data Valid PIVS inatteso")
V.loc("iStep", "DINT", "Passo: 0 riposo, 10 ritardo trigger, 20 attesa Data Valid, 30 attesa segnali bassi")
V.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Ritardo trigger", "Impulso trigger", "Timeout Data Valid", "Stuck Pass/Fail",
                       "Stuck Data Valid"], 1):
    V.loc("T%d" % i, "TIMER", d)
V.loc("xDVRise", "BOOL", "Fronte salita Data Valid")
V.loc("xReqPending", "BOOL", "Richiesta trigger memorizzata")
V.loc("xPFSeen", "BOOL", "Pass/Fail visto")
V.loc("xWrngTO", "BOOL", "Memoria warning timeout")
V.loc("xAlmDVUnexp", "BOOL", "Memoria allarme DV inatteso")
V.loc("xAlmSRDrop", "BOOL", "Memoria allarme caduta Station Ready")
V.rung("NOP();", "V01: 26-11-2026 - " + REF)
V.rung("[MOVE(I_diDelayTrigger,T1.PRE) ,MOVE(I_diDurationTrigger,T2.PRE) ,MOVE(I_diTimeoutDataValid,T3.PRE) "
       ",MOVE(I_diTimeStuckHigh,T4.PRE) ,MOVE(I_diTimeStuckHigh,T5.PRE) ];", "Preset timer")
V.rung("[OTU(Q_xTriggered) ,OTU(Q_xCaseGood) ,OTU(Q_xCaseBad) ,OTU(Q_xDVTimeout) ,OTU(Q_xRqEject) ];",
       "Reset uscite impulsive")
V.rung("XIC(PI_HW_xDataValid)ONS(Imp[0])OTE(xDVRise);")
V.rung("XIC(I_xEnable)XIC(xDVRise)NE(iStep,20)OTL(xAlmDVUnexp);", "Data Valid senza trigger in corso")
V.rung("[XIC(I_xFirstScan) ,XIO(I_xEnable) ][MOVE(0,iStep) ,OTU(xReqPending) ];")
V.rung("XIC(I_xRqTrigger)ONS(Imp[1])XIC(I_xEnable)OTL(xReqPending);")
V.rung("EQ(iStep,20)XIC(xReqPending)[OTL(xWrngTO) ,OTL(Q_xDVTimeout) ,OTL(Q_xRqEject) ,MOVE(0,iStep) ];",
       "Nuova cassa prima del Data Valid della precedente: precedente scartata")
V.rung("EQ(iStep,0)XIC(xReqPending)XIC(I_xEnable)XIC(PI_HW_xStationReady)[OTU(xReqPending) ,OTU(xPFSeen) "
       ",MOVE(10,iStep) ];")
V.rung("EQ(iStep,10)TON(T1,?,?);")
V.rung("EQ(iStep,10)XIC(T1.DN)[TOF(T2,?,?) ,OTL(Q_xTriggered) ,MOVE(20,iStep) ];")
V.rung("XIC(T2.DN)OTE(PQ_HW_xPIVSTrigger);", "Physical Output - PALLET INFEED VISION SYSTEM TRIGGER (par. 6.4.1)")
V.rung("EQ(iStep,20)XIC(PI_HW_xPassFail)OTL(xPFSeen);")
V.rung("EQ(iStep,20)XIC(xDVRise)[XIC(xPFSeen) OTL(Q_xCaseGood) ,XIO(xPFSeen) [OTL(Q_xCaseBad) ,OTL(Q_xRqEject) ] "
       ",MOVE(30,iStep) ];", "Pass/Fail letto sul fronte di salita di Data Valid (par. 6.2.2.1)")
V.rung("EQ(iStep,20)TON(T3,?,?);")
V.rung("EQ(iStep,20)XIC(T3.DN)[OTL(xWrngTO) ,OTL(Q_xDVTimeout) ,OTL(Q_xRqEject) ,MOVE(0,iStep) ];",
       "Data Valid mancante: scarto + warning, nessun arresto (par. 8.5)")
V.rung("EQ(iStep,30)XIO(PI_HW_xDataValid)XIO(T2.DN)MOVE(0,iStep);")
V.rung("XIC(I_xEnable)XIO(PI_HW_xStationReady)[OTE(Q_xALRM_StationNotReady) ,OTL(iq_xPhaseStopRequest) ];",
       "Station Ready basso: macchina ferma (par. 6.2.2.3)")
V.rung("XIC(I_xEnable)XIC(I_xPalletBuildInProgress)XIO(PI_HW_xStationReady)ONS(Imp[2])XIO(I_xFirstScan)"
       "[OTL(xAlmSRDrop) ,OTL(iq_xRqClearPallet) ];", "Caduta Station Ready a pallet in costruzione -> Clear Pallet (par. 8.14)")
V.rung("[XIC(PI_HW_xPassFail) TON(T4,?,?) ,XIC(PI_HW_xDataValid) TON(T5,?,?) ];", "Fail safe (par. 8.14)")
V.rung("[XIC(T4.DN) OTE(Q_xALRM_PassFailStuckHigh) ,XIC(T5.DN) OTE(Q_xALRM_DataValidStuckHigh) ];")
V.rung("[XIC(T4.DN) ,XIC(T5.DN) ,XIC(xAlmDVUnexp) ]OTL(iq_xPhaseStopRequest);")
V.rung("XIC(I_xAlarmReset)[OTU(xWrngTO) ,OTU(xAlmDVUnexp) ,OTU(xAlmSRDrop) ];")
V.rung("[XIC(xWrngTO) OTE(Q_xWRNG_TimingFault) ,XIC(xAlmDVUnexp) OTE(Q_xALRM_DataValidUnexpected) ,XIC(xAlmSRDrop) "
       "OTE(Q_xALRM_StationReadyDropped) ,NE(iStep,0) OTE(Q_xInspectionInProgress) ];")

# =====================================================================================
# AOI 2 - SES_PalletBuild : Case Picked / On Pallet / Released / Dropped / Pallet Complete / Clear Pallet
# =====================================================================================
B = AOI("SES_PalletBuild",
        "Segnali di pallettizzazione verso il SES: Case Picked, Case On Pallet, Case Released, Case Dropped, "
        "Partial Pallet Complete, Pallet Complete, Clear Pallet. " + REF + " par. 6.2.1, 8.2-8.7, 8.15")
B.inp("I_xEnable", "BOOL", "Segnali di pallettizzazione abilitati")
B.inp("I_xCasePicked", "BOOL", "Macchina: cassa ispezionata presa dal robot")
B.inp("I_xCaseDepositedOnPallet", "BOOL", "Macchina: cassa buona depositata sul pallet")
B.inp("I_xCaseReleasedNotOnPallet", "BOOL", "Macchina: cassa rilasciata allo scarto (non sul pallet)")
B.inp("I_xCaseDropped", "BOOL", "Macchina: cassa caduta, non verra' messa sul pallet")
B.inp("I_xRqPartialPallet", "BOOL", "HMI: pulsante Partial Pallet (macchina ferma)")
B.inp("I_xRqPalletComplete", "BOOL", "Macchina: capacita' pallet raggiunta, oppure HMI Release In Process Pallet")
B.inp("I_xPalletCompleteBlocked", "BOOL", "Pallet Complete non ammesso (Data Valid del pallet precedente non ancora ricevuto)")
B.inp("I_xClearAfterPalletComplete", "BOOL", "Invia Clear Pallet dopo ogni Pallet Complete (diagrammi Phase 1, par. 8.2-8.4)")
B.inp("I_xClearPermission", "BOOL", "Macchina: Area 1/2 svuotate -> si puo' inviare Clear Pallet")
B.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
B.inp("I_xFirstScan", "BOOL", "First scan (ripresa dopo mancanza rete)")
B.inp("I_diDurationPulse", "DINT", "Durata impulsi verso SES [ms] (100-200)")
B.inp("I_diDelayCaseReleased", "DINT", "Ritardo Case Released dopo Case On Pallet [ms] (20)")
B.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
B.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
B.out("PQ_HW_xCasePicked", "BOOL", "Physical Output - CASE PICKED")
B.out("PQ_HW_xCaseOnPallet", "BOOL", "Physical Output - CASE ON PALLET")
B.out("PQ_HW_xCaseReleased", "BOOL", "Physical Output - CASE RELEASED")
B.out("PQ_HW_xCaseDropped", "BOOL", "Physical Output - CASE DROPPED")
B.out("PQ_HW_xPartialPalletComplete", "BOOL", "Physical Output - PARTIAL PALLET COMPLETE")
B.out("PQ_HW_xPalletComplete", "BOOL", "Physical Output - PALLET COMPLETE")
B.out("PQ_HW_xClearPallet", "BOOL", "Physical Output - CLEAR PALLET")
B.out("Q_xPalletCompletePending", "BOOL", "Pallet Complete richiesto ma non ancora inviato")
B.out("Q_xPalletCompleteSent", "BOOL", "Impulso: Pallet Complete inviato")
B.out("Q_xClearPalletSent", "BOOL", "Impulso: Clear Pallet inviato")
B.out("Q_xALRM_CaseDropped", "BOOL", "ALRM: Case Dropped")
B.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Impulso Case Picked", "Ritardo Case Released", "Impulso Case Released", "Impulso Case Dropped",
                       "Impulso Partial Pallet Complete", "Impulso Pallet Complete", "Impulso Clear Pallet"], 1):
    B.loc("T%d" % i, "TIMER", d)
B.loc("xPCPending", "BOOL", "Pallet Complete in attesa")
B.loc("xPartialPending", "BOOL", "Partial Pallet Complete in attesa")
B.loc("xPCAfterPartial", "BOOL", "Pallet Complete da inviare dopo Partial Pallet Complete")
B.loc("xAlmDropped", "BOOL", "Memoria allarme Case Dropped")
B.rung("NOP();", "V01: 26-11-2026 - " + REF)
B.rung("[MOVE(I_diDurationPulse,T1.PRE) ,MOVE(I_diDelayCaseReleased,T2.PRE) ,MOVE(I_diDurationPulse,T3.PRE) "
       ",MOVE(I_diDurationPulse,T4.PRE) ,MOVE(I_diDurationPulse,T5.PRE) ,MOVE(I_diDurationPulse,T6.PRE) "
       ",MOVE(I_diDurationPulse,T7.PRE) ];", "Preset timer")
B.rung("[OTU(Q_xPalletCompleteSent) ,OTU(Q_xClearPalletSent) ];", "Reset uscite impulsive")
B.rung("XIO(I_xEnable)[OTU(PQ_HW_xCaseOnPallet) ,OTU(xPCPending) ,OTU(xPartialPending) ,OTU(xPCAfterPartial) "
       ",OTU(iq_xRqClearPallet) ];")
B.rung("XIC(I_xFirstScan)XIC(I_xEnable)OTL(iq_xRqClearPallet);", "Clear Pallet dopo mancanza rete (par. 8.7)")
B.rung("XIC(I_xCasePicked)ONS(Imp[0])XIC(I_xEnable)TOF(T1,?,?);", "Case Picked (par. 6.2.1.1)")
B.rung("XIC(T1.DN)OTE(PQ_HW_xCasePicked);")
B.rung("XIC(I_xCaseDepositedOnPallet)ONS(Imp[1])XIC(I_xEnable)OTL(PQ_HW_xCaseOnPallet);",
       "Case On Pallet alto 20 ms prima di Case Released e fino alla sua fine (par. 6.2.1.2-3)")
B.rung("XIC(PQ_HW_xCaseOnPallet)TON(T2,?,?);")
B.rung("[XIC(T2.DN) ONS(Imp[2]) ,XIC(I_xCaseReleasedNotOnPallet) ONS(Imp[3]) XIC(I_xEnable) XIO(PQ_HW_xCaseOnPallet) ]"
       "TOF(T3,?,?);", "Case Released: con Case On Pallet = cassa sul pallet, senza = cassa scartata")
B.rung("XIC(T3.DN)[OTE(PQ_HW_xCaseReleased) ,OSF(Imp[4],Imp[5]) ];")
B.rung("XIC(Imp[5])OTU(PQ_HW_xCaseOnPallet);")
B.rung("XIC(I_xCaseDropped)ONS(Imp[6])XIC(I_xEnable)[TOF(T4,?,?) ,OTL(xAlmDropped) ,OTL(iq_xPhaseStopRequest) ];",
       "Case Dropped: cycle stop, l'operatore rimuove la cassa (par. 8.6)")
B.rung("XIC(T4.DN)OTE(PQ_HW_xCaseDropped);")
B.rung("XIC(I_xRqPartialPallet)ONS(Imp[7])XIC(I_xEnable)OTL(xPartialPending);",
       "Partial Pallet Complete solo da pulsante HMI (par. 6.2.1.6)")
B.rung("XIC(I_xRqPalletComplete)ONS(Imp[8])XIC(I_xEnable)OTL(xPCPending);")
B.rung("XIC(xPartialPending)XIO(I_xPalletCompleteBlocked)XIO(T5.DN)XIO(T6.DN)[TOF(T5,?,?) ,OTU(xPartialPending) "
       ",OTL(xPCAfterPartial) ];", "Prima Partial Pallet Complete, poi Pallet Complete (par. 8.10)")
B.rung("XIC(T5.DN)[OTE(PQ_HW_xPartialPalletComplete) ,OSF(Imp[9],Imp[10]) ];")
B.rung("XIC(Imp[10])XIC(xPCAfterPartial)[OTL(xPCPending) ,OTU(xPCAfterPartial) ];")
B.rung("XIC(xPCPending)XIO(I_xPalletCompleteBlocked)XIO(xPCAfterPartial)XIO(T5.DN)XIO(T6.DN)[TOF(T6,?,?) "
       ",OTU(xPCPending) ,OTL(Q_xPalletCompleteSent) ];",
       "Pallet Complete solo dopo il Data Valid del pallet precedente (par. 6.2.1.5)")
B.rung("XIC(T6.DN)[OTE(PQ_HW_xPalletComplete) ,OSF(Imp[11],Imp[12]) ];")
B.rung("XIC(Imp[12])XIC(I_xClearAfterPalletComplete)OTL(iq_xRqClearPallet);")
B.rung("XIC(iq_xRqClearPallet)XIC(I_xClearPermission)XIO(T7.DN)ONS(Imp[13])TOF(T7,?,?);",
       "Clear Pallet (par. 6.2.1.7, 8.15)")
B.rung("XIC(T7.DN)[OTE(PQ_HW_xClearPallet) ,OSF(Imp[14],Imp[15]) ];")
B.rung("XIC(Imp[15])[OTU(iq_xRqClearPallet) ,OTL(Q_xClearPalletSent) ];")
B.rung("XIC(I_xAlarmReset)OTU(xAlmDropped);")
B.rung("[XIC(xAlmDropped) OTE(Q_xALRM_CaseDropped) ,[XIC(xPCPending) ,XIC(xPartialPending) ,XIC(xPCAfterPartial) ] "
       "OTE(Q_xPalletCompletePending) ];")

# =====================================================================================
# AOI 3 - SES_PalletCommissioning : esito commissioning MES (Modo 3)
# =====================================================================================
K = AOI("SES_PalletCommissioning",
        "Esito commissioning pallet: Pass/Fail Result, Data Valid, MES Failure (Commissioned Pallet). "
        + REF + " par. 6.2.2.7-9, 8.12")
K.inp("PI_HW_xPassFail", "BOOL", "Physical Input - PASS/FAIL RESULT (COMMISSIONED PALLET)")
K.inp("PI_HW_xDataValid", "BOOL", "Physical Input - DATA VALID (COMMISSIONED PALLET)")
K.inp("PI_HW_xMESFailure", "BOOL", "Physical Input - MES FAILURE (COMMISSIONED PALLET)")
K.inp("I_xEnable", "BOOL", "Commissioning abilitato (Modo 3)")
K.inp("I_xPalletCompleteSent", "BOOL", "Impulso Pallet Complete inviato (da SES_PalletBuild)")
K.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
K.inp("I_xFirstScan", "BOOL", "First scan")
K.inp("I_diTimeoutDataValid", "DINT", "Pallet Commissioning Window Timeout [ms] (par. 9.1.2)")
K.inp("I_diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]")
K.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
K.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
K.out("Q_xWaitingResult", "BOOL", "In attesa del Data Valid (blocca il Pallet Complete successivo)")
K.out("Q_xPalletAccepted", "BOOL", "Impulso: pallet commissionato e stock creato in MES")
K.out("Q_xPalletRejected", "BOOL", "Impulso: pallet da scartare")
K.out("Q_xMESFailure", "BOOL", "Impulso: commissioning fallito per MES")
K.out("Q_xAggregationFailure", "BOOL", "Impulso: aggregazione fallita / pallet VOID")
K.out("Q_xDVTimeout", "BOOL", "Impulso: Data Valid non ricevuto")
K.out("Q_xALRM_TimingFault", "BOOL", "ALRM: Pallet Commissioning Timing Fault")
K.out("Q_xWRNG_MESFailure", "BOOL", "WRNG: MES Failure: Communication/Pallet Inventory Creation")
K.out("Q_xWRNG_AggregationFailure", "BOOL", "WRNG: Pallet Aggregation failure. Remove inventory from MES")
K.out("Q_xALRM_PassFailStuckHigh", "BOOL", "ALRM: Commissioned Pallet System Result Stuck High")
K.out("Q_xALRM_DataValidStuckHigh", "BOOL", "ALRM: Commissioned Pallet System Timing Fault Stuck High")
K.out("Q_xALRM_MESFailureStuckHigh", "BOOL", "ALRM: Pallet MES Failure Stuck High")
K.out("Q_xALRM_DataValidUnexpected", "BOOL", "ALRM: Data Valid commissioning inatteso")
K.loc("iStep", "DINT", "Passo: 0 riposo, 10 attesa Data Valid, 20 attesa segnali bassi")
K.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Timeout Data Valid", "Stuck Pass/Fail", "Stuck Data Valid", "Stuck MES Failure"], 1):
    K.loc("T%d" % i, "TIMER", d)
K.loc("xDVRise", "BOOL", "Fronte salita Data Valid")
K.loc("xPFSeen", "BOOL", "Pass/Fail visto")
K.loc("xMESSeen", "BOOL", "MES Failure visto")
K.loc("xAlmTF", "BOOL", "Memoria allarme timing fault")
K.loc("xWrngMES", "BOOL", "Memoria warning MES")
K.loc("xWrngAgg", "BOOL", "Memoria warning aggregazione")
K.loc("xAlmDVUnexp", "BOOL", "Memoria allarme DV inatteso")
K.rung("NOP();", "V01: 26-11-2026 - " + REF)
K.rung("[MOVE(I_diTimeoutDataValid,T1.PRE) ,MOVE(I_diTimeStuckHigh,T2.PRE) ,MOVE(I_diTimeStuckHigh,T3.PRE) "
       ",MOVE(I_diTimeStuckHigh,T4.PRE) ];", "Preset timer")
K.rung("[OTU(Q_xPalletAccepted) ,OTU(Q_xPalletRejected) ,OTU(Q_xMESFailure) ,OTU(Q_xAggregationFailure) "
       ",OTU(Q_xDVTimeout) ];", "Reset uscite impulsive")
K.rung("XIC(PI_HW_xDataValid)ONS(Imp[0])OTE(xDVRise);")
K.rung("XIC(I_xEnable)XIC(xDVRise)NE(iStep,10)OTL(xAlmDVUnexp);")
K.rung("[XIC(I_xFirstScan) ,XIO(I_xEnable) ]MOVE(0,iStep);")
K.rung("EQ(iStep,0)XIC(I_xEnable)XIC(I_xPalletCompleteSent)[OTU(xPFSeen) ,OTU(xMESSeen) ,MOVE(10,iStep) ];",
       "Pallet Complete inviato: attesa esito commissioning")
K.rung("EQ(iStep,10)[XIC(PI_HW_xPassFail) OTL(xPFSeen) ,XIC(PI_HW_xMESFailure) OTL(xMESSeen) ];")
K.rung("EQ(iStep,10)XIC(xDVRise)[XIC(xPFSeen) XIO(xMESSeen) OTL(Q_xPalletAccepted) ,XIC(xPFSeen) XIC(xMESSeen) "
       "OTL(Q_xPalletRejected) ,XIO(xPFSeen) XIC(xMESSeen) [OTL(Q_xPalletRejected) ,OTL(Q_xMESFailure) ,OTL(xWrngMES) "
       ",OTL(iq_xRqClearPallet) ] ,XIO(xPFSeen) XIO(xMESSeen) [OTL(Q_xPalletRejected) ,OTL(Q_xAggregationFailure) "
       ",OTL(xWrngAgg) ] ,MOVE(20,iStep) ];",
       "Tabella 6.2.2.9: PF alto/MES basso = accettato; PF basso/MES alto = scarto + warning + Clear Pallet (par. 8.15); "
       "PF basso/MES basso = scarto (VOID); PF alto/MES alto = impossibile -> scarto")
K.rung("EQ(iStep,10)TON(T1,?,?);")
K.rung("EQ(iStep,10)XIC(T1.DN)[OTL(xAlmTF) ,OTL(Q_xDVTimeout) ,OTL(Q_xPalletRejected) ,OTL(iq_xPhaseStopRequest) "
       ",MOVE(0,iStep) ];", "Pallet Commissioning Timing Fault: scarto pallet e arresto (par. 8.12 Pallet #5)")
K.rung("EQ(iStep,20)XIO(PI_HW_xDataValid)MOVE(0,iStep);")
K.rung("[XIC(PI_HW_xPassFail) TON(T2,?,?) ,XIC(PI_HW_xDataValid) TON(T3,?,?) ,XIC(PI_HW_xMESFailure) TON(T4,?,?) ];",
       "Fail safe (par. 8.14)")
K.rung("[XIC(T2.DN) OTE(Q_xALRM_PassFailStuckHigh) ,XIC(T3.DN) OTE(Q_xALRM_DataValidStuckHigh) ,XIC(T4.DN) "
       "OTE(Q_xALRM_MESFailureStuckHigh) ];")
K.rung("[XIC(T2.DN) ,XIC(T3.DN) ,XIC(T4.DN) ,XIC(xAlmDVUnexp) ]OTL(iq_xPhaseStopRequest);")
K.rung("XIC(I_xAlarmReset)[OTU(xAlmTF) ,OTU(xWrngMES) ,OTU(xWrngAgg) ,OTU(xAlmDVUnexp) ];")
K.rung("[XIC(xAlmTF) OTE(Q_xALRM_TimingFault) ,XIC(xWrngMES) OTE(Q_xWRNG_MESFailure) ,XIC(xWrngAgg) "
       "OTE(Q_xWRNG_AggregationFailure) ,XIC(xAlmDVUnexp) OTE(Q_xALRM_DataValidUnexpected) ,EQ(iStep,10) "
       "OTE(Q_xWaitingResult) ];")

# =====================================================================================
# AOI 4 - SES_PalletLabel : etichetta pallet con scanner manuale + stacklight (Modo 1)
# =====================================================================================
S = AOI("SES_PalletLabel",
        "Pallet Label Vision System (scanner manuale) e stacklight verde/arancio/rosso. "
        + REF + " par. 6.2.2.4-6, 8.13")
S.inp("PI_HW_xPassFail", "BOOL", "Physical Input - PASS/FAIL RESULT (PALLET LABEL VISION SYSTEM)")
S.inp("PI_HW_xDataValid", "BOOL", "Physical Input - DATA VALID (PALLET LABEL VISION SYSTEM)")
S.inp("PI_HW_xSerDataFailure", "BOOL", "Physical Input - SERIALIZATION DATA FAILURE (PLVS) - ALTO = dati OK, vedi tabella 6.2.2.6")
S.inp("I_xEnable", "BOOL", "Etichetta pallet abilitata (Modo 1)")
S.inp("I_xPalletCompleteSent", "BOOL", "Impulso Pallet Complete inviato -> etichetta in attesa di scansione")
S.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
S.inp("I_xFirstScan", "BOOL", "First scan")
S.inp("I_diLightDuration", "DINT", "Durata luce esito [ms] (10000)")
S.inp("I_diFlashPeriod", "DINT", "Semiperiodo lampeggio verde [ms]")
S.inp("I_diWindowDataValid", "DINT", "Pallet Label Vision System Window Timeout [ms]")
S.inp("I_diTimingFault", "DINT", "Tempo Pass/Fail o SDF senza Data Valid [ms]")
S.inp("I_diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]")
S.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
S.out("PQ_HW_xLightGreen", "BOOL", "Physical Output - STACKLIGHT VERDE")
S.out("PQ_HW_xLightOrange", "BOOL", "Physical Output - STACKLIGHT ARANCIO")
S.out("PQ_HW_xLightRed", "BOOL", "Physical Output - STACKLIGHT ROSSO")
S.out("Q_xLabelPending", "BOOL", "Etichetta pallet in attesa di scansione")
S.out("Q_xLabelGood", "BOOL", "Impulso: Good Pallet Label")
S.out("Q_xLabelBad", "BOOL", "Impulso: Pallet Label - Inspection Failed")
S.out("Q_xSerDataFailure", "BOOL", "Impulso: Pallet Label - Serialization Data Failure")
S.out("Q_xMSG_WaitingScan", "BOOL", "MSG: Pallet Label waiting to be scanned")
S.out("Q_xMSG_GoodLabel", "BOOL", "MSG: Good Pallet Label")
S.out("Q_xMSG_InspectionFailed", "BOOL", "MSG: Pallet Label - Inspection Failed")
S.out("Q_xMSG_SerDataFailure", "BOOL", "MSG: Pallet Label - Serialization Data Failure")
S.out("Q_xWRNG_TimeoutDataValid", "BOOL", "WRNG: Pallet Label Vision System Timing Fault (finestra scaduta)")
S.out("Q_xALRM_TimingFault", "BOOL", "ALRM: Pallet Label Vision System Timing Fault (Pass/Fail o SDF senza Data Valid)")
S.out("Q_xALRM_PassFailStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Result Stuck High")
S.out("Q_xALRM_DataValidStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Timing Fault Stuck High")
S.out("Q_xALRM_SerDataFailStuckHigh", "BOOL", "ALRM: Pallet Label Vision System Serialization Data Failure Stuck High")
S.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Luce verde", "Luce arancio", "Luce rossa", "Lampeggio", "Finestra Data Valid",
                       "Timing fault", "Stuck Pass/Fail", "Stuck Data Valid", "Stuck SDF"], 1):
    S.loc("T%d" % i, "TIMER", d)
S.loc("xDVRise", "BOOL", "Fronte salita Data Valid")
S.loc("xPending", "BOOL", "Etichetta in attesa")
S.loc("xPFSeen", "BOOL", "Pass/Fail visto")
S.loc("xSDFSeen", "BOOL", "SDF visto")
S.loc("xFlash", "BOOL", "Bit lampeggio")
S.loc("xFlashSet", "BOOL", "Appoggio lampeggio")
S.loc("xWrngTO", "BOOL", "Memoria warning finestra")
S.loc("xAlmTF", "BOOL", "Memoria allarme timing fault")
S.rung("NOP();", "V01: 26-11-2026 - " + REF)
S.rung("[MOVE(I_diLightDuration,T1.PRE) ,MOVE(I_diLightDuration,T2.PRE) ,MOVE(I_diLightDuration,T3.PRE) "
       ",MOVE(I_diFlashPeriod,T4.PRE) ,MOVE(I_diWindowDataValid,T5.PRE) ,MOVE(I_diTimingFault,T6.PRE) "
       ",MOVE(I_diTimeStuckHigh,T7.PRE) ,MOVE(I_diTimeStuckHigh,T8.PRE) ,MOVE(I_diTimeStuckHigh,T9.PRE) ];",
       "Preset timer")
S.rung("[OTU(Q_xLabelGood) ,OTU(Q_xLabelBad) ,OTU(Q_xSerDataFailure) ];", "Reset uscite impulsive")
S.rung("XIC(PI_HW_xDataValid)ONS(Imp[0])OTE(xDVRise);")
S.rung("[XIC(I_xFirstScan) ,XIO(I_xEnable) ][OTU(xPending) ,OTU(xPFSeen) ,OTU(xSDFSeen) ];")
S.rung("XIC(I_xEnable)XIC(I_xPalletCompleteSent)OTL(xPending);",
       "Pallet Complete / Partial Pallet Complete: verde lampeggiante fino alla scansione (par. 8.13.2)")
S.rung("XIC(I_xEnable)[XIC(PI_HW_xPassFail) OTL(xPFSeen) ,XIC(PI_HW_xSerDataFailure) OTL(xSDFSeen) ];")
S.rung("XIC(I_xEnable)XIC(xDVRise)[XIC(xPFSeen) XIC(xSDFSeen) [OTL(Q_xLabelGood) ,RES(T2) ,RES(T3) ,TOF(T1,?,?) ] "
       ",XIC(xPFSeen) XIO(xSDFSeen) [OTL(Q_xSerDataFailure) ,RES(T1) ,RES(T2) ,TOF(T3,?,?) ] ,XIO(xPFSeen) "
       "[OTL(Q_xLabelBad) ,RES(T1) ,RES(T3) ,TOF(T2,?,?) ] ,[OTU(xPending) ,OTU(xPFSeen) ,OTU(xSDFSeen) ] ];",
       "Tabella 6.2.2.6: PF alto + SDF alto = verde; PF alto + SDF basso = rosso; PF basso = arancio (10 s)")
S.rung("XIC(I_xEnable)[XIC(xPFSeen) ,XIC(xSDFSeen) ]XIO(PI_HW_xDataValid)TON(T6,?,?);",
       "Pass/Fail o SDF ricevuti senza Data Valid (par. 9.1.1)")
S.rung("XIC(T6.DN)[OTL(xAlmTF) ,OTL(iq_xPhaseStopRequest) ,OTU(xPFSeen) ,OTU(xSDFSeen) ];")
S.rung("XIC(xPending)TON(T5,?,?);", "Finestra di scansione scaduta (par. 6.2.2.5)")
S.rung("XIC(T5.DN)[OTL(xWrngTO) ,OTU(xPending) ];")
S.rung("XIC(xPending)XIO(T4.DN)TON(T4,?,?);", "Lampeggio")
S.rung("XIC(T4.DN)XIO(xFlash)OTE(xFlashSet);")
S.rung("XIC(T4.DN)XIC(xFlash)OTU(xFlash);")
S.rung("XIC(xFlashSet)OTL(xFlash);")
S.rung("[XIC(T1.DN) ,XIC(xPending) XIC(xFlash) XIO(T2.DN) XIO(T3.DN) ]OTE(PQ_HW_xLightGreen);", "Stacklight (par. 8.13.1)")
S.rung("[XIC(T2.DN) OTE(PQ_HW_xLightOrange) ,XIC(T3.DN) OTE(PQ_HW_xLightRed) ];")
S.rung("[XIC(xPending) OTE(Q_xLabelPending) ,XIC(xPending) OTE(Q_xMSG_WaitingScan) ,XIC(T1.DN) OTE(Q_xMSG_GoodLabel) "
       ",XIC(T2.DN) OTE(Q_xMSG_InspectionFailed) ,XIC(T3.DN) OTE(Q_xMSG_SerDataFailure) ];", "Messaggi HMI")
S.rung("[XIC(PI_HW_xPassFail) TON(T7,?,?) ,XIC(PI_HW_xDataValid) TON(T8,?,?) ,XIC(PI_HW_xSerDataFailure) TON(T9,?,?) ];",
       "Fail safe (par. 8.14)")
S.rung("[XIC(T7.DN) OTE(Q_xALRM_PassFailStuckHigh) ,XIC(T8.DN) OTE(Q_xALRM_DataValidStuckHigh) ,XIC(T9.DN) "
       "OTE(Q_xALRM_SerDataFailStuckHigh) ];")
S.rung("[XIC(T7.DN) ,XIC(T8.DN) ,XIC(T9.DN) ]OTL(iq_xPhaseStopRequest);")
S.rung("XIC(I_xAlarmReset)[OTU(xWrngTO) ,OTU(xAlmTF) ];")
S.rung("[XIC(xWrngTO) OTE(Q_xWRNG_TimeoutDataValid) ,XIC(xAlmTF) OTE(Q_xALRM_TimingFault) ];")

# =====================================================================================
# AOI 5 - SES_PalletID : RFID -> OPC Pallet_LC_LU1/LU2, Pallet Ready, heartbeat (Modi 3-4)
# =====================================================================================
D = AOI("SES_PalletID",
        "Pallet ID: lettura RFID pubblicata su PAL_OEM.Pallet_LC_LU1, Pallet Ready, eco LU2 dal SES e confronto; "
        "heartbeat HB1/HB2. " + REF + " par. 6.2.1.8, 6.3, 8.8, 8.15")
D.inp("I_xEnable", "BOOL", "Gestione Pallet ID abilitata (Modi 3 e 4)")
D.inp("I_xHeartbeatEnable", "BOOL", "Heartbeat OPC abilitato")
D.inp("I_xRFIDReadOK", "BOOL", "Macchina: lettura RFID riuscita (pallet vuoto in posizione di formazione)")
D.inp("I_xRFIDReadFailed", "BOOL", "Macchina: lettura RFID fallita")
D.inp("I_xResetResult", "BOOL", "Macchina: reset esito Pallet ID (pallet uscito dall'area di formazione)")
D.inp("I_xClearPalletOnReadFail", "BOOL", "Invia Clear Pallet su lettura RFID fallita (par. 8.8 #2) - vedi incongruenza con par. 8.15")
D.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
D.inp("I_xFirstScan", "BOOL", "First scan")
D.inp("I_diDelayPalletReady", "DINT", "Ritardo Pallet Ready dopo pubblicazione LU1 [ms]")
D.inp("I_diDurationPalletReady", "DINT", "Durata impulso Pallet Ready [ms] (100-200)")
D.inp("I_diWindowPalletReady", "DINT", "Pallet Ready Window [ms] (par. 9.1.2)")
D.inp("I_diHeartbeatPeriod", "DINT", "Periodo invio heartbeat HB1 [ms]")
D.inp("I_diHeartbeatTimeout", "DINT", "Timeout eco HB2 [ms] (2000)")
D.io("iq_PalOEM", "UDT_PAL_OEM", "Tag OPC PAL_OEM (scambio con il SES)")
D.io("iq_sRFIDPalletID", "STRING", "Pallet ID letto dal lettore RFID")
D.io("iq_xRqClearPallet", "BOOL", "Rq Clear Pallet")
D.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
D.out("PQ_HW_xPalletReady", "BOOL", "Physical Output - PALLET READY")
D.out("Q_xPalletIDCheckInProgress", "BOOL", "Verifica Pallet ID in corso")
D.out("Q_xPalletIDGood", "BOOL", "Pallet ID verificato: si puo' pallettizzare")
D.out("Q_xPalletIDBad", "BOOL", "Pallet ID KO: scartare il pallet vuoto")
D.out("Q_xRFIDReadOK", "BOOL", "Impulso: lettura RFID OK (contatore)")
D.out("Q_xRFIDReadFail", "BOOL", "Impulso: lettura RFID fallita (contatore)")
D.out("Q_xOPCHandshakeFail", "BOOL", "Impulso: handshake OPC fallito (contatore)")
D.out("Q_xALRM_HeartbeatTimeout", "BOOL", "ALRM: Pallet Level Machine to SES Heartbeat Timing Fault")
D.out("Q_xALRM_PalletIDMismatch", "BOOL", "ALRM: Pallet ID OPC Mismatch")
D.out("Q_xWRNG_PalletIDTimeout", "BOOL", "WRNG: Pallet ID Timeout")
D.loc("iStep", "DINT", "Passo: 0 riposo, 10 ritardo Pallet Ready, 20 attesa eco LU2")
D.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Ritardo Pallet Ready", "Impulso Pallet Ready", "Finestra Pallet Ready", "Periodo heartbeat",
                       "Timeout heartbeat"], 1):
    D.loc("T%d" % i, "TIMER", d)
D.loc("xAlmHB", "BOOL", "Memoria allarme heartbeat")
D.loc("xAlmMismatch", "BOOL", "Memoria allarme mismatch")
D.loc("xWrngTimeout", "BOOL", "Memoria warning Pallet ID timeout")
D.rung("NOP();", "V01: 26-11-2026 - " + REF)
D.rung("[MOVE(I_diDelayPalletReady,T1.PRE) ,MOVE(I_diDurationPalletReady,T2.PRE) ,MOVE(I_diWindowPalletReady,T3.PRE) "
       ",MOVE(I_diHeartbeatPeriod,T4.PRE) ,MOVE(I_diHeartbeatTimeout,T5.PRE) ];", "Preset timer")
D.rung("[OTU(Q_xRFIDReadOK) ,OTU(Q_xRFIDReadFail) ,OTU(Q_xOPCHandshakeFail) ];", "Reset uscite impulsive")
D.rung("[XIC(I_xFirstScan) ,XIO(I_xEnable) ][MOVE(0,iStep) ,OTU(Q_xPalletIDGood) ,OTU(Q_xPalletIDBad) ];")
D.rung("XIC(I_xResetResult)EQ(iStep,0)[OTU(Q_xPalletIDGood) ,OTU(Q_xPalletIDBad) ];")
D.rung("XIC(I_xRFIDReadOK)ONS(Imp[0])XIC(I_xEnable)EQ(iStep,0)[COP(iq_sRFIDPalletID,iq_PalOEM.Pallet_LC_LU1,1) "
       ",MOVE(0,iq_PalOEM.Pallet_LC_LU2.LEN) ,OTU(Q_xPalletIDGood) ,OTU(Q_xPalletIDBad) ,OTL(Q_xRFIDReadOK) "
       ",MOVE(10,iStep) ];",
       "Lettura RFID OK: Pallet ID pubblicato su PAL_OEM.Pallet_LC_LU1, eco LU2 azzerata (par. 6.3.2)")
D.rung("XIC(I_xRFIDReadFailed)ONS(Imp[1])XIC(I_xEnable)EQ(iStep,0)[OTL(Q_xPalletIDBad) ,OTL(Q_xRFIDReadFail) "
       ",OTL(xWrngTimeout) ,XIC(I_xClearPalletOnReadFail) OTL(iq_xRqClearPallet) ];",
       "Lettura RFID fallita: nessun Pallet Ready, pallet vuoto scartato (par. 8.8 #2, 8.15)")
D.rung("EQ(iStep,10)TON(T1,?,?);")
D.rung("EQ(iStep,10)XIC(T1.DN)[TOF(T2,?,?) ,MOVE(20,iStep) ];")
D.rung("XIC(T2.DN)OTE(PQ_HW_xPalletReady);", "Physical Output - PALLET READY (par. 6.2.1.8)")
D.rung("EQ(iStep,20)TON(T3,?,?);")
D.rung("EQ(iStep,20)GT(iq_PalOEM.Pallet_LC_LU2.LEN,0)[EQ(iq_PalOEM.Pallet_LC_LU1,iq_PalOEM.Pallet_LC_LU2) "
       "OTL(Q_xPalletIDGood) ,NE(iq_PalOEM.Pallet_LC_LU1,iq_PalOEM.Pallet_LC_LU2) [OTL(Q_xPalletIDBad) ,OTL(xAlmMismatch) "
       ",OTL(iq_xPhaseStopRequest) ,OTL(iq_xRqClearPallet) ,OTL(Q_xOPCHandshakeFail) ] ,MOVE(0,iStep) ];",
       "Confronto LU1/LU2: uguali = pallettizzazione; diversi = stop, allarme, scarto pallet e Clear Pallet (par. 8.8 #1)")
D.rung("EQ(iStep,20)XIC(T3.DN)[OTL(Q_xPalletIDBad) ,OTL(xWrngTimeout) ,OTL(Q_xOPCHandshakeFail) ,MOVE(0,iStep) ];",
       "LU2 non ricevuto nella Pallet Ready Window: scarto pallet + warning, nessun clear (par. 6.3.2, 8.15)")
D.rung("XIC(I_xHeartbeatEnable)XIO(iq_PalOEM.HB2_PLC)XIO(xAlmHB)[TON(T4,?,?) ,XIC(T4.DN) OTL(iq_PalOEM.HB1_PLC) ];",
       "Heartbeat: HB1 pubblicato dal PAC, eco HB2 dal SES (par. 6.3.1)")
D.rung("XIC(I_xHeartbeatEnable)[XIC(iq_PalOEM.HB1_PLC) XIO(iq_PalOEM.HB2_PLC) ,XIO(iq_PalOEM.HB1_PLC) "
       "XIC(iq_PalOEM.HB2_PLC) ]TON(T5,?,?);")
D.rung("XIC(T5.DN)[OTL(xAlmHB) ,OTL(iq_xPhaseStopRequest) ,OTU(iq_PalOEM.HB1_PLC) ];")
D.rung("[XIC(iq_PalOEM.HB2_PLC) ,XIC(I_xFirstScan) ,XIO(I_xHeartbeatEnable) ]OTU(iq_PalOEM.HB1_PLC);")
D.rung("XIC(I_xAlarmReset)[OTU(xAlmHB) ,OTU(xAlmMismatch) ,OTU(xWrngTimeout) ];")
D.rung("[XIC(xAlmHB) OTE(Q_xALRM_HeartbeatTimeout) ,XIC(xAlmMismatch) OTE(Q_xALRM_PalletIDMismatch) ,XIC(xWrngTimeout) "
       "OTE(Q_xWRNG_PalletIDTimeout) ,NE(iStep,0) OTE(Q_xPalletIDCheckInProgress) ];")

AOIS = [V, B, K, S, D]

# =====================================================================================
# UDT
# =====================================================================================
U_OEM = UDT("UDT_PAL_OEM", "Tag OPC scambiati con il SES (par. 6.3) - stessa struttura del progetto di riferimento", [
    ("HB1_PLC", "BOOL", "Heartbit 1"), ("HB2_PLC", "BOOL", "Heartbit 2"),
    ("Pallet_LC_LU1", "STRING", "Pallet LC LU 1"), ("Pallet_LC_LU2", "STRING", "Pallet LC LU 2")])
U_IN = UDT("UDT_SES_Pal_PhysIN", "Ingressi fisici dal SES Sentri 2 (da mappare sugli ingressi di campo)", [
    ("xPIVS_PassFail", "BOOL", "SES -> PAC: Pass/Fail Result (Pallet Infeed Vision System)"),
    ("xPIVS_DataValid", "BOOL", "SES -> PAC: Data Valid (Pallet Infeed Vision System)"),
    ("xPIVS_StationReady", "BOOL", "SES -> PAC: Station Ready (Pallet Infeed Vision System)"),
    ("xPLVS_PassFail", "BOOL", "SES -> PAC: Pass/Fail Result (Pallet Label Vision System) - Modo 1"),
    ("xPLVS_DataValid", "BOOL", "SES -> PAC: Data Valid (Pallet Label Vision System) - Modo 1"),
    ("xPLVS_SerDataFailure", "BOOL", "SES -> PAC: Serialization Data Failure (Pallet Label Vision System) - Modo 1"),
    ("xComm_PassFail", "BOOL", "SES -> PAC: Pass/Fail Result (Commissioned Pallet) - Modo 3"),
    ("xComm_DataValid", "BOOL", "SES -> PAC: Data Valid (Commissioned Pallet) - Modo 3"),
    ("xComm_MESFailure", "BOOL", "SES -> PAC: MES Failure (Commissioned Pallet) - Modo 3"),
])
U_OUT = UDT("UDT_SES_Pal_PhysOUT", "Uscite fisiche verso SES, telecamera e stacklight (da mappare sulle uscite di campo)", [
    ("xCasePicked", "BOOL", "PAC -> SES: Case Picked"),
    ("xCaseOnPallet", "BOOL", "PAC -> SES: Case On Pallet"),
    ("xCaseReleased", "BOOL", "PAC -> SES: Case Released"),
    ("xCaseDropped", "BOOL", "PAC -> SES: Case Dropped"),
    ("xPalletComplete", "BOOL", "PAC -> SES: Pallet Complete"),
    ("xPartialPalletComplete", "BOOL", "PAC -> SES: Partial Pallet Complete"),
    ("xClearPallet", "BOOL", "PAC -> SES: Clear Pallet"),
    ("xPalletReady", "BOOL", "PAC -> SES: Pallet Ready (Modi 3-4)"),
    ("xPIVS_Trigger", "BOOL", "PAC -> PIVS: Pallet Infeed Vision System Trigger"),
    ("xLight_Green", "BOOL", "Stacklight etichetta pallet: verde"),
    ("xLight_Orange", "BOOL", "Stacklight etichetta pallet: arancio"),
    ("xLight_Red", "BOOL", "Stacklight etichetta pallet: rosso"),
])
U_PAR = UDT("UDT_SES_Pal_Par", "Parametri interfaccia SES (HMI)", [
    ("diWorkingMode", "DINT", "Modo 1-5 (par. 4): 1 serializz. + etichetta, 2 non serializz., 3 serializz. RFID+MES, "
                              "4 non serializz. RFID, 5 SES disabilitato"),
    ("diDelayTriggerPIVS", "DINT", "Trigger Delay Preset PIVS [ms]"),
    ("diTimeoutDataValidPIVS", "DINT", "Data Valid Window PIVS [ms]"),
    ("diWindowPalletReady", "DINT", "Pallet Ready Window [ms]"),
    ("diWindowCommissioning", "DINT", "Pallet Commissioning Window Timeout [ms]"),
    ("diWindowPalletLabel", "DINT", "Pallet Label Vision System Window Timeout [ms]"),
    ("diLightDuration", "DINT", "Durata luce stacklight [ms] (10000)"),
    ("diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]"),
    ("xClearPalletOnRFIDFail", "BOOL", "Clear Pallet su lettura RFID fallita (par. 8.8) - default 0 (par. 8.15)"),
    ("xClearAfterPalletComplete", "BOOL", "Clear Pallet dopo ogni Pallet Complete (diagrammi Phase 1)"),
    ("xLabelBlocksPalletComplete", "BOOL", "Modo 1: Pallet Complete successivo solo dopo la scansione (par. 6.2.2.5)"),
])
U_MACH = UDT("UDT_SES_Pal_Machine", "Interfaccia tra la logica macchina e i blocchi SES", [
    ("xRqPIVSTrigger", "BOOL", "IN: cassa in posizione di ispezione PIVS"),
    ("xPalletBuildInProgress", "BOOL", "IN: pallet in costruzione"),
    ("xCasePicked", "BOOL", "IN: cassa presa dal robot"),
    ("xCaseDepositedOnPallet", "BOOL", "IN: cassa depositata sul pallet"),
    ("xCaseReleasedNotOnPallet", "BOOL", "IN: cassa rilasciata allo scarto"),
    ("xCaseDropped", "BOOL", "IN: cassa caduta"),
    ("xRqPartialPallet", "BOOL", "IN: pulsante HMI Partial Pallet"),
    ("xRqPalletComplete", "BOOL", "IN: capacita' raggiunta o HMI Release In Process Pallet"),
    ("xClearPermission", "BOOL", "IN: Area 1/2 svuotate, si puo' inviare Clear Pallet"),
    ("xRFIDReadOK", "BOOL", "IN: lettura RFID riuscita"),
    ("xRFIDReadFailed", "BOOL", "IN: lettura RFID fallita"),
    ("xResetPalletIDResult", "BOOL", "IN: pallet uscito dall'area di formazione"),
    ("xAlarmReset", "BOOL", "IN: reset allarmi"),
    ("xRqClearPallet", "BOOL", "IN/OUT: richiesta Clear Pallet (cambio modo, inizio lotto, rimozione pallet, HMI...)"),
    ("xRqPhaseStop", "BOOL", "OUT: richiesta arresto (latch, da resettare in macchina)"),
    ("xMode1Active", "BOOL", "OUT"), ("xMode2Active", "BOOL", "OUT"), ("xMode3Active", "BOOL", "OUT"),
    ("xMode4Active", "BOOL", "OUT"), ("xMode5Active", "BOOL", "OUT: SES disabilitato"),
    ("xPIVSEnabled", "BOOL", "OUT: PIVS abilitata (Modi 1-4)"),
    ("xBuildSignalsEnabled", "BOOL", "OUT: segnali di pallettizzazione abilitati"),
    ("xPalletLabelEnabled", "BOOL", "OUT: etichetta pallet/stacklight (Modo 1)"),
    ("xCommissioningEnabled", "BOOL", "OUT: commissioning MES via SES (Modo 3)"),
    ("xPalletIDEnabled", "BOOL", "OUT: RFID/OPC/heartbeat (Modi 3-4)"),
    ("xPalletCompleteBlocked", "BOOL", "Interno: Pallet Complete bloccato"),
    ("xPIVS_CaseGood", "BOOL", "OUT impulso: cassa buona"),
    ("xPIVS_RqEject", "BOOL", "OUT impulso: cassa allo scarto PIVS"),
    ("xPIVS_InspectionInProgress", "BOOL", "OUT"),
    ("xPalletCompletePending", "BOOL", "OUT"),
    ("xCommWaitingResult", "BOOL", "OUT: in attesa esito commissioning"),
    ("xPalletAccepted", "BOOL", "OUT impulso: pallet accettato"),
    ("xPalletRejected", "BOOL", "OUT impulso: pallet da scartare"),
    ("xPalletLabelPending", "BOOL", "OUT: etichetta pallet in attesa di scansione"),
    ("xPalletIDCheckInProgress", "BOOL", "OUT"),
    ("xPalletIDGood", "BOOL", "OUT: si puo' pallettizzare"),
    ("xPalletIDBad", "BOOL", "OUT: scartare il pallet vuoto"),
    ("xMSG_WaitingScan", "BOOL", "MSG HMI"), ("xMSG_GoodLabel", "BOOL", "MSG HMI"),
    ("xMSG_InspectionFailed", "BOOL", "MSG HMI"), ("xMSG_SerDataFailure", "BOOL", "MSG HMI"),
])
U_ALM = UDT("UDT_SES_Pal_Alarms", "Allarmi/warning interfaccia SES (par. 9.1.1) - da collegare all'array allarmi macchina", [
    ("xPIVS_StationNotReady", "BOOL", "Pallet Infeed Vision System Station Not Ready"),
    ("xPIVS_StationReadyDropped", "BOOL", "Caduta Station Ready a pallet in costruzione"),
    ("xPIVS_TimingFault", "BOOL", "WRNG Pallet Infeed Vision System Timing Fault"),
    ("xPIVS_PassFailStuckHigh", "BOOL", "Pallet Infeed Vision System Result Stuck High"),
    ("xPIVS_DataValidStuckHigh", "BOOL", "Pallet Infeed Vision System Timing Fault Stuck High"),
    ("xPIVS_DataValidUnexpected", "BOOL", "Data Valid PIVS inatteso"),
    ("xCaseDropped", "BOOL", "Case Dropped"),
    ("xComm_TimingFault", "BOOL", "Pallet Commissioning Timing Fault"),
    ("xComm_MESFailure", "BOOL", "WRNG MES Failure: Communication/Pallet Inventory Creation"),
    ("xComm_AggregationFailure", "BOOL", "WRNG Pallet Aggregation failure. Remove inventory from MES"),
    ("xComm_PassFailStuckHigh", "BOOL", "Commissioned Pallet System Result Stuck High"),
    ("xComm_DataValidStuckHigh", "BOOL", "Commissioned Pallet System Timing Fault Stuck High"),
    ("xComm_MESFailureStuckHigh", "BOOL", "Pallet MES Failure Stuck High"),
    ("xComm_DataValidUnexpected", "BOOL", "Data Valid commissioning inatteso"),
    ("xPLVS_TimeoutDataValid", "BOOL", "WRNG Pallet Label Vision System Timing Fault (finestra)"),
    ("xPLVS_TimingFault", "BOOL", "Pallet Label Vision System Timing Fault"),
    ("xPLVS_PassFailStuckHigh", "BOOL", "Pallet Label Vision System Result Stuck High"),
    ("xPLVS_DataValidStuckHigh", "BOOL", "Pallet Label Vision System Timing Fault Stuck High"),
    ("xPLVS_SerDataFailStuckHigh", "BOOL", "Pallet Label Vision System Serialization Data Failure Stuck High"),
    ("xHeartbeatTimeout", "BOOL", "Pallet Level Machine to SES Heartbeat Timing Fault"),
    ("xPalletIDMismatch", "BOOL", "Pallet ID OPC Mismatch"),
    ("xPalletIDTimeout", "BOOL", "WRNG Pallet ID Timeout"),
])
U_EVT = UDT("UDT_SES_Pal_Events", "Impulsi di un ciclo generati dai blocchi SES", [
    ("xPIVS_Triggered", "BOOL", ""), ("xPIVS_CaseBad", "BOOL", ""), ("xPIVS_DVTimeout", "BOOL", ""),
    ("xPalletCompleteSent", "BOOL", ""), ("xClearPalletSent", "BOOL", ""),
    ("xComm_MESFailure", "BOOL", ""), ("xComm_AggregationFailure", "BOOL", ""), ("xComm_DVTimeout", "BOOL", ""),
    ("xPLVS_Good", "BOOL", ""), ("xPLVS_Bad", "BOOL", ""), ("xPLVS_SerDataFailure", "BOOL", ""),
    ("xRFIDReadOK", "BOOL", ""), ("xRFIDReadFail", "BOOL", ""), ("xOPCHandshakeFail", "BOOL", ""),
])
U_CNT = UDT("UDT_SES_Pal_Counters", "Contatori prestazioni (par. 9.1.3) - lettura OPC UA", [
    ("diPIVS_Total", "DINT", "Total = Pass + Fail + Data Valid Timeout"), ("diPIVS_Pass", "DINT", ""),
    ("diPIVS_Fail", "DINT", ""), ("diPIVS_DVTimeout", "DINT", ""),
    ("diPLVS_Total", "DINT", "Total = Pass + Fail + Serialization Data Failure"), ("diPLVS_Pass", "DINT", ""),
    ("diPLVS_Fail", "DINT", ""), ("diPLVS_SerDataFailure", "DINT", ""),
    ("diComm_Total", "DINT", "Total = Pass + Fail + Data Valid Timeout + MES Failure"), ("diComm_Pass", "DINT", ""),
    ("diComm_Fail", "DINT", ""), ("diComm_DVTimeout", "DINT", ""), ("diComm_MESFailure", "DINT", ""),
    ("diRFID_ReadOK", "DINT", ""), ("diRFID_ReadFail", "DINT", ""), ("diOPC_HandshakeFail", "DINT", ""),
    ("xReset", "BOOL", "Reset contatori (password)"),
])
UDTS = [U_OEM, U_IN, U_OUT, U_PAR, U_MACH, U_ALM, U_EVT, U_CNT]

CTRL_TAGS = [("PAL_OEM", "UDT_PAL_OEM", "Tag OPC con il SES Systech (par. 6.3) - nome imposto dalla specifica")]
PROG_TAGS = [
    ("SES_IN", "UDT_SES_Pal_PhysIN", "Ingressi fisici SES - mappare sugli ingressi di campo"),
    ("SES_OUT", "UDT_SES_Pal_PhysOUT", "Uscite fisiche SES/telecamera/stacklight - mappare sulle uscite di campo"),
    ("SES_Par", "UDT_SES_Pal_Par", "Parametri"),
    ("SES_Mach", "UDT_SES_Pal_Machine", "Interfaccia con la logica macchina"),
    ("SES_Alm", "UDT_SES_Pal_Alarms", "Allarmi"),
    ("SES_Evt", "UDT_SES_Pal_Events", "Impulsi eventi"),
    ("SES_Cnt", "UDT_SES_Pal_Counters", "Contatori"),
    ("sRFIDPalletID", "STRING", "Pallet ID letto dal lettore RFID (scritto dalla logica RFID)"),
    ("xFirstScan", "BOOL", "Primo ciclo (da S:FS)"),
    ("PalletInfeed", "SES_PalletInfeed", "Istanza PIVS"),
    ("PalletBuild", "SES_PalletBuild", "Istanza segnali pallettizzazione"),
    ("PalletComm", "SES_PalletCommissioning", "Istanza commissioning"),
    ("PalletLabel", "SES_PalletLabel", "Istanza etichetta pallet / stacklight"),
    ("PalletID", "SES_PalletID", "Istanza Pallet ID / OPC / heartbeat"),
]
M, P, IN, OUT, AL, EV = "SES_Mach.", "SES_Par.", "SES_IN.", "SES_OUT.", "SES_Alm.", "SES_Evt."
main = [("", "NOP();"), ("Primo ciclo", "XIC(S:FS)OTE(xFirstScan);"), ("", "JSR(R01_Modes,0);"),
        ("", "JSR(R02_SES_Interface,0);"), ("", "JSR(R03_Counters,0);")]
modes = [
    ("Selezione modo (par. 4)",
     "[EQ(SES_Par.diWorkingMode,1) OTE(SES_Mach.xMode1Active) ,EQ(SES_Par.diWorkingMode,2) OTE(SES_Mach.xMode2Active) "
     ",EQ(SES_Par.diWorkingMode,3) OTE(SES_Mach.xMode3Active) ,EQ(SES_Par.diWorkingMode,4) OTE(SES_Mach.xMode4Active) "
     ",[EQ(SES_Par.diWorkingMode,5) ,LT(SES_Par.diWorkingMode,1) ,GT(SES_Par.diWorkingMode,5) ] OTE(SES_Mach.xMode5Active) ];"),
    ("PIVS: Modi 1-4. Segnali di pallettizzazione: Modi 1 e 3 (serializzato) - vedi incongruenza par. 6.1 vs 4.2/7.2",
     "[XIO(SES_Mach.xMode5Active) OTE(SES_Mach.xPIVSEnabled) ,[XIC(SES_Mach.xMode1Active) ,XIC(SES_Mach.xMode3Active) ] "
     "OTE(SES_Mach.xBuildSignalsEnabled) ,XIC(SES_Mach.xMode1Active) OTE(SES_Mach.xPalletLabelEnabled) "
     ",XIC(SES_Mach.xMode3Active) OTE(SES_Mach.xCommissioningEnabled) ,[XIC(SES_Mach.xMode3Active) "
     ",XIC(SES_Mach.xMode4Active) ] OTE(SES_Mach.xPalletIDEnabled) ];"),
    ("Pallet Complete bloccato: attesa esito commissioning (Modo 3) o scansione etichetta (Modo 1, opzionale)",
     "[XIC(PalletComm.Q_xWaitingResult) ,XIC(SES_Par.xLabelBlocksPalletComplete) XIC(PalletLabel.Q_xLabelPending) ]"
     "OTE(SES_Mach.xPalletCompleteBlocked);"),
    ("Valori di default se il parametro vale 0 (da concordare con Systech in FAT)",
     "[EQ(SES_Par.diTimeoutDataValidPIVS,0) MOVE(1000,SES_Par.diTimeoutDataValidPIVS) ,EQ(SES_Par.diWindowPalletReady,0) "
     "MOVE(5000,SES_Par.diWindowPalletReady) ,EQ(SES_Par.diWindowCommissioning,0) MOVE(30000,SES_Par.diWindowCommissioning) "
     ",EQ(SES_Par.diWindowPalletLabel,0) MOVE(600000,SES_Par.diWindowPalletLabel) ,EQ(SES_Par.diLightDuration,0) "
     "MOVE(10000,SES_Par.diLightDuration) ,EQ(SES_Par.diTimeStuckHigh,0) MOVE(3000,SES_Par.diTimeStuckHigh) ];"),
]
iface = [
    ("Pallet Infeed Vision System", V.call("PalletInfeed", {
        "PI_HW_xPassFail": IN + "xPIVS_PassFail", "PI_HW_xDataValid": IN + "xPIVS_DataValid",
        "PI_HW_xStationReady": IN + "xPIVS_StationReady", "I_xEnable": M + "xPIVSEnabled",
        "I_xRqTrigger": M + "xRqPIVSTrigger", "I_xPalletBuildInProgress": M + "xPalletBuildInProgress",
        "I_xAlarmReset": M + "xAlarmReset", "I_xFirstScan": "xFirstScan", "I_diDelayTrigger": P + "diDelayTriggerPIVS",
        "I_diDurationTrigger": 100, "I_diTimeoutDataValid": P + "diTimeoutDataValidPIVS",
        "I_diTimeStuckHigh": P + "diTimeStuckHigh", "iq_xRqClearPallet": M + "xRqClearPallet",
        "iq_xPhaseStopRequest": M + "xRqPhaseStop", "PQ_HW_xPIVSTrigger": OUT + "xPIVS_Trigger",
        "Q_xInspectionInProgress": M + "xPIVS_InspectionInProgress", "Q_xTriggered": EV + "xPIVS_Triggered",
        "Q_xCaseGood": M + "xPIVS_CaseGood", "Q_xCaseBad": EV + "xPIVS_CaseBad", "Q_xDVTimeout": EV + "xPIVS_DVTimeout",
        "Q_xRqEject": M + "xPIVS_RqEject", "Q_xALRM_StationNotReady": AL + "xPIVS_StationNotReady",
        "Q_xALRM_StationReadyDropped": AL + "xPIVS_StationReadyDropped", "Q_xWRNG_TimingFault": AL + "xPIVS_TimingFault",
        "Q_xALRM_PassFailStuckHigh": AL + "xPIVS_PassFailStuckHigh",
        "Q_xALRM_DataValidStuckHigh": AL + "xPIVS_DataValidStuckHigh",
        "Q_xALRM_DataValidUnexpected": AL + "xPIVS_DataValidUnexpected"})),
    ("Segnali di pallettizzazione", B.call("PalletBuild", {
        "I_xEnable": M + "xBuildSignalsEnabled", "I_xCasePicked": M + "xCasePicked",
        "I_xCaseDepositedOnPallet": M + "xCaseDepositedOnPallet", "I_xCaseReleasedNotOnPallet": M + "xCaseReleasedNotOnPallet",
        "I_xCaseDropped": M + "xCaseDropped", "I_xRqPartialPallet": M + "xRqPartialPallet",
        "I_xRqPalletComplete": M + "xRqPalletComplete", "I_xPalletCompleteBlocked": M + "xPalletCompleteBlocked",
        "I_xClearAfterPalletComplete": P + "xClearAfterPalletComplete", "I_xClearPermission": M + "xClearPermission",
        "I_xAlarmReset": M + "xAlarmReset", "I_xFirstScan": "xFirstScan", "I_diDurationPulse": 150,
        "I_diDelayCaseReleased": 20, "iq_xRqClearPallet": M + "xRqClearPallet", "iq_xPhaseStopRequest": M + "xRqPhaseStop",
        "PQ_HW_xCasePicked": OUT + "xCasePicked", "PQ_HW_xCaseOnPallet": OUT + "xCaseOnPallet",
        "PQ_HW_xCaseReleased": OUT + "xCaseReleased", "PQ_HW_xCaseDropped": OUT + "xCaseDropped",
        "PQ_HW_xPartialPalletComplete": OUT + "xPartialPalletComplete", "PQ_HW_xPalletComplete": OUT + "xPalletComplete",
        "PQ_HW_xClearPallet": OUT + "xClearPallet", "Q_xPalletCompletePending": M + "xPalletCompletePending",
        "Q_xPalletCompleteSent": EV + "xPalletCompleteSent", "Q_xClearPalletSent": EV + "xClearPalletSent",
        "Q_xALRM_CaseDropped": AL + "xCaseDropped"})),
    ("Commissioning pallet (Modo 3)", K.call("PalletComm", {
        "PI_HW_xPassFail": IN + "xComm_PassFail", "PI_HW_xDataValid": IN + "xComm_DataValid",
        "PI_HW_xMESFailure": IN + "xComm_MESFailure", "I_xEnable": M + "xCommissioningEnabled",
        "I_xPalletCompleteSent": EV + "xPalletCompleteSent", "I_xAlarmReset": M + "xAlarmReset",
        "I_xFirstScan": "xFirstScan", "I_diTimeoutDataValid": P + "diWindowCommissioning",
        "I_diTimeStuckHigh": P + "diTimeStuckHigh", "iq_xRqClearPallet": M + "xRqClearPallet",
        "iq_xPhaseStopRequest": M + "xRqPhaseStop", "Q_xWaitingResult": M + "xCommWaitingResult",
        "Q_xPalletAccepted": M + "xPalletAccepted", "Q_xPalletRejected": M + "xPalletRejected",
        "Q_xMESFailure": EV + "xComm_MESFailure", "Q_xAggregationFailure": EV + "xComm_AggregationFailure",
        "Q_xDVTimeout": EV + "xComm_DVTimeout", "Q_xALRM_TimingFault": AL + "xComm_TimingFault",
        "Q_xWRNG_MESFailure": AL + "xComm_MESFailure", "Q_xWRNG_AggregationFailure": AL + "xComm_AggregationFailure",
        "Q_xALRM_PassFailStuckHigh": AL + "xComm_PassFailStuckHigh",
        "Q_xALRM_DataValidStuckHigh": AL + "xComm_DataValidStuckHigh",
        "Q_xALRM_MESFailureStuckHigh": AL + "xComm_MESFailureStuckHigh",
        "Q_xALRM_DataValidUnexpected": AL + "xComm_DataValidUnexpected"})),
    ("Etichetta pallet con scanner manuale + stacklight (Modo 1)", S.call("PalletLabel", {
        "PI_HW_xPassFail": IN + "xPLVS_PassFail", "PI_HW_xDataValid": IN + "xPLVS_DataValid",
        "PI_HW_xSerDataFailure": IN + "xPLVS_SerDataFailure", "I_xEnable": M + "xPalletLabelEnabled",
        "I_xPalletCompleteSent": EV + "xPalletCompleteSent", "I_xAlarmReset": M + "xAlarmReset",
        "I_xFirstScan": "xFirstScan", "I_diLightDuration": P + "diLightDuration", "I_diFlashPeriod": 500,
        "I_diWindowDataValid": P + "diWindowPalletLabel", "I_diTimingFault": 1000, "I_diTimeStuckHigh": P + "diTimeStuckHigh",
        "iq_xPhaseStopRequest": M + "xRqPhaseStop", "PQ_HW_xLightGreen": OUT + "xLight_Green",
        "PQ_HW_xLightOrange": OUT + "xLight_Orange", "PQ_HW_xLightRed": OUT + "xLight_Red",
        "Q_xLabelPending": M + "xPalletLabelPending", "Q_xLabelGood": EV + "xPLVS_Good", "Q_xLabelBad": EV + "xPLVS_Bad",
        "Q_xSerDataFailure": EV + "xPLVS_SerDataFailure", "Q_xMSG_WaitingScan": M + "xMSG_WaitingScan",
        "Q_xMSG_GoodLabel": M + "xMSG_GoodLabel", "Q_xMSG_InspectionFailed": M + "xMSG_InspectionFailed",
        "Q_xMSG_SerDataFailure": M + "xMSG_SerDataFailure", "Q_xWRNG_TimeoutDataValid": AL + "xPLVS_TimeoutDataValid",
        "Q_xALRM_TimingFault": AL + "xPLVS_TimingFault", "Q_xALRM_PassFailStuckHigh": AL + "xPLVS_PassFailStuckHigh",
        "Q_xALRM_DataValidStuckHigh": AL + "xPLVS_DataValidStuckHigh",
        "Q_xALRM_SerDataFailStuckHigh": AL + "xPLVS_SerDataFailStuckHigh"})),
    ("Pallet ID RFID / OPC / heartbeat (Modi 3-4)", D.call("PalletID", {
        "I_xEnable": M + "xPalletIDEnabled", "I_xHeartbeatEnable": M + "xPalletIDEnabled",
        "I_xRFIDReadOK": M + "xRFIDReadOK", "I_xRFIDReadFailed": M + "xRFIDReadFailed",
        "I_xResetResult": M + "xResetPalletIDResult", "I_xClearPalletOnReadFail": P + "xClearPalletOnRFIDFail",
        "I_xAlarmReset": M + "xAlarmReset", "I_xFirstScan": "xFirstScan", "I_diDelayPalletReady": 1000,
        "I_diDurationPalletReady": 150, "I_diWindowPalletReady": P + "diWindowPalletReady",
        "I_diHeartbeatPeriod": 1000, "I_diHeartbeatTimeout": 2000, "iq_PalOEM": "PAL_OEM",
        "iq_sRFIDPalletID": "sRFIDPalletID", "iq_xRqClearPallet": M + "xRqClearPallet",
        "iq_xPhaseStopRequest": M + "xRqPhaseStop", "PQ_HW_xPalletReady": OUT + "xPalletReady",
        "Q_xPalletIDCheckInProgress": M + "xPalletIDCheckInProgress", "Q_xPalletIDGood": M + "xPalletIDGood",
        "Q_xPalletIDBad": M + "xPalletIDBad", "Q_xRFIDReadOK": EV + "xRFIDReadOK", "Q_xRFIDReadFail": EV + "xRFIDReadFail",
        "Q_xOPCHandshakeFail": EV + "xOPCHandshakeFail", "Q_xALRM_HeartbeatTimeout": AL + "xHeartbeatTimeout",
        "Q_xALRM_PalletIDMismatch": AL + "xPalletIDMismatch", "Q_xWRNG_PalletIDTimeout": AL + "xPalletIDTimeout"})),
]
counters = [
    ("Contatori PIVS (par. 9.1.3.1)",
     "[XIC(SES_Mach.xPIVS_CaseGood) ADD(SES_Cnt.diPIVS_Pass,1,SES_Cnt.diPIVS_Pass) ,XIC(SES_Evt.xPIVS_CaseBad) "
     "ADD(SES_Cnt.diPIVS_Fail,1,SES_Cnt.diPIVS_Fail) ,XIC(SES_Evt.xPIVS_DVTimeout) ADD(SES_Cnt.diPIVS_DVTimeout,1,SES_Cnt.diPIVS_DVTimeout) "
     ",ADD(SES_Cnt.diPIVS_Pass,SES_Cnt.diPIVS_Fail,SES_Cnt.diPIVS_Total) ,ADD(SES_Cnt.diPIVS_Total,SES_Cnt.diPIVS_DVTimeout,SES_Cnt.diPIVS_Total) ];"),
    ("Contatori etichetta pallet (par. 9.1.3.2)",
     "[XIC(SES_Evt.xPLVS_Good) ADD(SES_Cnt.diPLVS_Pass,1,SES_Cnt.diPLVS_Pass) ,XIC(SES_Evt.xPLVS_Bad) "
     "ADD(SES_Cnt.diPLVS_Fail,1,SES_Cnt.diPLVS_Fail) ,XIC(SES_Evt.xPLVS_SerDataFailure) "
     "ADD(SES_Cnt.diPLVS_SerDataFailure,1,SES_Cnt.diPLVS_SerDataFailure) ,ADD(SES_Cnt.diPLVS_Pass,SES_Cnt.diPLVS_Fail,SES_Cnt.diPLVS_Total) "
     ",ADD(SES_Cnt.diPLVS_Total,SES_Cnt.diPLVS_SerDataFailure,SES_Cnt.diPLVS_Total) ];"),
    ("Contatori pallet commissionati (par. 9.1.3.3): Fail = scarti non dovuti a MES o timeout",
     "[XIC(SES_Mach.xPalletAccepted) ADD(SES_Cnt.diComm_Pass,1,SES_Cnt.diComm_Pass) ,XIC(SES_Mach.xPalletRejected) "
     "XIO(SES_Evt.xComm_MESFailure) XIO(SES_Evt.xComm_DVTimeout) ADD(SES_Cnt.diComm_Fail,1,SES_Cnt.diComm_Fail) "
     ",XIC(SES_Evt.xComm_DVTimeout) ADD(SES_Cnt.diComm_DVTimeout,1,SES_Cnt.diComm_DVTimeout) ,XIC(SES_Evt.xComm_MESFailure) "
     "ADD(SES_Cnt.diComm_MESFailure,1,SES_Cnt.diComm_MESFailure) ,ADD(SES_Cnt.diComm_Pass,SES_Cnt.diComm_Fail,SES_Cnt.diComm_Total) "
     ",ADD(SES_Cnt.diComm_Total,SES_Cnt.diComm_DVTimeout,SES_Cnt.diComm_Total) "
     ",ADD(SES_Cnt.diComm_Total,SES_Cnt.diComm_MESFailure,SES_Cnt.diComm_Total) ];"),
    ("Contatori RFID / OPC",
     "[XIC(SES_Evt.xRFIDReadOK) ADD(SES_Cnt.diRFID_ReadOK,1,SES_Cnt.diRFID_ReadOK) ,XIC(SES_Evt.xRFIDReadFail) "
     "ADD(SES_Cnt.diRFID_ReadFail,1,SES_Cnt.diRFID_ReadFail) ,XIC(SES_Evt.xOPCHandshakeFail) "
     "ADD(SES_Cnt.diOPC_HandshakeFail,1,SES_Cnt.diOPC_HandshakeFail) ];"),
    ("Reset contatori",
     "XIC(SES_Cnt.xReset)[MOVE(0,SES_Cnt.diPIVS_Total) MOVE(0,SES_Cnt.diPIVS_Pass) ,MOVE(0,SES_Cnt.diPIVS_Fail) "
     "MOVE(0,SES_Cnt.diPIVS_DVTimeout) ,MOVE(0,SES_Cnt.diPLVS_Total) MOVE(0,SES_Cnt.diPLVS_Pass) ,MOVE(0,SES_Cnt.diPLVS_Fail) "
     "MOVE(0,SES_Cnt.diPLVS_SerDataFailure) ,MOVE(0,SES_Cnt.diComm_Total) MOVE(0,SES_Cnt.diComm_Pass) ,MOVE(0,SES_Cnt.diComm_Fail) "
     "MOVE(0,SES_Cnt.diComm_DVTimeout) ,MOVE(0,SES_Cnt.diComm_MESFailure) MOVE(0,SES_Cnt.diRFID_ReadOK) "
     ",MOVE(0,SES_Cnt.diRFID_ReadFail) MOVE(0,SES_Cnt.diOPC_HandshakeFail) ,OTU(SES_Cnt.xReset) ];"),
]
ROUTINES = [("Main", main), ("R01_Modes", modes), ("R02_SES_Interface", iface), ("R03_Counters", counters)]

if __name__ == "__main__":
    errs = []
    for a in AOIS:
        errs += check_aoi(a, {x.name: x for x in AOIS})
    errs += check_program("SES_Pallet_M1P", UDTS, AOIS, CTRL_TAGS, PROG_TAGS, ROUTINES)
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    x = program_l5x("SES_Pallet_M1P", "M1P_PALLET", UDTS, AOIS, CTRL_TAGS, PROG_TAGS, ROUTINES,
                    "Interfaccia Pallet Level Machine <-> SES Systech Sentri 2 - " + REF)
    open(sys.argv[1], "w", encoding="utf-8").write(x)
    print("OK", sys.argv[1], len(x))
