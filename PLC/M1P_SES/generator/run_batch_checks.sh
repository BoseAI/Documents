#!/bin/bash
# Uso: ./run_batch_checks.sh PLC_di_partenza.L5X ../PLC_8539/_8539_PLC_V04_Batch.L5X
set -e
SRC="$1"; DST="$2"
python3 fix8539_batch.py "$SRC" "$DST"
echo "== regole Studio 5000"; python3 rules5000.py "$DST" "$SRC"
echo "== operandi"
python3 - "$DST" <<'PY'
import sys, check8539 as c
prj, errs, rep = c.check(sys.argv[1], programs=("CPH2_RP4_OM_BatchManagement", "CRS_OM_BatchManagement"), aois=())
errs = [e for e in errs if not e.startswith("OTE duplicato")]   # tag omonimi di programmi diversi
print(len(errs), "errori"); print("\n".join(errs))
PY
echo "== simulazione"; python3 test_batch_sim.py "$DST" | tail -3
