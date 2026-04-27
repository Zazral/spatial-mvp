import json

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200

    body = response.json()
    assert body["service"] == "Spatial Development MVP"
    assert body["version"] == "1.0.0"
    assert body["docs"] == "/docs"
    assert body["health"] == "/health"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_objects():
    response = client.get("/api/objects")
    assert response.status_code == 200

    body = response.json()
    assert body["type"] == "FeatureCollection"
    assert isinstance(body["features"], list)


def test_get_object_types():
    response = client.get("/api/objects/types")
    assert response.status_code == 200

    body = response.json()
    assert "object_types" in body
    assert isinstance(body["object_types"], list)


def test_get_unknown_object():
    response = client.get("/api/objects/not_exists_12345")
    assert response.status_code == 404
    assert response.json()["detail"] == "Объект не найден"


def test_upload_invalid_extension():
    response = client.post(
        "/api/datasets/upload",
        files={"file": ("test.txt", b"not geojson", "text/plain")}
    )
    assert response.status_code == 400
    assert "GeoJSON/JSON" in response.json()["detail"]


def test_upload_invalid_json():
    response = client.post(
        "/api/datasets/upload",
        files={"file": ("bad.geojson", b"{bad json", "application/json")}
    )
    assert response.status_code == 400
    assert "некорректный JSON" in response.json()["detail"]


def test_upload_empty_feature_collection():
    payload = {
        "type": "FeatureCollection",
        "features": []
    }

    response = client.post(
        "/api/datasets/upload",
        files={
            "file": (
                "empty.geojson",
                json.dumps(payload).encode("utf-8"),
                "application/json"
            )
        }
    )

    assert response.status_code == 400
    assert "пуста" in response.json()["detail"]


def test_upload_invalid_geometry_type():
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "GeometryCollection",
                    "coordinates": []
                },
                "properties": {
                    "object_id": "bad_geom_1",
                    "object_type": "test",
                    "source_name": "pytest"
                }
            }
        ]
    }

    response = client.post(
        "/api/datasets/upload",
        files={
            "file": (
                "bad_geometry.geojson",
                json.dumps(payload).encode("utf-8"),
                "application/json"
            )
        }
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["total_features"] == 1
    assert body["errors_count"] >= 1


def test_upload_valid_geojson():
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [37.6176, 55.7558]
                },
                "properties": {
                    "object_id": "test_point_1",
                    "object_type": "city",
                    "source_name": "pytest"
                }
            }
        ]
    }

    response = client.post(
        "/api/datasets/upload",
        files={
            "file": (
                "valid.geojson",
                json.dumps(payload).encode("utf-8"),
                "application/json"
            )
        }
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["total_features"] == 1
    assert body["inserted"] in [0, 1]
    assert "errors_count" in body


def test_get_objects_filtered():
    response = client.get("/api/objects?object_type=city")
    assert response.status_code == 200

    body = response.json()
    assert body["type"] == "FeatureCollection"
    assert isinstance(body["features"], list)