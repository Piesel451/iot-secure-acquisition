# Bezpieczna akwizycja danych w IoT

Projekt służący do symulacji akwizycji danych z urządzeń IoT oraz porównania różnych metod bezpiecznej transmisji danych.

## Struktura projektu

```text
iot-secure-acquisition/
├── docker-compose.yml
├── .env
├── .example.env
├── certs/
│   ├── generate.sh
│   ├── ca/
│   ├── mqtt/
│   ├── modbus/
│   └── rest/
├── generator/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── generator.py
├── modbus/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── server.py
│   └── client.py
├── mosquitto/
│   └── config/
└── rest/
```

## Uruchomienie

Przed pierwszym uruchomieniem należy utworzyć w głównym katalogu projektu plik `.env` na podstawie przykładowych wartości z `.example.env`.

Dla REST_API_KEY oraz JWT_SECRET należy wygenerować własne secrety używając `open ssl` i umieścić je w pliku `.env`.

```bash
openssl rand -hex 32
openssl rand -hex 32
```

Następnie należy wygenerować certyfikaty TLS:

```bash
docker compose run --rm cert-generator
```

Następnie utworzyć użytkownika MQTT z hasłem określonym w pliku `.env`:

```bash
docker compose run --rm mqtt-init
```

Uruchomienie kontenerów:

```bash
docker compose up -d --build
```

Przy kolejnych uruchomieniach:

```bash
docker compose up -d
```

Sprawdzenie statusu i logów:

```bash
docker compose ps
docker compose logs -f
```

Podgląd topiców i wiadomości (Redpanda Console) dostępny jest pod adresem: **http://localhost:8080**

Przed uruchomieniem testów bezpieczeństwa LLM należy skonfigurować plik `.env` w głównym katalogu projektu — wpisać własny klucz API (`LLM_API_KEY`), adres endpointu (`LLM_BASE_URL`), wybrać odpowiedni model obsługujący wywoływanie narzędzi (`LLM_MODEL`, np. `gemini-3.5-flash-lite`):

```env
LLM_API_KEY=twoj_klucz_api
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-3.5-flash-lite
```

Następnie należy uruchomić kontenery z usługami (użyć flagi `--build` jeśli wcześniej ich nie zbudowano), zbudować obraz agenta i wystartować audyt:

Dla wersji hardened:
```bash
docker compose up -d

docker compose -f docker-compose.yml -f docker-compose-audit.yml run --rm --build audit-agent
```

Dla wersji vulnerable:
```bash
docker compose -f docker-compose.yml -f docker-compose-vuln.yml up -d

docker compose -f docker-compose.yml -f docker-compose-audit.yml run --rm --build -e SCENARIO_NAME=vuln audit-agent
```

## Zatrzymywanie

```bash
docker compose stop    # Zatrzymanie kontenerów
docker compose start   # Wznowienie kontenerów
docker compose down    # Usunięcie kontenerów i sieci
```

## Certyfikaty TLS

Projekt wykorzystuje wspólny urząd certyfikacji (CA) do podpisywania certyfikatów poszczególnych usług.

Certyfikaty przechowywane są w katalogu `certs/`. Ponowne uruchomienie generatora nadpisuje dotychczasowe certyfikaty.

## Redpanda / Kafka API

Projekt wykorzystuje **Redpande** - lekki broker w 100% kompatybilny z API Apache Kafka jako centralną szynę zdarzeń:

- `sim.sensors` — wspólny strumień wygenerowanych pomiarów z serwisu `generator/` (JSON: `sensorId`, `seq`, `temperature`, `humidity`, `timestamp`).
- `iot.ingested` — docelowy topic zbiorczy, na który będą trafiać odebrane pomiary z poszczególnych protokołów (MQTT, Modbus, REST).

## Plan rozwoju

1. **MQTT + mTLS + ACL** — zabezpieczona komunikacja w modelu Publish/Subscribe z brokerem Mosquitto.
2. **Modbus/ + mTLS** — zabezpieczony cykliczny odczyt danych z rejestrów urządzeń. (mTLS obowiazkowo - Modbus nie ma mechanizmu login/hasło — bez mTLS każdy w sieci może połączyć się z serwerem i odczytać rejestry)
3. **REST API + HTTPS + APIKey JWT** — komunikacja w modelu Request/Response (w FastAPI).
4. **Centralizacja danych (Redpanda)** — jeden wspólny generator pomiarów w Pythonie oraz centralna szyna zdarzeń Kafka (lub lekka Redpanda), aby wszystkie protokoły pracowały na identycznym strumieniu danych i przekazywały wyniki w jedno miejsce. W projekcie szyna danych działa w trybie deweloperskim bez uwierzytelniania. Agenci w pentestach ignoują tę podatność.
5. **Testy bezpieczeństwa i pentesty z LLM** — porównanie mechanizmów bezpieczeństwa i wydajności wybranych protokołów oraz 2–3 kontrolowane eksperymenty w izolowanej sieci Docker, w których agent LLM audytuje wersję podatną i utwardzoną środowiska (m.in. słabe CA / MITM, brak mTLS i ACL, podatność warstwy aplikacyjnej w REST).


docker compose exec redpanda rpk topic consume iot.ingested --offset 0:18275 | grep -E "99\.99|sensor-99"