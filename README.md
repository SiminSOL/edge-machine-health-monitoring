# Edge Machine Health Monitoring

A containerized Industrial IoT monitoring pipeline for collecting, processing, storing, and visualizing machine telemetry at the edge.

The project simulates an industrial pump and processes temperature, pressure, and flow measurements through MQTT, an edge gateway, configurable health rules, MongoDB, InfluxDB, and Grafana.

## Architecture

```mermaid
flowchart LR
    A[Pump Simulator] -->|MQTT Telemetry| B[Mosquitto Broker]
    B --> C[Python Edge Gateway]
    C --> D[Validation and Rule Engine]
    D --> E[MongoDB Events]
    D --> F[InfluxDB Telemetry]
    F --> G[Grafana Dashboard]
    D --> H[Alarm Manager]
```

## Main Features

- Industrial sensor simulation using Python
- MQTT-based telemetry communication
- Wildcard subscription for multiple factory devices
- Telemetry validation at the edge
- Configurable Normal, Warning, and Alarm thresholds
- Time-series storage in InfluxDB
- Event storage in MongoDB
- Grafana dashboards for temperature, pressure, and flow
- Environment-based credential management
- Docker Compose infrastructure
- Automated unit tests with mocked InfluxDB dependencies

## Technology Stack

| Layer | Technology |
|---|---|
| Device simulation | Python |
| Messaging | Eclipse Mosquitto MQTT |
| Edge processing | Python |
| Configuration | YAML |
| Event database | MongoDB 7 |
| Time-series database | InfluxDB 2.7 |
| Visualization | Grafana |
| Infrastructure | Docker Compose |
| Testing | Pytest |

## Data Flow

1. `sensors/simulator.py` simulates pump telemetry.
2. The simulator publishes messages to:

   ```text
   factory/pump_01/telemetry
   ```

3. `gateway.py` subscribes to the wildcard topic:

   ```text
   factory/+/telemetry
   ```

4. The edge gateway validates the incoming payload.
5. The Rule Engine evaluates configured thresholds.
6. Telemetry is written to InfluxDB.
7. Machine events and health states are stored in MongoDB.
8. Grafana reads the time-series data from InfluxDB.

## Telemetry Model

Each MQTT message contains:

```json
{
  "device_id": "pump_01",
  "temperature": 42.5,
  "pressure": 5.8,
  "flow": 31.2,
  "timestamp": "2026-07-27T12:00:00+00:00"
}
```

The current health evaluation supports:

- `normal`
- `warning`
- `alarm`

Thresholds are defined in `config/rules.yaml`.

## Project Structure

```text
edge-machine-health-monitoring/
├── config/
│   ├── devices.yaml
│   ├── mosquitto.conf
│   └── rules.yaml
├── edge/
│   ├── alarm_manager.py
│   ├── database_manager.py
│   ├── event_manager.py
│   ├── influx_manager.py
│   ├── rule_engine.py
│   └── validator.py
├── sensors/
│   └── simulator.py
├── tests/
│   ├── test_influx.py
│   └── test_rule_engine.py
├── .env.example
├── .gitignore
├── docker-compose.yml
├── gateway.py
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.12 or later
- Docker
- Docker Compose
- Git

## Installation

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the local environment file:

```bash
cp .env.example .env
```

Open `.env` and replace all placeholder credentials:

```bash
nano .env
```

Example configuration:

```dotenv
INFLUXDB_URL=http://localhost:8086
INFLUXDB_USERNAME=admin
INFLUXDB_PASSWORD=replace-with-a-strong-password
INFLUXDB_ORG=edge-monitoring
INFLUXDB_BUCKET=telemetry
INFLUXDB_TOKEN=replace-with-a-secure-token

GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=replace-with-a-strong-password
```

Never commit the real `.env` file.

## Start the Infrastructure

Start Mosquitto, MongoDB, InfluxDB, and Grafana:

```bash
docker compose up -d
```

Verify the containers:

```bash
docker compose ps
```

The following services are exposed locally:

| Service | Address |
|---|---|
| MQTT | `localhost:1883` |
| MQTT WebSocket | `localhost:9001` |
| MongoDB | `localhost:27017` |
| InfluxDB | `http://localhost:8086` |
| Grafana | `http://localhost:3000` |

InfluxDB initialization variables are applied when its Docker volume is created for the first time.

## Run the Pipeline

Open one terminal, activate the virtual environment, and start the edge gateway:

```bash
source .venv/bin/activate
python gateway.py
```

Open a second terminal and start the sensor simulator:

```bash
source .venv/bin/activate
python sensors/simulator.py
```

The simulator continuously publishes pump measurements. The gateway receives, validates, evaluates, and stores the telemetry.

## Grafana Configuration

Open:

```text
http://localhost:3000
```

Sign in using the Grafana credentials from `.env`.

Add InfluxDB as a Grafana data source with these settings:

| Setting | Value |
|---|---|
| Query language | Flux |
| URL | `http://influxdb:8086` |
| Organization | Value of `INFLUXDB_ORG` |
| Token | Value of `INFLUXDB_TOKEN` |
| Default bucket | Value of `INFLUXDB_BUCKET` |

The dashboard can then visualize:

- Temperature
- Pressure
- Flow

## Run the Tests

Execute the complete test suite:

```bash
python -m pytest -v
```

Current test coverage includes:

- Normal operating values
- Warning conditions
- Alarm thresholds
- Unknown device handling
- InfluxDB telemetry writes
- Missing InfluxDB token handling

The InfluxDB unit tests use mocks and do not write data to the real database.

Expected result:

```text
6 passed
```

## Useful Docker Commands

View container status:

```bash
docker compose ps
```

View service logs:

```bash
docker compose logs -f
```

Stop the infrastructure:

```bash
docker compose down
```

Stop the infrastructure and permanently remove its stored volumes:

```bash
docker compose down -v
```

Warning: the final command deletes the MongoDB, InfluxDB, Mosquitto, and Grafana data stored in Docker volumes.

## Security Notes

The included Mosquitto configuration permits anonymous access for local development.

For a production deployment:

- Disable anonymous MQTT access.
- Configure MQTT usernames and passwords.
- Enable TLS encryption.
- Protect MongoDB and InfluxDB from public network access.
- Store credentials in a secure secret-management system.
- Use pinned container image versions.
- Rotate any credential that has previously been exposed.

## Future Improvements

- Provision the Grafana data source and dashboard automatically
- Add authenticated MQTT communication
- Add TLS certificates
- Add notification integrations
- Add integration and end-to-end tests
- Add CI/CD validation with GitHub Actions
- Support additional industrial machines and sensor types

## Purpose

This project demonstrates an end-to-end Industrial IoT and edge-monitoring workflow:

```text
Sensor → MQTT → Edge Processing → Databases → Visualization → Alarm
```

It is designed as a practical portfolio project for Industrial IoT, Industry 4.0, SCADA, edge computing, and condition-monitoring applications.
