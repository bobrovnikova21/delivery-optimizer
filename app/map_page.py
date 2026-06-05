from fastapi import APIRouter
from fastapi.responses import HTMLResponse


router = APIRouter()


@router.get("/map", response_class=HTMLResponse)
def show_map():
    return """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Карта маршрутов курьеров</title>

    <link rel="stylesheet" href="https://unpkg.com/leaflet/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet/dist/leaflet.js"></script>

    <style>
        body {
            margin: 0;
            padding: 0;
            font-family: Arial, sans-serif;
        }

        #map {
            width: 100%;
            height: 100vh;
        }

        .panel {
            position: absolute;
            top: 15px;
            left: 50px;
            z-index: 1000;
            width: 310px;
            background: white;
            padding: 14px 16px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.25);
        }

        .panel h2 {
            margin: 0 0 8px 0;
            color: #1f4e79;
            font-size: 18px;
        }

        .panel p {
            margin: 5px 0;
            font-size: 14px;
            line-height: 1.4;
        }

        .panel a {
            color: #1f4e79;
            font-weight: bold;
        }

        .courier-icon {
            align-items: center;
            background: #1f4e79;
            border: 2px solid white;
            border-radius: 50%;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
            color: white;
            display: flex;
            font-size: 17px;
            height: 34px;
            justify-content: center;
            width: 34px;
        }

        .segment-label {
            background: white;
            border: 1px solid #1f4e79;
            border-radius: 14px;
            box-shadow: 0 1px 5px rgba(0,0,0,0.25);
            color: #1f4e79;
            font-size: 12px;
            font-weight: bold;
            padding: 3px 8px;
            white-space: nowrap;
        }
    </style>
</head>
<body>

<div class="panel">
    <h2>Маршруты курьеров</h2>
    <p><b>Построение:</b> жадная эвристика «ближайший допустимый курьер».</p>
    <p><b>Линия маршрута:</b> по дорожной сети через OSRM; если сервис недоступен, строится резервная прямая линия.</p>
    <p>🔵 старт курьера · 📦 заказ · 🚲/🛴/🚗 движение курьера</p>
    <p><a href="/">На главную</a> · <a href="/routes-page">Маршруты</a></p>
</div>

<div id="map"></div>

<script>
    const map = L.map('map').setView([53.9023, 27.5619], 12);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    const routeColors = ['#0b63ce', '#d12929', '#18944a', '#7b3fc7', '#e58b00', '#795548'];

    const transportLabels = {
        bike: 'Велосипед',
        scooter: 'Электросамокат',
        car: 'Автомобиль',
        walk: 'Пеший курьер'
    };

    const transportIcons = {
        bike: '🚲',
        scooter: '🛴',
        car: '🚗',
        walk: '🚶'
    };

    function makeCourierIcon(transportType) {
        return L.divIcon({
            html: `<div class="courier-icon">${transportIcons[transportType] || '🚲'}</div>`,
            className: '',
            iconSize: [38, 38],
            iconAnchor: [19, 19]
        });
    }

    function makeSegmentIcon(text) {
        return L.divIcon({
            html: `<div class="segment-label">${text}</div>`,
            className: '',
            iconSize: [80, 24],
            iconAnchor: [40, 12]
        });
    }

    function getMidPoint(start, end) {
        return [
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2
        ];
    }

    function fallbackLine(points) {
        return points;
    }

    async function getRoadGeometry(points) {
        if (points.length < 2) {
            return points;
        }

        const coordinates = points
            .map(point => `${point[1]},${point[0]}`)
            .join(';');

        const url = `https://router.project-osrm.org/route/v1/driving/${coordinates}?overview=full&geometries=geojson`;

        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 2500);

        try {
            const response = await fetch(url, { signal: controller.signal });
            const data = await response.json();
            clearTimeout(timeout);

            if (!data.routes || !data.routes.length) {
                return fallbackLine(points);
            }

            return data.routes[0].geometry.coordinates.map(point => [point[1], point[0]]);
        } catch (error) {
            clearTimeout(timeout);
            console.warn('Не удалось получить дорожную геометрию, используется прямая линия', error);
            return fallbackLine(points);
        }
    }

    function animateCourier(points, courierName, transportType) {
        if (points.length < 2) {
            return;
        }

        let currentSegment = 0;
        let step = 0;
        const stepsPerSegment = 35;
        const intervalMs = 35;

        const movingMarker = L.marker(points[0], {
            icon: makeCourierIcon(transportType)
        })
            .addTo(map)
            .bindPopup(`Курьер: ${courierName}`);

        function move() {
            const start = points[currentSegment];
            const end = points[currentSegment + 1];
            const lat = start[0] + (end[0] - start[0]) * (step / stepsPerSegment);
            const lng = start[1] + (end[1] - start[1]) * (step / stepsPerSegment);

            movingMarker.setLatLng([lat, lng]);
            step++;

            if (step > stepsPerSegment) {
                step = 0;
                currentSegment++;

                if (currentSegment >= points.length - 1) {
                    currentSegment = 0;
                }
            }

            setTimeout(move, intervalMs);
        }

        move();
    }

    async function drawRoutes() {
        try {
            const response = await fetch('/routes');
            const routes = await response.json();

            if (routes.length === 0) {
                alert('Маршруты пока не построены. Сначала запустите оптимизацию.');
                return;
            }

            const allPoints = [];

            for (let index = 0; index < routes.length; index++) {
                const route = routes[index];
                const color = routeColors[index % routeColors.length];
                const transportType = route.courier_transport_type || 'bike';
                const transport = transportLabels[transportType] || transportType;

                const keyPoints = [[
                    route.courier_start_latitude,
                    route.courier_start_longitude
                ]];

                route.points.forEach(point => {
                    keyPoints.push([point.latitude, point.longitude]);
                });

                keyPoints.forEach(point => allPoints.push(point));

                L.circleMarker(keyPoints[0], {
                    radius: 9,
                    color: color,
                    fillColor: color,
                    fillOpacity: 0.9
                })
                    .addTo(map)
                    .bindPopup(`
                        <b>Курьер:</b> ${route.courier_name}<br>
                        <b>Транспорт:</b> ${transport}<br>
                        <b>Скорость:</b> ${route.courier_speed_kmh || 18} км/ч<br>
                        <b>Стартовая точка</b><br>
                        <b>Пропускная способность:</b> ${route.courier_capacity_orders} заказов<br>
                        <b>Назначено:</b> ${route.assigned_orders_count} заказов<br>
                        <b>Заработок:</b> ${route.estimated_earnings_rub} руб.<br>
                        <b>Расстояние:</b> ${route.total_distance_km} км<br>
                        <b>Время:</b> ${route.total_time_min} мин
                    `);

                route.points.forEach((point, pointIndex) => {
                    const previousPoint = keyPoints[pointIndex];
                    const currentPoint = [point.latitude, point.longitude];
                    const midPoint = getMidPoint(previousPoint, currentPoint);

                    L.marker(midPoint, {
                        icon: makeSegmentIcon(`${point.segment_time_min} мин`)
                    })
                        .addTo(map)
                        .bindPopup(`
                            <b>Участок до заказа:</b> ${point.order_number}<br>
                            <b>Расстояние:</b> ${point.segment_distance_km} км<br>
                            <b>Время движения:</b> ${point.segment_time_min} мин<br>
                            <b>Ожидание:</b> ${point.wait_time_min} мин<br>
                            <b>Статус окна:</b> ${point.window_status}
                        `);

                    L.marker([point.latitude, point.longitude])
                        .addTo(map)
                        .bindPopup(`
                            <b>Заказ:</b> ${point.order_number}<br>
                            <b>Адрес:</b> ${point.address}<br>
                            <b>Порядок:</b> ${point.sequence_number}<br>
                            <b>Временное окно:</b><br>${point.time_window_start}<br>${point.time_window_end}<br>
                            <b>Прибытие:</b> ${point.arrival_time}<br>
                            <b>Отбытие:</b> ${point.departure_time}<br>
                            <b>Ожидание:</b> ${point.wait_time_min} мин<br>
                            <b>Статус окна:</b> ${point.window_status}<br>
                            <b>Курьер:</b> ${route.courier_name}
                        `);
                });

                const roadGeometry = await getRoadGeometry(keyPoints);

                L.polyline(roadGeometry, {
                    color: color,
                    weight: 6,
                    opacity: 0.85
                })
                    .addTo(map)
                    .bindPopup(`
                        <b>Маршрут №${route.route_id}</b><br>
                        <b>Курьер:</b> ${route.courier_name}<br>
                        <b>Транспорт:</b> ${transport}<br>
                        <b>Расстояние:</b> ${route.total_distance_km} км<br>
                        <b>Время:</b> ${route.total_time_min} мин<br>
                        <b>Заработок:</b> ${route.estimated_earnings_rub} руб.
                    `);

                L.polyline(keyPoints, {
                    color: color,
                    weight: 2,
                    opacity: 0.35,
                    dashArray: '6 8'
                }).addTo(map);

                animateCourier(roadGeometry, route.courier_name, transportType);
            }

            if (allPoints.length > 0) {
                map.fitBounds(allPoints, { padding: [35, 35] });
            }
        } catch (error) {
            console.error(error);
            alert('Ошибка загрузки маршрутов');
        }
    }

    drawRoutes();
</script>

</body>
</html>
    """
