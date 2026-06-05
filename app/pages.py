from fastapi import APIRouter
from fastapi.responses import HTMLResponse


router = APIRouter()


BASE_STYLE = """
    <style>
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #f4f6f8;
            color: #222;
        }

        header {
            background: #1f4e79;
            color: white;
            padding: 25px;
            text-align: center;
        }

        .container {
            max-width: 1250px;
            margin: 30px auto;
            padding: 0 20px;
        }

        .top-buttons {
            margin-bottom: 20px;
        }

        .button {
            display: inline-block;
            padding: 10px 16px;
            background: #1f4e79;
            color: white;
            text-decoration: none;
            border-radius: 7px;
            border: none;
            cursor: pointer;
            font-size: 14px;
            margin: 0 8px 8px 0;
        }

        .button:hover {
            background: #163955;
        }

        .delete-button {
            background: #b00020;
        }

        .delete-button:hover {
            background: #7a0016;
        }

        .form-card,
        .info-card,
        .route-card,
        .empty {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
            margin-bottom: 25px;
        }

        .form-card h2,
        .info-card h2,
        .route-card h2 {
            margin-top: 0;
            color: #1f4e79;
        }

        .form-grid,
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 15px;
        }

        label {
            font-size: 14px;
            font-weight: bold;
            display: block;
            margin-bottom: 5px;
        }

        input,
        select {
            width: 100%;
            padding: 9px;
            box-sizing: border-box;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 14px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            background: white;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
            border-radius: 10px;
            overflow: hidden;
        }

        th, td {
            padding: 12px;
            border-bottom: 1px solid #ddd;
            text-align: left;
            font-size: 14px;
            vertical-align: top;
        }

        th {
            background: #1f4e79;
            color: white;
        }

        tr:hover {
            background: #f1f1f1;
        }

        .message {
            margin-top: 15px;
            font-weight: bold;
        }

        .success,
        .status-assigned,
        .status-active {
            color: green;
            font-weight: bold;
        }

        .error,
        .status-inactive {
            color: #b00020;
            font-weight: bold;
        }

        .status-new {
            color: #d97904;
            font-weight: bold;
        }

        .metric {
            background: #eef4fa;
            border-left: 4px solid #1f4e79;
            border-radius: 7px;
            padding: 12px;
        }

        .muted {
            color: #555;
            line-height: 1.55;
        }

    </style>
"""


NAVIGATION = """
    <div class="top-buttons">
        <a class="button" href="/">На главную</a>
        <a class="button" href="/orders-page">Заказы</a>
        <a class="button" href="/couriers-page">Курьеры</a>
        <a class="button" href="/routes-page">Маршруты</a>
        <a class="button" href="/map">Открыть карту</a>
    </div>
"""


@router.get("/orders-page", response_class=HTMLResponse)
def orders_page():
    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Заказы</title>
    {BASE_STYLE}
</head>
<body>

<header>
    <h1>Заказы</h1>
    <p>Компактные интернет-заказы с адресом, координатами и временным окном доставки</p>
</header>

<div class="container">
    {NAVIGATION}

    <div class="info-card">
        <h2>Что доставляет служба</h2>
        <p class="muted">
            В системе рассматриваются небольшие посылки, товары для дома и аптечные
            товары без специальных температурных условий. Вес отправления в расчетной
            постановке принимается до 5 кг, поэтому такие заказы подходят для велосипеда,
            электросамоката или автомобиля.
        </p>
    </div>

    <div class="form-card">
        <h2>Добавить заказ</h2>

        <div class="form-grid">
            <div>
                <label>Номер заказа</label>
                <input id="order_number" type="text" value="ORD-005">
            </div>

            <div>
                <label>Адрес</label>
                <input id="address" type="text" value="Минск, ул. Победы, 15">
            </div>

            <div>
                <label>Широта</label>
                <input id="latitude" type="number" step="0.0001" value="53.9150">
            </div>

            <div>
                <label>Долгота</label>
                <input id="longitude" type="number" step="0.0001" value="27.5750">
            </div>

            <div>
                <label>Начало временного окна</label>
                <input id="time_window_start" type="datetime-local" value="2026-04-28T10:00">
            </div>

            <div>
                <label>Конец временного окна</label>
                <input id="time_window_end" type="datetime-local" value="2026-04-28T14:00">
            </div>

            <div>
                <label>Время обслуживания, мин</label>
                <input id="service_time" type="number" value="10">
            </div>
        </div>

        <br>
        <button class="button" onclick="createOrder()">Добавить заказ</button>
        <div id="order-message" class="message"></div>
    </div>

    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Номер</th>
                <th>Адрес</th>
                <th>Координаты</th>
                <th>Окно доставки</th>
                <th>Обслуживание</th>
                <th>Статус</th>
                <th>ID курьера</th>
                <th>Действие</th>
            </tr>
        </thead>
        <tbody id="orders-table">
            <tr><td colspan="9">Загрузка заказов...</td></tr>
        </tbody>
    </table>
</div>

<script>
    function loadOrders() {{
        fetch('/заказы')
            .then(response => response.json())
            .then(orders => {{
                const table = document.getElementById('orders-table');

                if (orders.length === 0) {{
                    table.innerHTML = '<tr><td colspan="9">Заказы пока не добавлены</td></tr>';
                    return;
                }}

                table.innerHTML = '';

                orders.forEach(order => {{
                    const statusClass = order.status === 'assigned'
                        ? 'status-assigned'
                        : (order.status === 'rejected' ? 'error' : 'status-new');

                    table.innerHTML += `
                        <tr>
                            <td>${{order.id}}</td>
                            <td>${{order.order_number}}</td>
                            <td>${{order.address}}</td>
                            <td>${{order.latitude}}, ${{order.longitude}}</td>
                            <td>${{order.time_window_start}}<br>${{order.time_window_end}}</td>
                            <td>${{order.service_time}} мин</td>
                            <td class="${{statusClass}}">${{order.status}}</td>
                            <td>${{order.courier_id === null ? '-' : order.courier_id}}</td>
                            <td>
                                <button class="button delete-button" onclick="deleteOrder(${{order.id}})">Удалить</button>
                            </td>
                        </tr>
                    `;
                }});
            }})
            .catch(error => {{
                console.error(error);
                document.getElementById('orders-table').innerHTML =
                    '<tr><td colspan="9">Ошибка загрузки заказов</td></tr>';
            }});
    }}

    function createOrder() {{
        const message = document.getElementById('order-message');

        const data = {{
            order_number: document.getElementById('order_number').value,
            address: document.getElementById('address').value,
            latitude: parseFloat(document.getElementById('latitude').value),
            longitude: parseFloat(document.getElementById('longitude').value),
            time_window_start: document.getElementById('time_window_start').value,
            time_window_end: document.getElementById('time_window_end').value,
            service_time: parseInt(document.getElementById('service_time').value)
        }};

        fetch('/заказы', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify(data)
        }})
        .then(async response => {{
            if (!response.ok) {{
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Ошибка создания заказа');
            }}
            return response.json();
        }})
        .then(order => {{
            message.className = 'message success';
            message.innerHTML = 'Заказ успешно добавлен: ' + order.order_number;
            loadOrders();
        }})
        .catch(error => {{
            message.className = 'message error';
            message.innerHTML = error.message;
        }});
    }}

    function deleteOrder(orderId) {{
        if (!confirm('Удалить заказ?')) {{
            return;
        }}

        fetch('/заказы/' + orderId, {{ method: 'DELETE' }})
            .then(async response => {{
                if (!response.ok) {{
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Ошибка удаления заказа');
                }}
                return response.json();
            }})
            .then(data => {{
                const message = document.getElementById('order-message');
                message.className = 'message success';
                message.innerHTML = data.message;
                loadOrders();
            }})
            .catch(error => {{
                const message = document.getElementById('order-message');
                message.className = 'message error';
                message.innerHTML = error.message;
            }});
    }}

    loadOrders();
</script>

</body>
</html>
    """


@router.get("/couriers-page", response_class=HTMLResponse)
def couriers_page():
    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Курьеры</title>
    {BASE_STYLE}
</head>
<body>

<header>
    <h1>Курьеры</h1>
    <p>Штатные курьеры компании, смены, стартовые координаты и транспорт</p>
</header>

<div class="container">
    {NAVIGATION}

    <div class="info-card">
        <h2>Условия работы курьеров</h2>
        <p class="muted">
            Курьеры прикреплены к службе доставки и работают по сменам. Они не выбирают
            заказы самостоятельно: диспетчер запускает расчет, а система назначает
            ближайшего допустимого исполнителя с учетом времени, лимита заказов и скорости транспорта.
        </p>
    </div>

    <div class="form-card">
        <h2>Добавить курьера</h2>

        <div class="form-grid">
            <div>
                <label>Имя курьера</label>
                <input id="name" type="text" value="Анна">
            </div>

            <div>
                <label>Начало смены</label>
                <input id="shift_start" type="datetime-local" value="2026-04-28T09:00">
            </div>

            <div>
                <label>Конец смены</label>
                <input id="shift_end" type="datetime-local" value="2026-04-28T18:00">
            </div>

            <div>
                <label>Стартовая широта</label>
                <input id="start_latitude" type="number" step="0.0001" value="53.8950">
            </div>

            <div>
                <label>Стартовая долгота</label>
                <input id="start_longitude" type="number" step="0.0001" value="27.5650">
            </div>

            <div>
                <label>Максимум заказов</label>
                <input id="max_orders" type="number" value="5">
            </div>

            <div>
                <label>Тип транспорта</label>
                <select id="transport_type" onchange="setTransportSpeed()">
                    <option value="bike" selected>Велосипед</option>
                    <option value="scooter">Электросамокат</option>
                    <option value="car">Автомобиль</option>
                    <option value="walk">Пеший курьер</option>
                </select>
            </div>

            <div>
                <label>Средняя скорость, км/ч</label>
                <input id="speed_kmh" type="number" step="1" value="18">
            </div>
        </div>

        <br>
        <button class="button" onclick="createCourier()">Добавить курьера</button>
        <div id="courier-message" class="message"></div>
    </div>

    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Имя</th>
                <th>Смена</th>
                <th>Стартовые координаты</th>
                <th>Транспорт</th>
                <th>Скорость</th>
                <th>Максимум заказов</th>
                <th>Статус</th>
                <th>Действие</th>
            </tr>
        </thead>
        <tbody id="couriers-table">
            <tr><td colspan="9">Загрузка курьеров...</td></tr>
        </tbody>
    </table>

    <br>
    <div class="info-card">
        <h2>Смены, пропускная способность и заработок</h2>
        <p class="muted">
            Пропускная способность показывает, сколько заказов курьер может принять
            за смену с учетом продолжительности смены, средней скорости транспорта,
            расчетного расстояния между заказами и времени обслуживания клиента.
        </p>
    </div>

    <table>
        <thead>
            <tr>
                <th>Курьер</th>
                <th>Смена</th>
                <th>Транспорт</th>
                <th>Лимит</th>
                <th>Пропускная способность</th>
                <th>Назначено</th>
                <th>Остаток</th>
                <th>Маршрутов</th>
                <th>Пробег</th>
                <th>Заработок</th>
            </tr>
        </thead>
        <tbody id="shifts-table">
            <tr><td colspan="10">Загрузка смен...</td></tr>
        </tbody>
    </table>
</div>

<script>
    const speedByTransport = {{
        bike: 18,
        scooter: 22,
        car: 35,
        walk: 5
    }};

    const transportLabels = {{
        bike: 'Велосипед',
        scooter: 'Электросамокат',
        car: 'Автомобиль',
        walk: 'Пеший курьер'
    }};

    function setTransportSpeed() {{
        const type = document.getElementById('transport_type').value;
        document.getElementById('speed_kmh').value = speedByTransport[type] || 18;
    }}

    function loadCouriers() {{
        fetch('/couriers')
            .then(response => response.json())
            .then(couriers => {{
                const table = document.getElementById('couriers-table');

                if (couriers.length === 0) {{
                    table.innerHTML = '<tr><td colspan="9">Курьеры пока не добавлены</td></tr>';
                    return;
                }}

                table.innerHTML = '';

                couriers.forEach(courier => {{
                    const statusClass = courier.status === 'active'
                        ? 'status-active'
                        : 'status-inactive';
                    const transport = transportLabels[courier.transport_type] || courier.transport_type || 'Велосипед';

                    table.innerHTML += `
                        <tr>
                            <td>${{courier.id}}</td>
                            <td>${{courier.name}}</td>
                            <td>${{courier.shift_start}}<br>${{courier.shift_end}}</td>
                            <td>${{courier.start_latitude}}, ${{courier.start_longitude}}</td>
                            <td>${{transport}}</td>
                            <td>${{courier.speed_kmh || 18}} км/ч</td>
                            <td>${{courier.max_orders}}</td>
                            <td class="${{statusClass}}">${{courier.status}}</td>
                            <td>
                                <button class="button delete-button" onclick="deleteCourier(${{courier.id}})">Удалить</button>
                            </td>
                        </tr>
                    `;
                }});
            }})
            .catch(error => {{
                console.error(error);
                document.getElementById('couriers-table').innerHTML =
                    '<tr><td colspan="9">Ошибка загрузки курьеров</td></tr>';
            }});
    }}

    function loadCourierShifts() {{
        fetch('/courier-shifts')
            .then(response => response.json())
            .then(shifts => {{
                const table = document.getElementById('shifts-table');

                if (shifts.length === 0) {{
                    table.innerHTML = '<tr><td colspan="10">Смены пока не добавлены</td></tr>';
                    return;
                }}

                table.innerHTML = '';

                shifts.forEach(shift => {{
                    const transport = transportLabels[shift.transport_type] || shift.transport_type || 'Велосипед';

                    table.innerHTML += `
                        <tr>
                            <td>${{shift.courier_name}}</td>
                            <td>${{shift.shift_start}}<br>${{shift.shift_end}}</td>
                            <td>${{transport}}, ${{shift.speed_kmh || 18}} км/ч</td>
                            <td>${{shift.max_orders}}</td>
                            <td>${{shift.capacity_orders}}</td>
                            <td>${{shift.assigned_orders_count}}</td>
                            <td>${{shift.remaining_capacity_orders}}</td>
                            <td>${{shift.route_count}}</td>
                            <td>${{shift.total_distance_km}} км</td>
                            <td>${{shift.estimated_earnings_rub}} руб.</td>
                        </tr>
                    `;
                }});
            }})
            .catch(error => {{
                console.error(error);
                document.getElementById('shifts-table').innerHTML =
                    '<tr><td colspan="10">Ошибка загрузки смен</td></tr>';
            }});
    }}

    function createCourier() {{
        const message = document.getElementById('courier-message');

        const data = {{
            name: document.getElementById('name').value,
            shift_start: document.getElementById('shift_start').value,
            shift_end: document.getElementById('shift_end').value,
            start_latitude: parseFloat(document.getElementById('start_latitude').value),
            start_longitude: parseFloat(document.getElementById('start_longitude').value),
            max_orders: parseInt(document.getElementById('max_orders').value),
            transport_type: document.getElementById('transport_type').value,
            speed_kmh: parseFloat(document.getElementById('speed_kmh').value)
        }};

        fetch('/couriers', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify(data)
        }})
        .then(async response => {{
            if (!response.ok) {{
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Ошибка создания курьера');
            }}
            return response.json();
        }})
        .then(courier => {{
            message.className = 'message success';
            message.innerHTML = 'Курьер успешно добавлен: ' + courier.name;
            loadCouriers();
            loadCourierShifts();
        }})
        .catch(error => {{
            message.className = 'message error';
            message.innerHTML = error.message;
        }});
    }}

    function deleteCourier(courierId) {{
        if (!confirm('Удалить курьера? Его маршруты будут удалены, а заказы вернутся в статус new.')) {{
            return;
        }}

        fetch('/couriers/' + courierId, {{ method: 'DELETE' }})
            .then(async response => {{
                if (!response.ok) {{
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Ошибка удаления курьера');
                }}
                return response.json();
            }})
            .then(data => {{
                const message = document.getElementById('courier-message');
                message.className = 'message success';
                message.innerHTML = data.message;
                loadCouriers();
                loadCourierShifts();
            }})
            .catch(error => {{
                const message = document.getElementById('courier-message');
                message.className = 'message error';
                message.innerHTML = error.message;
            }});
    }}

    loadCouriers();
    loadCourierShifts();
</script>

</body>
</html>
    """


@router.get("/routes-page", response_class=HTMLResponse)
def routes_page():
    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Маршруты</title>
    {BASE_STYLE}
</head>
<body>

<header>
    <h1>Маршруты</h1>
    <p>Результаты жадного распределения заказов между штатными курьерами службы</p>
</header>

<div class="container">
    {NAVIGATION}

    <div class="info-card">
        <h2>Как строится маршрут</h2>
        <p class="muted">
            Используется жадная эвристика «ближайший допустимый курьер».
            Для каждого заказа система проверяет лимит заказов, временное окно,
            окончание смены и скорость транспорта. После этого выбирается ближайший
            курьер среди тех, кто действительно может выполнить доставку.
        </p>
    </div>

    <div class="top-buttons">
        <button class="button" onclick="runOptimization()">Построить маршруты</button>
        <a class="button" href="/docs">Swagger</a>
    </div>

    <div id="status"></div>
    <div id="routes-container">
        <div class="empty">Загрузка маршрутов...</div>
    </div>
</div>

<script>
    const transportLabels = {{
        bike: 'Велосипед',
        scooter: 'Электросамокат',
        car: 'Автомобиль',
        walk: 'Пеший курьер'
    }};

    function renderSummary(routes, unassignedOrders) {{
        const totalDistance = routes.reduce((sum, route) => sum + Number(route.total_distance_km || 0), 0);
        const totalTime = routes.reduce((sum, route) => sum + Number(route.total_time_min || 0), 0);
        const totalOrders = routes.reduce((sum, route) => sum + route.points.length, 0);
        const totalEarnings = routes.reduce((sum, route) => sum + Number(route.estimated_earnings_rub || 0), 0);

        return `
            <div class="info-card">
                <h2>Отчет оптимизации</h2>
                <div class="summary-grid">
                    <div class="metric"><b>Маршрутов:</b><br>${{routes.length}}</div>
                    <div class="metric"><b>Назначено заказов:</b><br>${{totalOrders}}</div>
                    <div class="metric"><b>Не назначено:</b><br>${{unassignedOrders.length}}</div>
                    <div class="metric"><b>Суммарное расстояние:</b><br>${{totalDistance.toFixed(2)}} км</div>
                    <div class="metric"><b>Расчетное время:</b><br>${{totalTime.toFixed(2)}} мин</div>
                    <div class="metric"><b>Расчетный заработок:</b><br>${{totalEarnings.toFixed(2)}} руб.</div>
                </div>
            </div>
        `;
    }}

    function renderRefusals(refusals) {{
        if (!refusals || refusals.length === 0) {{
            return '';
        }}

        const rows = refusals.map(item => `
            <tr>
                <td>${{item.order_number}}</td>
                <td>${{item.address}}</td>
                <td>${{item.time_window_start}}<br>${{item.time_window_end}}</td>
                <td class="error">${{item.status}}</td>
                <td>${{item.reason}}</td>
            </tr>
        `).join('');

        return `
            <div class="info-card">
                <h2>Отказы по временным окнам</h2>
                <p class="muted">
                    Заказы из этого списка не были назначены, потому что ни один активный
                    курьер не успевал выполнить их с учетом своего маршрута, смены и лимита.
                </p>
                <table>
                    <thead>
                        <tr>
                            <th>Заказ</th>
                            <th>Адрес</th>
                            <th>Временное окно</th>
                            <th>Статус</th>
                            <th>Причина</th>
                        </tr>
                    </thead>
                    <tbody>${{rows}}</tbody>
                </table>
            </div>
        `;
    }}

    function loadRoutes() {{
        Promise.all([
            fetch('/routes').then(response => response.json()),
            fetch('/refusals').then(response => response.json())
        ])
            .then(([routes, refusals]) => {{
                const container = document.getElementById('routes-container');

                if (routes.length === 0 && refusals.length === 0) {{
                    container.innerHTML = `
                        <div class="empty">
                            Маршруты пока не построены. Нажмите кнопку «Построить маршруты».
                        </div>
                    `;
                    return;
                }}

                container.innerHTML = renderSummary(routes, refusals);
                container.innerHTML += renderRefusals(refusals);

                routes.forEach(route => {{
                    let rows = '';
                    const transport = transportLabels[route.courier_transport_type] || route.courier_transport_type || 'Велосипед';

                    route.points.forEach(point => {{
                        rows += `
                            <tr>
                                <td>${{point.sequence_number}}</td>
                                <td>${{point.order_number}}</td>
                                <td>${{point.address}}</td>
                                <td>${{point.time_window_start}}<br>${{point.time_window_end}}</td>
                                <td>${{point.latitude}}, ${{point.longitude}}</td>
                                <td>${{point.segment_distance_km}} км<br>${{point.segment_time_min}} мин</td>
                                <td>${{point.arrival_time}}</td>
                                <td>${{point.departure_time}}</td>
                                <td>${{point.wait_time_min}} мин</td>
                                <td>${{point.window_status}}</td>
                            </tr>
                        `;
                    }});

                    container.innerHTML += `
                        <div class="route-card">
                            <h2>Маршрут №${{route.route_id}} — ${{route.courier_name}}</h2>

                            <div class="muted">
                                <b>ID курьера:</b> ${{route.courier_id}}<br>
                                <b>Транспорт:</b> ${{transport}}, ${{route.courier_speed_kmh || 18}} км/ч<br>
                                <b>Стартовые координаты:</b> ${{route.courier_start_latitude}}, ${{route.courier_start_longitude}}<br>
                                <b>Пропускная способность:</b> ${{route.courier_capacity_orders}} заказов за смену<br>
                                <b>Назначено:</b> ${{route.assigned_orders_count}} заказов<br>
                                <b>Остаток пропускной способности:</b> ${{route.remaining_capacity_orders}} заказов<br>
                                <b>Общее расстояние:</b> ${{route.total_distance_km}} км<br>
                                <b>Общее время:</b> ${{route.total_time_min}} мин<br>
                                <b>Расчетный заработок:</b> ${{route.estimated_earnings_rub}} руб.<br>
                                <b>Количество заказов:</b> ${{route.points.length}}
                            </div>

                            <br>
                            <table>
                                <thead>
                                    <tr>
                                        <th>№</th>
                                        <th>Заказ</th>
                                        <th>Адрес</th>
                                        <th>Временное окно</th>
                                        <th>Координаты</th>
                                        <th>Участок</th>
                                        <th>Прибытие</th>
                                        <th>Отбытие</th>
                                        <th>Ожидание</th>
                                        <th>Статус окна</th>
                                    </tr>
                                </thead>
                                <tbody>${{rows}}</tbody>
                            </table>
                        </div>
                    `;
                }});
            }})
            .catch(error => {{
                console.error(error);
                document.getElementById('routes-container').innerHTML =
                    '<div class="empty">Ошибка загрузки маршрутов</div>';
            }});
    }}

    function runOptimization() {{
        const status = document.getElementById('status');
        status.innerHTML = '<div class="empty">Выполняется оптимизация...</div>';

        fetch('/optimize', {{ method: 'POST' }})
            .then(response => response.json())
            .then(data => {{
                status.innerHTML = renderSummary(data.routes || [], data.unassigned_orders || []);

                if (data.unassigned_orders && data.unassigned_orders.length > 0) {{
                    status.innerHTML += renderRefusals(data.unassigned_orders);
                }}

                loadRoutes();
            }})
            .catch(error => {{
                console.error(error);
                status.innerHTML = '<div class="empty">Ошибка при выполнении оптимизации</div>';
            }});
    }}

    loadRoutes();
</script>

</body>
</html>
    """
