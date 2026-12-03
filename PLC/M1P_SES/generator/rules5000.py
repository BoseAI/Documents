# -*- coding: utf-8 -*-
"""Regole di import di Studio 5000 controllate su tutto il file L5X:
- nomi (tag, membri UDT, parametri e locali AOI, routine, programmi, task): max 40 caratteri, lettere/cifre/_,
  iniziano con lettera o _, niente '__' e niente '_' finale;
- descrizioni: max 500 caratteri (limite di Studio 5000: 512);
- rung: rami [ ] con almeno due gambe (le gambe vuote sono ammesse), parentesi bilanciate, ';' finale.
Uso: python rules5000.py progetto.L5X [originale.L5X]   (con l'originale mostra solo i problemi nuovi)"""
import re
import sys
import xml.etree.ElementTree as ET

NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def branches_ok(text):
    """Ritorna l'elenco dei problemi sui rami di un rung."""
    errs, stack = [], []
    depth_p = 0
    # nel testo L5X le istruzioni hanno il nome "lungo": LIMIT, MOVE, EQ, NE, GT, LT, GE, LE
    for m in re.finditer(r"\b(LIM|MOV|EQU|NEQ|GRT|LES|GEQ|LEQ)\(", text or ""):
        errs.append("istruzione %s non valida nel testo L5X (usare %s)" % (m.group(1), {"LIM": "LIMIT", "MOV": "MOVE", "EQU": "EQ",
                    "NEQ": "NE", "GRT": "GT", "LES": "LT", "GEQ": "GE", "LEQ": "LE"}[m.group(1)]))
    for i, ch in enumerate(text):
        if ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p -= 1
        if depth_p:
            continue
        if ch == "[":
            stack.append([i, 1, i])          # inizio, numero gambe, inizio gamba corrente
        elif ch == ",":
            if not stack:
                errs.append("virgola fuori da un ramo")
                continue
            stack[-1][1] += 1
            stack[-1][2] = i
        elif ch == "]":
            if not stack:
                errs.append("']' senza '['")
                continue
            s, n, leg = stack.pop()
            if n < 2:
                errs.append("ramo con una sola gamba: %s" % text[s:i + 1][:80])
    if stack or depth_p:
        errs.append("parentesi non chiuse")
    if not text.strip().endswith(";"):
        errs.append("manca ';'")
    return errs


def check(path):
    c = ET.parse(path).getroot().find("Controller")
    out = set()

    def name(n, where):
        if n is None:
            return
        if len(n) > 40:
            out.add("nome lungo %d caratteri (max 40): %s [%s]" % (len(n), n, where))
        if not NAME.match(n) or "__" in n or n.endswith("_"):
            out.add("nome non valido: %s [%s]" % (n, where))

    def desc(el, where):
        d = el.find("Description")
        if d is not None and d.text and len(d.text.strip()) > 500:
            out.add("descrizione di %d caratteri (max 512): %s" % (len(d.text.strip()), where))

    for d in c.find("DataTypes"):
        desc(d, "UDT " + d.get("Name"))
        for m in d.find("Members"):
            if m.get("Hidden") != "true":
                name(m.get("Name"), "UDT " + d.get("Name"))
            desc(m, "UDT %s.%s" % (d.get("Name"), m.get("Name")))
    for a in c.find("AddOnInstructionDefinitions"):
        name(a.get("Name"), "AOI")
        desc(a, "AOI " + a.get("Name"))
        for p in a.iter("Parameter"):
            name(p.get("Name"), "AOI " + a.get("Name"))
            desc(p, "AOI %s.%s" % (a.get("Name"), p.get("Name")))
        for l in a.iter("LocalTag"):
            name(l.get("Name"), "AOI " + a.get("Name"))
            desc(l, "AOI %s.%s" % (a.get("Name"), l.get("Name")))
        for g in a.iter("Rung"):
            for e in branches_ok(g.find("Text").text):
                out.add("AOI %s rung %s: %s" % (a.get("Name"), g.get("Number"), e))
    for t in c.find("Tags"):
        name(t.get("Name"), "tag controller")
        desc(t, "tag " + t.get("Name"))
    for p in c.find("Programs"):
        name(p.get("Name"), "programma")
        for t in p.find("Tags"):
            name(t.get("Name"), "programma " + p.get("Name"))
            desc(t, "tag %s/%s" % (p.get("Name"), t.get("Name")))
        for rt in p.find("Routines"):
            name(rt.get("Name"), "routine " + p.get("Name"))
            for g in rt.iter("Rung"):
                for e in branches_ok(g.find("Text").text):
                    out.add("%s/%s rung %s: %s" % (p.get("Name"), rt.get("Name"), g.get("Number"), e))
    for t in c.find("Tasks"):
        name(t.get("Name"), "task")

    def dup(names, where):
        seen = set()
        for n in names:
            if n is None:
                continue
            if n.lower() in seen:
                out.add("nome duplicato: %s [%s]" % (n, where))
            seen.add(n.lower())

    dup([d.get("Name") for d in c.find("DataTypes")] + [a.get("Name") for a in c.find("AddOnInstructionDefinitions")], "tipi")
    for d in c.find("DataTypes"):
        dup([m.get("Name") for m in d.find("Members")], "UDT " + d.get("Name"))
    for a in c.find("AddOnInstructionDefinitions"):
        dup([x.get("Name") for x in a.iter("Parameter")] + [x.get("Name") for x in a.iter("LocalTag")], "AOI " + a.get("Name"))
    dup([t.get("Name") for t in c.find("Tags")], "tag controller")
    dup([p.get("Name") for p in c.find("Programs")], "programmi")
    dup([t.get("Name") for t in c.find("Tasks")], "task")
    for p in c.find("Programs"):
        dup([t.get("Name") for t in p.find("Tags")], "tag programma " + p.get("Name"))
        dup([r.get("Name") for r in p.find("Routines")], "routine " + p.get("Name"))
    # dati decorati dei tag: membri ripetuti nella stessa struttura
    for st in c.iter("Structure"):
        dup([m.get("Name") for m in st if m.tag in ("DataValueMember", "StructureMember", "ArrayMember")],
            "dati tag, struttura " + str(st.get("DataType")))
    return out


if __name__ == "__main__":
    new = check(sys.argv[1])
    if len(sys.argv) > 2:
        new -= check(sys.argv[2])
    print("%d problemi" % len(new))
    print("\n".join(sorted(new)))
