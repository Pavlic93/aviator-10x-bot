# Telegram Aviator Alerts Bot — **>= 10x** (Real‑time)

**Ce face:** Trimite alertă pe Telegram pentru *fiecare rezultat* `>= 10x` (configurabil).
Nu prezice garantat nimic. Doar citește o sursă de multiplicatori și anunță pragul setat.

## Funcții
- Alerte în timp real pentru toate rezultatele `>= MIN_X` (implicit `10x`).
- Evită duplicatele chiar dacă sursa dă o fereastră glisantă (detecție de overlapp).
- Comenzi:
  - `/start` — ajutor
  - `/subscribe` / `/unsubscribe`
  - `/status` — ultimul N, pragul și sursa
  - `/set_min 15` — schimbă pragul (implicit 10)
  - `/source` — arată sursa curentă
  - `/ping`

## Pornire rapidă
1. **Python 3.10+**
2. `pip install -r requirements.txt`
3. Creezi botul la **@BotFather** și iei `BOT_TOKEN`.
4. Copiezi `.env.example` în `.env` și completezi setările (TOKEN, sursa de date).
5. Rulezi: `python bot.py`

### Sursa de date
În `data_source.py` ai trei opțiuni:
- `RandomWalkSource` (default) — pentru test local, fără internet.
- `CSVFileSource` — citește coloana `multiplier` dintr-un CSV (local sau URL).
- `JSONEndpointSource` — citește listă JSON de multiplicatori sau obiect cu cheie \`multipliers\`.

Selectezi cu variabila de mediu `DATA_SOURCE_KIND` (`random`|`csv`|`json`)
și, dacă e cazul, `DATA_SOURCE_URL`.

## Deploy 24/7
- Simples: Docker (`Dockerfile` inclus) sau pe Railway/Render/Fly.
- Rulează long‑polling. Intervalul de fetch e setabil cu `FETCH_INTERVAL_SEC`.

## Disclaimer
Nu există garanții. Respectă termenii platformei pe care joci. Joacă responsabil.
