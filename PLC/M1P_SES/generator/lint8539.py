# -*- coding: utf-8 -*-
"""Controlli statici aggiuntivi sul ladder generato (regole Studio 5000 e buone pratiche)."""
import re, sys
from collections import defaultdict
from sim_ladder import tokenize, parse

INPUTS = {"XIC", "XIO", "ONS", "EQ", "NE", "GE", "GT", "LT", "LE", "LIM"}


def ends_ok(series):
    """Ogni percorso deve terminare con un'istruzione di uscita."""
    errs = []
    if not series:
        return ["serie vuota"]
    last = series[-1]
    if last[0] == "B":
        for b in last[1]:
            errs += ends_ok(b)
    elif last[1] in INPUTS:
        errs.append("termina con %s" % last[1])
    # i rami NON finali possono contenere solo condizioni oppure terminare con uscite (entrambi ammessi)
    for el in series[:-1]:
        if el[0] == "B":
            for b in el[1]:
                if b and b[-1][0] != "B" and b[-1][1] not in INPUTS:
                    # ramo di uscita seguito da altre istruzioni: ammesso in Logix solo se tutti i rami sono di uscita
                    if not all(bb and (bb[-1][0] == "B" or bb[-1][1] not in INPUTS) for bb in el[1]):
                        errs.append("ramo misto (uscita e condizione) non finale")
    return errs


def lint(owner, rungs):
    errs = []
    ons = defaultdict(list); inst = defaultdict(list); otl = set(); otu = set(); ote = defaultdict(list)
    for i, t in enumerate(rungs):
        s, _ = parse(tokenize(t))
        for e in ends_ok(s):
            errs.append("%s r%d: %s" % (owner, i, e))
        for m in re.finditer(r"\b(ONS|OSF|OSR)\(([^)]*)\)", t):
            for op in m.group(2).split(",")[:1] if m.group(1) == "ONS" else m.group(2).split(","):
                ons[op.strip()].append(i)
        for m in re.finditer(r"\b(InputFilter|CounterOnWard|TON|TOF|RTO)\(([\w\.\[\]]+)", t):
            inst[m.group(2)].append(i)
        for m in re.finditer(r"\bOTL\(([^)]*)\)", t): otl.add(m.group(1))
        for m in re.finditer(r"\bOTU\(([^)]*)\)", t): otu.add(m.group(1))
        for m in re.finditer(r"\bOTE\(([^)]*)\)", t): ote[m.group(1)].append(i)
    errs += ["%s: bit di fronte %s usato in piu' istruzioni (rung %s)" % (owner, k, v) for k, v in ons.items() if len(v) > 1]
    errs += ["%s: istanza %s chiamata piu' volte (rung %s)" % (owner, k, v) for k, v in inst.items() if len(v) > 1]
    errs += ["%s: OTE doppio su %s (rung %s)" % (owner, k, v) for k, v in ote.items() if len(v) > 1]
    errs += ["%s: OTE e OTL/OTU sullo stesso bit %s" % (owner, k) for k in ote if k in otl or k in otu]
    warn = ["%s: %s viene settato (OTL) ma mai resettato qui" % (owner, k) for k in sorted(otl - otu)]
    return errs, warn


if __name__ == "__main__":
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        import fix8539_pallet as FP
    F = FP.F
    E, W = [], []
    for a in F.AOIS + F.NEW_AOIS:
        e, w = lint("AOI " + a.name, [t for _, t in a.rungs]); E += e; W += w
    allr = []
    for name, r in [("Modes", F.ROUT_MODES), ("Pallet", FP.ROUT_PALLET), ("Infeed", [x for x in F.ROUT_INFEED if x]),
                    ("Label", [x for x in F.ROUT_LABEL if x])]:
        e, w = lint(name, [t for _, t in r]); E += e; W += w
    print("ERRORI (%d)" % len(E)); print("\n".join(E))
    print("\nLATCH SENZA UNLATCH NELLO STESSO BLOCCO (%d) - da verificare a mano" % len(W)); print("\n".join(W))
