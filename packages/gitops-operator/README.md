# gitops-operator

[![Workspace checks](https://img.shields.io/github/actions/workflow/status/theworker02/chimera/ci.yml?branch=main&style=flat-square&label=workspace%20CI)](https://github.com/theworker02/chimera/actions/workflows/ci.yml)
[![Chimera documentation](https://img.shields.io/badge/docs-handbook-126D72?style=flat-square)](https://theworker02.github.io/chimera/book/)

Kubernetes Helm chart + Compose deployment scaffolding for Chimera.

**Status:** scaffolding (artifacts under `deploy/`). Not a production operator controller yet.

```bash
helm template chimera ./deploy/k8s
docker compose -f docker-compose.yml config
```
