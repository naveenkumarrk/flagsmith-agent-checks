# Agent Release Checks: local foundation

Track: **Toggle Wars Track 3 — Build on Open Source Flagsmith**.

We will add a Checks tab, compare an agent's current and candidate configuration on saved tasks, and require a matching
passing result before promotion. A changed candidate, suite or repository fixture will require another run.

## Implemented now

- Self-hosted Flagsmith using the upstream Docker Compose stack.
- Local organisation `Naveen Labs`, project `Agent Release Checks`, and Development and Production environments.
- A `lead_agent_config` flag containing a JSON model/prompt configuration.
- A Python SDK script that reads the actual flag and selects its configuration.
- Repeatable bootstrap that preserves existing flags and stores credentials in ignored files with owner-only
  permissions.

The flag reader makes **no model calls**. `demo-current` is a placeholder model identifier. Evaluation results and
release enforcement are not implemented yet.

## Start the playground

Prerequisites: Git, Python 3.12+, Docker with Compose v2, and `uv` (or Python's `venv` and `pip`). Docker should have at
least 4 GB memory available. Ports 8000 and 8001 must be free. Do not stop unrelated containers to free them.

Run from the repository root:

```bash
./release-checks/compose.sh up -d
./release-checks/compose.sh ps -a
curl --fail http://localhost:8000/health/liveness/
```

Wait for `migrate-db` to exit with code 0 and the liveness endpoint to return HTTP 200. The first startup downloads
images and applies database migrations.

The wrapper supports native Docker and Docker Desktop's `docker.exe` from WSL. If Docker is not running, start Docker
Desktop first. Services bind to loopback; this is a local playground using upstream development secrets.

```bash
uv venv release-checks/.venv
uv pip install --python release-checks/.venv/bin/python -r release-checks/requirements.txt
python3 release-checks/bootstrap.py
release-checks/.venv/bin/python release-checks/read_flag.py
```

Without `uv`, create `release-checks/.venv` with `python3 -m venv`, then use that environment's `pip` to install
`release-checks/requirements.txt`.

Open <http://localhost:8000>. Local login details are in `.local/credentials.json`; do not publish this file. The
bootstrap uses `admin@example.com` and a randomly generated password. It reuses resources on subsequent runs. An
existing instance without this bootstrap's credentials is left untouched.

It also connects the two environments to the local PostgreSQL experimentation warehouse when experimentation is enabled.
An A/B experiment is not started as part of this Track 3 foundation.

## Verify your first flag

In the dashboard, open the project's Development environment and find `lead_agent_config`. Change the JSON `model` value
and run:

```bash
release-checks/.venv/bin/python release-checks/read_flag.py
```

The output should show your new model value. Disable the flag and run again: the selected model becomes
`local-fallback`. Re-enable it afterwards. Production can be checked separately:

```bash
release-checks/.venv/bin/python release-checks/read_flag.py --environment Production
```

This verifies remote configuration end to end. It does not verify agent quality.

## Flagsmith CLI

Install the current CLI using the [official instructions](https://docs.flagsmith.com/integrating-with-flagsmith/CLI).
The bootstrap creates a host-scoped organisation API key for local use.

```bash
source .local/flagsmith.env
flagsmith auth status
flagsmith project list --organisation 'Naveen Labs'
```

Do not commit `.local/`, environment keys, passwords, or CLI credentials. All local provisioning data is ignored by Git.
The upstream `flagsmith.json` belongs to Flagsmith's own development configuration; pass project/environment options
explicitly when using the CLI for this playground.

## Stop and resume

```bash
./release-checks/compose.sh down
./release-checks/compose.sh up -d
```

Database data survives in the project's Docker volume. Do not use `down -v` unless you intend to delete the local
database.

## Day 1 checklist

- [x] Choose Track 3 and the agent release-check idea.
- [x] Add a self-hosted Docker setup and local bootstrap.
- [x] Add a first flag and a Python SDK reader.
- [x] Verify a healthy running instance and both enabled/disabled flag behaviour.
- [x] Publish the public GitHub fork: <https://github.com/naveenkumarrk/flagsmith-agent-checks>.
- [x] Star `Flagsmith/flagsmith` on GitHub.
- [ ] Register every team member on the hackathon website.
- [ ] Share the idea on Discord if desired.

The Agent Skills specification is for Track 4; it is not required for this entry.

Suggested Discord introduction (not posted automatically):

> I'm building Agent Release Checks for self-hosted Flagsmith in Track 3. Developers will compare current and candidate
> model/prompt configurations on saved tasks and require a matching pass before promotion. Changing the tested
> configuration makes its result stale. I'd welcome feedback on where this would fit into your release workflow.

## References

- [Official local setup prompt](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent)
- [Experiment setup prompt](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)
- [Track details](https://www.wemakedevs.org/hackathons/flagsmith)
- [Submission rules](https://www.wemakedevs.org/hackathons/flagsmith/rules)
