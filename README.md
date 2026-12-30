# Write for Bielik

Projekt składa się z trzech aplikacji:

- `app/` — testowa aplikacja FastAPI (`/` i `/health`, metryki na `/metrics`)
- `backend/` — backend FastAPI z gałęzi `team-alfa` (PostgreSQL, S3, Bielik)
- `frontend/` — aplikacja React/Vite z gałęzi `team-alfa` serwowana przez Caddy
- `monitoring/` — Prometheus, Grafana, Loki i Grafana Alloy (dashboardy i datasource'y są provisionowane automatycznie)

> **Uwaga:** `backend/` i `frontend/` pochodzą z gałęzi `team-alfa` i **nie działają w pełni** w tym zestawieniu — uruchamiane są bez bazy danych i pozostałych wymaganych zależności. Służą wyłącznie do pokazania działania monitoringu i prezentacji projektu.

## Wymagania

- Docker Engine z pluginem `docker compose`
- Git (opcjonalnie, jeśli kopiujesz pliki ręcznie)

## Uruchomienie na serwerze

Potrzebne są:

- `docker-compose.yml`
- katalog `monitoring/` (w całości, z podkatalogami `grafana/provisioning` i `grafana/dashboards`)
- plik `.env`

### Wariant 1: klonowanie repo

```bash
git clone https://github.com/vurmil/bielik_tmp.git /opt/write-for-bielik
cd /opt/write-for-bielik
cp .env.example .env
nano .env
chmod -R a+rX monitoring
docker compose pull
docker compose up -d
```

### Wariant 2: skopiowanie plików na serwer

Z lokalnego repo:

```bash
scp docker-compose.yml root@TWOJ_SERWER:/opt/
scp -r monitoring root@TWOJ_SERWER:/opt/
scp .env.example root@TWOJ_SERWER:/opt/.env
```

Następnie na serwerze:

```bash
cd /opt
nano .env                 # uzupełnij wartości
chmod -R a+rX monitoring  # Prometheus/Grafana muszą móc czytać konfigurację
docker compose pull
docker compose up -d
```

> `monitoring/` musi mieć układ zgodny z repo:
>
> ```
> monitoring/
> ├── prometheus.yml
> ├── loki.yml
> ├── alloy.alloy
> └── grafana/
>     ├── dashboards/
>     └── provisioning/
>         ├── dashboards/
>         └── datasources/
> ```

## Konfiguracja `.env`

Przykład znajduje się w `.env.example`. Najważniejsze zmienne:

- `GRAFANA_PASSWORD` — hasło administratora Grafany (login: `admin`)
- `SITE_ADDRESS` — adres głównej strony dla Caddy, np. `example.com`
- `ADMIN_ADDRESS` / `ADMIN_ALLOW` — adres i dozwolone IP panelu admina
- `PG*` — dane połączenia z PostgreSQL dla backendu
- `AWS_*` i `S3_BUCKET` — dostęp do magazynu zdjęć S3
- `BIELIK_URL`, `BIELIK_MODEL`, `TEXT_STOCK` — konfiguracja generowania tekstów

Plik `.env` jest wymagany, ponieważ usługi `backend` i `frontend` mają `env_file: .env`.

## Dostęp do usług

Po `docker compose up -d`:

| Usługa | Adres | Uwagi |
|---|---|---|
| app | `http://127.0.0.1:8001` | testowa aplikacja FastAPI |
| backend | `http://127.0.0.1:8000` | właściwy backend |
| frontend | porty `80`/`443` | domena z `SITE_ADDRESS` |
| Grafana | `http://127.0.0.1:3000` | login `admin`, hasło z `GRAFANA_PASSWORD` |
| Prometheus | tylko w sieci Dockera | zbieranie metryk |
| Loki | tylko w sieci Dockera | logi kontenerów, retencja 14 dni |

Grafana i porty aplikacji są zbindowane do `127.0.0.1`. Do przeglądania z zewnątrz użyj tunelu SSH:

```bash
ssh -L 3000:127.0.0.1:3000 root@TWOJ_SERWER
```

i wejdź na `http://127.0.0.1:3000`.

## Monitoring i logi

- **Prometheus** zbiera metryki z `app:8000/metrics`, siebie i cAdvisor.
- **Grafana** ma datasource'y `Prometheus` i `Loki` oraz dashboardy:
  - `FastAPI Observability`
  - `Cadvisor exporter`
  - `Logs` (logi kontenerów, filtr po `service`)
- **Grafana Alloy** zbiera logi wszystkich kontenerów Dockera i wysyła je do Lokiego.
- W Grafanze: **Explore → Loki**, np. `{service="backend"}` lub `{service=~"app|backend|frontend"}`.

## Zrzuty ekranu

### Grafana — logi aplikacyjne

![Grafana - logi aplikacyjne](docs/img/grafana-logs.png)

### Grafana — Cadvisor exporter

![Grafana - Cadvisor exporter](docs/img/grafana-cadvisor.png)

### Grafana — FastAPI Observability

![Grafana - FastAPI Observability](docs/img/grafana-fastapi.png)

### CI/CD — kroki workflow

![CI/CD - kroki workflow](docs/img/ci-cd-steps.png)

### CI/CD — skan podatności (Trivy)

![CI/CD - skan podatności](docs/img/ci-cd-vulnerabilities.png)

> Zrzut pochodzi z repozytorium prywatnego. W repozytorium publicznym wyniki skanowania podatności (SARIF) mogą być widoczne w zakładce **Security and quality** — wynika to z wymagań i ograniczeń GitHub dotyczących code scaningu: [About code scanning](https://docs.github.com/en/code-security/code-scanning/introduction-to-code-scanning/about-code-scanning).

### CI/CD — Security and quality (repozytorium publiczne)

![CI/CD - Security and quality](docs/img/ci-cd-security-public.png)

> Tak wyglądałaby zakładka **Security and quality** z alertami z uploadu SARIF, gdyby repozytorium było publiczne (lub miało wykupiony GitHub Code Security). Szczegóły i wymagania: [Managing code scanning alerts](https://docs.github.com/en/code-security/code-scanning/managing-code-scanning-alerts/managing-code-scanning-alerts-for-your-repository).

## Aktualizacja

```bash
cd /opt/write-for-bielik   # lub katalog z docker-compose.yml
docker compose pull
docker compose up -d
```

Restart pojedynczej usługi:

```bash
docker compose up -d --force-recreate grafana
```

## Przydatne komendy

```bash
docker compose ps
docker compose logs -f --tail=100 backend
docker compose logs -f --tail=100 alloy
docker compose down
```

## CI/CD

GitHub Actions (`.github/workflows/ci-cd.yml`) na każdym PR i pushu do `main`:

- uruchamia lint, typy i testy dla `app/` i `backend/`
- buduje i sprawdza typy frontendu (`tsc --noEmit` + Vite)

Na `main` dodatkowo:

- buduje i wypycha obrazy `app`, `backend`, `frontend` do GHCR
- skanuje obrazy Trivy
- automatycznie wdraża `backend` i `frontend` tylko na **development** — katalog `/opt/write-for-bielik-dev`, sekrety `DEV_VPS_HOST`, `DEV_VPS_USER`, `DEV_SSH_PRIVATE_KEY`

**Production** nie jest wdrażany automatycznie. Aby wdrożyć ręcznie:

1. Wejdź w GitHub → **Actions** → **CI/CD**.
2. Kliknij **Run workflow**, wybierz gałąź `main`.
3. Zaznacz **Wdróż ręcznie na PROD (backend + frontend)** i uruchom.

Wdrożenie produkcyjne używa katalogu `/opt/write-for-bielik` oraz sekretów `VPS_HOST`, `VPS_USER`, `SSH_PRIVATE_KEY`.

Aplikacja `app` nie jest automatycznie wdrażana przez CI — jej obraz jest budowany i skanowany, ale nie jest aktualizowany na VPS.

Jeśli przy `docker compose pull` pojawi się błąd `unauthorized`, zaloguj się do GHCR tokenem z uprawnieniem `read:packages`:

```bash
echo "TWÓJ_PAT" | docker login ghcr.io -u vurmil --password-stdin
```

## Częste problemy

- `permission denied` dla plików z `monitoring/` — wykonaj `chmod -R a+rX monitoring`.
- `grafana` nie widzi datasource'ów/dashboardów — sprawdź, czy `monitoring/grafana/provisioning` i `monitoring/grafana/dashboards` mają poprawny układ i przeładuj Grafanę:
  ```bash
  docker compose up -d --force-recreate grafana
  ```
- `frontend` restartuje się — sprawdź `docker compose logs frontend`; najczęściej brakuje `SITE_ADDRESS` w `.env`.
- brak logów w Loki — sprawdź, czy kontener `alloy` działa (`docker compose ps alloy`) i czy ma dostęp do `/var/run/docker.sock`.
