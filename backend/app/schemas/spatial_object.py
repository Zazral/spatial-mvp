from typing import Any, Dict, List, Literal

from pydantic import BaseModel, Field


class GeometrySchema(BaseModel):
    type: str
    coordinates: Any


class FeaturePropertiesSchema(BaseModel):
    id: int
    object_id: str
    object_type: str
    source_name: str
    attributes: Dict[str, Any] = Field(default_factory=dict)


class FeatureSchema(BaseModel):
    type: Literal["Feature"]
    geometry: GeometrySchema
    properties: FeaturePropertiesSchema


class FeatureCollectionResponse(BaseModel):
    type: Literal["FeatureCollection"]
    features: List[FeatureSchema]


class UploadDatasetResponse(BaseModel):
    status: str
    file_name: str
    total_features: int
    inserted: int
    skipped: int
    errors_count: int
    errors: List[Dict[str, Any]] = Field(default_factory=list)


class ObjectTypesResponse(BaseModel):
    object_types: List[str]


class SpatialObjectDetailResponse(BaseModel):
    id: int
    object_id: str
    object_type: str
    source_name: str
    properties: Dict[str, Any] = Field(default_factory=dict)
    geometry: Dict[str, Any]