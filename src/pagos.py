from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from src.conexion import conexion


def _importe(fecha_entrada, fecha_cobro, precio_hora, maximo_diario):
    # Prototipo: se cobra por hora iniciada, con tope por bloque de 24 horas.
    segundos = max(0, (fecha_cobro - fecha_entrada).total_seconds())
    horas = max(1, int(-(-segundos // 3600)))
    dias, restantes = divmod(horas, 24)
    precio = Decimal(str(precio_hora))
    if maximo_diario is None:
        total = horas * precio
    else:
        tope = Decimal(str(maximo_diario))
        total = dias * min(24 * precio, tope) + min(restantes * precio, tope)
    return total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _obtener_estancia(cursor, id_estancia, bloquear=False):
    consulta = '''
        SELECT e.id_estancia, e.estado, e.fecha_entrada, e.id_turno,
               t.precio_hora, t.maximo_diario,
               CURRENT_TIMESTAMP AS fecha_cobro
        FROM estancias e
        JOIN tarifas t ON e.id_tarifa = t.id_tarifa
        WHERE e.id_estancia = %s
    '''
    if bloquear:
        consulta += ' FOR UPDATE OF e'
    cursor.execute(consulta, (id_estancia,))
    estancia = cursor.fetchone()
    if estancia is None or estancia['estado'] != 'activa':
        raise ValueError('La estancia no existe o no está activa')
    return estancia


def calcular_importe(id_estancia):
    with conexion() as conn:
        with conn.cursor() as cursor:
            e = _obtener_estancia(cursor, id_estancia)
            return _importe(e['fecha_entrada'], e['fecha_cobro'],
                            e['precio_hora'], e['maximo_diario'])


def registrar_pago(id_estancia, monto, medio_pago, id_operador=None):
    medio_pago = medio_pago.strip().lower()
    if medio_pago not in ('efectivo', 'tarjeta'):
        raise ValueError('Medio de pago no válido')
    try:
        monto = Decimal(str(monto))
        if not monto.is_finite() or monto <= 0 or monto != monto.quantize(Decimal('0.01')):
            raise ValueError('Monto no válido')
    except (InvalidOperation, TypeError):
        raise ValueError('Monto no válido') from None

    with conexion() as conn:
        with conn.cursor() as cursor:
            # El pago se atribuye al turno del operador que lo recibe.
            # Si no se proporciona operador, se utiliza el operador de entrada.
            if id_operador is None:
                cursor.execute('''
                    SELECT t.id_operador FROM estancias e
                    JOIN turnos t ON e.id_turno = t.id_turno
                    WHERE e.id_estancia = %s;
                ''', (id_estancia,))
                fila = cursor.fetchone()
                if fila is None:
                    raise ValueError('La estancia no existe')
                id_operador = fila['id_operador']
            cursor.execute('''
                SELECT t.id_turno FROM turnos t
                JOIN usuarios u ON t.id_operador = u.id_usuario
                WHERE t.id_operador = %s AND t.estado = 'abierto'
                AND u.rol = 'operador' FOR UPDATE OF t;
            ''', (id_operador,))
            turno = cursor.fetchone()
            if turno is None:
                raise ValueError('El operador no tiene un turno abierto')

            e = _obtener_estancia(cursor, id_estancia, bloquear=True)
            total = _importe(e['fecha_entrada'], e['fecha_cobro'],
                             e['precio_hora'], e['maximo_diario'])
            if monto != total:
                raise ValueError(f'El monto debe coincidir con el importe: ${total}')
            cursor.execute('''
                INSERT INTO pagos (id_estancia, id_turno, monto, medio_pago, fecha_pago)
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                RETURNING id_pago;
            ''', (id_estancia, turno['id_turno'], monto, medio_pago))
            id_pago = cursor.fetchone()['id_pago']
            cursor.execute('''
                UPDATE estancias SET estado = 'pagada' WHERE id_estancia = %s;
            ''', (id_estancia,))
            return id_pago
