#!/bin/bash
# Rigenera il progetto e lancia tutte le verifiche. Uso: ./run_all_checks.sh <originale.L5X> <uscita.L5X>
set -e
SRC=$1; OUT=$2
python3 fix8539_pallet.py "$SRC" "$OUT"
echo "== regole Studio 5000"; python3 rules5000.py "$OUT" "$SRC" | head -10
echo "== lint";        python3 lint8539.py | head -1
echo "== operandi";    python3 - "$OUT" <<'PY'
import sys, check8539
A=("VisionSystem_Cam1","VisionSystem_Cam2","VisionSystem_GeneralManagement","VisionSystem_CamRobot","VisionSystem_Palletizer","VisionSystem_PalletLabel","VisionSystem_PalletID")
prj,errs,rep=check8539.check(sys.argv[1], programs=("CPH2_RP4_OM_TeT","CPH2_RP4_OM_TeT_FastInput"), aois=A, skip_routines=())
print(len(errs),"errori"); print("\n".join(errs[:10]))
PY
echo "== unitari cassa";   python3 test_case_sim.py | tail -1
echo "== unitari pallet";  python3 test_pallet_sim.py | tail -1
echo "== fuzz cassa";      python3 fuzz_case.py "$OUT" | tail -7
echo "== fuzz pallet";     python3 fuzz_pallet.py "$OUT" | tail -9
echo "== integrazione";    python3 integ_test.py "$OUT" | grep -E "FAIL|prove"
echo "== abuso";           python3 chaos_test.py "$OUT" | tail -8
