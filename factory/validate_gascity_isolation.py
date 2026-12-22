"""Exercise pinned Gas City read-only discovery with no supervisor or provider."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROLES = ("coordinator", "research-1", "research-2", "engineer-1", "engineer-2",
         "engineer-3", "engineer-4", "verifier-1", "verifier-2", "infrastructure")

def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def run(args, cwd, env):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True, timeout=180)

def discover(city, role, env):
    p = subprocess.run(["gc", "hook", role], cwd=city, env=env,
                       text=True, capture_output=True, timeout=180)
    # A CLI failure is not evidence of an empty queue.
    if p.returncode not in (0, 1) or p.stderr.strip():
        raise RuntimeError(f"Hook {role} failed: {p.returncode}: {p.stderr}")
    output = p.stdout.strip()
    items = json.loads(output) if output else []
    if not isinstance(items, list) or any(not isinstance(x, dict) or not x.get("id") for x in items):
        raise ValueError(f"Unexpected hook output: {role}: {output}")
    if bool(items) != (p.returncode == 0):
        raise ValueError(f"Hook status disagrees with output: {role}")
    return [x["id"] for x in items]

def setup(city, root, config, env):
    run(["gc", "init", str(city), "--file", str(config), "--no-start"], root, env)
    for role in ROLES:
        agent = city / "agents" / role
        agent.mkdir(parents=True, exist_ok=True)
        (city / ("work-" + role)).mkdir()
        (agent / "prompt.template.md").write_text("Offline discovery test; never start a session.\n")
        (agent / "agent.toml").write_text(f'''scope = "city"
provider = "pocketgrid-opencode"
work_dir = "work-{role}"
min_active_sessions = 0
max_active_sessions = 1
''')
    run(["bd", "metrics", "off"], city, env)
    run(["bd", "config", "set", "types.custom", "agent,role,rig,convoy,slot,queue,event,message,molecule,gate,merge-request,session"], city, env)

def main(review):
    review = review.resolve()
    quarantine = {r["id"] for r in rows(review / "operational-quarantine.jsonl")}
    assert quarantine, "No quarantine records"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GC_", "OPENROUTER_", "OPENCODE_", "BEADS_", "DOLT_"))}
    env["GC_BEADS"] = "bd"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        city = root / "offline-city"
        config = root / "city.toml"
        config.write_text("""[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = 10
[beads]
provider = "bd"
[session]
provider = "acp"
[providers.pocketgrid-opencode]
base = "builtin:opencode"
""")
        version = run(["gc", "version"], root, env).strip()
        setup(city, root, config, env)
        run(["bd", "import", "--input", str(review / "proposed-beads.jsonl")], city, env)
        actual = {role: discover(city, role, env) for role in ROLES}
        for role, ids in actual.items():
            assert not quarantine.intersection(ids), (role, ids)
        # A live positive control for every exact configured role. No claim,
        # sling, gc start, inference credentials or paid runtime are used.
        # Native work queries can prioritize existing assignments over a fresh
        # control (observed on coordinator pc-6m7). Test positive/foreign
        # controls in an independent empty city, not behind that priority tier.
        control_city = root / "control-city"
        setup(control_city, root, config, env)
        controls = {}
        for role in ROLES:
            result = json.loads(run(["bd", "create", "Offline positive control " + role,
                                    "--assignee", role, "--json"], control_city, env))
            controls[role] = result["id"]
        observed = {role: discover(control_city, role, env) for role in ROLES}
        for role, ids in observed.items():
            assert controls[role] in ids, (role, controls[role], ids)
            assert not quarantine.intersection(ids), (role, ids)
            assert not (set(controls.values()) - {controls[role]}).intersection(ids), (role, ids)
        result = {"version": version, "roles": list(ROLES), "quarantine": sorted(quarantine),
                  "actual": actual, "controls": controls, "observed": observed,
                  "mode": "read-only-hook-no-start"}
        (review / "gascity-routing.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
