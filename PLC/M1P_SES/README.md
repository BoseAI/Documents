# M1P – Interfaccia PAC ↔ SES Systech Sentri 2 (Studio 5000 v36)

Autore: Mattia Boselli
Specifiche di riferimento:
- SRL-BP-IDAP-M1P-CASE-PBL-OEM-INTERFACE-SPEC v1.0 (Case Level Pack By Layer)
- SRL-BP-IDAP-M1P-PALLET-OEM-INTERFACE-SPEC v2.0 (Pallet, No Multipick, LU Read, Autocommission)

Stile ripreso da `OM_TeT_Program.L5X`: AOI in Ladder, prefissi `PI_HW_`/`PQ_HW_`, `I_`/`Q_`/`iq_`,
sequenze con `iStep`, timer `T1..Tn`, impulsi con `ONS`/`TOF`/`OSF`.

## File

| File | Contenuto |
|---|---|
| `SES_Case_M1P.L5X` | Programma per il controllore Case Packer: 3 AOI, 7 UDT, 4 routine |
| `SES_Pallet_M1P.L5X` | Programma per il controllore Pallettizzatore: 5 AOI, 8 UDT, tag controller `PAL_OEM`, 4 routine |
| `generator/` | Script Python che generano e verificano gli L5X (per modifiche future) |

## Import

In Studio 5000: tasto destro su *Tasks → MainTask* → **Add → Import Program…** → scegliere il file L5X.
Se nel progetto esiste già `UDT_PAL_OEM` (stessa struttura) scegliere *Use Existing*.

## Struttura di ogni programma

| Tag | Uso |
|---|---|
| `SES_IN` | Ingressi fisici dal SES/stampante: **da copiare dagli ingressi di campo** |
| `SES_OUT` | Uscite fisiche verso SES/telecamere/stampante/stacklight: **da copiare sulle uscite di campo** |
| `SES_Mach` | Interfaccia con la logica macchina: richieste `IN`, stati e impulsi `OUT` |
| `SES_Par` | Parametri HMI (timeout, retry, modo). Se un timeout vale 0 viene caricato un default |
| `SES_Alm` | Un bit per ogni allarme/warning della tabella 9.1.1, da collegare all'array allarmi |
| `SES_Cnt` | Contatori par. 9.1.3 (da esporre in OPC UA in sola lettura) |
| `SES_Evt` | Impulsi di un ciclo (esiti) usati dai contatori |

Routine: `Main` → `R01_Modes` (modi di funzionamento) → `R02_SES_Interface` (chiamate AOI) → `R03_Counters`.

`SES_Mach.xRqPhaseStop` viene settato (OTL) dagli AOI: va portato nella richiesta di arresto
macchina e resettato dalla logica macchina.

## CASE – cosa deve fornire la macchina (`SES_Mach`)

| Bit | Quando va alto |
|---|---|
| `xRqReadyToPack` | Cassa vuota in posizione e cartoni davanti allo spintore |
| `xRqLayerTrigger` | Strato inserito e spintore arretrato (spingere solo con `xReadyForLayerTrigger`) |
| `xCaseOutOfPackPosition` | Cassa uscita dalla posizione di riempimento |
| `xRqPrintDataTransfer` | Cassa prima della chiudicartoni (se `xPrintDataPending` resta alto, non chiudere) |
| `xRqCasePrint` / `xRqCLVSTrigger` | Fotocellule stazione etichettatura / CLVS |
| `xCaseAtLabelStation`, `xCasesInMachine` | Presenza casse |
| `xRqClearPendingCase` / `xRqClearFormedCase` / `xRqClearCasepacker` | Settate dalla logica di svuotamento; gli AOI le resettano dopo l'invio |
| `xClearPermission` | Prodotto rimosso e allarme resettato |

Esiti: `xCaseAborted` (chiudere la cassa senza altri strati), `xCaseGood`/`xCaseBad`, `xRqEject` (scarto CLVS),
`xStartInhibit`.

## PALLET – cosa deve fornire la macchina (`SES_Mach`)

| Bit | Quando va alto |
|---|---|
| `xRqPIVSTrigger` | Cassa in posizione di ispezione PIVS |
| `xCasePicked` / `xCaseDepositedOnPallet` / `xCaseReleasedNotOnPallet` / `xCaseDropped` | Eventi robot |
| `xRqPalletComplete` | Capacità raggiunta oppure pulsante *Release In Process Pallet* |
| `xRqPartialPallet` | Pulsante *Partial Pallet* (solo a macchina ferma) |
| `xRFIDReadOK` / `xRFIDReadFailed` + tag `sRFIDPalletID` | Esito della lettura RFID (prima di posare qualsiasi cassa) |
| `xRqClearPallet` | Cambio modo, inizio lotto, rimozione pallet da Area 1/2, pulsante HMI |
| `xClearPermission` | Area 1/2 svuotate |

Esiti: `xPIVS_CaseGood`/`xPIVS_RqEject`, `xPalletIDGood`/`xPalletIDBad`, `xPalletAccepted`/`xPalletRejected`,
`xPalletLabelPending`.

## Scelte da verificare con Lilly/Systech

1. **Serialization Data Failure** è trattato come "alto = dati OK" (tabelle 6.2.2.8 CASE e 6.2.2.6 PALLET).
2. **Segnali di pallettizzazione** (Case Picked, On Pallet, Released, Dropped, Pallet Complete…) attivi nei Modi 1 e 3;
   la tabella 6.1 li elenca anche per i Modi 2 e 4, i par. 4.2/7.2/7.4 dicono "nessun altro segnale al SES".
3. **Clear Pallet dopo ogni Pallet Complete** (diagrammi Phase 1, par. 8.2–8.4): parametro `SES_Par.xClearAfterPalletComplete`.
4. **Lettura RFID fallita**: il par. 8.8 dice di inviare Clear Pallet, il par. 8.15 dice di no → parametro
   `SES_Par.xClearPalletOnRFIDFail` (default 0).
5. **Pallet Complete bloccato** finché manca il Data Valid del pallet precedente (Modo 3); nel Modo 1 anche finché
   l'etichetta non è scansionata se `SES_Par.xLabelBlocksPalletComplete` = 1 (par. 6.2.2.5).
6. Prima del Pallet Ready l'AOI azzera `PAL_OEM.Pallet_LC_LU2` (LEN = 0) e confronta solo quando il SES ha
   riscritto LU2. Va confermato che il SES riscriva LU2 a ogni Pallet Ready.
7. Valori di default dei timeout (ms) – non indicati in specifica:

   | Parametro | CASE | PALLET |
   |---|---|---|
   | Packing | 2000 | – |
   | Data Valid telecamera | 1000 | 1000 |
   | Caduta Packing dopo l'ultimo strato | 3000 | – |
   | Pallet Ready Window | – | 5000 |
   | Commissioning Window | – | 30000 |
   | Finestra scansione etichetta pallet | – | 600000 |
   | Segnale bloccato alto | 3000 | 3000 |

## Stato

Gli L5X sono generati e verificati automaticamente (XML valido, sintassi dei rung, tutti i tag e i parametri
esistenti, nessun OTE duplicato, numero di operandi delle chiamate AOI). **Non sono ancora stati importati né
provati in Studio 5000**: eventuali errori di import vanno segnalati per correggere il generatore.
