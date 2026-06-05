from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas


router = APIRouter()


@router.post("/couriers", response_model=schemas.CourierResponse)
def create_courier(
    courier_data: schemas.CourierCreate,
    db: Session = Depends(get_db)
):
    if courier_data.shift_start >= courier_data.shift_end:
        raise HTTPException(
            status_code=400,
            detail="Начало смены должно быть раньше окончания"
        )

    courier = models.Courier(
        name=courier_data.name,
        shift_start=courier_data.shift_start,
        shift_end=courier_data.shift_end,
        start_latitude=courier_data.start_latitude,
        start_longitude=courier_data.start_longitude,
        max_orders=courier_data.max_orders,
        transport_type=courier_data.transport_type,
        speed_kmh=courier_data.speed_kmh,
        status="active"
    )

    db.add(courier)
    db.commit()
    db.refresh(courier)

    return courier


@router.get("/couriers", response_model=List[schemas.CourierResponse])
def get_couriers(db: Session = Depends(get_db)):
    return db.query(models.Courier).all()


@router.get("/couriers/{courier_id}", response_model=schemas.CourierResponse)
def get_courier(
    courier_id: int,
    db: Session = Depends(get_db)
):
    courier = (
        db.query(models.Courier)
        .filter(models.Courier.id == courier_id)
        .first()
    )

    if not courier:
        raise HTTPException(
            status_code=404,
            detail="Курьер не найден"
        )

    return courier


@router.delete("/couriers/{courier_id}")
def delete_courier(
    courier_id: int,
    db: Session = Depends(get_db)
):
    courier = (
        db.query(models.Courier)
        .filter(models.Courier.id == courier_id)
        .first()
    )

    if not courier:
        raise HTTPException(
            status_code=404,
            detail="Курьер не найден"
        )

    # Сбрасываем заказы этого курьера обратно в статус new
    orders = (
        db.query(models.Order)
        .filter(models.Order.courier_id == courier_id)
        .all()
    )

    for order in orders:
        order.courier_id = None
        order.status = "new"

    # Находим маршруты удаляемого курьера
    routes = (
        db.query(models.Route)
        .filter(models.Route.courier_id == courier_id)
        .all()
    )

    # Удаляем точки маршрутов и сами маршруты
    for route in routes:
        db.query(models.RoutePoint).filter(
            models.RoutePoint.route_id == route.id
        ).delete()

        db.delete(route)

    # Удаляем курьера
    db.delete(courier)
    db.commit()

    return {
        "message": "Курьер удалён, связанные маршруты удалены, заказы возвращены в статус new"
    }
