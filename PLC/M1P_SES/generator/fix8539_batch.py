# -*- coding: utf-8 -*-
"""Macchina 8539 - Batch Management secondo M1P IDAP Interface Spec v1.1 (par. 4 Batch Management, 5/6.2 Heartbeat).

Parte dal PLC aggiornato da Mattia (V03 con I/O associati) e:
- riscrive CPH2_RP4_OM_BatchManagement (cartonatrice + pallettizzatore) in routine separate;
- crea CRS_OM_BatchManagement, duplicato per il CRS (stesse routine, tag *_CRS);
- ridefinisce LMS_Data / LMS_VBD (nomi della specifica) e crea LMS_Data_CRS / LMS_VBD_CRS;
- aggiunge i flag (allarmi classe A/B, EVC, IPC) in OM_Interface / OM_Interface_CRS, da popolare in macchina;
- aggiunge Watchdog IN / OUTIN a CPK_historian (par. 6.2) e la modalita' Historian Offline.

Uso: python fix8539_batch.py sorgente.L5X destinazione.L5X"""
import re
import sys

import fix8539_case as F
from l5xgen import UDT, cdata, desc_xml, routine_xml

PROG = "CPH2_RP4_OM_BatchManagement"
PROG_CRS = "CRS_OM_BatchManagement"

# ------------------------------------------------------------------ configurazioni delle due stazioni
CPH2 = dict(
    BI="BatchInterface", HMI="OM_BatchManagement_HMI_PB", BB="BB", ALRM="ALRM", WRNG="WRNG", MSG="MSG",
    OMI="OM_Interface", UMM="UM_HMI.Machine", SIZE="Size", A_LOAD=510, A_HIST=511, A_TIMEOUT=512,
    W_HISTOFF=61, W_LOCAL=84, W_REMOTE=85, W_DISABLED=86, M_NOTBATCH=47,
    RESETCNT="OM_Interface.xRq_ResetCounters_BatchManagement", PAL=True, UDT_DATA="LMS_Data", UDT_VBD="LMS_VBD")
CRS = dict(
    BI="BatchInterface_CRS", HMI="OM_BatchManagement_HMI_PB_CRS", BB="BB_CRS", ALRM="ALRM_CRS", WRNG="WRNG_CRS",
    MSG="MSG_CRS", OMI="OM_Interface_CRS", UMM="UM_HMI_CRS.Machine", SIZE="Size_CRS", A_LOAD=302, A_HIST=304,
    A_TIMEOUT=303, W_HISTOFF=61, W_LOCAL=84, W_REMOTE=85, W_DISABLED=86, M_NOTBATCH=42,
    RESETCNT="OM_Interface_CRS.xRq_ResetCounters_BatchManagement_CRS", PAL=False, UDT_DATA="LMS_Data_CRS",
    UDT_VBD="LMS_VBD_CRS")

# Selettore unico OM_TeT_HMI_PB.iSelSerializationMode 0..6 = (modo cartonatrice, modo pallettizzatore)
SER_MODES = [(0, 3, 5), (1, 1, 1), (2, 1, 3), (3, 2, 1), (4, 2, 3), (5, 3, 2), (6, 3, 4)]


def combine(case, pal, dst):
    """Rung: (modo cassa, modo pallet) -> selettore 0..6; -1 se la combinazione non esiste."""
    return "[MOVE(-1,%s) " % dst + "".join(",EQ(%s,%d) EQ(%s,%d) MOVE(%d,%s) " % (case, c, pal, p, m, dst)
                                         for m, c, p in SER_MODES) + "];"


def split(mode, case, pal):
    """Rung: selettore 0..6 -> (modo cassa, modo pallet); 0 se fuori campo."""
    return "[MOVE(0,%s) ,MOVE(0,%s) " % (case, pal) + "".join(",EQ(%s,%d) MOVE(%d,%s) MOVE(%d,%s) " % (mode, m, c, case, p, pal)
                                                          for m, c, p in SER_MODES) + "];"


# ------------------------------------------------------------------ UDT di interfaccia LMS (spec. v1.1 par. 4.1)
VBD_CPH2 = [
    ("Recipe_Number", "STRING", "(GPM) Equipment Recipe Number - casepacker format number 1..63 (Size[])"),
    ("Pallet_Recipe_Number", "STRING", "(GPM) Palletizer format number 1..63 (PAL_Size[])"),
    ("Case_Serialization_Mode", "STRING", "(GPM) Casepacker serialization mode 1..3 (C1, C2, C3)"),
    ("Pallet_Serialization_Mode", "STRING", "(GPM) Palletizer serialization mode 1..5 (P1..P5). Valid pairs: C3/P5 C1/P1 C1/P3 C2/P1 C2/P3 C3/P2 C3/P4"),
    ("Batch_CycleID", "STRING", "(PAW) Batch Cycle ID"),
    ("Batch_ID", "STRING", "(MES) Lilly Batch ID"),
    ("ProductID", "STRING", "(MES) Lilly Product ID")]
VBD_CRS = [
    ("Recipe_Number", "STRING", "(GPM) Equipment Recipe Number - CRS format number 1..63 (Size_CRS[])"),
    ("Batch_CycleID", "STRING", "(PAW) Batch Cycle ID"),
    ("Batch_ID", "STRING", "(MES) Lilly Batch ID"),
    ("ProductID", "STRING", "(MES) Lilly Product ID")]


def data_members(vbd):
    return [
        ("Pending", vbd, "(rw by LMS) Pending registers: VBD (MES) + Recipe data (GPM)"),
        ("Confirmation", vbd, "(r by LMS) Confirmation registers: data actually loaded by the equipment"),
        ("Batch_Mode", "BOOL", "(r by LMS) 0=Local Mode, 1=Remote Mode"),
        ("Load_Recipe_Data", "BOOL", "(rw by LMS) Command to load Pending registers; reset by the equipment"),
        ("Batch_Status", "BOOL", "(r by LMS) 0=Not InBatch, 1=InBatch"),
        ("Ready_For_Batch_Start", "BOOL", "(r by LMS) Not InBatch, Pending/Confirmation/internal data empty, no critical alarms"),
        ("Batch_Recipe_Loaded_Verify_Data", "BOOL", "(r by LMS) Recipe loaded, Confirmation registers written"),
        ("Cmd_Start_Batch", "BOOL", "(rw by LMS) Batch Start Command; reset by the equipment"),
        ("Ready_For_Batch_Stop", "BOOL", "(r by LMS) InBatch, machine empty, no historian alarm, no EVC in progress, IPC collected, no critical alarms"),
        ("Cmd_End_Batch", "BOOL", "(rw by LMS) End the current batch (Remote mode only); reset by the equipment"),
        ("Batch_Stop_Initiated", "BOOL", "(r by LMS) High for 30 s after batch stop (historian ONLINE)"),
        ("Equipment_Rebooted_InBatch", "BOOL", "(rw by LMS) Set by the equipment at power up in batch (Remote mode); reset by MES"),
        ("BatchStatusCode", "INT", "(r by LMS) 0=Batch control disabled 10=Stopped 20=ReadyForBatchStart 30=LoadingRecipe "
                                   "40=VerifyingBatchData 50=BatchRunning 60=ReadyForBatchStop 70=BatchStopping")]


NEW_UDTS = [   # ordine di dipendenza: ogni tipo dopo quelli che contiene
    UDT("LMS_VBD", "Variable Batch Data CPH2 (casepacker + palletizer) - M1P IDAP Interface Spec v1.1 par. 4.2", VBD_CPH2),
    UDT("LMS_Data", "LMS batch interface CPH2 - M1P IDAP Interface Spec v1.1 par. 4.1", data_members("LMS_VBD")),
    UDT("LMS_VBD_CRS", "Variable Batch Data CRS - M1P IDAP Interface Spec v1.1 par. 4.2", VBD_CRS),
    UDT("LMS_Data_CRS", "LMS batch interface CRS - M1P IDAP Interface Spec v1.1 par. 4.1", data_members("LMS_VBD_CRS"))]

UDT_ADD = {
    "UDT_OM_BATCH_MANAGEMENT_HMI_PB": [
        ("Rq_HistorianOfflineMode", "BOOL", "Rq Historian Offline mode (restricted access)"),
        ("St_HistorianOfflineMode", "BOOL", "St Historian Offline mode: historian alarm does not block batch start/stop"),
        ("St_xMachineEmpty", "BOOL", "Machine empty (condition for batch stop)"),
        ("St_xHistorianAlarm", "BOOL", "Historian heartbeat lost"),
        ("St_xPendingDataValid", "BOOL", "Pending registers valid (recipe numbers, mode, batch ID)")],
    "UDT_BATCH_HISTORIAN": [
        ("IN", "DINT", "Watchdog.IN: written by PLC (seconds of the system clock), read by PI Historian"),
        ("OUTIN", "DINT", "Watchdog.OUTIN: copy of HS (Watchdog.OUT) written back by the PLC")],
    "UDT_OM_Interface": [
        ("xAlarmsClassAOrClassBActive", "BOOL", "BATCH: critical alarm (Class A/B) active - TO BE POPULATED"),
        ("xAlarmsClassAOrClassBNotAck", "BOOL", "BATCH: critical alarm (Class A/B) not acknowledged - TO BE POPULATED"),
        ("xEVCInProgress", "BOOL", "BATCH: EVC in progress - TO BE POPULATED"),
        ("xIPCNotCollected", "BOOL", "BATCH: IPC requested and not collected yet - TO BE POPULATED")],
    "UDT_OM_Interface_CRS": [
        ("xAlarmsClassAOrClassBActive", "BOOL", "BATCH: critical alarm (Class A/B) active - TO BE POPULATED"),
        ("xAlarmsClassAOrClassBNotAck", "BOOL", "BATCH: critical alarm (Class A/B) not acknowledged - TO BE POPULATED"),
        ("xEVCInProgress", "BOOL", "BATCH: EVC in progress - TO BE POPULATED"),
        ("xIPCNotCollected", "BOOL", "BATCH: IPC requested and not collected yet - TO BE POPULATED")]}

ALRM_TXT = {
    ("ALRM", 510): "A510-Batch: recipe load failed (Pending data not valid or format change failed)",
    ("ALRM", 511): "A511-Historian heartbeat lost",
    ("ALRM", 512): "A512-Batch: start command not received within recipe load timeout",
    ("WRNG", 61): "W061-Historian Offline mode active",
    ("WRNG", 84): "W084-Batch control enabled - Local mode",
    ("WRNG", 85): "W085-Batch control enabled - Remote mode",
    ("WRNG", 86): "W086-Batch control disabled",
    ("MSG", 47): "M047-Batch not started: automatic cycle inhibited",
    ("ALRM_CRS", 302): "A302-Batch: recipe load failed (Pending data not valid or format change failed)",
    ("ALRM_CRS", 303): "A303-Batch: start command not received within recipe load timeout",
    ("ALRM_CRS", 304): "A304-Historian heartbeat lost",
    ("WRNG_CRS", 61): "W061-Historian Offline mode active",
    ("WRNG_CRS", 84): "W084-Batch control enabled - Local mode",
    ("WRNG_CRS", 85): "W085-Batch control enabled - Remote mode",
    ("WRNG_CRS", 86): "W086-Batch control disabled",
    ("MSG_CRS", 42): "M042-Batch not started: automatic cycle inhibited"}


# ------------------------------------------------------------------ tag di programma
def prog_tags(c):
    t = [
        ("iStep", "DINT", "0", "Batch sequence: 0=disabled 10=not in batch 30..33=loading recipe 40=verifying 50=in batch 70=stopping"),
        ("Working", c["UDT_VBD"], None, "Machine internal VBD + recipe data (copy of Pending loaded at Load_Recipe_Data)"),
        ("diPar_LoadTimeout", "DINT", "120000", "Max time for recipe loading (format change) [ms]"),
        ("diPar_VerifyTimeout", "DINT", "15000", "Recipe Load Timeout: max wait for Cmd_Start_Batch after Verify_Data [ms] (spec 15 s)"),
        ("diPar_StopInitiatedTime", "DINT", "30000", "Batch_Stop_Initiated high time [ms] (spec >= 30 s)"),
        ("TON_Load", "TIMER", "[0,0,0]", "Recipe loading timeout"),
        ("TON_Verify", "TIMER", "[0,0,0]", "Recipe Load Timeout (Verify_Data -> Cmd_Start_Batch)"),
        ("TON_StopInitiated", "TIMER", "[0,0,0]", "Batch_Stop_Initiated pulse"),
        ("TON_SizeChangeAccepted", "TIMER", "[0,0,0]", "Format change request not accepted"),
        ("L_EdgeBit", "DINT", "0", "One shot bits"),
        ("xLocalLoadRq", "BOOL", "0", "Local mode: load request from HMI"),
        ("xLocalStartRq", "BOOL", "0", "Local mode: start request from HMI"),
        ("xLocalStopRq", "BOOL", "0", "Local mode: stop request from HMI"),
        ("xRqResetCounters", "BOOL", "0", "Batch counters reset request (pulse)"),
        ("xLoadCond", "BOOL", "0", "Conditions to load a recipe (not in batch, no critical alarms, historian OK, machine stopped)"),
        ("xPendingEmpty", "BOOL", "0", "Pending registers empty"),
        ("xConfirmationEmpty", "BOOL", "0", "Confirmation registers empty"),
        ("xWorkingEmpty", "BOOL", "0", "Machine internal data empty"),
        ("xPendingValid", "BOOL", "0", "Pending registers valid"),
        ("xConfirmMatch", "BOOL", "0", "Confirmation registers equal to Pending registers"),
        ("xNoCriticalAlarms", "BOOL", "0", "No critical (Class A/B) alarm active"),
        ("xCriticalAlarmsAck", "BOOL", "0", "All critical (Class A/B) alarms acknowledged"),
        ("xHistorianOK", "BOOL", "0", "Historian heartbeat OK or Historian Offline mode"),
        ("xMachineEmpty", "BOOL", "0", "Machine empty (run empty / purged)"),
        ("xAlmLoadFailed", "BOOL", "0", "Alarm memory: recipe load failed"),
        ("xAlmTimeout", "BOOL", "0", "Alarm memory: start command timeout"),
        ("diRecipe", "DINT", "0", "Pending.Recipe_Number as number"),
        ("diIdx", "DINT", "0", "Recipe_Number used as index (0 if out of range)"),
        ("diWorkRecipe", "DINT", "0", "Working.Recipe_Number as number"),
        ("sChkRecipe", "STRING", None, "Pending.Recipe_Number rewritten from number (format check)")]
    if c["PAL"]:
        t += [
            ("diPalRecipe", "DINT", "0", "Pending.Pallet_Recipe_Number as number"),
            ("diPalIdx", "DINT", "0", "Pallet_Recipe_Number used as index (0 if out of range)"),
            ("diCaseMode", "DINT", "0", "Pending.Case_Serialization_Mode as number"),
            ("diPalMode", "DINT", "0", "Pending.Pallet_Serialization_Mode as number"),
            ("diSerMode", "DINT", "0", "Pending modes as selector 0..6 (-1 = pair not allowed)"),
            ("diWorkCaseMode", "DINT", "0", "Working.Case_Serialization_Mode as number"),
            ("diWorkPalMode", "DINT", "0", "Working.Pallet_Serialization_Mode as number"),
            ("diActCaseMode", "DINT", "0", "Casepacker mode active in the Vision System (from OM_TeT.OUT_Machine.iActualWorkingMode)"),
            ("diActPalMode", "DINT", "0", "Palletizer mode active in the Vision System (from OM_TeT.OUT_Machine.iActualWorkingMode)"),
            ("diWorkPalRecipe", "DINT", "0", "Working.Pallet_Recipe_Number as number"),
            ("diWorkSerMode", "DINT", "0", "Working modes as selector 0..6 (-1 = pair not allowed)"),
            ("sChkPalRecipe", "STRING", None, "Pending.Pallet_Recipe_Number rewritten from number"),
            ("sChkCaseMode", "STRING", None, "Pending.Case_Serialization_Mode rewritten from number"),
            ("sChkPalMode", "STRING", None, "Pending.Pallet_Serialization_Mode rewritten from number"),
            ("xCasesEmpty", "BOOL", "0", "No case in the case shift register"),
            ("xInfeedEmpty", "BOOL", "0", "No product in infeed / bundle / filling"),
            ("xPalletizerEmpty", "BOOL", "0", "No case on robot, buffer, bundler"),
            ("xPalletClosed", "BOOL", "0", "No pallet in progress (pallet completed / partial pallet sent to SES)"),
            ("diPar_HistorianTimeout", "DINT", "300000", "Historian heartbeat lost if HS unchanged for this time [ms]"),
            ("DateTime", "DINT[7]", None, "PLC local date and time (GSV WallClockTime)")]
    return t


# ------------------------------------------------------------------ routine
def rt_manual(c):
    H, BB, M = c["HMI"], c["BB"], c["MSG"]

    def toggle(rq, st, refuse):
        return ("[XIC(%s.%s) [%s] [OTL(%s[12]) ,OTU(%s.%s) ] ,XIC(%s.%s) XIO(%s.%s) [OTL(%s.%s) ,OTU(%s.%s) ] "
                ",XIC(%s.%s) XIC(%s.%s) [OTU(%s.%s) ,OTU(%s.%s) ] ];"
                % (H, rq, refuse, M, H, rq, H, rq, H, st, H, st, H, rq, H, rq, H, st, H, st, H, rq))
    return [
        ("BATCH CONTROL ENABLE / DISABLE (opzione IMA). Rifiutato (M012) con ciclo automatico attivo o batch in corso. "
         "Al primo scan viene sempre riabilitato: il controllo batch non si aggira spegnendo la macchina",
         "[XIC(%s.Rq_BatchEnabled) [XIC(%s.Automatic_CycleActive) ,GT(iStep,10) ] [OTL(%s[12]) ,OTU(%s.Rq_BatchEnabled) ] "
         ",[XIC(%s.Rq_BatchEnabled) ,XIC(S:FS) %s] XIO(%s.St_BatchEnabled) [OTL(%s.St_BatchEnabled) ,OTU(%s.Rq_BatchEnabled) ] "
         ",XIC(%s.Rq_BatchEnabled) XIC(%s.St_BatchEnabled) [OTU(%s.St_BatchEnabled) ,OTU(%s.Rq_BatchEnabled) ] ];"
         % (H, BB, M, H, H, "XIC(DB_Force.Bit[10]) " if c["PAL"] else "", H, H, H, H, H, H, H)),
        ("BATCH MODE LOCAL / REMOTE (0=Local, 1=Remote). Si cambia solo fuori batch (spec. 4.3: batch locale avviato/fermato "
         "solo in Local, batch remoto solo in Remote). Il modo resta memorizzato anche dopo lo spegnimento",
         toggle("Rq_LocalRemoteControlMode", "St_LocalRemoteControlMode", "XIC(%s.Automatic_CycleActive) ,GT(iStep,10) " % BB)),
        ("HISTORIAN OFFLINE MODE (accesso riservato da HMI): l'allarme heartbeat non blocca start/stop batch e "
         "Batch_Stop_Initiated non viene inviato (spec. 5/6.2)",
         "[XIC(%s.Rq_HistorianOfflineMode) XIO(%s.St_HistorianOfflineMode) [OTL(%s.St_HistorianOfflineMode) ,OTU(%s.Rq_HistorianOfflineMode) ] "
         ",XIC(%s.Rq_HistorianOfflineMode) XIC(%s.St_HistorianOfflineMode) [OTU(%s.St_HistorianOfflineMode) ,OTU(%s.Rq_HistorianOfflineMode) ] ];"
         % (H, H, H, H, H, H, H, H)),
        ("LOCAL: LOAD BATCH (dati inseriti a mano nei registri Pending dalla pagina batch). Accettato solo in Local, "
         "fuori batch e con le condizioni di caricamento presenti, altrimenti M012",
         "XIC(%s.Rq_LoadBatchFormat)[XIO(%s.St_LocalRemoteControlMode) EQ(iStep,10) XIC(xLoadCond) OTL(xLocalLoadRq) "
         ",XIO(xLocalLoadRq) OTL(%s[12]) ,OTU(%s.Rq_LoadBatchFormat) ];" % (H, H, M, H)),
        ("LOCAL: START BATCH. Accettato solo in Local, a dati caricati e verificati (Confirmation = Pending)",
         "XIC(%s.Rq_StartBatch)[XIO(%s.St_LocalRemoteControlMode) EQ(iStep,40) XIC(xConfirmMatch) OTL(xLocalStartRq) "
         ",XIO(xLocalStartRq) OTL(%s[12]) ,OTU(%s.Rq_StartBatch) ];" % (H, H, M, H)),
        ("LOCAL: STOP BATCH. Accettato solo in Local, in batch e con Ready_For_Batch_Stop",
         "XIC(%s.Rq_StopBatch)[XIO(%s.St_LocalRemoteControlMode) EQ(iStep,50) XIC(%s.Ready_For_Batch_Stop) OTL(xLocalStopRq) "
         ",XIO(xLocalStopRq) OTL(%s[12]) ,OTU(%s.Rq_StopBatch) ];" % (H, H, c["BI"], M, H))]


def rt_conditions(c):
    BI, H, BB, O = c["BI"], c["HMI"], c["BB"], c["OMI"]
    P, C = BI + ".Pending", BI + ".Confirmation"
    fields = [f[0] for f in (VBD_CPH2 if c["PAL"] else VBD_CRS)]

    def empty(s):
        return "".join("EQ(%s.%s,'')" % (s, f) for f in fields)
    r = []
    if c["PAL"]:
        pos = ["Pos1_Filling", "Pos2_Closing", "Pos3_Outfeed", "Pos4_Outfeed", "Pos_Robot"]     # lista ridotta da Mattia (V05)
        r += [
            ("MACCHINA VUOTA (spec. 4.1 Ready_For_Batch_Stop: equipment purged / run empty). DA VERIFICARE IN MACCHINA.\n"
             "Cartonatrice: nessuna cassa nel registro a scorrimento casse",
             "".join("XIO(OM_ShiftCases_HMI.%s.St_xCasePresence)" % p for p in pos) + "OTE(xCasesEmpty);"),
            ("Ingresso prodotto / formazione: contatori a zero e nessun prodotto sul sensore d'ingresso (come OM_Option/EmptyMachine)",
             "EQ(UM_HMI.MachineWorkData.St_iActualRowsNumber,0)EQ(UM_HMI.MachineWorkData.St_iActualLayerNumber,0)"
             "EQ(UM_HMI.MachineWorkData.St_iActualDosingProductNumber,0)"
             "EQ(UM_HMI.MachineWorkData.St_iActualBundleNumber,0)XIO(IN.B1700_02)OTE(xInfeedEmpty);"),
            ("Pallettizzatore: robot senza cassa (segnali ridotti da Mattia nel V05)",
             "XIO(OM_Interface.Pal_xRobot_HeadBusy)OTE(xPalletizerEmpty);"),
            ("Pallet chiuso: nessun pallet in corso (pallet completo o Partial Pallet Complete gia' inviato al SES e chiuso)",
             "EQ(UM_HMI.PalWorkData.St_iActualLayersPerPallet,0)EQ(UM_HMI.PalWorkData.St_iActualCasesPerLayer,0)"
             "XIO(OM_TeT.OUT_Pal.xPalletCompletePending)XIO(OM_TeT.OUT_Pal.xPalletLabelPending)"
             "XIO(OM_TeT.OUT_Pal.xPalletAggregationInProgress)OTE(xPalletClosed);"),
            ("Macchina vuota e ferma",
             "XIC(xCasesEmpty)XIC(xInfeedEmpty)XIC(xPalletizerEmpty)XIC(xPalletClosed)XIO(%s.Automatic_CycleActive)OTE(xMachineEmpty);" % BB)]
    else:
        r += [("MACCHINA VUOTA CRS (spec. 4.1 Ready_For_Batch_Stop). DA VERIFICARE IN MACCHINA: stacker vuoto e CRS fermo",
               "XIC(OM_CRS_HMI.CRS_Empty)XIO(%s.Automatic_CycleActive)OTE(xMachineEmpty);" % BB)]
    r += [
        ("ALLARMI CRITICI (classe A/B, spec. App. E: severity 501..1000). I flag in %s vanno popolati dalla gestione allarmi" % O,
         "XIO(%s.xAlarmsClassAOrClassBActive)OTE(xNoCriticalAlarms);" % O),
        ("", "XIO(%s.xAlarmsClassAOrClassBNotAck)OTE(xCriticalAlarmsAck);" % O),
        ("HISTORIAN: heartbeat presente oppure modalita' Historian Offline",
         "[XIO(CPK_historian.ALARM) ,XIC(%s.St_HistorianOfflineMode) ]OTE(xHistorianOK);" % H),
        ("REGISTRI VUOTI (spec. 4.1 Ready_For_Batch_Start: Pending, Confirmation e dati interni vuoti)",
         empty(P) + "OTE(xPendingEmpty);"),
        ("", empty(C) + "OTE(xConfirmationEmpty);"),
        ("", empty("Working") + "OTE(xWorkingEmpty);"),
        ("VALIDITA' DEI DATI PENDING. I numeri arrivano come STRING: STOD li converte e DTOS li riscrive; il dato e' valido solo "
         "se la riscrittura e' identica (es. '7', non '07' o '7a'), cosi' la Confirmation risulta uguale al Pending",
         "STOD(%s.Recipe_Number,diRecipe)DTOS(diRecipe,sChkRecipe)" % P
         + ("STOD(%s.Pallet_Recipe_Number,diPalRecipe)DTOS(diPalRecipe,sChkPalRecipe)"
            "STOD(%s.Case_Serialization_Mode,diCaseMode)DTOS(diCaseMode,sChkCaseMode)"
            "STOD(%s.Pallet_Serialization_Mode,diPalMode)DTOS(diPalMode,sChkPalMode)" % (P, P, P) if c["PAL"] else "") + ";"),
        ("MODALITA' DI SERIALIZZAZIONE: dal LMS arrivano due dati (cartonatrice C1..C3, pallettizzatore P1..P5); la coppia "
         "diventa il valore 0..6 del selettore unico (0=C3/P5 1=C1/P1 2=C1/P3 3=C2/P1 4=C2/P3 5=C3/P2 6=C3/P4). "
         "Coppia non prevista: -1 (dati non validi)", combine("diCaseMode", "diPalMode", "diSerMode")) if c["PAL"] else None,
        ("Indici protetti: fuori campo valgono 0 (formato vuoto), mai un indice fuori array",
         "[MOVE(0,diIdx) ,LIM(1,diRecipe,63) MOVE(diRecipe,diIdx) " + (",MOVE(0,diPalIdx) ,LIM(1,diPalRecipe,63) MOVE(diPalRecipe,diPalIdx) " if c["PAL"] else "") + "];"),
        ("Formato esistente in archivio, numeri ben scritti, Batch_ID e ProductID presenti"
         + (", coppia di modalita' di serializzazione cartonatrice/pallettizzatore ammessa; con il database prodotti (UM_Config.PAL.Pal_Enable) serve un prodotto "
            "selezionato (PAL_diAuxProductNumber > 0), altrimenti il cambio formato viene rifiutato" if c["PAL"] else ""),
         "NE(%s.Batch_ID,'')NE(%s.ProductID,'')EQ(sChkRecipe,%s.Recipe_Number)GT(diIdx,0)NE(%s[diIdx].WorkingCode,'')" % (P, P, P, c["SIZE"])
         + ("EQ(sChkPalRecipe,%s.Pallet_Recipe_Number)GT(diPalIdx,0)NE(PAL_Size[diPalIdx].WorkingCode,'')"
            "EQ(sChkCaseMode,%s.Case_Serialization_Mode)EQ(sChkPalMode,%s.Pallet_Serialization_Mode)GE(diSerMode,0)"
            "[XIO(UM_Config.PAL.Pal_Enable) ,GT(PAL_diAuxProductNumber,0) ]" % (P, P, P) if c["PAL"] else "")
         + "OTE(xPendingValid);"),
        ("CONFIRMATION = PENDING (in Remote lo confronta anche il LMS)",
         "".join("EQ(%s.%s,%s.%s)" % (C, f, P, f) for f in fields) + "XIO(xConfirmationEmpty)OTE(xConfirmMatch);"),
        ("Dati interni (Working) come numeri",
         "STOD(Working.Recipe_Number,diWorkRecipe)" + ("STOD(Working.Pallet_Recipe_Number,diWorkPalRecipe)"
                                                       "STOD(Working.Case_Serialization_Mode,diWorkCaseMode)"
                                                       "STOD(Working.Pallet_Serialization_Mode,diWorkPalMode)" if c["PAL"] else "") + ";"),
        ("Modalita' del batch come valore del selettore", combine("diWorkCaseMode", "diWorkPalMode", "diWorkSerMode")) if c["PAL"] else None,
        ("Modalita' realmente attiva nel Vision System divisa in cartonatrice / pallettizzatore (per la Confirmation)",
         split("OM_TeT.OUT_Machine.iActualWorkingMode", "diActCaseMode", "diActPalMode")) if c["PAL"] else None,
        ("CONDIZIONI DI CARICAMENTO: controllo batch abilitato, nessun allarme critico, historian OK, macchina ferma, "
         "Confirmation e dati interni vuoti",
         "XIC(%s.St_BatchEnabled)XIC(xNoCriticalAlarms)XIC(xHistorianOK)XIO(%s.Automatic_CycleActive)XIC(xConfirmationEmpty)"
         "XIC(xWorkingEmpty)OTE(xLoadCond);" % (H, BB)),
        ("READY FOR BATCH START (spec. 4.1): fuori batch, condizioni di caricamento e registri Pending vuoti. "
         "Quando il LMS scrive i Pending il segnale cade, come da specifica; il Load resta accettato (xLoadCond)",
         "EQ(iStep,10)XIC(xLoadCond)XIC(xPendingEmpty)[OTE(%s.Ready_For_Batch_Start) ,OTE(%s.BatchInterfaceReady_For_Batch_Start) ];" % (BI, H)),
        ("READY FOR BATCH STOP (spec. 4.1): in batch, macchina vuota, historian OK, nessun EVC in corso, IPC raccolti, "
         "nessun allarme critico attivo o da riconoscere",
         "EQ(iStep,50)XIC(xMachineEmpty)XIC(xHistorianOK)XIO(%s.xEVCInProgress)XIO(%s.xIPCNotCollected)XIC(xNoCriticalAlarms)"
         "XIC(xCriticalAlarmsAck)[OTE(%s.Ready_For_Batch_Stop) ,OTE(%s.BatchInterfaceReady_For_Batch_Stop) ];" % (O, O, BI, H))]
    return [x for x in r if x]


def rt_sequence(c):
    BI, H, BB, U, A = c["BI"], c["HMI"], c["BB"], c["UMM"], c["ALRM"]
    P, C = BI + ".Pending", BI + ".Confirmation"
    remote = "XIC(%s.St_LocalRemoteControlMode)" % H
    local = "XIO(%s.St_LocalRemoteControlMode)" % H
    clear_all = "FLL(0,%s,1) ,FLL(0,%s,1) ,FLL(0,Working,1) " % (P, C)
    if c["PAL"]:
        size_rq = ("[XIC(UM_Config.PAL.Pal_Enable) OTL(UM_HMI.Product.Rq_xConfirm_SizeChange) "
                   ",XIO(UM_Config.PAL.Pal_Enable) OTL(UM_HMI.Machine.Rq_xConfirmSizeChange) ] ")
        size_rq_off = "OTU(UM_HMI.Product.Rq_xConfirm_SizeChange) ,OTU(UM_HMI.Machine.Rq_xConfirmSizeChange) "
        new_size = ("MOVE(diWorkRecipe,UM_HMI.Machine.St_iSizeChange_NewSize_Number) "
                    ",MOVE(diWorkPalRecipe,UM_HMI.Pal.St_iSizeChange_NewSize_Number) ")
        actual_ok = ("EQ(UM_HMI.Machine.St_iActualWorkingSize_Number,diWorkRecipe)"
                     "EQ(UM_HMI.Pal.St_iActualWorkingSize_Number,diWorkPalRecipe)")
    else:
        size_rq = "OTL(%s.Rq_xConfirmSizeChange) " % U
        size_rq_off = "OTU(%s.Rq_xConfirmSizeChange) " % U
        new_size = "MOVE(diWorkRecipe,%s.St_iSizeChange_NewSize_Number) " % U
        actual_ok = "EQ(%s.St_iActualWorkingSize_Number,diWorkRecipe)" % U
    fail = "[OTL(xAlmLoadFailed) ,%s,%s,MOVE(10,iStep) ]" % (size_rq_off, clear_all)
    r = [
        ("BATCH CONTROL DISABILITATO: sequenza a riposo, comandi LMS ignorati",
         "XIO(%s.St_BatchEnabled)[MOVE(0,iStep) ,OTU(%s.Load_Recipe_Data) ,OTU(%s.Cmd_Start_Batch) ,OTU(%s.Cmd_End_Batch) "
         ",OTU(xLocalLoadRq) ,OTU(xLocalStartRq) ,OTU(xLocalStopRq) ];" % (H, BI, BI, BI)),
        ("", "XIC(%s.St_BatchEnabled)EQ(iStep,0)[%s,MOVE(10,iStep) ];" % (H, clear_all)),
        ("RIAVVIO IN BATCH (spec. 4.1): dati e contatori restano; in Remote si segnala Equipment_Rebooted_InBatch "
         "(lo azzera il MES). Un caricamento interrotto dal riavvio va rifatto",
         "XIC(S:FS)[EQ(iStep,50) %s OTL(%s.Equipment_Rebooted_InBatch) ,LIM(30,iStep,40) [%s,MOVE(10,iStep) ] ];" % (remote, BI, clear_all)),
        ("COMANDI FUORI TEMPO: comandi LMS non attesi in questo stato (o in modo Local) vengono annullati, "
         "cosi' un comando vecchio non puo' agire piu' tardi",
         "[XIC(%s.Load_Recipe_Data) [NE(iStep,10) ,%s ,XIO(xLoadCond) ] OTU(%s.Load_Recipe_Data) "
         ",XIC(%s.Cmd_Start_Batch) [NE(iStep,40) ,%s ] OTU(%s.Cmd_Start_Batch) "
         ",XIC(%s.Cmd_End_Batch) [NE(iStep,50) ,%s ,XIO(%s.Ready_For_Batch_Stop) ] OTU(%s.Cmd_End_Batch) ];"
         % (BI, local, BI, BI, local, BI, BI, local, BI, BI)),
        ("STEP 10 - FUORI BATCH, ATTESA LOAD (Remote: Load_Recipe_Data dal LMS; Local: pulsante Load). "
         "Dati validi: copia Pending -> dati interni e caricamento ricetta; dati non validi: allarme e Load azzerato",
         ("EQ(iStep,10)XIC(xLoadCond)[%s XIC(%s.Load_Recipe_Data) ,%s XIC(xLocalLoadRq) ]"
          "[XIC(xPendingValid) [COP(%s,Working,1) ,MOVE(diRecipe,diWorkRecipe) %s,MOVE(30,iStep) ] ,XIO(xPendingValid) OTL(xAlmLoadFailed) "
          ",OTU(%s.Load_Recipe_Data) ,OTU(xLocalLoadRq) ];"
          % (remote, BI, local, P, ",MOVE(diPalRecipe,diWorkPalRecipe) ,MOVE(diSerMode,diWorkSerMode) " if c["PAL"] else "", BI))),
        ("STEP 30 - CARICAMENTO RICETTA: numero formato nel cambio formato della macchina e richiesta di cambio formato "
         "(sempre eseguito, ricarica i dati dall'archivio)" + (". Modalita' di serializzazione al selettore OM_TeT" if c["PAL"] else ""),
         "EQ(iStep,30)[" + new_size + (",MOVE(diWorkSerMode,OM_TeT_HMI_PB.iSelSerializationMode) " if c["PAL"] else "")
         + ",XIC(%s.SetSize) XIO(%s.SizeChange_InProgress) %s,MOVE(31,iStep) ];" % (BB, BB, size_rq)),
        ("Timeout del caricamento",
         "LIM(30,iStep,33)[MOVE(diPar_LoadTimeout,TON_Load.PRE) TON(TON_Load,?,?) ,XIC(TON_Load.DN) %s ];" % fail),
        ("STEP 31 - attesa che il cambio formato parta; se la richiesta viene rifiutata (es. M008) allarme",
         "EQ(31,iStep)[" + new_size + ",XIC(%s.SizeChange_InProgress) MOVE(32,iStep) ,MOVE(5000,TON_SizeChangeAccepted.PRE) "
         "TON(TON_SizeChangeAccepted,?,?) XIC(TON_SizeChangeAccepted.DN) %s ];" % (BB, fail)),
        ("STEP 32 - fine cambio formato: riuscito se SetSize e i formati attivi sono quelli richiesti",
         "EQ(iStep,32)XIO(%s.SizeChange_InProgress)[XIC(%s.SetSize) %s MOVE(33,iStep) ,XIO(%s.SetSize) %s ];"
         % (BB, BB, actual_ok, BB, fail)),
    ]
    neq = ["NE(%s)" % x[3:-1] for x in re.findall(r"EQ\([^)]*\)", actual_ok)]
    r += [
        ("Formati attivi diversi da quelli richiesti dopo il cambio formato: allarme",
         "EQ(iStep,32)XIO(%s.SizeChange_InProgress)XIC(%s.SetSize)%s%s;"
         % (BB, BB, neq[0] if len(neq) == 1 else "[" + " ,".join(neq) + " ]", fail)),
        ("STEP 33 - CONFIRMATION dai dati realmente attivi in macchina"
         + (" (formati e modalita' di serializzazione accettata dal Vision System)" if c["PAL"] else " (formato attivo)")
         + ", Verify_Data al LMS e via al Recipe Load Timeout",
         "EQ(iStep,33)" + ("EQ(OM_TeT.OUT_Machine.iActualWorkingMode,diWorkSerMode)" if c["PAL"] else "")
         + "[DTOS(%s.St_iActualWorkingSize_Number,%s.Recipe_Number) " % (U, C)
         + (",DTOS(UM_HMI.Pal.St_iActualWorkingSize_Number,%s.Pallet_Recipe_Number) "
            ",DTOS(diActCaseMode,%s.Case_Serialization_Mode) ,DTOS(diActPalMode,%s.Pallet_Serialization_Mode) " % (C, C, C) if c["PAL"] else "")
         + ",COP(Working.Batch_CycleID,%s.Batch_CycleID,1) ,COP(Working.Batch_ID,%s.Batch_ID,1) ,COP(Working.ProductID,%s.ProductID,1) "
           ",MOVE(40,iStep) ];" % (C, C, C)),
        ("STEP 40 - VERIFICA: Batch_Recipe_Loaded_Verify_Data alto, attesa Cmd_Start_Batch (Remote) o pulsante Start (Local) "
         "entro il Recipe Load Timeout (spec. 15 s). Allo start: contatori batch azzerati e Batch_Status = 1",
         "EQ(iStep,40)XIC(xConfirmMatch)[%s XIC(%s.Cmd_Start_Batch) ,%s XIC(xLocalStartRq) ][MOVE(50,iStep) ,OTL(xRqResetCounters) "
         ",OTU(%s.Cmd_Start_Batch) ,OTU(xLocalStartRq) ];" % (remote, BI, local, BI)),
        ("Recipe Load Timeout: allarme, sequenza azzerata e registri vuotati (spec. 4.1)",
         "EQ(iStep,40)[MOVE(diPar_VerifyTimeout,TON_Verify.PRE) TON(TON_Verify,?,?) ,XIC(TON_Verify.DN) [OTL(xAlmTimeout) "
         ",OTU(%s.Cmd_Start_Batch) ,OTU(xLocalStartRq) ,%s,MOVE(10,iStep) ] ];" % (BI, clear_all)),
        ("STEP 50 - IN BATCH. Stop (Remote: Cmd_End_Batch; Local: pulsante Stop) solo con Ready_For_Batch_Stop: registri "
         "vuotati, Batch_Status = 0 subito, contatori batch azzerati (spec. 4.1)",
         "EQ(iStep,50)XIC(%s.Ready_For_Batch_Stop)[%s XIC(%s.Cmd_End_Batch) ,%s XIC(xLocalStopRq) ][%s,OTU(%s.Load_Recipe_Data) "
         ",OTL(xRqResetCounters) ,OTU(%s.Cmd_End_Batch) ,OTU(xLocalStopRq) ,MOVE(70,iStep) ];"
         % (BI, remote, BI, local, clear_all, BI, BI)),
        ("STEP 70 - STOPPING: Batch_Stop_Initiated alto per 30 s se historian ONLINE, poi fuori batch",
         "EQ(iStep,70)MOVE(diPar_StopInitiatedTime,TON_StopInitiated.PRE)TON(TON_StopInitiated,?,?);"),
        ("", "EQ(iStep,70)[XIC(TON_StopInitiated.DN) ,XIC(%s.St_HistorianOfflineMode) ]MOVE(10,iStep);" % H),
        ("ALLARMI (testi in inglese): memorie resettate con il reset allarmi",
         "XIC(BB.Alarm_ResetRisingEdge)[OTU(xAlmLoadFailed) ,OTU(xAlmTimeout) ];"),
        ("", "XIC(xAlmLoadFailed)OTE(%s[%d]);" % (A, c["A_LOAD"])),
        ("", "XIC(xAlmTimeout)OTE(%s[%d]);" % (A, c["A_TIMEOUT"])),
    ]
    return r


def rt_interlocks(c):
    BI, H, BB, W, M, A = c["BI"], c["HMI"], c["BB"], c["WRNG"], c["MSG"], c["ALRM"]
    r = [
        ("SEGNALI AL LMS dallo stato della sequenza",
         "[EQ(iStep,50) OTE(%s.Batch_Status) ,XIC(%s.St_LocalRemoteControlMode) OTE(%s.Batch_Mode) "
         ",EQ(iStep,40) OTE(%s.Batch_Recipe_Loaded_Verify_Data) ,EQ(iStep,70) XIO(%s.St_HistorianOfflineMode) OTE(%s.Batch_Stop_Initiated) ];"
         % (BI, H, BI, BI, H, BI)),
        ("BatchStatusCode: 0 disabilitato, 10 fermo, 20 pronto al load, 30 caricamento, 40 verifica, 50 in batch, "
         "60 pronto allo stop, 70 stopping. BATCHSTATUS_SEQUENCE (HMI) = codice / 10",
         "[MOVE(0,%s.BatchStatusCode) ,EQ(iStep,10) [MOVE(10,%s.BatchStatusCode) ,XIC(xLoadCond) MOVE(20,%s.BatchStatusCode) ] "
         ",LIM(30,iStep,33) MOVE(30,%s.BatchStatusCode) ,EQ(iStep,40) MOVE(40,%s.BatchStatusCode) ,EQ(iStep,50) "
         "[MOVE(50,%s.BatchStatusCode) ,XIC(%s.Ready_For_Batch_Stop) MOVE(60,%s.BatchStatusCode) ] ,EQ(iStep,70) MOVE(70,%s.BatchStatusCode) "
         ",DIV(%s.BatchStatusCode,10,%s.BATCHSTATUS_SEQUENCE) ];" % ((BI,) * 10 + (H,))),
        ("Stato per HMI (St_StartBatch = in batch: lo usa anche OM_TeT/VisionSystem_Pallet sul fronte di salita)",
         "[LIM(30,iStep,40) OTE(%s.St_LoadBatchFormat) ,EQ(iStep,50) OTE(%s.St_StartBatch) ,EQ(iStep,70) OTE(%s.St_StopBatch) "
         ",EQ(iStep,10) XIC(xLoadCond) OTE(%s.xReadyForBatchLoad) ,XIC(xMachineEmpty) OTE(%s.St_xMachineEmpty) "
         ",XIC(CPK_historian.ALARM) OTE(%s.St_xHistorianAlarm) ,XIC(xPendingValid) OTE(%s.St_xPendingDataValid) "
         ",MOVE(%s.St_iActualWorkingSize_Number,%s.ActiveRecipe) ,MOVE(diWorkRecipe,%s.BatchRecipeNumber) ];"
         % (H, H, H, H, H, H, H, c["UMM"], H, H)),
        ("Istruzioni a pagina batch (aiuto per la sequenza di download)",
         "[EQ(iStep,0) MOVE('Batch control disabled',%s.HMIChallengeInstructions) "
         ",EQ(iStep,10) XIO(xLoadCond) MOVE('Not in batch: check alarms - historian - machine stopped - data cleared',%s.HMIChallengeInstructions) "
         ",EQ(iStep,10) XIC(xLoadCond) MOVE('Ready: waiting for batch data and Load',%s.HMIChallengeInstructions) "
         ",LIM(30,iStep,33) MOVE('Loading recipe: format change in progress',%s.HMIChallengeInstructions) "
         ",EQ(iStep,40) MOVE('Recipe loaded: waiting for batch start command',%s.HMIChallengeInstructions) "
         ",EQ(iStep,50) XIO(%s.Ready_For_Batch_Stop) MOVE('Batch running: not ready for batch stop',%s.HMIChallengeInstructions) "
         ",EQ(iStep,50) XIC(%s.Ready_For_Batch_Stop) MOVE('Batch running: ready for batch stop',%s.HMIChallengeInstructions) "
         ",EQ(iStep,70) MOVE('Batch stopping',%s.HMIChallengeInstructions) ];" % (H, H, H, H, H, BI, H, BI, H, H)),
        ("FUORI BATCH LA MACCHINA NON LAVORA (spec. 4.1): con controllo batch abilitato il ciclo automatico e' inibito se non "
         "in batch. I manuali restano possibili (manutenzione, svuotamento)",
         "XIC(%s.St_BatchEnabled)NE(iStep,50)[OTL(%s.Automatic_CycleInhibition) ,OTL(%s[%d]) ];" % (H, BB, M, c["M_NOTBATCH"])),
        ("IN BATCH: cambio formato inibito (i dati di ricetta sono quelli confermati al LMS)",
         "XIC(%s.St_BatchEnabled)[EQ(iStep,40) ,EQ(iStep,50) ,EQ(iStep,70) ]OTL(%s.SizeChange_Inhibition);" % (H, BB)),
    ]
    if c["PAL"]:
        r.append(("IN BATCH: la modalita' di serializzazione e' quella del batch (da GPM), il selettore HMI viene riportato al valore",
                  "XIC(%s.St_BatchEnabled)[EQ(iStep,40) ,EQ(iStep,50) ]MOVE(diWorkSerMode,OM_TeT_HMI_PB.iSelSerializationMode);" % H))
    r += [
        ("CONTATORI BATCH: impulso di azzeramento (start e fine batch)",
         "XIC(xRqResetCounters)[OTE(%s) ,OTU(xRqResetCounters) ];" % c["RESETCNT"]),
        ("WARNING stato controllo batch",
         "[XIC(%s.St_BatchEnabled) XIO(%s.St_LocalRemoteControlMode) OTL(%s[%d]) ,XIC(%s.St_BatchEnabled) XIC(%s.St_LocalRemoteControlMode) "
         "OTL(%s[%d]) ,XIO(%s.St_BatchEnabled) OTL(%s[%d]) ,XIC(%s.St_HistorianOfflineMode) OTL(%s[%d]) ];"
         % (H, H, W, c["W_LOCAL"], H, H, W, c["W_REMOTE"], H, W, c["W_DISABLED"], H, W, c["W_HISTOFF"])),
    ]
    if not c["PAL"]:
        r.append(("Allarme heartbeat historian (lo calcola CPH2_RP4_OM_BatchManagement/HeartBeat)",
                  "XIC(CPK_historian.ALARM)XIO(%s.St_HistorianOfflineMode)OTE(%s[%d]);" % (H, A, c["A_HIST"])))
    return r


def rt_heartbeat(c):
    return [
        ("HEARTBEAT HISTORIAN (spec. 6.2). Data e ora del PLC: i secondi (DateTime[5]) vanno al PI Historian come Watchdog.IN",
         "GSV(WallClockTime,,LocalDateTime,DateTime[0]);"),
        ("Watchdog.IN = secondi; Watchdog.OUT = CPK_historian.HS (scritto dal PI); Watchdog.OUTIN = copia di HS",
         "MOVE(DateTime[5],CPK_historian.IN)MOVE(CPK_historian.HS,CPK_historian.OUTIN);"),
        ("Protezione parametro (minimo 10 s)", "LT(diPar_HistorianTimeout,10000)MOVE(300000,diPar_HistorianTimeout);"),
        ("HS fermo oltre il tempo: comunicazione con l'historian persa. Sempre controllato: la modalita' Offline toglie solo "
         "il blocco al batch e l'allarme",
         "EQ(CPK_historian.HS,CPK_historian.HOLD)[MOVE(diPar_HistorianTimeout,CPK_historian.TIMER.PRE) TON(CPK_historian.TIMER,?,?) "
         ",XIC(CPK_historian.TIMER.DN) OTE(CPK_historian.ALARM) ];"),
        ("", "NE(CPK_historian.HS,CPK_historian.HOLD)MOVE(CPK_historian.HS,CPK_historian.HOLD);"),
        ("", "XIC(CPK_historian.ALARM)XIO(%s.St_HistorianOfflineMode)OTE(%s[%d]);" % (c["HMI"], c["ALRM"], c["A_HIST"]))]


def rt_scada(c):
    E, P = "IMA_SCADA_EM", "UM_HMI.Production"
    rej = ["diPartialCounterReject", "diPartialCounterReject_LabelCtrl", "diPartialCounterReject_FlapsOpen",
           "diPartialCounterReject_NotFull", "diPartialCounterReject_AggrFail", "diPartialCounterReject_NotGood",
           "diPartialCounterReject_OnPALAggrFailed"]
    return [
        ("CONTATORI (partial = contatori di batch)", "MOVE(%s.diPartialCounterGood,%s.Sts_Machine_GoodCount)MOVE(%s.diPartialCounterProd,%s.Sts_Machine_ProcessedCount);" % (P, E, P, E)),
        ("Scarti: [0] totale, [1] controllo etichetta, [2] lembi aperti, [3] cassa non piena, [4] aggregazione, [5] non buona, [6] aggregazione pallet",
         "".join("MOVE(%s.%s,%s.Sts_Machine_RejectCount[%d])" % (P, n, E, i) for i, n in enumerate(rej)) + ";"),
        ("BATCH", "[XIC(%s.St_BatchEnabled) XIC(%s.St_LocalRemoteControlMode) OTE(%s.Sts_Machine_RemoteMode) ,EQ(iStep,50) OTE(%s.Sts_Batch_Active) "
                  ",EQ(iStep,50) OTE(%s.Sts_Batch_Start) ,EQ(iStep,70) OTE(%s.Sts_Batch_Stop) ,COP(Working.Batch_ID,%s.Sts_Batch_BatchID,1) ];"
         % (c["HMI"], c["HMI"], E, E, E, E, E)),
        ("STATO MACCHINA (PackML). 7 = STARVED e 8 = BLOCKED richiesti da TrakSys (spec. 7): valori DA CONCORDARE con Lilly",
         "MOVE(0,%s.Sts_Machine_State);" % E),
        ("STOPPED", "XIC(BB.Machine_Ready)XIO(BB.WrngRq_MachineAutoCycle)XIO(BB.Manual_CmdEnable)MOVE(1,%s.Sts_Machine_State);" % E),
        ("RUNNING", "XIC(BB.WrngRq_MachineAutoCycle)XIC(BB.WrngRq_MachineRunning)XIO(BB.WrngRq_DownstreamDevicesStopped)XIO(OM_Interface.Infeed_xMinLoad)MOVE(2,%s.Sts_Machine_State);" % E),
        ("SUSPENDED", "XIC(BB.WrngRq_MachineAutoCycle)XIO(BB.WrngRq_MachineRunning)MOVE(4,%s.Sts_Machine_State);" % E),
        ("STARVED (manca prodotto in ingresso)", "XIC(BB.WrngRq_MachineAutoCycle)XIO(BB.WrngRq_DownstreamDevicesStopped)XIC(OM_Interface.Infeed_xMinLoad)MOVE(7,%s.Sts_Machine_State);" % E),
        ("BLOCKED (valle ferma)", "XIC(BB.WrngRq_MachineAutoCycle)XIC(BB.WrngRq_DownstreamDevicesStopped)MOVE(8,%s.Sts_Machine_State);" % E),
        ("FAULTED", "XIO(BB.Machine_Ready)MOVE(5,%s.Sts_Machine_State);" % E),
        ("JOG / MANUAL", "XIC(BB.Machine_Ready)XIC(BB.Manual_CmdEnable)MOVE(6,%s.Sts_Machine_State);" % E),
        ("MODO MACCHINA: 1 idle", "MOVE(1,%s.Sts_Machine_Mode);" % E),
        ("AUTOMATIC", "XIC(BB.WrngRq_MachineAutoCycle)XIC(OM_TeT_HMI_PB.St_xVisionSysEnabled)XIO(BB.NoLoadRun_Enable)MOVE(2,%s.Sts_Machine_Mode);" % E),
        ("JOG / MANUAL", "XIC(BB.Machine_Ready)XIC(BB.Manual_CmdEnable)MOVE(3,%s.Sts_Machine_Mode);" % E),
        ("SETUP (cambio formato)", "XIC(BB.SizeChange_InProgress)MOVE(4,%s.Sts_Machine_Mode);" % E),
        ("RUN TO EMPTY (svuotamento)", "XIC(Core_HMI.PB.St_xWorkData_EmptyingActive)MOVE(5,%s.Sts_Machine_Mode);" % E),
        ("MAINTENANCE (automatico con Vision System disabilitato)", "XIC(BB.WrngRq_MachineAutoCycle)XIO(OM_TeT_HMI_PB.St_xVisionSysEnabled)XIO(BB.NoLoadRun_Enable)MOVE(6,%s.Sts_Machine_Mode);" % E),
        ("DRY CYCLE", "XIC(BB.WrngRq_MachineAutoCycle)XIC(BB.NoLoadRun_Enable)MOVE(7,%s.Sts_Machine_Mode);" % E)]


def routines(c):
    main = [("Batch Management secondo M1P IDAP Interface Spec v1.1 (par. 4). Ordine: pulsanti HMI, condizioni, sequenza, "
             "segnali / interblocchi" + (", heartbeat historian, dati SCADA" if c["PAL"] else ""), "JSR(BatchManual,0);"),
            ("", "JSR(BatchConditions,0);"), ("", "JSR(BatchSequence,0);"), ("", "JSR(BatchInterlocks,0);")]
    out = [("BatchManual", rt_manual(c)), ("BatchConditions", rt_conditions(c)), ("BatchSequence", rt_sequence(c)),
           ("BatchInterlocks", rt_interlocks(c))]
    if c["PAL"]:
        main += [("", "JSR(HeartBeat,0);"), ("", "JSR(DataToScada,0);")]
        out += [("HeartBeat", rt_heartbeat(c)), ("DataToScada", rt_scada(c))]
    # nel testo L5X l'istruzione Limit si chiama LIMIT (LIM non viene accettato all'import)
    return [(n, [(cm, re.sub(r"\bLIM\(", "LIMIT(", t)) for cm, t in r]) for n, r in [("Main", main)] + out]


# ------------------------------------------------------------------ costruzione L5X
def tags_xml(c):
    o = ""
    for n, t, v, d in prog_tags(c):
        dim = ""
        m = re.fullmatch(r"(\w+)\[(\d+)\]", t)
        if m:
            t, dim = m.group(1), ' Dimensions="%s"' % m.group(2)
        if v is None:
            o += ('<Tag Name="%s" TagType="Base" DataType="%s"%s Constant="false" ExternalAccess="Read/Write" '
                  'OpcUaAccess="None">\n%s</Tag>\n' % (n, t, dim, desc_xml(d)))
        else:
            radix = '' if t == "TIMER" else ' Radix="Decimal"'
            o += ('<Tag Name="%s" TagType="Base" DataType="%s"%s Constant="false" ExternalAccess="Read/Write" '
                  'OpcUaAccess="None">\n%s<Data Format="L5K">\n%s\n</Data>\n</Tag>\n' % (n, t, radix, desc_xml(d), cdata(v)))
    return o


def program_body(c):
    return "<Tags>\n%s</Tags>\n<Routines>\n%s</Routines>\n" % (tags_xml(c), "".join(routine_xml(n, r) for n, r in routines(c)))


DESC_CPH2 = ("Batch Management CPH2 (cartonatrice + pallettizzatore) - M1P IDAP Interface Spec v1.1\n"
             "Author    : Boselli Mattia")
DESC_CRS = ("Batch Management CRS (Carton Refeed System) - M1P IDAP Interface Spec v1.1 - duplicato di "
            "CPH2_RP4_OM_BatchManagement con i tag *_CRS\nAuthor    : Boselli Mattia")


def build(src, dst):
    """Funziona sia sul PLC senza il nuovo batch (V03) sia su uno che lo contiene gia' (V04/V05): sostituisce, non duplica."""
    txt = open(src, "rb").read().decode("utf-8-sig")

    # --- UDT LMS: definizioni nuove, in ordine di dipendenza (VBD prima di Data), al posto di quelle presenti
    pos = None
    for name in ("LMS_Data", "LMS_VBD", "LMS_Data_CRS", "LMS_VBD_CRS"):
        if not re.search(r'<DataType Name="%s" ' % name, txt):
            continue
        s, e = F.find_block(txt, r'<DataType Name="%s" ' % name, "DataType")
        e2 = e + 2 if txt[e:e + 2] == "\r\n" else e
        txt = txt[:s] + txt[e2:]
        pos = s if pos is None else min(pos, s)
    txt = txt[:pos] + "".join(F.crlf(u.xml()) for u in NEW_UDTS) + txt[pos:]
    # le UDT LMS sono usate solo dalle interfacce batch: i loro dati tornano ai default (la struttura cambia)
    for t in ("LMS_Data", "LMS_VBD", "LMS_Data_CRS", "LMS_VBD_CRS"):
        users = re.findall(r'<Tag Name="([^"]+)"[^>]*DataType="%s"' % t, txt)
        assert set(users) <= {"BatchInterface", "BatchInterface_CRS", "Working"}, (t, users)   # Working: tag dei programmi batch, ricreato
    txt = F.strip_tag_data(txt, "BatchInterface")
    if re.search(r'<Tag Name="BatchInterface_CRS" ', txt):
        txt = F.strip_tag_data(txt, "BatchInterface_CRS")
    else:   # nuovo tag BatchInterface_CRS (accesso OPC UA come BatchInterface)
        m = re.search(r'<Tag Name="BatchInterface" [^>]*>', txt)
        s, e = F.find_block(txt, r'<Tag Name="BatchInterface" ', "Tag")
        crs_tag = ('<Tag Name="BatchInterface_CRS" ' + m.group(0)[len('<Tag Name="BatchInterface" '):].replace('"LMS_Data"', '"LMS_Data_CRS"')
                   + "\r\n" + F.crlf(desc_xml("LMS batch interface CRS (M1P IDAP Interface Spec v1.1)")) + "</Tag>")
        assert 'DataType="LMS_Data_CRS"' in crs_tag
        txt = txt[:e] + "\r\n" + crs_tag + txt[e:]

    # --- membri aggiunti alle UDT esistenti (solo quelli che mancano)
    adds = {}
    for u, mem in UDT_ADD.items():
        s, e = F.find_block(txt, r'<DataType Name="%s" ' % u, "DataType")
        have = set(re.findall(r'<Member Name="([^"]+)"', txt[s:e]))
        missing = [m for m in mem if m[0] not in have]
        assert not missing or len(missing) == len(mem), (u, "membri batch presenti solo in parte")
        if missing:
            adds[u] = missing
            txt = F.add_udt_members(txt, u, missing, {}, {})
    touched = set()
    if adds:
        txt, touched = F.update_decorated(txt, {u: (mem, {}) for u, mem in adds.items()})
    build.touched = sorted(touched)

    # --- programmi: contenuto (tag + routine) sostituito, descrizione aggiornata; CRS creato se manca
    def put_program(txt, name, c, desc):
        body = F.crlf(program_body(c)).rstrip("\r\n")
        if re.search(r'<Program Name="%s"' % name, txt):
            s, e = F.find_block(txt, r'<Program Name="%s"' % name, "Program")
            prog = txt[s:e]
            ts = prog.index("<Tags>")
            re_ = prog.index("</Routines>") + len("</Routines>")
            head = re.sub(r"<Description>.*?</Description>", "<Description>\r\n" + cdata(desc.replace("\n", "\r\n")) + "\r\n</Description>",
                          prog[:ts], count=1, flags=re.S)
            return txt[:s] + head + body + prog[re_:] + txt[e:]
        s, e = F.find_block(txt, r'<Program Name="%s"' % PROG, "Program")
        new = ('<Program Name="%s" TestEdits="false" MainRoutineName="Main" Disabled="false" Class="Standard" UseAsFolder="false">\n'
               '%s' % (name, desc_xml(desc)))
        txt = txt[:e] + "\r\n" + F.crlf(new) + body + "\r\n</Program>" + txt[e:]
        a = '<ScheduledProgram Name="%s"/>' % PROG      # schedulato nella MainTask subito dopo il batch CPH2
        assert txt.count(a) == 1
        return txt.replace(a, a + '\r\n<ScheduledProgram Name="%s"/>' % name)
    txt = put_program(txt, PROG, CPH2, DESC_CPH2)
    txt = put_program(txt, PROG_CRS, CRS, DESC_CRS)

    # --- testi allarmi / warning / messaggi
    for (tag, i), t in ALRM_TXT.items():
        txt = F.set_comment(txt, tag, i, t)
    open(dst, "wb").write(("\ufeff" + txt).encode("utf-8"))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
    print("scritto", sys.argv[2], "| tag con dati aggiornati:", build.touched)
