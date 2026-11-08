# Bezpieczna akwizycja danych w IoT

Projekt służący do symulacji akwizycji danych z urządzeń IoT oraz porównania zabezpieczonych metod transmisji: **MQTT + TLS**, **HTTPS (REST API)** i **CoAP + DTLS**.

## Struktura projektu

```text
iot-secure-acquisition/
├── docker-compose.yml       # Definicja usług i sieci Docker
├── mosquitto/
│   ├── config/
│   │   └── mosquitto.conf   # Konfiguracja brokera MQTT
│   └── certs/               # Certyfikaty TLS (tworzone lokalnie)
└── node-red/
    └── data/                # Dane i ustawienia Node-RED
```

## Uruchomienie
Przed pierwszym uruchomieniem należy wygenerować certyfikaty TLS i umieścić je w `mosquitto/certs/`

W terminalu w głównym katalogu projektu:
```
docker compose run --rm cert-generator
```


```powershell
docker compose up -d
```

Sprawdzenie statusu usług:

```powershell
docker compose ps
```

Podgląd logów:

```powershell
docker compose logs -f
```

Po uruchomieniu edytor Node-RED jest dostępny pod adresem:

**http://localhost:1880**

W sieci Docker usługi komunikują się po nazwach:

- Node-RED: `node-red:1880`
- Mosquitto (MQTT + TLS): `mosquitto:8883`

## Zatrzymywanie i ponowne uruchamianie

```powershell
# Zatrzymanie kontenerów
docker compose stop

# Wznowienie zatrzymanych kontenerów
docker compose start

# Zatrzymanie i usunięcie kontenerów oraz sieci projektu
docker compose down

# Ponowne utworzenie i uruchomienie usług
docker compose up -d
```

Po zmianie `mosquitto/config/mosquitto.conf` zrestartuj broker:

```powershell
docker compose restart mosquitto
```

## Plan rozwoju

1. Generator pomiarów w Node-RED.
2. Broker Mosquitto z TLS i transmisja MQTT.
3. Endpoint REST API zabezpieczony HTTPS.
4. Uwierzytelnianie, kontrola dostępu i walidacja danych.
5. Testy bezpieczeństwa, wydajności i niezawodności MQTT + TLS oraz HTTPS.
6. Rozszerzenie o CoAP + DTLS i porównanie trzech rozwiązań.

> Obecny plik Compose uruchamia Node-RED przez HTTP na porcie 1880. HTTPS wymaga osobnej konfiguracji TLS lub reverse proxy. Przed udostępnieniem środowiska poza komputer lokalny należy również skonfigurować uwierzytelnianie i uprawnienia dostępu.
