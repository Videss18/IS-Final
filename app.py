import streamlit as st
from src.conexion import conexion
from src.usuarios import iniciar_sesion
from src.cajones import consultar_cajones, consultar_disponibles, consultar_disponibilidad
from src.estancias import registrar_entrada, registrar_salida, consultar_estancias
from src.pagos import calcular_importe, registrar_pago

st.set_page_config(page_title='Estacionamiento | Equipo 3', layout='wide')
st.title('Sistema de Administración de Estacionamiento')
st.caption('Equipo 3 · Prototipo académico')


def consultar_turno(id_operador):
    with conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute('''SELECT id_turno FROM turnos WHERE id_operador = %s
                              AND estado = 'abierto';''', (id_operador,))
            return cursor.fetchone()


def ejecutar(funcion, *args):
    try:
        resultado = funcion(*args)
        st.session_state['aviso'] = f'Operación realizada: {resultado}'
        st.rerun()
    except ValueError as error:
        st.error(str(error))
    except Exception as error:
        st.error(f'No se pudo completar la operación: {error}')


if 'usuario' not in st.session_state:
    with st.form('login'):
        nombre = st.text_input('Usuario')
        clave = st.text_input('Contraseña', type='password')
        if st.form_submit_button('Iniciar sesión'):
            try:
                usuario = iniciar_sesion(nombre, clave)
                if usuario is None:
                    st.error('Credenciales incorrectas')
                else:
                    st.session_state['usuario'] = usuario
                    st.rerun()
            except Exception as error:
                st.error(f'No se pudo iniciar sesión: {error}')
    st.stop()

usuario = st.session_state['usuario']
id_operador = usuario['id_usuario']
st.sidebar.write(usuario['nombre'])
st.sidebar.caption(usuario['rol'])
if st.sidebar.button('Cerrar sesión'):
    st.session_state.clear()
    st.rerun()
if 'aviso' in st.session_state:
    st.success(st.session_state.pop('aviso'))

try:
    datos = consultar_disponibilidad()
    columnas = st.columns(4)
    for columna, titulo, campo in zip(columnas,
            ('Total', 'Disponibles', 'Ocupados', 'Fuera de servicio'),
            ('total', 'disponibles', 'ocupados', 'fuera_servicio')):
        columna.metric(titulo, datos[campo])
    st.dataframe(consultar_cajones(), use_container_width=True)
except Exception as error:
    st.error(f'Error al consultar la base de datos: {error}')
    st.stop()

if usuario['rol'] != 'operador':
    st.info('Vista administrativa básica. Configuración de tarifas, reportes y respaldos pendientes.')
    st.stop()

try:
    turno = consultar_turno(id_operador)
except Exception as error:
    st.error(str(error))
    st.stop()

if turno is None:
    st.warning('Debes abrir un turno antes de registrar entradas o pagos.')
    if st.button('Abrir turno'):
        try:
            # Integración con el módulo asignado al Scrum Master.
            from src.turnos import abrir_turno
            ejecutar(abrir_turno, id_operador)
        except ImportError:
            st.error('Falta integrar src/turnos.py con la función abrir_turno(id_operador).')
    st.stop()

st.sidebar.success(f"Turno abierto: {turno['id_turno']}")
entrada, pago, salida, historial = st.tabs(['Entrada', 'Pago', 'Salida', 'Estancias'])
try:
    estancias = consultar_estancias()
    disponibles = consultar_disponibles()
except Exception as error:
    st.error(str(error))
    st.stop()

with entrada:
    if not disponibles:
        st.warning('No hay cajones disponibles.')
    else:
        cajones = {f"{c['codigo']} (ID {c['id_cajon']})": c['id_cajon'] for c in disponibles}
        with st.form('entrada'):
            placa = st.text_input('Placa', max_chars=15)
            tipo = st.selectbox('Tipo de vehículo', ['Automóvil', 'Motocicleta', 'Camioneta'])
            cajon = st.selectbox('Cajón', list(cajones))
            if st.form_submit_button('Registrar entrada'):
                ejecutar(registrar_entrada, placa, tipo, cajones[cajon], id_operador)

with pago:
    activas = {f"{e['placa']} | Estancia {e['id_estancia']}": e['id_estancia']
               for e in estancias if e['estado'] == 'activa'}
    if not activas:
        st.info('No hay estancias pendientes de pago.')
    else:
        seleccion = st.selectbox('Estancia activa', list(activas), key='pago_estancia')
        id_estancia = activas[seleccion]
        try:
            total = calcular_importe(id_estancia)
            st.metric('Importe calculado', f'${total:.2f} MXN')
            medio = st.selectbox('Medio de pago', ['efectivo', 'tarjeta'])
            if st.button('Confirmar pago presencial'):
                ejecutar(registrar_pago, id_estancia, total, medio, id_operador)
        except Exception as error:
            st.error(str(error))

with salida:
    pagadas = {f"{e['placa']} | Estancia {e['id_estancia']}": e['id_estancia']
               for e in estancias if e['estado'] == 'pagada'}
    if not pagadas:
        st.info('No hay estancias pagadas listas para salir.')
    else:
        seleccion = st.selectbox('Estancia pagada', list(pagadas), key='salida_estancia')
        if st.button('Registrar salida'):
            ejecutar(registrar_salida, pagadas[seleccion])

with historial:
    st.dataframe(estancias, use_container_width=True)
    st.caption('El UUID del boleto se genera al registrar la entrada. Consulta móvil mediante QR pendiente.')
