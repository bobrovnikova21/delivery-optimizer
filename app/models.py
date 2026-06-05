from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String, index=True, unique=True, nullable=False)
    address = Column(String, nullable=False)

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    time_window_start = Column(DateTime, nullable=False)
    time_window_end = Column(DateTime, nullable=False)

    service_time = Column(Integer, default=10)
    status = Column(String, default="new")

    courier_id = Column(Integer, ForeignKey("couriers.id"), nullable=True)

    courier = relationship("Courier", back_populates="orders")
    route_points = relationship("RoutePoint", back_populates="order")


class Courier(Base):
    __tablename__ = "couriers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    shift_start = Column(DateTime, nullable=False)
    shift_end = Column(DateTime, nullable=False)

    start_latitude = Column(Float, nullable=False)
    start_longitude = Column(Float, nullable=False)

    max_orders = Column(Integer, default=10)
    transport_type = Column(String, default="bike")
    speed_kmh = Column(Float, default=18)

    status = Column(String, default="active")

    orders = relationship("Order", back_populates="courier")
    routes = relationship("Route", back_populates="courier")


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)

    courier_id = Column(Integer, ForeignKey("couriers.id"), nullable=False)

    total_distance = Column(Float, default=0)
    total_time = Column(Float, default=0)

    courier = relationship("Courier", back_populates="routes")

    points = relationship(
        "RoutePoint",
        back_populates="route",
        cascade="all, delete-orphan",
        order_by="RoutePoint.sequence_number"
    )


class RoutePoint(Base):
    __tablename__ = "route_points"

    id = Column(Integer, primary_key=True, index=True)

    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    sequence_number = Column(Integer, nullable=False)

    arrival_time = Column(DateTime, nullable=False)
    departure_time = Column(DateTime, nullable=False)

    route = relationship("Route", back_populates="points")
    order = relationship("Order", back_populates="route_points")
