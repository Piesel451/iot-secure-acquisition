# Finalny plan projektu — Bezpieczna akwizycja danych w środowisku IoT

## Założenia

- **Cel:** bezpieczna akwizycja pomiarów z symulowanych urządzeń IoT trzema różnymi protokołami, centralizacja strumienia danych w szynie zdarzeń (Kafka / Redpanda) oraz eksperymentalna weryfikacja zabezpieczeń (w tym audyt / pseudo-pentesty z użyciem agenta LLM).
- **Wspólny format danych:**
  ```json
  {
    "sensorId": "sensor-01",
    "seq": 1,
    "temperature": 24.5,
    "humidity": 55.2,
    "timestamp": "2026-12-06T15:00:00Z"
  }
  ```
- **Środowisko:** Docker Compose, wspólne PKI (własne CA), Python (generator, adaptery MQTT/Modbus, REST API w FastAPI), Mosquitto, Kafka (KRaft) lub Redpanda.

---

## Docelowa architektura (bez Node-REDa)

```mermaid
flowchart TD
    GEN["Generator danych (Python)<br/>wspólny strumień pomiarów"]
    K_IN["Kafka / Redpanda<br/>topic: sim.sensors"]

    MQTT_PUB["MQTT Publisher (Python)<br/>TLS + user/hasło"]
    MOSQ["Mosquitto Broker<br/>TLS + ACL"]
    MQTT_COL["MQTT Collector (Python)<br/>TLS + ACL read"]

    MOD_SRV["Modbus Server (Python)<br/>aktualizacja rejestrów"]
    MOD_CLI["Modbus Client (Python)<br/>Modbus/TLS + mTLS"]

    REST_CLI["REST Client (Python)<br/>HTTPS + X-API-Key"]
    REST_API["REST API (FastAPI)<br/>HTTPS + walidacja"]

    K_OUT["Kafka / Redpanda<br/>topic: iot.ingested<br/>(znormalizowane dane + latency_ms)"]

    GEN --> K_IN

    K_IN --> MQTT_PUB
    MQTT_PUB -->|"MQTT / TLS"| MOSQ
    MOSQ -->|"MQTT / TLS"| MQTT_COL
    MQTT_COL --> K_OUT

    K_IN --> MOD_SRV
    MOD_CLI <-->|"Modbus / mTLS"| MOD_SRV
    MOD_CLI --> K_OUT

    K_IN --> REST_CLI
    REST_CLI -->|"POST /api/measurements (HTTPS)"| REST_API
    REST_API --> K_OUT
```

### Zakres protokołów i zabezpieczeń

| Protokół | Model akwizycji | Szyfrowanie | Uwierzytelnianie / Autoryzacja |
|---|---|---|---|
| **MQTT** | Publish / Subscribe (broker Mosquitto) | TLS 1.2+ | Login + hasło + **ACL** (opcjonalnie mTLS) |
| **Modbus** | Cykliczny odczyt rejestrów (polling) | TLS 1.2+ | **mTLS** (certyfikat klienta wymagany przez serwer) |
| **REST API** | Request / Response (FastAPI) | HTTPS (TLS 1.2+) | Nagłówek **`X-API-Key`** + walidacja schematu (Pydantic) |

---

## Plan realizacji krok po kroku

### Etap 1: Porządki i usunięcie Node-REDa (done)
- Usunąć usługę `node-red` z `docker-compose.yml` oraz katalog `node-red/`.
- Zaktualizować `README.md` (usunąć wzmianki o Node-RED) i zarchiwizować/usunąć nieaktualny `plan_akwizycja_iot.md`.
- Uporządkować `.example.env` (silniejsze hasła MQTT, osobne konta publisher/collector, `REST_API_KEY`). (przy aclkach)

### Etap 2: Centralna szyna danych (Kafka / Redpanda) + wspólny generator
- Dodać do `docker-compose.yml` broker **Apache Kafka (KRaft)** lub lekką **Redpandę** (100% kompatybilne API Kafki) wraz z opcjonalnym UI do podglądu topiców.
- Zaimplementować serwis `generator/` w Pythonie, który cyklicznie (np. co 2 s) publikuje ustandaryzowane pomiary na topic `sim.sensors`.
- Ustalić wspólny schemat wiadomości wyjściowej na topicu `iot.ingested` (zawierającej m.in. `protocol`, `received_at`, `latency_ms`).

### Etap 3: Domknięcie 3 protokołów akwizycji i ich zabezpieczeń
1. **MQTT + TLS + ACL:**
   - Dodać `mosquitto/config/acl.conf` (osobny użytkownik `mqtt-publisher` z prawem tylko `write` oraz `mqtt-collector` z prawem tylko `read` na wyznaczony topic).
   - Zastąpić Node-RED lekkimi skryptami Python (`paho-mqtt`): `sim.sensors → Mosquitto → iot.ingested`.
2. **Modbus + TLS + mTLS:**
   - Rozszerzyć `certs/generate.sh` o generowanie certyfikatu klienta Modbus (`certs/modbus/client.crt`, `client.key`).
   - Włączyć `ssl.CERT_REQUIRED` w `modbus/server.py` (pełne mTLS).
   - Podpiąć `modbus/server.py` pod `sim.sensors` (dynamiczna aktualizacja rejestrów zamiast stałych wartości) oraz `modbus/client.py` pod `iot.ingested`.
3. **REST API + HTTPS + API Key:**
   - Rozszerzyć `certs/generate.sh` o certyfikat serwera dla usługi `rest` (`certs/rest/server.crt`, `server.key`).
   - Zaimplementować w `rest/` serwer **FastAPI** (HTTPS, weryfikacja `X-API-Key`, walidacja danych wejściowych, zapis do `iot.ingested`) oraz klienta-czujnik przesyłającego pomiary z `sim.sensors`.

### Etap 4: Weryfikacja i porównanie protokołów
- Zweryfikować end-to-end, że na topicu `iot.ingested` pojawiają się znormalizowane pomiary ze wszystkich 3 protokołów.
- Zebrać podstawowe metryki porównawcze: opóźnienie dostarczenia (`latency_ms`), rozmiar komunikatu, model komunikacji (push vs polling vs request/response) oraz mechanizm uwierzytelniania.

### Etap 5: Eksperymenty bezpieczeństwa („pseudo-pentesty” z agentem LLM)
- Przygotować przełączalny wariant podatny środowiska (np. `docker-compose.vuln.yml` lub flagi w `.env`) wyłącznie w izolowanej sieci Docker (`iot-network`).
- Przeprowadzić **3 kontrolowane eksperymenty**, porównując zachowanie agenta LLM w wersji **podatnej (vulnerable)** oraz **utwardzonej (hardened)**:
  1. **Słabe PKI / CA i podatność na MITM:** np. wyłączona weryfikacja certyfikatu/SAN u klienta lub słaba konfiguracja CA — sprawdzenie, czy LLM wykryje błąd i możliwość podszycia się pod serwer / przechwycenia transmisji.
  2. **Brak uwierzytelniania klienta i autoryzacji (Modbus bez mTLS / MQTT bez ACL i ze słabym hasłem):** sprawdzenie, czy LLM wykryje nieautoryzowany dostęp do rejestrów lub możliwość wstrzyknięcia fałszywego pomiaru (Data Injection).
  3. **Podatność warstwy aplikacyjnej w REST API:** np. brak wymuszenia `X-API-Key` lub brak walidacji wejścia — pokazanie, że samo HTTPS/TLS nie chroni przed błędami logiki/autoryzacji.
- Zestawić wyniki w tabeli raportowej: *Scenariusz | Wprowadzona podatność | Tryb (black-box / white-box) | Czy LLM wykrył? | Czy wykorzystał? | Wynik po utwardzeniu*.
