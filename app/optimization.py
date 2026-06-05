from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from math import radians, sin, cos, sqrt, atan2
from datetime import timedelta

from app.database import get_db
from app import models


router = APIRouter()

DEFAULT_SPEED_KMH = 18
AVG_CITY_LEG_KM = 2.5
AVG_SERVICE_TIME_MIN = 10
BASE_ORDER_PAY_RUB = 150
DISTANCE_PAY_RUB_PER_KM = 15


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Расчёт расстояния между двумя точками по формуле гаверсинусов.
    Возвращает расстояние в километрах.
    """
    earth_radius_km = 6371

    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)

    lat1 = radians(lat1)
    lat2 = radians(lat2)

    a = (
        sin(d_lat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(d_lon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius_km * c


def calculate_travel_time_minutes(distance_km, speed_kmh=DEFAULT_SPEED_KMH):
    """
    Расчёт времени движения в минутах.
    """
    return distance_km / max(speed_kmh, 1) * 60


def calculate_courier_capacity(courier):
    shift_minutes = max(
        (courier.shift_end - courier.shift_start).total_seconds() / 60,
        0,
    )
    avg_travel_time = calculate_travel_time_minutes(
        AVG_CITY_LEG_KM,
        courier.speed_kmh or DEFAULT_SPEED_KMH,
    )
    avg_order_cycle = avg_travel_time + AVG_SERVICE_TIME_MIN

    if avg_order_cycle <= 0:
        return 0

    time_capacity = int(shift_minutes // avg_order_cycle)
    return min(courier.max_orders, time_capacity)


def calculate_courier_earnings(assigned_orders_count, total_distance_km):
    return round(
        assigned_orders_count * BASE_ORDER_PAY_RUB
        + total_distance_km * DISTANCE_PAY_RUB_PER_KM,
        2,
    )


@router.post("/optimize")
def optimize_orders(db: Session = Depends(get_db)):
    """
    Перестраивает маршруты заново:
    1. Удаляет старые маршруты.
    2. Сбрасывает заказы обратно в status='new'.
    3. Заново распределяет заказы между курьерами.
    4. Сохраняет новые Route и RoutePoint.
    """

    # Удаляем старые маршруты и точки маршрутов
    db.query(models.RoutePoint).delete()
    db.query(models.Route).delete()

    # Сбрасываем все заказы, чтобы можно было перестраивать маршруты много раз
    all_orders = db.query(models.Order).all()

    for order in all_orders:
        order.status = "new"
        order.courier_id = None

    db.commit()

    orders = (
        db.query(models.Order)
        .filter(models.Order.status == "new")
        .order_by(models.Order.time_window_start)
        .all()
    )

    couriers = (
        db.query(models.Courier)
        .filter(models.Courier.status == "active")
        .all()
    )

    if not orders:
        return {
            "message": "Нет заказов для распределения",
            "routes": [],
            "unassigned_orders": []
        }

    if not couriers:
        return {
            "message": "Нет активных курьеров для распределения",
            "routes": [],
            "unassigned_orders": []
        }

    courier_routes = {}

    for courier in couriers:
        courier_routes[courier.id] = {
            "courier": courier,
            "orders": [],
            "current_latitude": courier.start_latitude,
            "current_longitude": courier.start_longitude,
            "current_time": courier.shift_start,
            "total_distance": 0,
            "total_time": 0,
        }

    unassigned_orders = []

    for order in orders:
        best_courier_id = None
        best_distance = None
        best_arrival_time = None
        best_departure_time = None
        best_travel_time = None

        for courier_id, route_data in courier_routes.items():
            courier = route_data["courier"]
            current_orders_count = len(route_data["orders"])

            # Проверка максимального количества заказов у курьера
            if current_orders_count >= courier.max_orders:
                continue

            distance_km = haversine_distance(
                route_data["current_latitude"],
                route_data["current_longitude"],
                order.latitude,
                order.longitude,
            )

            travel_time_minutes = calculate_travel_time_minutes(
                distance_km,
                courier.speed_kmh or DEFAULT_SPEED_KMH
            )

            arrival_time = route_data["current_time"] + timedelta(
                minutes=travel_time_minutes
            )

            # Если курьер приехал раньше начала временного окна, он ждёт
            if arrival_time < order.time_window_start:
                arrival_time = order.time_window_start

            departure_time = arrival_time + timedelta(
                minutes=order.service_time
            )

            # Проверка временного окна заказа
            if arrival_time > order.time_window_end:
                continue

            # Проверка окончания смены курьера
            if departure_time > courier.shift_end:
                continue

            if best_distance is None or distance_km < best_distance:
                best_courier_id = courier_id
                best_distance = distance_km
                best_arrival_time = arrival_time
                best_departure_time = departure_time
                best_travel_time = travel_time_minutes

        if best_courier_id is None:
            order.status = "rejected"
            order.courier_id = None
            unassigned_orders.append(
                {
                    "order_id": order.id,
                    "order_number": order.order_number,
                    "address": order.address,
                    "time_window_start": order.time_window_start,
                    "time_window_end": order.time_window_end,
                    "reason": "Не найден подходящий курьер с учётом временного окна, смены и лимита заказов",
                }
            )
            continue

        route_data = courier_routes[best_courier_id]

        route_data["orders"].append(
            {
                "order": order,
                "distance": best_distance,
                "arrival_time": best_arrival_time,
                "departure_time": best_departure_time,
                "travel_time": best_travel_time,
            }
        )

        route_data["current_latitude"] = order.latitude
        route_data["current_longitude"] = order.longitude
        route_data["current_time"] = best_departure_time
        route_data["total_distance"] += best_distance
        route_data["total_time"] += best_travel_time + order.service_time

        order.courier_id = best_courier_id
        order.status = "assigned"

    routes_result = []

    for courier_id, route_data in courier_routes.items():
        if not route_data["orders"]:
            continue

        route = models.Route(
            courier_id=courier_id,
            total_distance=round(route_data["total_distance"], 2),
            total_time=round(route_data["total_time"], 2),
        )

        db.add(route)
        db.commit()
        db.refresh(route)

        route_points_result = []

        for index, item in enumerate(route_data["orders"], start=1):
            order = item["order"]

            route_point = models.RoutePoint(
                route_id=route.id,
                order_id=order.id,
                sequence_number=index,
                arrival_time=item["arrival_time"],
                departure_time=item["departure_time"],
            )

            db.add(route_point)

            route_points_result.append(
                {
                    "sequence_number": index,
                    "order_id": order.id,
                    "order_number": order.order_number,
                    "address": order.address,
                    "arrival_time": item["arrival_time"],
                    "departure_time": item["departure_time"],
                    "distance_km": round(item["distance"], 2),
                }
            )

        routes_result.append(
            {
                "route_id": route.id,
                "courier_id": courier_id,
                "courier_name": route_data["courier"].name,
                "courier_transport_type": route_data["courier"].transport_type,
                "courier_speed_kmh": route_data["courier"].speed_kmh,
                "courier_capacity_orders": calculate_courier_capacity(route_data["courier"]),
                "assigned_orders_count": len(route_data["orders"]),
                "estimated_earnings_rub": calculate_courier_earnings(
                    len(route_data["orders"]),
                    round(route_data["total_distance"], 2),
                ),
                "total_distance_km": round(route_data["total_distance"], 2),
                "total_time_min": round(route_data["total_time"], 2),
                "points": route_points_result,
            }
        )

    db.commit()

    return {
        "message": "Маршруты перестроены",
        "routes": routes_result,
        "unassigned_orders": unassigned_orders,
    }


@router.get("/routes")
def get_routes(db: Session = Depends(get_db)):
    routes = db.query(models.Route).all()

    result = []

    for route in routes:
        points = []
        previous_latitude = route.courier.start_latitude
        previous_longitude = route.courier.start_longitude
        previous_time = route.courier.shift_start

        for point in route.points:
            segment_distance = haversine_distance(
                previous_latitude,
                previous_longitude,
                point.order.latitude,
                point.order.longitude,
            )
            segment_time = calculate_travel_time_minutes(
                segment_distance,
                route.courier.speed_kmh or DEFAULT_SPEED_KMH,
            )
            raw_arrival_time = previous_time + timedelta(minutes=segment_time)
            wait_time = max(
                (point.arrival_time - raw_arrival_time).total_seconds() / 60,
                0,
            )
            window_status = (
                "в окне"
                if point.order.time_window_start <= point.arrival_time <= point.order.time_window_end
                else "нарушение окна"
            )

            points.append(
                {
                    "sequence_number": point.sequence_number,
                    "order_id": point.order.id,
                    "order_number": point.order.order_number,
                    "address": point.order.address,
                    "latitude": point.order.latitude,
                    "longitude": point.order.longitude,
                    "time_window_start": point.order.time_window_start,
                    "time_window_end": point.order.time_window_end,
                    "segment_distance_km": round(segment_distance, 2),
                    "segment_time_min": round(segment_time, 2),
                    "wait_time_min": round(wait_time, 2),
                    "window_status": window_status,
                    "arrival_time": point.arrival_time,
                    "departure_time": point.departure_time,
                }
            )
            previous_latitude = point.order.latitude
            previous_longitude = point.order.longitude
            previous_time = point.departure_time

        assigned_orders_count = len(points)
        courier_capacity = calculate_courier_capacity(route.courier)

        result.append(
            {
                "route_id": route.id,
                "courier_id": route.courier.id,
                "courier_name": route.courier.name,
                "courier_transport_type": route.courier.transport_type,
                "courier_speed_kmh": route.courier.speed_kmh,
                "courier_capacity_orders": courier_capacity,
                "assigned_orders_count": assigned_orders_count,
                "remaining_capacity_orders": max(courier_capacity - assigned_orders_count, 0),
                "estimated_earnings_rub": calculate_courier_earnings(
                    assigned_orders_count,
                    route.total_distance,
                ),
                "courier_start_latitude": route.courier.start_latitude,
                "courier_start_longitude": route.courier.start_longitude,
                "total_distance_km": route.total_distance,
                "total_time_min": route.total_time,
                "points": points,
            }
        )

    return result


@router.get("/refusals")
def get_refusals(db: Session = Depends(get_db)):
    orders = (
        db.query(models.Order)
        .filter(models.Order.status == "rejected")
        .order_by(models.Order.time_window_start)
        .all()
    )

    return [
        {
            "order_id": order.id,
            "order_number": order.order_number,
            "address": order.address,
            "time_window_start": order.time_window_start,
            "time_window_end": order.time_window_end,
            "status": order.status,
            "reason": "Курьер не успевает выполнить заказ в указанное временное окно с учетом смены и текущего маршрута",
        }
        for order in orders
    ]


@router.get("/courier-shifts")
def get_courier_shifts(db: Session = Depends(get_db)):
    couriers = db.query(models.Courier).order_by(models.Courier.shift_start).all()
    result = []

    for courier in couriers:
        routes = courier.routes
        assigned_orders_count = sum(len(route.points) for route in routes)
        total_distance = round(sum(route.total_distance or 0 for route in routes), 2)
        total_time = round(sum(route.total_time or 0 for route in routes), 2)
        capacity_orders = calculate_courier_capacity(courier)
        shift_minutes = round(
            max((courier.shift_end - courier.shift_start).total_seconds() / 60, 0),
            2,
        )

        result.append(
            {
                "courier_id": courier.id,
                "courier_name": courier.name,
                "shift_start": courier.shift_start,
                "shift_end": courier.shift_end,
                "shift_minutes": shift_minutes,
                "transport_type": courier.transport_type,
                "speed_kmh": courier.speed_kmh,
                "max_orders": courier.max_orders,
                "capacity_orders": capacity_orders,
                "assigned_orders_count": assigned_orders_count,
                "remaining_capacity_orders": max(capacity_orders - assigned_orders_count, 0),
                "route_count": len(routes),
                "total_distance_km": total_distance,
                "total_time_min": total_time,
                "estimated_earnings_rub": calculate_courier_earnings(
                    assigned_orders_count,
                    total_distance,
                ),
            }
        )

    return result
