# LogFlow - upravljacka ploca za demonstraciju.
# Pokretanje: dvoklik na demo.bat

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

function Naslov($tekst) {
    Write-Host ""
    Write-Host ("=" * 62) -ForegroundColor DarkGray
    Write-Host "  $tekst" -ForegroundColor Cyan
    Write-Host ("=" * 62) -ForegroundColor DarkGray
}

function Izbornik {
    Write-Host ""
    Write-Host "  LOGFLOW - upravljacka ploca" -ForegroundColor White
    Write-Host "  ----------------------------------------------------" -ForegroundColor DarkGray
    Write-Host "   1  Pokreni sustav (3 ingesta, 3 workera, generator)"
    Write-Host "   2  Status kontejnera"
    Write-Host "   3  Broj zapisa u bazi"
    Write-Host "   4  Raspodjela prometa po instancama ingesta"
    Write-Host ""
    Write-Host "  --- demonstracija otpornosti, redom 5 do 10 ---" -ForegroundColor Yellow
    Write-Host "   5  Pojacaj promet"
    Write-Host "   6  Ugasi worker-2  (simulacija pada cvora)"
    Write-Host "   7  Nepotvrdjene poruke (XPENDING)"
    Write-Host "   8  Zaustavi pojacani promet"
    Write-Host "   9  Zapisi o preuzimanju zaostalih poruka"
    Write-Host "  10  Vrati worker-2"
    Write-Host ""
    Write-Host "  11  Ugasi instancu ingesta (load balancer preuzima)"
    Write-Host "  12  Vrati instancu ingesta"
    Write-Host "  13  Otvori dashboard i API dokumentaciju"
    Write-Host "  14  Zaustavi sve"
    Write-Host "   0  Izlaz"
    Write-Host "  ----------------------------------------------------" -ForegroundColor DarkGray
}

function Pokreni {
    Naslov "Pokretanje sustava"
    docker compose --profile load up -d --scale ingest-api=3 --scale worker=3
    Write-Host ""
    Write-Host "  Cekam da se servisi podignu..." -ForegroundColor DarkGray
    Start-Sleep -Seconds 15
    docker compose ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
}

function Status {
    Naslov "Kontejneri"
    docker compose ps --format "table {{.Name}}\t{{.Service}}\t{{.Status}}"
}

function BrojZapisa {
    Naslov "Zapisa u bazi"
    docker compose exec -T postgres psql -U logflow -d logflow -c "SELECT count(*) AS logova FROM logs;"
    docker compose exec -T postgres psql -U logflow -d logflow -c "SELECT service, level, count(*) FROM logs GROUP BY service, level ORDER BY 1,2;"
}

function Raspodjela {
    Naslov "Promet po instancama ingesta"
    $redovi = docker compose logs ingest-api --tail 300 2>&1 | Select-String "objavljen log"
    if ($redovi) {
        $redovi | ForEach-Object { ($_ -split '\s+')[0] } | Group-Object |
            Select-Object @{n='Zahtjeva';e={$_.Count}}, @{n='Instanca';e={$_.Name}} | Format-Table -AutoSize
        Write-Host "  Traefik ravnomjerno dijeli promet na sve instance." -ForegroundColor DarkGray
    } else {
        Write-Host "  Nema zapisa. Provjeri radi li generator." -ForegroundColor DarkGray
    }
}

function PojacajPromet {
    Naslov "Pojacani promet"
    docker rm -f burst 2>$null | Out-Null
    $mreza = (docker network ls --format "{{.Name}}" | Select-String "logflow").ToString()
    docker run --rm -d --name burst --network $mreza -e INGEST_URL=http://traefik:8000/ingest -e RATE=400 logflow-log-generator | Out-Null
    Write-Host "  Pokrenuto 400 logova u sekundi." -ForegroundColor Green
    Write-Host "  Pricekaj 10-15 sekundi, pa opcija 6." -ForegroundColor DarkGray
}

function UgasiWorker {
    Naslov "Gasim worker-2"
    docker kill logflow-worker-2
    Write-Host ""
    Write-Host "  Worker je naglo ugasen usred obrade." -ForegroundColor Green
    Write-Host "  ODMAH pokreni opciju 7." -ForegroundColor Yellow
}

function Pending {
    Naslov "Nepotvrdjene poruke u redu (XPENDING)"
    $rez = docker compose exec -T redis redis-cli XPENDING logflow:events workers 2>&1
    $broj = ($rez | Select-Object -First 1).ToString().Trim()
    Write-Host ""
    Write-Host "     Nepotvrdjenih poruka: $broj" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  Poruke koje je worker preuzeo, a nije stigao potvrditi (XACK)." -ForegroundColor DarkGray
    Write-Host "  Potvrda ide tek nakon spremanja u bazu, pa se nista ne gubi." -ForegroundColor DarkGray
    Write-Host "  Pod pojacanim prometom broj ostaje visok zbog poruka u obradi;" -ForegroundColor DarkGray
    Write-Host "  zato prvo opcija 8, pa ponovno 7 da padne na nulu." -ForegroundColor DarkGray
}

function ZaustaviPromet {
    Naslov "Zaustavljam pojacani promet"
    docker rm -f burst 2>$null | Out-Null
    Write-Host "  Zaustavljeno. Pricekaj 20 sekundi pa opcija 7." -ForegroundColor Green
}

function Preuzimanja {
    Naslov "Preuzimanje zaostalih poruka"
    $r = docker compose logs worker 2>&1 | Select-String "preuzeto zaostalih"
    if ($r) {
        $r | Select-Object -Last 8
        Write-Host ""
        Write-Host "  Preostali workeri preuzeli su posao palog workera." -ForegroundColor DarkGray
    } else {
        Write-Host "  Jos nema preuzimanja. Pricekaj 10-15 sekundi." -ForegroundColor DarkGray
    }
}

function VratiWorker {
    Naslov "Vracam worker-2"
    docker start logflow-worker-2 2>$null | Out-Null
    docker rm -f burst 2>$null | Out-Null
    Start-Sleep -Seconds 3
    docker compose ps --format "table {{.Name}}\t{{.Status}}"
}

function UgasiIngest {
    Naslov "Gasim instancu ingesta"
    docker stop logflow-ingest-api-2
    Write-Host ""
    Write-Host "  Load balancer sada salje promet na preostale dvije." -ForegroundColor Green
}

function VratiIngest {
    Naslov "Vracam instancu ingesta"
    docker start logflow-ingest-api-2
}

function Otvori {
    Start-Process "http://localhost:8001"
    Start-Sleep -Seconds 2
    Start-Process "http://localhost:8000/docs"
    Write-Host "  Otvoreno u pregledniku." -ForegroundColor Green
}

function ZaustaviSve {
    Naslov "Zaustavljanje"
    docker rm -f burst 2>$null | Out-Null
    docker compose --profile load down
}

while ($true) {
    Izbornik
    $izbor = Read-Host "  Odabir"
    if ($izbor -eq "0") { break }
    switch ($izbor) {
        "1"  { Pokreni }
        "2"  { Status }
        "3"  { BrojZapisa }
        "4"  { Raspodjela }
        "5"  { PojacajPromet }
        "6"  { UgasiWorker }
        "7"  { Pending }
        "8"  { ZaustaviPromet }
        "9"  { Preuzimanja }
        "10" { VratiWorker }
        "11" { UgasiIngest }
        "12" { VratiIngest }
        "13" { Otvori }
        "14" { ZaustaviSve }
        default { Write-Host "  Nepoznat odabir." -ForegroundColor Red }
    }
    Write-Host ""
    Read-Host "  Pritisni Enter za povratak na izbornik" | Out-Null
    Clear-Host
}
