# SOC Lab

This repository stands up a small SOC simulation environment with Docker Compose. It runs a custom Splunk standalone instance, an environment controller with a live dashboard, and two reusable workstation images that the controller turns into short-lived target and actor containers.

The lab loops continuously:

1. A corporate workstation is created on the internal and external networks.
2. An actor workstation is created on the external network.
3. The actor performs either normal-user or threat-like activity against the target.
4. The target ships logs to Splunk through a Universal Forwarder and deployment apps.
5. After 180 seconds, both dynamic containers are removed and a new simulation starts.

## Components

- `splunk_server`: Custom Splunk standalone container with deployment server configuration and a `linux_logs` index.
- `environment_control`: Flask app that orchestrates dynamic target and actor containers through the host Docker socket.
- `corporate_base_image`: Ubuntu-based workstation image with SSH, iptables, `ulogd2`, and Splunk Universal Forwarder.
- `actor_base_image`: Alpine-based actor image with `nmap`, `nc`, `sshpass`, and an attack/normal-behavior script.
- `deployment-apps/`: Splunk deployment apps pushed to corporate endpoints, including log monitoring and output routing back to Splunk.

## Prerequisites

- Docker Engine installed and running
- Docker Compose v2 available as `docker compose`
- Internet access during the first build for base images and the Splunk Universal Forwarder download
- These host ports available:
  - `5000` for the environment dashboard
  - `8000` for Splunk Web
  - `8089` for Splunk management
  - `9997` for Splunk ingestion
  - `2222` for the currently active corporate target SSH port

## Quick Start

From the repository root:

```bash
docker compose up --build -d
```

That command builds the images, creates the Docker networks, starts Splunk, and launches the environment controller.

Open:

- Splunk Web: <http://localhost:8000>
- Environment dashboard: <http://localhost:5000>

Splunk login:

- Username: `admin`
- Password: `MySplunkLabServer`

## Run Commands

Build everything without starting containers:

```bash
docker compose build
```

Start the lab in the foreground:

```bash
docker compose up --build
```

Start the lab in the background:

```bash
docker compose up --build -d
```

Show running services:

```bash
docker compose ps
```

Watch the orchestrator logs:

```bash
docker compose logs -f environment_control
```

Watch Splunk container logs:

```bash
docker compose logs -f splunk_server
```

Stop the lab but keep volumes:

```bash
docker compose down
```

Stop the lab and delete Splunk data volumes:

```bash
docker compose down -v
```

Rebuild from scratch after changing images or deployment config:

```bash
docker compose down -v
docker compose up --build -d
```

## What To Expect

- The `environment_control` service creates `corp_target_dynamic` and `actor_dynamic` containers on a loop.
- Each simulation lasts 180 seconds.
- The corporate target receives a random hostname and username, starts SSH, enables iptables NFLOG, and starts the Splunk Universal Forwarder.
- Deployment apps configure the forwarder to monitor authentication and NFLOG-related logs and send them to Splunk on `192.168.10.10:9997`.
- The actor either performs a normal SSH login flow or executes scans and repeated failed logins.

## Useful Access Details

- Current target SSH endpoint: `localhost:2222`
- Current target user password: `password123`
- Splunk forwarder admin seed password inside target images: `MySplunkForwarderPass123!`

The current target username and hostname are randomized by the controller and visible in the dashboard and controller logs.

## Repository Layout

- `docker-compose.yml`: Main stack definition and Docker networks
- `env_control/`: Flask dashboard and orchestration logic
- `corp_workstation/`: Corporate workstation image and bootstrapping logic
- `actor_workstation/`: Actor image and simulation script
- `splunk_custom/`: Custom Splunk image configuration
- `deployment-apps/`: Splunk deployment server content pushed to endpoints

## Notes

- The environment controller requires access to `/var/run/docker.sock` and will create and remove Docker containers directly on the host.
- `corporate_base_image` and `actor_base_image` are template services. They are built by Compose so the controller can later run `soc_workstation_image` and `soc_actor_image` dynamically.
- On first startup, Splunk can take a little while to become available on port `8000`.
