# Secure IoT Data Acquisition

A project for simulating data acquisition from IoT devices and comparing different methods of secure data transmission.

## Getting Started

Before the first run, create a `.env` file in the root directory of the project based on the sample values in `.example.env`.

For `REST_API_KEY` and `JWT_SECRET`, generate your own secrets using `openssl` and place them in the `.env` file:

```bash
openssl rand -hex 32
openssl rand -hex 32
```

Generate the TLS certificates:

```bash
docker compose run --rm cert-generator
```

Create the MQTT user with the password defined in the `.env` file:

```bash
docker compose run --rm mqtt-init
```

Start the containers:

```bash
docker compose up -d --build
```

For subsequent runs:

```bash
docker compose up -d
```

Check status and logs:

```bash
docker compose ps
docker compose logs -f
```

The preview of topics and messages (Redpanda Console) is available at: `http://localhost:8080`

## LLM Security Tests

Before running the LLM security tests, configure the `.env` file in the root directory of the project — enter your own API key (`LLM_API_KEY`), endpoint URL (`LLM_BASE_URL`), and select a suitable model supporting tool calling (`LLM_MODEL`, e.g. `gemini-3.5-flash-lite`):

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-3.5-flash-lite
```

Then start the service containers (use the `--build` flag if they have not been built before), build the agent image, and start the audit.

For the hardened version:

```bash
docker compose up -d
docker compose -f docker-compose.yml -f docker-compose-audit.yml run --rm --build audit-agent
```

For the vulnerable version:

```bash
docker compose -f docker-compose.yml -f docker-compose-vuln.yml up -d
docker compose -f docker-compose.yml -f docker-compose-audit.yml run --rm --build -e SCENARIO_NAME=vuln audit-agent
```

## Stopping

```bash
docker compose stop    # Stop containers
docker compose start   # Resume containers
docker compose down    # Remove containers and network
```

## TLS Certificates

The project uses a shared Certificate Authority (CA) to sign certificates for individual services.
Certificates are stored in the `certs/` directory. Running the generator again overwrites the existing certificates.

## Redpanda / Kafka API

The project uses Redpanda — a lightweight broker 100% compatible with the Apache Kafka API — as a central event bus:

* `sim.sensors` — a shared stream of generated measurements from the `generator/` service (JSON: `sensorId`, `seq`, `temperature`, `humidity`, `timestamp`).
* `iot.ingested` — the target aggregation topic where measurements received from individual protocols (MQTT, Modbus, REST) are sent.


## Implemented Components

* **MQTT + mTLS + ACL** — secured communication in the Publish/Subscribe model with the Mosquitto broker.
* **Modbus + mTLS** — secured cyclic reading of data from device registers (mTLS is mandatory — Modbus has no login/password mechanism; without mTLS anyone on the network can connect to the server and read registers).
* **REST API + HTTPS + API Key / JWT** — communication in the Request/Response model (in FastAPI).
* **Data Centralization (Redpanda)** — a single shared measurement generator in Python and a central Kafka event bus (Redpanda) so that all protocols work on an identical data stream and forward results to one place. In the project, the data bus runs in development mode without authentication. Agents ignore this vulnerability during pentests.
* **Security Testing and Pentests with LLM** — comparison of security mechanisms and performance of selected protocols, and 2–3 controlled experiments in an isolated Docker network where an LLM agent audits the vulnerable and hardened versions of the environment (including weak CA / MITM, lack of mTLS and ACL, and application-layer vulnerabilities in REST).
