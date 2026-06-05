from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas


router = APIRouter()


@router.post("/заказы", response_model=schemas.OrderResponse)
def create_order(
    order_data: schemas.OrderCreate,
    db: Session = Depends(get_db)
):
    existing_order = (
        db.query(models.Order)
        .filter(models.Order.order_number == order_data.order_number)
        .first()
    )

    if existing_order:
        raise HTTPException(
            status_code=400,
            detail="Заказ с таким номером уже существует"
        )

    if order_data.time_window_start >= order_data.time_window_end:
        raise HTTPException(
            status_code=400,
            detail="Начало временного окна должно быть раньше окончания"
        )

    order = models.Order(
        order_number=order_data.order_number,
        address=order_data.address,
        latitude=order_data.latitude,
        longitude=order_data.longitude,
        time_window_start=order_data.time_window_start,
        time_window_end=order_data.time_window_end,
        service_time=order_data.service_time,
        status="new"
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return order


@router.get("/заказы", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(get_db)):
    return db.query(models.Order).all()


@router.get("/заказы/{order_id}", response_model=schemas.OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = (
        db.query(models.Order)
        .filter(models.Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Заказ не найден"
        )

    return order


@router.delete("/заказы/{order_id}")
def delete_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = (
        db.query(models.Order)
        .filter(models.Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Заказ не найден"
        )

    # If an assigned order is deleted, the saved routes become outdated.
    # Clear route data and return remaining orders to the planning pool.
    db.query(models.RoutePoint).delete()
    db.query(models.Route).delete()
    (
        db.query(models.Order)
        .filter(models.Order.id != order_id)
        .update(
            {
                models.Order.courier_id: None,
                models.Order.status: "new",
            },
            synchronize_session=False,
        )
    )

    db.delete(order)
    db.commit()

    return {"message": "Заказ удалён. Маршруты очищены, их нужно построить заново."}
