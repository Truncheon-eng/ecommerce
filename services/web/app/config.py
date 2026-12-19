import os
from datetime import timedelta
from sqlalchemy.engine import URL

class Config:
   # TODO: при необходимости добавить MAX_CONTENT_LENGTH,
   # если буду реализовывать логику с загрузкой файлов
   SECRET_KEY = os.environ.get("SECRET_KEY", None)

   PERMANENT_SESSION_LIFETIME = timedelta(days=30)

   CATALOG_URL = os.environ.get(
       "CATALOG_URL", 
       "http://127.0.0.1:8081"
   )

   CART_URL = os.environ.get(
       "CART_URL",
       "http://127.0.0.1:8082"
   )

   ORDERS_URL = os.environ.get(
       "ORDERS_URL",
       "http://127.0.0.1:8083"
   )

   SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    )
