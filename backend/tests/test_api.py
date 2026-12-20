import time
from fastapi.testclient import TestClient

from app.main import app
from app.topics import REGISTRY, resolve, validate_script


def test_resolver_supports_required_questions():
    assert resolve("How does the pH scale work?").id == "chemistry/ph_scale"
    assert resolve("Why do atoms form covalent bonds?").id == "chemistry/covalent_bond"
    assert resolve("What is the difference between ionic and covalent bonding?").id == "chemistry/ionic_vs_covalent"
    assert resolve("What is photosynthesis?") is None


def test_scripts_pass_quality_gate():
    for t in REGISTRY:
        assert validate_script(t.scenes) == [], t.id


def test_unsupported_topic_fails_clearly():
    with TestClient(app) as c:
        job = c.post("/api/videos", json={"query": "What is photosynthesis?"}).json()
        for _ in range(50):
            j = c.get(f"/api/videos/{job['id']}").json()
            if j["status"] in ("completed", "failed"):
                break
            time.sleep(0.1)
        assert j["status"] == "failed"
        assert j["error_code"] == "unsupported_topic"
        assert c.get(f"/api/videos/{job['id']}/video").status_code == 409
