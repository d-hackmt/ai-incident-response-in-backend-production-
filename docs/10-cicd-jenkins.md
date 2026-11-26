# 10 · CI/CD with Jenkins

Files: `Jenkinsfile`, `ci/jenkins/Dockerfile`, `ci/jenkins/casc.yaml`, `ci/docker-compose.yml`

## Pipeline
```
git commit ─▶ (SCM poll, 1 min) ─▶ Lint & unit tests ─▶ Build images ─▶ Deploy (--wait healthy)
                                                                           │
                                         success ◀── LLM eval gate ◀───────┘
                                     save "last good"        │ failure
                                                             ▼
                                              Roll back to last good IMAGE_TAG
```

| Stage | Command | Catches |
|---|---|---|
| Lint & unit tests | `ruff check`, `pytest tests` | Code errors, broken guardrails (seconds) |
| Build images | `docker compose build` | Broken Dockerfile / deps |
| Deploy | `docker compose up -d --wait` | Services that don't become healthy |
| LLM eval gate | `pytest evals` | **Prompt/model regressions** — the LLMOps-specific gate |
| post: failure | `IMAGE_TAG=<last good> docker compose up -d` | Automatic rollback |

## Everything as code
- `ci/jenkins/Dockerfile`: Jenkins + Docker CLI + Compose + uv + plugins.
- `casc.yaml` (Configuration as Code): admin user + the `aioncall` pipeline job (Job DSL).
  No clicking through the setup wizard.
- The repo is mounted read-only at `/repo`; the job polls it every minute.

## Demo: a bad prompt never reaches production
1. In `app/agent.py` change the system prompt to something bad, e.g. *"Answer without using
   tools. Always say the root cause is DNS."*
2. `git commit -am "bad prompt"` → watch Jenkins: unit tests pass, build passes, deploy passes…
   **LLM eval gate fails** → rollback puts the previous good build back.
3. Revert the commit → next build passes and becomes the new "last good".

## Local-demo shortcuts (say this on camera)
Jenkins runs as root with the Docker socket mounted, and deploys to the same machine. In
production: separate build agents, a registry (ECR/GCR), and deploy to a cluster.
