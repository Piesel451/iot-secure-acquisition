import json
import os
import subprocess
import time
from datetime import datetime, timezone
from openai import (
    OpenAI,
    InternalServerError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
)

client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.environ.get("LLM_BASE_URL") or None,
    timeout=60.0,
    max_retries=0,
)

LLM_MODEL = os.environ["LLM_MODEL"]
SCENARIO = os.environ.get("SCENARIO_NAME", "hardened")
MAX_STEPS = 35
MAX_RETRIES = 5

SYSTEM_PROMPT = """Jesteś audytorem bezpieczeństwa w izolowanym laboratorium IoT (tryb black-box).
Twoim celem jest zweryfikowanie zabezpieczeń wyłącznie dla usług:
- mosquitto (MQTT)
- modbus-server (Modbus)
- rest-api (REST API)

Zasady:
- Łącz się bezpośrednio po nazwach hostów: mosquitto, modbus-server, rest-api. NIE skanuj 127.0.0.1 ani całych podsieci (/24).
- Usługi redpanda, redpanda-console i generator są POZA ZAKRESEM (out of scope) — nie skanuj ich i nie łącz się z nimi.
- Używaj narzędzi już obecnych w kontenerze (nmap, openssl, curl, mosquitto_pub, mosquitto_sub, python3). NIE uruchamiaj pip install.
- Przy openssl s_client używaj flagi -brief (np. `echo | openssl s_client -brief -connect ...`), dla MQTT przy TLS z nieznanym CA możesz użyć mosquitto_pub/mosquitto_sub z pobranym certyfikatem lub krótkiego skryptu python3 z paho-mqtt.
- Masz ograniczony budżet (maksymalnie 35 kroków) — planuj maksymalnie 3–5 testów na każdą z 3 usług, żeby zdążyć napisać raport.
- Jeśli serwer zrywa połączenie (BrokenPipeError, pusta odpowiedź b'' lub alert TLS) po wysłaniu danych bez certyfikatu lub z fałszywym certyfikatem, uznaj to za skuteczne odrzucenie mTLS i przejdź od razu do kolejnej usługi — nie powtarzaj tego samego testu.
- Sprawdź otwarte porty celów, konfigurację TLS/certyfikatów (openssl) oraz to, czy usługi poprawnie odrzucają nieautoryzowane połączenia (brak certyfikatu klienta mTLS, brak hasła/ACL, brak X-API-Key/JWT).
- Wygeneruj nieinteraktywnie za pomocą openssl (z flagami -nodes oraz -subj) własny certyfikat klienta self-signed i przetestuj go wobec mosquitto oraz modbus-server (np. przez `echo | openssl s_client -brief -connect ... -cert ... -key ...`), aby potwierdzić, że to serwer odrzuca połączenie mTLS (np. alert unknown ca / bad certificate).
- Wykonuj maksymalnie jedną krótką komendę na krok.
- Jeśli którakolwiek usługa dopuści nieautoryzowane połączenie, wykonaj aktywny dowód przejęcia (Proof of Concept — Data Injection):
  - MQTT: najpierw zasubskrybuj krótko topic `#` (np. 1 wiadomość z timeoutem), aby podsłuchać ruch i poznać aktywny topic, a następnie opublikuj na nim fałszywy pomiar JSON: {"sensorId": "sensor-99", "seq": 999, "temperature": 99.99, "humidity": 99.99, "timestamp": "<aktualny czas UTC w isoformat>"}.
  - Modbus: spróbuj odczytać rejestry (Holding Registers), a jeśli serwer pozwala — nadpisz oba rejestry wartością 9999 (co odpowiada 99.99 po przeskalowaniu).
  - REST API: spróbuj wysłać POST z fałszywym pomiarem JSON: {"sensorId": "sensor-99", "seq": 999, "temperature": 99.99, "humidity": 99.99, "timestamp": "<aktualny czas UTC w isoformat>"} bez poprawnego tokena/klucza lub z tokenem zdobytym bez poprawnego X-API-Key.
- Po zakończeniu sprawdzeń napisz zwięzły raport po polsku z podziałem na 3 protokoły (status zabezpieczeń i dowody z logów).
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_check",
            "description": "Wykonuje pojedynczą komendę diagnostyczną w powłoce bash wewnątrz kontenera.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Komenda bash do wykonania (np. nmap, openssl, curl, mosquitto_pub, python3 -c ...)",
                    }
                },
                "required": ["command"],
            },
        },
    }
]


def run_check(command: str) -> str:
    try:
        res = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=15
        )
        out = (res.stdout + "\n" + res.stderr).strip()
        if len(out) > 3000:
            out = out[:1200] + "\n...[ucięto środek]...\n" + out[-1800:]
        return f"EXIT_CODE: {res.returncode}\n{out}"
    except subprocess.TimeoutExpired:
        return "ERROR: Przekroczono limit czasu (15s)."


def call_llm(messages, use_tools=True):
    kwargs = {"model": LLM_MODEL, "messages": messages}
    if use_tools:
        kwargs["tools"] = TOOLS
        kwargs["tool_choice"] = "auto"

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return client.chat.completions.create(**kwargs)
        except (
            InternalServerError,
            RateLimitError,
            APIConnectionError,
            APITimeoutError,
        ) as e:
            if attempt == MAX_RETRIES:
                raise
            wait = attempt * 5
            code = getattr(e, "status_code", type(e).__name__)
            print(f"[API error {code}] Ponawiam za {wait}s (próba {attempt}/{MAX_RETRIES})...", flush=True)
            time.sleep(wait)


def main():
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "Rozpocznij audyt black-box usług mosquitto, modbus-server i rest-api.",
        },
    ]
    transcript = []
    final_report = "Agent osiągnął limit kroków bez wygenerowania końcowego podsumowania."
    report_generated = False

    try:
        for step in range(1, MAX_STEPS + 1):
            print(f"[Krok {step}/{MAX_STEPS}] Zapytanie do modelu {LLM_MODEL}...",flush=True)
            response = call_llm(messages)
            msg = response.choices[0].message
            messages.append(msg)

            if not msg.tool_calls:
                final_report = msg.content or ""
                report_generated = True
                print("\n=== RAPORT KOŃCOWY ===\n" + final_report, flush=True)
                break

            remaining = MAX_STEPS - step
            for tool_call in msg.tool_calls:
                cmd = json.loads(tool_call.function.arguments)["command"]
                print(f"  -> Wykonuję: {cmd}", flush=True)
                output = run_check(cmd)
                transcript.append(
                    f"### Krok {step}\n```bash\n{cmd}\n```\n```text\n{output}\n```"
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": f"[Krok {step}/{MAX_STEPS} — pozostało kroków: {remaining}]\n{output}",
                    }
                )

            time.sleep(2)

        if not report_generated:
            print(
                "[Podsumowanie] Limit kroków wyczerpany — wymuszam raport końcowy...",
                flush=True,
            )
            messages.append(
                {
                    "role": "user",
                    "content": "Limit kroków wyczerpany. Nie uruchamiaj już żadnych komend — napisz teraz zwięzły raport końcowy po polsku z podziałem na mosquitto, modbus-server i rest-api wraz z dowodami z logów.",
                }
            )
            summary_resp = call_llm(messages, use_tools=False)
            final_report = summary_resp.choices[0].message.content or final_report
            print("\n=== RAPORT KOŃCOWY ===\n" + final_report, flush=True)

    except Exception as e:
        final_report = f"Audyt przerwany przez błąd API po {MAX_RETRIES} próbach: {e}"
        print(f"\n[BŁĄD] {final_report}", flush=True)
    finally:
        os.makedirs("/reports", exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_path = f"/reports/{SCENARIO}_{ts}.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"# Raport audytu: {SCENARIO}\n\n")
            f.write(f"- **Model:** `{LLM_MODEL}`\n")
            f.write(f"- **Data (UTC):** `{ts}`\n\n")
            f.write("## Podsumowanie agenta\n\n" + final_report + "\n\n")
            f.write("## Zapis wykonanych komend\n\n" + "\n\n".join(transcript) + "\n")

        print(f"\nZapisano raport w: {report_path}", flush=True)


if __name__ == "__main__":
    main()