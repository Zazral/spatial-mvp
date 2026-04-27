import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.spatial_object import (
    FeatureCollectionResponse,
    ObjectTypesResponse,
    SpatialObjectDetailResponse,
)

router = APIRouter(prefix="/api/objects", tags=["objects"])


@router.get("", response_model=FeatureCollectionResponse)
def get_objects(
    object_type: str | None = Query(default=None),
    db: Session = Depends(get_db)
):
    if object_type:
        query = text("""
            SELECT id, object_id, object_type, source_name, properties,
                   ST_AsGeoJSON(geometry) AS geometry
            FROM spatial_objects
            WHERE object_type = :object_type
            ORDER BY id
        """)
        rows = db.execute(query, {"object_type": object_type}).mappings().all()
    else:
        query = text("""
            SELECT id, object_id, object_type, source_name, properties,
                   ST_AsGeoJSON(geometry) AS geometry
            FROM spatial_objects
            ORDER BY id
        """)
        rows = db.execute(query).mappings().all()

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


@router.get("/types", response_model=ObjectTypesResponse)
def get_object_types(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT DISTINCT object_type
        FROM spatial_objects
        ORDER BY object_type
    """)).fetchall()

    return {
        "object_types": [row[0] for row in rows]
    }


@router.get("/{object_id}", response_model=SpatialObjectDetailResponse)
def get_object_by_id(object_id: str, db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT id, object_id, object_type, source_name, properties,
               ST_AsGeoJSON(geometry) AS geometry
        FROM spatial_objects
        WHERE object_id = :object_id
        LIMIT 1
    """), {"object_id": object_id}).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="Объект не найден")

    return {
        "id": row["id"],
        "object_id": row["object_id"],
        "object_type": row["object_type"],
        "source_name": row["source_name"],
        "properties": row["properties"] or {},
        "geometry": json.loads(row["geometry"])
    }