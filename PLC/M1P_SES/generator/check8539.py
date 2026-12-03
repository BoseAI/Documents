# -*- coding: utf-8 -*-
"""Verifica di un progetto L5X completo: per le routine/AOI indicate controlla che ogni operando esista
(tag controller/programma, membri UDT, parametri AOI, membri TIMER), il numero di operandi delle chiamate AOI,
le parentesi e gli OTE duplicati. Uso: python check8539.py progetto.L5X"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

from l5xgen import split_ops

BUILTIN = {"TIMER": {"PRE": "DINT", "ACC": "DINT", "EN": "BOOL", "TT": "BOOL", "DN": "BOOL"},
           "COUNTER": {"PRE": "DINT", "ACC": "DINT", "CU": "BOOL", "CD": "BOOL", "DN": "BOOL", "OV": "BOOL", "UN": "BOOL"},
           "STRING": {"LEN": "DINT", "DATA": "SINT"}}
INTEGER = {"SINT", "INT", "DINT", "LINT", "USINT", "UINT", "UDINT"}
INSTR = {"XIC", "XIO", "OTE", "OTL", "OTU", "ONS", "OSF", "OSR", "TON", "TOF", "RTO", "RES", "MOVE", "MOV", "ADD", "SUB",
         "MUL", "DIV", "EQ", "EQU", "NE", "NEQ", "GE", "GEQ", "LE", "LEQ", "GT", "GRT", "LT", "LES", "COP", "CPS", "NOP",
         "JSR", "CLR", "FLL", "LIM", "LIMIT", "STOD", "DTOS", "GSV"}


class Project:
    def __init__(self, path):
        r = ET.parse(path).getroot()
        c = r.find("Controller")
        self.udt = {}
        for d in c.find("DataTypes"):
            self.udt[d.get("Name")] = {m.get("Name"): (m.get("DataType"), int(m.get("Dimension") or 0))
                                       for m in d.find("Members")}
        self.aoi, self.aoi_params, self.aoi_xml = {}, {}, {}
        for a in c.find("AddOnInstructionDefinitions"):
            mem = {}
            for p in a.iter("Parameter"):
                mem[p.get("Name")] = (p.get("DataType"), 0)
            for l in a.iter("LocalTag"):
                mem[l.get("Name")] = (l.get("DataType"), int(l.get("Dimensions") or 0))
            self.aoi[a.get("Name")] = mem
            self.aoi_params[a.get("Name")] = [p.get("Name") for p in a.iter("Parameter")
                                              if p.get("Name") not in ("EnableIn", "EnableOut") and p.get("Required") == "true"]
            self.aoi_xml[a.get("Name")] = a
        self.ctrl = {t.get("Name"): (t.get("DataType"), t.get("Dimensions")) for t in c.find("Tags")}
        self.progs = {}
        for p in c.find("Programs"):
            tags = {t.get("Name"): (t.get("DataType"), t.get("Dimensions")) for t in p.find("Tags")}
            self.progs[p.get("Name")] = (p, tags)

    def members(self, dt):
        if dt in self.udt:
            return self.udt[dt]
        if dt in self.aoi:
            return self.aoi[dt]
        if dt in BUILTIN:
            return {k: (v, 0) for k, v in BUILTIN[dt].items()}
        return None

    def resolve(self, op, scope):
        """scope: dict nome -> (tipo, dim)."""
        op = op.strip()
        if (op.startswith("'") and op.endswith("'")) or op in ("WallClockTime", "LocalDateTime"):
            return True
        if op.startswith("S:") or re.fullmatch(r"-?\d+(\.\d+)?", op) or re.fullmatch(r"Local:\d+:[IO]\.Data\.\d+", op):
            return True
        parts = re.split(r"\.(?![^\[]*\])", op)
        root = re.sub(r"\[.*\]$", "", parts[0])
        if root in scope:
            dt = scope[root][0]
        elif root in self.ctrl:
            dt = self.ctrl[root][0]
        else:
            return False
        for p in parts[1:]:
            name = re.sub(r"\[.*\]$", "", p)
            if re.fullmatch(r"\d+", name):
                if dt in INTEGER:
                    return True
                return False
            mem = self.members(dt)
            if mem is None or name not in mem:
                return False
            dt = mem[name][0]
        return True


def rung_errors(prj, owner, rungs, scope, routine_names=()):
    errs = []
    otes = defaultdict(list)
    for i, t in rungs:
        if not t.rstrip().endswith(";"):
            errs.append("%s r%s: manca ';'" % (owner, i))
        if t.count("(") != t.count(")") or t.count("[") != t.count("]"):
            errs.append("%s r%s: parentesi sbilanciate" % (owner, i))
        for m in re.finditer(r"([A-Za-z_]\w*)\(", t):
            ins = m.group(1)
            j, d = m.end(), 1
            while d:
                d += (t[j] == "(") - (t[j] == ")")
                j += 1
            ops = split_ops(t[m.end():j - 1]) if t[m.end():j - 1] else []
            if ins not in INSTR and ins not in prj.aoi:
                errs.append("%s r%s: istruzione sconosciuta %s" % (owner, i, ins))
                continue
            if ins in prj.aoi:
                exp = len(prj.aoi_params[ins]) + 1
                if len(ops) != exp:
                    errs.append("%s r%s: %s con %d operandi, attesi %d" % (owner, i, ins, len(ops), exp))
            for k, op in enumerate(ops):
                if op == "?" and ins not in ("TON", "TOF", "RTO"):
                    errs.append("%s r%s: operando '?' in %s" % (owner, i, ins))
                if op in ("?", ""):
                    continue
                if ins == "JSR" and k == 0:
                    if op not in routine_names:
                        errs.append("%s r%s: routine %s inesistente" % (owner, i, op))
                    continue
                if not prj.resolve(op, scope):
                    errs.append("%s r%s: operando sconosciuto '%s' (%s)" % (owner, i, op, ins))
            if ins == "OTE" and ops:
                otes[ops[0]].append(i)
    return errs, otes


def check(path, programs=("CPH2_RP4_OM_TeT",), aois=("VisionSystem_Cam1", "VisionSystem_Cam2", "VisionSystem_GeneralManagement"),
          skip_routines=("VisionSystem_Pallet",)):
    prj = Project(path)
    errs, report = [], []
    for a in aois:
        el = prj.aoi_xml[a]
        rungs = [(g.get("Number"), g.find("Text").text.strip()) for g in el.iter("Rung")]
        e, otes = rung_errors(prj, "AOI " + a, rungs, prj.aoi[a])
        errs += e
        errs += ["AOI %s: OTE duplicato su %s nei rung %s" % (a, k, v) for k, v in otes.items() if len(v) > 1]
        txt = " ".join(t for _, t in rungs)
        for n in prj.aoi[a]:
            if n not in ("EnableIn", "EnableOut") and not re.search(r"\b%s\b" % n, txt):
                errs.append("AOI %s: %s dichiarato ma mai usato" % (a, n))
        report.append("AOI %s: %d rung" % (a, len(rungs)))
    all_otes = defaultdict(list)
    for pn in programs:
        p, tags = prj.progs[pn]
        rnames = {rt.get("Name") for rt in p.find("Routines")}
        for rt in p.find("Routines"):
            rungs = [(g.get("Number"), g.find("Text").text.strip()) for g in rt.iter("Rung")]
            if rt.get("Name") in skip_routines:
                report.append("%s/%s: %d rung (non verificata)" % (pn, rt.get("Name"), len(rungs)))
                continue
            e, otes = rung_errors(prj, "%s/%s" % (pn, rt.get("Name")), rungs, tags, rnames)
            errs += e
            for k, v in otes.items():
                all_otes[k] += ["%s r%s" % (rt.get("Name"), x) for x in v]
            report.append("%s/%s: %d rung" % (pn, rt.get("Name"), len(rungs)))
    errs += ["OTE duplicato su %s: %s" % (k, v) for k, v in all_otes.items() if len(v) > 1]
    return prj, errs, report


if __name__ == "__main__":
    prj, errs, rep = check(sys.argv[1])
    print("\n".join(rep))
    print("\n%d errori" % len(errs))
    print("\n".join(errs))
