# 8539 – V04: Batch Management secondo M1P IDAP Interface Spec v1.1

File: `_8539_PLC_V04_Batch.L5X`, generato da `generator/fix8539_batch.py` partendo dal PLC `_8539_PLC_V03_Visione.L5X` aggiornato da Mattia (02-12-2026).
Riferimento: *M1P IDAP Interface Spec v1.1*, par. 4 (Batch Management), 4.3 (HMI), 6.2 (Heartbeat), 7 (PackML per TrakSys).

## 1. Cosa non andava nel programma precedente

Il vecchio `CPH2_RP4_OM_BatchManagement` arrivava da un'altra macchina e sulla 8539 non poteva funzionare:

- **Tag inesistenti (56 operandi).** Mancavano:
  - `OM_BatchManagement.*` (sequenza);
  - i sensori `IN.B1700_01_NC`…;
  - `SizeWork.Pusher.ProductsEachRow`, `SizeWork.CaseF.*`;
  - i flag `OM_Interface.xAlarmsClassAOrClassB*`;
  - `OM_Serialization_HMI_PB`, `OM_ShiftCases_HMI.Pos3_Label`…;
  - il consenso `IN.T0130_02` del heartbeat.
- **Batch_Status oscillava.** Era vero solo con il codice 50. Quando la macchina diventava pronta per lo stop (codice 60) Batch_Status cadeva, quindi cadeva anche Ready_For_Batch_Stop, e il codice tornava a 50: il ciclo si ripeteva a ogni scan.
- **Timeout di caricamento.** Il timeout (5 s) contava solo con la pagina HMI 441 aperta, quindi in remoto non scadeva mai. La specifica chiede 15 s.
- **Numero formato.** Il numero formato passava dalla pagina HMI 441 (`St_iSizeChange_NewSize_Number` scritto solo con la pagina aperta).
- **Velocità da LMS.** La velocità arrivata dal LMS veniva scritta subito nell'archivio ricette (`Size[n].General.WorkSpeed`), senza alcun controllo.
- **Comandi del LMS.** I comandi del LMS non venivano mai azzerati dalla macchina. Start e stop erano accettati sia da HMI sia da LMS in qualunque modo (la specifica vuole: Local solo da HMI, Remote solo da LMS).
- **Cosa mancava della specifica:**
  - Batch_Mode e Equipment_Rebooted_InBatch;
  - Historian Offline mode;
  - il blocco di start/stop con allarme historian;
  - "IPC raccolti" e "nessun EVC in corso" per lo stop;
  - il controllo che i registri siano vuoti per Ready_For_Batch_Start (v1.1).
- **Heartbeat.** La PLC non pubblicava `Watchdog.IN` (i secondi venivano letti ma non scritti da nessuna parte) e mancava `OUTIN`.
- **Testi degli allarmi.** A510/A511 non avevano testo; il messaggio usato (M046) aveva il testo "Optel – Reference Mode Active".

## 2. Nuova struttura

Programma `CPH2_RP4_OM_BatchManagement` (cartonatrice + pallettizzatore) e nuovo `CRS_OM_BatchManagement` (duplicato per il CRS con i tag `*_CRS`, schedulato nella MainTask subito dopo). Le routine sono:

| Routine | Contenuto |
|---|---|
| Main | richiami |
| BatchManual | pulsanti HMI: abilitazione, Local/Remote, Historian Offline, Load/Start/Stop locali |
| BatchConditions | macchina vuota, allarmi critici, historian, registri vuoti, validità dei dati, Ready_For_Batch_Start / Stop |
| BatchSequence | sequenza `iStep` |
| BatchInterlocks | segnali al LMS, BatchStatusCode, stato HMI, inibizioni, warning |
| HeartBeat (solo CPH2) | heartbeat historian (unico per la PLC) |
| DataToScada (solo CPH2) | `IMA_SCADA_EM`: contatori, batch, stato e modo macchina |

### 2.1 Sequenza

| iStep | BatchStatusCode | Stato |
|---|---|---|
| 0 | 0 | controllo batch disabilitato |
| 10 | 10 / 20 | fuori batch; 20 = condizioni di caricamento presenti |
| 30–33 | 30 | caricamento ricetta: cambio formato (sempre eseguito, ricarica l'archivio), modalità di serializzazione, Confirmation |
| 40 | 40 | Batch_Recipe_Loaded_Verify_Data, attesa start entro 15 s |
| 50 | 50 / 60 | in batch; 60 = Ready_For_Batch_Stop |
| 70 | 70 | stop: Batch_Stop_Initiated per 30 s (solo historian ONLINE) |

**BATCHSTATUS_SEQUENCE (HMI) = BatchStatusCode / 10.** Il valore 3 ("Loading recipe") è nuovo: va aggiunto alla lista dei testi HMI.

### 2.2 Interfaccia LMS (UDT `LMS_Data`, `LMS_Data_CRS`)

I nomi seguono la specifica v1.1: `Batch_Mode`, `Load_Recipe_Data`, `Batch_Status`, `Ready_For_Batch_Start`, `Batch_Recipe_Loaded_Verify_Data`, `Cmd_Start_Batch`, `Ready_For_Batch_Stop`, `Cmd_End_Batch`, `Batch_Stop_Initiated`, `Equipment_Rebooted_InBatch`, più `BatchStatusCode`.
- I membri `BatchStatus`, `CmdStartBatch` e `CmdEndBatch` sono stati rinominati: **la configurazione OPC del LMS va allineata.**
- I dati di `BatchInterface` tornano ai valori di default all'import.

Registri Pending / Confirmation (tutti STRING, come la specifica):

| Campo | CPH2 | CRS | Uso |
|---|---|---|---|
| Recipe_Number | ✔ | ✔ | formato cartonatrice `Size[1..63]` / CRS `Size_CRS[1..63]` |
| Pallet_Recipe_Number | ✔ | – | formato pallet `PAL_Size[1..63]` (risposta: "due numeri dal LMS") |
| Serialization_Mode | ✔ | – | 0..6 → `OM_TeT_HMI_PB.iSelSerializationMode` (parametro critico da GPM) |
| Batch_CycleID | ✔ | ✔ | PAW |
| Batch_ID | ✔ | ✔ | MES (obbligatorio) |
| ProductID | ✔ | ✔ | MES (obbligatorio) |

**Campi tolti:**
- Temp_Alarm_Setpoint (come deciso);
- i vecchi parametri dell'altra macchina: prodotti per fila, timer N449/451/452, vuoto CHA/CHB/CHC, WorkSpeed.

**Controllo dei dati.**
- I numeri sono validi solo se scritti in forma canonica ("7", non "07" né "7a"): così la Confirmation, ricostruita dai valori realmente attivi in macchina, risulta identica al Pending.
- Il formato deve esistere nell'archivio (WorkingCode non vuoto).
- Con il database prodotti attivo (`UM_Config.PAL.Pal_Enable`) il cambio formato richiede `PAL_diAuxProductNumber > 0`.

**Confirmation.** Viene scritta dai valori attivi:
- `St_iActualWorkingSize_Number` di cartonatrice e pallet;
- `OM_TeT.OUT_Machine.iActualWorkingMode`;
- gli ID copiati dai dati interni.

### 2.3 Comportamenti

- **Local / Remote.**
  - In Remote: Load, Start e End solo dal LMS.
  - In Local: solo dai pulsanti HMI, con i dati inseriti a mano nei Pending.
  - Un comando arrivato nello stato o nel modo sbagliato viene annullato e da HMI dà M012. Così un comando vecchio non può agire più tardi.
- **Cambi di stato bloccati.** Il cambio Local/Remote e la disabilitazione del controllo batch sono rifiutati con il ciclo automatico attivo o con un batch in corso.
- **Al primo scan.** Il controllo batch viene sempre riabilitato; il modo Local/Remote invece resta quello impostato.
- **Fuori batch** (controllo abilitato) è inibito solo il ciclo automatico, con M047 / M042 CRS. I manuali restano liberi.
- **In batch:**
  - il cambio formato è inibito;
  - il selettore di serializzazione viene riportato al valore del batch.
- **Contatori.** Vengono azzerati allo start e allo stop (impulso su `OM_Interface.xRq_ResetCounters_BatchManagement` / `_CRS`).
- **Riavvio.**
  - In batch e in Remote viene impostato `Equipment_Rebooted_InBatch` (lo azzera il MES); dati e contatori restano.
  - Un caricamento interrotto dal riavvio viene annullato.
  - Sulla 8539 non ci sono dispositivi a cui ri-inviare i dati: la modalità di serializzazione è nel PLC e resta.
- **Historian.**
  - `CPK_historian.IN` = secondi (Watchdog.IN); `HS` = Watchdog.OUT scritto dal PI; `OUTIN` = copia di HS.
  - Allarme se HS resta fermo per `diPar_HistorianTimeout` (default 300 s come prima; l'esempio della specifica usa 60 s).
  - L'Historian Offline mode (pulsante HMI ad accesso riservato) toglie il blocco a start/stop e non invia Batch_Stop_Initiated.

### 2.4 Allarmi, warning, messaggi (indici liberi o usati solo dal vecchio batch)

| CPH2 | CRS | Testo |
|---|---|---|
| A510 | A302 | Batch: recipe load failed (Pending data not valid or format change failed) |
| A512 | A303 | Batch: start command not received within recipe load timeout |
| A511 | A304 | Historian heartbeat lost |
| W061 | W061 | Historian Offline mode active |
| W084 / W085 / W086 | stessi | Batch control enabled Local / Remote / disabled |
| M047 | M042 | Batch not started: automatic cycle inhibited |

M046 non è più usato dal batch.

### 2.5 Parametri (tag di programma)

| Tag | Default | Uso |
|---|---|---|
| diPar_VerifyTimeout | 15000 ms | attesa di Cmd_Start_Batch (specifica) |
| diPar_LoadTimeout | 120000 ms | durata massima del cambio formato |
| diPar_StopInitiatedTime | 30000 ms | durata di Batch_Stop_Initiated |
| diPar_HistorianTimeout | 300000 ms | heartbeat historian (solo CPH2) |

## 3. Da fare / verificare in macchina

1. **Flag da popolare** in `OM_Interface` e `OM_Interface_CRS`:
   - `xAlarmsClassAOrClassBActive` e `xAlarmsClassAOrClassBNotAck` (severity 501..1000, App. E; c'è già `SEVERITY_Alarm_Configuration[]`);
   - `xEVCInProgress`;
   - `xIPCNotCollected`.

   A 0 non bloccano nulla.
2. **Macchina vuota CPH2:** verificare i segnali usati in `BatchConditions`:
   - `IN.B1700_02` (presenza prodotto all'ingresso, come in EmptyMachine);
   - `UM_HMI.PalWorkData.St_iActualLayersPerPallet` / `St_iActualCasesPerLayer` (pallet in corso);
   - `OM_Interface.Pal_xRobot_HeadBusy`, `Pal_xProductPresence`;
   - i bit `OM_TeT.OUT_Pal.xPalletCompletePending` / `xPalletLabelPending` / `xPalletAggregationInProgress`.

   **CRS:** solo `OM_CRS_HMI.CRS_Empty`.
3. **Due numeri dal LMS:** il database prodotti (`PAL_Products_DataBase`) non viene usato. Il nome prodotto mostrato da HMI resta quello di `PAL_diAuxProductNumber`, che deve essere > 0. Inoltre la pagina HMI 10, se aperta, riscrive `St_iSizeChange_NewSize_Number`: non tenerla aperta durante il caricamento.
4. **HMI** (pagina batch):
   - nuovi `Rq_/St_HistorianOfflineMode`, `St_xMachineEmpty`, `St_xHistorianAlarm`, `St_xPendingDataValid`;
   - testo per BATCHSTATUS_SEQUENCE = 3;
   - ingresso manuale dei Pending in Local;
   - pagine e pulsanti CRS su `OM_BatchManagement_HMI_PB_CRS`.
5. **OPC / LMS:** nuovi nomi dei membri `LMS_Data`, nuovo tag `BatchInterface_CRS`. Concordare con Lilly i nomi della struttura (la specifica la chiama `LMS_Batch` / `Batch_DATA`).
6. **SCADA / TrakSys:** `Sts_Machine_State` 7 = Starved, 8 = Blocked (richiesti dal par. 7): valori da concordare. "Held" (3) non è più usato.
7. `Core_HMI.PB.St_xOptGr_BatchManagementEnabling` (gestione batch del core in UM_Machine/MachineStatus) deve restare disattivato, altrimenti il RUN richiede anche il batch del core.
8. **Già nel programma esistente, non toccato:** in `OM_Option/EmptyMachine` il rung 5 fa `OTL(OM_Empty.xNoCasesPresence)` ma nessuno lo resetta.

## 4. Prove eseguite

`generator/run_batch_checks.sh`, tutte sul file L5X generato:

- **Regole di import Studio 5000** (`rules5000.py`): 0 problemi.
- **Operandi** (`check8539.py` sui due programmi): tutti esistenti nel progetto. Restano segnalati solo i tag omonimi di CPH2 e CRS, che sono tag di programma distinti.
- **Simulazione** (`test_batch_sim.py`, 92 controlli, 0 falliti) delle routine reali, con LMS, cambio formato e selettore simulati. Scenari:
  - batch remoto completo;
  - nessuna oscillazione di Batch_Status;
  - Recipe Load Timeout a 15 s;
  - 8 casi di dati non validi;
  - cambio formato fallito e Load con macchina in automatico;
  - riavvio in batch e durante il caricamento, in Remote e in Local;
  - modo Local con comandi LMS ignorati;
  - historian perso e Offline mode;
  - flag critici / EVC / IPC e segnali di macchina vuota;
  - controllo disabilitato;
  - heartbeat;
  - CRS (start/stop, formato inesistente, timeout, allarme historian).
- **Confronto con il PLC di partenza:** cambiano solo il programma Batch CPH2 (più il nuovo CRS), le UDT LMS / HMI batch / historian / OM_Interface, i testi di ALRM/WRNG/MSG e la schedulazione. Tutto il resto è identico.

## 5. V06 (03-12-2026) – partendo dal V05 di Mattia

File: `_8539_PLC_V06_Batch.L5X` (`generator/fix8539_batch.py` sul V05, `run_batch_checks.sh V05 V06`).

- **Due modalità di serializzazione.** Nei registri Pending/Confirmation di CPH2 il campo `Serialization_Mode` è sostituito da due campi STRING:
  - `Case_Serialization_Mode` (cartonatrice C1..C3: "1".."3");
  - `Pallet_Serialization_Mode` (pallettizzatore P1..P5: "1".."5").

  La coppia viene convertita nel valore 0..6 del selettore unico `OM_TeT_HMI_PB.iSelSerializationMode`:

  | Selettore | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|---|
  | Cartonatrice / Pallet | C3/P5 | C1/P1 | C1/P3 | C2/P1 | C2/P3 | C3/P2 | C3/P4 |

  Una coppia non prevista (es. C1/P2) rende i dati non validi (A510).

  La Confirmation riscrive i due campi dalla modalità realmente attiva nel Vision System (`OM_TeT.OUT_Machine.iActualWorkingMode` divisa in cartonatrice/pallettizzatore). Se il Vision System non accetta la modalità, Verify_Data non arriva e scatta il timeout di caricamento (A510).
- **LIM → LIMIT.** Nel testo L5X l'istruzione si chiama LIMIT. Ripristinati con LIMIT i due rung tolti nel V05: indici protetti e `xPendingValid`, senza il quale il Load non viene mai accettato. Anche il CRS usa ora LIMIT. `rules5000.py` segnala i nomi non validi (LIM, MOV, EQU, NEQ, GRT, LES, GEQ, LEQ).
- **Modifiche di Mattia nel V05, mantenute:**
  - abilitazione forzata al primo scan solo con `DB_Force.Bit[10]` (solo CPH2; il CRS resta con `S:FS`);
  - segnali di macchina vuota ridotti: posizioni Pos1..Pos4_Outfeed + Pos_Robot, senza `St_iActualProductNumber`; pallettizzatore solo con `Pal_xRobot_HeadBusy`.
- **Prove:**
  - regole di import: 0 problemi;
  - operandi: 0 errori;
  - simulazione: 107 controlli, 0 falliti, comprese le 7 coppie ammesse, 7 casi di modalità non valide, il Vision System che non accetta la modalità e `DB_Force.Bit[10]` al riavvio.
- **Rispetto al V05 cambiano solo:**
  - i programmi Batch CPH2 e CRS;
  - l'UDT `LMS_VBD`;
  - i dati di default di `BatchInterface` / `BatchInterface_CRS`.

  `LMS_VBD` cambia struttura, quindi la configurazione OPC del LMS va aggiornata con i due nuovi campi.
