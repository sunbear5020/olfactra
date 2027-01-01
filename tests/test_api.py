import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["license"] == "MIT"
    assert data["molecules"] >= 40


def test_meta():
    data = client.get("/api/meta").json()
    assert data["dimensions"]["moods"]
    assert any(p["id"] == "edp" for p in data["products"])
    assert data["stats"]["molecules"]["molecules"] >= 40


def test_molecules_list_and_filter():
    everything = client.get("/api/molecules").json()
    assert len(everything) >= 40
    floral = client.get("/api/molecules", params={"family": "floral"}).json()
    assert floral and all(m["families"].get("floral", 0) >= 0.2 for m in floral)
    found = client.get("/api/molecules", params={"q": "편백"}).json()
    assert any(m["id"] == "hinokitiol" for m in found)


def test_molecule_detail_and_404():
    data = client.get("/api/molecules/limonene").json()
    assert data["formula"] == "C10H16"
    assert data["similar"]
    assert "atlas_entries" in data
    assert client.get("/api/molecules/nope").status_code == 404


def test_similar_endpoint():
    data = client.get("/api/molecules/linalool/similar", params={"top_k": 3}).json()
    assert len(data) == 3
    assert data[0]["score"] >= data[-1]["score"]


def test_atlas_endpoints():
    items = client.get("/api/atlas").json()
    assert len(items) >= 20
    assert items == sorted(items, key=lambda e: e["year"])
    forest = client.get("/api/atlas", params={"category": "forest"}).json()
    assert len(forest) == 2
    entry = client.get("/api/atlas/frankincense").json()
    assert entry["name_ko"].startswith("유향")
    assert entry["molecules_detail"]
    assert client.get("/api/atlas/nope").status_code == 404


def test_accords_endpoint():
    accords = client.get("/api/accords").json()
    assert len(accords) >= 10


def test_recommend_endpoint():
    r = client.get("/api/recommend", params={"mood": "sleep", "space": "bedroom", "style": "floral"})
    assert r.status_code == 200
    results = r.json()["results"]
    assert results
    assert results[0]["accord"]["materials_detail"]
    assert client.get("/api/recommend", params={"mood": "grumpy"}).status_code == 422


def test_recommend_one_returns_formula():
    data = client.get("/api/recommend/forest-breath", params={"volume_ml": 100}).json()
    assert data["formula"]["rows"]
    assert data["formula"]["total_mass_g"] > 0


def test_formulate_endpoint():
    payload = {
        "product_type": "edp",
        "volume_ml": 50,
        "load_pct": 20,
        "accord": {"linalool": 40, "geraniol": 30, "cedrol": 30},
    }
    data = client.post("/api/formulate", json=payload).json()
    assert data["finished_load_pct_ww"] > 0
    assert data["status"] in ("ok", "caution", "over")
    assert len(data["rows"]) == 3
    bad = client.post("/api/formulate", json={**payload, "product_type": "shampoo"})
    assert bad.status_code == 422


def test_recipe_downloads():
    payload = {"product_type": "edp", "volume_ml": 30, "load_pct": 15,
               "accord": {"linalool": 50, "vanillin": 50}}
    csv = client.post("/api/recipe", params={"fmt": "csv"}, json=payload)
    assert csv.status_code == 200
    assert "text/csv" in csv.headers["content-type"]
    assert "리날룰" in csv.text
    js = client.post("/api/recipe", params={"fmt": "json"}, json=payload)
    assert js.status_code == 200
    assert js.json()["formula"]["product_type"] == "edp"


def test_library_csv_endpoint():
    r = client.get("/api/library.csv", params={"kind": "molecules"})
    assert r.status_code == 200
    assert "smiles" in r.text


# --------------------------------------------------------------------- v0.2.0
def test_health_reports_the_schema_and_registry_size():
    data = client.get("/api/health").json()
    assert data["version"] == "0.6.0"
    assert data["schema_version"] == "0.6.0"
    assert data["indicators"] >= 12


def test_provenance_endpoint_and_filters():
    data = client.get("/api/provenance").json()
    assert data["counts"]["measured"] >= 4
    assert data["descriptors"]["count"] == 53
    only = client.get("/api/provenance", params={"kind": "heuristic"}).json()
    assert only["returned"] >= 3
    assert all(i["kind"] == "heuristic" for i in only["indicators"])
    studio_only = client.get("/api/provenance", params={"context": "STUDIO"}).json()
    assert any(i["id"] == "safety_gate" for i in studio_only["indicators"])
    assert client.get("/api/provenance", params={"kind": "guess"}).status_code == 422


def test_descriptors_endpoint():
    data = client.get("/api/descriptors").json()
    assert data["count"] == 53
    linalool = data["molecules"]["linalool"]
    assert 2.0 < linalool["logp"] < 3.2
    assert linalool["tpsa"] > 0
    assert "Crippen" in data["methods"]["logp"]


def test_recipe_markdown_download():
    body = {
        "product_type": "edp", "volume_ml": 50, "load_pct": 20,
        "accord": {"linalool": 60, "cedrol": 40},
    }
    r = client.post("/api/recipe", params={"fmt": "md"}, json=body)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/markdown")
    assert r.text.startswith("# OLFACTRA 배합 보고서")
    assert "## 7. 방법론·출처·경계" in r.text


def test_compare_endpoint_json_and_markdown():
    body = {
        "a": {"product_type": "reed_diffuser", "volume_ml": 100,
              "accord": {"alpha-pinene": 60, "cedrol": 40}, "label": "디퓨저 A"},
        "b": {"product_type": "edp", "volume_ml": 100,
              "accord": {"alpha-pinene": 60, "cedrol": 40}, "label": "EDP B"},
    }
    data = client.post("/api/compare", json=body).json()
    assert data["schema_version"] == "0.6.0"
    assert data["labels"] == {"a": "디퓨저 A", "b": "EDP B"}
    assert data["a"]["profile"]["headroom_pct"] > data["b"]["profile"]["headroom_pct"]
    assert data["summary"]

    md = client.post("/api/compare", params={"fmt": "md"}, json=body)
    assert md.status_code == 200
    assert "| 판정 |" in md.text


def test_compare_endpoint_rejects_bad_molecule():
    body = {
        "a": {"accord": {"unobtainium": 100}},
        "b": {"accord": {"linalool": 100}},
    }
    assert client.post("/api/compare", json=body).status_code == 422


# ------------------------------------------------------------------ v0.3.0 gcms
def test_gcms_endpoint_with_components():
    payload = {
        "components": [
            {"name": "Linalool", "area_pct": 40},
            {"name": "Limonene", "area_pct": 30},
            {"name": "Cedrol", "area_pct": 30},
            {"name": "Elemol", "area_pct": 5},
        ],
        "product_type": "reed_diffuser",
        "volume_ml": 100,
        "load_pct": 20,
    }
    r = client.post("/api/gcms", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["schema_version"] == "0.6.0"
    assert data["coverage"]["components_matched"] == 3
    assert data["coverage"]["components_unmatched"] == 1
    assert data["safety"]["formula"]["status"] in ("ok", "caution", "over")
    assert data["composition"]["families"]


def test_gcms_endpoint_with_csv_text_and_markdown():
    r = client.post("/api/gcms", params={"fmt": "md"},
                    json={"csv": "Compound,Area %\nLinalyl acetate,30\nLinalool,70\n"})
    assert r.status_code == 200
    assert r.text.startswith("# OLFACTRA GC-MS 조성 분석")
    assert "text/markdown" in r.headers["content-type"]


def test_gcms_endpoint_rejects_empty_and_broken_input():
    assert client.post("/api/gcms", json={}).status_code == 422
    r = client.post("/api/gcms", json={"csv": "Compound,CAS\nLinalool,78-70-6\n"})
    assert r.status_code == 422


def test_gcms_examples_endpoint():
    items = client.get("/api/gcms/examples").json()
    assert {i["id"] for i in items} >= {"hinoki", "lavender"}


# ---------------------------------------------------------- v0.4.0 endpoints
def test_scenario_catalogue_endpoint():
    data = client.get("/api/scenarios").json()
    assert [s["id"] for s in data["scenarios"]] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    assert len(data["presets"]) == 3
    assert "IFRA" in data["boundary_ko"] or "휴리스틱" in data["boundary_ko"]


def test_scenario_evaluation_endpoint():
    body = {"accord": {"linalool": 40, "limonene": 30, "cedrol": 25, "eugenol": 2, "camphor": 3}}
    r = client.post("/api/scenarios", json=body)
    assert r.status_code == 200
    data = r.json()
    assert len(data["scenarios"]) == 3
    assert data["summary"]["binding_scenario"]
    assert data["scenarios"][0]["status"] in ("ok", "caution", "over")


def test_scenario_endpoint_validates_input():
    assert client.post("/api/scenarios", json={"accord": {}}).status_code == 422


def test_ri_reference_endpoint():
    data = client.get("/api/ri").json()
    assert data["doi"] == "10.1063/1.3653552"
    assert len(data["entries"]) == 53
    assert data["coverage"]["with_db5"] == 47


def test_gcms_column_parameter_changes_the_verdict():
    csv = "Compound,CAS,RI (DB-Wax),Area %\nLinalool,78-70-6,1543,60\nCedrol,77-53-2,2119,40\n"
    db5 = client.post("/api/gcms?column=db5", json={"csv": csv}).json()
    wax = client.post("/api/gcms?column=wax", json={"csv": csv}).json()
    assert db5["ri_summary"]["counts"]["mismatch"] == 2
    assert wax["ri_summary"]["counts"]["verified"] == 2
    assert wax["ri_summary"]["column"] == "wax"


def test_health_lists_the_v04_features():
    data = client.get("/api/health").json()
    assert data["version"] == "0.6.0"
    assert data["schema_version"] == "0.6.0"
    assert {"gcms_ri_verification", "gcms_ri_candidates", "multi_scenario"} <= set(data["features"])
    assert data["ri_reference"]["molecules_with_db5"] == 47
    assert data["indicators"] == 26


# ---------------------------------------------------------- v0.6.0 version history
def test_version_snapshot_endpoint():
    r = client.post("/api/versions/snapshot", json={
        "accord": {"alpha-pinene": 40, "limonene": 30, "cedrol": 30},
        "product_type": "edp", "volume_ml": 50, "load_pct": 20,
        "name": "API 테스트", "memo": "v1", "tags": ["api"], "version": 1,
    })
    assert r.status_code == 200
    data = r.json()
    assert data["version"] == 1 and data["name"] == "API 테스트"
    assert [s["id"] for s in data["scenarios"]] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    assert data["headroom_pct"] >= 0 and "mean_mw" in data["properties"]


def test_version_diff_endpoint():
    before = client.post("/api/versions/snapshot", json={
        "accord": {"alpha-pinene": 40, "limonene": 30, "cedrol": 30}, "version": 1}).json()
    after = client.post("/api/versions/snapshot", json={
        "accord": {"alpha-pinene": 20, "limonene": 30, "cedrol": 40, "borneol": 10}, "version": 2}).json()
    r = client.post("/api/versions/diff", json={"before": before, "after": after})
    assert r.status_code == 200
    data = r.json()
    assert data["schema_version"] == "0.6.0"
    assert data["labels"] == {"a": "v1", "b": "v2"}
    assert any(c["id"] == "borneol" and c["change"] == "added" for c in data["materials"]["changes"])
    assert "headroom_delta_pp" in data["safety"]
    assert len(data["scenarios"]) == 3


def test_version_endpoints_validate_input():
    assert client.post("/api/versions/snapshot", json={"accord": {}}).status_code == 422
    assert client.post("/api/versions/diff", json={"before": {}, "after": {}}).status_code == 200


# ---------------------------------------------------------- v0.6.0 sensitivity
def test_sensitivity_endpoint_returns_sweep_and_material_rows():
    accord = {"alpha-pinene": 30, "limonene": 20, "linalool": 30, "cedrol": 20}
    r = client.post("/api/sensitivity", json={"accord": accord})
    assert r.status_code == 200
    data = r.json()
    assert data["schema_version"] == "0.6.0" and data["version"] == "0.6.0"
    sweep = data["load_sweep"]
    assert [s["id"] for s in sweep["scenarios"]] == [
        "skin_leave_on", "ambient_diffuser", "forest_card"]
    assert len(sweep["loads"]) == 14
    for s in sweep["scenarios"]:
        assert len(s["points"]) == 14
        assert set(s["transition_points"]) == {"ok_to_caution", "caution_to_over"}
    mat = data["material"]
    assert mat["scenario"] == "skin_leave_on" and mat["load_pct"] == 15.0
    assert len(mat["rows"]) == 4
    assert all(row["plus"] for row in mat["rows"])
    assert "휴리스틱" in sweep["boundary_ko"] and "IFU" not in sweep["boundary_ko"]


def test_sensitivity_endpoint_accepts_options_and_validates():
    r = client.post("/api/sensitivity", json={
        "accord": {"linalool": 60, "cedrol": 40}, "scenario": "forest",
        "load_pct": 5, "delta_pct": 2, "loads": [1, 2, 5], "sweep_scenarios": ["skin_edp"],
    })
    assert r.status_code == 200
    data = r.json()
    assert [s["id"] for s in data["load_sweep"]["scenarios"]] == ["skin_leave_on"]
    assert data["load_sweep"]["loads"] == [1.0, 2.0, 5.0]
    assert data["material"]["scenario"] == "forest_card"
    assert data["material"]["load_pct"] == 5.0 and data["material"]["delta_pct"] == 2.0
    assert client.post("/api/sensitivity", json={"accord": {}}).status_code == 422
    assert client.post("/api/sensitivity", json={
        "accord": {"linalool": 100}, "scenario": "space"}).status_code == 422
    assert client.post("/api/sensitivity", json={
        "accord": {"linalool": 100}, "delta_pct": 0}).status_code == 422


def test_health_lists_the_v06_features():
    data = client.get("/api/health").json()
    assert {"load_sweep", "material_sensitivity"} <= set(data["features"])
    assert any(f.startswith("figures") for f in data["features"])
