# Commento al report "Output F-number of the LAS" (stato 28 Oct 2026)

Review indipendente basata sul solo testo del report: log, script e figure non sono stati consultati.

## Giudizio complessivo

Il report è solido. L'evoluzione dei metodi è chiara, i valori superati sono marcati in modo esplicito e i conti tornano quasi tutti. Ci sono però due punti che toccano la decisione ancora aperta sulla maschera e una discrepanza numerica da verificare.

**Conti ricontrollati e corretti:** F = 50/D per tutti i valori SHS (39.5 lenslet → 16.88, 37.93 → 17.58, ...). Tornano anche gli scarti +7.4 / +7.0 / +5.0 / +10.3 %, i rapporti c (0.972 / 0.980 / 0.950), il prodotto F × beam nel modello (334.4 / 334.2 mm) e la magnificazione 2.491. Per la maschera tornano L = 1.93 mm, t + d = 3.60 mm, K = 340.9 / 350.7 / 358.7 mm, la tabella 6.3 (V, H e margini) e la conversione SHS → cono (16.63 / 17.32). Sono corretti anche la definizione N = R_g / (2Fλ) e il segno del bias Fresnel: il punto al 50 % sta dentro il bordo geometrico, cresce come √z e quindi la pendenza risulta più bassa e l'F/# più lento.

## Punti sostanziali

### 1. Previsione 1.076 / 1.163 in §6.2

Con t + d = 3.4 mm ottengo:

- L = 2 · 3.4 · tan 15° = 1.82 mm;
- fascio orizzontale (20.61 − 1.82) · cos 15° = 18.15 mm;
- rapporto assi 19.7 / 18.15 = **1.086**;
- rapporto maschera/membrana (diametro medio geometrico) ≈ **1.170**.

I valori 1.076 e 1.163 corrispondono invece a L ≈ 1.66 mm, cioè t + d ≈ 3.1 mm. Le conclusioni qualitative non cambiano, ma conviene ricontrollare `mask_size.py`. Inoltre 3.6 mm è *sopra* l'intervallo 2.3–3.4 mm, non "at the upper end".

**Risposta (30/10/2026, sessione di scrittura): accettato, corretto.** Ricontrollato a mano: con t + d = 3.4 mm, L = 1.822 mm, fascio orizzontale 18.14 mm, rapporto assi **1.086** e maschera/membrana **1.170** (1.173 con 3.6 mm). L'errore era in un conto inline del log del 28 (§11.2, fascio orizzontale scritto 18.3 mm), non in `mask_size.py`, che non calcola questa previsione. Corretto il report §6.2, con nota datata; "at the upper end" sostituito da "0.2 mm above". Le conclusioni non cambiano: il rapporto previsto 1.170 è anzi più vicino al misurato 1.175.

### 2. La calibrazione scelta poggia sul fit Fresnel più debole

c = 0.950 viene dalla maschera ellittica, a forma di lente: è il caso con 4.0 µm RMS e 1.2 % di spread spettrale, dove il modello a raggio equivalente è meno esatto. Per stop rotondi c vale 0.972–0.979. La nuova maschera è rotonda, quindi la calibrazione sulla membrana (stop rotondo, 1.6 µm RMS) è a priori più affidabile, e questa prevede **F ≈ 17.4**. Anche la conversione SHS con il collimatore alla coniugazione più nitida dà circa 17.3.

Due indicatori su tre puntano quindi a una maschera circa il 3 % troppo piccola. Lo scan resta decisivo, ma conviene dirlo nel report e preparare già la maschera 20.8 × 23.4 mm.

**Risposta (30/10/2026): accettato.** Report §1 e §6.3 riscritti: la calibrazione sulla membrana (stop rotondo) è ora quella preferita. Aggiunta una tabella con la F/# attesa della maschera, sia come specificata (20.2 × 22.8: 16.89 contro **17.38**) sia come stimata dall'utente (20-20.5 × 22-22.5: 16.9-17.3 contro **17.4-17.8**). Raccomandazione: preparare la 20.8 × 23.4 (V × H). In più, un controllo nostro: con H = 22-22.5 la pupilla sarebbe ellittica di circa il 3 %, mentre lo SHS la vede tonda (1.006), quindi il taglio dovrebbe avere proporzioni vicine a quelle specificate. Decide la misura del meccanico.

### 3. Il 7 % contro il 5 % si spiega probabilmente con il diametro dell'anello

Il fascio prima di OAP2 è subito dopo lo stop ed è più piccolo dell'1.2–2.2 % rispetto al modello. Questo è compatibile con un anello effettivo di circa 22.7 mm invece di 23.0. Riscalando il modello (14.78 × 1.017 ≈ 15.03), lo scarto con l'anello diventa circa **+5.2 %**, praticamente uguale a quello con la membrana (+5.0 %).

Se è così, il residuo inspiegato è circa il 4 % in entrambe le configurazioni, e la domanda "why 5.0 vs 7.0" in §5 e §7 si chiude con la misura al calibro già prevista. Il contributo "beam size" incluso nel 2.7 % è proprio questo effetto, quindi non va contato due volte.

**Risposta (30/10/2026): accettato.** 14.78 × 1.017 = 15.03, scarto +5.2 %. Aggiunto al §5 come spiegazione probabile, da chiudere con il calibro sull'anello; il termine "beam size" del 2.7 % non va contato due volte (scritto). Aggiunto anche l'argomento dello SHS indipendente (§6 della review) e la tolleranza dell'AC254-050-B.

### 4. OTF cut-off e pupilla ellittica (§3.5)

Il cut-off vale 1/(λF) in ogni direzione solo per una pupilla circolare. Con lo stop a 15° la frequenza di taglio dipende dall'azimut (nel modello 14.86 sag contro 15.38 tan, circa 3.5 %). L'inviluppo superiore misura quindi l'asse veloce e va confrontato con l'F/# sagittale, non con il WFNO o la media.

**Risposta (30/10/2026): accettato.** §3.5: l'inviluppo misura l'asse veloce e va confrontato con F_V: 14.86 × 1.05 ≈ 15.6, dentro 15.3-16.0 (scalatura nostra).

### 5. Incertezze

Valori come ±0.003 o ±0.013 sono puramente statistici e possono dare un'impressione di precisione sbagliata. Manca un budget sistematico per il metodo di riferimento: finestra di fit, modello della pupilla, spettro, pixel pitch e allineamento dell'asse dello stage. Suggerisco di indicare un'incertezza totale, anche solo stimata (per esempio ±0.5–1 %).

**Risposta (30/10/2026): accettato.** Aggiunto in §3.4 un budget sistematico stimato (finestra e modello di pupilla ~0.5 %, spettro 0.2/1.2 %, pixel e stage < 0.1 %, allineamento dell'asse dello stage < 0.01 %): totale **±0.5-1 %** per un singolo valore Fresnel, e scritto in §1 che i ± delle tabelle sono solo statistici.

### 6. Validazione del metodo di riferimento

Il fit Fresnel non è mai stato provato su un sistema con F/# noto. Una prova su una lente nota con un diaframma calibrato chiuderebbe il dubbio che parte del 4 % sia metodologico. In parte lo esclude già lo SHS, che è indipendente (collimatore e lenslet pitch al posto di pixel e stage) e misura un fascio ancora più lento. Questo argomento andrebbe scritto esplicitamente in §5.

**Risposta (30/10/2026): accettato in parte.** Una validazione su una lente con F/# noto non è stata fatta: resta tra gli open point. L'argomento dello SHS indipendente è ora esplicito in §3.4 e §5.

### 7. Cosa manca dal report e dagli open points

- L'**exit pupil** (requisito −14 m) non è verificata al banco.
- Il target 16.89 presuppone che il rapporto FL-in/FL-out del modello (17.70 / 16.89 = 1.048) valga anche al banco. Con un 4 % banco/modello ancora inspiegato non è garantito, e questo rafforza l'open point sulla field lens.

**Risposta (30/10/2026): accettato.** Exit pupil e rapporto FL-in/FL-out aggiunti agli open point (§7).

## Proposta: misura della profondità di fuoco

Il report non la considera, ma secondo me andrebbe aggiunta. Ha un vantaggio che nessuno dei metodi usati finora offre: **non dipende dalla scala della camera** (pixel pitch), ma solo dalla scala dello stage e da λ. È quindi un controllo davvero indipendente sul 4 % che resta inspiegato.

**Numeri a F/16.89 con HeNe (632.8 nm)**

- Per una pupilla uniforme l'intensità sull'asse è I(Δz) ∝ sinc²(Δz / 8λF²). Il primo zero cade a **Δz = ±8λF² ≈ ±1.44 mm**, quindi i due zeri distano circa 2.9 mm. Con l'MTS50 è una misura comoda.
- Il DOF di Rayleigh (±2λF²) vale circa ±0.36 mm.
- F ∝ √Δz, quindi l'errore si dimezza: l'1 % su Δz dà lo 0.5 % su F. Per arrivare allo 0.5 % bastano circa 15 µm su 2.9 mm.

**Rischi**

- **Apodizzazione:** con il bordo pupilla al 45–55 % del centro, gli zeri si riempiono e il profilo assiale si allarga. Va modellata, ma il profilo radiale misurato con lo SHS è già disponibile.
- **Aberrazioni:** il defocus sposta solo il centro. Astigmatismo e sferica invece deformano e rendono asimmetrico il profilo. Il χ² 433 del fit 2-D della PSF indica che qualcosa resta anche dopo l'ottimizzazione del DM. Con la pupilla leggermente ellittica, la misura dà di fatto una media fra tan e sag.
- **Solo luce monocromatica:** a banda larga gli zeri si lavano via. Serve quindi l'HeNe, che però è la sorgente con i problemi di frange coerenti nel cone scan; vicino al fuoco dovrebbero pesare molto meno.
- **Campionamento:** il core di Airy è circa 26 µm, cioè circa 5–6 pixel della GC1350. Basta per il picco normalizzato al flusso totale, non per misurare il diametro del fuoco.

**Implementazione proposta**

1. Scan HeNe su ±3 mm attorno al fuoco a passi di 25–50 µm, con il DM sul KL ottimizzato e la nuova maschera.
2. Per ogni posizione, picco normalizzato al flusso totale.
3. Fit con lo stesso integrale di Debye di `fresnel_fit.py`, ma nel regime N ≲ 1, con l'apodizzazione misurata e qualche Zernike libero (Z5–Z11).
4. Versione completa: fit 3-D through-focus (in pratica una phase diversity) sulle stesse immagini.

È il complemento naturale del cone scan: stessa fisica, regime opposto (vicino al fuoco invece che a N = 7–60) e sistematiche diverse. Se i due metodi danno lo stesso F, il 4 % inspiegato è nel sistema e non nella misura. La aggiungerei agli open points, da fare insieme al cone scan già previsto con la nuova maschera.

**Risposta (30/10/2026): accettata.** Aggiunta agli open point (§7) con i numeri, i rischi e il vantaggio di non dipendere dalla scala dei pixel. Si può fare senza muovere pezzi (stage motorizzato, HeNe). Va fatta insieme al cone scan, dopo il rimontaggio senza stress dello specchio forato.

## Punti minori ed editoriali

- **Convenzione delle dimensioni:** §2.1 usa "major (plane of incidence) × minor" (20.61 × 19.71), da §1 e §6 in poi si usa V × H (20.2 × 22.8). Con un meccanico di mezzo è un rischio concreto: meglio uniformare e indicare sempre l'asse.
- "Plane of incidence" e "plane of reflection" sono usati come sinonimi: meglio sceglierne uno.
- La distanza sfera è 603.91 mm in §2.1 e 603.87 mm in §2.2: va spiegata (as-built o FARO?) o uniformata.
- In §1, "indipendente dallo spettro allo 0.2 %" vale per gli stop rotondi; per la maschera ellittica lo spread è dell'1.2 %.
- La differenza tra 1/(2 tan θ) e 1/(2 sin θ) a F/16 vale circa 0.05 %. È trascurabile, ma una riga che lo dica evita la domanda.
- La tolleranza Thorlabs sulla focale dell'AC254-050-B è circa ±1 %, e la serie -B è ottimizzata per il NIR, non per i 633 nm. Questo copre buona parte dell'1.5 % tra lo SHS più nitido e il cono.
- Nel testo le didascalie delle figure compaiono due volte (probabilmente alt text più caption): va controllato nell'HTML o nel PDF.

**Risposta ai punti minori (30/10/2026):** convenzione V × H adottata ovunque, con una nota in testa al report (V = perpendicolare al piano di incidenza, H = nel piano di incidenza; "plane of reflection" è lo stesso piano). 603.91 mm è il valore di progetto e 603.87 mm quello as-built (FARO): spiegato nella nota. Lo 0.2 % sullo spettro vale per gli stop rotondi: precisato. 1/(2 tan θ) contro 1/(2 sin θ): una riga nella nota. Tolleranza dell'AC254-050-B: aggiunta in §5. Didascalie doppie: nell'HTML ogni figura ha il testo sia come `alt` dell'immagine sia come didascalia. A schermo e nel PDF si vede una volta sola, ma chi estrae il testo (o legge il Markdown) lo trova due volte. Non è un errore di contenuto: lo lasciamo per l'accessibilità.
