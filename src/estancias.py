from src.conexion import conexion
from uuid import uuid4


def registrar_entrada(placa, tipo, id_cajon, id_operador):

    placa = placa.strip().upper()
    tipo = tipo.strip()

    if not placa or not tipo or len(placa) > 15 or len(tipo) > 30:
        raise ValueError("Datos del vehículo incompletos")

    with conexion() as conn:
        with conn.cursor() as cursor:

            # verificar turno abierto
            cursor.execute("""
                SELECT t.id_turno
                FROM turnos t
                JOIN usuarios u
                ON t.id_operador = u.id_usuario
                WHERE t.id_operador = %s
                AND t.estado = 'abierto'
                AND u.rol = 'operador'
                FOR UPDATE OF t;
            """, (id_operador,))

            turno = cursor.fetchone()

            if turno is None:
                raise ValueError("El operador no tiene un turno abierto")

            # verificar disponibilidad del cajon
            cursor.execute("""
                SELECT *
                FROM cajones
                WHERE id_cajon = %s
                AND estado = 'disponible'
                FOR UPDATE;
            """, (id_cajon,))

            if cursor.fetchone() is None:
                raise ValueError("Cajón no disponible")

            # obtener tarifa vigente
            cursor.execute("""
                SELECT id_tarifa
                FROM tarifas
                WHERE activa = TRUE
                ORDER BY id_tarifa DESC
                LIMIT 1;
            """)

            tarifa = cursor.fetchone()

            if tarifa is None:
                raise ValueError("No existe una tarifa activa")

            # registrar o recuperar vehiculo
            cursor.execute("""
                INSERT INTO vehiculos (placa, tipo)
                VALUES (%s, %s)
                ON CONFLICT (placa)
                DO UPDATE SET tipo = EXCLUDED.tipo
                RETURNING id_vehiculo;
            """, (placa, tipo))

            vehiculo = cursor.fetchone()

            # verificar que no tenga una estancia abierta
            cursor.execute("""
                SELECT id_estancia
                FROM estancias
                WHERE id_vehiculo = %s
                AND estado IN ('activa', 'pagada');
            """, (vehiculo["id_vehiculo"],))

            if cursor.fetchone() is not None:
                raise ValueError("El vehículo ya se encuentra registrado")

            # registrar estancia
            cursor.execute("""
                INSERT INTO estancias
                (id_vehiculo, id_cajon, id_tarifa, id_turno)
                VALUES (%s, %s, %s, %s)
                RETURNING id_estancia;
            """, (
                vehiculo["id_vehiculo"],
                id_cajon,
                tarifa["id_tarifa"],
                turno["id_turno"]
            ))

            estancia = cursor.fetchone()

            # ocupar cajon
            cursor.execute("""
                UPDATE cajones
                SET estado = 'ocupado'
                WHERE id_cajon = %s;
            """, (id_cajon,))

            # generar identificador del boleto
            id_boleto = str(uuid4())

            cursor.execute("""
                INSERT INTO boletos (id_boleto, id_estancia)
                VALUES (%s, %s);
            """, (
                id_boleto,
                estancia["id_estancia"]
            ))

            return {
                "id_estancia": estancia["id_estancia"],
                "id_boleto": id_boleto,
                "id_cajon": id_cajon
            }


def registrar_salida(id_estancia):

    with conexion() as conn:
        with conn.cursor() as cursor:

            # verificar estancia pagada
            cursor.execute("""
                SELECT *
                FROM estancias
                WHERE id_estancia = %s
                AND estado = 'pagada'
                FOR UPDATE;
            """, (id_estancia,))

            estancia = cursor.fetchone()

            if estancia is None:
                raise ValueError("La estancia no existe o no está pagada")

            # finalizar estancia
            cursor.execute("""
                UPDATE estancias
                SET fecha_salida = CURRENT_TIMESTAMP,
                    estado = 'finalizada'
                WHERE id_estancia = %s;
            """, (id_estancia,))

            # liberar cajon
            cursor.execute("""
                UPDATE cajones
                SET estado = 'disponible'
                WHERE id_cajon = %s
                AND estado = 'ocupado';
            """, (estancia["id_cajon"],))

            return True


def consultar_estancias():

    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    e.id_estancia,
                    v.placa,
                    v.tipo,
                    c.codigo AS cajon,
                    e.fecha_entrada,
                    e.fecha_salida,
                    e.estado,
                    b.id_boleto
                FROM estancias e
                JOIN vehiculos v
                    ON e.id_vehiculo = v.id_vehiculo
                JOIN cajones c
                    ON e.id_cajon = c.id_cajon
                JOIN boletos b
                    ON e.id_estancia = b.id_estancia
                ORDER BY e.fecha_entrada DESC;
            """)

            return cursor.fetchall()
