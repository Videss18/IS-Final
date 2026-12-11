from src.conexion import conexion


def consultar_cajones():

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM cajones
                ORDER BY id_cajon;
            """)

            return cursor.fetchall()


def consultar_disponibles():

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM cajones
                WHERE estado = 'disponible'
                ORDER BY id_cajon;
            """)

            return cursor.fetchall()


def consultar_disponibilidad():

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (
                        WHERE estado = 'disponible'
                    ) AS disponibles,
                    COUNT(*) FILTER (
                        WHERE estado = 'ocupado'
                    ) AS ocupados,
                    COUNT(*) FILTER (
                        WHERE estado = 'fuera_servicio'
                    ) AS fuera_servicio
                FROM cajones;
            """)

            return cursor.fetchone()


def cambiar_estado_servicio(id_cajon, estado):

    if estado not in ("disponible", "fuera_servicio"):
        raise ValueError("Estado no válido")

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE cajones
                SET estado = %s
                WHERE id_cajon = %s
                AND estado != 'ocupado';
            """, (estado, id_cajon))

            return cursor.rowcount == 1
