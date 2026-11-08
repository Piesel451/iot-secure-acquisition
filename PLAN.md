# Plan projektu – Bezpieczna akwizycja danych w środowisku IoT

## 1. Ogólny plan projektu

**Temat:** Metody i środki bezpiecznej akwizycji danych w środowisku sieciowym IoT.

**Cel projektu:** Implementacja systemu symulującego akwizycję danych z urządzeń IoT oraz porównanie trzech metod bezpiecznej transmisji danych: MQTT + TLS, HTTPS i CoAP + DTLS.

Projekt obejmuje analizę skuteczności mechanizmów bezpieczeństwa, wydajności transmisji oraz niezawodności dostarczania pomiarów.

Wszystkie protokoły będą wykorzystywane w konfiguracjach zabezpieczonych. Badania nie obejmują porównywania transmisji szyfrowanej i nieszyfrowanej.

### Porównywane technologie

| Technologia | Mechanizmy bezpieczeństwa | Charakterystyka |
|---|---|---|
| MQTT + TLS | TLS, uwierzytelnianie, ACL | Lekki protokół publish/subscribe wykorzystujący brokera |
| HTTPS (REST API) | TLS, uwierzytelnianie tokenami | Komunikacja klient–serwer, popularna w systemach chmurowych |
| CoAP + DTLS | DTLS, uwierzytelnianie | Lekki protokół przeznaczony dla urządzeń IoT o ograniczonych zasobach |

### Zakres badań

1. **Bezpieczeństwo** – poufność, integralność, uwierzytelnianie, kontrola dostępu i odporność na nieautoryzowane przesyłanie danych.
2. **Wydajność** – opóźnienia, przepustowość, wielkość ruchu sieciowego i zużycie zasobów.
3. **Niezawodność** – zachowanie systemu podczas utraty pakietów, zwiększonych opóźnień i przerw w komunikacji.

Głównym przedmiotem porównania będą możliwości bezpiecznej akwizycji danych oferowane przez poszczególne rozwiązania oraz kompromisy pomiędzy bezpieczeństwem, wydajnością i niezawodnością.

## 2. Przygotowanie środowiska w Node-RED

### Wykorzystywane technologie

- **Node-RED** – symulacja urządzeń IoT, generowanie i przetwarzanie danych.
- **Eclipse Mosquitto** – broker MQTT obsługujący TLS.
- **HTTP In / HTTP Request** – obsługa komunikacji REST przez HTTPS.
- **Wireshark** – analiza ruchu sieciowego i wielkości przesyłanych danych.
- **Docker** – opcjonalna konteneryzacja komponentów.
- **Dashboard Node-RED** – wizualizacja pomiarów i wyników eksperymentów.
- **Biblioteka CoAP** – obsługa komunikacji CoAP z zabezpieczeniem DTLS.

### Architektura systemu

System będzie składał się z generatora pomiarów, trzech zabezpieczonych kanałów komunikacyjnych oraz wspólnego modułu odbierającego i weryfikującego dane.

**Generator danych (Node-RED)**

Symulacja inteligentnego licznika energii elektrycznej. Generator będzie tworzył pomiary zawierające:

- `deviceId` – identyfikator urządzenia.
- `sequence` – numer kolejny pomiaru.
- `value` – wartość pomiaru.
- `timestamp` – czas wygenerowania pomiaru.

Przykładowa wiadomość:

```json
{
  "deviceId": "meter-001",
  "sequence": 1,
  "value": 54.32,
  "timestamp": 1794142800000
}
```

**Kanały transmisyjne**

- MQTT + TLS → broker Mosquitto → odbiornik MQTT.
- HTTPS → REST API → odbiornik HTTP.
- CoAP + DTLS → serwer CoAP → odbiornik CoAP.

Wszystkie kanały będą przekazywały dane do wspólnego modułu przetwarzania, odpowiedzialnego za walidację pomiarów, rejestrowanie czasu odbioru i zbieranie statystyk.

### Konfiguracja Node-RED

1. Utworzenie przepływu `IoT Simulator`.
2. Dodanie węzła `Inject`, uruchamiającego generowanie pomiarów w określonych odstępach czasu.
3. Dodanie węzła `Function`, generującego pomiary i przypisującego numery sekwencyjne.
4. Przygotowanie osobnych przepływów dla MQTT + TLS i HTTPS.
5. Utworzenie wspólnego modułu przetwarzania odebranych pomiarów.
6. Dodanie rejestrowania wyników eksperymentów.
7. Przygotowanie dashboardu przedstawiającego aktualne pomiary i statystyki transmisji.

## 3. Implementacja MQTT + TLS vs HTTPS

### Etap 1 – Komunikacja MQTT + TLS

1. Instalacja i uruchomienie brokera Mosquitto.
2. Przygotowanie certyfikatów TLS.
3. Konfiguracja zabezpieczonego połączenia MQTT na porcie `8883`.
4. Konfiguracja uwierzytelniania klientów.
5. Przygotowanie list kontroli dostępu ACL.
6. Utworzenie przepływu publikującego pomiary na temat `iot/meters/001`.
7. Utworzenie przepływu subskrybującego ten temat.
8. Weryfikacja poprawności odbieranych danych.
9. Rejestrowanie czasu odbioru i numerów sekwencyjnych wiadomości.

Komunikacja będzie realizowana wyłącznie przez połączenie MQTT zabezpieczone TLS.

### Etap 2 – Komunikacja HTTPS (REST API)

1. Konfiguracja HTTPS dla Node-RED lub serwera pośredniczącego obsługującego TLS.
2. Przygotowanie certyfikatu serwera.
3. Utworzenie endpointu `POST /api/measurements` za pomocą węzła `HTTP In`.
4. Konfiguracja węzła `HTTP Request` do wysyłania pomiarów przez HTTPS.
5. Implementacja uwierzytelniania klientów, np. za pomocą tokenów.
6. Ograniczenie dostępu do endpointu przyjmującego pomiary.
7. Przesyłanie danych w formacie JSON.
8. Implementacja odpowiedzi HTTP potwierdzającej przyjęcie pomiaru.
9. Przekazanie danych do wspólnego modułu przetwarzania.
10. Rejestrowanie czasu odbioru i numerów sekwencyjnych wiadomości.

### Etap 3 – Wspólny moduł bezpieczeństwa i walidacji

Implementacja mechanizmów działających niezależnie od wykorzystywanego protokołu:

1. Walidacja struktury odbieranych wiadomości.
2. Sprawdzanie poprawności identyfikatora urządzenia.
3. Weryfikacja dopuszczalnego zakresu wartości pomiarowych.
4. Wykrywanie powtórzonych wiadomości na podstawie identyfikatora urządzenia i numeru sekwencyjnego.
5. Rejestrowanie zaakceptowanych i odrzuconych pomiarów.
6. Opcjonalna implementacja HMAC do weryfikacji integralności i autentyczności wiadomości na poziomie aplikacji.

Moduł umożliwi sprawdzenie, które zagrożenia są ograniczane przez zabezpieczenia transportowe, a które wymagają dodatkowej weryfikacji danych.

## 4. Porównanie MQTT + TLS i HTTPS

### 4.1. Bezpieczeństwo transmisji

| Eksperyment | Cel |
|---|---|
| Analiza zaszyfrowanej transmisji | Weryfikacja ochrony poufności przesyłanych pomiarów |
| Nieautoryzowany klient | Sprawdzenie możliwości wysłania danych bez poprawnego uwierzytelnienia |
| Nieprawidłowe poświadczenia | Sprawdzenie odrzucania nieautoryzowanych połączeń lub żądań |
| Kontrola dostępu | Weryfikacja ograniczenia dostępu do tematów MQTT i endpointów REST |
| Replay attack | Sprawdzenie wykrywania powtórzonych wiadomości |
| Nieprawidłowy pomiar | Sprawdzenie działania walidacji wartości pomiarowych |

Testy zostaną przeprowadzone w kontrolowanym środowisku laboratoryjnym.

TLS zapewnia poufność i integralność transmisji, ale nie gwarantuje prawdziwości danych wygenerowanych przez urządzenie. Z tego powodu walidacja wartości i wykrywanie powtórzonych wiadomości będą analizowane jako dodatkowe mechanizmy bezpieczeństwa.

### 4.2. Wydajność

| Metryka | Sposób pomiaru |
|---|---|
| Opóźnienie | Czas od wysłania do zaakceptowania pomiaru przez odbiornik |
| Przepustowość | Liczba poprawnie przetworzonych pomiarów na sekundę |
| Wielkość ruchu | Liczba bajtów przesyłanych przez sieć na jeden pomiar |
| Zużycie CPU | Obciążenie procesora podczas transmisji |
| Zużycie RAM | Wykorzystanie pamięci przez komponenty systemu |
| Czas zestawienia połączenia | Czas potrzebny do ustanowienia zabezpieczonego połączenia |

Testy zostaną wykonane przy różnych częstotliwościach generowania pomiarów, np. 10, 100 i 1000 wiadomości na sekundę, w granicach możliwości środowiska testowego.

Porównanie będzie dotyczyło kosztu działania zabezpieczonych rozwiązań, a nie narzutu TLS względem transmisji nieszyfrowanej.

### 4.3. Niezawodność

Badanie zachowania systemu w następujących warunkach:

- Normalna komunikacja bez zakłóceń.
- Utrata 5% pakietów.
- Utrata 10% pakietów.
- Dodatkowe opóźnienie sieciowe 50 ms.
- Dodatkowe opóźnienie sieciowe 200 ms.
- Chwilowe przerwanie połączenia.

Analizowane parametry:

- Liczba poprawnie dostarczonych pomiarów.
- Liczba utraconych pomiarów.
- Liczba zduplikowanych wiadomości.
- Czas przywrócenia komunikacji.

W testach zostaną uwzględnione różnice między MQTT QoS 0/1 a mechanizmami potwierdzania i ponawiania żądań HTTP.

### 4.4. Wyniki pierwszego porównania

Przygotowanie wykresów i tabel przedstawiających:

1. MQTT + TLS vs HTTPS – średnie opóźnienia i percentyl 95.
2. Porównanie przepustowości przy różnej liczbie pomiarów.
3. Porównanie wielkości ruchu sieciowego.
4. Porównanie zużycia CPU i RAM.
5. Porównanie czasu zestawiania zabezpieczonych połączeń.
6. Skuteczność uwierzytelniania i kontroli dostępu.
7. Skuteczność wykrywania powtórzonych i nieprawidłowych wiadomości.
8. Niezawodność transmisji przy zakłóceniach sieciowych.

Pomiary zostaną przeprowadzone w porównywalnych warunkach, z wykorzystaniem identycznych danych wejściowych i osobnych serii testowych dla każdego protokołu.

## 5. Rozszerzenie systemu o CoAP + DTLS

### Etap 1 – Implementacja komunikacji

1. Wybór biblioteki lub dodatkowego modułu obsługującego CoAP.
2. Wybór implementacji umożliwiającej wykorzystanie DTLS.
3. Uruchomienie serwera CoAP.
4. Dodanie klienta CoAP wysyłającego pomiary z generatora.
5. Implementacja zasobu przyjmującego pomiary.
6. Przekazywanie danych do wspólnego modułu przetwarzania.
7. Weryfikacja poprawności komunikacji.

W przypadku braku odpowiedniego modułu Node-RED zostanie wykorzystana dodatkowa usługa, np. napisana w Pythonie. Wybrana biblioteka musi obsługiwać wymagany wariant DTLS.

### Etap 2 – Implementacja zabezpieczeń

1. Konfiguracja DTLS.
2. Przygotowanie kluczy lub certyfikatów wymaganych przez wybraną implementację.
3. Konfiguracja uwierzytelniania urządzeń.
4. Weryfikacja poprawności ustanawiania zabezpieczonych sesji.
5. Sprawdzenie odrzucania klientów z nieprawidłowymi poświadczeniami.
6. Weryfikacja poufności i integralności transmisji.
7. Integracja z istniejącym modułem walidacji pomiarów.
8. Rejestrowanie statystyk transmisji.

OSCORE może stanowić dodatkowy wariant badawczy, jeżeli pozwolą na to możliwości wybranej implementacji.

## 6. Porównanie MQTT + TLS vs HTTPS vs CoAP + DTLS

Po zakończeniu implementacji CoAP wszystkie eksperymenty zostaną przeprowadzone dla trzech zabezpieczonych rozwiązań.

### 6.1. Macierz porównawcza

| Rozwiązanie | Transport | Zabezpieczenie |
|---|---|---|
| MQTT | TCP | TLS |
| HTTP/REST | TCP | HTTPS (TLS) |
| CoAP | UDP | DTLS |

Każdy wariant będzie testowany z wykorzystaniem tego samego generatora danych oraz wspólnego modułu przetwarzania.

### 6.2. Porównanie bezpieczeństwa

Analiza następujących aspektów:

1. Poufność przesyłanych danych.
2. Integralność transmisji.
3. Sposoby uwierzytelniania urządzeń.
4. Mechanizmy kontroli dostępu.
5. Odporność na nieautoryzowane przesyłanie pomiarów.
6. Możliwości wykrywania powtórzonych wiadomości.
7. Możliwości walidacji nieprawidłowych wartości pomiarowych.
8. Złożoność konfiguracji zabezpieczeń.

Porównanie pozwoli określić, jakie mechanizmy bezpieczeństwa oferują poszczególne rozwiązania oraz jakie dodatkowe zabezpieczenia należy zaimplementować na poziomie aplikacji.

### 6.3. Porównanie wydajności

Przygotowanie zbiorczych wyników obejmujących:

- Średnie opóźnienia i percentyl 95 opóźnień.
- Przepustowość każdego protokołu.
- Wielkość ruchu sieciowego na jeden pomiar.
- Zużycie CPU i RAM.
- Czas zestawiania zabezpieczonych połączeń.
- Wpływ częstotliwości generowania pomiarów na wydajność.

Wszystkie pomiary będą wykonywane z włączonym szyfrowaniem i uwierzytelnianiem.

### 6.4. Porównanie niezawodności

Analiza działania protokołów podczas utraty pakietów, zwiększonych opóźnień i przerw w komunikacji.

Uwzględnione zostaną mechanizmy potwierdzania dostarczenia wiadomości:

- MQTT – QoS 0 i QoS 1.
- HTTP – odpowiedzi HTTP i ponawianie żądań.
- CoAP – wiadomości Confirmable i Non-confirmable.

Porównanie obejmie skuteczność dostarczania danych oraz koszt wykorzystania mechanizmów zwiększających niezawodność.

### 6.5. Opracowanie wyników końcowych

Na podstawie przeprowadzonych eksperymentów zostaną przygotowane:

1. Zbiorcza tabela porównawcza trzech zabezpieczonych rozwiązań.
2. Wykresy opóźnień i przepustowości.
3. Porównanie wielkości ruchu sieciowego i zużycia zasobów.
4. Porównanie mechanizmów uwierzytelniania i kontroli dostępu.
5. Analiza niezawodności akwizycji danych.
6. Ocena złożoności implementacji i konfiguracji zabezpieczeń.
7. Wskazanie zastosowań, w których poszczególne protokoły mogą być najbardziej odpowiednie.

**Główne pytanie badawcze:**

Jak różne metody bezpiecznej transmisji danych, wykorzystujące MQTT + TLS, HTTPS oraz CoAP + DTLS, wpływają na bezpieczeństwo, wydajność i niezawodność akwizycji danych w środowisku IoT?

## 7. Harmonogram realizacji

| Etap | Zakres |
|---|---|
| 1 | Przygotowanie Node-RED i generatora pomiarów |
| 2 | Konfiguracja Mosquitto z TLS i implementacja MQTT |
| 3 | Konfiguracja HTTPS i implementacja REST API |
| 4 | Implementacja uwierzytelniania, kontroli dostępu i walidacji danych |
| 5 | Badania bezpieczeństwa MQTT + TLS i HTTPS |
| 6 | Pomiary wydajności i niezawodności MQTT + TLS i HTTPS |
| 7 | Implementacja CoAP + DTLS |
| 8 | Powtórzenie eksperymentów dla CoAP + DTLS |
| 9 | Zbiorcze porównanie wyników i opracowanie wniosków |

**Zakres pierwszego prototypu:** działający generator pomiarów w Node-RED, komunikacja MQTT zabezpieczona TLS przez Mosquitto oraz komunikacja HTTPS przez REST API. Następnie implementacja mechanizmów walidacji i przeprowadzenie pierwszych eksperymentów porównawczych.