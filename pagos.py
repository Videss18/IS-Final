from decimal import Decimal, InvalidOperation
from src.conexion import conexion


def registrar_pago(id_estancia, monto, metodo_pago):
    """
    Registra el pago de una estancia y cambia su estado a 'pagada'.

    El monto se recibe desde la interfaz después de calcular la tarifa.
    Métodos permitidos: efectivo, tarjeta o transferencia.
    """
    metodos_validos = ("efectivo", "tarjeta", "transferencia")
    metodo_pago = str(metodo_pago).strip().lower()

    if metodo_pago not in metodos_validos:
        raise ValueError("Método de pago no válido")

    try:
        monto = Decimal(str(monto)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El monto debe ser un número válido")

    if monto <= 0:
        raise ValueError("El monto debe ser mayor que cero")

    with conexion() as conn:
        with conn.cursor() as cursor:
            # Bloquear la estancia para evitar cobrarla dos veces.
            cursor.execute("""
                SELECT id_estancia, estado
                FROM estancias
                WHERE id_estancia = %s
                FOR UPDATE;
            """, (id_estancia,))
            estancia = cursor.fetchone()

            if estancia is None:
                raise ValueError("La estancia no existe")

            if estancia["estado"] != "activa":
                raise ValueError("La estancia no está activa o ya fue pagada")

            # Registrar el pago.
            cursor.execute("""
                INSERT INTO pagos
                    (id_estancia, monto, metodo_pago, fecha_pago)
                VALUES
                    (%s, %s, %s, CURRENT_TIMESTAMP)
                RETURNING id_pago, fecha_pago;
            """, (id_estancia, monto, metodo_pago))
            pago = cursor.fetchone()

            # Marcar la estancia como pagada para permitir registrar la salida.
            cursor.execute("""
                UPDATE estancias
                SET estado = 'pagada'
                WHERE id_estancia = %s;
            """, (id_estancia,))

            return {
                "id_pago": pago["id_pago"],
                "id_estancia": id_estancia,
                "monto": str(monto),
                "metodo_pago": metodo_pago,
                "fecha_pago": pago["fecha_pago"],
                "estado": "pagada"
            }


def consultar_pagos():
    """Devuelve el historial de pagos registrados."""
    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.id_pago,
                    p.id_estancia,
                    v.placa,
                    p.monto,
                    p.metodo_pago,
                    p.fecha_pago
                FROM pagos p
                JOIN estancias e
                    ON p.id_estancia = e.id_estancia
                JOIN vehiculos v
                    ON e.id_vehiculo = v.id_vehiculo
                ORDER BY p.fecha_pago DESC;
            """)
            return cursor.fetchall()


def consultar_pago_estancia(id_estancia):
    """Consulta el pago asociado a una estancia específica."""
    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    id_pago,
                    id_estancia,
                    monto,
                    metodo_pago,
                    fecha_pago
                FROM pagos
                WHERE id_estancia = %s
                ORDER BY fecha_pago DESC
                LIMIT 1;
            """, (id_estancia,))
            return cursor.fetchone()


