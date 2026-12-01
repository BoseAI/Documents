# PLC 8539 (K0600) – Software visione: modifiche V02 (fase 1, cartonatrice)

File: `_8539_PLC_V02_Cartonatrice.L5X` è il progetto completo, generato da `_8539_PLC.L5X` con
`generator/fix8539_case.py`. Si apre con Studio 5000 v38 tramite **File → Apri**, scegliendo il file .L5X.

Fase 1: zona 1 (Infeed, CIVS), zona 2 (Label, CLVS) e gestione dei modi di cartonatrice e pallet.
La fase 2 riguarda la parte pallet (`VisionSystem_Pallet`): la routine è stata solo spostata. **Non verifica ancora**, come nel progetto originale.

## 1. Routine del programma `CPH2_RP4_OM_TeT`

La vecchia routine unica `VisionSystem` è stata divisa per zone:

| Routine | Contenuto |
|---|---|
| `Main_VisionSystem` | Chiama le routine qui sotto, poi gestisce l'inibizione del ciclo e l'azzeramento `FLL` come prima |
| `VisionSystem_Modes` | AOI `VisionSystem_GeneralManagement`: selettore modi, bit modi cartonatrice e pallet, Print Data Transfer |
| `VisionSystem_Infeed` | Ready to Pack / Packing (A451, A452, A480), condizioni di zona, AOI `VisionSystem_Cam1` |
| `VisionSystem_Label` | Trigger della camera etichetta, condizioni zona etichettatura, A450, AOI `VisionSystem_Cam2`, uscita Clear Formed Case |
| `VisionSystem_Pallet` | Rung pallet originali, invariati salvo gli indici allarme spostati (vedi par. 4). **Fase 2** |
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
  - modi del pallet in `OM_TeT.OUT_Pal.xMode1..5Active`, copiati anche in `OUT_Machine.xMode1..4Active`, che le logiche RFID e pallet esistenti già leggono;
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

**Pallet (fase 2):**
- gli indici che collidevano con la cartonatrice sono stati spostati su A482–A492 (451→482, 453→483, 454→484, 455→485, 458→486, 459→487, 460→488, 462→489, 465→490, 466→491, 480→492) e MSG29→MSG33;
- i testi si definiscono in fase 2.

## 5. Parametri (tag di programma, da HMI come `Program:CPH2_RP4_OM_TeT.<nome>`)

| Tag | Default | Significato |
|---|---|---|
| `iPar_CIVS_NumberRetry` | 0 | Case Infeed Retry Input |
| `diPar_CIVS_TriggerDelay` | 0 ms | Trigger Delay Preset CIVS |
| `diPar_CIVS_DataValidTimeout` | 3000 ms | Data Valid Timer Preset CIVS |
| `diPar_CLVS_TriggerDelay` | 0 ms | Trigger Delay Preset CLVS |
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

Ai tag `OM_TeT`, `CM_VisionSystem` e alle istanze dei tre AOI sono stati tolti i valori salvati, perché la struttura è cambiata. All'import valgono i default: sono solo bit di processo.

## 7. Da fare / da confermare

1. **I/O fisici:** `OM_TeT.Physical_Input` e `Physical_Output` non sono ancora collegati agli I/O reali, come nel progetto originale.
2. **Emergenza → Clear Casepacker:** oggi usa `BB.St_Emergency_ImmediateStop`, che è attivo su ogni arresto immediato, non solo sul fungo. Da confermare il bit giusto.
3. **Cassa abortita:** con `OUT_CaseF.xCaseAbortedForwardProcess` la riempitrice deve chiudere la cassa senza altri strati. Oggi questo bit inibisce solo il trigger camera (`xCamRowTriggerInhibition`), quindi la logica della riempitrice va integrata.
4. **Clear verso il SES:** partono solo dopo il reset allarmi dell'operatore con la zona vuota, come chiede la specifica (par. 9.1.2).
5. **Pallet (fase 2):** la routine `VisionSystem_Pallet` non verifica, come nell'originale. Finché non la correggiamo il progetto non si scarica, a meno di cancellarla.
6. **Prove:** le prove sono state fatte con un simulatore ladder sugli scenari della specifica (`generator/test_case_sim.py`) e con il controllo degli operandi (`generator/check8539.py`). L'import e la verifica in Studio 5000 vanno fatti sul PC con Studio 5000.
