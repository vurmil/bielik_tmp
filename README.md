# Write for Bielik

Projekt składa się z trzech aplikacji:

- `app/` - testowa aplikacja FastAPI (`/` i `/health`, metryki na `/metrics`)
- `backend/` - backend FastAPI z gałęzi `team-alfa` (PostgreSQL, S3, Bielik)
- `frontend/` - aplikacja React/Vite z gałęzi `team-alfa` serwowana przez Caddy
- `monitoring/` - Prometheus, Grafana, Loki i Grafana Alloy (dashboardy i datasource'y są provisionowane automatycznie)

> **Uwaga:** `backend/` i `frontend/` pochodzą z gałęzi `team-alfa` i **nie działają w pełni** w tym zestawieniu - uruchamiane są bez bazy danych i pozostałych wymaganych zależności. Służą wyłącznie do pokazania działania monitoringu i prezentacji projektu.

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
git clone https://github.com/speakleash/write-for-bielik.git /opt/write-for-bielik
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
nano .env
chmod -R a+rX monitoring
docker compose pull
docker compose up -d
```

> `monitoring/`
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

Plik `.env` jest wymagany, ponieważ usługi `backend` i `frontend` mają `env_file: .env`. Ja zrobiłem pusty plik.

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

Grafana i porty aplikacji są zbindowane do `127.0.0.1`.

## Monitoring i logi

- **Prometheus** zbiera metryki z `app:8000/metrics`, cAdvisor.
- **Grafana** ma datasource'y `Prometheus` i `Loki` oraz dashboardy:
  - `FastAPI Observability`
  - `Cadvisor exporter`
  - `Logs` (logi kontenerów, filtr po `service`)
- **Grafana Alloy** zbiera logi wszystkich kontenerów Dockera i wysyła je do Lokiego.
- W Grafanie: **Explore → Loki** albo Dashboard **Logs** 

## Zrzuty ekranu

### Grafana - logi aplikacyjne

![Grafana - logi aplikacyjne](docs/img/grafana-logs.png)

### Grafana - Cadvisor exporter

![Grafana - Cadvisor exporter](docs/img/grafana-cadvisor.png)

### Grafana - FastAPI Observability

![Grafana - FastAPI Observability](docs/img/grafana-fastapi.png)

### CI/CD - kroki workflow

![CI/CD - kroki workflow](docs/img/ci-cd-steps.png)

### CI/CD - skan podatności (Trivy)

![CI/CD - skan podatności](docs/img/ci-cd-vulnerabilities.png)

> Zrzut pochodzi z repozytorium prywatnego. W repozytorium publicznym wyniki skanowania podatności (SARIF) mogą być widoczne w zakładce **Security and quality** - wynika to z wymagań i ograniczeń GitHub dotyczących code scaningu.

### CI/CD - Security and quality (repozytorium publiczne)

![CI/CD - Security and quality](docs/img/ci-cd-security-public.png)

> Tak wyglądałaby zakładka **Security and quality** z alertami z uploadu SARIF, gdyby repozytorium było publiczne (lub miało wykupiony GitHub Code Security).

## CI/CD

- **PR / push do `main`** — lint, typy i testy `app/` i `backend/`, build i typecheck `frontend/`.
- **Push do `main`** — odczyt wersji z pliku `VERSION`, budowa i push obrazów `app`, `backend`, `frontend` do GHCR (z etykietami OCI), skan Trivy oraz automatyczny deploy na **development**.
- **Wersjonowanie** — plik `VERSION` jest źródłem wersji; synchronizowane są też `app/pyproject.toml`, `app/uv.lock`, `backend/pyproject.toml` i `backend/uv.lock`.
- **Release** — Actions → **Version Release** → **Run workflow** i podaj wersję SemVer (np. `1.0.0`). Workflow aktualizuje pliki wersji, generuje `RELEASE_NOTES.md` (Gemini, jeśli ustawisz sekret `GEMINI_API_KEY`; w przeciwnym razie prosta lista zmian), tworzy tag `vX.Y.Z`, gałąź `release/X.Y.Z` i GitHub Release.

**Production** nie jest wdrażany automatycznie (pokaz możliwości). Aby wdrożyć ręcznie:

1. Wejdź w GitHub → **Actions** → **CI/CD**.
2. Kliknij **Run workflow**, wybierz gałąź `main`.
3. Zaznacz **Wdróż ręcznie na PROD (backend + frontend)** i uruchom.
