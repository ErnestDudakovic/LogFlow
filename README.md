# LogFlow

Distribuirani sustav za prikupljanje i analizu logova u stvarnom vremenu.
Projekt za kolegij Raspodijeljeni sustavi.

Sustav prikuplja logove s više servisa, centralno ih obrađuje i prikazuje na dashboardu.
Sastoji se od više neovisnih servisa koji komuniciraju mrežom, skalira se dodavanjem
instanci i nastavlja raditi kada jedan čvor otkaže.

## Arhitektura

```
izvori → load balancer (Traefik) → ingest-api ×N → Redis stream → worker ×N → PostgreSQL → query-api → dashboard
```

| Servis | Uloga |
|---|---|
| traefik | Load balancer; raspodjeljuje promet na instance ingesta i query-a |
| ingest-api | Prima log događaje (FastAPI), objavljuje ih u Redis stream |
| redis | Red poruka (stream) između ingesta i workera |
| worker | Čita iz reda, normalizira, sprema u bazu, računa agregacije i okida alarme |
| postgres | Pohrana logova, agregacija i alarma |
| query-api | Pretraga logova, trendovi, alarmi i posluživanje dashboarda |
| log-generator | Generator sintetičkih logova za testiranje opterećenja |

### Skalabilnost i otpornost
- `ingest-api` i `worker` skaliraju se na više instanci; Traefik balansira promet prema ingestu, a workeri dijele posao kroz Redis consumer grupu.
- Poruka se potvrđuje (XACK) tek nakon uspješne pohrane. Ako worker padne prije potvrde, poruka ostaje "pending" i drugi je worker preuzima (XAUTOCLAIM), pa se nijedan log ne gubi.
- Red poruka razdvaja prijem od obrade i apsorbira nagle skokove prometa.

## Tehnologije

Python, FastAPI, asyncio, Redis (streams), PostgreSQL (asyncpg), Docker Compose, Traefik.

## Pokretanje

```
docker compose up --build
```

- Ingest API: `http://localhost:8000` (dokumentacija na `/docs`)
- Dashboard: `http://localhost:8001`

## Skaliranje

```
docker compose up --build --scale ingest-api=3 --scale worker=3
```

Traefik automatski balansira promet na sve instance ingesta, a workeri dijele poruke.

## Generator opterećenja

```
docker compose --profile load up --build
```

Servis `log-generator` počinje slati sintetičke logove kroz load balancer.

## Provjera i demonstracija

Slanje jednog loga:

```
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"service":"auth-service","host":"node-1","level":"ERROR","message":"login failed"}'
```

Pregled podataka u bazi:

```
docker compose exec postgres psql -U logflow -d logflow -c "SELECT service, level, count(*) FROM logs GROUP BY service, level;"
```

Demonstracija otpornosti: pod opterećenjem ugasi jedan worker

```
docker compose up -d --scale worker=3
docker compose kill <ime_worker_kontejnera>
```

Zaostale poruke ugašenog workera preuzimaju preostali workeri i sve završi u bazi bez gubitka.

## API rute

Ingest (`:8000`)
- `POST /ingest` — prima jedan log događaj
- `GET /health`, `GET /stats`

Query (`:8001`)
- `GET /api/logs` — pretraga i filtriranje (servis, razina, tekst, vrijeme)
- `GET /api/trends` — agregacije po vremenskim prozorima
- `GET /api/services` — popis servisa
- `GET /api/alerts` — okinuti alarmi
