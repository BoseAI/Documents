# -*- coding: utf-8 -*-
"""Generatore L5X (Studio 5000 v36) - libreria comune."""
import re
from xml.sax.saxutils import quoteattr

NOW = "2026-11-26T12:00:00.000Z"

ATOMIC = {"BOOL", "SINT", "INT", "DINT", "REAL", "TIMER", "STRING", "UDINT"}
KNOWN_INSTR = {"XIC", "XIO", "OTE", "OTL", "OTU", "ONS", "OSF", "OSR", "TON", "TOF", "RES",
               "MOVE", "ADD", "SUB", "EQ", "NE", "GE", "LE", "GT", "LT", "COP", "NOP",
               "JSR", "CLR"}


def cdata(t):
    return "<![CDATA[" + t + "]]>"


def desc_xml(d):
    return "<Description>\n" + cdata(d) + "\n</Description>\n" if d else ""


def l5k_default(dt, dim=None):
    if dim:
        if dt == "BOOL":
            return "[" + ",".join(["2#0"] * dim) + "]"
        return "[" + ",".join(["0"] * dim) + "]"
    if dt == "TIMER":
        return "[0,0,0]"
    return "0"


# ----------------------------------------------------------------- UDT
class UDT:
    def __init__(self, name, desc, members):
        """members: list of (name, type, desc). BOOL -> BIT packed in hidden SINT."""
        self.name, self.desc, self.members = name, desc, members

    def member_names(self):
        return {m[0] for m in self.members}

    def member_type(self, n):
        for m in self.members:
            if m[0] == n:
                return m[1]
        return None

    def xml(self):
        out = ['<DataType Name=%s Family="NoFamily" Class="User">\n' % quoteattr(self.name)]
        out.append(desc_xml(self.desc))
        out.append("<Members>\n")
        host_idx, bit, host = 0, 8, None
        for (n, t, d) in self.members:
            if t == "BOOL":
                if bit >= 8:
                    host = "ZZZZZZZZZZ%s%d" % (self.name[:10], host_idx)
                    host_idx += 1
                    bit = 0
                    out.append('<Member Name="%s" DataType="SINT" Dimension="0" Radix="Decimal" '
                               'Hidden="true" ExternalAccess="Read/Write"/>\n' % host)
                out.append('<Member Name="%s" DataType="BIT" Dimension="0" Radix="Decimal" Hidden="false" '
                           'Target="%s" BitNumber="%d" ExternalAccess="Read/Write">\n%s</Member>\n'
                           % (n, host, bit, desc_xml(d)))
                bit += 1
            else:
                bit = 8  # dopo un membro non BOOL si riparte con un nuovo host
                radix = "Decimal" if t in ("SINT", "INT", "DINT", "LINT", "REAL", "USINT", "UINT", "UDINT") else "NullType"
                out.append('<Member Name="%s" DataType="%s" Dimension="0" Radix="%s" Hidden="false" '
                           'ExternalAccess="Read/Write">\n%s</Member>\n' % (n, t, radix, desc_xml(d)))
        out.append("</Members>\n</DataType>\n")
        return "".join(out)


# ----------------------------------------------------------------- AOI
class AOI:
    def __init__(self, name, desc):
        self.name, self.desc = name, desc
        self.params = []   # (name, usage, type, desc)
        self.locals = []   # (name, type, dim, desc)
        self.rungs = []    # (comment, text)
        self.deps = []

    def inp(self, n, t, d=""):
        self.params.append((n, "Input", t, d))

    def out(self, n, t, d=""):
        self.params.append((n, "Output", t, d))

    def io(self, n, t, d=""):
        self.params.append((n, "InOut", t, d))
        if t not in ATOMIC and t not in self.deps:
            self.deps.append(t)

    def loc(self, n, t, d="", dim=None):
        self.locals.append((n, t, dim, d))

    def rung(self, text, comment=""):
        self.rungs.append((comment, text))

    def names(self):
        return {p[0] for p in self.params} | {l[0] for l in self.locals}

    def call(self, instance, ops):
        """ops: dict param->operand; ordine = ordine di definizione dei parametri."""
        missing = [p[0] for p in self.params if p[0] not in ops]
        extra = [k for k in ops if k not in {p[0] for p in self.params}]
        if missing or extra:
            raise SystemExit("Chiamata %s: mancano %s, in piu' %s" % (self.name, missing, extra))
        return "%s(%s,%s);" % (self.name, instance, ",".join(str(ops[p[0]]) for p in self.params))

    def xml(self):
        o = ['<AddOnInstructionDefinition Name="%s" Class="Standard" Revision="1.0" ExecutePrescan="false" '
             'ExecutePostscan="false" ExecuteEnableInFalse="false" CreatedDate="%s" CreatedBy="Claude" '
             'EditedDate="%s" EditedBy="Claude" SoftwareRevision="v36.00"\n>\n' % (self.name, NOW, NOW)]
        o.append(desc_xml(self.desc))
        o.append("<Parameters>\n")
        o.append('<Parameter Name="EnableIn" TagType="Base" DataType="BOOL" Usage="Input" Radix="Decimal" '
                 'Required="false" Visible="false" ExternalAccess="Read Only">\n'
                 + desc_xml("Enable Input - System Defined Parameter") + "</Parameter>\n")
        o.append('<Parameter Name="EnableOut" TagType="Base" DataType="BOOL" Usage="Output" Radix="Decimal" '
                 'Required="false" Visible="false" ExternalAccess="Read Only">\n'
                 + desc_xml("Enable Output - System Defined Parameter") + "</Parameter>\n")
        for (n, u, t, d) in self.params:
            if u == "InOut":
                o.append('<Parameter Name="%s" TagType="Base" DataType="%s" Usage="InOut" Required="true" '
                         'Visible="true" Constant="false">\n%s</Parameter>\n' % (n, t, desc_xml(d)))
            else:
                acc = "Read/Write" if u == "Input" else "Read Only"
                o.append('<Parameter Name="%s" TagType="Base" DataType="%s" Usage="%s" Radix="Decimal" '
                         'Required="true" Visible="true" ExternalAccess="%s">\n%s'
                         '<DefaultData Format="L5K">\n%s\n</DefaultData>\n</Parameter>\n'
                         % (n, t, u, acc, desc_xml(d), cdata(l5k_default(t))))
        o.append("</Parameters>\n<LocalTags>\n")
        for (n, t, dim, d) in self.locals:
            dims = ' Dimensions="%d"' % dim if dim else ""
            radix = "" if t == "TIMER" else ' Radix="Decimal"'
            o.append('<LocalTag Name="%s" DataType="%s"%s%s ExternalAccess="None">\n%s'
                     '<DefaultData Format="L5K">\n%s\n</DefaultData>\n</LocalTag>\n'
                     % (n, t, dims, radix, desc_xml(d), cdata(l5k_default(t, dim))))
        o.append("</LocalTags>\n<Routines>\n")
        o.append(routine_xml("Logic", self.rungs))
        o.append("</Routines>\n")
        if self.deps:
            o.append("<Dependencies>\n" + "".join(
                '<Dependency Type="DataType" Name="%s"/>\n' % d for d in self.deps) + "</Dependencies>\n")
        o.append("</AddOnInstructionDefinition>\n")
        return "".join(o)


def routine_xml(name, rungs):
    o = ['<Routine Name="%s" Type="RLL">\n<RLLContent>\n' % name]
    for i, (c, t) in enumerate(rungs):
        o.append('<Rung Number="%d" Type="N">\n' % i)
        if c:
            o.append("<Comment>\n" + cdata(c) + "\n</Comment>\n")
        o.append("<Text>\n" + cdata(t) + "\n</Text>\n</Rung>\n")
    o.append("</RLLContent>\n</Routine>\n")
    return "".join(o)


# ----------------------------------------------------------------- validator
def split_ops(s):
    ops, depth, cur = [], 0, ""
    for ch in s:
        if ch == "," and depth == 0:
            ops.append(cur)
            cur = ""
            continue
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        cur += ch
    ops.append(cur)
    return [x.strip() for x in ops]


def check_rungs(owner, rungs, resolve, aois):
    """resolve(root, path) -> True se l'operando esiste."""
    errs = []
    ote_targets = {}
    for i, (_, t) in enumerate(rungs):
        if not t.endswith(";"):
            errs.append("%s r%d: manca ';'" % (owner, i))
        depth_p = depth_b = 0
        for ch in t:
            depth_p += (ch == "(") - (ch == ")")
            depth_b += (ch == "[") - (ch == "]")
            if depth_p < 0 or depth_b < 0:
                errs.append("%s r%d: parentesi sbilanciate" % (owner, i))
        if depth_p or depth_b:
            errs.append("%s r%d: parentesi non chiuse" % (owner, i))
        # istruzioni
        pos = 0
        for m in re.finditer(r"([A-Za-z_][A-Za-z0-9_]*)\(", t):
            ins = m.group(1)
            # trova argomenti bilanciati
            j, d = m.end(), 1
            while d:
                if t[j] == "(":
                    d += 1
                elif t[j] == ")":
                    d -= 1
                j += 1
            args = t[m.end():j - 1]
            if ins not in KNOWN_INSTR and ins not in aois:
                errs.append("%s r%d: istruzione sconosciuta %s" % (owner, i, ins))
                continue
            ops = split_ops(args) if args else []
            if ins in aois:
                exp = len(aois[ins].params) + 1
                if len(ops) != exp:
                    errs.append("%s r%d: %s ha %d operandi, attesi %d" % (owner, i, ins, len(ops), exp))
            for op in ops:
                if op in ("?", "") or re.fullmatch(r"-?\d+(\.\d+)?", op):
                    continue
                if ins == "JSR" and op == ops[0]:
                    continue
                root = re.split(r"[.\[]", op)[0]
                if not resolve(root, op):
                    errs.append("%s r%d: operando sconosciuto '%s' in %s" % (owner, i, op, ins))
            if ins == "OTE":
                ote_targets.setdefault(ops[0], []).append(i)
    for k, v in ote_targets.items():
        if len(v) > 1:
            errs.append("%s: OTE duplicato su %s nei rung %s" % (owner, k, v))
    return errs


def check_aoi(a, aois):
    names = a.names()

    def resolve(root, op):
        return root in names
    errs = check_rungs("AOI " + a.name, a.rungs, resolve, aois)
    used = " ".join(t for _, t in a.rungs)
    for (n, u, t, d) in a.params:
        if not re.search(r"\b%s\b" % re.escape(n), used):
            errs.append("AOI %s: parametro %s mai usato" % (a.name, n))
    for (n, t, dim, d) in a.locals:
        if not re.search(r"\b%s\b" % re.escape(n), used):
            errs.append("AOI %s: locale %s mai usato" % (a.name, n))
    return errs


# ----------------------------------------------------------------- program export
def program_l5x(prog_name, controller, udts, aois, ctrl_tags, prog_tags, routines, prog_desc):
    """ctrl_tags/prog_tags: list of (name, type, desc). routines: list of (name, rungs)."""
    o = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<RSLogix5000Content SchemaRevision="1.0" SoftwareRevision="36.00" TargetName="%s" '
         'TargetType="Program" TargetClass="Standard" ContainsContext="true" '
         'ExportDate="Thu Nov 26 12:00:00 2026" ExportOptions="References NoRawData L5KData '
         'DecoratedData Context Dependencies ForceProtectedEncoding AllProjDocTrans">\n' % prog_name]
    o.append('<Controller Use="Context" Name="%s">\n' % controller)
    o.append('<DataTypes Use="Context">\n' + "".join(u.xml() for u in udts) + "</DataTypes>\n")
    o.append('<AddOnInstructionDefinitions Use="Context">\n' + "".join(a.xml() for a in aois)
             + "</AddOnInstructionDefinitions>\n")
    o.append('<Tags Use="Context">\n')
    for (n, t, d) in ctrl_tags:
        o.append('<Tag Name="%s" TagType="Base" DataType="%s" Constant="false" ExternalAccess="Read/Write" '
                 'OpcUaAccess="Read/Write">\n%s</Tag>\n' % (n, t, desc_xml(d)))
    o.append("</Tags>\n")
    o.append('<Programs Use="Context">\n<Program Use="Target" Name="%s" TestEdits="false" '
             'MainRoutineName="Main" Disabled="false" Class="Standard" UseAsFolder="false">\n' % prog_name)
    o.append(desc_xml(prog_desc))
    o.append("<Tags>\n")
    for (n, t, d) in prog_tags:
        o.append('<Tag Name="%s" TagType="Base" DataType="%s" Constant="false" ExternalAccess="Read/Write" '
                 'OpcUaAccess="None">\n%s</Tag>\n' % (n, t, desc_xml(d)))
    o.append("</Tags>\n<Routines>\n")
    for (n, r) in routines:
        o.append(routine_xml(n, r))
    o.append("</Routines>\n</Program>\n</Programs>\n</Controller>\n</RSLogix5000Content>\n")
    return "".join(o)


def check_program(prog_name, udts, aois, ctrl_tags, prog_tags, routines):
    udt_by = {u.name: u for u in udts}
    aoi_by = {a.name: a for a in aois}
    tags = {n: t for (n, t, d) in ctrl_tags + prog_tags}
    routine_names = {n for n, _ in routines}

    def resolve(root, op):
        if root in ("S:FS",) or op.startswith("S:"):
            return True
        if root in routine_names:
            return True
        if root not in tags:
            return False
        t = tags[root]
        parts = op.split(".")
        if len(parts) == 1:
            return True
        mem = re.split(r"\[", parts[1])[0]
        if t in udt_by:
            return mem in udt_by[t].member_names()
        if t in aoi_by:
            return mem in {p[0] for p in aoi_by[t].params}
        if t == "STRING":
            return mem in ("LEN", "DATA")
        return True
    errs = []
    for (n, r) in routines:
        errs += check_rungs("%s/%s" % (prog_name, n), r, resolve, aoi_by)
    return errs
