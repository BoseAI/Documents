# -*- coding: utf-8 -*-
"""Prova di integrazione: esegue le routine del programma CPH2_RP4_OM_TeT (Main_VisionSystem e sottoroutine) e del
programma CPH2_RP4_OM_TeT_FastInput (task 5 ms) dal progetto L5X generato, con un modello di macchina e SES sui tag."""
import sys

import contextlib
import io

from sim_l5x import Sim, new_string

with contextlib.redirect_stdout(io.StringIO()):
    from fix8539_pallet import SES_IO_IN

L5X = sys.argv[1] if len(sys.argv) > 1 else "../PLC_8539/_8539_PLC_V03_Visione.L5X"
FAIL = []
CASE_ALRM = list(range(450, 471)) + [480]
PAL_ALRM = list(range(471, 480)) + list(range(481, 489))


def ok(c, m):
    print(("  OK   " if c else "  FAIL ") + m)
    if not c:
        FAIL.append(m)


class Plant:
    def __init__(self, mode=1):
        s = self.s = Sim(L5X, programs=("CPH2_RP4_OM_TeT", "CPH2_RP4_OM_TeT_FastInput"))
        # valori di macchina che nel PLC vero arrivano da altri programmi / HMI
        for k, v in {"Timers.N[75].PRE": 100, "Timers.N[76].PRE": 3000, "Timers.N[78].PRE": 50, "SYS.N[54]": 3, "SYS.N[128]": 3,
                     "OM_TeT_HMI_PB.iSelSerializationMode": mode, "BB.Machine_Ready": True}.items():
            s[k] = v
        self.t = 0
        self.raw = {}
        self.trace = []
        self.events = []      # (t, funzione)
        self.hb_alive, self.hb_at = True, None

    def set_raw(self, n, v):
        """Segnale dal SES: sull'indirizzo di campo dello schema 4500 se cablato, il segnale arriva sul suo IN.TeT_*."""
        self.s[SES_IO_IN[n][0]] = v          # il segnale arriva sul suo IN.TeT_*

    def at(self, dt, fn):
        self.events.append((self.t + dt, fn))

    def run(self, ms, scan=10, watch=()):
        end = self.t + ms
        first = self.t == 0
        while self.t < end:
            self.t += 1
            for e in [e for e in self.events if e[0] <= self.t]:
                self.events.remove(e)
                e[1]()
            oem = self.s["PAL_OEM"]
            if self.hb_alive and oem["HB1_PLC"] != oem["HB2_PLC"]:
                self.hb_at = self.hb_at or self.t + 150
                if self.t >= self.hb_at:
                    oem["HB2_PLC"], self.hb_at = oem["HB1_PLC"], None
            if self.t % 5 == 0:
                self.s.dt = 5
                self.s.g.run(self.s.routines["Main"])          # task TeT_FastTask: Map_SES_Inputs + Stretch_SES_Inputs
            if self.t % scan == 0:
                self.s.dt = scan
                self.s["BB.FirstScan"] = first
                self.s.g.run(self.s.routines["Main_VisionSystem"])
                first = False
                for w in watch:
                    self.trace.append((self.t, w, bool(self.s[w])))

    def pulses(self, name):
        n, prev = 0, False
        for t, w, v in self.trace:
            if w == name:
                if v and not prev:
                    n += 1
                prev = v
        return n

    def alarms(self, idx):
        return [i for i in idx if self.s["ALRM[%d]" % i]]

    def reset(self):
        self.s["BB.Alarm_ResetRisingEdge"] = True
        self.run(10)
        self.s["BB.Alarm_ResetRisingEdge"] = False
        self.s["BB.Rq_EmergencyPhaseStop"] = False
        self.s["BB.Rq_EmergencyImmediateStop"] = False
        self.run(20)


print("== Modi (selettore 0..6)")
p = Plant(mode=0)
p.set_raw("xCaseLabelStationReady", True)
p.set_raw("xCamPalStationReady", True)
p.run(50)
exp = {0: (0, 0, 0, 0, 0), 1: (1, 1, 1, 1, 0), 2: (1, 1, 1, 0, 1), 3: (1, 0, 1, 1, 0), 4: (1, 0, 1, 0, 1), 5: (0, 0, 1, 0, 0),
       6: (0, 0, 1, 0, 1)}
for m, e in exp.items():
    p.s["OM_TeT_HMI_PB.iSelSerializationMode"] = m
    p.run(50)
    got = (p.s["CM_VisionSystem.xCamRowEnable"], p.s["CM_VisionSystem.xCamLabelEnable"], p.s["CM_VisionSystem.xCamPalEnable"],
           p.s["OM_TeT.OUT_Machine.xPalletLabelEnabled"], p.s["OM_TeT.OUT_Machine.xPalletIDEnabled"])
    ok(tuple(int(bool(x)) for x in got) == e, "modo %d: CIVS/CLVS/PIVS/etichetta pallet/Pallet ID = %s" % (m, got))
p.s["BB.Automatic_CycleActive"] = True
p.s["OM_TeT_HMI_PB.iSelSerializationMode"] = 1
p.run(50)
ok(p.s["OM_TeT.OUT_Machine.iActualWorkingMode"] == 6, "cambio modo ignorato con ciclo automatico attivo")
p.s["BB.Automatic_CycleActive"] = False
p.run(50)
ok(p.s["OM_TeT.OUT_Machine.iActualWorkingMode"] == 1 and p.s["OM_TeT.IN_CaseF.xRqClearCasepacker"]
   and p.s["OM_TeT.IN_Pal.xRqCleanPalletZone"], "cambio modo a macchina ferma: Clear Casepacker e Clear Pallet richiesti")
p.s["OM_TeT_HMI_PB.iSelSerializationMode"] = 9
p.run(50)
ok(p.s["ALRM[470]"] and not p.s["CM_VisionSystem.xCamRowEnable"], "modo 9: A470, visione disabilitata")

print("== Avvio: Clear Casepacker (par. 8.3.1)")
p = Plant(mode=1)
p.set_raw("xCaseLabelStationReady", True)
p.set_raw("xCamPalStationReady", True)
p.run(100, watch=["OM_TeT.Physical_Output.xClearCasePacker"])
ok(p.s["ALRM[469]"] and p.s["OM_TeT.IN_CaseF.xRqClearCasepacker"], "first scan: A469 e richiesta Clear Casepacker")
p.s["OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull"] = True
p.reset()
p.run(300, watch=["OM_TeT.Physical_Output.xClearCasePacker"])
ok(p.pulses("OM_TeT.Physical_Output.xClearCasePacker") == 0, "con cassa in riempimento il Clear Casepacker non parte")
p.s["OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull"] = False
p.run(50)
p.reset()
p.run(300, watch=["OM_TeT.Physical_Output.xClearCasePacker"])
ok(p.pulses("OM_TeT.Physical_Output.xClearCasePacker") == 1 and not p.s["ALRM[469]"], "macchina vuota + reset: Clear Casepacker inviato")
p.s["OM_TeT.IN_Pal.xRqCleanPalletZone"] = False

print("== Ciclo cassa completo con routine (2 strati, Ready to Pack, Case Passed, Print Data Transfer)")
W = ["OM_TeT.Physical_Output.xReadyToPackCase", "OM_TeT.Physical_Output.xCamRowTrigger", "OM_TeT.Physical_Output.xLayerConfirm",
     "OM_TeT.OUT_CaseP.xPos1CheckOK", "OM_TeT.OUT_CaseP.xPos1CheckNoOK", "OM_TeT.Physical_Output.xCaseLabelDownload",
     "OM_TeT.OUT_CaseF.xLifterDescentConsent", "OUT.K4500_02", "OUT.TeT_PRINT_DATATRANSF_TRIGGER"]
s = p.s
s["OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal"] = True
p.run(300, watch=W)
ok(s["OM_TeT.Physical_Output.xReadyToPackCase"], "Ready to Pack alto prima del primo strato")
p.set_raw("xCamInfeedPackingCase", True)
p.run(100, watch=W)
s["OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal"] = False
s["OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull"] = True
for layer in range(2):
    s["OM_TeT.IN_CaseF.xLastRow"] = layer == 1
    s["OM_TeT.IN_CaseF.xRqTriggerCamRow"] = True
    p.run(60, watch=W)
    p.at(200, lambda: (p.set_raw("xCamInfeedLayerDataValid", True), p.set_raw("xCamInfeedLayerPassed", True)))
    p.at(230, lambda: (p.set_raw("xCamInfeedLayerDataValid", False), p.set_raw("xCamInfeedLayerPassed", False)))
    p.run(600, watch=W)
    ok(s["OM_TeT.OUT_CaseF.xLifterDescentConsent"], "strato %d: consenso discesa elevatore dopo Layer Confirmed" % (layer + 1))
    s["OM_TeT.IN_CaseF.xRqTriggerCamRow"] = False
    p.run(100, watch=W)
ok(p.pulses("OM_TeT.Physical_Output.xCamRowTrigger") == 2 and p.pulses("OM_TeT.Physical_Output.xLayerConfirm") == 2,
   "2 trigger e 2 Layer Confirmed")
p.at(50, lambda: (p.set_raw("xCamInfeedCasePassed", True), p.set_raw("xCamInfeedPackingCase", False)))
p.at(90, lambda: p.set_raw("xCamInfeedCasePassed", False))
p.run(500, watch=W)
s["OM_TeT.IN_CaseF.xCaseFilled"] = True
p.run(50, watch=W)
ok(p.pulses("OM_TeT.OUT_CaseP.xPos1CheckOK") == 1 and p.pulses("OM_TeT.OUT_CaseP.xPos1CheckNoOK") == 0, "cassa buona alla raccolta esito")
s["OM_TeT.IN_CaseF.xCaseFilled"] = False
s["OM_ShiftCases_HMI.Pos1_Filling.St_xCaseFull"] = False
s["OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull"] = True
p.run(200, watch=W)
s["OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull"] = False       # cassa esce dalla chiusura
t_rtp = None
for _ in range(200):
    p.run(10, watch=W)
    if t_rtp is None and not s["OM_TeT.Physical_Output.xReadyToPackCase"]:
        t_rtp = p.t
p.run(1500, watch=W)
pdt = [t for t, w, v in p.trace if w == "OM_TeT.Physical_Output.xCaseLabelDownload" and v]
ok(t_rtp is not None and pdt and pdt[0] - t_rtp >= 1000, "Print Data Transfer %s ms dopo la caduta di Ready to Pack" % (
    (pdt[0] - t_rtp) if pdt and t_rtp else None))
ok(not p.alarms(CASE_ALRM) and not s["BB.Rq_EmergencyPhaseStop"], "nessun allarme cartonatrice nel ciclo: %s" % p.alarms(CASE_ALRM))
ok(p.pulses("OUT.K4500_02") == 2 and p.pulses("OUT.TeT_PRINT_DATATRANSF_TRIGGER") == 1,
   "uscite schema 4500: rele' K4500.02 (trigger CIVS) 2 impulsi, Print Data Transfer Trigger 1 impulso")

print("== Caduta di Packing a meta' cassa -> A480 + Clear Casepacker (par. 8.3.1.1)")
s["OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal"] = True
p.run(300)
p.set_raw("xCamInfeedPackingCase", True)
p.run(200)
s["OM_TeT.IN_CaseF.xPusherWaitingForPackingCaseSignal"] = False
p.set_raw("xCamInfeedPackingCase", False)
p.run(200)
ok(s["ALRM[480]"] and s["OM_TeT.IN_CaseF.xRqClearCasepacker"], "A480 e Clear Casepacker richiesto")
p.reset()
p.run(300, watch=["OM_TeT.Physical_Output.xClearCasePacker"])
ok(not s["ALRM[480]"] and not s["OM_TeT.IN_CaseF.xRqClearCasepacker"], "dopo reset a macchina vuota: allarme rientrato e clear inviato")

print("== Telecamera etichetta dalla routine (fotocellula B7101) + caduta Station Ready")
WL = ["OM_TeT.Physical_Output.xCamLabelTrigger", "OM_TeT.OUT_Outfeed.xPos4CheckOK", "OM_TeT.OUT_Outfeed.xPos4CheckNoOK"]
for k in ("OM_ShiftCases_HMI.Pos4_Outfeed.St_xCasePosition3_LabelAppOk", "OM_Interface.Outfeed_xCaseExitMotorEnable"):
    s[k] = True
s["IN.B7101_01"] = True
p.run(200, watch=WL)
s["IN.B7101_01"] = False
p.at(150, lambda: [p.set_raw(n, True) for n in ("xCamLabelDataValid", "xCamLabelPassFailResult", "xCamLabelSerializationDataFailure")])
p.at(180, lambda: [p.set_raw(n, False) for n in ("xCamLabelDataValid", "xCamLabelPassFailResult", "xCamLabelSerializationDataFailure")])
p.run(600, watch=WL)
ok(p.pulses("OM_TeT.Physical_Output.xCamLabelTrigger") == 1 and p.pulses("OM_TeT.OUT_Outfeed.xPos4CheckOK") == 1,
   "un trigger CLVS ed esito buono")
s["OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull"] = True
p.set_raw("xCaseLabelStationReady", False)
p.run(200)
ok(s["ALRM[458]"] and s["OM_TeT.IN_CaseF.xRqClearCasepacker"], "Station Ready basso con casse: A458 + Clear Casepacker")
p.set_raw("xCaseLabelStationReady", True)
s["OM_ShiftCases_HMI.Pos2_Closing.St_xCaseFull"] = False
p.run(100)
p.reset()
p.run(300)

print("== Pallettizzatore Modo 3 dalla routine (robot, PIVS, Pallet Complete, commissioning, RFID / Pallet ID)")
p = Plant(mode=2)                    # Cassa Modo 1 + Pallet Modo 3
s = p.s
for n in ("xCaseLabelStationReady", "xCamPalStationReady"):
    p.set_raw(n, True)
p.run(100)
p.reset()
p.run(300)
s["OM_TeT.IN_Pal.xRqCleanPalletZone"] and p.reset()
p.run(300)
ok(not s["OM_TeT.IN_Pal.xRqCleanPalletZone"], "Clear Pallet di avvio inviato a pallettizzatore vuoto")
WP = ["OM_TeT.Physical_Output.xPalletReady", "OM_TeT.Physical_Output.xCamPalTrigger", "OM_TeT.Physical_Output.xCasePicked",
      "OM_TeT.Physical_Output.xCaseOnPallet", "OM_TeT.Physical_Output.xCaseReleased", "OM_TeT.Physical_Output.xPalletComplete",
      "OM_Interface.xPalChange_RFID_RqBuildingCheckDetection", "OUT.K4500_04", "OUT.TeT_PICK_SET_QTY1", "OUT.TeT_PICK_SET_RELEASED",
      "OUT.TeT_PALLET_READY"]
# pallet vuoto in Pos4 -> RFID
s["OM_ShiftPalChange_HMI.Pos4_Palletizing.St_xPalletPresence"] = True
s["OM_Interface.PalOutfeed_xPalletBPresent"] = True
p.run(50, watch=WP)
ok(s["OM_Interface.xPalChange_RFID_RqBuildingCheckDetection"] and s["OM_Interface.PalOutfeed_xRobot_InhibAccessPalletB"],
   "pallet in Pos4: richiesta lettura RFID e robot inibito sul pallet")
s["OM_Interface.xPalChange_RFID_RqBuildingCheckDetection"] = False
s["PAL_OEM"]["Pallet_LC_LU1"] = new_string("123456789012")
s["OM_Interface.xPalChange_RFID_BuildingDetectedOK"] = True
p.run(10, watch=WP)
s["OM_Interface.xPalChange_RFID_BuildingDetectedOK"] = False
p.run(800, watch=WP)
ok(p.pulses("OM_TeT.Physical_Output.xPalletReady") == 1, "Pallet Ready inviato")
s["PAL_OEM"]["Pallet_LC_LU2"] = new_string("123456789012")
p.run(100, watch=WP)
ok(s["OM_ShiftPalChange_HMI.Pos4_Palletizing.St_xPalletRFIDGood"], "eco LU2 = LU1: Pallet ID buono")
# una cassa: prelievo, foto, deposito
s["OM_Interface.Pal_xProdRdy"] = True
p.run(50)
s["OM_TeT.IN_Pal.xRbtCasePicked"] = True
p.run(20)
s["OM_Interface.Pal_xProdRdy"] = False
p.run(200, watch=WP)
s["OM_TeT.IN_Pal.xRqTriggerCam1"] = True
p.at(300, lambda: (p.set_raw("xCamPalDataValid", True), p.set_raw("xCamPalPassFailResult", True)))
p.at(330, lambda: (p.set_raw("xCamPalDataValid", False), p.set_raw("xCamPalPassFailResult", False)))
p.run(600, watch=WP)
ok(s["OM_TeT.OUT_Pal.xPosProd1CheckOK"] and not s["OM_TeT.OUT_Pal.xPosProd1CheckNoOK"], "PIVS: esito buono per il robot")
s["OM_TeT.IN_Pal.xRqTriggerCam1"] = False
s["OM_TeT.IN_Pal.xCaseOnPallet"] = True
p.run(10, watch=WP)
s["OM_TeT.IN_Pal.xCaseOnPallet"] = False
s["OM_TeT.IN_Pal.xRbtCasePicked"] = False
s["UM_HMI.PalWorkData.St_iActualCasesPerLayer"] = 1
p.run(500, watch=WP)
ok(p.pulses("OM_TeT.Physical_Output.xCasePicked") == 1 and p.pulses("OM_TeT.Physical_Output.xCaseReleased") == 1,
   "Case Picked e Case Released (con Case On Pallet)")
ok(p.pulses("OUT.K4500_04") == 1 and p.pulses("OUT.TeT_PICK_SET_QTY1") == 1 and p.pulses("OUT.TeT_PICK_SET_RELEASED") == 1
   and p.pulses("OUT.TeT_PALLET_READY") == 1, "uscite schema 4500: K4500.04, Pick Set Qty1, Pick Set Released, Pallet Ready")
# pallet completo dal robot
s["OM_TeT.IN_Pal.xPalletComplete"] = True
s["OM_ShiftPalChange_HMI.Pos4_Palletizing.St_xPalletCompleteFull"] = True
p.run(400, watch=WP)
ok(p.pulses("OM_TeT.Physical_Output.xPalletComplete") == 1 and not s["OM_TeT.IN_Pal.xPalletComplete"],
   "Pallet Complete inviato e richiesta del robot consumata")
p.at(500, lambda: (p.set_raw("xCommPalDataValid", True), p.set_raw("xCommPalPassFailResult", True)))
p.at(540, lambda: (p.set_raw("xCommPalDataValid", False), p.set_raw("xCommPalPassFailResult", False)))
p.run(800, watch=WP)
ok(s["OM_ShiftPalChange_HMI.Pos4_Palletizing.St_xPalletGood"] and not s["OM_ShiftPalChange_HMI.Pos4_Palletizing.St_xPalletBad"],
   "commissioning PF alto: pallet in Pos4 marcato buono")
ok(not p.alarms(PAL_ALRM) and not s["BB.Rq_EmergencyPhaseStop"], "nessun allarme pallet: %s" % p.alarms(PAL_ALRM))

print("== Case Picked dopo l'ispezione: cassa KO e cassa senza Data Valid (par. 8.3, 8.5)")
def robot_case(dv, pf, end):
    p.trace.clear()
    s["OM_TeT.OUT_Pal.xPosProd1CheckOK"] = s["OM_TeT.OUT_Pal.xPosProd1CheckNoOK"] = False     # robot passo 0
    s["OM_Interface.Pal_xProdRdy"] = True
    p.run(50, watch=WP)
    s["OM_TeT.IN_Pal.xRbtCasePicked"] = True
    s["OM_Interface.Pal_xProdRdy"] = False
    p.run(300, watch=WP)
    picked_before = p.pulses("OM_TeT.Physical_Output.xCasePicked")
    s["OM_TeT.IN_Pal.xRqTriggerCam1"] = True
    if dv:
        p.at(300, lambda: (p.set_raw("xCamPalDataValid", True), p.set_raw("xCamPalPassFailResult", pf)))
        p.at(330, lambda: (p.set_raw("xCamPalDataValid", False), p.set_raw("xCamPalPassFailResult", False)))
    p.run(1600, watch=WP)
    s["OM_TeT.IN_Pal.xRqTriggerCam1"] = False
    s[end] = True                  # robot: deposito (impulso) o scarto (latch)
    p.run(10, watch=WP)
    if end == "OM_TeT.IN_Pal.xCaseOnPallet":
        s[end] = False
    s["OM_TeT.IN_Pal.xRbtCasePicked"] = False
    p.run(500, watch=WP)
    rel = [v for t, w, v in p.trace if w == "OM_TeT.Physical_Output.xCaseReleased"]
    on_at_rel = [x for (t, w, v), (t2, w2, x) in zip(
        [e for e in p.trace if e[1] == "OM_TeT.Physical_Output.xCaseReleased"],
        [e for e in p.trace if e[1] == "OM_TeT.Physical_Output.xCaseOnPallet"]) if v]
    return picked_before, p.pulses("OM_TeT.Physical_Output.xCasePicked"), p.pulses("OM_TeT.Physical_Output.xCaseReleased"), any(on_at_rel)
pb, pk, rl, onp = robot_case(True, True, "OM_TeT.IN_Pal.xCaseOnPallet")
ok(pb == 0 and pk == 1 and rl == 1 and onp, "cassa buona: Case Picked solo dopo l'esito, poi Released con On Pallet")
pb, pk, rl, onp = robot_case(True, False, "OM_TeT.IN_Pal.xCaseRejected")
ok(pb == 0 and pk == 1 and rl == 1 and not onp and s["OM_TeT.OUT_Pal.xPosProd1CheckNoOK"],
   "cassa KO: Case Picked dopo l'esito, poi Released senza On Pallet")
pb, pk, rl, onp = robot_case(False, False, "OM_TeT.IN_Pal.xCaseRejected")
ok(pk == 0 and rl == 0 and s["OM_TeT.OUT_Pal.xPosProd1CheckNoOK"] and s["WRNG[21]"],
   "Data Valid mancante: scarto + W021, nessun Case Picked / Released al SES")
p.reset()
p.run(100)

print("== Heartbeat: SES che non risponde")
p.hb_alive = False
p.run(4000)
ok(s["ALRM[478]"] and s["BB.Rq_EmergencyPhaseStop"], "eco HB2 assente: A478 + stop")
p.hb_alive = True
p.run(500)
p.reset()
p.run(3000)
ok(not s["ALRM[478]"], "SES di nuovo vivo + reset: allarme rientrato")

print("== Pulsanti HMI pallet")
s["BB.Automatic_CycleActive"] = True
s["xHMI_RqClearPallet"] = True
p.run(30)
ok(s["MSG[12]"] and not s["OM_TeT.IN_Pal.xRqCleanPalletZone"], "Clear Pallet con ciclo automatico: funzione non ammessa (MSG12)")
s["BB.Automatic_CycleActive"] = False
s["MSG[12]"] = False
s["xHMI_RqClearPallet"] = True
s["UM_HMI.PalWorkData.St_iActualCasesPerLayer"] = 3
p.run(30, watch=["OM_TeT.Physical_Output.xClearPallet"])
ok(s["ALRM[473]"], "Clear Pallet a macchina ferma: A473 (rimuovere pallet e casse)")
p.reset()
p.run(300, watch=["OM_TeT.Physical_Output.xClearPallet"])
ok(p.pulses("OM_TeT.Physical_Output.xClearPallet") == 0, "con casse sul pallet il Clear Pallet non parte")
s["UM_HMI.PalWorkData.St_iActualCasesPerLayer"] = 0
p.reset()
p.run(300, watch=["OM_TeT.Physical_Output.xClearPallet"])
ok(p.pulses("OM_TeT.Physical_Output.xClearPallet") == 1 and not s["ALRM[473]"], "pallet rimosso + reset: Clear Pallet inviato")

print("\n%d prove fallite" % len(FAIL))
