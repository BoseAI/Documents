# -*- coding: utf-8 -*-
"""Lista completa allarmi / messaggi / warning della 8539 (CPH2: ALRM, MSG, WRNG; CRS: ALRM_CRS, MSG_CRS, WRNG_CRS).

Confronta tre fonti: foglio 8539_SH.xlsm (testi HMI), commenti dei tag nel PLC, uso reale nel codice (scritture e letture),
e segnala le incongruenze. Uso:
    python alarm_list8539.py 8539_SH.xlsm progetto.L5X uscita.xlsx"""
import collections
import re
import sys
import xml.etree.ElementTree as ET

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

MACHINES = {"CPH2": {"A": "ALRM", "M": "MSG", "W": "WRNG", "sheet": "CPH2_ALRM_MSG_WRNG", "hmi": "Core_HMI"},
            "CRS": {"A": "ALRM_CRS", "M": "MSG_CRS", "W": "WRNG_CRS", "sheet": "CRS_ALRM_MSG_WRNG", "hmi": "Core_HMI_CRS"}}
KIND = {"A": "Allarme", "M": "Messaggio", "W": "Warning"}
SIZE = {"A": 1000, "M": 160, "W": 160}
WRITE_INSTR = {"OTE", "OTL", "OTU"}
ITALIAN = re.compile(r"\b(di|del|della|non|porta|cassa|casse|allarme|guasto|presenza|mancanza|pressione|ripari|riparo|"
                     r"aperto|aperta|chiuso|chiusa|errore|fotocellula|motore|nastro|posizione|scatola|sensore|vuoto|pieno|"
                     r"trasporto|ingresso|uscita|anomalia|attesa)\b", re.I)


def norm(t):
    t = (t or "").strip()
    t = re.sub(r"^[AMW]\d{3}\s*-\s*", "", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def body(t):
    return re.sub(r"^[AMW]\d{3}\s*-\s*", "", (t or "").strip()).strip()


# ------------------------------------------------------------------ fonti
def read_sheet(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for mac, cfg in MACHINES.items():
        d = {}
        for i, row in enumerate(wb[cfg["sheet"]].iter_rows(values_only=True)):
            t = row[3] if len(row) > 3 else None
            if isinstance(t, str):
                m = re.match(r"\s*([AMW])(\d{3})\s*-", t)
                if m:
                    d[(m.group(1), int(m.group(2)))] = dict(row=i + 1, text=t.strip(), present=(row[0] or ""),
                                                           tested=(row[1] or ""), hmi=(row[7] or ""))
        out[mac] = d
    return out


def read_comments(txt):
    out = {}
    for mac, cfg in MACHINES.items():
        for k in "AMW":
            tag = cfg[k]
            i = txt.index('<Tag Name="%s" ' % tag)
            b = txt[i:txt.index("</Tag>", i)]
            out[(mac, k)] = {int(m.group(1)): m.group(2).strip()
                             for m in re.finditer(r'<Comment Operand="\[(\d+)\]">\s*<!\[CDATA\[(.*?)\]\]>', b, re.S)}
    return out


def split_args(s):
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            d += 1
        elif ch in ")]":
            d -= 1
        if ch == "," and d == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out]


def read_uses(txt):
    """{(array, index): {'W': [luoghi], 'R': [luoghi], 'X': [luoghi rami disabilitati]}}"""
    c = ET.fromstring(txt.encode("utf-8")).find("Controller")
    arrays = {cfg[k] for cfg in MACHINES.values() for k in "AMW"}
    arr_re = "|".join(sorted(arrays, key=len, reverse=True))
    uses = collections.defaultdict(lambda: {"W": [], "R": [], "X": []})
    indirect = collections.defaultdict(set)
    global dcs
    dcs = collections.defaultdict(set)
    for p in c.find("Programs"):
        pn = p.get("Name")
        for r in p.find("Routines"):
            rn = r.get("Name")
            for g in r.iter("Rung"):
                t = (g.find("Text").text or "").strip()
                where = "%s/%s r%s" % (pn, rn, g.get("Number"))
                disabled = t.startswith("XIC(BB.AlwaysOFF)") or t.startswith("XIC(BB_CRS.AlwaysOFF)")
                for m in re.finditer(r"\b([A-Za-z_]\w*)\(", t):
                    j, d = m.end(), 1
                    while d and j < len(t):
                        d += (t[j] == "(") - (t[j] == ")")
                        j += 1
                    ins, args = m.group(1), split_args(t[m.end():j - 1])
                    for k, a in enumerate(args):
                        mm = re.fullmatch(r"(%s)\[(\d+)\]" % arr_re, a)
                        if not mm:
                            mi = re.fullmatch(r"(%s)\[([^\]]+)\]" % arr_re, a)
                            if mi:
                                indirect[mi.group(1)].add(where)
                            continue
                        key = (mm.group(1), int(mm.group(2)))
                        if ins in ("COP", "CPS", "FLL") and k == 1:
                            n = int(args[2]) if re.fullmatch(r"\d+", args[2]) else 1
                            for x in range(n):
                                uses[(key[0], key[1] + x)]["X" if disabled else "W"].append(where + " " + ins)
                        elif ins in WRITE_INSTR or (ins not in ("XIC", "XIO", "COP", "CPS", "MOVE", "EQ", "NE") and k > 0):
                            uses[key]["X" if disabled else "W"].append(where + " " + ins)
                            for dm in re.finditer(r"sDCS(?:_CRS)?\.(\w+)\.", t):
                                dcs[key].add(dm.group(1))
                        else:
                            uses[key]["R"].append(where + " " + ins)
            lines = [(i, l.text or "") for i, l in enumerate(r.iter("Line"))]
            if lines:
                src = "\n".join(t for _, t in lines)
                src = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
                for i, line in enumerate(src.split("\n")):
                    line = re.sub(r"//.*", "", line)
                    line = re.sub(r"\(\*.*?\*\)", "", line)
                    where = "%s/%s riga %d (ST)" % (pn, rn, i + 1)
                    for mm in re.finditer(r"\b(%s)\[(\d+)\](\s*:=)?" % arr_re, line):
                        uses[(mm.group(1), int(mm.group(2)))]["W" if mm.group(3) else "R"].append(where)
                    for mi in re.finditer(r"\b(%s)\[([^\]\d][^\]]*)\]" % arr_re, line):
                        indirect[mi.group(1)].add(where)
    return uses, indirect


# ------------------------------------------------------------------ analisi
def analyse(sheet_path, l5x_path):
    txt = open(l5x_path, encoding="utf-8-sig").read()
    sheet = read_sheet(sheet_path)
    com = read_comments(txt)
    uses, indirect = read_uses(txt)
    rows, anomalies = {}, []

    def flag(mac, k, n, cat, sev, msg):
        anomalies.append(dict(mac=mac, kind=KIND[k], code="%s%03d" % (k, n), cat=cat, sev=sev, msg=msg))
        return cat

    for mac, cfg in MACHINES.items():
        for k in "AMW":
            arr = cfg[k]
            lst = []
            used_texts = collections.defaultdict(list)
            for n in range(SIZE[k]):
                if k == "A" and n == 0:
                    continue
                s = sheet[mac].get((k, n))
                st = s["text"] if s else ""
                pc = com[(mac, k)].get(n, "")
                u = uses.get((arr, n), {"W": [], "R": [], "X": []})
                w, r_, x = u["W"], u["R"], u["X"]
                notes = []
                if not (st or pc or w or r_ or x):
                    continue
                sb, pb = body(st), body(pc)
                written = bool(w)
                spare = re.search(r"spare|reserved|riserva", sb + " " + pb, re.I)
                if written and not sb:
                    notes.append(flag(mac, k, n, "Usato senza testo HMI", "ALTA",
                                      "Scritto nel codice (%s) ma nel foglio 8539_SH il testo e' vuoto: sul pannello non compare nulla"
                                      % w[0]))
                if written and spare and sb:
                    notes.append(flag(mac, k, n, "Usato ma testo 'Spare'", "ALTA",
                                      "Scritto nel codice (%s) ma il testo e' '%s'" % (w[0], sb or pb)))
                if sb and pb and norm(st) != norm(pc):
                    notes.append(flag(mac, k, n, "Testo foglio diverso dal PLC", "MEDIA" if written else "BASSA",
                                      "Foglio: '%s' | PLC: '%s'" % (sb, pb)))
                if written and not sb and not pb:
                    pass
                elif written and pb == "" and sb:
                    notes.append(flag(mac, k, n, "Commento PLC vuoto", "BASSA", "Testo solo nel foglio: '%s'" % sb))
                if pc and not re.match(r"%s%03d-" % (k, n), pc):
                    notes.append(flag(mac, k, n, "Numero nel commento PLC errato", "MEDIA",
                                      "Il commento di %s[%d] inizia con '%s'" % (arr, n, pc[:5])))
                if r_ and not written and not x:
                    notes.append(flag(mac, k, n, "Letto ma mai scritto", "MEDIA",
                                      "Usato come condizione (%s) ma nessuna logica lo attiva" % r_[0]))
                if x and not written:
                    notes.append(flag(mac, k, n, "Solo in rung disabilitati", "BASSA",
                                      "Scritto solo in rung con XIC(AlwaysOFF): %s" % x[0]))
                if (sb and not written and not x and not spare and not r_):
                    notes.append("Testo presente ma non usato nel codice")
                if sb and ITALIAN.search(sb):
                    notes.append(flag(mac, k, n, "Testo in italiano", "MEDIA" if written else "BASSA", "'%s'" % sb))
                if sb and re.search(r"\s{2,}|\$Q|\$N|\?\?", sb):
                    notes.append(flag(mac, k, n, "Testo da sistemare", "BASSA",
                                      "Spazi doppi o caratteri speciali ($Q = virgolette): '%s'" % sb))
                # programma dell'altra macchina che usa questo indice
                other = [p for p in w + r_ if (mac == "CPH2") == p.startswith("CRS_")]
                if other:
                    notes.append(flag(mac, k, n, "Usato dall'altra macchina", "ALTA",
                                      "%s[%d] e' di %s ma lo usa %s: probabilmente doveva essere %s"
                                      % (arr, n, mac, other[0], MACHINES["CRS" if mac == "CPH2" else "CPH2"][k] + "[%d]" % n)))
                inst = dcs.get((arr, n), set())
                mt = re.search(r"\((\w+?)_\d+\)", sb or pb)
                if inst and mt and not any(i.upper() == mt.group(1).upper() or i.upper().startswith(mt.group(1).upper() + "_")
                                           for i in inst):
                    notes.append(flag(mac, k, n, "Testo DCS non corrisponde", "ALTA",
                                      "Il rung controlla sDCS.%s ma il testo dice '%s'" % ("/".join(sorted(inst)), sb or pb)))
                progs = sorted({re.sub(r"/.*", "", p) for p in w})
                if len(progs) > 1 and not (k == "M" and n == 12):
                    notes.append(flag(mac, k, n, "Scritto da piu' programmi", "MEDIA",
                                      "Scritto da: %s" % ", ".join(progs)))
                if mac == "CRS" and written and re.search(r"pallet|robot|palletiz|case packer|casepacker|labell?er|vision",
                                                         sb, re.I) and not re.search(r"batch|historian", sb, re.I):
                    notes.append(flag(mac, k, n, "Testo non da CRS", "MEDIA",
                                      "Usato nel CRS ma il testo parla di un'altra macchina: '%s'" % sb))
                # presente / testato
                if s and s["present"] and not written and not x:
                    notes.append(flag(mac, k, n, "Segnato presente ma non usato", "BASSA",
                                      "Colonna 'Presente' = '%s' ma nessuna logica lo attiva" % s["present"]))
                if s and written and not s["present"]:
                    notes.append(flag(mac, k, n, "Usato ma non segnato presente", "BASSA",
                                      "Colonna 'Presente' vuota"))
                # collegamento HMI
                if written and s:
                    exp_root = "[clogix]%s.Interface." % cfg["hmi"]
                    h = s["hmi"]
                    if k == "A":
                        exp = "%siFaultDisplayed[%d].%d" % (exp_root, n // 16, n % 16)
                    else:
                        exp = "%si%sDisplayed[%d]" % (exp_root, "Message" if k == "M" else "Warning", n)
                    if not h:
                        notes.append(flag(mac, k, n, "Nessun tag HMI", "ALTA",
                                          "Nel foglio manca il tag Rockwell: sul pannello non compare"))
                    elif not h.endswith(exp):
                        notes.append(flag(mac, k, n, "Tag HMI diverso dall'atteso", "MEDIA",
                                          "Foglio: %s | atteso: ...%s" % (h, exp)))
                if written and sb:
                    used_texts[norm(st)].append(n)
                lst.append(dict(n=n, code="%s%03d" % (k, n), sheet=sb, sheet_row=s["row"] if s else "", plc=pb,
                                present=(s or {}).get("present", ""), written=w, read=r_, disabled=x,
                                notes="; ".join(dict.fromkeys(notes))))
            for t, ns in used_texts.items():
                if len(ns) > 1:
                    for n in ns:
                        flag(mac, k, n, "Stesso testo su piu' indici", "MEDIA",
                             "'%s' usato anche su %s" % (t, ", ".join("%s%03d" % (k, x) for x in ns if x != n)))
                        for row in lst:
                            if row["n"] == n:
                                row["notes"] = (row["notes"] + "; " if row["notes"] else "") + "Stesso testo su piu' indici"
            rows[(mac, k)] = lst
    return rows, anomalies, indirect


# ------------------------------------------------------------------ Excel
BLUE = PatternFill("solid", fgColor="1F4E79")
SEV_FILL = {"ALTA": PatternFill("solid", fgColor="FBEAEA"), "MEDIA": PatternFill("solid", fgColor="FFF4D6"),
            "BASSA": PatternFill("solid", fgColor="EAF1F8")}


def header(ws, cols):
    for i, (name, width) in enumerate(cols, 1):
        c = ws.cell(row=1, column=i, value=name)
        c.fill, c.font = BLUE, Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s1" % get_column_letter(len(cols))


def write_xlsx(rows, anomalies, indirect, out):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Riepilogo"
    header(ws, [("Macchina", 10), ("Tipo", 12), ("Voci con testo o uso", 20), ("Usati nel codice", 16),
                ("Anomalie ALTA", 14), ("Anomalie MEDIA", 15), ("Anomalie BASSA", 15)])
    cnt = collections.Counter((a["mac"], a["kind"], a["sev"]) for a in anomalies)
    r = 2
    for (mac, k), lst in rows.items():
        vals = [mac, KIND[k], len(lst), sum(1 for x in lst if x["written"]),
                cnt[(mac, KIND[k], "ALTA")], cnt[(mac, KIND[k], "MEDIA")], cnt[(mac, KIND[k], "BASSA")]]
        for i, v in enumerate(vals, 1):
            ws.cell(row=r, column=i, value=v)
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Fonti: foglio 8539_SH.xlsm (testi HMI, colonna INGLESE), commenti dei tag ALRM/MSG/WRNG nel PLC, "
                                   "uso nel codice (scritture OTE/OTL/OTU, ST :=, COP/FLL, AOI; letture XIC/XIO).").font = Font(italic=True)
    r += 1
    for arr, wh in sorted(indirect.items()):
        ws.cell(row=r, column=1, value="Uso con indice variabile di %s (gestione HMI / storico, non verificabile riga per riga): %s"
                % (arr, "; ".join(sorted(wh)[:6]) + (" ..." if len(wh) > 6 else ""))).font = Font(italic=True, color="666666")
        r += 1

    wa = wb.create_sheet("Anomalie")
    header(wa, [("Gravita'", 9), ("Macchina", 9), ("Tipo", 11), ("Codice", 8), ("Categoria", 30), ("Dettaglio", 120)])
    order = {"ALTA": 0, "MEDIA": 1, "BASSA": 2}
    for i, a in enumerate(sorted(anomalies, key=lambda a: (order[a["sev"]], a["mac"], a["code"])), 2):
        for j, v in enumerate([a["sev"], a["mac"], a["kind"], a["code"], a["cat"], a["msg"]], 1):
            c = wa.cell(row=i, column=j, value=v)
            c.fill = SEV_FILL[a["sev"]]
            c.alignment = Alignment(vertical="top", wrap_text=(j == 6))

    wu = wb.create_sheet("Da_aggiornare_nel_foglio_SH")
    header(wu, [("Macchina", 9), ("Foglio SH", 22), ("Riga", 6), ("Codice", 8), ("Testo attuale nel foglio", 50),
                ("Testo proposto (da copiare in colonna INGLESE)", 70), ("Motivo", 40)])
    rr = 2
    for (mac, k), lst in rows.items():
        for x in lst:
            if not x["written"]:
                continue
            spare = re.search(r"spare|reserved", x["sheet"], re.I)
            why, prop = None, None
            if not x["sheet"] or spare:
                why = "usato nel codice, testo vuoto/Spare nel foglio"
                prop = "%s-%s" % (x["code"], x["plc"]) if x["plc"] and not re.search(r"spare", x["plc"], re.I) else "DA SCRIVERE (manca anche nel PLC)"
            elif x["plc"] and norm(x["sheet"]) != norm(x["plc"]) and any(
                    a["code"] == x["code"] and a["mac"] == mac and a["cat"] in ("Testo foglio diverso dal PLC",) and a["sev"] == "MEDIA"
                    for a in anomalies):
                why, prop = "testo del foglio diverso dal commento PLC (verificare quale e' giusto)", "%s-%s" % (x["code"], x["plc"])
            if why:
                for j, v in enumerate([mac, MACHINES[mac]["sheet"], x["sheet_row"], x["code"], x["sheet"], prop, why], 1):
                    wu.cell(row=rr, column=j, value=v).alignment = Alignment(vertical="top", wrap_text=j in (5, 6, 7))
                rr += 1

    for (mac, k), lst in rows.items():
        w = wb.create_sheet("%s_%s" % (mac, MACHINES[mac][k]))
        header(w, [("Codice", 8), ("Testo foglio 8539_SH", 55), ("Riga foglio", 8), ("Commento PLC", 55), ("Presente", 8),
                   ("Scritto in", 60), ("Letto in", 45), ("Note / anomalie", 60)])
        for i, x in enumerate(lst, 2):
            vals = [x["code"], x["sheet"], x["sheet_row"], x["plc"], x["present"],
                    "\n".join(x["written"] + ["(disabilitato) " + d for d in x["disabled"]]), "\n".join(x["read"][:5]), x["notes"]]
            for j, v in enumerate(vals, 1):
                c = w.cell(row=i, column=j, value=v)
                c.alignment = Alignment(vertical="top", wrap_text=j in (2, 4, 6, 7, 8))
            sev = [a["sev"] for a in anomalies if a["mac"] == mac and a["code"] == x["code"]]
            if sev:
                f = SEV_FILL[min(sev, key=lambda s: order[s])]
                for j in (1, 8):
                    w.cell(row=i, column=j).fill = f
    wb.save(out)


if __name__ == "__main__":
    rows, anomalies, indirect = analyse(sys.argv[1], sys.argv[2])
    write_xlsx(rows, anomalies, indirect, sys.argv[3])
    c = collections.Counter((a["mac"], a["sev"], a["cat"]) for a in anomalies)
    for k, v in sorted(c.items()):
        print(k, v)
    print("scritto", sys.argv[3])
