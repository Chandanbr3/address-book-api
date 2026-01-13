from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator
from typing import List
from math import radians, cos, sin, asin, sqrt
from sqlalchemy import Column, Integer, Float, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./addresses.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Address(Base):
    __tablename__ = "addresses"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

Base.metadata.create_all(bind=engine)

class AddressCreate(BaseModel):
    name: str = Field(..., min_length=2)
    latitude: float
    longitude: float

    @validator("latitude")
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @validator("longitude")
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v

class AddressResponse(AddressCreate):
    id: int
    class Config:
        orm_mode = True

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return R * c

app = FastAPI(title="Address Book API")

@app.post("/addresses", response_model=AddressResponse)
def create_address(address: AddressCreate):
    db = SessionLocal()
    db_address = Address(**address.dict())
    db.add(db_address)
    db.commit()
    db.refresh(db_address)
    return db_address

@app.get("/addresses", response_model=List[AddressResponse])
def get_addresses():
    db = SessionLocal()
    return db.query(Address).all()

@app.put("/addresses/{address_id}", response_model=AddressResponse)
def update_address(address_id: int, address: AddressCreate):
    db = SessionLocal()
    db_address = db.query(Address).filter(Address.id == address_id).first()
    if not db_address:
        raise HTTPException(status_code=404, detail="Address not found")
    for key, value in address.dict().items():
        setattr(db_address, key, value)
    db.commit()
    return db_address

@app.delete("/addresses/{address_id}")
def delete_address(address_id: int):
    db = SessionLocal()
    db_address = db.query(Address).filter(Address.id == address_id).first()
    if not db_address:
        raise HTTPException(status_code=404, detail="Address not found")
    db.delete(db_address)
    db.commit()
    return {"message": "Address deleted successfully"}

@app.get("/addresses/nearby", response_model=List[AddressResponse])
def get_nearby_addresses(latitude: float, longitude: float, distance_km: float):
    db = SessionLocal()
    results = []
    for addr in db.query(Address).all():
        dist = haversine(latitude, longitude, addr.latitude, addr.longitude)
        if dist <= distance_km:
            results.append(addr)
    return results
