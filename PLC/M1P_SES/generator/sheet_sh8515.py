# -*- coding: utf-8 -*-
"""Aggiorna il foglio 8515_SH (stesso file, stessa formattazione, macro comprese) dal PLC 8515:
- colonna D (INGLESE) = commento del tag nel PLC (ALRM / MSG / WRNG);
- colonna A (Presente) = 'v' se l'allarme / messaggio / warning e' attivato da una logica che viene eseguita
  (programma schedulato, routine richiamata, nessuna condizione sempre falsa: AlwaysOFF, opzioni di
  configurazione spente, AFI).
Il PLC non viene modificato. Uso: python sheet_sh8515.py 8515_SH.xlsm progetto.L5X uscita.xlsm"""
import collections
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

import openpyxl

from sheet_sh8539 import analyse_code, set_cell

ARR = {"A": "ALRM", "M": "MSG", "W": "WRNG"}
HMI = {"A": r"iFaultDisplayed\[(\d+)\]\.(\d+)", "M": r"iMessageDisplayed\[(\d+)\]", "W": r"iWarningDisplayed\[(\d+)\]"}
SHEET = "ALRM_MSG_WRNG"
SHEET_XML = "xl/worksheets/sheet1.xml"


def read_comments(txt):
    out = {}
    for k, tag in ARR.items():
        i = txt.index('<Tag Name="%s" ' % tag)
        b = txt[i:txt.index("</Tag>", i)]
        out[k] = {int(m.group(1)): m.group(2).strip()
                  for m in re.finditer(r'<Comment Operand="\[(\d+)\]">\s*<!\[CDATA\[(.*?)\]\]>', b, re.S)}
    return out


def read_sheet(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[SHEET]
    rows = {}
    anomalies = []
    for i, r in enumerate(ws.iter_rows(min_row=1, values_only=True), 1):
        d = str(r[3] or "").strip()
        h = str(r[7] or "").strip() if len(r) > 7 else ""
        m = re.match(r"([AMW])(\d{3})\b", d)
        if not m:
            continue
        k, n = m.group(1), int(m.group(2))
        hm = re.search(HMI[k], h)
        if hm:
            nh = int(hm.group(1)) * 16 + int(hm.group(2)) if k == "A" else int(hm.group(1))
            if nh != n:
                anomalies.append("riga %d: %s%03d ma l'indirizzo Rockwell punta a %s (= %s%03d)" % (i, k, n, hm.group(0), k, nh))
        if (k, n) in rows:
            if hm and (k, nh) not in rows:
                anomalies.append("riga %d: %s%03d ripetuto (gia' alla riga %d), usato l'indirizzo Rockwell -> %s%03d"
                                 % (i, k, n, rows[(k, n)]["row"], k, nh))
                n = nh
            else:
                anomalies.append("riga %d: %s%03d ripetuto (gia' alla riga %d) - saltato" % (i, k, n, rows[(k, n)]["row"]))
                continue
        rows[(k, n)] = {"row": i, "text": d, "present": str(r[0] or "")}
    return rows, anomalies


def body(t):
    return re.sub(r"^[AMW]\d{3}\s*-\s*", "", (t or "").strip()).strip()


def plc_text(t):
    """Commento PLC -> testo del foglio: niente codice davanti, a capo = $N, virgolette = $Q, apostrofo = $'."""
    t = re.sub(r"^\s*(MSG|[AMW])\s*\d+\s*-?\s*", "", t or "").strip()
    t = re.sub(r"\r?\n", "$N", t)
    return t.replace('"', "$Q").replace("'", "$'")


def same(a, b):
    """Stesso testo a meno di a capo, spazi, maiuscole e modo di scrivere apici/virgolette."""
    f = lambda t: re.sub(r"\s+", " ", t.replace("$N", " ").replace("$Q", '"').replace("$'", "'")).strip().lower()
    return f(a) == f(b)


def build(sheet_path, l5x_path, out_path):
    txt = open(l5x_path, encoding="utf-8-sig").read()
    root = ET.fromstring(txt.encode("utf-8"))
    sheet, report_sheet = read_sheet(sheet_path)
    com = read_comments(txt)
    writes = analyse_code(root, set(ARR.values()))

    z = zipfile.ZipFile(sheet_path)
    ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    sst = [re.sub(r"<[^>]+>", "", si) for si in re.findall(r"<si>(.*?)</si>", ss, re.S)]
    v_idx = sst.index("v")
    x = z.read(SHEET_XML).decode("utf-8")
    report = collections.defaultdict(list)
    report["indirizzo Rockwell (colonna H) o codice incoerente nel foglio - non toccato"] = report_sheet
    for (k, n), s in sorted(sheet.items(), key=lambda i: i[1]["row"]):
        row = s["row"]
        code = "%s%03d" % (k, n)
        pc = com[k].get(n, "")
        pb = plc_text(pc)
        sb = body(s["text"])
        w = writes.get((ARR[k], n), [])
        active = [p for p, why in w if not why]
        blocked = [(p, why) for p, why in w if why]
        # --- colonna D
        if pb and same(pb, sb):
            text = s["text"]
        elif pb:
            text = "%s-%s" % (code, pb)
        elif w and sb:
            text = s["text"]
            report["usato nel PLC ma senza commento (lasciato il testo del foglio)"].append(
                "%s '%s' - %s" % (code, sb, w[0][0]))
        else:
            text = s["text"] if re.search(r"spare", sb, re.I) else "%s-" % code
        if text != s["text"]:
            st = re.search(r'<c r="D%d" s="(\d+)"' % row, x)
            cell = '<c r="D%d" s="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (
                row, st.group(1) if st else "2", escape(text))
            x = set_cell(x, "D%d" % row, cell)
            report["_testi cambiati"].append(code)
            if sb and pb and not re.search(r"spare", sb, re.I) and sb.lower() != pb.lower():
                report["_dettaglio testi"].append("%s: '%s' -> '%s'" % (code, sb, pb))
        # --- colonna A
        present = bool(active)
        was = s["present"].strip().lower() == "v"
        sa = re.search(r'<c r="A%d" s="(\d+)"' % row, x)
        sa = sa.group(1) if sa else "6"
        if present != was:
            cell = ('<c r="A%d" s="%s" t="s"><v>%d</v></c>' % (row, sa, v_idx)) if present else ('<c r="A%d" s="%s"/>' % (row, sa))
            x = set_cell(x, "A%d" % row, cell)
            report["_presente " + ("messo" if present else "tolto")].append(code)
        if blocked and not active:
            report["scritto nel codice ma non puo' mai comparire"].append(
                "%s '%s': %s" % (code, pb or sb, "; ".join("%s (%s)" % (p, why) for p, why in blocked[:3])))
        if present and not pb and not sb:
            report["presente ma senza testo (ne' PLC ne' foglio)"].append("%s - %s" % (code, active[0]))
        if present and re.search(r"spare", pb or sb, re.I):
            report["presente ma con testo 'Spare'"].append("%s '%s' - %s" % (code, pb or sb, active[0]))
    # allarmi usati nel PLC ma assenti dal foglio
    for (arr, n), w in writes.items():
        k = [a for a, v in ARR.items() if v == arr][0]
        if (k, n) not in sheet and any(not why for _, why in w):
            report["usato nel PLC ma senza riga nel foglio"].append("%s%03d '%s' - %s" % (k, n, com[k].get(n, ""), w[0][0]))
    tmp = tempfile.mktemp(suffix=".xlsm")
    with zipfile.ZipFile(tmp, "w") as zo:
        for item in z.infolist():
            data = z.read(item.filename)
            if item.filename == SHEET_XML:
                data = x.encode("utf-8")
            zo.writestr(item, data, compress_type=item.compress_type)
    shutil.move(tmp, out_path)
    return report


if __name__ == "__main__":
    rep = build(sys.argv[1], sys.argv[2], sys.argv[3])
    for k in sorted(rep):
        v = rep[k]
        if k.startswith("_") and k != "_dettaglio testi":
            print(k, len(v))
        else:
            print("\n== %s (%d)" % (k, len(v)))
            print("\n".join(v))
