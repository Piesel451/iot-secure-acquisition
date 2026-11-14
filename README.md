# Bezpieczna akwizycja danych w IoT

Projekt służący do symulacji akwizycji danych z urządzeń IoT oraz porównania zabezpieczonych metod transmisji: **MQTT + TLS**, **HTTPS (REST API)** i **CoAP + DTLS**.

## Struktura projektu

```text
iot-secure-acquisition/
  docker-compose.yml
  certs/
    generate.sh
    ca/                # ca.crt, ca.key, ca.srl
    mqtt/              # server.crt, server.key
  mosquitto/config/
  node-red/data/
```

## Uruchomienie
Przed pierwszym uruchomieniem należy wygenerować certyfikaty TLS i umieścić je w `certs/ca/` i `certs/mqtt/`

W terminalu w głównym katalogu projektu:
```
docker compose run --rm cert-generator
```

Następnie należy utworzyć użytkownika w kontenerze korzystając z serwisu:
```
docker compose run --rm mqtt-init
```
W kontenerze mosquitto powstanie użtkownik "node-red" z hasłem podanym w .env

Następnie należy uruchomić kontenery:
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
1. Endpoint REST API zabezpieczony HTTPS.
2. Uwierzytelnianie, kontrola dostępu i walidacja danych.
3. Testy metryk MQTT + TLS i HTTPS.
4. Rozszerzenie o CoAP + DTLS i porównanie metryk trzech rozwiązań.

> Obecny plik Compose uruchamia Node-RED przez HTTP na porcie 1880.

## Wspólny urząd CA

Projekt używa jednego współdzielonego, samopodpisanego urzędu CA
(`certs/ca/`) do podpisywania certyfikatów usług. Obecnie generator obsługuje
tylko MQTT (`certs/mqtt/`). Przyszłe usługi, np. Modbus Security i HTTPS,
otrzymają osobne katalogi pod `certs/` i certyfikaty podpisane przez to samo CA.

Każde uruchomienie `certs/generate.sh` generuje od nowa i nadpisuje CA
oraz klucz i certyfikat MQTT. Po regeneracji klienci muszą korzystać z nowego
`ca.crt`. Odtwórz kontenery, aby wczytały nowe pliki:
`docker compose up -d --force-recreate mosquitto node-red`.
Nie uruchamiaj kilku generatorów jednocześnie.

`ca.key` jest dostępny wyłącznie dla jednorazowego generatora (profil `setup`),
nigdy dla działających kontenerów usług. Mosquitto otrzymuje publiczny certyfikat
CA oraz własny certyfikat i klucz. Node-RED otrzymuje tylko publiczny certyfikat
CA pod `/certs/ca/ca.crt`. Montowania usług są tylko do odczytu.
MQTT nadal wymaga loginu i hasła, a Node-RED weryfikuje certyfikat brokera.
Klucze i wygenerowane pliki TLS są ignorowane przez Git. Przechowuj bezpieczną
kopię CA poza repozytorium.
