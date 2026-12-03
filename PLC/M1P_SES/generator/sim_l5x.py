# -*- coding: utf-8 -*-
"""Simulatore ladder che esegue direttamente AOI e routine letti da un file L5X.

- tempo al millisecondo, durata della scansione impostabile a ogni scan (dt);
- tag piatti con nomi puntati (OM_TeT.IN_CaseF.xLastRow) piu' strutture annidate (PAL_OEM, STRING);
- istruzioni: XIC XIO OTE OTL OTU ONS OSF OSR EQ NE GE GT LT LE LIM MOVE ADD SUB COP FLL NOP JSR TON TOF RES
  + AOI del progetto (InputFilter e CounterOnWard nativi).
Non sostituisce la prova su PLC: serve a provare sequenze e casi limite senza hardware."""
import copy
import re
import xml.etree.ElementTree as ET

from sim_ladder import tokenize, parse


def _clear(v):
    """FLL(0,...): azzera una struttura (stringhe vuote, numeri 0, bit 0)."""
    if isinstance(v, dict):
        if set(v) == {"LEN", "DATA"}:
            return {"LEN": 0, "DATA": ""}
        return {k: _clear(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_clear(x) for x in v]
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return 0
    return v


class Timer:
    def __init__(self):
        self.PRE = 0
        self.ACC = 0
        self.EN = self.TT = self.DN = False


def new_string(s=""):
    return {"LEN": len(s), "DATA": s}


class AOIDef:
    def __init__(self, el):
        self.name = el.get("Name")
        self.params = []          # (name, usage, type, required)
        for p in (el.find("Parameters") if el.find("Parameters") is not None else []):
            if p.get("Name") in ("EnableIn", "EnableOut"):
                continue
            self.params.append((p.get("Name"), p.get("Usage"), p.get("DataType"), p.get("Required") == "true"))
        self.locals = [(l.get("Name"), l.get("DataType"), int(l.get("Dimensions") or 0)) for l in (el.find("LocalTags") if el.find("LocalTags") is not None else [])]
        try:
            self.rungs = [parse(tokenize(g.find("Text").text.strip()))[0] for g in el.iter("Rung")]
        except Exception:
            self.rungs = None     # AOI non simulabile (istruzioni non gestite)


class Ctx:
    """Spazio dei tag (programma o istanza AOI)."""

    def __init__(self, sim, parent=None):
        self.sim, self.v, self.parent = sim, {}, parent

    # -------------------------------------------------------------- risoluzione operandi
    def _walk(self, op, create=True):
        # indici indiretti: Size[diIdx] -> Size[5]
        op = re.sub(r"\[([A-Za-z_][\w.]*)\]", lambda m: "[%d]" % int(self.get(m.group(1))), op)
        parts = re.findall(r"[^.\[\]]+|\[\d+\]", op)
        cur, key_owner, key = None, self.v, None
        # chiave piatta piu' lunga presente
        for n in range(len(parts), 0, -1):
            k = "".join(p if p.startswith("[") else ("." + p if i else p) for i, p in enumerate(parts[:n]))
            if k in self.v:
                rest = parts[n:]
                owner, key = self.v, k
                for r in rest:
                    obj = owner[key] if isinstance(owner, (dict, list)) else getattr(owner, key)
                    if r.startswith("["):
                        owner, key = obj, int(r[1:-1])
                    else:
                        owner, key = obj, r
                return owner, key
        if not create:
            return None, None
        self.v[op] = False
        return self.v, op

    def get(self, op):
        op = op.strip()
        if re.fullmatch(r"-?\d+", op):
            return int(op)
        if op.startswith("'"):
            return new_string(op.strip("'"))
        owner, key = self._walk(op)
        if isinstance(owner, (dict, list)):
            return owner[key]
        return getattr(owner, key)

    def set(self, op, val):
        owner, key = self._walk(op.strip())
        if isinstance(owner, (dict, list)):
            owner[key] = val
        else:
            setattr(owner, key, val)

    def timer(self, op):
        owner, key = self._walk(op, create=False)
        if owner is None or not isinstance(owner[key] if isinstance(owner, (dict, list)) else getattr(owner, key), Timer):
            self.v[op] = Timer()
            return self.v[op]
        return owner[key] if isinstance(owner, (dict, list)) else getattr(owner, key)

    # -------------------------------------------------------------- esecuzione
    def series(self, s, c):
        for el in s:
            if el[0] == "B":
                c = any([self.series(b, c) for b in el[1]])
            else:
                c = self.instr(el[1], el[2], c)
        return c

    def run(self, rungs):
        for r in rungs:
            self.series(r, True)

    def instr(self, ins, ops, c):
        g, st, dt = self.get, self.set, self.sim.dt
        if ins == "XIC":
            return c and bool(g(ops[0]))
        if ins == "XIO":
            return c and not g(ops[0])
        if ins == "OTE":
            st(ops[0], c)
            return c
        if ins in ("OTL", "OTU"):
            if c:
                st(ops[0], ins == "OTL")
            return c
        if ins == "ONS":
            mem = g(ops[0])
            st(ops[0], c)
            return c and not mem
        if ins in ("OSF", "OSR"):
            mem = g(ops[0])
            st(ops[0], c)
            st(ops[1], ((not c) and mem) if ins == "OSF" else (c and not mem))
            return c
        cmp = {"EQ": lambda a, b: a == b, "NE": lambda a, b: a != b, "GE": lambda a, b: a >= b, "GT": lambda a, b: a > b,
               "LT": lambda a, b: a < b, "LE": lambda a, b: a <= b}
        if ins in cmp:
            a, b = g(ops[0]), g(ops[1])
            if isinstance(a, dict):
                a = a["DATA"][:a["LEN"]]
            if isinstance(b, dict):
                b = b["DATA"][:b["LEN"]]
            return c and cmp[ins](a, b)
        if ins in ("LIM", "LIMIT"):
            return c and g(ops[0]) <= g(ops[1]) <= g(ops[2])
        if ins in ("MOVE", "MOV"):
            if c:
                st(ops[1], copy.deepcopy(g(ops[0])))
            return c
        if ins in ("ADD", "SUB"):
            if c:
                st(ops[2], g(ops[0]) + g(ops[1]) if ins == "ADD" else g(ops[0]) - g(ops[1]))
            return c
        if ins in ("COP", "CPS"):
            if c:
                st(ops[1], copy.deepcopy(g(ops[0])))
            return c
        if ins == "FLL":
            if c:
                st(ops[1], _clear(g(ops[1])))
            return c
        if ins == "STOD":
            if c:
                v = g(ops[0])
                m = re.match(r"\s*([-+]?\d+)", v["DATA"][:v["LEN"]] if isinstance(v, dict) else str(v))
                st(ops[1], int(m.group(1)) if m else 0)
            return c
        if ins == "DTOS":
            if c:
                st(ops[1], new_string(str(int(g(ops[0])))))
            return c
        if ins in ("MUL", "DIV"):
            if c:
                a, b = int(g(ops[0])), int(g(ops[1]))
                st(ops[2], a * b if ins == "MUL" else int(a / b))
            return c
        if ins == "GSV":
            return c
        if ins in ("NOP", "JSR"):
            if ins == "JSR" and c:
                self.sim.jsr(self, ops[0])
            return c
        if ins in ("TON", "TOF", "RES"):
            t = self.timer(ops[0])
            if ins == "RES":
                if c:
                    t.ACC, t.DN = 0, False
                return c
            if ins == "TON":
                if c:
                    t.ACC = t.ACC + dt if t.EN else 0
                    t.EN, t.DN = True, t.ACC >= t.PRE
                else:
                    t.EN = t.DN = False
                    t.ACC = 0
            else:
                if c:
                    t.EN, t.DN, t.ACC = True, True, 0
                else:
                    if t.EN:
                        t.EN = False
                        t.ACC = 0
                    if t.DN:
                        t.ACC += dt
                        t.DN = t.ACC < t.PRE
            return c
        if ins == "InputFilter":
            f = self.get(ops[0])
            if not isinstance(f, dict) or "TON" not in f:
                f = {"I_xSensor": False, "Q_xSensor": False, "TON": Timer(), "TOF": Timer()}
                self.set(ops[0], f)
            ton, tof = f["TON"], f["TOF"]
            s = c and f["I_xSensor"]
            ton.PRE, tof.PRE = g(ops[1]), g(ops[2])
            if s:
                ton.ACC = ton.ACC + dt if ton.EN else 0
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
                    tof.ACC += dt
                    tof.DN = tof.ACC < tof.PRE
            f["Q_xSensor"] = ton.DN or (tof.DN and f["Q_xSensor"])
            return c
        if ins == "CounterOnWard":
            if c:
                if g(ops[1]):
                    st(ops[3], g(ops[3]) + 1)
                if g(ops[2]):
                    st(ops[3], 0)
            return c
        if ins in self.sim.aois:
            return self.call_aoi(self.sim.aois[ins], ops, c)
        raise SystemExit("istruzione non simulata: " + ins)

    def call_aoi(self, d, ops, c):
        inst = self.sim.instance(self, ops[0], d)
        req = [p for p in d.params if p[3]]
        args = dict(zip([p[0] for p in req], ops[1:]))
        for (n, u, t, r) in d.params:
            if n in args and u in ("Input", "InOut"):
                inst.v[n] = self.get(args[n])
        if c:
            inst.run(d.rungs)
        for (n, u, t, r) in d.params:
            if n in args and u in ("Output", "InOut"):
                self.set(args[n], inst.v[n])
        return c


_CACHE = {}


class Sim:
    def __init__(self, l5x, programs=()):
        if l5x not in _CACHE:
            _CACHE[l5x] = ET.parse(l5x).getroot().find("Controller")
        root = _CACHE[l5x]
        self.aois = {a.get("Name"): AOIDef(a) for a in root.find("AddOnInstructionDefinitions")}
        self.aois.pop("InputFilter", None)
        self.aois.pop("CounterOnWard", None)
        self.dt = 10
        self.g = Ctx(self)                      # tag controller (piatti)
        self.g.v["PAL_OEM"] = {"HB1_PLC": False, "HB2_PLC": False, "Pallet_LC_LU1": new_string(), "Pallet_LC_LU2": new_string()}
        self.g.v["PAL_OEMEmptyString"] = new_string()
        self.routines = {}
        for p in root.find("Programs"):
            if p.get("Name") in programs:
                for rt in p.find("Routines"):
                    self.routines[rt.get("Name")] = [parse(tokenize(gg.find("Text").text.strip()))[0] for gg in rt.iter("Rung")]
                for t in p.find("Tags"):
                    if t.get("DataType") == "InputFilter":
                        self.g.v[t.get("Name")] = {"I_xSensor": False, "Q_xSensor": False, "TON": Timer(), "TOF": Timer()}
                        continue
                    if t.get("DataType") == "TIMER":
                        self.g.v[t.get("Name")] = Timer()
                        continue
                    d = t.find("Data")
                    if d is not None and d.text and re.fullmatch(r"\s*-?\d+\s*", d.text):
                        self.g.v[t.get("Name")] = int(d.text)
        self._inst = {}

    def instance(self, ctx, name, d):
        if name not in self._inst:
            c = Ctx(self)
            for (n, u, t, r) in d.params:
                c.v[n] = new_string() if t == "STRING" else (0 if t in ("DINT", "INT", "SINT") else False)
            for (n, t, dim) in d.locals:
                if dim:
                    c.v[n] = [False] * dim if t == "BOOL" else [0] * dim
                elif t == "TIMER":
                    c.v[n] = Timer()
                elif t == "InputFilter":
                    c.v[n] = {"I_xSensor": False, "Q_xSensor": False, "TON": Timer(), "TOF": Timer()}
                elif t == "CounterOnWard":
                    c.v[n] = {}
                else:
                    c.v[n] = 0 if t in ("DINT", "INT", "SINT") else False
            self._inst[name] = c
        return self._inst[name]

    def jsr(self, ctx, routine):
        if routine in self.routines:
            ctx.run(self.routines[routine])

    def scan_routine(self, name, dt=None):
        if dt is not None:
            self.dt = dt
        self.g.run(self.routines[name])

    def __getitem__(self, k):
        return self.g.get(k)

    def __setitem__(self, k, v):
        self.g.set(k, v)


class AOIRunner:
    """Esegue un solo AOI (letto dal L5X) con ingressi impostati a mano."""

    def __init__(self, sim, aoi_name):
        self.sim, self.d = sim, sim.aois[aoi_name]
        self.c = sim.instance(None, "__" + aoi_name, self.d)

    def scan(self, dt=None, **inp):
        if dt is not None:
            self.sim.dt = dt
        self.c.v.update(inp)
        self.c.run(self.d.rungs)

    def __getitem__(self, k):
        return self.c.get(k)

    def __setitem__(self, k, v):
        self.c.v[k] = v
