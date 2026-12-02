# PLC 8539 (K0600) – Software visione: modifiche V03 (cartonatrice + pallettizzatore)

File: `_8539_PLC_V03_Visione.L5X` è il progetto completo, generato da `_8539_PLC.L5X` con
`generator/fix8539_pallet.py`, che include la fase 1 (`fix8539_case.py`).
Si apre con Studio 5000 v38 tramite **File → Apri**, scegliendo il file .L5X.

- **Fase 1:** zona 1 (Infeed, CIVS), zona 2 (Label, CLVS) e gestione dei modi di cartonatrice e pallet.
- **Fase 2:** zona 3 (pallettizzatore) secondo la specifica pallet v2.0. Vedi il par. 8.

## 1. Routine del programma `CPH2_RP4_OM_TeT`

La vecchia routine unica `VisionSystem` è stata divisa per zone:

| Routine | Contenuto |
|---|---|
| `Main_VisionSystem` | Chiama le routine qui sotto, poi gestisce l'inibizione del ciclo e l'azzeramento `FLL` come prima |
| `VisionSystem_Modes` | AOI `VisionSystem_GeneralManagement`: selettore modi, bit modi cartonatrice e pallet, Print Data Transfer |
| `VisionSystem_Infeed` | Ready to Pack / Packing (A451, A452, A480), condizioni di zona, AOI `VisionSystem_Cam1` |
| `VisionSystem_Label` | Trigger della camera etichetta, condizioni zona etichettatura, A450, AOI `VisionSystem_Cam2`, uscita Clear Formed Case |
| `VisionSystem_Pallet` | Pulsanti HMI pallet, telecamera ingresso pallet, segnali di pallettizzazione, commissioning, etichetta pallet, Pallet ID / RFID, esito sui pallet (par. 8) |
| `VisionSystem_CounterSignal` | Invariata |

## 2. Modi di funzionamento (selettore unico `OM_TeT_HMI_PB.iSelSerializationMode`)

| Valore | Cartonatrice | Pallet | Prodotto |
|---|---|---|---|
| 0 | Modo 3 (SES disabilitato) | Modo 5 (SES disabilitato) | – |
| 1 | Modo 1 (CIVS + stampante + CLVS) | Modo 1 (scanner etichetta pallet) | serializzato |
| 2 | Modo 1 | Modo 3 (RFID + aggregazione MES) | serializzato |
| 3 | Modo 2 (CIVS + stampante, senza CLVS) | Modo 1 | serializzato |
| 4 | Modo 2 | Modo 3 | serializzato |
| 5 | Modo 3 | Modo 2 | non serializzato |
| 6 | Modo 3 | Modo 4 (RFID) | non serializzato |

- **Cambio modo:**
  - viene accettato solo a ciclo automatico fermo;
  - con il SES della cartonatrice attivo genera un Clear Casepacker.
- **Valore fuori 0..6:** A470 e tutto disabilitato.
- **Bit prodotti:**
  - modi della cartonatrice in `OM_TeT.OUT_Machine.xCaseMode1..3Active`;
  - modi del pallet in `OM_TeT.OUT_Pal.xMode1..5Active` (numerazione della specifica v2.0); i vecchi `OUT_Machine.xMode1..4Active` non sono più usati (vedi par. 8.3);
  - più `xCaseInfeedVisionEnabled`, `xCaseLabelVisionEnabled`, `xSerializedProduct`, `xPalletSESEnabled` e `iActualWorkingMode`.
- **Valore 0:** resta "SES disabilitato", quindi le righe HMI che controllano `= 0` funzionano ancora.
- **Programma `EM_PAL_T102/Config`:** le due righe con `iSelSerializationMode = 3` ora usano `OM_TeT.OUT_Machine.xSerializedProduct`.
- **HMI:** va aggiornata la pagina di selezione modo con i valori 0..6.

## 3. Correzioni principali

**Cam1 – Case Infeed Vision System**
- **Timeout e allarmi bloccati alti:** i timeout ora partono davvero, perché scrivono `.I_xSensor` e non più `.Q_xSensor`. Allarmi per segnale bloccato alto su Layer Passed, Layer Data Valid e Case Passed (par. 8.3.3).
- **Retry (par. 8.1.3–8.1.4):** nuovo trigger senza Layer Confirmed. Un retry riuscito non scarta la cassa. A retry esauriti: Layer Confirmed, poi `OUT_CaseF.xCaseAbortedForwardProcess`, la cassa prosegue senza altri strati.
- **Case Passed:** letto in una finestra (200 ms) sul fronte di discesa di Packing. Timeout A465 se Packing non scende dopo l'ultimo strato.
- **Clear Pending Case / Clear Formed Case / Clear Casepacker:**
  - escono una sola volta, quando la zona è vuota e l'operatore resetta l'allarme (A467, A468, A469);
  - Clear Casepacker scatta su:
    - first scan (rete o reboot);
    - emergenza;
    - abilitazione camera;
    - cambio formato;
    - cambio modo;
    - caduta di Packing a metà cassa (A480);
    - caduta di Station Ready della CLVS.
- **Clear Casepacker:** ora è un'uscita vera, `PQ_HW_xClearCasepacker` → `Physical_Output.xClearCasePacker`.
- **Uscita "elaborazione in corso":** ora va su `OUT_CaseF.xCameraRowElaborationInProgress`, che è il bit letto dall'inibizione trigger.
- **Stop di fase:** su `BB.Rq_EmergencyPhaseStop`; prima era sullo stato `St_Emergency_PhaseStop`.

**Cam2 – Case Label Vision System**
- **Tabella 6.2.2.8:**

  | Pass/Fail | SDF | Esito |
  |---|---|---|
  | alto | alto | buona |
  | alto | basso | stop + A462 + scarto |
  | basso | qualsiasi | scarto |

- **Data Valid mancante:** warning W026 e scarto, senza stop (par. 8.2.4).
- **Timeout:** prima scattavano subito, perché il filtro era usato come TOF invece che come TON.
- **Zona etichettatura:** genera **Clear Formed Case**. Il segnale extra "Clear Labeling Zone" non è più usato. Tolta la doppia bobina su `xClearFormedCaseZone`.
- **Consecutive faults:** passa ad A464; prima condivideva A462.

**Print Data Transfer Trigger** (`Physical_Output.xCaseLabelDownload`): ora parte 1 s dopo la caduta di Ready to Pack (parametro), cioè prima della chiudicartoni (par. 6.2.1.3). Prima partiva al passaggio verso l'etichettatrice.

**Consenso discesa elevatore:**
- `OUT_CaseF.xLifterDescentConsent` viene settato al Layer Confirmed e resettato alla richiesta di foto successiva;
- la riempitrice lo aspetta già quando è attivo `UM_Config.CP.TeTWithFeedbackEachLayer`;
- prima non lo scriveva nessuno.

## 4. Allarmi (testi in inglese nei commenti di `ALRM` / `WRNG`)

Tutti nel blocco riservato al T&T A449–A504. Nessun indice usato da altre parti della macchina è stato toccato.

| Indice | Testo |
|---|---|
| A450 | Vision system: Anomaly presence data inside labeler's data buffer (invariato, ora memorizzato) |
| A451 | Case Infeed Vision System Station Not Ready ('Packing' not received after 'Ready to Pack') |
| A452 | Case Infeed Vision System: 'Packing' signal went unexpectedly high |
| A453 | Case Infeed Vision System Timing Fault ('Layer Data Valid' not received) |
| A454 | Case Infeed Vision System: 'Layer Data Valid' signal unexpected |
| A455 | Case Infeed Vision System Layer Passed Result Signal Error (stuck high) |
| A456 | Case Infeed Vision System Case Passed Signal Error (stuck high) |
| A457 | Case Infeed Vision System Consecutive Faults |
| A458 | Case Label Vision System Not Ready |
| A459 | Case Label Vision System Data Valid Signal Error (stuck high) |
| A460 | Case Label Vision System: 'Data Valid' signal unexpected |
| A461 | Case Label Vision System Pass/Fail Result Signal Error (stuck high) |
| A462 | Case Label Serialization Data Failure |
| A463 | Case Infeed Vision System Layer Data Valid Signal Error (stuck high) – **nuovo** |
| A464 | Case Label Vision System Consecutive Faults – **nuovo** |
| A465 | Case Infeed Vision System: 'Packing' not dropped after last 'Layer Confirmed' – **nuovo** |
| A466 | Case Label Vision System Serialization Data Failure Signal Error (stuck high) |
| A467 | Remove Case from Packing Position (Clear Pending Case) – **nuovo** |
| A468 | Remove Case from Formed Case area (Clear Formed Case) – **nuovo** |
| A469 | Clear Casepacker: remove all in-process and formed cases – **nuovo** |
| A470 | Vision system: invalid working mode selection – **nuovo** |
| A480 | Case Infeed Vision System: 'Packing' signal went unexpectedly low (Clear Casepacker) |
| W026 | Case Label Vision System Timing Fault ('Data Valid' not received, case ejected) – **nuovo** |
| W050 | Vision system disabled |

Gli allarmi sono memorizzati negli AOI. Si resettano con `BB.Alarm_ResetRisingEdge` quando la condizione è rientrata.

Gli allarmi del pallettizzatore sono nel par. 8.4.

## 5. Parametri (tag di programma, da HMI come `Program:CPH2_RP4_OM_TeT.<nome>`)

| Tag | Default | Significato |
|---|---|---|
| `iPar_CIVS_NumberRetry` | 0 | Case Infeed Retry Input |
| `diPar_CIVS_TriggerDelay` | 0 ms | Trigger Delay Preset CIVS |
| `diPar_CIVS_TriggerDuration` | 100 ms | Durata impulso trigger CIVS (TOFF, specifica 20–100 ms) |
| `diPar_CIVS_DataValidTimeout` | 3000 ms | Data Valid Timer Preset CIVS |
| `diPar_CLVS_TriggerDelay` | 0 ms | Trigger Delay Preset CLVS |
| `diPar_CLVS_TriggerDuration` | 100 ms | Durata impulso trigger CLVS (TOFF, specifica 20–100 ms) |
| `diPar_CLVS_DataValidTimeout` | 3000 ms | Data Valid Timer Preset CLVS |
| `diPar_SignalStuckHighTime` | 3000 ms | Segnale bloccato alto |
| `diPar_PrintDataTransferDelay` | 1000 ms | Ritardo Print Data Transfer dopo caduta Ready to Pack |

Casse KO consecutive: `SYS.N[54]` (CIVS) e `SYS.N[128]` (CLVS), come prima. Con 0 la funzione è disabilitata.

## 6. Membri UDT aggiunti

- `UDT_OM_TeT_OUT_Machine`:
  - `xCaseMode1Active`, `xCaseMode2Active`, `xCaseMode3Active`;
  - `xCaseInfeedVisionEnabled`, `xCaseLabelVisionEnabled`;
  - `xSerializedProduct`, `xPalletSESEnabled`;
  - `iActualWorkingMode`.
- `UDT_OM_TeT_IN_CaseF`: `xRqCleanFormedCaseZone`, `xRqClearCasepacker`.
- `UDT_OM_TeT_OUT_CaseF`: `xCaseAbortedForwardProcess`.
- `UDT_CM_VisionSystem`:
  - rinominati `xFillingClosingZoneProductPresence` → `xFillingZoneProductPresence` e `xFillingClosingZoneCleanNotCompleted` → `xFillingZoneCleanNotCompleted`;
  - aggiunti alcuni bit interni.

Altri membri aggiunti nella fase 2: vedi par. 8. Per i tag con struttura cambiata i valori salvati sono mantenuti (par. 8.6); solo le istanze degli AOI riscritti partono dai default.

## 7. Da fare / da confermare

1. **I/O fisici:**
   - gli ingressi dal SES si collegano nel programma `CPH2_RP4_OM_TeT_FastInput`, routine `Map_SES_Inputs`, sui bit `xRaw_...`; `OM_TeT.Physical_Input` dei segnali SES lo scrive solo la routine `Stretch_SES_Inputs`;
   - le uscite (`OM_TeT.Physical_Output`) si collegano come previsto, secondo lo schema elettrico, a fine lavoro (le collega Mattia).
2. **Emergenza → Clear Casepacker:** collegata a `BB.Rq_EmergencyImmediateStop` (fronte di salita), confermato.
3. **Cassa abortita:** bit `OUT_CaseF.xCaseAbortedForwardProcess` confermato. L'integrazione nella riempitrice (chiudere la cassa senza altri strati) va fatta lato macchina. Oggi il bit inibisce solo il trigger camera.
4. **Clear verso il SES:** Clear Pending, Clear Formed, Clear Casepacker e Clear Pallet partono solo dopo il reset allarmi dell'operatore con la zona vuota, come chiede la specifica (par. 9.1.2).
5. **Cassa persa dal robot:** `OM_TeT.IN_Pal.xCaseLost` (Case Dropped) va scritto dalla logica robot quando si perde la presa. Oggi nessuno lo scrive.
6. **HMI:**
   - pulsanti Clear Pallet, Partial Pallet e Release In Process Pallet;
   - parametri pallet (par. 8.5);
   - pagina modi 0..6.
7. **Prove:** fatte con un simulatore ladder sugli scenari delle due specifiche (`generator/test_case_sim.py`, `generator/test_pallet_sim.py`) e con il controllo degli operandi (`generator/check8539.py`: 0 errori nella parte visione, nessun errore nuovo nel resto del progetto). L'import e la verifica in Studio 5000 vanno fatti sul PC con Studio 5000.

## 8. Fase 2 – Pallettizzatore (specifica pallet v2.0)

### 8.1 Funzioni per modo pallet

| Funzione | Modo 1 | Modo 2 | Modo 3 | Modo 4 | Modo 5 |
|---|---|---|---|---|---|
| Telecamera ingresso pallet (PIVS) | sì | sì | sì | sì | – |
| Segnali di pallettizzazione (Case Picked … Pallet Complete, Clear Pallet) | sì | – | sì | – | – |
| Etichetta pallet con scanner manuale + stacklight | sì | – | – | – | – |
| Commissioning MES (Pass/Fail, Data Valid, MES Failure) | – | – | sì | – | – |
| Pallet ID RFID + Pallet Ready + eco LU1/LU2 + heartbeat | – | – | sì | sì | – |

Bit in `OM_TeT.OUT_Machine`:
- `xPalletSESEnabled`;
- `xPalletBuildSignalsEnabled`;
- `xPalletLabelEnabled`;
- `xPalletCommissioningEnabled`;
- `xPalletIDEnabled`.

### 8.2 AOI

| AOI | Contenuto |
|---|---|
| `VisionSystem_CamRobot` (riscritto) | PIVS: trigger quando il robot è in posizione di controllo, esito su `OUT_Pal.xPosProd1CheckOK/NoOK`. Data Valid mancante → scarto + W021. Caduta Station Ready a pallet in costruzione → Clear Pallet |
| `VisionSystem_Palletizer` (riscritto) | Case Picked, Case On Pallet (20 ms prima di Case Released), Case Released, Case Dropped, Partial Pallet Complete → Pallet Complete, Pallet Complete trattenuto finché manca l'esito del pallet precedente, commissioning (tabella 6.2.2.9), Clear Pallet |
| `VisionSystem_PalletLabel` (nuovo) | Scanner etichetta pallet: verde lampeggiante in attesa di scansione; dopo la scansione, luce fissa per 10 s su `OUT.P8062_02_1/2/3` (tabella 6.2.2.6) |
| `VisionSystem_PalletID` (nuovo) | Dopo la lettura RFID: Pallet Ready, eco `PAL_OEM.Pallet_LC_LU2` confrontata con LU1. Heartbeat HB1 (PLC) / HB2 (SES) con timeout di 2 s |

### 8.3 Collegamenti con la macchina

**Robot (`EM_PAL_T102/Cycle_AutoRobot_T102`):**
- il passo 35 (robot in posizione check) alza `IN_Pal.xRqTriggerCam1`: è la foto della camera pallet;
- i passi 36 e 37 leggono `OUT_Pal.xPosProd1CheckOK/NoOK` per decidere fra deposito e scarto;
- nei rung 17 e 18 la condizione `OUT_Machine.xTeTEnabled` (T&T cartonatrice) è stata sostituita da `xPalletSESEnabled`.

**`EM_PAL_Infeed_T121/Config`:**
- `xTeTMode3_Aggregation3Levels` era forzato a 0, quindi il robot non passava mai dalla camera;
- ora vale `OM_TeT.OUT_Machine.xPalletSESEnabled`.

**Lettori RFID (`OM_Option`, pallettizzazione e uscita):**
- erano abilitati con `OUT_Machine.xMode1/2Active`, che nessuno scriveva;
- ora usano `OUT_Machine.xPalletIDEnabled` (Modi 3 e 4, come la specifica);
- la lettura scrive LU1 come prima;
- la richiesta di lettura parte all'arrivo del pallet vuoto in Pos4.

**Segnali macchina usati:**

| Segnale verso il SES | Origine in macchina |
|---|---|
| Case Picked | Esito della camera ingresso pallet ricevuto (buono o KO), impulso `Q_xCaseInspected` di `VisionSystem_CamRobot` (par. 8.2–8.4). Senza Data Valid nessun Case Picked (par. 8.5) |
| Case On Pallet | `IN_Pal.xCaseOnPallet` |
| Case Released senza On Pallet | `IN_Pal.xCaseRejected` (che ora viene resettato) e `IN_Pal.xCaseInSampling` |
| Consenso ai Case Released | `CM_VisionSystem.xCaseKnownToSES`: si setta con Case Picked e si resetta con Released o Dropped. Una cassa mai ispezionata (Data Valid mancante, campionamento) viene scartata senza segnali al SES |
| Pallet Complete | `IN_Pal.xPalletComplete` (DO.x81 dal robot, ora resettato) o pulsante Release In Process Pallet |

**Clear Pallet** (`IN_Pal.xRqCleanPalletZone`), su:
- pulsante HMI;
- first scan;
- cambio modo;
- inizio lotto (`OM_BatchManagement_HMI_PB.St_StartBatch`);
- caduta di Station Ready;
- Pallet ID OPC Mismatch;
- MES Failure.

**Esito pallet:** nel registro pallet ci sono i nuovi `St_xPalletGood`, `St_xPalletBad` e `St_xPalletRFIDGood`. Il registro di questa macchina scorre Pos4 → Pos6 → `Pos_Prod_1`. Pos8 è un residuo del template: nessuno scrive la sua presenza. L'esito viene assegnato al pallet completo più vecchio che non ha ancora un esito: prima `Pos_Prod_1`, poi Pos6, poi Pos4.

**Luci uscita pallet:** sono riferite a Pos6 (da confermare). `OUT.P8062_01_x` non esiste fra le uscite, quindi le luci vanno su `Physical_Output.xPalletExitLightGreen` e `xPalletExitLightRed`, da collegare.

### 8.4 Allarmi pallet

| Indice | Testo |
|---|---|
| A471 | Pallet Infeed Vision System Station Not Ready |
| A472 | Case Dropped |
| A473 | Clear Pallet: remove in-process pallet and cases from palletizer (Unexpected product present) |
| A474 | Pallet ID OPC Mismatch |
| A475 | Pallet Infeed Vision System Result Stuck High |
| A476 | Pallet Infeed Vision System Timing Fault Stuck High |
| A477 | Pallet Commissioning Timing Fault |
| A478 | Pallet Level Machine to SES Heartbeat Timing Fault |
| A479 | Commissioned Pallet System Result Stuck High |
| A481 | Commissioned Pallet System Timing Fault Stuck High |
| A482 | Pallet Label Vision System Timing Fault |
| A483 | Pallet Label Vision System Result Stuck High |
| A484 | Pallet Label Vision System Timing Fault Stuck High |
| A485 | Pallet Label Vision System Serialization Data Failure Stuck High |
| A486 | Pallet MES Failure Stuck High |
| A487 | Pallet Infeed Vision System: 'Data Valid' signal unexpected |
| A488 | Commissioned Pallet: 'Data Valid' signal unexpected |
| W021 | Pallet Infeed Vision System Timing Fault ('Data Valid' not received, case ejected) |
| W022 | Pallet ID Timeout |
| W023 | MES Failure: Communication/Pallet Inventory Creation |
| W024 | Pallet Aggregation failure. Remove inventory from MES |
| W025 | Pallet Label not scanned within the Pallet Label Vision System window |
| M027 | Remove pallet from palletizing area (vision system working mode changed) |
| M028 | Good Pallet Label |
| M030 | Pallet Label - Serialization Data Failure |
| M032 | Pallet Label - Inspection Failed |
| M033 | Pallet Label waiting to be scanned |

A489–A492 restano liberi.

### 8.5 Parametri pallet (tag di programma)

| Tag | Default | Significato |
|---|---|---|
| `xHMI_RqClearPallet` | – | Pulsante Clear Pallet (solo a macchina ferma, altrimenti MSG12) |
| `xHMI_RqPartialPallet` | – | Pulsante Partial Pallet |
| `xHMI_RqReleasePalletInProcess` | – | Pulsante Release In Process Pallet |
| `diPar_PIVS_TriggerDelay` | 0 ms | Trigger Delay Preset PIVS |
| `diPar_PIVS_DataValidWindow` | 1000 ms | Data Valid Window PIVS |
| `diPar_PalletReadyWindow` | 5000 ms | Pallet Ready Window (eco LU2) |
| `diPar_CommissioningWindow` | 30000 ms | Pallet Commissioning Window Timeout |
| `diPar_PalletLabelWindow` | 600000 ms | Pallet Label Vision System Window Timeout |

I valori di default vanno concordati con Systech in FAT.

### 8.6 Tag con struttura cambiata

I tag con struttura cambiata sono `OM_TeT`, `CM_VisionSystem` e `OM_ShiftPalChange_HMI`. Nel file i valori sono stati mantenuti: è stato aggiornato il formato Decorated e tolto quello L5K, che è posizionale. Solo le istanze degli AOI riscritti partono dai valori di default.

## 9. Revisione completa e prove (V03 rev. 2)

### 9.1 Problemi trovati e corretti

| # | Dove | Problema | Correzione |
|---|---|---|---|
| 1 | Tutti gli ingressi SES | La specifica ammette impulsi di 20 ms. `CPH2_RP4_OM_TeT` gira nella MainTask continua, ultimo di 25 programmi: con scansione oltre 20 ms gli impulsi si perdono. Il simulatore lo ha confermato: con scansione di 25–45 ms si perdono esiti sia della camera strati sia della camera etichetta | Nuovo task periodico `TeT_FastTask` (5 ms, priorità 11, sotto il SafetyTask). Il programma `CPH2_RP4_OM_TeT_FastInput` mantiene ogni ingresso SES alto almeno `diPar_InputStretch` (50 ms, regolabile da 30 a 200 ms; deve essere almeno il doppio della scansione massima della MainTask) |
| 2 | Cam1, Cam2, CamRobot, commissioning, etichetta pallet | Esito letto solo nella scansione del fronte di salita del Data Valid: se Pass/Fail arrivava una scansione dopo, la cassa veniva scartata | Pass/Fail, SDF e Layer Passed vengono raccolti per tutto il tempo in cui il Data Valid è alto e valutati alla sua discesa |
| 3 | Palletizer | Il bit di fronte `Impulsi[5]` era usato sia da Case Released (OSF) sia da Case Dropped (ONS) | Bit separati |
| 4 | Palletizer | L'attesa dell'esito commissioning copriva solo il passo 1: durante il Data Valid poteva partire il Pallet Complete successivo, il cui esito andava perso (A488) | L'attesa copre tutti i passi diversi da 0 |
| 5 | Palletizer | Due eventi ravvicinati (Case Picked/Released/Dropped, Pallet Complete) potevano fondersi in un unico impulso lungo | Eventi in coda (contatori), impulsi sempre separati da almeno 50 ms |
| 6 | Etichetta pallet | La coda del Pass/Fail (100 ms) dopo un Data Valid breve (20 ms) veniva letta come "Pass/Fail senza Data Valid": A482 e arresto | Pass/Fail e SDF memorizzati solo sul fronte di salita |
| 7 | Etichetta pallet | Se si scansionava l'etichetta successiva entro 10 s, potevano restare accese due luci | Resta accesa solo la luce dell'ultimo esito |
| 8 | Routine pallet | Esito e luci di uscita usavano Pos8, dove in questa macchina non arriva mai un pallet | Usano `Pos_Prod_1`, Pos6 e Pos4 |
| 9 | Parametri HMI | Un timeout impostato a 0 farebbe scattare subito l'allarme o lo scarto su ogni cassa | Limiti minimi e valori di default nella routine `VisionSystem_Modes` |
| 10 | Rung RFID | Ramo misto uscita/condizione a metà rung (ripreso dall'originale) | Diviso in due rung |

### 9.2 Prove eseguite (tutte sul file .L5X generato)

Script in `generator/`. Si lanciano tutte con `run_all_checks.sh <originale.L5X> <uscita.L5X>`.

| Prova | Contenuto | Esito |
|---|---|---|
| `rules5000.py` | Regole di import di Studio 5000: nomi di al massimo 40 caratteri e validi, descrizioni sotto i 512 caratteri, rami con almeno due gambe, parentesi, `;` | 0 problemi nuovi |
| `check8539.py` | Esistenza di ogni operando, numero di operandi delle chiamate AOI, parentesi, OTE doppi. Il confronto sul resto del progetto dà 0 errori nuovi | 0 errori |
| `lint8539.py` | Rami che non finiscono con un'uscita, bit di fronte riusati, istanze timer/AOI chiamate due volte, OTE+OTL sullo stesso bit | 0 errori |
| `test_case_sim.py`, `test_pallet_sim.py` | Scenari della specifica uno per uno | tutti OK |
| `fuzz_case.py` | 900 casse con tempi del SES casuali dentro la specifica e ingressi sfasati di qualche ms. Scansione 1–15 ms senza task veloce e 5–45 ms con task veloce. Retry da 0 a 3, strati KO, tutte le combinazioni Pass/Fail–SDF | 0 errori |
| `fuzz_pallet.py` | Telecamera ingresso pallet (300 casse), 50 pallet con commissioning, Pallet ID (80 pallet, con mismatch e timeout), heartbeat con SES muto, etichetta pallet (60 scansioni) | 0 errori |
| `integ_test.py` | Routine vere (`Main_VisionSystem` + sottoroutine + task 5 ms) con modello di macchina e SES: modi da 0 a 9, Clear Casepacker all'avvio, ciclo cassa completo con Ready to Pack e Print Data Transfer, caduta di Packing, camera etichetta, Station Ready, robot + PIVS + Pallet Complete + commissioning + RFID/Pallet ID, heartbeat, pulsanti HMI | 0 errori |
| `chaos_test.py` | 4 × 120 s di ingressi casuali su ogni AOI (rumore, sequenze impossibili, first scan, disabilitazioni), poi calma + reset | Nessun impulso troppo lungo, nessun passo non valido, tutto torna a riposo |

### 9.3 Cosa non si può provare qui

- Import e verifica in Studio 5000 v38, compresa la firma safety, e prova sul PLC con il SES reale.
- Comportamenti di firmware che il simulatore presuppone:
  - TON con preset 0 che va in DN nella prima scansione (lo usa già `InputFilter` nel progetto originale);
  - confronto `EQ`/`NE` fra STRING (già usato nel progetto originale per LU1/LU2).
- La scansione massima reale della MainTask: va letta dalle proprietà del task e `diPar_InputStretch` va impostato almeno al doppio.

### 9.4 Correzioni dopo il primo import in Studio 5000 (02-12-2026)

| Errore di import | Causa | Correzione |
|---|---|---|
| `Description` di `VisionSystem_GeneralManagement` troppo lunga (e quindi "Data type does not exist" sulla sua istanza) | La descrizione era di 754 caratteri, il limite è 512 | Descrizione corta; la tabella dei modi resta nel commento del rung 0 |
| `VisionSystem_Infeed` rung 0: "Syntax error" (e a catena "Rung number is 0 or greater…" sui rung successivi) | Ramo `[ ... ]` con una sola gamba | Tolte le parentesi |
| `CPH2_RP4_OM_TeT_FastInput`: "Invalid name" | `Stretch_xCamLabelSerializationDataFailure` e `Stretch_xPalLabelSerializationDataFailure` avevano 41 caratteri (max 40) | Le istanze si chiamano `Filter_<segnale>` |

Il nuovo controllo `rules5000.py` riproduce esattamente questi errori sul file precedente; sul file corretto non trova problemi.

### 9.5 Case Picked (02-12-2026)

Prima Case Picked veniva dato al prelievo del robot. In tutti gli scenari della specifica (par. 8.2, 8.3, 8.4, 8.6) va invece dato **dopo l'esito della camera ingresso pallet**, sia per la cassa buona sia per quella KO. Corretto; aggiunte le prove d'integrazione per cassa buona, cassa KO e Data Valid mancante.

## 10. Ingressi e uscite SES (schema elettrico 4500 rev. 0.3)

I segnali del SES sono letti e scritti direttamente sui tag `IN.TeT_*` / `OUT.TeT_*`; i bit `xRaw_` non esistono più.
L'associazione `IN.TeT_* := Local:x:I.Data.n` e `Local:x:O.Data.n := OUT.TeT_*` è da fare a mano (MemInput/MemOutput non sono stati toccati).
Gli ingressi SES vanno associati nella routine `CPH2_RP4_OM_TeT_FastInput/Map_SES_Inputs` (task 5 ms), togliendoli da `UM_Machine/MemInput` che gira nella MainTask, altrimenti gli impulsi da 20 ms possono andare persi.

### 10.1 Ingressi

| Segnale SES | Tag | Schema 4500 |
|---|---|---|
| Packing (cassa ingresso) | IN.TeT_CP_INFEED_PACKING (già esistente) | **manca** |
| Layer Data Valid | IN.TeT_CP_INFEED_DATAVALID | Local:1:I.Data.21 |
| Layer Passed | IN.TeT_CP_INFEED_PASSFAIL | Local:1:I.Data.25 |
| Case Passed | IN.TeT_CP_INFEED_CASEPASSED | **manca** |
| Case Label Station Ready | IN.TeT_CP_LABEL_READY | Local:3:I.Data.10 |
| Case Label Data Valid | IN.TeT_CP_LABEL_DATAVALID | Local:3:I.Data.9 |
| Case Label Pass/Fail | IN.TeT_CP_LABEL_PASSFAIL | Local:1:I.Data.2 |
| Case Label Serialization Data Failure | IN.TeT_CP_LABEL_SER_DATAFAILURE | Local:3:I.Data.12 |
| Pallet Infeed Station Ready | IN.TeT_PAL_INFEED_READY (nuovo) | Local:1:I.Data.24 (oggi in MemInput su `_TeTReserved`) |
| Pallet Infeed Data Valid | IN.TeT_PAL_INFEED_DATAVALID | Local:1:I.Data.22 |
| Pallet Infeed Pass/Fail | IN.TeT_PAL_INFEED_PASSFAIL | Local:1:I.Data.26 |
| Commissioned Pallet Data Valid | IN.TeT_PAL_COMMIS_DATAVALID | Local:1:I.Data.28 |
| Commissioned Pallet Pass/Fail | IN.TeT_PAL_COMMIS_PASSFAIL (nuovo) | Local:2:I.Data.3 (oggi in MemInput su `_TeTReserved`) |
| Commissioned Pallet MES Failure | IN.TeT_PAL_COMMIS_MESFAILURE | Local:2:I.Data.5 |
| Pallet Label Pass/Fail | IN.TeT_PAL_LABEL_PASSFAIL (nuovo) | **manca** |
| Pallet Label Data Valid | IN.TeT_PAL_LABEL_DATAVALID (nuovo) | **manca** |
| Pallet Label Serialization Data Failure | IN.TeT_PAL_LABEL_SER_DATAFAILURE (nuovo) | **manca** |

In più sullo schema, non usati dalla specifica: CIVS Station Ready (IN.TeT_CP_INFEED_READY), Clear Accumulator ACK.

### 10.2 Uscite (routine VisionSystem_Outputs)

| Segnale SES | Tag | Schema 4500 |
|---|---|---|
| Print Data Transfer | OUT.TeT_PRINT_DATATRANSF_TRIGGER | sì |
| Trigger CIVS / CLVS / PIVS | OUT.K4500_02 / K4500_03 / K4500_04 | relè K4500.02/03/04 |
| Pallet Ready | OUT.TeT_PALLET_READY | sì |
| Pallet Complete / Partial Pallet Complete | OUT.TeT_PICK_SET_PALLETCOMPLETE / _PARTIALPALLETCOMPLETE | sì |
| Clear Pallet | OUT.TeT_CLEAR_PALLET | sì |
| Case Picked | OUT.TeT_PICK_SET_QTY1 | Pick Set Qty 1 |
| Case On Pallet / Released / Dropped | OUT.TeT_PICK_SET_ONPALLET / _RELEASED / _DROPPED | sì (in MemOutput 4:O.5 e 4:O.9 sono invertiti rispetto allo schema) |
| Ready to Pack, Layer Confirmed, Clear Pending Case, Clear Formed Case, Clear Casepacker | OUT.TeT_READY_TO_PACK, _LAYER_CONFIRMED, _CLEAR_PENDING_CASE, _CLEAR_FORMED_CASE, _CLEAR_CASEPACKER (nuovi) | **mancano** (libere: Local:5:O.Data.16, .18, .21) |
| Luci uscita pallet verde / rossa | OUT.TeT_PAL_EXIT_LIGHT_GREEN / _RED (nuovi) | **mancano** |

In più sullo schema, non usate dalla specifica: Item In Row, Row Complete, Layer In Case, Layer Complete, Layer Release, Clear Case, Case Complete, Clear Row, Clear Layer, Pick Set Qty 2–4, Clear Accumulator, Clear Pallet In-Progress.

### 10.3 Correzione import (02-12-2026)

`TeT_CP_INFEED_PACKING` esisteva già in UDT_UM_IN ed era stato aggiunto una seconda volta: il membro duplicato faceva fallire UDT_UM_IN, quindi il tag `IN` e tutte le routine che lo usano (circa 800 errori). Tolto il duplicato; il generatore ora si ferma se un membro esiste già e `rules5000.py` controlla i nomi duplicati (UDT, AOI, tag, routine, dati dei tag). Verificato che i dati di IN, IN_Clear, OUT, OUT_Clear corrispondono ai rispettivi UDT e che MemInput/MemOutput sono identiche all'originale.
