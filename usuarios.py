from src.conexion import conexion
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash


def crear_usuario(nombre, nombre_usuario, contrasena, rol):

    if rol not in ("administrador", "operador"):
        raise ValueError("Rol no válido")

    contrasena_segura = generate_password_hash(contrasena)

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO usuarios
                (nombre, nombre_usuario, contrasena, rol)
                VALUES (%s, %s, %s, %s)
                RETURNING id_usuario;
            """, (
                nombre,
                nombre_usuario,
                contrasena_segura,
                rol
            ))

            return cursor.fetchone()["id_usuario"]


def iniciar_sesion(nombre_usuario, contrasena):

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM usuarios
                WHERE nombre_usuario = %s;
            """, (nombre_usuario,))

            usuario = cursor.fetchone()


    if usuario is None:
        return None

    if not check_password_hash(usuario["contrasena"], contrasena):
        return None

    del usuario["contrasena"]

    return usuario



def consultar_usuarios():

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id_usuario, nombre, nombre_usuario, rol
                FROM usuarios
                ORDER BY id_usuario;
            """)

            return cursor.fetchall()
