import os
import getpass
import psycopg2
from contextlib import contextmanager
from psycopg2.extras import RealDictCursor


@contextmanager
def conexion():
    conn = psycopg2.connect(
        host = "localhost",
        port = 5432,
        database = "estacionamiento",
        user = os.getenv("DB_USER", getpass.getuser()),
        password = os.getenv("DB_PASSWORD", ""),
        cursor_factory = RealDictCursor
    )

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def probar_conexion():
    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT CURRENT_DATABASE();")
            resultado = cursor.fetchone()

            print("Conexión establecida")
            print(resultado)


if __name__ == "__main__":
    probar_conexion()
