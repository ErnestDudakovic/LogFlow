# Demo — upute za pokretanje i snimanje

## 1. Priprema (prije snimanja)

Sve naredbe iz korijena projekta:

    cd C:\Users\laxim\Documents\GitHub\LogFlow

Build napravi PRIJE snimanja (traje nekoliko minuta):

    docker compose build

Čisti početak (briše i staru bazu):

    docker compose down -v

## 2. Pokretanje za demo

    docker compose --profile load up -d --scale ingest-api=3 --scale worker=3

Provjera da radi 3 ingesta i 3 workera:

    docker compose ps

Preglednik:
- http://localhost:8000/docs  — ulazni API
- http://localhost:8001       — dashboard

## 3. Naredbe tijekom snimanja

Promet raspoređen po instancama ulaznog sloja:

    docker compose logs ingest-api --tail 100 | Select-String "objavljen log"

Broj zapisa u bazi:

    docker compose exec postgres psql -U logflow -d logflow -c "SELECT count(*) FROM logs;"

Statistika po servisu i razini:

    docker compose exec postgres psql -U logflow -d logflow -c "SELECT service, level, count(*) FROM logs GROUP BY service, level ORDER BY 1,2;"

Nepotvrđene poruke u redu:

    docker compose exec redis redis-cli XPENDING logflow:events workers

Duljina reda poruka:

    docker compose exec redis redis-cli XLEN logflow:events

## 4. Gašenje pojedinog kontejnera

VAŽNO: za pojedinu instancu koristi obični `docker`, ne `docker compose`.
Naredba `docker compose kill` prima naziv SERVISA i ugasila bi sve instance.

Nagli pad workera (ostavlja nepotvrđene poruke, Docker ga sam vrati):

    docker kill logflow-worker-2

Trajno gašenje workera (ne vraća se sam):

    docker stop logflow-worker-2

Gašenje jedne instance ulaznog sloja:

    docker stop logflow-ingest-api-2

Vraćanje ugašenog kontejnera:

    docker start logflow-worker-2

## 5. Scenarij otpornosti (srž demonstracije)

1. Generator radi, logovi teku.
2. Zapamti broj zapisa u bazi.
3. Naglo ugasi jedan worker: `docker kill logflow-worker-2`
4. Odmah pokreni XPENDING — vide se nepotvrđene poruke palog workera.
5. Pričekaj petnaestak sekundi (prag mirovanja je 10 s) i ponovi XPENDING —
   broj pada, preostali workeri su ih preuzeli.
6. U logovima workera vidi se redak "preuzeto zaostalih poruka":

    docker compose logs worker | Select-String "preuzeto zaostalih"

7. Broj zapisa u bazi je nastavio rasti — ništa nije izgubljeno.

Napomena: pod malim opterećenjem workeri stignu potvrditi sve poruke prije
pada, pa XPENDING zna pokazati 0. Ako želiš zajamčeno vidjeti nepotvrđene
poruke, prije gašenja nakratko pojačaj promet dodatnim generatorom:

    docker run --rm -d --name burst --network logflow_default -e INGEST_URL=http://traefik:8000/ingest -e RATE=400 logflow-log-generator

Zaustavljanje pojačanog prometa:

    docker stop burst

## 6. Alarm na zahtjev

Alarmi se pod generatorom pale sami. Ako treba ručno: dodaj pravilo kroz
dashboard (razina ERROR, prag 3) ili pošalji nekoliko ERROR poruka kroz
http://localhost:8000/docs.
