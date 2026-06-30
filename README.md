# LogFlow

Distribuirani sustav za prikupljanje i analizu logova u stvarnom vremenu.
Projekt za kolegij Raspodijeljeni sustavi.

Sustav prikuplja logove i osnovne metrike s više servisa, centralno ih pohranjuje
i prikazuje na dashboardu. Sastoji se od više neovisnih komponenti koje komuniciraju
mrežom, može se skalirati dodavanjem instanci i nastavlja raditi kada jedan čvor otkaže.

## Planirana arhitektura

```
izvori → load balancer → ingest-api → Redis stream → workeri → PostgreSQL → query-api → dashboard
```

| Komponenta | Uloga |
|---|---|
| ingest-api | Prima log događaje (FastAPI, async) |
| Redis stream | Red poruka i međuspremnik |
| worker | Normalizacija, oznake, agregacije |
| PostgreSQL | Pohrana logova i agregacija |
| query-api | Pretraga, trendovi, alarmi, dashboard |
| load balancer | Raspodjela prometa, skaliranje |

## Status

- [x] **Faza 1 — Ingest API** (FastAPI servis koji prima i validira logove)
- [ ] Faza 2 — Redis stream
- [ ] Faza 3 — Worker + PostgreSQL
- [ ] Faza 4 — Agregacije po vremenskim prozorima
- [ ] Faza 5 — Query API + dashboard
- [ ] Faza 6 — Alarmi
- [ ] Faza 7 — Load balancing i otpornost

## Tehnologije

Python 3.11+, FastAPI, Pydantic, Uvicorn, Docker. (Redis i PostgreSQL dolaze u kasnijim fazama.)

## Pokretanje (Faza 1)

### Lokalno (bez Dockera)

```bash
cd ingest-api
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Preko Dockera

```bash
docker compose up --build
```

API je na `http://localhost:8000`. Interaktivna dokumentacija: `http://localhost:8000/docs`.

## Provjera

```bash
# Health check
curl http://localhost:8000/health

# Slanje jednog log događaja
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"service":"auth-service","host":"node-1","level":"ERROR","message":"login failed"}'

# Statistika primljenih logova po servisu
curl http://localhost:8000/stats
```
