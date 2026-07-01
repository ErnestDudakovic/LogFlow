# LogFlow

Distribuirani sustav za prikupljanje i analizu logova u stvarnom vremenu.
Projekt za kolegij Raspodijeljeni sustavi.

## Opis

Sustav prikuplja logove s više servisa i računala te ih centralno obrađuje.
Ulazni sloj (ingest API) prima log događaje preko HTTP-a, validira njihov oblik
i priprema ih za daljnju obradu. Komponente su zamišljene kao neovisni servisi
koji komuniciraju mrežom.

Trenutno je implementiran ulazni sloj — ingest API.

## Tehnologije

Python, FastAPI, Pydantic, Uvicorn.

## Pokretanje

Iz mape `ingest-api`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API je dostupan na http://localhost:8000
Interaktivna dokumentacija: http://localhost:8000/docs

## Rute

- `POST /ingest` — prima jedan log događaj (servis, host, razina, poruka)
- `GET /health` — provjera stanja servisa
- `GET /stats` — broj primljenih logova po servisu

## Provjera

Najlakše preko dokumentacije na `/docs` (gumb "Try it out" na ruti `POST /ingest`).
Nakon slanja nekoliko logova, ruta `/stats` prikazuje broj po servisu.
