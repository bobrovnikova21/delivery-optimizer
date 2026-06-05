from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from sqlalchemy import text

from .database import Base, engine
from . import models

from app import orders
from app import couriers
from app import optimization
from app import map_page
from app import pages


app = FastAPI(title="Оптимизатор доставки")

Base.metadata.create_all(bind=engine)


def ensure_sqlite_columns():
    with engine.begin() as connection:
        courier_columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(couriers)"))
        }

        if "transport_type" not in courier_columns:
            connection.execute(
                text("ALTER TABLE couriers ADD COLUMN transport_type VARCHAR DEFAULT 'bike'")
            )

        if "speed_kmh" not in courier_columns:
            connection.execute(
                text("ALTER TABLE couriers ADD COLUMN speed_kmh FLOAT DEFAULT 18")
            )

        connection.execute(
            text("UPDATE couriers SET transport_type = 'bike' WHERE transport_type IS NULL")
        )
        connection.execute(
            text("UPDATE couriers SET speed_kmh = 18 WHERE speed_kmh IS NULL")
        )


ensure_sqlite_columns()

app.include_router(orders.router)
app.include_router(couriers.router)
app.include_router(optimization.router)
app.include_router(map_page.router)
app.include_router(pages.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def root():
    return """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Оптимизатор доставки</title>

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
            padding: 30px;
            text-align: center;
        }

        header h1 {
            margin: 0;
            font-size: 32px;
        }

        header p {
            margin-top: 10px;
            font-size: 16px;
        }

        .container {
            max-width: 1150px;
            margin: 40px auto;
            padding: 0 20px;
        }

        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 20px;
        }

        .profile {
            background: white;
            border-left: 6px solid #1f4e79;
            border-radius: 10px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
            line-height: 1.6;
            margin-bottom: 25px;
            padding: 18px 22px;
        }

        .profile h2 {
            color: #1f4e79;
            margin: 0 0 8px 0;
        }

        .profile ul {
            margin: 8px 0 0 18px;
            padding: 0;
        }

        .profile li {
            margin-bottom: 6px;
        }

        .card {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.12);
            text-align: center;
        }

        .card h2 {
            margin-top: 0;
            color: #1f4e79;
        }

        .card p {
            font-size: 14px;
            color: #555;
            min-height: 45px;
        }

        .button {
            display: inline-block;
            margin-top: 12px;
            padding: 12px 18px;
            background: #1f4e79;
            color: white;
            text-decoration: none;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            font-size: 15px;
        }

        .button:hover {
            background: #163955;
        }

        .status {
            margin-top: 30px;
            padding: 18px;
            background: white;
            border-radius: 10px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
            display: none;
        }

        footer {
            margin-top: 50px;
            text-align: center;
            color: #777;
            font-size: 14px;
        }
    </style>
</head>
<body>

<header>
    <h1>Оптимизатор доставки</h1>
    <p>Распределение заказов и построение маршрутов курьеров с учётом временных окон</p>
</header>

<div class="container">

    <section class="profile">
        <h2>Профиль службы доставки</h2>
        <p>
            Система рассчитана на небольшую курьерскую службу при интернет-магазине.
            Доставляются компактные заказы до 5 кг: небольшие посылки, товары для дома
            и аптечные товары без специальных температурных условий.
        </p>
        <p>
            Курьеры прикреплены к компании и работают по сменам. При расчете учитываются
            стартовая точка, временные окна заказов, лимит нагрузки и тип транспорта:
            велосипед, электросамокат или автомобиль.
        </p>
        <p>
            Алгоритм: жадная эвристика «ближайший допустимый курьер». Сначала проверяются
            ограничения по времени, смене и лимиту заказов, затем выбирается ближайший
            подходящий исполнитель.
        </p>
    </section>

    <div class="cards">

        <div class="card">
            <h2>Заказы</h2>
            <p>Просмотр списка заказов и создание новых заказов.</p>
            <a class="button" href="/orders-page">Открыть заказы</a>
        </div>

        <div class="card">
            <h2>Курьеры</h2>
            <p>Штатные курьеры компании, смены, стартовые координаты и транспорт.</p>
            <a class="button" href="/couriers-page">Открыть курьеров</a>
        </div>

        <div class="card">
            <h2>Оптимизация</h2>
            <p>Запуск жадного алгоритма с учетом окон доставки, смен и скорости транспорта.</p>
            <button class="button" onclick="runOptimization()">Построить маршруты</button>
        </div>

        <div class="card">
            <h2>Маршруты</h2>
            <p>Просмотр построенных маршрутов и последовательности заказов.</p>
            <a class="button" href="/routes-page">Открыть маршруты</a>
        </div>

        <div class="card">
            <h2>Карта</h2>
            <p>Визуализация маршрутов по дорожной сети и движения курьеров.</p>
            <a class="button" href="/map">Открыть карту</a>
        </div>

    </div>

    <div id="status" class="status"></div>

    <footer>
        ВКР: программное средство оптимизации распределения заказов и построения маршрутов
    </footer>

</div>

<script>
    function runOptimization() {
        const statusBlock = document.getElementById("status");
        statusBlock.style.display = "block";
        statusBlock.innerHTML = "Выполняется оптимизация...";

        fetch("/optimize", {
            method: "POST"
        })
        .then(response => response.json())
        .then(data => {
            statusBlock.innerHTML = `
                <h3>Оптимизация выполнена</h3>
                <p><b>Сообщение:</b> ${data.message}</p>
                <p><b>Количество маршрутов:</b> ${data.routes ? data.routes.length : 0}</p>
                <p><b>Неназначенные заказы:</b> ${data.unassigned_orders ? data.unassigned_orders.length : 0}</p>
                <a class="button" href="/routes-page">Посмотреть маршруты</a>
                <a class="button" href="/map">Посмотреть карту</a>
            `;
        })
        .catch(error => {
            statusBlock.innerHTML = "Ошибка при выполнении оптимизации";
            console.error(error);
        });
    }
</script>

</body>
</html>
    """
