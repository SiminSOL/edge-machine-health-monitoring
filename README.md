# Edge Machine Health Monitoring

[![Python CI](https://github.com/SiminSOL/edge-machine-health-monitoring/actions/workflows/ci.yml/badge.svg)](https://github.com/SiminSOL/edge-machine-health-monitoring/actions/workflows/ci.yml)

A containerized Industrial IoT monitoring pipeline for authenticated telemetry collection, edge processing, alarm detection, time-series storage, event storage, and visualization.

The project simulates an industrial pump and processes temperature, pressure, and flow measurements through MQTT, a Python edge gateway, configurable rules, MongoDB, InfluxDB, and Grafana.

## Demo

![Grafana dashboard showing pump temperature, pressure, and flow telemetry](docs/images/grafana-dashboard.png)

*Automatically provisioned Grafana dashboard visualizing telemetry from the simulated industrial pump.*
## Architecture

```mermaid
flowchart TD
    A["Pump Simulator"] -->|"Authenticated MQTT / QoS 1"| B["Mosquitto Broker"]
    B --> C["Python Edge Gateway"]
    C --> D["Validation, Rules, and Alarm State"]
    D --> E["InfluxDB Telemetry"]
    D --> F["MongoDB Events"]
    E --> G["Grafana Dashboard"]
    F --> H["Optional HTTP Webhook Notification"]
```

## Implemented Features

- Deterministic industrial pump simulation in Python
- Authenticated MQTT communication
- Anonymous MQTT connections disabled
- QoS 1 telemetry publishing
- Device and topic configuration through YAML
- Subscription only to registered device topics
- Edge-side payload and topic validation
- Configurable `normal`, `warning`, and `alarm` states
- Consecutive-sample alarm activation
- Alarm clearing with hysteresis
- `ALARM_RAISED` and `ALARM_CLEARED` event handling
- Optional HTTP webhook notifications for alarm state transitions
- Time-series telemetry storage in InfluxDB
- Event storage in MongoDB
- Automatically provisioned Grafana data source and dashboard
- Docker Compose infrastructure and service healthchecks
- Environment-based credential management
- Automated Pytest validation through GitHub Actions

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
| Notifications | Optional HTTP webhook |
| Infrastructure | Docker Compose |
| Testing and CI | Pytest and GitHub Actions |

## Data Flow

1. `sensors/simulator.py` loads the configured device.
2. The simulator publishes authenticated MQTT telemetry using QoS 1.
3. `gateway.py` subscribes only to topics registered in `config/devices.yaml`.
4. The gateway validates the MQTT topic and JSON payload.
5. The Rule Engine evaluates the configured thresholds.
6. The Alarm Manager tracks consecutive alarm samples and state transitions.
7. Telemetry is written to InfluxDB.
8. Health and alarm events are stored in MongoDB.
9. After successful event storage, alarm transitions can be sent to an optional HTTP webhook.
10. Grafana reads the time-series data from InfluxDB.

## Telemetry Model

Example MQTT payload:

```json
{
  "device_id": "Pump_01",
  "temperature": 42.5,
  "pressure": 5.8,
  "flow": 31.2,
  "timestamp": "2026-07-27T12:00:00+00:00"
}
```

### MongoDB Alarm Event

Alarm state transitions are stored in the `edge_monitoring.alarm_events` collection. Example `ALARM_RAISED` document:

```json
{
  "event_type": "ALARM_RAISED",
  "device_id": "Pump_01",
  "parameter": "flow",
  "value": 15,
  "severity": "ALARM",
  "alarm_active": true,
  "timestamp": "2026-07-27T19:03:54.295046+00:00"
}
```

Device identities and MQTT topics are defined in:

```text
config/devices.yaml
```

Health thresholds and alarm-clear thresholds are defined in:

```text
config/rules.yaml
```

## Alarm Behavior

The Rule Engine evaluates each measurement as:

- `normal`
- `warning`
- `alarm`

An alarm becomes active only after three consecutive alarm evaluations. Separate clearing thresholds provide hysteresis and prevent rapid alarm-state oscillation.

The alarm logic is intended for condition monitoring and demonstration. It is not a safety-certified shutdown or emergency-stop system.

## Project Structure

```text
edge-machine-health-monitoring/
├── .github/
│   └── workflows/
│       └── ci.yml
├── config/
│   ├── devices.yaml
│   ├── mosquitto.conf
│   └── rules.yaml
├── docs/
│   └── images/
│       └── grafana-dashboard.png
├── edge/
│   ├── alarm_manager.py
│   ├── database_manager.py
│   ├── device_config.py
│   ├── event_manager.py
│   ├── influx_manager.py
│   ├── rule_engine.py
│   └── validator.py
├── grafana/
│   ├── dashboards/
│   └── provisioning/
├── sensors/
│   └── simulator.py
├── tests/
│   ├── test_alarm_manager.py
│   ├── test_database_manager.py
│   ├── test_gateway.py
│   ├── test_influx.py
│   └── test_rule_engine.py
├── .env.example
├── .gitignore
├── docker-compose.yml
├── gateway.py
├── requirements.txt
└── README.md
```

`config/mosquitto.passwd` is generated locally and intentionally excluded from Git.

## Prerequisites

- Python 3.12 or later
- Docker
- Docker Compose
- Git

## Installation

Clone the repository:

```bash
git clone https://github.com/SiminSOL/edge-machine-health-monitoring.git
cd edge-machine-health-monitoring
```

Create and activate a virtual environment:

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
nano .env
```

Replace every placeholder password and token in `.env`.

### Optional Webhook Notifications

To enable notifications, configure the following variables in `.env`:

```dotenv
NOTIFICATION_WEBHOOK_URL=https://example.com/alarm-webhook
NOTIFICATION_TIMEOUT_SECONDS=5
```

If `NOTIFICATION_WEBHOOK_URL` is empty, notifications remain disabled. Notifications are sent only after the corresponding event is successfully stored in MongoDB. Webhook failures are logged without stopping the edge gateway.

## Create the MQTT Password File

Generate the local Mosquitto password file:

```bash
docker run --rm -it \
  -v "$PWD/config:/mosquitto/config" \
  eclipse-mosquitto:2 \
  mosquitto_passwd -c /mosquitto/config/mosquitto.passwd edge-client
```

Enter the same password configured as `MQTT_PASSWORD` in `.env`.

Never commit `.env` or `config/mosquitto.passwd`.

## Start the Infrastructure

Start Mosquitto, MongoDB, InfluxDB, and Grafana:

```bash
docker compose up -d
```

Check service status:

```bash
docker compose ps
```

| Service | Address |
|---|---|
| MQTT | `localhost:1883` |
| MQTT WebSocket | `localhost:9001` |
| MongoDB | `localhost:27017` |
| InfluxDB | `http://localhost:8086` |
| Grafana | `http://localhost:3000` |

## Run the Pipeline

In the first terminal:

```bash
source .venv/bin/activate
python gateway.py
```

In a second terminal:

```bash
source .venv/bin/activate
python -m sensors.simulator
```

The simulator publishes a deterministic 12-sample scenario and then exits. The sequence demonstrates normal, warning, alarm activation, and alarm clearing behavior.

## Grafana Dashboard
    F --> H["Optional HTTP Webhook Notification"]

Open:

```text
http://localhost:3000
```

Sign in with the Grafana credentials from `.env`.

The InfluxDB data source and dashboard are provisioned automatically. The dashboard visualizes:

- Temperature
- Pressure
- Flow

## Run the Tests

Execute the complete test suite:

```bash
python -m pytest -q
```

The automated tests cover:

- Normal, warning, and alarm rule evaluation
- Unknown-device handling
- Payload and gateway behavior
- Consecutive-sample alarm activation
- Alarm clearing
- MongoDB operations
- InfluxDB telemetry writes
- Missing InfluxDB token handling

Current expected result:

```text
17 passed
```

GitHub Actions also runs the test suite for pushes and pull requests targeting `main`.

## Useful Docker Commands

View service logs:

```bash
docker compose logs -f
```

Stop the infrastructure:

```bash
docker compose down
```

Stop the infrastructure and delete its persistent volumes:

```bash
docker compose down -v
```

Warning: `docker compose down -v` permanently deletes locally stored MongoDB, InfluxDB, Mosquitto, and Grafana data.

## Security Status

Currently implemented:

- Anonymous MQTT access is disabled.
- MQTT clients use username and password authentication.
- The Mosquitto healthcheck is authenticated.
- Application credentials are loaded from `.env`.
- Local secret files are excluded from Git.

Additional production hardening would require:

- MQTT TLS and certificate management
- MongoDB authentication and network isolation
- A managed secret-storage solution
- Immutable container image versions
- Firewall and host-level access restrictions
- Credential rotation procedures

## Out of Scope

This portfolio implementation does not claim to provide:

- A physical PLC or industrial fieldbus connection
- OpenPLC, Siemens PLC, or SCADA integration
- Safety PLC, emergency-stop, or certified shutdown logic
- Closed-loop machine control
- High-availability broker or database clustering
- Production cloud deployment
- A fully automated container-level end-to-end test suite

These items can be added in future versions without changing the core edge-processing architecture.

## Purpose

This project demonstrates a practical Industrial IoT workflow:

```text
Device → Authenticated MQTT → Edge Processing → Databases → Visualization → Alarm
```

It is designed as a portfolio project for Industrial IoT, Industry 4.0, SCADA, edge computing, and condition-monitoring roles.

## License

This project is licensed under the [MIT License](LICENSE).
