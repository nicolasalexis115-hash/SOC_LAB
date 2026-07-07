import subprocess
import time
import random
import threading
import signal
import sys
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

SIMULATION_DURATION_SECONDS = 180
MAX_SIMULATION_HISTORY = 12

simulations = []
simulation_counter = 0
state_lock = threading.Lock()

def run_command(cmd):
    """Executes a bash command. If it fails, prints the exact error to the docker logs."""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"\n[ERROR] Command failed: {cmd}\n[REASON] {result.stderr}\n", flush=True)

def graceful_shutdown(signum, frame):
    print("\n[*] Compose is shutting us down. Cleaning up...", flush=True)
    run_command("docker rm -f corp_target_dynamic actor_dynamic")
    sys.exit(0)

signal.signal(signal.SIGTERM, graceful_shutdown)
signal.signal(signal.SIGINT, graceful_shutdown)

def create_simulation(target_corp_ip, target_ext_ip, user, hostname, actor_ip, actor_mode):
    global simulation_counter
    now = time.time()

    with state_lock:
        simulation_counter += 1
        simulation = {
            "id": simulation_counter,
            "created_at": now,
            "expires_at": now + SIMULATION_DURATION_SECONDS,
            "status": "Running",
            "target": {
                "ip_corp": target_corp_ip,
                "ip_ext": target_ext_ip,
                "hostname": hostname,
                "username": user,
                "status": "Running",
            },
            "actor": {
                "ip": actor_ip,
                "mode": actor_mode,
                "target_hit": target_ext_ip,
                "status": "Attacking / Simulating",
            },
        }
        simulations.insert(0, simulation)
        del simulations[MAX_SIMULATION_HISTORY:]
        return simulation

def update_simulation_status(simulation_id, simulation_status, target_status, actor_status):
    with state_lock:
        for simulation in simulations:
            if simulation["id"] == simulation_id:
                simulation["status"] = simulation_status
                simulation["target"]["status"] = target_status
                simulation["actor"]["status"] = actor_status
                break

def get_simulation_snapshot():
    now = time.time()

    with state_lock:
        snapshot = []
        for simulation in simulations:
            remaining_seconds = max(0, int(simulation["expires_at"] - now))
            snapshot.append(
                {
                    "id": simulation["id"],
                    "label": f"Simulation {simulation['id']}",
                    "created_at": int(simulation["created_at"]),
                    "expires_at": int(simulation["expires_at"]),
                    "remaining_seconds": remaining_seconds,
                    "status": simulation["status"],
                    "target": dict(simulation["target"]),
                    "actor": dict(simulation["actor"]),
                }
            )

    return snapshot

def target_lifecycle_loop():
    while True:
        # --- 1. GENERATE IDENTITIES ---
        ip_end = random.randint(20, 90)
        target_corp_ip = f"192.168.10.{ip_end}"
        target_ext_ip = f"192.168.100.{ip_end}" # Target's "Public" facing IP
        user = random.choice(["alice.smith", "bob.jones", "charlie.davis", "eve.hacker"])
        hostname = f"DESKTOP-{random.choice(['HR', 'FINANCE', 'SALES', 'IT'])}-{ip_end}"
        
        actor_ip = f"192.168.100.{random.randint(150, 250)}"
        actor_mode = random.choice(["NORMAL", "THREAT"])

        simulation = create_simulation(target_corp_ip, target_ext_ip, user, hostname, actor_ip, actor_mode)

        print(f"[*] Spawning Target -> Corp IP: {target_corp_ip} | Ext IP: {target_ext_ip}")
        run_command("docker rm -f corp_target_dynamic actor_dynamic")

        # --- 2. SPAWN TARGET (Flattened to avoid bash syntax errors) ---
        spawn_target = f"docker run -d --rm --name corp_target_dynamic --net soc_corp_net --ip {target_corp_ip} -p 2222:22 -p 6334:6334 --cap-add NET_ADMIN --cap-add SYS_ADMIN -e TARGET_USER={user} -e TARGET_HOSTNAME={hostname} soc_workstation_image"
        run_command(spawn_target)

        # Attach the target to the external network so the actor can hit it!
        run_command(f"docker network connect --ip {target_ext_ip} soc_ext_net corp_target_dynamic")
        
        time.sleep(5) # Let target boot

        # --- 3. SPAWN ACTOR (Flattened to avoid bash syntax errors) ---
        print(f"[*] Spawning Actor -> Mode: {actor_mode} | IP: {actor_ip}")
        spawn_actor = f"docker run -d --name actor_dynamic --net soc_ext_net --ip {actor_ip} -e TARGET_IP={target_ext_ip} -e TARGET_USER={user} -e TARGET_PASS=password123 -e ACTOR_MODE={actor_mode} soc_actor_image"
        run_command(spawn_actor)

        # --- 4. WAIT & DESTROY ---
        time.sleep(SIMULATION_DURATION_SECONDS)

        update_simulation_status(simulation["id"], "Destroying...", "Destroying...", "Destroying...")
        run_command("docker stop corp_target_dynamic actor_dynamic")

        update_simulation_status(simulation["id"], "Completed", "Stopped", "Stopped")

@app.route('/api/simulations')
def simulation_feed():
    return jsonify(get_simulation_snapshot())

@app.route('/')
def dashboard():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>SOC Lab Dashboard</title>
        <style>
            :root {
                --bg: #09111f;
                --bg-accent: #132238;
                --panel: rgba(9, 17, 31, 0.88);
                --panel-border: rgba(140, 170, 207, 0.18);
                --text: #edf4ff;
                --muted: #93a6c2;
                --green: #65d49b;
                --red: #ff7878;
                --amber: #ffd280;
                --cyan: #73d9ff;
            }

            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                min-height: 100vh;
                font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
                color: var(--text);
                background:
                    radial-gradient(circle at top, rgba(115, 217, 255, 0.16), transparent 35%),
                    linear-gradient(180deg, #0b1526 0%, var(--bg) 55%, #050b14 100%);
                padding: 32px 18px 60px;
            }

            .page {
                max-width: 1260px;
                margin: 0 auto;
            }

            .title {
                text-align: center;
                margin: 0 0 10px;
                font-size: clamp(2rem, 3vw, 3.25rem);
                letter-spacing: 0.08em;
                text-transform: uppercase;
            }

            .subtitle {
                text-align: center;
                color: var(--muted);
                margin: 0 0 34px;
            }

            .timeline {
                display: grid;
                gap: 20px;
                justify-items: center;
            }

            .simulation-shell {
                width: min(1120px, 100%);
                background: linear-gradient(180deg, rgba(19, 34, 56, 0.95), rgba(7, 14, 25, 0.95));
                border: 1px solid var(--panel-border);
                border-radius: 24px;
                padding: 22px;
                box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
            }

            .simulation-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 16px;
                margin-bottom: 18px;
                flex-wrap: wrap;
            }

            .simulation-title {
                margin: 0;
                font-size: 1.25rem;
                letter-spacing: 0.04em;
            }

            .simulation-badges {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }

            .badge {
                border-radius: 999px;
                padding: 8px 14px;
                font-size: 0.9rem;
                background: rgba(115, 217, 255, 0.1);
                border: 1px solid rgba(115, 217, 255, 0.18);
                color: var(--cyan);
            }

            .simulation-board {
                display: grid;
                grid-template-columns: minmax(280px, 1fr) 120px minmax(280px, 1fr);
                align-items: stretch;
                gap: 18px;
            }

            .node {
                background: var(--panel);
                border: 1px solid var(--panel-border);
                border-radius: 20px;
                padding: 22px;
                backdrop-filter: blur(10px);
            }

            .node.target {
                box-shadow: inset 0 0 0 1px rgba(101, 212, 155, 0.12);
            }

            .node.actor {
                box-shadow: inset 0 0 0 1px rgba(255, 120, 120, 0.12);
            }

            .node h3 {
                margin: 0 0 16px;
                font-size: 1.15rem;
            }

            .node p {
                margin: 10px 0;
                color: var(--muted);
            }

            .node strong {
                color: var(--text);
            }

            .link-zone {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                gap: 12px;
                text-align: center;
            }

            .link-pill {
                width: 100%;
                padding: 12px 10px;
                border-radius: 999px;
                background: rgba(115, 217, 255, 0.08);
                border: 1px solid rgba(115, 217, 255, 0.16);
                color: var(--cyan);
            }

            .link-arrow {
                font-size: 2rem;
                color: var(--amber);
                line-height: 1;
            }

            .threat {
                color: var(--red);
                font-weight: 700;
            }

            .normal {
                color: var(--green);
                font-weight: 700;
            }

            .empty-state {
                width: min(1120px, 100%);
                text-align: center;
                color: var(--muted);
                padding: 26px;
                border: 1px dashed rgba(147, 166, 194, 0.24);
                border-radius: 20px;
                background: rgba(9, 17, 31, 0.55);
            }

            @media (max-width: 900px) {
                .simulation-board {
                    grid-template-columns: 1fr;
                }

                .link-zone {
                    order: 2;
                    padding: 6px 0;
                }

                .link-arrow {
                    transform: rotate(90deg);
                }
            }
        </style>
    </head>
    <body>
        <div class="page">
            <h1 class="title">SOC Lab - Active Simulation Engine</h1>
            <p class="subtitle">Live target and actor history. Newest simulations appear first and update automatically.</p>
            <div id="timeline" class="timeline"></div>
        </div>

        <script>
            function formatCountdown(totalSeconds) {
                const safeSeconds = Math.max(0, totalSeconds);
                const minutes = String(Math.floor(safeSeconds / 60)).padStart(2, '0');
                const seconds = String(safeSeconds % 60).padStart(2, '0');
                return `${minutes}:${seconds}`;
            }

            function renderSimulation(simulation) {
                const modeClass = simulation.actor.mode === 'THREAT' ? 'threat' : 'normal';

                return `
                    <section class="simulation-shell">
                        <div class="simulation-header">
                            <h2 class="simulation-title">${simulation.label}</h2>
                            <div class="simulation-badges">
                                <span class="badge">Status: ${simulation.status}</span>
                                <span class="badge">Timeout: ${formatCountdown(simulation.remaining_seconds)}</span>
                            </div>
                        </div>
                        <div class="simulation-board">
                            <article class="node target">
                                <h3>Target Workstation</h3>
                                <p><strong>Status:</strong> ${simulation.target.status}</p>
                                <p><strong>Corp IP:</strong> ${simulation.target.ip_corp}</p>
                                <p><strong>Ext IP:</strong> ${simulation.target.ip_ext}</p>
                                <p><strong>Hostname:</strong> ${simulation.target.hostname}</p>
                                <p><strong>Active User:</strong> ${simulation.target.username}</p>
                            </article>
                            <div class="link-zone">
                                <div class="link-pill">Target Workstation</div>
                                <div class="link-arrow">⇄</div>
                                <div class="link-pill">Actor Workstation</div>
                            </div>
                            <article class="node actor">
                                <h3>Actor Workstation</h3>
                                <p><strong>Status:</strong> ${simulation.actor.status}</p>
                                <p><strong>Actor IP:</strong> ${simulation.actor.ip}</p>
                                <p><strong>Behavior Mode:</strong> <span class="${modeClass}">${simulation.actor.mode}</span></p>
                                <p><strong>Targeting IP:</strong> ${simulation.actor.target_hit}</p>
                            </article>
                        </div>
                    </section>
                `;
            }

            async function refreshSimulations() {
                const response = await fetch('/api/simulations', { cache: 'no-store' });
                const simulations = await response.json();
                const timeline = document.getElementById('timeline');

                if (!simulations.length) {
                    timeline.innerHTML = '<div class="empty-state">Waiting for the first simulation cycle to start.</div>';
                    return;
                }

                timeline.innerHTML = simulations.map(renderSimulation).join('');
            }

            refreshSimulations();
            setInterval(refreshSimulations, 1000);
        </script>
    </body>
    </html>
    """
    return render_template_string(html)

if __name__ == '__main__':
    threading.Thread(target=target_lifecycle_loop, daemon=True).start()
    app.run(host='0.0.0.0', port=5000)