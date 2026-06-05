from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class OrderCreate(BaseModel):
    order_number: str
    address: str
    latitude: float
    longitude: float
    time_window_start: datetime
    time_window_end: datetime
    service_time: int = 10


class OrderResponse(BaseModel):
    id: int
    order_number: str
    address: str
    latitude: float
    longitude: float
    time_window_start: datetime
    time_window_end: datetime
    service_time: int
    status: str
    courier_id: Optional[int] = None

    class Config:
        from_attributes = True


class CourierCreate(BaseModel):
    name: str
    shift_start: datetime
    shift_end: datetime
    start_latitude: float
    start_longitude: float
    max_orders: int = 10
    transport_type: str = "bike"
    speed_kmh: float = 18


class CourierResponse(BaseModel):
    id: int
    name: str
    shift_start: datetime
    shift_end: datetime
    start_latitude: float
    start_longitude: float
    max_orders: int
    transport_type: str
    speed_kmh: float
    status: str

    class Config:
        from_attributes = True
