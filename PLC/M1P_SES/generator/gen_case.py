# -*- coding: utf-8 -*-
"""SES_Case_M1P - Case Level Pack By Layer (SRL-BP-IDAP-M1P-CASE-PBL-OEM-INTERFACE-SPEC v1.0)."""
import sys
from l5xgen import UDT, AOI, program_l5x, check_aoi, check_program

REF = "Rif. SRL-BP-IDAP-M1P-CASE-PBL-OEM-INTERFACE-SPEC v1.0"

# =====================================================================================
# AOI 1 - SES_CaseInfeed_PBL : handshake Ready to Pack / Packing / strati / Case Passed
# =====================================================================================
A = AOI("SES_CaseInfeed_PBL",
        "Case Infeed Vision System (CIVS) - Pack By Layer. Handshake Ready to Pack/Packing, trigger strato "
        "con retry, Layer Passed/Layer Data Valid, Layer Confirmed, Case Passed, Clear Pending Case. " + REF
        + " par. 6.2, 6.5.1, 8.1, 8.3")
A.inp("PI_HW_xPacking", "BOOL", "Physical Input - PACKING (SES)")
A.inp("PI_HW_xLayerPassed", "BOOL", "Physical Input - LAYER PASSED (SES)")
A.inp("PI_HW_xLayerDataValid", "BOOL", "Physical Input - LAYER DATA VALID (SES)")
A.inp("PI_HW_xCasePassed", "BOOL", "Physical Input - CASE PASSED (SES)")
A.inp("I_xEnable", "BOOL", "CIVS abilitata (Modo 1 / Modo 2)")
A.inp("I_xRqReadyToPack", "BOOL", "Macchina: cassa vuota in posizione di riempimento e cartoni davanti allo spintore")
A.inp("I_xRqLayerTrigger", "BOOL", "Macchina: strato inserito in cassa e spintore arretrato -> richiesta foto")
A.inp("I_xCaseOutOfPackPosition", "BOOL", "Macchina: cassa uscita dalla posizione di riempimento")
A.inp("I_xClearCasepackerIssued", "BOOL", "Segnale Clear Casepacker inviato al SES (reset sequenza)")
A.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
A.inp("I_xFirstScan", "BOOL", "First scan")
A.inp("I_diLayersPerCase", "DINT", "Numero strati per cassa (ricetta)")
A.inp("I_diMaxRetries", "DINT", "Case Infeed Retry Input (0 = nessun retry) - par. 9.1.2")
A.inp("I_diDelayTrigger", "DINT", "Ritardo trigger CIVS [ms] - Trigger Delay Preset")
A.inp("I_diDurationTrigger", "DINT", "Durata impulso trigger CIVS [ms] (20-100)")
A.inp("I_diDurationLayerConfirmed", "DINT", "Durata impulso Layer Confirmed [ms] (>=100)")
A.inp("I_diDurationClearPendingCase", "DINT", "Durata impulso Clear Pending Case [ms] (100)")
A.inp("I_diTimeoutPacking", "DINT", "Timeout Packing dopo Ready to Pack [ms] - par. 8.1.7")
A.inp("I_diTimeoutLayerDataValid", "DINT", "Timeout Layer Data Valid [ms] - Data Valid Timer Preset")
A.inp("I_diTimeoutCasePassed", "DINT", "Timeout caduta Packing dopo ultimo Layer Confirmed [ms]")
A.inp("I_diWindowCasePassed", "DINT", "Finestra lettura Case Passed dopo caduta Packing [ms]")
A.inp("I_diDelayPrintEnable", "DINT", "Ritardo minimo Print Data Transfer dopo caduta Ready to Pack [ms] (>=1000)")
A.inp("I_diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms] - par. 8.3.3")
A.io("iq_xRqClearPendingCase", "BOOL", "Rq Clear Pending Case (settata dalla macchina, resettata dall'AOI)")
A.io("iq_xPrintDataTransferEnable", "BOOL", "Abilitazione Print Data Transfer (settata dall'AOI, resettata da SES_CaseLabel)")
A.io("iq_xRqClearCasepacker", "BOOL", "Rq Clear Casepacker")
A.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
A.out("PQ_HW_xReadyToPack", "BOOL", "Physical Output - READY TO PACK")
A.out("PQ_HW_xCIVSTrigger", "BOOL", "Physical Output - CASE INFEED VISION SYSTEM TRIGGER")
A.out("PQ_HW_xLayerConfirmed", "BOOL", "Physical Output - LAYER CONFIRMED")
A.out("PQ_HW_xClearPendingCase", "BOOL", "Physical Output - CLEAR PENDING CASE")
A.out("Q_xReadyForLayerTrigger", "BOOL", "Pronto a ricevere lo strato successivo")
A.out("Q_xCaseInProgress", "BOOL", "Cassa in riempimento (sequenza attiva)")
A.out("Q_xCaseAborted", "BOOL", "Strato KO definitivo: cassa da chiudere senza altri strati (forward process)")
A.out("Q_xLastLayerDone", "BOOL", "Tutti gli strati della cassa sono stati confermati")
A.out("Q_diLayerCount", "DINT", "Strati confermati nella cassa")
A.out("Q_diRetryCount", "DINT", "Retry eseguiti sullo strato corrente")
A.out("Q_xLayerGood", "BOOL", "Impulso: strato buono (contatore Pass)")
A.out("Q_xLayerBad", "BOOL", "Impulso: strato KO dopo i retry (contatore Fail)")
A.out("Q_xLayerRetry", "BOOL", "Impulso: retry trigger (contatore Retry)")
A.out("Q_xLayerDVTimeout", "BOOL", "Impulso: Layer Data Valid non ricevuto (contatore DV Timeout)")
A.out("Q_xCaseGood", "BOOL", "Impulso: Case Passed letto alla caduta di Packing")
A.out("Q_xCaseBad", "BOOL", "Impulso: cassa KO (Case Passed assente)")
A.out("Q_xALRM_StationNotReady", "BOOL", "ALRM: Case Infeed Vision System Station Not Ready")
A.out("Q_xALRM_TimingFault", "BOOL", "ALRM: Case Infeed Vision System Timing Fault")
A.out("Q_xALRM_PackingDropUnexpected", "BOOL", "ALRM: caduta Packing inattesa -> Clear Casepacker (par. 8.3.1.1)")
A.out("Q_xALRM_CasePassedTimeout", "BOOL", "ALRM: Packing non ricaduto dopo l'ultimo Layer Confirmed")
A.out("Q_xALRM_LayerPassedStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Layer Passed Result Signal Error")
A.out("Q_xALRM_LayerDataValidStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Layer Data Valid Signal Error")
A.out("Q_xALRM_CasePassedStuckHigh", "BOOL", "ALRM: Case Infeed Vision System Case Passed Signal Error")
A.out("Q_xALRM_DataValidUnexpected", "BOOL", "ALRM: Layer Data Valid inatteso")
A.loc("iStep", "DINT", "Passo sequenza: 0 riposo, 10 attesa Packing, 20 attesa strato, 25 trigger, 30 attesa DV, "
      "35 valutazione, 40 Layer Confirmed, 50 attesa caduta Packing, 55 lettura Case Passed, 60 uscita cassa, 99 Clear Pending")
A.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Ritardo trigger", "Impulso trigger", "Impulso Layer Confirmed", "Timeout Packing",
                       "Timeout Layer DV", "Timeout caduta Packing", "Finestra Case Passed",
                       "Impulso Clear Pending Case", "Ritardo abilitazione Print Data Transfer",
                       "Stuck Layer Passed", "Stuck Layer DV", "Stuck Case Passed"], 1):
    A.loc("T%d" % i, "TIMER", d)
A.loc("xDVRise", "BOOL", "Fronte salita Layer Data Valid")
A.loc("xLayerPassedSeen", "BOOL", "Layer Passed visto nella finestra di attesa")
A.loc("xLayerGood", "BOOL", "Esito strato memorizzato")
A.loc("xTrigReqMem", "BOOL", "Richiesta trigger gia' servita")
A.loc("xLastOrAborted", "BOOL", "Ultimo strato oppure cassa abortita")
A.loc("xCasePassedSeen", "BOOL", "Case Passed visto")
A.loc("xCaseCompleted", "BOOL", "Cassa uscita: avvia ritardo abilitazione stampa")
A.loc("xAlmDVUnexp", "BOOL", "Memoria allarme DV inatteso")
A.loc("xAlmPackDrop", "BOOL", "Memoria allarme caduta Packing")

A.rung("NOP();", "V01: 26-11-2026 - " + REF)
A.rung("[MOVE(I_diDelayTrigger,T1.PRE) MOVE(I_diDurationTrigger,T2.PRE) ,MOVE(I_diDurationLayerConfirmed,T3.PRE) "
       "MOVE(I_diTimeoutPacking,T4.PRE) ,MOVE(I_diTimeoutLayerDataValid,T5.PRE) MOVE(I_diTimeoutCasePassed,T6.PRE) "
       ",MOVE(I_diWindowCasePassed,T7.PRE) MOVE(I_diDurationClearPendingCase,T8.PRE) ,MOVE(I_diDelayPrintEnable,T9.PRE) "
       "MOVE(I_diTimeStuckHigh,T10.PRE) ,MOVE(I_diTimeStuckHigh,T11.PRE) MOVE(I_diTimeStuckHigh,T12.PRE) ];",
       "Preset timer")
A.rung("[OTU(Q_xLayerGood) ,OTU(Q_xLayerBad) ,OTU(Q_xLayerRetry) ,OTU(Q_xLayerDVTimeout) ,OTU(Q_xCaseGood) "
       ",OTU(Q_xCaseBad) ];", "Reset uscite impulsive (valide un solo ciclo)")
A.rung("XIC(PI_HW_xLayerDataValid)ONS(Imp[0])OTE(xDVRise);", "Fronte salita Layer Data Valid")
A.rung("XIC(I_xEnable)XIC(xDVRise)NE(iStep,30)OTL(xAlmDVUnexp);",
       "Layer Data Valid ricevuto senza trigger in corso")
A.rung("[XIO(I_xEnable) ,XIC(I_xFirstScan) ,XIC(I_xClearCasepackerIssued) ][MOVE(0,iStep) ,MOVE(0,Q_diLayerCount) "
       ",MOVE(0,Q_diRetryCount) ,OTU(PQ_HW_xReadyToPack) ,OTU(Q_xCaseAborted) ,OTU(xTrigReqMem) ,OTU(xCaseCompleted) "
       ",OTU(iq_xRqClearPendingCase) ];",
       "Reset sequenza: CIVS disabilitata, first scan, Clear Casepacker inviato")
A.rung("XIC(iq_xRqClearPendingCase)[EQ(iStep,0) OTU(iq_xRqClearPendingCase) ,NE(iStep,0) NE(iStep,99) MOVE(99,iStep) ];",
       "Clear Pending Case: cassa rimossa dalla posizione di riempimento (par. 6.2.1.4, 8.3.1)")
A.rung("EQ(iStep,99)ONS(Imp[1])TOF(T8,?,?);")
A.rung("XIC(T8.DN)OTE(PQ_HW_xClearPendingCase);", "Physical Output - CLEAR PENDING CASE (100 ms)")
A.rung("EQ(iStep,99)XIO(T8.DN)[OTU(PQ_HW_xReadyToPack) ,OTU(iq_xRqClearPendingCase) ,OTU(Q_xCaseAborted) "
       ",OTU(xTrigReqMem) ,MOVE(0,Q_diLayerCount) ,MOVE(0,Q_diRetryCount) ,MOVE(0,iStep) ];",
       "Ready to Pack si abbassa solo dopo il Clear Pending Case")
A.rung("EQ(iStep,0)XIC(I_xEnable)XIC(I_xRqReadyToPack)XIO(iq_xRqClearPendingCase)XIO(I_xFirstScan)"
       "[OTL(PQ_HW_xReadyToPack) ,OTU(Q_xCaseAborted) ,OTU(xCasePassedSeen) ,MOVE(0,Q_diLayerCount) "
       ",MOVE(0,Q_diRetryCount) ,MOVE(10,iStep) ];",
       "Passo 0: Ready to Pack prima di rilasciare il primo strato (par. 6.2.1.1)")
A.rung("EQ(iStep,10)[XIC(PI_HW_xPacking) MOVE(20,iStep) ,XIO(PI_HW_xPacking) TON(T4,?,?) ];",
       "Passo 10: attesa Packing dal SES")
A.rung("XIC(T4.DN)[OTE(Q_xALRM_StationNotReady) ,OTL(iq_xPhaseStopRequest) ];",
       "ALRM: Case Infeed Vision System Station Not Ready (par. 8.1.7)")
A.rung("EQ(iStep,20)XIC(I_xRqLayerTrigger)XIO(xTrigReqMem)MOVE(25,iStep);",
       "Passo 20: attesa strato inserito e spintore arretrato")
A.rung("XIO(I_xRqLayerTrigger)OTU(xTrigReqMem);")
A.rung("EQ(iStep,25)[OTL(xTrigReqMem) ,OTU(xLayerPassedSeen) ,TON(T1,?,?) ];", "Passo 25: ritardo trigger")
A.rung("EQ(iStep,25)XIC(T1.DN)[TOF(T2,?,?) ,MOVE(30,iStep) ];")
A.rung("XIC(T2.DN)OTE(PQ_HW_xCIVSTrigger);", "Physical Output - CASE INFEED VISION SYSTEM TRIGGER (par. 6.5.1)")
A.rung("EQ(iStep,30)XIC(PI_HW_xLayerPassed)OTL(xLayerPassedSeen);")
A.rung("EQ(iStep,30)XIO(T5.DN)XIC(xDVRise)[[XIC(xLayerPassedSeen) ,XIC(PI_HW_xLayerPassed) ] OTL(xLayerGood) "
       ",XIO(xLayerPassedSeen) XIO(PI_HW_xLayerPassed) OTU(xLayerGood) ,MOVE(35,iStep) ];",
       "Passo 30: Layer Passed letto sul fronte di salita di Layer Data Valid (par. 6.2.2.2)")
A.rung("EQ(iStep,30)TON(T5,?,?);")
A.rung("XIC(T5.DN)[OTE(Q_xALRM_TimingFault) ,OTL(iq_xPhaseStopRequest) ,ONS(Imp[2]) [OTL(Q_xLayerDVTimeout) "
       ",OTL(Q_xCaseAborted) ] ];",
       "ALRM: Case Infeed Vision System Timing Fault - l'operatore deve liberare la stazione (par. 8.1.5)")
A.rung("EQ(iStep,35)XIC(xLayerGood)[OTL(Q_xLayerGood) ,ADD(Q_diLayerCount,1,Q_diLayerCount) ,MOVE(0,Q_diRetryCount) "
       ",MOVE(40,iStep) ];", "Passo 35: strato buono")
A.rung("EQ(iStep,35)XIO(xLayerGood)GE(Q_diRetryCount,I_diMaxRetries)[OTL(Q_xLayerBad) ,OTL(Q_xCaseAborted) "
       ",MOVE(0,Q_diRetryCount) ,MOVE(40,iStep) ];", "Passo 35: strato KO, retry esauriti (par. 8.1.2, 8.1.4)")
A.rung("EQ(iStep,35)XIO(xLayerGood)LT(Q_diRetryCount,I_diMaxRetries)[ADD(Q_diRetryCount,1,Q_diRetryCount) "
       ",OTL(Q_xLayerRetry) ,MOVE(25,iStep) ];", "Passo 35: retry, nuovo trigger senza Layer Confirmed (par. 8.1.3)")
A.rung("[XIC(Q_xCaseAborted) ,GE(Q_diLayerCount,I_diLayersPerCase) ]OTE(xLastOrAborted);")
A.rung("EQ(iStep,40)ONS(Imp[3])TOF(T3,?,?);", "Passo 40: Layer Confirmed")
A.rung("XIC(T3.DN)OTE(PQ_HW_xLayerConfirmed);", "Physical Output - LAYER CONFIRMED (par. 6.2.1.2)")
A.rung("EQ(iStep,40)XIO(T3.DN)XIO(PI_HW_xLayerDataValid)[XIC(xLastOrAborted) MOVE(50,iStep) "
       ",XIO(xLastOrAborted) MOVE(20,iStep) ];")
A.rung("EQ(iStep,50)[TON(T6,?,?) ,XIC(PI_HW_xCasePassed) OTL(xCasePassedSeen) ,XIO(PI_HW_xPacking) MOVE(55,iStep) ];",
       "Passo 50: attesa caduta Packing")
A.rung("XIC(T6.DN)[OTE(Q_xALRM_CasePassedTimeout) ,OTL(iq_xPhaseStopRequest) ];")
A.rung("EQ(iStep,55)[TON(T7,?,?) ,XIC(PI_HW_xCasePassed) OTL(xCasePassedSeen) ];",
       "Passo 55: Case Passed letto sul fronte di discesa di Packing (par. 6.2.2.4)")
A.rung("EQ(iStep,55)XIC(T7.DN)[XIC(xCasePassedSeen) XIO(Q_xCaseAborted) OTL(Q_xCaseGood) "
       ",[XIO(xCasePassedSeen) ,XIC(Q_xCaseAborted) ] OTL(Q_xCaseBad) ,MOVE(60,iStep) ];")
A.rung("EQ(iStep,60)XIC(I_xCaseOutOfPackPosition)[OTU(PQ_HW_xReadyToPack) ,OTL(xCaseCompleted) "
       ",OTU(xCasePassedSeen) ,MOVE(0,iStep) ];", "Passo 60: Ready to Pack basso quando la cassa lascia la posizione")
A.rung("XIC(xCaseCompleted)TON(T9,?,?);",
       "Print Data Transfer Trigger ammesso almeno 1 s dopo la caduta di Ready to Pack (par. 6.2.1.3)")
A.rung("XIC(T9.DN)[OTL(iq_xPrintDataTransferEnable) ,OTU(xCaseCompleted) ];")
A.rung("XIC(I_xEnable)[GE(iStep,20) LE(iStep,35) ,EQ(iStep,40) XIO(xLastOrAborted) ]XIO(PI_HW_xPacking)"
       "[OTL(xAlmPackDrop) ,OTL(iq_xPhaseStopRequest) ,ONS(Imp[4]) OTL(iq_xRqClearCasepacker) ];",
       "Caduta inattesa di Packing a meta' cassa -> stop e Clear Casepacker (par. 8.3.1.1)")
A.rung("[XIC(PI_HW_xLayerPassed) TON(T10,?,?) ,XIC(PI_HW_xLayerDataValid) TON(T11,?,?) ,XIC(PI_HW_xCasePassed) "
       "TON(T12,?,?) ];", "Fail safe: segnali bloccati alti (par. 8.3.3)")
A.rung("[XIC(T10.DN) OTE(Q_xALRM_LayerPassedStuckHigh) ,XIC(T11.DN) OTE(Q_xALRM_LayerDataValidStuckHigh) "
       ",XIC(T12.DN) OTE(Q_xALRM_CasePassedStuckHigh) ];")
A.rung("[XIC(T10.DN) ,XIC(T11.DN) ,XIC(T12.DN) ,XIC(xAlmDVUnexp) ]OTL(iq_xPhaseStopRequest);")
A.rung("XIC(I_xAlarmReset)[OTU(xAlmDVUnexp) ,OTU(xAlmPackDrop) ];")
A.rung("[XIC(xAlmDVUnexp) OTE(Q_xALRM_DataValidUnexpected) ,XIC(xAlmPackDrop) OTE(Q_xALRM_PackingDropUnexpected) ];")
A.rung("[EQ(iStep,20) XIO(xTrigReqMem) OTE(Q_xReadyForLayerTrigger) ,NE(iStep,0) OTE(Q_xCaseInProgress) "
       ",GE(Q_diLayerCount,I_diLayersPerCase) OTE(Q_xLastLayerDone) ];", "Stati")

# =====================================================================================
# AOI 2 - SES_CaseLabel : stampante etichetta cassa + Case Label Vision System
# =====================================================================================
L = AOI("SES_CaseLabel",
        "Case Label Printer + Case Label Vision System (CLVS): Print Data Transfer Trigger, Case Print, trigger CLVS, "
        "Pass/Fail Result, Serialization Data Failure, Data Valid, Station Ready, Label on Tamp, CLM Ready. "
        + REF + " par. 6.2.1.3, 6.2.2.5-8, 6.4, 6.5.2, 8.2")
L.inp("PI_HW_xPassFail", "BOOL", "Physical Input - PASS/FAIL RESULT CLVS (SES)")
L.inp("PI_HW_xDataValid", "BOOL", "Physical Input - DATA VALID CLVS (SES)")
L.inp("PI_HW_xSerDataFailure", "BOOL", "Physical Input - SERIALIZATION DATA FAILURE CLVS (SES) - ALTO = dati OK, vedi tabella 6.2.2.8")
L.inp("PI_HW_xStationReady", "BOOL", "Physical Input - STATION READY CLVS (SES)")
L.inp("PI_HW_xLabelOnTamp", "BOOL", "Physical Input - LABEL ON TAMP (stampante)")
L.inp("PI_HW_xCLMReady", "BOOL", "Physical Input - CLM READY (stampante)")
L.inp("I_xCLVSEnable", "BOOL", "CLVS abilitata (Modo 1)")
L.inp("I_xPrinterEnable", "BOOL", "Stampante abilitata (Modo 1 / Modo 2)")
L.inp("I_xRqPrintDataTransfer", "BOOL", "Macchina: cassa prima della chiudicartoni -> richiesta dati etichetta")
L.inp("I_xRqCasePrint", "BOOL", "Macchina: cassa in stazione etichettatura -> applica etichetta")
L.inp("I_xRqCLVSTrigger", "BOOL", "Macchina: cassa davanti alla CLVS -> richiesta foto")
L.inp("I_xCaseAtLabelStation", "BOOL", "Macchina: cassa presente in stazione etichettatura")
L.inp("I_xCasesInMachine", "BOOL", "Macchina: casse in lavorazione tra riempimento e CLVS")
L.inp("I_xAlarmReset", "BOOL", "Reset allarmi")
L.inp("I_xFirstScan", "BOOL", "First scan")
L.inp("I_diDurationPrintTrigger", "DINT", "Durata impulso Print Data Transfer Trigger [ms] (100)")
L.inp("I_diDurationCasePrint", "DINT", "Durata impulso Case Print [ms]")
L.inp("I_diDelayCLVSTrigger", "DINT", "Ritardo trigger CLVS [ms] - Trigger Delay Preset")
L.inp("I_diDurationCLVSTrigger", "DINT", "Durata impulso trigger CLVS [ms] (20-100)")
L.inp("I_diTimeoutDataValid", "DINT", "Timeout Data Valid CLVS [ms] - Data Valid Timer Preset")
L.inp("I_diDelayLabelOnTamp", "DINT", "Filtro Label on Tamp senza cassa [ms]")
L.inp("I_diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]")
L.io("iq_xPrintDataTransferEnable", "BOOL", "Abilitazione Print Data Transfer (da SES_CaseInfeed_PBL)")
L.io("iq_xRqClearCasepacker", "BOOL", "Rq Clear Casepacker")
L.io("iq_xPhaseStopRequest", "BOOL", "Richiesta arresto macchina")
L.out("PQ_HW_xPrintDataTransferTrigger", "BOOL", "Physical Output - PRINT DATA TRANSFER TRIGGER (SES)")
L.out("PQ_HW_xCasePrint", "BOOL", "Physical Output - CASE PRINT (stampante)")
L.out("PQ_HW_xCLVSTrigger", "BOOL", "Physical Output - CASE LABEL VISION SYSTEM TRIGGER")
L.out("Q_xPrintDataPending", "BOOL", "Richiesta dati etichetta in attesa dell'abilitazione (non chiudere la cassa)")
L.out("Q_xInspectionInProgress", "BOOL", "Ispezione CLVS in corso")
L.out("Q_xStartInhibit", "BOOL", "Avvio macchina inibito (Station Ready basso, CLM non pronta, etichetta sul tampone)")
L.out("Q_xCLVSTriggered", "BOOL", "Impulso: trigger CLVS (contatore Total)")
L.out("Q_xLabelGood", "BOOL", "Impulso: etichetta buona (contatore Pass)")
L.out("Q_xLabelBad", "BOOL", "Impulso: ispezione KO (contatore Fail)")
L.out("Q_xSerDataFailure", "BOOL", "Impulso: Serialization Data Failure (contatore)")
L.out("Q_xDVTimeout", "BOOL", "Impulso: Data Valid non ricevuto (contatore)")
L.out("Q_xRqEject", "BOOL", "Impulso: cassa da scartare")
L.out("Q_xALRM_StationNotReady", "BOOL", "ALRM: Case Label Vision System Not Ready")
L.out("Q_xALRM_StationReadyDropped", "BOOL", "ALRM: caduta Station Ready a ciclo in corso -> Clear Casepacker")
L.out("Q_xALRM_SerDataFailure", "BOOL", "ALRM: Case Label Serialization Data Failure")
L.out("Q_xWRNG_TimingFault", "BOOL", "WRNG: Case Label Vision System Timing Fault")
L.out("Q_xALRM_PassFailStuckHigh", "BOOL", "ALRM: Case Label Vision System Pass/Fail Result Signal Error")
L.out("Q_xALRM_DataValidStuckHigh", "BOOL", "ALRM: Case Label Vision System Data Valid Signal Error")
L.out("Q_xALRM_SerDataFailStuckHigh", "BOOL", "ALRM: Case Label Vision System Serialization Data Failure Signal Error")
L.out("Q_xALRM_DataValidUnexpected", "BOOL", "ALRM: Data Valid CLVS inatteso")
L.out("Q_xALRM_RemoveLabelFromTamp", "BOOL", "ALRM: Remove Case Label From Tamp")
L.out("Q_xALRM_LabelerNotReady", "BOOL", "ALRM: Case Labeler not Ready")
L.loc("iStep", "DINT", "Passo ispezione CLVS: 0 riposo, 10 ritardo trigger, 20 attesa Data Valid, 30 attesa segnali bassi")
L.loc("Imp", "BOOL", "Memorie fronti", 32)
for i, d in enumerate(["Impulso Print Data Transfer Trigger", "Impulso Case Print", "Ritardo trigger CLVS",
                       "Impulso trigger CLVS", "Timeout Data Valid", "Stuck Pass/Fail", "Stuck Data Valid",
                       "Stuck Serialization Data Failure", "Filtro Label on Tamp"], 1):
    L.loc("T%d" % i, "TIMER", d)
L.loc("xDVRise", "BOOL", "Fronte salita Data Valid")
L.loc("xPrintPending", "BOOL", "Richiesta Print Data Transfer memorizzata")
L.loc("xCLVSReqPending", "BOOL", "Richiesta trigger CLVS memorizzata")
L.loc("xPFSeen", "BOOL", "Pass/Fail visto")
L.loc("xSDFSeen", "BOOL", "Serialization Data Failure visto")
L.loc("xAlmSDF", "BOOL", "Memoria allarme SDF")
L.loc("xWrngTO", "BOOL", "Memoria warning timing fault")
L.loc("xAlmDVUnexp", "BOOL", "Memoria allarme DV inatteso")
L.loc("xAlmSRDrop", "BOOL", "Memoria allarme caduta Station Ready")

L.rung("NOP();", "V01: 26-11-2026 - " + REF)
L.rung("[MOVE(I_diDurationPrintTrigger,T1.PRE) MOVE(I_diDurationCasePrint,T2.PRE) ,MOVE(I_diDelayCLVSTrigger,T3.PRE) "
       "MOVE(I_diDurationCLVSTrigger,T4.PRE) ,MOVE(I_diTimeoutDataValid,T5.PRE) MOVE(I_diTimeStuckHigh,T6.PRE) "
       ",MOVE(I_diTimeStuckHigh,T7.PRE) MOVE(I_diTimeStuckHigh,T8.PRE) ,MOVE(I_diDelayLabelOnTamp,T9.PRE) ];",
       "Preset timer")
L.rung("[OTU(Q_xCLVSTriggered) ,OTU(Q_xLabelGood) ,OTU(Q_xLabelBad) ,OTU(Q_xSerDataFailure) ,OTU(Q_xDVTimeout) "
       ",OTU(Q_xRqEject) ];", "Reset uscite impulsive")
L.rung("XIC(PI_HW_xDataValid)ONS(Imp[0])OTE(xDVRise);", "Fronte salita Data Valid")
L.rung("XIC(I_xCLVSEnable)XIC(xDVRise)NE(iStep,20)OTL(xAlmDVUnexp);", "Data Valid senza trigger in corso")
L.rung("[XIC(I_xFirstScan) ,XIO(I_xCLVSEnable) ][MOVE(0,iStep) ,OTU(xCLVSReqPending) ];")
L.rung("[XIC(I_xFirstScan) ,XIO(I_xPrinterEnable) ]OTU(xPrintPending);")
L.rung("XIC(I_xRqPrintDataTransfer)ONS(Imp[1])XIC(I_xPrinterEnable)OTL(xPrintPending);",
       "Print Data Transfer Trigger: prima che la cassa entri in chiudicartoni (par. 6.2.1.3)")
L.rung("XIC(xPrintPending)XIC(iq_xPrintDataTransferEnable)XIO(T1.DN)[TOF(T1,?,?) ,OTU(xPrintPending) "
       ",OTU(iq_xPrintDataTransferEnable) ];")
L.rung("XIC(T1.DN)OTE(PQ_HW_xPrintDataTransferTrigger);", "Physical Output - PRINT DATA TRANSFER TRIGGER (100 ms)")
L.rung("XIC(I_xRqCasePrint)ONS(Imp[2])XIC(I_xPrinterEnable)TOF(T2,?,?);", "Case Print alla stampante (par. 6.4.1.1)")
L.rung("XIC(T2.DN)OTE(PQ_HW_xCasePrint);")
L.rung("XIC(I_xRqCLVSTrigger)ONS(Imp[3])XIC(I_xCLVSEnable)OTL(xCLVSReqPending);", "Richiesta trigger CLVS")
L.rung("EQ(iStep,20)XIC(xCLVSReqPending)[OTL(xWrngTO) ,OTL(Q_xDVTimeout) ,OTL(Q_xRqEject) ,MOVE(0,iStep) ];",
       "Nuova cassa prima del Data Valid della precedente: precedente scartata (par. 6.2.2.6)")
L.rung("EQ(iStep,0)XIC(xCLVSReqPending)XIC(I_xCLVSEnable)[OTU(xCLVSReqPending) ,OTU(xPFSeen) ,OTU(xSDFSeen) "
       ",MOVE(10,iStep) ];")
L.rung("EQ(iStep,10)TON(T3,?,?);", "Passo 10: ritardo trigger")
L.rung("EQ(iStep,10)XIC(T3.DN)[TOF(T4,?,?) ,OTL(Q_xCLVSTriggered) ,MOVE(20,iStep) ];")
L.rung("XIC(T4.DN)OTE(PQ_HW_xCLVSTrigger);", "Physical Output - CASE LABEL VISION SYSTEM TRIGGER (par. 6.5.2)")
L.rung("EQ(iStep,20)[XIC(PI_HW_xPassFail) OTL(xPFSeen) ,XIC(PI_HW_xSerDataFailure) OTL(xSDFSeen) ];")
L.rung("EQ(iStep,20)XIC(xDVRise)[XIC(xPFSeen) XIC(xSDFSeen) OTL(Q_xLabelGood) ,XIC(xPFSeen) XIO(xSDFSeen) "
       "[OTL(Q_xSerDataFailure) ,OTL(Q_xRqEject) ,OTL(xAlmSDF) ,OTL(iq_xPhaseStopRequest) ] ,XIO(xPFSeen) "
       "[OTL(Q_xLabelBad) ,OTL(Q_xRqEject) ] ,MOVE(30,iStep) ];",
       "Passo 20: tabella 6.2.2.8 - PF alto + SDF alto = buona; PF alto + SDF basso = stop + allarme + scarto; "
       "PF basso = scarto")
L.rung("EQ(iStep,20)TON(T5,?,?);")
L.rung("EQ(iStep,20)XIC(T5.DN)[OTL(xWrngTO) ,OTL(Q_xDVTimeout) ,OTL(Q_xRqEject) ,MOVE(0,iStep) ];",
       "Data Valid non ricevuto: warning e scarto (par. 8.2.4)")
L.rung("EQ(iStep,30)XIO(PI_HW_xDataValid)XIO(T4.DN)MOVE(0,iStep);")
L.rung("XIC(I_xCLVSEnable)XIO(PI_HW_xStationReady)OTE(Q_xALRM_StationNotReady);",
       "Station Ready basso: la macchina non parte (par. 6.2.2.7)")
L.rung("XIC(I_xCLVSEnable)XIC(I_xCasesInMachine)XIO(PI_HW_xStationReady)ONS(Imp[4])XIO(I_xFirstScan)"
       "[OTL(xAlmSRDrop) ,OTL(iq_xRqClearCasepacker) ,OTL(iq_xPhaseStopRequest) ];",
       "Caduta Station Ready a ciclo in corso -> Clear Casepacker (par. 8.3.1.1, 8.3.3)")
L.rung("XIC(I_xPrinterEnable)XIC(PI_HW_xLabelOnTamp)XIO(I_xCaseAtLabelStation)TON(T9,?,?);",
       "Etichetta sul tampone senza cassa (par. 6.4.2.1)")
L.rung("XIC(I_xPrinterEnable)XIO(PI_HW_xCLMReady)[OTE(Q_xALRM_LabelerNotReady) ,OTL(iq_xPhaseStopRequest) ];",
       "CLM Ready basso (par. 6.4.2.2)")
L.rung("[XIC(PI_HW_xPassFail) TON(T6,?,?) ,XIC(PI_HW_xDataValid) TON(T7,?,?) ,XIC(PI_HW_xSerDataFailure) TON(T8,?,?) ];",
       "Fail safe: segnali bloccati alti (par. 8.3.3)")
L.rung("[XIC(T6.DN) OTE(Q_xALRM_PassFailStuckHigh) ,XIC(T7.DN) OTE(Q_xALRM_DataValidStuckHigh) "
       ",XIC(T8.DN) OTE(Q_xALRM_SerDataFailStuckHigh) ];")
L.rung("[XIC(T6.DN) ,XIC(T7.DN) ,XIC(T8.DN) ,XIC(xAlmDVUnexp) ]OTL(iq_xPhaseStopRequest);")
L.rung("XIC(I_xAlarmReset)[OTU(xAlmSDF) ,OTU(xWrngTO) ,OTU(xAlmDVUnexp) ,OTU(xAlmSRDrop) ];")
L.rung("[XIC(xAlmSDF) OTE(Q_xALRM_SerDataFailure) ,XIC(xWrngTO) OTE(Q_xWRNG_TimingFault) ,XIC(xAlmDVUnexp) "
       "OTE(Q_xALRM_DataValidUnexpected) ,XIC(xAlmSRDrop) OTE(Q_xALRM_StationReadyDropped) ,XIC(T9.DN) "
       "OTE(Q_xALRM_RemoveLabelFromTamp) ];")
L.rung("[NE(iStep,0) OTE(Q_xInspectionInProgress) ,XIC(xPrintPending) OTE(Q_xPrintDataPending) ,[XIC(T9.DN) "
       ",XIC(I_xCLVSEnable) XIO(PI_HW_xStationReady) ,XIC(I_xPrinterEnable) XIO(PI_HW_xCLMReady) ] "
       "OTE(Q_xStartInhibit) ];", "Stati")

# =====================================================================================
# AOI 3 - SES_CaseClear : Clear Formed Case / Clear Casepacker
# =====================================================================================
C = AOI("SES_CaseClear", "Segnali Clear Formed Case e Clear Casepacker verso il SES. " + REF + " par. 6.2.1.5-6, 8.3.1")
C.inp("I_xEnable", "BOOL", "SES abilitato (Modo 1 / Modo 2)")
C.inp("I_xClearPermission", "BOOL", "Macchina: prodotto rimosso e allarme resettato -> si puo' inviare il clear")
C.inp("I_xEStopActive", "BOOL", "Emergenza attiva")
C.inp("I_xFirstScan", "BOOL", "First scan (power strike / reboot)")
C.inp("I_diDurationClearFormed", "DINT", "Durata impulso Clear Formed Case [ms] (100)")
C.inp("I_diDurationClearCasepacker", "DINT", "Durata impulso Clear Casepacker [ms] (100-200)")
C.io("iq_xRqClearFormedCase", "BOOL", "Rq Clear Formed Case")
C.io("iq_xRqClearCasepacker", "BOOL", "Rq Clear Casepacker")
C.out("PQ_HW_xClearFormedCase", "BOOL", "Physical Output - CLEAR FORMED CASE")
C.out("PQ_HW_xClearCasepacker", "BOOL", "Physical Output - CLEAR CASEPACKER")
C.out("Q_xClearFormedSent", "BOOL", "Impulso: Clear Formed Case inviato")
C.out("Q_xClearCasepackerSent", "BOOL", "Impulso: Clear Casepacker inviato")
C.out("Q_xClearRequestActive", "BOOL", "Clear richiesto in attesa di svuotamento")
C.loc("Imp", "BOOL", "Memorie fronti", 32)
C.loc("T1", "TIMER", "Impulso Clear Formed Case")
C.loc("T2", "TIMER", "Impulso Clear Casepacker")
C.rung("NOP();", "V01: 26-11-2026 - " + REF)
C.rung("[MOVE(I_diDurationClearFormed,T1.PRE) ,MOVE(I_diDurationClearCasepacker,T2.PRE) ,OTU(Q_xClearFormedSent) "
       ",OTU(Q_xClearCasepackerSent) ];")
C.rung("XIC(I_xEnable)[XIC(I_xFirstScan) ,XIC(I_xEStopActive) ONS(Imp[0]) ]OTL(iq_xRqClearCasepacker);",
       "Clear Casepacker dopo E-stop, mancanza rete, reboot (par. 8.3.1)")
C.rung("XIO(I_xEnable)[OTU(iq_xRqClearFormedCase) ,OTU(iq_xRqClearCasepacker) ];")
C.rung("XIC(iq_xRqClearCasepacker)XIC(I_xClearPermission)XIO(T2.DN)ONS(Imp[1])TOF(T2,?,?);")
C.rung("XIC(T2.DN)[OTE(PQ_HW_xClearCasepacker) ,OSF(Imp[2],Imp[3]) ];", "Physical Output - CLEAR CASEPACKER")
C.rung("XIC(Imp[3])[OTU(iq_xRqClearCasepacker) ,OTU(iq_xRqClearFormedCase) ,OTL(Q_xClearCasepackerSent) ];")
C.rung("XIC(iq_xRqClearFormedCase)XIO(iq_xRqClearCasepacker)XIC(I_xClearPermission)XIO(T1.DN)ONS(Imp[4])TOF(T1,?,?);")
C.rung("XIC(T1.DN)[OTE(PQ_HW_xClearFormedCase) ,OSF(Imp[5],Imp[6]) ];", "Physical Output - CLEAR FORMED CASE")
C.rung("XIC(Imp[6])[OTU(iq_xRqClearFormedCase) ,OTL(Q_xClearFormedSent) ];")
C.rung("[XIC(iq_xRqClearFormedCase) ,XIC(iq_xRqClearCasepacker) ]OTE(Q_xClearRequestActive);")

AOIS = [A, L, C]

# =====================================================================================
# UDT
# =====================================================================================
U_IN = UDT("UDT_SES_Case_PhysIN", "Ingressi fisici dal SES Sentri 2 e dalla stampante (da mappare sugli ingressi di campo)", [
    ("xPacking", "BOOL", "SES -> PAC: Packing (CIVS)"),
    ("xLayerPassed", "BOOL", "SES -> PAC: Layer Passed (CIVS)"),
    ("xLayerDataValid", "BOOL", "SES -> PAC: Layer Data Valid (CIVS)"),
    ("xCasePassed", "BOOL", "SES -> PAC: Case Passed (CIVS)"),
    ("xCLVS_PassFail", "BOOL", "SES -> PAC: Pass/Fail Result (CLVS)"),
    ("xCLVS_DataValid", "BOOL", "SES -> PAC: Data Valid (CLVS)"),
    ("xCLVS_SerDataFailure", "BOOL", "SES -> PAC: Serialization Data Failure (CLVS)"),
    ("xCLVS_StationReady", "BOOL", "SES -> PAC: Station Ready (CLVS)"),
    ("xPrinter_LabelOnTamp", "BOOL", "Stampante -> PAC: Label on Tamp"),
    ("xPrinter_CLMReady", "BOOL", "Stampante -> PAC: CLM Ready"),
])
U_OUT = UDT("UDT_SES_Case_PhysOUT", "Uscite fisiche verso SES Sentri 2, telecamere e stampante (da mappare sulle uscite di campo)", [
    ("xReadyToPack", "BOOL", "PAC -> SES: Ready to Pack"),
    ("xLayerConfirmed", "BOOL", "PAC -> SES: Layer Confirmed"),
    ("xPrintDataTransferTrigger", "BOOL", "PAC -> SES: Print Data Transfer Trigger"),
    ("xClearPendingCase", "BOOL", "PAC -> SES: Clear Pending Case"),
    ("xClearFormedCase", "BOOL", "PAC -> SES: Clear Formed Case"),
    ("xClearCasepacker", "BOOL", "PAC -> SES: Clear Casepacker"),
    ("xCIVS_Trigger", "BOOL", "PAC -> CIVS: Case Infeed Vision System Trigger"),
    ("xCLVS_Trigger", "BOOL", "PAC -> CLVS: Case Label Vision System Trigger"),
    ("xPrinter_CasePrint", "BOOL", "PAC -> stampante: Case Print"),
])
U_PAR = UDT("UDT_SES_Case_Par", "Parametri interfaccia SES (HMI, protetti da password)", [
    ("diWorkingMode", "DINT", "Modo: 1 = CIVS+stampa+CLVS (serializzato), 2 = CIVS+stampa (non serializzato), 3 = SES disabilitato"),
    ("diLayersPerCase", "DINT", "Strati per cassa"),
    ("diMaxRetries", "DINT", "Case Infeed Retry Input"),
    ("diDelayTriggerCIVS", "DINT", "Trigger Delay Preset CIVS [ms]"),
    ("diDelayTriggerCLVS", "DINT", "Trigger Delay Preset CLVS [ms]"),
    ("diTimeoutPacking", "DINT", "Timeout Packing [ms]"),
    ("diTimeoutLayerDataValid", "DINT", "Data Valid Timer Preset CIVS [ms]"),
    ("diTimeoutCasePassed", "DINT", "Timeout caduta Packing [ms]"),
    ("diTimeoutDataValidCLVS", "DINT", "Data Valid Timer Preset CLVS [ms]"),
    ("diTimeStuckHigh", "DINT", "Tempo segnale bloccato alto [ms]"),
])
U_MACH = UDT("UDT_SES_Case_Machine", "Interfaccia tra la logica macchina e i blocchi SES", [
    ("xRqReadyToPack", "BOOL", "IN: cassa in posizione e cartoni davanti allo spintore"),
    ("xRqLayerTrigger", "BOOL", "IN: strato inserito, spintore arretrato"),
    ("xCaseOutOfPackPosition", "BOOL", "IN: cassa uscita dalla posizione di riempimento"),
    ("xRqPrintDataTransfer", "BOOL", "IN: cassa prima della chiudicartoni"),
    ("xRqCasePrint", "BOOL", "IN: cassa in stazione etichettatura"),
    ("xRqCLVSTrigger", "BOOL", "IN: cassa davanti alla CLVS"),
    ("xCaseAtLabelStation", "BOOL", "IN: cassa presente in stazione etichettatura"),
    ("xCasesInMachine", "BOOL", "IN: casse in lavorazione tra riempimento e CLVS"),
    ("xClearPermission", "BOOL", "IN: prodotto rimosso e allarme resettato"),
    ("xEStopActive", "BOOL", "IN: emergenza attiva"),
    ("xAlarmReset", "BOOL", "IN: reset allarmi"),
    ("xRqClearPendingCase", "BOOL", "IN/OUT: richiesta Clear Pending Case"),
    ("xRqClearFormedCase", "BOOL", "IN/OUT: richiesta Clear Formed Case"),
    ("xRqClearCasepacker", "BOOL", "IN/OUT: richiesta Clear Casepacker"),
    ("xPrintDataTransferEnable", "BOOL", "Interno: abilitazione Print Data Transfer"),
    ("xRqPhaseStop", "BOOL", "OUT: richiesta arresto (latch, da resettare in macchina)"),
    ("xMode1Active", "BOOL", "OUT: Modo 1"),
    ("xMode2Active", "BOOL", "OUT: Modo 2"),
    ("xMode3Active", "BOOL", "OUT: Modo 3 (SES disabilitato)"),
    ("xSESEnabled", "BOOL", "OUT: SES abilitato (Modo 1 o 2)"),
    ("xCIVSEnabled", "BOOL", "OUT: CIVS abilitata"),
    ("xPrinterEnabled", "BOOL", "OUT: stampante abilitata"),
    ("xCLVSEnabled", "BOOL", "OUT: CLVS abilitata"),
    ("xReadyForLayerTrigger", "BOOL", "OUT: si puo' spingere lo strato successivo"),
    ("xCaseInProgress", "BOOL", "OUT: cassa in riempimento"),
    ("xCaseAborted", "BOOL", "OUT: strato KO, chiudere la cassa senza altri strati"),
    ("xLastLayerDone", "BOOL", "OUT: tutti gli strati confermati"),
    ("xCaseGood", "BOOL", "OUT impulso: Case Passed"),
    ("xCaseBad", "BOOL", "OUT impulso: cassa KO (proseguira' con etichetta VOID)"),
    ("xLabelGood", "BOOL", "OUT impulso: etichetta cassa buona"),
    ("xRqEject", "BOOL", "OUT impulso: scartare la cassa alla CLVS"),
    ("xStartInhibit", "BOOL", "OUT: avvio inibito"),
    ("xPrintDataPending", "BOOL", "OUT: dati etichetta non ancora richiesti"),
    ("xInspectionInProgress", "BOOL", "OUT: ispezione CLVS in corso"),
    ("xClearRequestActive", "BOOL", "OUT: clear in attesa di svuotamento"),
    ("diLayerCount", "DINT", "OUT: strati confermati"),
    ("diRetryCount", "DINT", "OUT: retry sullo strato corrente"),
])
U_ALM = UDT("UDT_SES_Case_Alarms", "Allarmi/warning interfaccia SES (par. 9.1.1) - da collegare all'array allarmi macchina", [
    ("xCIVS_StationNotReady", "BOOL", "Case Infeed Vision System Station Not Ready"),
    ("xCIVS_TimingFault", "BOOL", "Case Infeed Vision System Timing Fault"),
    ("xCIVS_PackingDropUnexpected", "BOOL", "Clear Casepacker - caduta Packing inattesa"),
    ("xCIVS_CasePassedTimeout", "BOOL", "Packing non ricaduto dopo l'ultimo strato"),
    ("xCIVS_LayerPassedStuckHigh", "BOOL", "Case Infeed Vision System Layer Passed Result Signal Error"),
    ("xCIVS_LayerDataValidStuckHigh", "BOOL", "Case Infeed Vision System Layer Data Valid Signal Error"),
    ("xCIVS_CasePassedStuckHigh", "BOOL", "Case Infeed Vision System Case Passed Signal Error"),
    ("xCIVS_DataValidUnexpected", "BOOL", "Layer Data Valid inatteso"),
    ("xCLVS_StationNotReady", "BOOL", "Case Label Vision System Not Ready"),
    ("xCLVS_StationReadyDropped", "BOOL", "Clear Casepacker - caduta Station Ready"),
    ("xCLVS_SerDataFailure", "BOOL", "Case Label Serialization Data Failure"),
    ("xCLVS_TimingFault", "BOOL", "WRNG Case Label Vision System Timing Fault"),
    ("xCLVS_PassFailStuckHigh", "BOOL", "Case Label Vision System Pass/Fail Result Signal Error"),
    ("xCLVS_DataValidStuckHigh", "BOOL", "Case Label Vision System Data Valid Signal Error"),
    ("xCLVS_SerDataFailStuckHigh", "BOOL", "Case Label Vision System Serialization Data Failure Signal Error"),
    ("xCLVS_DataValidUnexpected", "BOOL", "Data Valid CLVS inatteso"),
    ("xRemoveLabelFromTamp", "BOOL", "Remove Case Label From Tamp"),
    ("xLabelerNotReady", "BOOL", "Case Labeler not Ready"),
])
U_CNT = UDT("UDT_SES_Case_Counters", "Contatori prestazioni (par. 9.1.3) - lettura OPC UA", [
    ("diCIVS_Total", "DINT", "CIVS Total = Pass + Fail"),
    ("diCIVS_Pass", "DINT", "CIVS strati buoni"),
    ("diCIVS_Fail", "DINT", "CIVS strati KO (dopo i retry)"),
    ("diCIVS_Retry", "DINT", "CIVS retry (escluso il primo trigger)"),
    ("diCIVS_DVTimeout", "DINT", "CIVS Layer Data Valid timeout"),
    ("diCLVS_Total", "DINT", "CLVS ispezioni triggerate"),
    ("diCLVS_Pass", "DINT", "CLVS buone"),
    ("diCLVS_Fail", "DINT", "CLVS KO"),
    ("diCLVS_SerDataFailure", "DINT", "CLVS Serialization Data Failure"),
    ("diCLVS_DVTimeout", "DINT", "CLVS Data Valid timeout"),
    ("xReset", "BOOL", "Reset contatori (password)"),
])
U_EVT = UDT("UDT_SES_Case_Events", "Impulsi di un ciclo generati dai blocchi SES (contatori, tracciabilita')", [
    ("xCIVS_LayerGood", "BOOL", "Strato buono"),
    ("xCIVS_LayerBad", "BOOL", "Strato KO dopo i retry"),
    ("xCIVS_LayerRetry", "BOOL", "Retry trigger"),
    ("xCIVS_LayerDVTimeout", "BOOL", "Layer Data Valid timeout"),
    ("xCLVS_Triggered", "BOOL", "Trigger CLVS"),
    ("xCLVS_LabelBad", "BOOL", "Etichetta KO"),
    ("xCLVS_SerDataFailure", "BOOL", "Serialization Data Failure"),
    ("xCLVS_DVTimeout", "BOOL", "Data Valid CLVS timeout"),
    ("xClearFormedSent", "BOOL", "Clear Formed Case inviato"),
    ("xClearCasepackerSent", "BOOL", "Clear Casepacker inviato"),
])
UDTS = [U_IN, U_OUT, U_PAR, U_MACH, U_ALM, U_CNT, U_EVT]

PROG_TAGS = [
    ("SES_IN", "UDT_SES_Case_PhysIN", "Ingressi fisici SES/stampante - mappare sugli ingressi di campo"),
    ("SES_OUT", "UDT_SES_Case_PhysOUT", "Uscite fisiche SES/telecamere/stampante - mappare sulle uscite di campo"),
    ("SES_Par", "UDT_SES_Case_Par", "Parametri"),
    ("SES_Mach", "UDT_SES_Case_Machine", "Interfaccia con la logica macchina"),
    ("SES_Alm", "UDT_SES_Case_Alarms", "Allarmi"),
    ("SES_Cnt", "UDT_SES_Case_Counters", "Contatori"),
    ("SES_Evt", "UDT_SES_Case_Events", "Impulsi eventi"),
    ("xFirstScan", "BOOL", "Primo ciclo (da S:FS)"),
    ("CaseInfeed", "SES_CaseInfeed_PBL", "Istanza CIVS"),
    ("CaseLabel", "SES_CaseLabel", "Istanza stampante + CLVS"),
    ("CaseClear", "SES_CaseClear", "Istanza segnali di clear"),
]

M, P, IN, OUT, AL = "SES_Mach.", "SES_Par.", "SES_IN.", "SES_OUT.", "SES_Alm."
main = [("", "NOP();"), ("Primo ciclo", "XIC(S:FS)OTE(xFirstScan);"), ("", "JSR(R01_Modes,0);"), ("", "JSR(R02_SES_Interface,0);"), ("", "JSR(R03_Counters,0);")]
modes = [
    ("Selezione modo (par. 4): 1 = CIVS+stampa+CLVS, 2 = CIVS+stampa, 3 = SES disabilitato",
     "[EQ(SES_Par.diWorkingMode,1) OTE(SES_Mach.xMode1Active) ,EQ(SES_Par.diWorkingMode,2) OTE(SES_Mach.xMode2Active) "
     ",[EQ(SES_Par.diWorkingMode,3) ,LT(SES_Par.diWorkingMode,1) ,GT(SES_Par.diWorkingMode,3) ] OTE(SES_Mach.xMode3Active) ];"),
    ("", "[XIC(SES_Mach.xMode1Active) ,XIC(SES_Mach.xMode2Active) ][OTE(SES_Mach.xSESEnabled) ,OTE(SES_Mach.xCIVSEnabled) "
         ",OTE(SES_Mach.xPrinterEnabled) ];"),
    ("", "XIC(SES_Mach.xMode1Active)OTE(SES_Mach.xCLVSEnabled);"),
    ("Valori di default se il parametro vale 0 (da concordare con Systech in FAT)",
     "[EQ(SES_Par.diLayersPerCase,0) MOVE(1,SES_Par.diLayersPerCase) ,EQ(SES_Par.diTimeoutPacking,0) "
     "MOVE(2000,SES_Par.diTimeoutPacking) ,EQ(SES_Par.diTimeoutLayerDataValid,0) MOVE(1000,SES_Par.diTimeoutLayerDataValid) "
     ",EQ(SES_Par.diTimeoutCasePassed,0) MOVE(3000,SES_Par.diTimeoutCasePassed) ,EQ(SES_Par.diTimeoutDataValidCLVS,0) "
     "MOVE(1000,SES_Par.diTimeoutDataValidCLVS) ,EQ(SES_Par.diTimeStuckHigh,0) MOVE(3000,SES_Par.diTimeStuckHigh) ];"),
]
iface = [
    ("CIVS - Pack By Layer", A.call("CaseInfeed", {
        "PI_HW_xPacking": IN + "xPacking", "PI_HW_xLayerPassed": IN + "xLayerPassed",
        "PI_HW_xLayerDataValid": IN + "xLayerDataValid", "PI_HW_xCasePassed": IN + "xCasePassed",
        "I_xEnable": M + "xCIVSEnabled", "I_xRqReadyToPack": M + "xRqReadyToPack",
        "I_xRqLayerTrigger": M + "xRqLayerTrigger", "I_xCaseOutOfPackPosition": M + "xCaseOutOfPackPosition",
        "I_xClearCasepackerIssued": OUT + "xClearCasepacker", "I_xAlarmReset": M + "xAlarmReset",
        "I_xFirstScan": "xFirstScan", "I_diLayersPerCase": P + "diLayersPerCase", "I_diMaxRetries": P + "diMaxRetries",
        "I_diDelayTrigger": P + "diDelayTriggerCIVS", "I_diDurationTrigger": 50, "I_diDurationLayerConfirmed": 150,
        "I_diDurationClearPendingCase": 100, "I_diTimeoutPacking": P + "diTimeoutPacking",
        "I_diTimeoutLayerDataValid": P + "diTimeoutLayerDataValid", "I_diTimeoutCasePassed": P + "diTimeoutCasePassed",
        "I_diWindowCasePassed": 100, "I_diDelayPrintEnable": 1000, "I_diTimeStuckHigh": P + "diTimeStuckHigh",
        "iq_xRqClearPendingCase": M + "xRqClearPendingCase", "iq_xPrintDataTransferEnable": M + "xPrintDataTransferEnable",
        "iq_xRqClearCasepacker": M + "xRqClearCasepacker", "iq_xPhaseStopRequest": M + "xRqPhaseStop",
        "PQ_HW_xReadyToPack": OUT + "xReadyToPack", "PQ_HW_xCIVSTrigger": OUT + "xCIVS_Trigger",
        "PQ_HW_xLayerConfirmed": OUT + "xLayerConfirmed", "PQ_HW_xClearPendingCase": OUT + "xClearPendingCase",
        "Q_xReadyForLayerTrigger": M + "xReadyForLayerTrigger", "Q_xCaseInProgress": M + "xCaseInProgress",
        "Q_xCaseAborted": M + "xCaseAborted", "Q_xLastLayerDone": M + "xLastLayerDone",
        "Q_diLayerCount": M + "diLayerCount", "Q_diRetryCount": M + "diRetryCount",
        "Q_xLayerGood": "SES_Evt.xCIVS_LayerGood", "Q_xLayerBad": "SES_Evt.xCIVS_LayerBad",
        "Q_xLayerRetry": "SES_Evt.xCIVS_LayerRetry", "Q_xLayerDVTimeout": "SES_Evt.xCIVS_LayerDVTimeout",
        "Q_xCaseGood": M + "xCaseGood", "Q_xCaseBad": M + "xCaseBad",
        "Q_xALRM_StationNotReady": AL + "xCIVS_StationNotReady", "Q_xALRM_TimingFault": AL + "xCIVS_TimingFault",
        "Q_xALRM_PackingDropUnexpected": AL + "xCIVS_PackingDropUnexpected",
        "Q_xALRM_CasePassedTimeout": AL + "xCIVS_CasePassedTimeout",
        "Q_xALRM_LayerPassedStuckHigh": AL + "xCIVS_LayerPassedStuckHigh",
        "Q_xALRM_LayerDataValidStuckHigh": AL + "xCIVS_LayerDataValidStuckHigh",
        "Q_xALRM_CasePassedStuckHigh": AL + "xCIVS_CasePassedStuckHigh",
        "Q_xALRM_DataValidUnexpected": AL + "xCIVS_DataValidUnexpected"})),
    ("Stampante etichetta cassa + CLVS", L.call("CaseLabel", {
        "PI_HW_xPassFail": IN + "xCLVS_PassFail", "PI_HW_xDataValid": IN + "xCLVS_DataValid",
        "PI_HW_xSerDataFailure": IN + "xCLVS_SerDataFailure", "PI_HW_xStationReady": IN + "xCLVS_StationReady",
        "PI_HW_xLabelOnTamp": IN + "xPrinter_LabelOnTamp", "PI_HW_xCLMReady": IN + "xPrinter_CLMReady",
        "I_xCLVSEnable": M + "xCLVSEnabled", "I_xPrinterEnable": M + "xPrinterEnabled",
        "I_xRqPrintDataTransfer": M + "xRqPrintDataTransfer", "I_xRqCasePrint": M + "xRqCasePrint",
        "I_xRqCLVSTrigger": M + "xRqCLVSTrigger", "I_xCaseAtLabelStation": M + "xCaseAtLabelStation",
        "I_xCasesInMachine": M + "xCasesInMachine", "I_xAlarmReset": M + "xAlarmReset", "I_xFirstScan": "xFirstScan",
        "I_diDurationPrintTrigger": 100, "I_diDurationCasePrint": 100, "I_diDelayCLVSTrigger": P + "diDelayTriggerCLVS",
        "I_diDurationCLVSTrigger": 50, "I_diTimeoutDataValid": P + "diTimeoutDataValidCLVS",
        "I_diDelayLabelOnTamp": 500, "I_diTimeStuckHigh": P + "diTimeStuckHigh",
        "iq_xPrintDataTransferEnable": M + "xPrintDataTransferEnable", "iq_xRqClearCasepacker": M + "xRqClearCasepacker",
        "iq_xPhaseStopRequest": M + "xRqPhaseStop",
        "PQ_HW_xPrintDataTransferTrigger": OUT + "xPrintDataTransferTrigger", "PQ_HW_xCasePrint": OUT + "xPrinter_CasePrint",
        "PQ_HW_xCLVSTrigger": OUT + "xCLVS_Trigger", "Q_xPrintDataPending": M + "xPrintDataPending",
        "Q_xInspectionInProgress": M + "xInspectionInProgress", "Q_xStartInhibit": M + "xStartInhibit",
        "Q_xCLVSTriggered": "SES_Evt.xCLVS_Triggered", "Q_xLabelGood": M + "xLabelGood",
        "Q_xLabelBad": "SES_Evt.xCLVS_LabelBad", "Q_xSerDataFailure": "SES_Evt.xCLVS_SerDataFailure",
        "Q_xDVTimeout": "SES_Evt.xCLVS_DVTimeout", "Q_xRqEject": M + "xRqEject",
        "Q_xALRM_StationNotReady": AL + "xCLVS_StationNotReady", "Q_xALRM_StationReadyDropped": AL + "xCLVS_StationReadyDropped",
        "Q_xALRM_SerDataFailure": AL + "xCLVS_SerDataFailure", "Q_xWRNG_TimingFault": AL + "xCLVS_TimingFault",
        "Q_xALRM_PassFailStuckHigh": AL + "xCLVS_PassFailStuckHigh", "Q_xALRM_DataValidStuckHigh": AL + "xCLVS_DataValidStuckHigh",
        "Q_xALRM_SerDataFailStuckHigh": AL + "xCLVS_SerDataFailStuckHigh",
        "Q_xALRM_DataValidUnexpected": AL + "xCLVS_DataValidUnexpected",
        "Q_xALRM_RemoveLabelFromTamp": AL + "xRemoveLabelFromTamp", "Q_xALRM_LabelerNotReady": AL + "xLabelerNotReady"})),
    ("Clear Formed Case / Clear Casepacker", C.call("CaseClear", {
        "I_xEnable": M + "xSESEnabled", "I_xClearPermission": M + "xClearPermission", "I_xEStopActive": M + "xEStopActive",
        "I_xFirstScan": "xFirstScan", "I_diDurationClearFormed": 100, "I_diDurationClearCasepacker": 150,
        "iq_xRqClearFormedCase": M + "xRqClearFormedCase", "iq_xRqClearCasepacker": M + "xRqClearCasepacker",
        "PQ_HW_xClearFormedCase": OUT + "xClearFormedCase", "PQ_HW_xClearCasepacker": OUT + "xClearCasepacker",
        "Q_xClearFormedSent": "SES_Evt.xClearFormedSent", "Q_xClearCasepackerSent": "SES_Evt.xClearCasepackerSent",
        "Q_xClearRequestActive": M + "xClearRequestActive"})),
]
cnt = "SES_Cnt."
counters = [
    ("Contatori CIVS (par. 9.1.3.1): un incremento per strato, sull'esito finale dopo i retry",
     "[XIC(SES_Evt.xCIVS_LayerGood) ADD(SES_Cnt.diCIVS_Pass,1,SES_Cnt.diCIVS_Pass) ,XIC(SES_Evt.xCIVS_LayerBad) "
     "ADD(SES_Cnt.diCIVS_Fail,1,SES_Cnt.diCIVS_Fail) ,XIC(SES_Evt.xCIVS_LayerRetry) ADD(SES_Cnt.diCIVS_Retry,1,SES_Cnt.diCIVS_Retry) "
     ",XIC(SES_Evt.xCIVS_LayerDVTimeout) ADD(SES_Cnt.diCIVS_DVTimeout,1,SES_Cnt.diCIVS_DVTimeout) "
     ",ADD(SES_Cnt.diCIVS_Pass,SES_Cnt.diCIVS_Fail,SES_Cnt.diCIVS_Total) ];"),
    ("Contatori CLVS (par. 9.1.3.2)",
     "[XIC(SES_Evt.xCLVS_Triggered) ADD(SES_Cnt.diCLVS_Total,1,SES_Cnt.diCLVS_Total) ,XIC(SES_Mach.xLabelGood) "
     "ADD(SES_Cnt.diCLVS_Pass,1,SES_Cnt.diCLVS_Pass) ,XIC(SES_Evt.xCLVS_LabelBad) ADD(SES_Cnt.diCLVS_Fail,1,SES_Cnt.diCLVS_Fail) "
     ",XIC(SES_Evt.xCLVS_SerDataFailure) ADD(SES_Cnt.diCLVS_SerDataFailure,1,SES_Cnt.diCLVS_SerDataFailure) "
     ",XIC(SES_Evt.xCLVS_DVTimeout) ADD(SES_Cnt.diCLVS_DVTimeout,1,SES_Cnt.diCLVS_DVTimeout) ];"),
    ("Reset contatori",
     "XIC(SES_Cnt.xReset)[MOVE(0,SES_Cnt.diCIVS_Total) MOVE(0,SES_Cnt.diCIVS_Pass) ,MOVE(0,SES_Cnt.diCIVS_Fail) "
     "MOVE(0,SES_Cnt.diCIVS_Retry) ,MOVE(0,SES_Cnt.diCIVS_DVTimeout) MOVE(0,SES_Cnt.diCLVS_Total) ,MOVE(0,SES_Cnt.diCLVS_Pass) "
     "MOVE(0,SES_Cnt.diCLVS_Fail) ,MOVE(0,SES_Cnt.diCLVS_SerDataFailure) MOVE(0,SES_Cnt.diCLVS_DVTimeout) ,OTU(SES_Cnt.xReset) ];"),
]
ROUTINES = [("Main", main), ("R01_Modes", modes), ("R02_SES_Interface", iface), ("R03_Counters", counters)]
ROUTINES = [(n, [(c, t) for (c, t) in r]) for (n, r) in ROUTINES]

if __name__ == "__main__":
    errs = []
    for a in AOIS:
        errs += check_aoi(a, {x.name: x for x in AOIS})
    errs += check_program("SES_Case_M1P", UDTS, AOIS, [], PROG_TAGS, ROUTINES)
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    x = program_l5x("SES_Case_M1P", "M1P_CASE", UDTS, AOIS, [], PROG_TAGS, ROUTINES,
                    "Interfaccia Case Level Machine <-> SES Systech Sentri 2 - " + REF)
    open(sys.argv[1], "w", encoding="utf-8").write(x)
    print("OK", sys.argv[1], len(x))
