import json
from json import JSONDecodeError
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


ALLOWED_GEOMETRY_TYPES = {
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "Polygon",
    "MultiPolygon",
}


def parse_geojson_bytes(content: bytes) -> dict:
    if not content:
        raise HTTPException(status_code=400, detail="Файл пуст")

    try:
        data = json.loads(content.decode("utf-8"))
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Файл должен быть в кодировке UTF-8")
    except JSONDecodeError:
        raise HTTPException(status_code=400, detail="Файл содержит некорректный JSON")

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Корневой JSON должен быть объектом")

    if data.get("type") != "FeatureCollection":
        raise HTTPException(status_code=400, detail="Ожидается GeoJSON FeatureCollection")

    features = data.get("features")
    if not isinstance(features, list):
        raise HTTPException(status_code=400, detail="Поле features должно быть массивом")

    if len(features) == 0:
        raise HTTPException(status_code=400, detail="Коллекция features пуста")

    return data


def validate_feature(feature: dict, index: int) -> tuple[dict, dict]:
    if not isinstance(feature, dict):
        raise HTTPException(status_code=400, detail=f"Элемент features[{index}] должен быть объектом")

    if feature.get("type") != "Feature":
        raise HTTPException(status_code=400, detail=f"Элемент features[{index}] должен иметь type='Feature'")

    geometry = feature.get("geometry")
    if geometry is None:
        raise HTTPException(status_code=400, detail=f"У features[{index}] отсутствует geometry")

    if not isinstance(geometry, dict):
        raise HTTPException(status_code=400, detail=f"Поле geometry в features[{index}] должно быть объектом")

    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")

    if geometry_type not in ALLOWED_GEOMETRY_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Недопустимый тип геометрии в features[{index}]: {geometry_type}"
        )

    if coordinates is None:
        raise HTTPException(status_code=400, detail=f"У features[{index}] отсутствуют coordinates")

    props = feature.get("properties", {}) or {}
    if not isinstance(props, dict):
        raise HTTPException(
            status_code=400,
            detail=f"Поле properties в features[{index}] должно быть объектом"
        )

    return geometry, props


def build_feature_collection(rows) -> dict:
    features = []
    for row in rows:
        features.append({
            "type": "Feature",
            "geometry": json.loads(row["geometry"]),
            "properties": {
                "id": row["id"],
                "object_id": row["object_id"],
                "object_type": row["object_type"],
                "source_name": row["source_name"],
                "attributes": row["properties"] or {}
            }
        })

    return {
        "type": "FeatureCollection",
        "features": features
    }


def insert_feature_collection(db: Session, file_name: str, features: list) -> dict:
    inserted = 0
    skipped = 0
    errors = []

    try:
        for index, feature in enumerate(features):
            try:
                geometry, props = validate_feature(feature, index)

                object_id = str(props.get("object_id") or f"obj_{index + 1}")
                object_type = str(props.get("object_type") or "territory")
                source_name = str(props.get("source_name") or file_name)

                result = db.execute(text("""
                    INSERT INTO spatial_objects (
                        object_id,
                        object_type,
                        source_name,
                        properties,
                        geometry
                    )
                    VALUES (
                        :object_id,
                        :object_type,
                        :source_name,
                        CAST(:properties AS jsonb),
                        ST_SetSRID(ST_GeomFromGeoJSON(:geometry), 4326)
                    )
                    ON CONFLICT (object_id) DO NOTHING
                    RETURNING id
                """), {
                    "object_id": object_id,
                    "object_type": object_type,
                    "source_name": source_name,
                    "properties": json.dumps(props, ensure_ascii=False),
                    "geometry": json.dumps(geometry, ensure_ascii=False)
                })

                inserted_row = result.fetchone()
                if inserted_row:
                    inserted += 1
                else:
                    skipped += 1

            except HTTPException as exc:
                errors.append({
                    "feature_index": index,
                    "detail": exc.detail
                })
            except Exception as exc:
                errors.append({
                    "feature_index": index,
                    "detail": f"Ошибка обработки feature: {str(exc)}"
                })

        db.commit()

    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения данных: {str(exc)}")

    return {
        "status": "completed",
        "file_name": file_name,
        "total_features": len(features),
        "inserted": inserted,
        "skipped": skipped,
        "errors_count": len(errors),
        "errors": errors[:20]
    }