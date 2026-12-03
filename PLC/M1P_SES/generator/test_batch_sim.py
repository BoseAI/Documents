# -*- coding: utf-8 -*-
"""Prove d'integrazione Batch Management (M1P IDAP Interface Spec v1.1) sulle routine REALI del file L5X generato.

Simula: LMS (Pending, Load_Recipe_Data, Cmd_Start_Batch, Cmd_End_Batch), cambio formato della macchina (UM_Machine),
selettore di serializzazione (OM_TeT GeneralManagement), reset dei bit di inibizione fatto da UM_Machine a ogni scan.
Uso: python test_batch_sim.py progetto.L5X"""
import sys

from sim_l5x import Sim, Timer, new_string

L5X = sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V06_Batch.L5X"
FAILS = []


def S(x=""):
    return new_string(x)


def check(name, cond, info=""):
    print(("  ok   " if cond else "  FAIL ") + name + ("" if cond else "   " + str(info)))
    if not cond:
        FAILS.append(name)


class Line:
    """Una stazione (CPH2 o CRS) con la sua macchina simulata."""

    def __init__(self, crs=False):
        self.crs = crs
        self.prog = "CRS_OM_BatchManagement" if crs else "CPH2_RP4_OM_BatchManagement"
        self.s = Sim(L5X, programs=(self.prog,))
        sfx = "_CRS" if crs else ""
        self.BI, self.H, self.BB = "BatchInterface" + sfx, "OM_BatchManagement_HMI_PB" + sfx, "BB" + sfx
        self.A = "ALRM" + sfx
        self.UMM = "UM_HMI%s.Machine" % sfx
        fields = ["Recipe_Number", "Batch_CycleID", "Batch_ID", "ProductID"]
        if not crs:
            fields[1:1] = ["Pallet_Recipe_Number", "Case_Serialization_Mode", "Pallet_Serialization_Mode"]
        self.fields = fields
        vbd = lambda: {f: S() for f in fields}
        g = self.s.g.v
        g[self.BI] = {"Pending": vbd(), "Confirmation": vbd(), "Batch_Mode": False, "Load_Recipe_Data": False,
                      "Batch_Status": False, "Ready_For_Batch_Start": False, "Batch_Recipe_Loaded_Verify_Data": False,
                      "Cmd_Start_Batch": False, "Ready_For_Batch_Stop": False, "Cmd_End_Batch": False,
                      "Batch_Stop_Initiated": False, "Equipment_Rebooted_InBatch": False, "BatchStatusCode": 0}
        g["Working"] = vbd()
        g["CPK_historian.TIMER"] = Timer()
        for n in ("sChkRecipe", "sChkPalRecipe", "sChkCaseMode", "sChkPalMode"):
            g[n] = S()
        g[self.H + ".HMIChallengeInstructions"] = S()
        g["IMA_SCADA_EM.Sts_Batch_BatchID"] = S()
        size = "Size_CRS" if crs else "Size"
        for i in range(64):
            g["%s[%d].WorkingCode" % (size, i)] = S("C%02d" % i if i in (3, 5, 7) else "")
            g["PAL_Size[%d].WorkingCode" % i] = S("P%02d" % i if i in (2, 4) else "")
        self.s["UM_Config.PAL.Pal_Enable"] = True
        self.s["PAL_diAuxProductNumber"] = 1
        self.s[self.BB + ".SetSize"] = True
        self.s[self.UMM + ".St_iActualWorkingSize_Number"] = 3
        self.s["UM_HMI.Pal.St_iActualWorkingSize_Number"] = 2
        self.s["OM_TeT.OUT_Machine.iActualWorkingMode"] = 0
        self.s["OM_CRS_HMI.CRS_Empty"] = True
        self.s["DB_Force.Bit[10]"] = True          # V05: abilitazione forzata al primo scan solo con questo bit
        self.t = 0
        self.sc = None            # cambio formato in corso: istante di fine
        self.sc_fail = False
        self.empty(False)
        self.counter_resets = 0

    # ---------------------------------------------------------------- macchina simulata
    def empty(self, yes):
        s = self.s
        if self.crs:
            s["OM_CRS_HMI.CRS_Empty"] = yes
            return
        s["UM_HMI.MachineWorkData.St_iActualRowsNumber"] = 0 if yes else 2
        s["UM_HMI.PalWorkData.St_iActualCasesPerLayer"] = 0 if yes else 3

    def plant(self):
        s, BB = self.s, self.BB
        rq = (self.UMM + ".Rq_xConfirmSizeChange") if self.crs else (
            "UM_HMI.Product.Rq_xConfirm_SizeChange" if s["UM_Config.PAL.Pal_Enable"] else "UM_HMI.Machine.Rq_xConfirmSizeChange")
        if s[rq]:
            s[rq] = False
            ok = s[self.UMM + ".St_iSizeChange_NewSize_Number"] > 0 and (self.crs or s["PAL_diAuxProductNumber"] > 0)
            if ok and not s[BB + ".SizeChange_Inhibition"]:
                s[BB + ".SetSize"] = False
                s[BB + ".SizeChange_InProgress"] = True
                self.sc = self.t + 3000
                self.newsize = (s[self.UMM + ".St_iSizeChange_NewSize_Number"], s["UM_HMI.Pal.St_iSizeChange_NewSize_Number"])
        if self.sc is not None and self.t >= self.sc:
            self.sc = None
            s[BB + ".SizeChange_InProgress"] = False
            if not self.sc_fail:
                s[self.UMM + ".St_iActualWorkingSize_Number"] = self.newsize[0]
                s["UM_HMI.Pal.St_iActualWorkingSize_Number"] = self.newsize[1]
                s[BB + ".SetSize"] = True
            s[self.UMM + ".St_iSizeChange_NewSize_Number"] = 0
        # GeneralManagement: modalita' accettata a ciclo automatico fermo
        if not self.crs and not s[BB + ".Automatic_CycleActive"] and not getattr(self, "mode_block", False):
            s["OM_TeT.OUT_Machine.iActualWorkingMode"] = s["OM_TeT_HMI_PB.iSelSerializationMode"]

    def scan(self, n=1, dt=10, fs=False):
        for k in range(n):
            self.t += dt
            self.plant()
            # UM_Machine azzera ogni scan i bit di inibizione (li ri-latcha chi li vuole)
            self.s[self.BB + ".Automatic_CycleInhibition"] = False
            self.s[self.BB + ".SizeChange_Inhibition"] = False
            self.s["S:FS"] = fs and k == 0
            self.s.scan_routine("Main", dt)
            rc = "OM_Interface%s.xRq_ResetCounters_BatchManagement%s" % (("_CRS", "_CRS") if self.crs else ("", ""))
            if self.s[rc]:
                self.counter_resets += 1

    def secs(self, sec):
        self.scan(int(sec * 100))

    # ---------------------------------------------------------------- LMS / HMI
    def __getitem__(self, k):
        return self.s[self.BI + "." + k] if not k.startswith(("H.", "@")) else (
            self.s[self.H + "." + k[2:]] if k.startswith("H.") else self.s[k[1:]])

    def bi(self, k, v):
        self.s[self.BI + "." + k] = v

    def hmi(self, k, v=True):
        self.s[self.H + "." + k] = v

    def write_pending(self, **kw):
        d = dict(Recipe_Number="5", Pallet_Recipe_Number="4", Case_Serialization_Mode="2", Pallet_Serialization_Mode="1", Batch_CycleID="CYC-1",
                 Batch_ID="D123456A", ProductID="PRD-9")
        d.update(kw)
        for f in self.fields:
            self.s.g.v[self.BI]["Pending"][f] = S(d[f])

    def pend(self, f):
        v = self.s.g.v[self.BI]["Pending"][f]
        return v["DATA"][:v["LEN"]]

    def conf(self, f):
        v = self.s.g.v[self.BI]["Confirmation"][f]
        return v["DATA"][:v["LEN"]]

    def regs_empty(self):
        return all(self.pend(f) == "" and self.conf(f) == "" for f in self.fields) and \
            all(self.s.g.v["Working"][f]["LEN"] == 0 for f in self.fields)

    def lms_start(self, remote=True, **kw):
        """Sequenza remota completa fino a Batch_Status = 1."""
        self.write_pending(**kw)
        self.bi("Load_Recipe_Data", True)
        self.scan(2)
        for _ in range(1000):
            self.scan()
            if self["Batch_Recipe_Loaded_Verify_Data"]:
                break
        if all(self.pend(f) == self.conf(f) for f in self.fields):
            self.bi("Cmd_Start_Batch", True)
        self.scan(3)


def power_up(L, remote=True):
    L.scan(1, fs=True)
    L.scan(3)
    if remote and not L["H.St_LocalRemoteControlMode"]:
        L.hmi("Rq_LocalRemoteControlMode")
        L.scan(2)


# ====================================================================== prove CPH2
def t_remote_ok():
    print("CPH2 - batch remoto completo (start, run, stop)")
    L = Line()
    power_up(L)
    check("al primo scan il controllo batch e' abilitato", L["H.St_BatchEnabled"])
    check("modo Remote, Batch_Mode = 1", L["H.St_LocalRemoteControlMode"] and L["Batch_Mode"])
    check("Ready_For_Batch_Start = 1 (fuori batch, registri vuoti)", L["Ready_For_Batch_Start"] and L["BatchStatusCode"] == 20)
    L.scan()
    check("fuori batch il ciclo automatico e' inibito", L.s["BB.Automatic_CycleInhibition"])
    check("fuori batch il cambio formato e' libero", not L.s["BB.SizeChange_Inhibition"])
    L.write_pending()
    L.scan()
    check("con Pending scritti Ready_For_Batch_Start cade (spec. v1.1)", not L["Ready_For_Batch_Start"])
    L.bi("Load_Recipe_Data", True)
    L.scan(2)
    check("Load_Recipe_Data azzerato dalla macchina", not L["Load_Recipe_Data"])
    check("caricamento ricetta in corso (codice 30)", L["BatchStatusCode"] == 30, L["BatchStatusCode"])
    check("richiesto il formato 5 / pallet 4", L.newsize == (5, 4), getattr(L, "newsize", None))
    check("C2 + P1 -> selettore 3", L.s["OM_TeT_HMI_PB.iSelSerializationMode"] == 3)
    L.secs(4)
    check("Verify_Data = 1 a cambio formato finito", L["Batch_Recipe_Loaded_Verify_Data"] and L["BatchStatusCode"] == 40)
    check("Confirmation = Pending (dai dati reali di macchina)", all(L.pend(f) == L.conf(f) for f in L.fields),
          [(L.pend(f), L.conf(f)) for f in L.fields])
    n0 = L.counter_resets
    L.bi("Cmd_Start_Batch", True)
    L.scan(2)
    check("Batch_Status = 1, Verify_Data = 0, comando consumato",
          L["Batch_Status"] and not L["Batch_Recipe_Loaded_Verify_Data"] and not L["Cmd_Start_Batch"])
    check("contatori batch azzerati allo start (impulso)", L.counter_resets - n0 == 1, L.counter_resets - n0)
    check("in batch il ciclo automatico e' libero", not L.s["BB.Automatic_CycleInhibition"])
    check("in batch il cambio formato e' inibito", L.s["BB.SizeChange_Inhibition"])
    check("SCADA: batch attivo e Batch ID", L.s["IMA_SCADA_EM.Sts_Batch_Active"]
          and L.s["IMA_SCADA_EM.Sts_Batch_BatchID"]["DATA"] == "D123456A")
    L.s["OM_TeT_HMI_PB.iSelSerializationMode"] = 6
    L.scan()
    check("in batch il selettore di serializzazione torna al valore del batch", L.s["OM_TeT_HMI_PB.iSelSerializationMode"] == 3)
    L.hmi("Rq_LocalRemoteControlMode")
    L.scan()
    check("cambio Local/Remote rifiutato in batch (M012)", L["H.St_LocalRemoteControlMode"] and L.s["MSG[12]"])
    L.hmi("Rq_BatchEnabled")
    L.scan()
    check("disabilitazione batch rifiutata in batch", L["H.St_BatchEnabled"])
    L.secs(60)
    check("dopo 60 s in batch nessun allarme di timeout", not L.s["ALRM[512]"] and L["Batch_Status"])
    L.bi("Cmd_End_Batch", True)
    L.scan(2)
    check("End Batch con macchina piena: ignorato e annullato", L["Batch_Status"] and not L["Cmd_End_Batch"])
    check("Ready_For_Batch_Stop = 0 con macchina non vuota", not L["Ready_For_Batch_Stop"])
    L.empty(True)
    L.scan(2)
    check("macchina vuota: Ready_For_Batch_Stop = 1 (codice 60)", L["Ready_For_Batch_Stop"] and L["BatchStatusCode"] == 60)
    L.scan(20)
    check("nessuna oscillazione di Batch_Status / Ready_For_Batch_Stop", L["Batch_Status"] and L["Ready_For_Batch_Stop"])
    n0 = L.counter_resets
    L.bi("Cmd_End_Batch", True)
    L.scan(1)
    check("stop: Batch_Status = 0 subito", not L["Batch_Status"])
    check("stop: registri Pending / Confirmation / interni vuoti", L.regs_empty())
    check("stop: contatori azzerati", L.counter_resets - n0 == 1)
    check("Batch_Stop_Initiated alto", L["Batch_Stop_Initiated"] and L["BatchStatusCode"] == 70)
    L.secs(29.5)
    check("Batch_Stop_Initiated ancora alto a 29.5 s", L["Batch_Stop_Initiated"])
    L.secs(1)
    check("Batch_Stop_Initiated basso dopo 30 s, fuori batch", not L["Batch_Stop_Initiated"] and L["BatchStatusCode"] == 20)
    check("di nuovo Ready_For_Batch_Start", L["Ready_For_Batch_Start"])


def t_modes():
    print("CPH2 - modalita' di serializzazione: le 7 coppie ammesse")
    for m, c, p in [(0, 3, 5), (1, 1, 1), (2, 1, 3), (3, 2, 1), (4, 2, 3), (5, 3, 2), (6, 3, 4)]:
        L = Line()
        power_up(L)
        L.write_pending(Case_Serialization_Mode=str(c), Pallet_Serialization_Mode=str(p))
        L.bi("Load_Recipe_Data", True)
        L.secs(4)
        check("C%d/P%d -> selettore %d, Confirmation C%d/P%d dal Vision System" % (c, p, m, c, p),
              L.s["OM_TeT_HMI_PB.iSelSerializationMode"] == m and L["Batch_Recipe_Loaded_Verify_Data"]
              and L.conf("Case_Serialization_Mode") == str(c) and L.conf("Pallet_Serialization_Mode") == str(p),
              (L.s["OM_TeT_HMI_PB.iSelSerializationMode"], L.conf("Case_Serialization_Mode"), L.conf("Pallet_Serialization_Mode")))
    L = Line()
    power_up(L)
    L.mode_block = True             # il Vision System non accetta la modalita'
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.scan(2)
    L.secs(4)
    check("formato cambiato ma modalita' non accettata dal Vision System: niente Verify_Data",
          L.s["UM_HMI.Machine.St_iActualWorkingSize_Number"] == 5 and not L["Batch_Recipe_Loaded_Verify_Data"])
    L.secs(120)
    check("...e dopo il timeout di caricamento: A510, registri vuoti", L.s["ALRM[510]"] and L.regs_empty())


def t_timeout():
    print("CPH2 - Recipe Load Timeout (Cmd_Start_Batch non arriva)")
    L = Line()
    power_up(L)
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.secs(4)
    check("Verify_Data = 1", L["Batch_Recipe_Loaded_Verify_Data"])
    L.secs(14)
    check("a 14 s ancora in attesa", L["Batch_Recipe_Loaded_Verify_Data"] and not L.s["ALRM[512]"])
    L.secs(1.5)
    check("a 15 s: allarme A512, Verify_Data = 0, Batch_Status = 0",
          L.s["ALRM[512]"] and not L["Batch_Recipe_Loaded_Verify_Data"] and not L["Batch_Status"])
    check("registri vuotati, sequenza a riposo", L.regs_empty() and L["BatchStatusCode"] == 20)
    L.bi("Cmd_Start_Batch", True)
    L.scan(2)
    check("Cmd_Start_Batch in ritardo: ignorato e annullato", not L["Batch_Status"] and not L["Cmd_Start_Batch"])
    L.s["BB.Alarm_ResetRisingEdge"] = True
    L.scan()
    L.s["BB.Alarm_ResetRisingEdge"] = False
    L.scan()
    check("allarme resettabile", not L.s["ALRM[512]"])


def t_invalid():
    print("CPH2 - dati Pending non validi")
    for name, kw in [("formato '07' (non canonico)", dict(Recipe_Number="07")),
                     ("formato inesistente in archivio", dict(Recipe_Number="9")),
                     ("formato 64 fuori campo", dict(Recipe_Number="64")),
                     ("formato pallet inesistente", dict(Pallet_Recipe_Number="3")),
                     ("cartonatrice C4", dict(Case_Serialization_Mode="4")),
                     ("pallettizzatore P6", dict(Pallet_Serialization_Mode="6")),
                     ("coppia non prevista C1/P2", dict(Case_Serialization_Mode="1", Pallet_Serialization_Mode="2")),
                     ("coppia non prevista C2/P5", dict(Case_Serialization_Mode="2", Pallet_Serialization_Mode="5")),
                     ("modalita' cartonatrice vuota", dict(Case_Serialization_Mode="")),
                     ("modalita' pallettizzatore vuota", dict(Pallet_Serialization_Mode="")),
                     ("modalita' '02'", dict(Case_Serialization_Mode="02")),
                     ("Batch_ID vuoto", dict(Batch_ID="")),
                     ("testo nel numero", dict(Recipe_Number="5a"))]:
        L = Line()
        power_up(L)
        L.write_pending(**kw)
        L.bi("Load_Recipe_Data", True)
        L.scan(3)
        check(name + ": A510, Load annullato, nessun caricamento",
              L.s["ALRM[510]"] and not L["Load_Recipe_Data"] and L["BatchStatusCode"] in (10, 20) and getattr(L, "newsize", None) is None,
              (L.s["ALRM[510]"], L["BatchStatusCode"]))
    L = Line()
    power_up(L)
    L.s["PAL_diAuxProductNumber"] = 0
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.scan(3)
    check("nessun prodotto selezionato (PAL_diAuxProductNumber = 0): A510", L.s["ALRM[510]"])


def t_sizechange_fail():
    print("CPH2 - cambio formato fallito")
    L = Line()
    power_up(L)
    L.sc_fail = True
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.secs(4)
    check("A510, sequenza a riposo, registri vuoti, nessun Verify",
          L.s["ALRM[510]"] and L["BatchStatusCode"] == 20 and L.regs_empty() and not L["Batch_Recipe_Loaded_Verify_Data"])
    L = Line()
    power_up(L)
    L.write_pending()
    L.s["BB.Automatic_CycleActive"] = True
    L.bi("Load_Recipe_Data", True)
    L.scan(3)
    check("Load con ciclo automatico attivo: annullato, nessun caricamento", not L["Load_Recipe_Data"] and L["BatchStatusCode"] == 10)


def t_reboot():
    print("CPH2 - riavvio")
    L = Line()
    power_up(L)
    L.lms_start()
    check("in batch", L["Batch_Status"])
    L.scan(1, fs=True)
    L.scan(2)
    check("riavvio in batch (Remote): Equipment_Rebooted_InBatch = 1, batch mantenuto",
          L["Equipment_Rebooted_InBatch"] and L["Batch_Status"] and not L.regs_empty())
    L.bi("Equipment_Rebooted_InBatch", False)
    L.scan(3)
    check("il MES lo azzera e resta a 0", not L["Equipment_Rebooted_InBatch"])
    L = Line()
    power_up(L)
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.secs(1)
    L.scan(1, fs=True)
    L.scan(2)
    check("riavvio durante il caricamento: caricamento annullato e registri vuoti",
          L["BatchStatusCode"] in (10, 20) and L.regs_empty() and not L["Equipment_Rebooted_InBatch"])
    L = Line()
    power_up(L, remote=False)
    L.write_pending()
    L.hmi("Rq_LoadBatchFormat")
    L.secs(4)
    L.hmi("Rq_StartBatch")
    L.scan(3)
    L.scan(1, fs=True)
    L.scan(2)
    check("riavvio in batch Local: nessun Equipment_Rebooted_InBatch (solo Remote)", L["Batch_Status"] and not L["Equipment_Rebooted_InBatch"])
    check("il modo Local resta dopo il riavvio", not L["H.St_LocalRemoteControlMode"])


def t_local():
    print("CPH2 - modo Local")
    L = Line()
    power_up(L, remote=False)
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.scan(2)
    check("in Local il Load del LMS viene ignorato e annullato", not L["Load_Recipe_Data"] and L["BatchStatusCode"] in (10, 20))
    L.hmi("Rq_LoadBatchFormat")
    L.secs(4)
    check("Load da HMI: dati caricati, Verify", L["BatchStatusCode"] == 40)
    L.bi("Cmd_Start_Batch", True)
    L.scan(2)
    check("in Local il Cmd_Start_Batch del LMS e' ignorato", not L["Batch_Status"] and not L["Cmd_Start_Batch"])
    L.hmi("Rq_StartBatch")
    L.scan(3)
    check("Start da HMI: in batch", L["Batch_Status"])
    L.hmi("Rq_StopBatch")
    L.scan(2)
    check("Stop da HMI con macchina piena: rifiutato (M012)", L["Batch_Status"] and L.s["MSG[12]"])
    L.empty(True)
    L.scan(2)
    L.hmi("Rq_StopBatch")
    L.scan(2)
    check("Stop da HMI a macchina vuota: fuori batch", not L["Batch_Status"] and L["BatchStatusCode"] == 70)
    L2 = Line()
    power_up(L2)
    L2.write_pending()
    L2.s["MSG[12]"] = False
    L2.hmi("Rq_LoadBatchFormat")
    L2.scan(2)
    check("in Remote il Load da HMI e' rifiutato (M012)", L2.s["MSG[12]"] and L2["BatchStatusCode"] != 30)


def t_conditions():
    print("CPH2 - condizioni (historian, allarmi critici, EVC, IPC, controllo disabilitato)")
    L = Line()
    power_up(L)
    L.s["diPar_HistorianTimeout"] = 10000
    L.secs(11)
    check("heartbeat perso (HS fermo): allarme e Ready_For_Batch_Start = 0",
          L.s["CPK_historian.ALARM"] and not L["Ready_For_Batch_Start"])
    L.hmi("Rq_HistorianOfflineMode")
    L.scan(2)
    check("Historian Offline: Ready_For_Batch_Start = 1 e W061", L["Ready_For_Batch_Start"] and L.s["WRNG[61]"])
    L.lms_start()
    L.empty(True)
    L.scan(2)
    check("Offline: Ready_For_Batch_Stop con allarme historian", L["Ready_For_Batch_Stop"])
    L.bi("Cmd_End_Batch", True)
    L.scan(2)
    check("Offline: Batch_Stop_Initiated NON inviato", not L["Batch_Stop_Initiated"] and not L["Batch_Status"])
    L.scan(2)
    check("Offline: subito fuori batch", L["BatchStatusCode"] in (10, 20))
    L = Line()
    power_up(L)
    L.s["OM_Interface.xAlarmsClassAOrClassBActive"] = True
    L.scan(2)
    check("allarme critico attivo: Ready_For_Batch_Start = 0", not L["Ready_For_Batch_Start"])
    L.s["OM_Interface.xAlarmsClassAOrClassBActive"] = False
    L.scan(2)
    L.lms_start()
    L.empty(True)
    for flag in ("xAlarmsClassAOrClassBActive", "xAlarmsClassAOrClassBNotAck", "xEVCInProgress", "xIPCNotCollected"):
        L.s["OM_Interface." + flag] = True
        L.scan(2)
        check("%s: Ready_For_Batch_Stop = 0" % flag, not L["Ready_For_Batch_Stop"])
        L.s["OM_Interface." + flag] = False
        L.scan(2)
    check("tutti i flag a 0: Ready_For_Batch_Stop = 1", L["Ready_For_Batch_Stop"])
    for sig, v in (("OM_Interface.Pal_xRobot_HeadBusy", True), ("OM_TeT.OUT_Pal.xPalletCompletePending", True),
                   ("OM_ShiftCases_HMI.Pos_Robot.St_xCasePresence", True), ("BB.Automatic_CycleActive", True)):
        L.s[sig] = v
        L.scan(2)
        check("%s: macchina non vuota -> no stop" % sig, not L["Ready_For_Batch_Stop"])
        L.s[sig] = False
        L.scan(2)
    L = Line()
    power_up(L)
    L.hmi("Rq_BatchEnabled")
    L.scan(2)
    check("controllo batch disabilitato fuori batch: codice 0, automatico libero, W086",
          not L["H.St_BatchEnabled"] and L["BatchStatusCode"] == 0 and not L.s["BB.Automatic_CycleInhibition"] and L.s["WRNG[86]"])
    L.write_pending()
    L.bi("Load_Recipe_Data", True)
    L.scan(2)
    check("disabilitato: comandi LMS ignorati", not L["Load_Recipe_Data"] and L["BatchStatusCode"] == 0)
    L.scan(1, fs=True)
    L.scan(2)
    check("al riavvio con DB_Force.Bit[10] il controllo batch torna abilitato", L["H.St_BatchEnabled"])
    L.hmi("Rq_BatchEnabled")
    L.scan(2)
    L.s["DB_Force.Bit[10]"] = False
    L.scan(1, fs=True)
    L.scan(2)
    check("al riavvio senza DB_Force.Bit[10] resta disabilitato", not L["H.St_BatchEnabled"])


def t_heartbeat():
    print("CPH2 - heartbeat historian")
    L = Line()
    power_up(L)
    L.s["CPK_historian.HS"] = 11
    L.s["DateTime[5]"] = 42
    L.scan(2)
    check("Watchdog.IN = secondi, OUTIN = HS", L.s["CPK_historian.IN"] == 42 and L.s["CPK_historian.OUTIN"] == 11)
    L.secs(299)
    check("HS fermo 299 s: nessun allarme", not L.s["CPK_historian.ALARM"])
    L.secs(2)
    check("HS fermo 300 s: A511", L.s["CPK_historian.ALARM"] and L.s["ALRM[511]"])
    L.s["CPK_historian.HS"] = 12
    L.scan(3)
    check("HS cambia: allarme rientra", not L.s["CPK_historian.ALARM"] and not L.s["ALRM[511]"])


# ====================================================================== prove CRS
def t_crs():
    print("CRS - duplicato")
    L = Line(crs=True)
    power_up(L)
    check("CRS: Ready_For_Batch_Start", L["Ready_For_Batch_Start"])
    L.write_pending(Recipe_Number="7")
    L.bi("Load_Recipe_Data", True)
    L.secs(4)
    check("CRS: formato 7 caricato, Confirmation = Pending", L["Batch_Recipe_Loaded_Verify_Data"]
          and all(L.pend(f) == L.conf(f) for f in L.fields))
    L.bi("Cmd_Start_Batch", True)
    L.scan(2)
    check("CRS: in batch, contatori azzerati", L["Batch_Status"] and L.counter_resets == 1)
    L.scan(2)
    check("CRS: macchina non vuota -> no stop", not L["Ready_For_Batch_Stop"])
    L.empty(True)
    L.scan(2)
    L.bi("Cmd_End_Batch", True)
    L.scan(2)
    check("CRS: stop", not L["Batch_Status"] and L.regs_empty())
    L.s["CPK_historian.ALARM"] = True
    L.scan(2)
    check("CRS: allarme historian A304 e niente Ready_For_Batch_Start", L.s["ALRM_CRS[304]"] and not L["Ready_For_Batch_Start"])
    L = Line(crs=True)
    power_up(L)
    L.write_pending(Recipe_Number="4")
    L.bi("Load_Recipe_Data", True)
    L.scan(3)
    check("CRS: formato inesistente -> A302", L.s["ALRM_CRS[302]"])
    L = Line(crs=True)
    power_up(L)
    L.write_pending(Recipe_Number="5")
    L.bi("Load_Recipe_Data", True)
    L.secs(4)
    L.secs(16)
    check("CRS: timeout -> A303", L.s["ALRM_CRS[303]"] and L.regs_empty())


if __name__ == "__main__":
    for f in (t_remote_ok, t_modes, t_timeout, t_invalid, t_sizechange_fail, t_reboot, t_local, t_conditions, t_heartbeat, t_crs):
        f()
    print("\n%d prove fallite" % len(FAILS))
    for x in FAILS:
        print("  -", x)
