# Pipeline video "In this town" (Roblox Studio)

Metodo usato per l'episodio 1 (zombie, 9 dicembre 2026). Il posto Roblox è
"Luogo di pie7r028: 12092026_1" (placeId 71285739442356), salvato come versione 14.

## Nel posto Roblox
- `StarterPlayer.StarterPlayerScripts.Director`: regia (LocalScript). Ogni inquadratura è una funzione in `SHOTS`.
  Attributi del workspace per girare: `Durations`, `Slow` (rallentatore x5/x6), `StartShot`/`EndShot`,
  `Settle` (15 s di attesa per far accendere le luci), `WaitCapture` + `CaptureOn` (sincronizzazione con la registrazione),
  `FlashTime`, `SettleOnPrev` (per le scene che cambiano stato: occhi, luci rosse), `Run` (numero nuovo = nuova ripresa).
- `ReplicatedStorage.Cast`: Max, Leo, Mom, Mr Grady, Zombie1..8 (articolazioni Motor6D; zombie con il volto spaventoso nella cartella `ScaryFX`, inclinazione della testa negli attributi TiltX/TiltZ).
- Lo streaming è disattivato (altrimenti i personaggi finiscono sottoterra).
- Le auto sono escluse dalla ricerca del terreno (altrimenti i personaggi ci salgono sopra).

## Riprese
- La registrazione di Studio dura al massimo 30 s e cattura circa 5 fps: ogni scena si gira da sola al rallentatore (x6, x5 per le più lunghe)
  e poi `ingest.py` la riaccelera a 30 fps usando i tempi reali dei fotogrammi (pts.json) e il lampo bianco di sincronizzazione.
- Prima di ogni ripresa si aspetta che la luce si assesti (attributo `Settle`), altrimenti i lampioni si accendono a metà scena.

## Montaggio (`ep01/`)
- `make_vo.py`: voce Kokoro (af_heart, velocità 1.05). Modello da GitHub thewh1teagle/kokoro-onnx (model-files-v1.0).
- `make_overlays.py`: biglietto, allerta del telefono, cartello finale.
- `build.py`: ritaglio 9:16, correzione colore per scena, audio sintetizzato (tappeto, sirena, battito, colpi), sottotitoli ASS (Anton) in inglese.
- Uscita: 1080x1920, 30 fps, circa 18 Mbps. Il file finale pesa circa 150 MB (sopra il limite di 100 MB di GitHub, quindi non è nel repo).
