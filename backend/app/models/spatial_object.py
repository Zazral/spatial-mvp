from sqlalchemy import Column, Integer, String, JSON
from geoalchemy2 import Geometry
from app.db.database import Base

class SpatialObject(Base):
    __tablename__ = "spatial_objects"

    id = Column(Integer, primary_key=True, index=True)
    object_id = Column(String, nullable=False, unique=True)
    object_type = Column(String, nullable=False, index=True)
    source_name = Column(String, nullable=False)
    properties = Column(JSON, nullable=True)
    geometry = Column(Geometry(geometry_type="GEOMETRY", srid=4326), nullable=False)