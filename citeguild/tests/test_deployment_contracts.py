from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
REQUIRED_SERVICES = {"db", "redis", "qdrant", "backend", "workers"}
PRIVATE_SERVICES = {"db", "redis", "qdrant", "workers"}


def _yaml(path: str):
    return yaml.safe_load((ROOT / path).read_text())


def test_production_compose_has_private_persistent_healthy_dependencies():
    compose = _yaml("docker-compose-prod.yml")
    services = compose["services"]

    assert REQUIRED_SERVICES <= services.keys()
    assert all("ports" not in services[name] for name in PRIVATE_SERVICES)
    assert services["db"]["volumes"] == ["postgres_data:/var/lib/postgresql/data"]
    assert services["redis"]["volumes"] == ["redis_data:/data"]
    assert services["qdrant"]["volumes"] == ["qdrant_data:/qdrant/storage"]
    assert all("healthcheck" in services[name] for name in ("db", "redis", "qdrant"))
    qdrant_health = services["qdrant"]["healthcheck"]["test"][-1]
    assert "/proc/net/tcp" in qdrant_health
    assert "/dev/tcp" not in qdrant_health
    backend_health = services["backend"]["healthcheck"]["test"][-1]
    assert "/api/healthcheck" in backend_health
    assert "response.status == 200" in backend_health


def test_production_roles_share_one_required_immutable_image():
    services = _yaml("docker-compose-prod.yml")["services"]
    server_image = services["backend"]["image"]

    assert services["workers"]["image"] == server_image
    assert "APP_IMAGE:?" in server_image
    assert "latest" not in server_image
    assert services["backend"]["environment"]["APP_PROCESS_TYPE"] == "server"
    assert services["workers"]["environment"]["APP_PROCESS_TYPE"] == "worker"
    for role in ("backend", "workers"):
        assert services[role]["depends_on"] == {
            dependency: {"condition": "service_healthy"} for dependency in ("db", "redis", "qdrant")
        }


def test_deploy_uses_one_attempt_specific_image_after_ci():
    ci = _yaml(".github/workflows/ci.yml")["jobs"]["deploy"]
    assert set(ci["needs"]) == {"quality", "frontend", "cli", "security", "tests", "acceptance"}
    assert "refs/heads/main" in ci["if"]
    workflow = _yaml(".github/workflows/deploy.yml")
    job = workflow["jobs"]["deploy"]
    assert workflow["concurrency"] == {"group": "citeguild-production", "cancel-in-progress": False}
    assert (
        job["env"]["VERSION"] == "${{ github.sha }}-${{ github.run_id }}-${{ github.run_attempt }}"
    )
    build = next(s for s in job["steps"] if "docker/build-push-action" in s.get("uses", ""))
    assert build["with"]["tags"] == "ghcr.io/lvtd-llc/citeguild:${{ env.VERSION }}"
    assert build["with"]["build-args"].splitlines() == [
        "CITEGUILD_RELEASE=${{ github.sha }}",
        "CITEGUILD_DEPLOYMENT_ID=${{ env.EXPECTED_DEPLOYMENT }}",
    ]


def test_kamal_roles_and_readiness_gates():
    config = _yaml("config/deploy.yml")
    assert config["proxy"]["healthcheck"]["path"] == "/_kamal/health"
    for role, process in (("web", "server"), ("worker", "worker")):
        spec = config["servers"][role]
        assert spec["hosts"] == ["prod-1"]
        assert spec["options"]["network"] == "citeguild-private"
        assert spec["env"]["clear"]["APP_PROCESS_TYPE"] == process
    assert config["servers"]["worker"]["proxy"] is False
    job = _yaml(".github/workflows/deploy.yml")["jobs"]["deploy"]
    steps = job["steps"][-1]["run"].splitlines()
    web = steps.index('kamal deploy --skip-push --version "$VERSION" --roles web')
    worker = steps.index('kamal app boot --version "$VERSION" --roles worker')
    assert web < steps.index("python3 deployment/wait_ready.py") < worker
    assert worker < steps.index("python3 deployment/wait_ready.py --worker")
