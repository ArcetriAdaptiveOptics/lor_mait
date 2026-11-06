# Misure di wavefront ripetibili con Optocraft SHSCam SHR4-075-GE + SHSWorks 12.003

Istruzioni per Claude Code. Fonte: *SHSWorks 12.003.3 Software Manual v01* (i § citati si riferiscono a quel manuale).
Da usare come `CLAUDE.md` (o file incluso) nel repository che controlla lo strumento da Python.

---

## 0. Obiettivo e principio guida

Ogni misura deve dipendere **solo dal fronte d'onda**: non dal flusso, dal tempo di posa, dall'operatore o da scelte automatiche del software.

Il problema osservato (il WF cambia col flusso e con soglie/spot size) ha una causa precisa. SHSWorks, di default, **adatta l'elaborazione ai dati** per ogni frame:
- Spotfind Auto e Dynamic su offset, soglia e spot size;
- maschera Auto e area Zernike Auto;
- autoshutter;
- eliminazione di spot relativa all'intensità;
- omit bad spots;
- origine griglia e angolo azimutale Auto.

Cambiando il flusso cambiano i parametri effettivi, l'insieme degli spot usati e la pupilla di normalizzazione Zernike. Quindi cambia il risultato.

**Regola d'oro: in modalità misura nessun parametro "Auto" o "Dynamic" è ammesso.**
I parametri si determinano una volta, in una procedura di setup documentata (§4). Poi si congelano in un file `.par` versionato e si verificano a ogni sessione.

Se una richiesta dell'utente implica violare questa regola (es. "attiva l'autoshutter"), segnalalo e chiedi conferma prima di procedere.

---

## 1. Fisica del bias (perché il flusso conta)

Il centroide è calcolato in una finestra di diametro `nSFSize` attorno allo spot, sui grigi meno `nSFOffset`.

- **Fondo residuo non rimosso** (offset troppo basso, dark non sottratto, stray light) pesa uniformemente la finestra. Tira il centroide verso il **centro della finestra** e riduce lo spostamento misurato di circa `S/(S+B)`. Il rapporto segnale/fondo cambia col flusso, quindi la pendenza misurata e il WF scalano col flusso.
- **Offset troppo alto o finestra troppo piccola** troncano le ali dello spot: bias non lineare, che dipende dalla forma dello spot.
- **Saturazione**: i pixel clippati spostano il centroide e alterano la "power density".
- **Soglia vicina al rumore**: gli spot ai bordi pupilla compaiono o scompaiono col flusso. Con maschera e area Zernike in Auto cambia la pupilla, e quindi tutti i coefficienti.

Conseguenza operativa:
- fondo azzerato bene (dark frame + offset sopra il rumore);
- picco degli spot in una finestra di grigi fissa e non saturata;
- set di spot e pupilla fissi.

Il riferimento spot (§2.5.4.1) cancella gli errori statici del sensore. **Non** cancella completamente il bias da fondo, perché quel bias è proporzionale allo spostamento. Il riferimento va comunque acquisito con flusso e posa uguali alla misura.

---

## 2. Interfaccia di controllo (TCP/IP, §6.1)

- SHSWorks fa da server, il client Python si connette a `127.0.0.1`. La porta è `nTCPIPPort`, default 29800; attivare con `bTCPIPOn=1`.
- **Nel repo esiste già un SDK Python per il server TCP/IP: usalo, non reimplementare il protocollo.**
  - Prima di scrivere codice, leggi l'SDK e mappa quali MID della tabella sotto sono già esposti.
  - Aggiungi solo i metodi mancanti, nello stile dell'SDK, ciascuno con un test.
  - Verifica che l'SDK controlli il JID e il codice di esito e che non scarti silenziosamente gli errori. Se non lo fa, correggilo lì, non nel codice di misura.
  - Le note di protocollo qui sotto servono come riferimento per verificarlo.

**Formato dei comandi**
- Comando: `Start|<JID>|<MID>|[param]\r\n`
- Risposta: `Stop|JID=<JID>|OP=;ST=;SN=|<code>=<msg>|<PF_STR>\r\n`

**Regole di parsing**
- Verifica sempre che `JID` della risposta = `JID` inviato (usa JID crescenti).
- Il codice prima di `=` è l'esito. `1` = ok, qualsiasi altro valore è errore: tabella codici al §6.1.1.4, es. 2 spotfind, 12 omit bad spots, 42 sanity check, 59 camera. **Un errore non va mai ignorato o loggato come misura valida.**
- `PF_STR`: valori separati dal separatore impostato in *Settings/Plots/Formats*. Il manuale dice che usa sempre il punto decimale, ma gli esempi mostrano virgole. Gestisci entrambi i casi, imposta il separatore di colonna su `;`, e verifica con un test. I valori non validi arrivano come `NaN`.
- Abilita il CRC (`Server|EnableCRC32`) a ogni nuova connessione per le sessioni lunghe.

**Comandi chiave**

| MID | Uso |
|---|---|
| 00 | test connessione |
| 21 | versione SHSWorks (logga e verifica: gli item pass-fail cambiano tra versioni) |
| 55 | stato (`Ready` / `Live Mode` / `Workspace Mode`); in live o workspace i comandi sono bloccati |
| 08 / 54 | chiudi live / workspace |
| 05 / 06 | carica setup / importa `.par` (anche parziale) |
| 26 / 27 | leggi / scrivi un singolo parametro `.par` |
| 09 / 10 | leggi / scrivi camera: `SHU` (µs), `AVE` (1,2,4,…,1024), `GAI`, `BRI`, `ASH`, `TRI`, `TEM` |
| 46 / 47 | leggi / scrivi feature GenICam |
| 02 / 03 | acquisisci frame in parte Org / Ref del campo attivo |
| 16 | campo attivo (33 = Measurement, 34 = Dark) |
| 04 | valutazione: restituisce gli item pass-fail attivi |
| 07 / 20 | ID / nomi degli item pass-fail attivi (chiamali dopo ogni cambio setup e usali per mappare `PF_STR`) |
| 14 | esporta spot data (txt) |
| 30 / 31 | carica / salva misura (`.BIG`, `.BIX`, `.SHZ`…) |
| 35 | statistiche di un campo (42 = wave-front) |
| 42 / 43 / 44 | keep-freerun on/off; apri/chiudi device per raffiche di grab (43/44 incompatibili con freerun attivo) |
| 49 | impostazioni auto-save (es. `SavePAR=1`) |

**Prerequisiti lato SHSWorks**
- Disattivare *Settings/Plots/Misc./Print → Messages*. I dialoghi di errore bloccano il TCP/IP finché qualcuno non li chiude.
- Disattivare *Settings/Auto evaluation*: la valutazione la comanda il client con MID 04, in modo esplicito.
- Non usare mai la live mode durante le misure automatiche.

---

## 3. Parametri: effetto sulla ripetibilità e impostazione obbligatoria

Nomi come nel file `.par` (§3.4.1.2). Dove scritto "fisso" il valore si determina in §4 e resta costante.

### 3.1 Camera (§2.5.1)

| Parametro | Rischio | Impostazione |
|---|---|---|
| Autoshutter (`ASH`) | posa diversa a ogni frame, dark frame non più valido, SNR variabile | `ASH=0`, shutter fisso (`SHU`) |
| Shutter (`SHU`, µs) | determina il livello del picco | scegli la posa per avere il picco spot al **50–80 % del fondo scala** (bit da `nCCDBits`, leggerlo); nessun pixel saturo |
| Gain (`GAI`) | **non salvato nei setup** (§2.5.1.2): può cambiare tra sessioni senza che nessuno se ne accorga; più gain = più rumore | imposta esplicitamente a ogni sessione via MID 10 e verifica con MID 09; usa il minimo compatibile col flusso |
| Brightness (`BRI`) | è l'offset di buio della camera, preimpostato da Optocraft | non toccarlo; leggerlo e loggarlo |
| Averaging (`AVE`) | riduce il rumore di centroide di circa √N; "rolling averaging" mescola frame diversi | `AVE` fisso (es. 4–16); rolling averaging **off** |
| Trigger (`TRI`) | – | free run o software trigger, fisso e loggato |
| Keep SHS in freerun | la camera GigE va in equilibrio termico solo se acquisisce di continuo | **on** per tutta la sessione (MID 42 = 1); attendi stabilizzazione di `TEM` prima di misurare (§5) |
| Timeout | deve essere maggiore della posa massima | verifica, altrimenti errore 59 |

### 3.2 SHS head e correzioni (§2.5.2.1–2.5.2.3)

| Parametro | Rischio | Impostazione |
|---|---|---|
| `dMLPitch*`, `dMLFocallength*`, `dCCDPixel*`, `nCCDBits` | valori di fabbrica: un errore scala tutte le pendenze | sola lettura; confrontali col system info sheet e loggali |
| `nSFSpotAzimutalCorr` (Auto) | ricalcola la rotazione lenti-camera per ogni misura | il manuale raccomanda: calcola una volta in **Auto su onda piana**, poi imposta **2 = Manual** con quel valore in `dSFSpotAzimutalCorrValue` |
| `bSFTiltCorr` (origine griglia) | la testa ha l'**absolute tilt** (sottoaperture annerite, vedi §3.2bis): in questo caso il manuale richiede Auto o "Auto with intensity weighting". Manual dà errore 72 | **Auto senza intensity weighting**, salvo fascio gaussiano (dove il manuale raccomanda la pesatura). La pesatura rende l'origine sensibile alla distribuzione d'intensità: se la usi, verificala nello sweep di flusso (§6). Valore letto con MID 26 e loggato |
| `dSysCorr_X2/Y2/XY` | correzioni di 2° ordine di fabbrica | non modificarle; loggale |
| `bHotPixelCorr` | **sovrascrive il campo misura**: rivalutare lo stesso frame due volte lo corregge due volte | se serve (pose lunghe) va bene, ma ricarica il frame grezzo prima di ogni ri-valutazione |

### 3.2bis Absolute tilt (§2.5.2.3)

La testa ha **3 sottoaperture annerite**, presumibilmente usate per l'absolute tilt. Il tilt assoluto si misura rispetto alla posizione della/e sottoapertura/e mascherata/e invece che rispetto al centro della griglia. Il manuale descrive "masked subaperture" al singolare: il pattern a 3 serve probabilmente a identificarla senza ambiguità. Verifica, non assumere.

| Parametro | Rischio | Impostazione |
|---|---|---|
| `nATType` | 0 = tilt non assoluto; 1 (external stop) non più supportato, dà errore 70 | **2 = Masked subaperture**; leggerlo con MID 26 |
| `dATKalPosX/Y` (mm) | posizione di calibrazione di fabbrica: se cambia, cambia lo zero del tilt di tutte le misure | **fisso**, valore di fabbrica. Rileggilo a ogni sessione. Ricalibrarlo (MID 11/12, "Tilt Cal.") **solo** su richiesta esplicita dell'utente e solo su onda di riferimento; in quel caso aggiorna `golden.par` con nuovo hash e nota nel log |
| `dATSearchRadius` (mm) | se il tilt porta la sottoapertura fuori raggio, errore 47/48 | fisso; aumentarlo solo se il banco ha tilt grandi, e documentarlo |

Conseguenze per la pipeline:
- Le sottoaperture annerite non producono spot. Devono stare **dentro la maschera fissa in modo costante**, così il numero di spot (item 46) resta costante e uguale al setup.
- Con "Show Spots" la sottoapertura del tilt assoluto è segnata da un cerchietto rosso: usalo nel setup per verificarne posizione e riconoscimento.
- Se il tilt non interessa, resta comunque Auto in `bSFTiltCorr` e si sottraggono i termini di tilt in `bRECCorrTerms`. **Non** passare a Manual: errore 72.
- Errori 47/48 = frame scartato (gating §5).

### 3.3 Test equipment (§2.5.2.4)

- `nTestEquipmentType`: single, double pass o reflected. Il double/reflected introduce un fattore 0.5. Deve corrispondere al banco.
- `dRECScaleZ`: lunghezza d'onda in mm. Scala direttamente il WF e, con spot size Auto, anche la finestra di centroide. Va impostata alla λ reale della sorgente.
- `dRECScaleX/Y`: scala sensore → piano di misura (relay ottico). Senza relay vale 1. Va documentata.
- `dTestEquipmentApplyFactor`: convenzione di segno (+1 SHS, −1 interferometro). Va fissata.

### 3.4 Spotfind (§2.5.3.1) — il cuore del problema

| Parametro | Rischio | Impostazione |
|---|---|---|
| `bSFAutoOffset`, `bSFAutoThreshold`, `bSFAutoSpotSize` | ricalcolati sul frame: cambiano col flusso | **tutti 0** |
| `bSFDynamicAdaption`, `bSFDynamicAdaptionOffset` | soglia/offset adattati localmente all'intensità attorno a ogni sottoapertura | **tutti 0** (verifica con MID 26 che entrambi siano 0: il manuale è ambiguo su quale controlli cosa) |
| `nSFOffset` | troppo basso: fondo nel centroide, bias dipendente dal flusso. Troppo alto: ali troncate | dopo la sottrazione del dark: **media + 5σ del rumore residuo** dei pixel di fondo, misurata in §4 |
| `nSFSpotThreshold` | decide quali sottoaperture contengono uno spot | ben sopra l'offset e ben sotto il picco minimo atteso nella pupilla; con flusso fisso nessuno spot di bordo deve essere vicino alla soglia |
| `nSFSize` (pixel) | troppo piccola: tronca, troppo grande: rumore e fondo, e rischio di includere spot vicini | ~2–3× FWHM dello spot e sempre < pitch in pixel; scegli il valore nel **plateau** della scansione di §4 |
| `dSFIntClipping` (dark spots, frazione del più luminoso) | relativo: il set di spot eliminati cambia col flusso e con la non uniformità | **0** (gestisci la pupilla con la maschera fissa) |
| `dSFClipSpotsBrightMultiple` (bright spots, ×RMS) | elimina spot in modo dipendente dalla statistica del frame | disattiva (valore molto alto) salvo riflessi reali; se serve, documentalo |
| `bSFUnwrap` (extended assignment) | evita assegnazioni sbagliate con spostamenti grandi | 1 se il WF ha grandi pendenze; in ogni caso fisso |

### 3.5 Maschere (§2.5.3.2)

| Parametro | Rischio | Impostazione |
|---|---|---|
| `nSFScanArea` | 0 = Auto usa tutti gli spot trovati, quindi pupilla variabile | **1 = Manual** o **5 = Manual centration, fixed size**, con dimensioni in mm fisse e leggermente **dentro** il bordo pupilla (evita la corona di spot deboli) |
| `nSFBereich` | forma della maschera | ellisse/cerchio per pupille circolari |
| `bSFMasksUseSpotpositions` | 0 = la maschera seleziona i reference points (insieme di sottoaperture stabile) | **0** |
| `nSFInsideMask` | ostruzione centrale | usala se c'è ostruzione o un riflesso centrale, in modo fisso |

### 3.6 Ricostruzione (§2.5.3.3) e polinomi (§2.5.3.4)

| Parametro | Rischio | Impostazione |
|---|---|---|
| `bRECBadSpotCorrection` (omit bad spots) | toglie spot in base all'errore del fit: insieme variabile | **0** in produzione; usalo solo come diagnostica. Il numero di spot deve restare costante |
| `nRECType` | 1 = modale (xy-polinomio), 2 = zonale | scegline uno e non cambiarlo. Il modale filtra il rumore ma dipende da `nRECDegree`; documenta la scelta |
| `nRECDegree`, `nRECDimWf`, `dRECPixelSpacingWf`, `bRECLSQExtrapolation` | cambiano la griglia e il fit del WF | fissi; estrapolazione **0** |
| `nRECWavefrontType` | 0 = piano, 1 = aberrazione d'onda (per misure di ROC) | fisso |
| `nRECZernikeAreaType` | 0 = Auto: la pupilla di normalizzazione segue gli spot trovati, i coefficienti cambiano anche se il WF è identico | **1 = Manual** (richiede maschera manuale): pupilla di normalizzazione fissa e nota |
| `nRECZernikeType`, `nRECZernikeOrder` | nomenclatura e ordine | fissi; dichiara la convenzione (es. 5 = OSA) nei metadati |
| `bRECCorrTerms0..N` | termini sottratti nel "corrected wave-front" | fissi e loggati (tipicamente piston, tilt; defocus solo se richiesto) |

### 3.7 Calibrazione (§2.5.4)

`nRECRefType` è una somma di bit: 1 = posizioni spot di riferimento, 2 = power density, 4 = sintetico, 8 = dark, 16 = parabola fissa.

- **Dark (8): sempre attivo.** Il dark va acquisito con **stessa posa, AVE e gain** della misura, sorgente spenta o bloccata, e vicino nel tempo alla misura.
- **Spot reference (1)**: usalo se esiste un fronte di riferimento (onda piana da collimatore o fibra). Acquisisci il riferimento con stesso flusso, posa e maschera. Con sorgente da fibra a distanza finita: `bRECRefSubtractRefParabola=1` o `16` con `dRECRefRadiusOfParabola` noto.
- **Calibration/Files** (§2.5.4.2): carica il `.par` di riferimento prima di ogni valutazione, con **check-sum** (tool sul supporto d'installazione). Così modifiche accidentali vengono rilevate.

### 3.8 Monitoring (§2.5.3.10)

- `bSanityCheck=1`: valutazioni non affidabili sono abortite con codice 42.
- `bSaveLastDataBIG=1` in debug: salva frame e `.par` dell'ultima valutazione, più le mappe dei pixel usati per il centroide ("spot pixels" / "background pixels"). Ottimo per verificare offset e finestra.

---

## 4. Procedura di setup (una volta per configurazione ottica)

Scrivi uno script `setup_freeze.py` che esegue questi passi, produce un report (grafici + numeri) e alla fine genera `golden.par` e `golden_camera.json`. Questi due file si salvano nel repo con hash. **Non passare alla misura senza l'approvazione dell'utente sul report.**

1. **Baseline**: MID 21 (versione), MID 26 su tutti i parametri di §3, MID 09 (camera). Salva lo stato di partenza.
2. **Termica**: freerun on. Campiona `TEM` ogni ~30 s finché la deriva è < 0.1 °C in 10 min. Registra il tempo di warm-up.
3. **Posa**: con autoshutter off, trova la `SHU` per cui il massimo grigio degli spot (item 45 "Max. gray of spots") è al ~70 % del fondo scala. Nessun pixel saturo: controlla l'istogramma del frame salvato con MID 31.
4. **Dark**: sorgente bloccata, stessa `SHU`/`AVE`/`GAI`. Acquisisci nel campo 34 (MID 16 = 34, poi MID 02). Calcola media e σ del frame dark e dei residui (frame − dark) nelle zone tra gli spot.
5. **Offset e soglia**: `nSFOffset` = media residuo + 5σ (arrotondato per eccesso). `nSFSpotThreshold` ≫ offset e < 30 % del picco del più debole spot dentro la maschera.
6. **Spot size**: scansione di `nSFSize` (es. da 0.5× a 1.5× il pitch in pixel). Per ogni valore, almeno 10 valutazioni dello **stesso set di frame grezzi** ricaricati (MID 30). Scegli il centro del plateau dove i coefficienti Zernike (escluso piston) variano meno di un valore di tolleranza concordato.
7. **Maschera**: fissa centro e diametro in mm con margine di almeno 1 sottoapertura dal bordo pupilla. `nRECZernikeAreaType=1`.
8. **Azimut e absolute tilt**: su onda piana, un'unica misura con `nSFSpotAzimutalCorr=1`. Leggi il valore (MID 26), poi imposta `=2` con quel valore. Verifica che la sottoapertura dell'absolute tilt sia trovata (nessun errore 47) e che `dATKalPosX/Y` coincidano con i valori di fabbrica.
9. **Riferimento** (se previsto): acquisizione nella parte Ref (MID 03), con flusso e posa uguali. Salvalo come `.BIG` versionato.
10. **Congelamento**: esporta il `.par` (MID 49 `SavePAR=1` dopo una valutazione, oppure dump via MID 26). Aggiungi la check-sum e salva setup e parametri camera (MID 09 completo).

---

## 5. Procedura di misura (ogni sessione)

Implementa una funzione `measure(n_frames, label)` che:

1. **Pre-volo**
   - MID 55 = `Ready`, MID 21 = versione attesa.
   - Carica `golden.par` (MID 06) o il setup (MID 05).
   - **Rileggi con MID 26** ogni parametro critico di §3 e confrontalo con `golden.par`. Rifai lo stesso per la camera con MID 09 contro `golden_camera.json` (attenzione a `GAI`, `ASH`, `SHU`, `AVE`).
   - Qualsiasi differenza blocca la misura con un messaggio chiaro.
2. **Termica**: verifica che `TEM` sia stabile come da setup. Altrimenti attendi.
3. **Dark fresco** con gli stessi parametri camera, se l'ultimo ha più di X minuti (X concordato con l'utente).
4. **Acquisizione**: per ogni frame, MID 02, poi MID 04. Salva **sempre il frame grezzo** (MID 31 `.BIG` o `.SHZ`) prima o insieme alla valutazione: deve essere possibile rivalutarlo offline (MID 30 + 04).
5. **Gating di qualità** per ogni frame (attiva gli item pass-fail necessari con MID 37 e mappa gli ID con MID 07). Il frame è scartato, e il motivo loggato, se:
   - codice ≠ 1 (inclusi 47/48, absolute tilt non trovato);
   - `Max. gray of spots` (45) fuori dalla finestra 50–85 % FS, o pixel saturi;
   - `Number of spots` (46) ≠ valore di setup (tolleranza 0);
   - `Spot field center/width` (254–257) o `Diameter/center of Zernike fit` (266–268) diversi dal setup;
   - `RMS error of rec.` (2) o `Max. error of rec.` (172) sopra soglia;
   - deriva di `TEM` oltre il limite.
6. **Output per misura**:
   - coefficienti Zernike (MID 28 dal primo indice dato da MID 22, numero da MID 23) o export spot data (MID 14);
   - metadati: timestamp, JID, versione, hash di `golden.par`, parametri camera letti, `TEM`, codice esito, item di qualità, path del frame grezzo;
   - statistiche su N frame: media, deviazione standard, e **errore standard** dei coefficienti.

---

## 6. Test di robustezza da implementare (`tests/test_repeatability.py`)

Questi test servono a dimostrare che il problema è risolto. Esegui ciascuno separando i due contributi:
- **(a) rumore di acquisizione**: N acquisizioni consecutive;
- **(b) determinismo dell'algoritmo**: lo stesso frame grezzo rivalutato N volte deve dare risultato **identico bit a bit**. Se non è identico, c'è uno stato nascosto, per esempio hot pixel correction o parametri Auto residui.

1. **Ripetibilità**: 50 frame a condizioni fisse. Riporta σ di ogni coefficiente Zernike e la RMS del WF.
2. **Sweep di flusso**: varia il flusso della sorgente (attenuatori ND o corrente) mantenendo la posa fissa, nella finestra 40–90 % FS. Ripeti a flusso fisso variando la posa. **Criterio**: la pendenza coefficiente/flusso è compatibile con zero entro l'errore. In caso contrario, il residuo è bias da fondo: rivedi offset e dark.
3. **Sensibilità ai parametri di spotfind**: piccole variazioni attorno ai valori congelati (offset ±1σ, soglia ±10 %, spot size ±1 px) su frame grezzi salvati. La variazione deve stare sotto la ripetibilità del punto 1.
4. **Stabilità temporale**: misura ogni N minuti per ore, con `TEM` loggata. Calcola la deviazione di Allan dei coefficienti principali per scegliere quanti frame mediare.

Produci per ogni test un report (CSV + grafici) e un verdetto pass/fail con i criteri esplicitati.

---

## 7. Divieti

- Nessun parametro Auto o Dynamic, né autoshutter, rolling averaging, omit bad spots, eliminazione relativa di spot o area Zernike Auto durante le misure.
- Non cambiare posa, gain o averaging tra dark, riferimento e misura.
- Non confrontare misure fatte con `.par` diversi senza dichiararlo. Ogni risultato porta con sé l'hash del `.par`.
- Non usare la live mode e non lasciare dialoghi aperti in SHSWorks durante l'automazione.
- Non rivalutare un frame già passato per hot pixel correction senza ricaricare il grezzo.
- Non ricalibrare l'absolute tilt (MID 11/12) di tua iniziativa.
- Non fidarti di un parametro scritto: **scrivi (MID 27/10), rileggi (MID 26/09), confronta.**

---

## 8. Da verificare all'inizio (non assumere)

- Bit depth reale e dimensioni sensore della SHR4-075-GE (`nCCDBits`, `nCCDDimX/Y`); pitch e focale delle microlenti.
- Che le 3 sottoaperture annerite siano davvero quelle dell'absolute tilt: `nATType=2`, `dATKalPosX/Y` non nulli e coerenti con la loro posizione, cerchietto rosso con "Show Spots".
- Quali MID copre già l'SDK Python esistente, e come gestisce errori e JID.
- Presenza del tool check-sum sul supporto d'installazione.
- Formato decimale reale di `PF_STR` sull'installazione in uso.
- Significato esatto di `bSFDynamicAdaption` vs `bSFDynamicAdaptionOffset`: imposta entrambi a 0 e verifica nella GUI che le spunte "Dynamic" siano entrambe disattivate.
- Se qualcosa nel comportamento contraddice questo documento, fermati e chiedi all'utente: non inventare parametri o comandi non presenti nel manuale.
