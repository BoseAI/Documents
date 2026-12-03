# -*- coding: utf-8 -*-
"""Aggiorna il foglio 8539_SH.xlsm (stesso file, stessa formattazione, macro comprese) dal PLC:
- colonna D (INGLESE) = commento del tag nel PLC (ALRM/MSG/WRNG per CPH2, ALRM_CRS/MSG_CRS/WRNG_CRS per il CRS);
- colonna A (Presente) = 'v' se l'allarme / messaggio / warning e' attivato da una logica che viene eseguita
  (programma schedulato e abilitato, routine richiamata, nessuna condizione sempre falsa sul rung: AlwaysOFF,
  opzioni di configurazione spente, AFI).
Il PLC non viene modificato. Uso: python sheet_sh8539.py 8539_SH.xlsm progetto.L5X uscita.xlsm"""
import collections
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

import alarm_list8539 as A
from sim_ladder import tokenize, parse

CONFIG_ROOTS = ("UM_Config", "UM_Config_CRS", "OM_Config_HMI", "OM_Config_HMI_CRS")
SHEET_XML = {"CRS": "xl/worksheets/sheet1.xml", "CPH2": "xl/worksheets/sheet4.xml"}   # da workbook.xml.rels


# ------------------------------------------------------------------ valori dei tag di configurazione
class Values:
    def __init__(self, root):
        self.tags = {t.get("Name"): t for t in root.find("Controller").find("Tags")}
        self.cache = {}

    def get(self, path):
        if path in self.cache:
            return self.cache[path]
        parts = path.split(".")
        t = self.tags.get(parts[0])
        val = None
        if t is not None:
            for d in t.findall("Data"):
                if d.get("Format") != "Decorated":
                    continue
                node = d[0] if len(d) else None
                for p in parts[1:]:
                    nxt = None
                    for ch in (node if node is not None else []):
                        if ch.get("Name") == p:
                            nxt = ch
                            break
                    node = nxt          # StructureMember: i membri sono figli diretti
                    if node is None:
                        break
                if node is not None and node.get("Value") is not None:
                    try:
                        val = int(float(node.get("Value")))
                    except ValueError:
                        val = None
        self.cache[path] = val
        return val


def false_reason(ins, ops, vals):
    """Motivo per cui l'istruzione d'ingresso e' sempre falsa, o None."""
    if ins == "AFI":
        return "AFI()"
    if ins not in ("XIC", "XIO") or not ops:
        return None
    op = ops[0]
    if "AlwaysOFF" in op and ins == "XIC":
        return "XIC(%s)" % op
    if "AlwaysON" in op and ins == "XIO":
        return "XIO(%s)" % op
    if op.split(".")[0] in CONFIG_ROOTS:
        v = vals.get(op)
        if v is not None and ((ins == "XIC" and v == 0) or (ins == "XIO" and v == 1)):
            return "%s(%s) con %s = %d" % (ins, op, op, v)
    return None


def paths_to(series, pred, before=()):
    """Per ogni istruzione che soddisfa pred: (istruzione, istruzioni sul percorso prima di lei)."""
    out, acc = [], list(before)
    for el in series:
        if el[0] == "B":
            for leg in el[1]:
                out += paths_to(leg, pred, acc)
            # dopo il ramo: le condizioni dei rami restano in parallelo, non le aggiungo
        else:
            if pred(el):
                out.append((el, list(acc)))
            acc.append(el)
    return out


# ------------------------------------------------------------------ analisi del codice
def analyse_code(root, arrays):
    vals = Values(root)
    c = root.find("Controller")
    scheduled = {s.get("Name") for t in c.find("Tasks") for s in t.iter("ScheduledProgram")}
    arr_re = "|".join(sorted(arrays, key=len, reverse=True))
    writes = collections.defaultdict(list)       # (array, n) -> [(luogo, motivo blocco o None)]
    for p in c.find("Programs"):
        pn = p.get("Name")
        routines = {r.get("Name"): r for r in p.find("Routines")}
        prog_block = None
        if pn not in scheduled:
            prog_block = "programma non schedulato in nessun task"
        elif p.get("Disabled") == "true":
            prog_block = "programma disabilitato"
        # routine raggiungibili e motivo
        reach = {p.get("MainRoutineName"): None} if p.get("MainRoutineName") in routines else {}
        todo = list(reach)
        parsed = {}
        while todo:
            rn = todo.pop()
            r = routines[rn]
            for g in r.iter("Rung"):
                t = (g.find("Text").text or "").strip()
                if "JSR(" not in t:
                    continue
                try:
                    s, _ = parse(tokenize(t))
                except Exception:
                    continue
                for el, path in paths_to(s, lambda e: e[1] == "JSR"):
                    tgt = el[2][0]
                    why = next((false_reason(i[1], i[2], vals) for i in path if false_reason(i[1], i[2], vals)), None)
                    if tgt in routines and (tgt not in reach or (reach[tgt] and not why)):
                        reach[tgt] = (why and "richiamata solo con %s (%s r%s)" % (why, rn, g.get("Number"))) or reach.get(tgt)
                        if tgt not in todo:
                            todo.append(tgt)
            for l in r.iter("Line"):
                for m in re.finditer(r"\bJSR\s*\(\s*(\w+)", l.text or ""):
                    if m.group(1) in routines and m.group(1) not in reach:
                        reach[m.group(1)] = None
                        todo.append(m.group(1))
        for rn, r in routines.items():
            rblock = prog_block or (("routine mai richiamata" if rn not in reach else reach[rn]))
            for g in r.iter("Rung"):
                t = (g.find("Text").text or "").strip()
                if not re.search(arr_re, t):
                    continue
                where = "%s/%s r%s" % (pn, rn, g.get("Number"))
                try:
                    s, _ = parse(tokenize(t))
                except Exception:
                    continue

                def is_write(e):
                    if e[0] != "I":
                        return False
                    if e[1] in ("OTE", "OTL") or (e[1] in ("COP", "CPS") and len(e[2]) > 1):
                        idx = 0 if e[1] in ("OTE", "OTL") else 1
                        return bool(re.fullmatch(r"(%s)\[\d+\]" % arr_re, e[2][idx]))
                    if e[1] not in A.WRITE_INSTR and e[1] not in ("XIC", "XIO", "MOVE", "EQ", "NE", "COP", "CPS", "FLL", "OTU"):
                        return any(re.fullmatch(r"(%s)\[\d+\]" % arr_re, o) for o in e[2][1:])   # uscita di un AOI
                    return False
                for el, path in paths_to(s, is_write):
                    why = next((false_reason(i[1], i[2], vals) for i in path if false_reason(i[1], i[2], vals)), None)
                    ops = [el[2][0]] if el[1] in ("OTE", "OTL") else (el[2][1:2] if el[1] in ("COP", "CPS") else el[2][1:])
                    n_cop = int(el[2][2]) if el[1] in ("COP", "CPS") and re.fullmatch(r"\d+", el[2][2]) else 1
                    for o in ops:
                        m = re.fullmatch(r"(%s)\[(\d+)\]" % arr_re, o)
                        if m:
                            for x in range(n_cop):
                                writes[(m.group(1), int(m.group(2)) + x)].append(
                                    ("%s %s" % (where, el[1]), rblock or (why and "rung con %s" % why)))
            lines = [l.text or "" for l in r.iter("Line")]
            if lines:
                src = "\n".join(lines)
                src = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
                for i, line in enumerate(src.split("\n")):
                    line = re.sub(r"//.*", "", re.sub(r"\(\*.*?\*\)", "", line))
                    for m in re.finditer(r"\b(%s)\[(\d+)\]\s*:=\s*([^;]*)" % arr_re, line):
                        if re.fullmatch(r"\s*(FALSE|0)\s*", m.group(3), re.I):
                            continue
                        writes[(m.group(1), int(m.group(2)))].append(("%s/%s riga %d (ST)" % (pn, rn, i + 1), rblock))
    return writes


# ------------------------------------------------------------------ scrittura del foglio (XML)
def set_cell(xml, ref, new_xml):
    # [^>]*? pigro: una cella vuota "<c .../>" si ferma al suo "/>", non prosegue sulle celle successive
    pat = re.compile(r'<c r="%s"[^>]*?(?:/>|>.*?</c>)' % ref, re.S)
    m = pat.search(xml)
    assert m, ref
    return xml[:m.start()] + new_xml + xml[m.end():]


def build(sheet_path, l5x_path, out_path):
    txt = open(l5x_path, encoding="utf-8-sig").read()
    root = ET.fromstring(txt.encode("utf-8"))
    sheet = A.read_sheet(sheet_path)
    com = A.read_comments(txt)
    arrays = {cfg[k] for cfg in A.MACHINES.values() for k in "AMW"}
    writes = analyse_code(root, arrays)

    z = zipfile.ZipFile(sheet_path)
    ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    sst = [re.sub(r"<[^>]+>", "", si) for si in re.findall(r"<si>(.*?)</si>", ss, re.S)]
    v_idx = sst.index("v")
    report = collections.defaultdict(list)
    new_xml = {}
    for mac, cfg in A.MACHINES.items():
        x = z.read(SHEET_XML[mac]).decode("utf-8")
        # stile della 'v' e della cella vuota della colonna A (prese dal foglio stesso)
        st_v = re.search(r'<c r="A\d+" s="(\d+)" t="s"><v>%d</v></c>' % v_idx, x).group(1)
        st_empty = re.search(r'<c r="A(\d+)" s="(\d+)"/>', x).group(2)
        for (k, n), s in sorted(sheet[mac].items(), key=lambda i: i[1]["row"]):
            row = s["row"]
            code = "%s%03d" % (k, n)
            pc = com[(mac, k)].get(n, "")
            pb = re.sub(r"^(MSG|[AMW])\s*\d+\s*-\s*", "", pc).strip()
            sb = A.body(s["text"])
            w = writes.get((cfg[k], n), [])
            active = [p for p, why in w if not why]
            blocked = [(p, why) for p, why in w if why]
            # --- colonna D
            if pb:
                text = "%s-%s" % (code, pb)
            elif re.search(r"spare|reserved", sb, re.I):
                text = s["text"]
            elif w:
                text = s["text"]
                report["usato ma senza commento nel PLC (testo del foglio lasciato)"].append(
                    "%s %s: '%s' - scritto in %s" % (mac, code, sb, w[0][0]))
            else:
                text = "%s-" % code
            if text != s["text"]:
                cell = '<c r="D%d" s="2" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (row, escape(text))
                m = re.search(r'<c r="D%d" s="(\d+)"' % row, x)
                if m:
                    cell = cell.replace('s="2"', 's="%s"' % m.group(1))
                x = set_cell(x, "D%d" % row, cell)
                report["_testi cambiati"].append(mac)
            # --- colonna A
            present = bool(active)
            was = (s["present"] or "").strip().lower() == "v"
            cell = ('<c r="A%d" s="%s" t="s"><v>%d</v></c>' % (row, st_v, v_idx)) if present else ('<c r="A%d" s="%s"/>' % (row, st_empty))
            if present != was:
                x = set_cell(x, "A%d" % row, cell)
                report["_presente " + ("aggiunto" if present else "tolto")].append(mac)
            if blocked and not active:
                report["scritto nel codice ma non puo' mai comparire"].append(
                    "%s %s '%s': %s" % (mac, code, pb or sb, "; ".join("%s (%s)" % (p, why) for p, why in blocked[:3])))
            elif blocked:
                report["in parte bloccato (compare comunque da altre logiche)"].append(
                    "%s %s: %s" % (mac, code, "; ".join("%s (%s)" % (p, why) for p, why in blocked[:2])))
            if present and not pb and not sb:
                report["presente ma senza testo (ne' PLC ne' foglio)"].append("%s %s - %s" % (mac, code, active[0]))
        new_xml[SHEET_XML[mac]] = x
    # --- riscrittura dello zip: tutto identico tranne i due fogli
    tmp = tempfile.mktemp(suffix=".xlsm")
    with zipfile.ZipFile(tmp, "w") as zo:
        for item in z.infolist():
            data = z.read(item.filename)
            if item.filename in new_xml:
                data = new_xml[item.filename].encode("utf-8")
            zo.writestr(item, data, compress_type=item.compress_type)
    shutil.move(tmp, out_path)
    return report


if __name__ == "__main__":
    rep = build(sys.argv[1], sys.argv[2], sys.argv[3])
    for k in sorted(rep):
        v = rep[k]
        if k.startswith("_"):
            print(k, collections.Counter(v))
        else:
            print("\n== %s (%d)" % (k, len(v)))
            print("\n".join(v))
