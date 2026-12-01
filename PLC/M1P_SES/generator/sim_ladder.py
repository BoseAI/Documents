# -*- coding: utf-8 -*-
"""Mini simulatore ladder (sottoinsieme di istruzioni) per provare gli AOI generati scan per scan.
Non sostituisce la prova su PLC: serve a verificare le sequenze della specifica."""
import re

from l5xgen import split_ops

SCAN_MS = 10


class Timer:
    def __init__(self):
        self.PRE = 0
        self.ACC = 0
        self.EN = self.TT = self.DN = False


def tokenize(t):
    """Restituisce lista di token: ('[',) (',',) (']',) ('I', nome, [operandi])"""
    toks, i = [], 0
    t = t.strip().rstrip(";")
    while i < len(t):
        ch = t[i]
        if ch in "[],":
            toks.append((ch,))
            i += 1
        elif ch.isspace():
            i += 1
        else:
            m = re.match(r"([A-Za-z_]\w*)\(", t[i:])
            j, d = i + m.end(), 1
            while d:
                d += (t[j] == "(") - (t[j] == ")")
                j += 1
            args = t[i + m.end():j - 1]
            toks.append(("I", m.group(1), split_ops(args) if args else []))
            i = j
    return toks


def parse(toks, pos=0):
    """Serie: lista di elementi; elemento = ('I',...) o ('B', [serie, serie...])"""
    series = []
    while pos < len(toks):
        tk = toks[pos]
        if tk[0] == "[":
            branches, pos = [], pos + 1
            while True:
                s, pos = parse(toks, pos)
                branches.append(s)
                if toks[pos][0] == ",":
                    pos += 1
                    continue
                pos += 1  # ']'
                break
            series.append(("B", branches))
        elif tk[0] in ",]":
            return series, pos
        else:
            series.append(tk)
            pos += 1
    return series, pos


class AOISim:
    def __init__(self, aoi, aois_lib):
        self.aoi = aoi
        self.v = {}
        for (n, u, t, d) in aoi.params:
            self.v[n] = 0 if t in ("DINT", "INT") else False
        for (n, t, dim, d) in aoi.locals:
            if dim:
                self.v[n] = [False] * dim
            elif t == "InputFilter":
                self.v[n] = {"I_xSensor": False, "Q_xSensor": False, "TON": Timer(), "TOF": Timer()}
            elif t == "CounterOnWard":
                self.v[n] = {}
            elif t == "TIMER":
                self.v[n] = Timer()
            else:
                self.v[n] = 0 if t in ("DINT", "INT") else False
        self.prog = [parse(tokenize(t))[0] for (_, t) in aoi.rungs]

    # ------------------------------------------------ accesso operandi
    def get(self, op):
        if re.fullmatch(r"-?\d+", op):
            return int(op)
        m = re.fullmatch(r"(\w+)\[(\d+)\]", op)
        if m:
            return self.v[m.group(1)][int(m.group(2))]
        if "." in op:
            a, b = op.split(".")
            return self.v[a][b] if isinstance(self.v[a], dict) else getattr(self.v[a], b)
        return self.v[op]

    def set(self, op, val):
        m = re.fullmatch(r"(\w+)\[(\d+)\]", op)
        if m:
            self.v[m.group(1)][int(m.group(2))] = val
        elif "." in op:
            a, b = op.split(".")
            if isinstance(self.v[a], dict):
                self.v[a][b] = val
            else:
                setattr(self.v[a], b, val)
        else:
            self.v[op] = val

    # ------------------------------------------------ esecuzione
    def series(self, s, rin):
        c = rin
        for el in s:
            if el[0] == "B":
                c = any([self.series(b, c) for b in el[1]])
            else:
                c = self.instr(el[1], el[2], c)
        return c

    def instr(self, ins, ops, c):
        g, st = self.get, self.set
        if ins == "XIC":
            return c and bool(g(ops[0]))
        if ins == "XIO":
            return c and not g(ops[0])
        if ins == "OTE":
            st(ops[0], c)
            return c
        if ins == "OTL":
            if c:
                st(ops[0], True)
            return c
        if ins == "OTU":
            if c:
                st(ops[0], False)
            return c
        if ins == "ONS":
            mem = g(ops[0])
            st(ops[0], c)
            return c and not mem
        cmp = {"EQ": lambda a, b: a == b, "NE": lambda a, b: a != b, "GE": lambda a, b: a >= b,
               "GT": lambda a, b: a > b, "LT": lambda a, b: a < b, "LE": lambda a, b: a <= b}
        if ins in cmp:
            return c and cmp[ins](g(ops[0]), g(ops[1]))
        if ins == "MOVE":
            if c:
                st(ops[1], g(ops[0]))
            return c
        if ins == "ADD":
            if c:
                st(ops[2], g(ops[0]) + g(ops[1]))
            return c
        if ins == "SUB":
            if c:
                st(ops[2], g(ops[0]) - g(ops[1]))
            return c
        if ins == "OSF":
            mem = g(ops[0])
            st(ops[0], c)
            st(ops[1], (not c) and mem)
            return c
        if ins == "NOP":
            return c
        if ins == "InputFilter":
            f = self.v[ops[0]]
            ton, tof = f["TON"], f["TOF"]
            s = c and f["I_xSensor"]
            ton.PRE, tof.PRE = g(ops[1]), g(ops[2])
            if s:
                ton.ACC = min(ton.ACC + SCAN_MS, 10 ** 9) if ton.EN else 0
                ton.EN = True
                ton.DN = ton.ACC >= ton.PRE
                tof.EN, tof.DN, tof.ACC = True, True, 0
            else:
                ton.EN = ton.DN = False
                ton.ACC = 0
                if tof.EN:
                    tof.EN = False
                    tof.ACC = 0
                if tof.DN:
                    tof.ACC += SCAN_MS
                    if tof.ACC >= tof.PRE:
                        tof.DN = False
            f["Q_xSensor"] = ton.DN or (tof.DN and f["Q_xSensor"])
            return c
        if ins == "CounterOnWard":
            if c:
                if g(ops[1]):
                    st(ops[3], g(ops[3]) + 1)
                if g(ops[2]):
                    st(ops[3], 0)
            return c
        raise SystemExit("istruzione non simulata: " + ins)

    def scan(self, **inputs):
        for k, val in inputs.items():
            self.v[k] = val
        for r in self.prog:
            self.series(r, True)

    def run(self, ms, **inputs):
        for _ in range(max(1, ms // SCAN_MS)):
            self.scan(**inputs)
