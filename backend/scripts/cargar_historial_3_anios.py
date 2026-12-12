"""Carga un historial simulado de 3 anios de uso de la biblioteca.

Genera, con fechas repartidas entre hace 3 anios y hoy: usuarios (personal y
estudiantes que se inscriben por cohortes), categorias, autores, materiales con
varios ejemplares, miles de prestamos con su ciclo completo (solicitud, aprobacion,
entrega y devolucion), devoluciones con retraso o danos, multas (reposiciones y
suspensiones), y la bitacora de todo eso. Respeta el calendario escolar: mas
movimiento de marzo a junio y de agosto a noviembre, casi nada en diciembre y
enero, y nada los domingos.

Tambien deja, como hoy, algunos prestamos en curso: pendientes, una reserva
aprobada, entregados a tiempo y vencidos, y multas vigentes.

Los datos son inventados (correos `@estudiantes.demo`, documentos que empiezan en
9): sirven para probar, medir rendimiento y sacar capturas del manual.

La carga es repetible con el mismo resultado (`--semilla`). Se niega a correr si la
base ya tiene prestamos, salvo con `--forzar`. La base destino es la que indique
`BASE_DATOS_URL` (o el `.env`).

Uso (desde la carpeta backend):
    python scripts/cargar_historial_3_anios.py
    python scripts/cargar_historial_3_anios.py --estudiantes 300 --prestamos 4000
    python scripts/cargar_historial_3_anios.py --si          # sin pedir confirmacion

Todos los usuarios inventados tienen la contrasena indicada en --clave
(por defecto `Demo-2026`).
"""
import argparse
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.core import reloj  # noqa: E402
from app.core.config import configuracion  # noqa: E402
from app.core.database import Base, SesionLocal, engine  # noqa: E402
from app.core.seguridad import hashear_contrasena  # noqa: E402
from app.core.texto_busqueda import normalizar  # noqa: E402
from app.modelos import (  # noqa: E402
    Autor,
    BitacoraAccion,
    Categoria,
    Devolucion,
    Material,
    MaterialAutor,
    Multa,
    PrestamoCabecera,
    PrestamoDetalle,
    Usuario,
)
from app.servicios.autores.busqueda_material import construir_texto  # noqa: E402
from app.servicios.prestamos import devolucion_servicio, material_estado_servicio  # noqa: E402

CATEGORIAS = [
    ("Literatura", "Novelas, cuentos y poesia", 168),
    ("Ciencias", "Fisica, quimica y biologia", 168),
    ("Matematicas", "Algebra, geometria y calculo", 168),
    ("Informatica", "Programacion, redes y bases de datos", 168),
    ("Historia", "Historia del Paraguay y universal", 168),
    ("Revistas", "Publicaciones periodicas", 72),
    ("Audiovisual", "Proyectores, parlantes y camaras", 4),
    ("Computo", "Laptops y tablets", 8),
]

AUTORES = [
    "Gabriel Garcia Marquez", "Jorge Luis Borges", "Julio Cortazar", "Miguel de Cervantes",
    "Augusto Roa Bastos", "Juan Rulfo", "Mario Vargas Llosa", "Isabel Allende",
    "Pablo Neruda", "Octavio Paz", "Eduardo Galeano", "Mario Benedetti", "Ernesto Sabato",
    "Carlos Fuentes", "Gabriela Mistral", "Horacio Quiroga", "Josefina Pla", "Carlos Martinez Gamba",
    "Stephen Hawking", "Carl Sagan", "Richard Feynman", "Isaac Asimov", "Neil deGrasse Tyson",
    "Aurelio Baldor", "Paul Halmos", "Michael Spivak", "Gilbert Strang", "Serge Lang",
    "Robert C. Martin", "Ian Sommerville", "Andrew Tanenbaum", "Abraham Silberschatz",
    "Thomas H. Cormen", "Martin Fowler", "Eric Evans", "Erich Gamma", "Brian Kernighan",
    "Donald Knuth", "Linus Torvalds", "Bjarne Stroustrup", "Guido van Rossum",
    "Yuval Noah Harari", "Eric Hobsbawm", "Howard Zinn", "Eduardo Galeano", "Barbara Tuchman",
    "Mario Halley Mora", "Gabriel Casaccia", "Hugo Rodriguez-Alcala", "Elvio Romero",
    "Anibal Bonetti", "Rafael Barrett", "Adolfo Bioy Casares", "Silvina Ocampo",
    "Ray Bradbury", "George Orwell", "Franz Kafka", "Albert Camus", "Antoine de Saint-Exupery",
]

PALABRAS_TITULO = {
    "Literatura": ["La sombra de", "El camino a", "Cuentos de", "Memorias de", "La ciudad de", "El silencio de"],
    "Ciencias": ["Introduccion a la", "Fundamentos de", "Principios de", "Conceptos de", "Una historia de la"],
    "Matematicas": ["Calculo de", "Algebra de", "Problemas de", "Geometria de", "Fundamentos de"],
    "Informatica": ["Programacion en", "Arquitectura de", "Patrones de", "Introduccion a", "Sistemas de"],
    "Historia": ["Historia de", "Crónica de", "La guerra de", "Orígenes de", "Ensayos sobre"],
}
TEMAS = [
    "la luz", "los numeros", "la memoria", "el rio", "la selva", "los datos", "la red", "el tiempo",
    "la energia", "los mapas", "el lenguaje", "las ideas", "la materia", "el viento", "los metodos",
    "la frontera", "el suelo", "las maquinas", "la palabra", "el agua", "la estructura", "el cambio",
]
EDITORIALES = ["Alfaguara", "Sudamericana", "Planeta", "Pearson", "McGraw-Hill", "Anaya", "Ediciones B",
               "Intercontinental", "Arandura", "Servilibro", "Fondo de Cultura Economica", "Cengage"]
NOMBRES = ["Ana", "Luis", "Maria", "Carlos", "Lucia", "Diego", "Sofia", "Mateo", "Valentina", "Joaquin",
           "Camila", "Santiago", "Paula", "Nicolas", "Daniela", "Andres", "Fabiana", "Rodrigo", "Noelia",
           "Gustavo", "Romina", "Marcelo", "Celeste", "Facundo", "Viviana", "Cesar", "Liliana", "Ramon",
           "Karina", "Hugo", "Mirta", "Oscar", "Rosana", "Sergio", "Tamara", "Ivan", "Estela", "Raul"]
APELLIDOS = ["Gonzalez", "Benitez", "Martinez", "Lopez", "Gimenez", "Duarte", "Villalba", "Acosta",
             "Ortiz", "Caballero", "Ramirez", "Fernandez", "Servin", "Rojas", "Aquino", "Cabrera",
             "Romero", "Ayala", "Britez", "Vera", "Sanchez", "Torres", "Amarilla", "Franco", "Riveros",
             "Cardozo", "Medina", "Barrios", "Insfran", "Ojeda", "Espinola", "Paredes", "Escobar"]

EQUIPOS = [
    ("Proyector Epson PowerLite", "proyector", "Audiovisual", "Epson", "X49", 450, "Cable HDMI, control remoto, maletin", 3),
    ("Proyector BenQ", "proyector", "Audiovisual", "BenQ", "MS550", 380, "Cable VGA y HDMI", 2),
    ("Parlante portatil JBL", "parlante", "Audiovisual", "JBL", "Charge 5", 150, "Cable de carga", 2),
    ("Camara Canon", "camara", "Audiovisual", "Canon", "T7", 520, "Bateria, cargador, tarjeta", 1),
    ("Laptop Lenovo", "laptop", "Computo", "Lenovo", "ThinkPad E14", 700, "Cargador y mouse", 6),
    ("Tablet Samsung", "tablet", "Computo", "Samsung", "Tab A8", 250, "Cargador y funda", 4),
    ("Alargador de 5 tomas", "alargador", "Audiovisual", "Steren", "AL-5", 15, None, 4),
]

# Probabilidad relativa de que alguien pida un material segun el mes (calendario escolar de Paraguay).
PESO_MES = {1: 0.15, 2: 0.4, 3: 1.2, 4: 1.3, 5: 1.3, 6: 1.1, 7: 0.5, 8: 1.2, 9: 1.3, 10: 1.3, 11: 1.0, 12: 0.25}


def hora_local_a_utc(dia: date, hora: int, minuto: int) -> datetime:
    """Una hora de pared de Paraguay (UTC-3) como instante UTC sin zona."""
    return datetime(dia.year, dia.month, dia.day, hora, minuto) + timedelta(hours=3)


class Generador:
    def __init__(self, db, semilla: int, hoy: datetime) -> None:
        self.db = db
        self.az = random.Random(semilla)
        self.hoy = hoy  # instante "ahora" (UTC)
        self.inicio = hoy - timedelta(days=365 * 3)
        self.ahora_real = reloj.ahora_utc()
        self.bitacora: list[BitacoraAccion] = []
        self.personal: list[Usuario] = []
        self.estudiantes: list[tuple[Usuario, datetime]] = []  # (usuario, desde cuando existe)
        self.materiales: list[Material] = []
        self.unidades_ocupadas: dict = defaultdict(list)  # material_id -> [(entrega, devolucion)]
        self.estadisticas: dict[str, int] = defaultdict(int)

    # --- registros comunes ------------------------------------------------------------

    def _sello(self, fila, creado: datetime) -> None:
        """Fecha de creacion historica; la de actualizacion es ahora para que la sincronizacion la envie."""
        fila.fecha_creacion = creado
        fila.fecha_actualizacion = self.ahora_real

    def _registrar(self, usuario, accion, tabla, registro_id, cuando, detalles=None, ip=None) -> None:
        self.bitacora.append(
            BitacoraAccion(
                usuario_id=usuario.id if usuario else None,
                accion=accion,
                tabla_afectada=tabla,
                registro_id=registro_id,
                detalles=detalles,
                ip_address=ip,
                user_agent="Demo",
                fecha_accion=cuando,
            )
        )

    # --- catalogo y personas ----------------------------------------------------------

    def crear_categorias(self) -> dict:
        categorias = {}
        for nombre, descripcion, plazo in CATEGORIAS:
            existente = self.db.execute(select(Categoria).where(Categoria.nombre == nombre)).scalars().first()
            if existente:
                categorias[nombre] = existente
                continue
            c = Categoria(nombre=nombre, descripcion=descripcion, plazo_prestamo_horas=plazo)
            self._sello(c, self.inicio)
            self.db.add(c)
            categorias[nombre] = c
        self.db.flush()
        return categorias

    def crear_personal(self, clave_hash: str) -> None:
        for username, nombre, apellido, rol, doc in [
            ("bibliotecaria.demo", "Rosa", "Benitez", "bibliotecario", "9000001"),
            ("bibliotecario.demo", "Pedro", "Villalba", "bibliotecario", "9000002"),
        ]:
            u = self.db.execute(select(Usuario).where(Usuario.username == username)).scalars().first()
            if u is None:
                u = Usuario(
                    username=username, correo_electronico=f"{username}@estudiantes.demo",
                    contrasena_hash=clave_hash, numero_documento=doc, nombre=nombre, apellido=apellido,
                    rol=rol, activo=True,
                )
                self._sello(u, self.inicio)
                self.db.add(u)
            self.personal.append(u)
        admin = self.db.execute(select(Usuario).where(Usuario.rol == "admin")).scalars().first()
        if admin is not None:
            self.personal.append(admin)
        self.db.flush()

    def crear_estudiantes(self, cantidad: int, clave_hash: str) -> None:
        """Los estudiantes se inscriben por cohortes: la mayoria en marzo de cada anio."""
        usados = set()
        for i in range(cantidad):
            nombre = self.az.choice(NOMBRES)
            apellido = f"{self.az.choice(APELLIDOS)} {self.az.choice(APELLIDOS)}"
            username = f"{normalizar(nombre)}.{normalizar(apellido).split(' ')[0]}{i + 1}"
            while username in usados:
                username += "x"
            usados.add(username)
            anio_cohorte = self.az.choice([0, 0, 1, 1, 2])
            marzo = datetime(self.inicio.year + anio_cohorte, 3, 1)
            alta = max(self.inicio, marzo + timedelta(days=self.az.randint(0, 40)))
            if alta > self.hoy:
                alta = self.hoy - timedelta(days=self.az.randint(5, 60))
            activo = self.az.random() > 0.04
            u = Usuario(
                username=username, correo_electronico=f"{username}@estudiantes.demo",
                contrasena_hash=clave_hash, numero_documento=str(9100000 + i),
                nombre=nombre, apellido=apellido, rol="estudiante",
                telefono=f"09{self.az.randint(61, 99)}{self.az.randint(100000, 999999)}",
                activo=activo,
            )
            self._sello(u, alta)
            self.db.add(u)
            self.estudiantes.append((u, alta))
        self.db.flush()

    def crear_materiales(self, categorias: dict, cantidad_libros: int) -> None:
        autores = {}
        for nombre in dict.fromkeys(AUTORES):
            a = Autor(nombre=nombre, nombre_normalizado=normalizar(nombre))
            self._sello(a, self.inicio)
            self.db.add(a)
            autores[nombre] = a
        self.db.flush()
        nombres_autores = list(autores)

        for i in range(cantidad_libros):
            categoria = self.az.choice(["Literatura", "Literatura", "Ciencias", "Matematicas", "Informatica", "Informatica", "Historia"])
            titulo = f"{self.az.choice(PALABRAS_TITULO[categoria])} {self.az.choice(TEMAS)}"
            if self.az.random() < 0.3:
                titulo += f" {self.az.choice(['I', 'II', 'III', 'volumen 2', 'edicion revisada'])}"
            m = Material(
                codigo=f"LIB-{i + 1:04d}", titulo=titulo[:255], tipo_material="libro", estado="disponible",
                descripcion=f"Material de {categoria.lower()} de la coleccion general.",
                isbn=f"978-{self.az.randint(1000000000, 9999999999)}"[:20],
                editorial=self.az.choice(EDITORIALES), anio_publicacion=self.az.randint(1975, 2025),
                numero_paginas=self.az.randint(80, 900), ubicacion=f"Estante {self.az.choice('ABCDEFGH')}{self.az.randint(1, 6)}",
                condicion=self.az.choice(["nuevo", "bueno", "bueno", "bueno", "regular"]),
                valor_referencial=self.az.choice([60, 80, 100, 120, 150, 200]),
                es_prestable=self.az.random() > 0.04, categoria_id=categorias[categoria].id,
                cantidad_total=self.az.choice([1, 1, 1, 2, 2, 3, 4, 5]),
            )
            self._sello(m, self.inicio + timedelta(days=self.az.randint(0, 20)))
            self.db.add(m)
            self.db.flush()
            for orden, nombre in enumerate(self.az.sample(nombres_autores, self.az.choice([1, 1, 1, 2]))):
                vinculo = MaterialAutor(material_id=m.id, autor_id=autores[nombre].id, orden=orden)
                self._sello(vinculo, m.fecha_creacion)
                self.db.add(vinculo)
            self.db.flush()
            self.db.refresh(m)
            m.autor = ", ".join(a.nombre for a in m.autores)[:255]
            m.texto_busqueda = construir_texto(m)
            self.materiales.append(m)

        for i in range(24):
            m = Material(
                codigo=f"REV-{i + 1:03d}", titulo=f"Revista {self.az.choice(['Ciencia Hoy', 'Mundo Digital', 'Cultura Paraguaya', 'Educacion Actual'])} nro. {i + 1}",
                tipo_material="revista", estado="disponible", editorial="Publicaciones del Sur",
                anio_publicacion=self.az.randint(2018, 2026), ubicacion="Hemeroteca", condicion="bueno",
                es_prestable=True, categoria_id=categorias["Revistas"].id, cantidad_total=self.az.choice([1, 2]),
            )
            self._sello(m, self.inicio + timedelta(days=self.az.randint(0, 800)))
            m.texto_busqueda = construir_texto(m)
            self.db.add(m)
            self.materiales.append(m)

        contador = 0
        for titulo, tipo, categoria, marca, modelo, valor, accesorios, unidades in EQUIPOS:
            contador += 1
            m = Material(
                codigo=f"EQ-{contador:03d}", titulo=titulo, tipo_material=tipo, estado="disponible",
                marca=marca, modelo=modelo, numero_serie=f"{marca[:2].upper()}-{self.az.randint(1000, 9999)}",
                ubicacion="Sala de equipos", accesorios=accesorios, condicion="bueno",
                valor_referencial=valor, es_prestable=True, categoria_id=categorias[categoria].id,
                cantidad_total=unidades,
            )
            self._sello(m, self.inicio)
            m.texto_busqueda = construir_texto(m)
            self.db.add(m)
            self.materiales.append(m)
        self.db.flush()

    # --- prestamos --------------------------------------------------------------------

    def _dia_habil(self, inicio: datetime, fin: datetime) -> date | None:
        """Un dia al azar entre dos fechas, mas probable en temporada escolar y nunca domingo."""
        dias = (fin.date() - inicio.date()).days
        if dias < 1:
            return None
        for _ in range(60):
            dia = inicio.date() + timedelta(days=self.az.randint(0, dias))
            if dia.weekday() == 6:
                continue
            if self.az.random() < PESO_MES[dia.month] / 1.3:
                return dia
        return None

    def _estudiante_en(self, cuando: datetime):
        elegibles = [(u, a) for u, a in self.estudiantes if a <= cuando and u.activo]
        return self.az.choice(elegibles)[0] if elegibles else None

    def _unidad_libre(self, material: Material, entrega: datetime, devolucion: datetime) -> bool:
        solapadas = sum(1 for e, d in self.unidades_ocupadas[material.id] if e < devolucion and entrega < d)
        return solapadas < material.cantidad_total

    def _plazo(self, material: Material, categorias_por_id: dict) -> timedelta:
        horas = material.plazo_prestamo_horas or categorias_por_id[material.categoria_id].plazo_prestamo_horas or 168
        return timedelta(hours=horas)

    def crear_prestamos(self, cantidad: int, categorias_por_id: dict) -> None:
        # Se llenan primero los materiales mas populares (distribucion sesgada).
        pesos = [1.0 / (1 + i * 0.04) for i in range(len(self.materiales))]
        prestables = [m for m in self.materiales if m.es_prestable]
        pesos = pesos[: len(prestables)]
        limite = 3
        ocupado_hasta: dict = {}  # usuario -> hasta cuando tiene un prestamo abierto
        self.bloqueado_hasta: dict = {}  # usuario -> hasta cuando una multa le impide pedir
        # Los prestamos recientes (ultimos 45 dias) se generan aparte, con estados "vivos".
        fin_historico = self.hoy - timedelta(days=45)

        # Se generan los momentos de solicitud y se recorren en orden: asi cada persona
        # tiene un solo prestamo abierto a la vez y las multas pesan sobre lo que sigue.
        momentos = []
        while len(momentos) < cantidad:
            dia = self._dia_habil(self.inicio + timedelta(days=30), fin_historico)
            if dia is not None:
                momentos.append(hora_local_a_utc(dia, self.az.randint(8, 20), self.az.randint(0, 59)))
        momentos.sort()

        creados = 0
        for solicitado in momentos:
            estudiante = None
            for _ in range(12):
                candidato = self._estudiante_en(solicitado)
                if candidato is None:
                    break
                if ocupado_hasta.get(candidato.id, solicitado) > solicitado:
                    continue
                if self.bloqueado_hasta.get(candidato.id, solicitado) > solicitado:
                    continue
                estudiante = candidato
                break
            if estudiante is None:
                continue

            cuantos = min(limite, self.az.choice([1, 1, 1, 1, 2, 2, 3]))
            elegidos = []
            for m in self.az.choices(prestables, weights=pesos, k=cuantos * 3):
                if m not in elegidos:
                    elegidos.append(m)
                if len(elegidos) == cuantos:
                    break

            azar = self.az.random()
            if azar < 0.035:
                self._prestamo_sin_entrega(estudiante, elegidos, solicitado, "rechazado")
                creados += 1
                continue
            if azar < 0.065:
                self._prestamo_sin_entrega(estudiante, elegidos, solicitado, "cancelado")
                creados += 1
                continue

            aprobado = solicitado + timedelta(minutes=self.az.randint(10, 600))
            entrega = aprobado + timedelta(hours=self.az.randint(1, 20))
            if entrega.weekday() == 6:
                entrega += timedelta(days=1)
            plazos = {m.id: self._plazo(m, categorias_por_id) for m in elegidos}
            # Cuando devuelve: casi siempre a tiempo, a veces tarde.
            tarde = self.az.random() < 0.13
            fecha_limite = {m.id: entrega + plazos[m.id] for m in elegidos}
            maximo = max(fecha_limite.values())
            if tarde:
                devolucion = maximo + timedelta(days=self.az.choice([1, 1, 2, 3, 4, 6, 9, 14, 21]), hours=self.az.randint(0, 8))
            else:
                devolucion = maximo - timedelta(hours=self.az.randint(0, int(plazos[elegidos[0].id].total_seconds() // 3600) // 2 + 1))
                devolucion = max(devolucion, entrega + timedelta(hours=1))
            if devolucion >= fin_historico:
                continue
            if devolucion >= (self.hoy - timedelta(days=1)):
                continue
            if not all(self._unidad_libre(m, entrega, devolucion) for m in elegidos):
                continue

            personal = self.az.choice(self.personal)
            self._prestamo_completo(
                estudiante, elegidos, solicitado, aprobado, entrega, devolucion, fecha_limite,
                personal, None,
            )
            ocupado_hasta[estudiante.id] = devolucion
            creados += 1
        self.estadisticas["prestamos_historicos"] = creados

    def _cabecera(self, estudiante, estado, solicitado, **campos) -> PrestamoCabecera:
        p = PrestamoCabecera(usuario_id=estudiante.id, estado=estado, fecha_solicitud=solicitado, **campos)
        self._sello(p, solicitado)
        self.db.add(p)
        self.db.flush()
        return p

    def _detalle(self, p, material, limite=None) -> PrestamoDetalle:
        d = PrestamoDetalle(prestamo_cabecera_id=p.id, material_id=material.id, fecha_devolucion_esperada=limite)
        self._sello(d, p.fecha_solicitud)
        self.db.add(d)
        self.db.flush()
        return d

    def _prestamo_sin_entrega(self, estudiante, materiales, solicitado, estado) -> None:
        personal = self.az.choice(self.personal)
        campos = {}
        if estado == "rechazado":
            campos["motivo_rechazo"] = self.az.choice(
                ["Sin ejemplares disponibles", "El material es solo para consulta", "Fuera del horario de atencion"]
            )
        else:
            campos["motivo_rechazo"] = "La reserva no se retiro a tiempo"
            campos["aprobado_por_id"] = personal.id
        p = self._cabecera(estudiante, estado, solicitado, **campos)
        for m in materiales:
            self._detalle(p, m)
        self._registrar(estudiante, "CREATE", "prestamos_cabecera", p.id, solicitado, {"estado": "pendiente"})
        cierre = solicitado + timedelta(hours=self.az.randint(2, 30))
        self._registrar(personal, "UPDATE", "prestamos_cabecera", p.id, cierre, {"estado": estado})

    def _prestamo_completo(self, estudiante, materiales, solicitado, aprobado, entrega, devolucion,
                           fecha_limite, personal, multas_por_usuario) -> None:
        maximo = max(fecha_limite.values())
        p = self._cabecera(
            estudiante, "devuelto", solicitado, fecha_prestamo=entrega, fecha_devolucion_esperada=maximo,
            fecha_devolucion_real=devolucion, aprobado_por_id=personal.id, entregado_por_id=personal.id,
            fecha_retiro_limite=aprobado + timedelta(hours=24),
        )
        self._registrar(estudiante, "CREATE", "prestamos_cabecera", p.id, solicitado, {"estado": "pendiente"})
        self._registrar(personal, "UPDATE", "prestamos_cabecera", p.id, aprobado, {"estado": "aprobado"})
        self._registrar(personal, "UPDATE", "prestamos_cabecera", p.id, entrega, {"estado": "activo"})
        for m in materiales:
            d = self._detalle(p, m, fecha_limite[m.id])
            self.unidades_ocupadas[m.id].append((entrega, devolucion))
            condicion = self.az.choices(
                ["bueno", "dano_menor", "dano_mayor", "perdido"], weights=[94.5, 3.5, 1.2, 0.8]
            )[0]
            dias = devolucion_servicio.calcular_dias_retraso(fecha_limite[m.id], devolucion)
            receptor = self.az.choice(self.personal)
            dev = Devolucion(
                prestamo_detalle_id=d.id, fecha_devolucion=devolucion, condicion=condicion,
                observaciones=None if condicion == "bueno" else "Registrado al recibir el material",
                recibido_por_id=receptor.id, dias_retraso=dias,
            )
            self._sello(dev, devolucion)
            self.db.add(dev)
            self._registrar(receptor, "UPDATE", "prestamos_cabecera", p.id, devolucion,
                            {"estado": "devuelto", "condicion": condicion, "dias_retraso": dias})
            self._multas_de_devolucion(estudiante, d, condicion, dias, devolucion, receptor, multas_por_usuario)

    def _multas_de_devolucion(self, estudiante, detalle, condicion, dias, devolucion, personal, por_usuario) -> None:
        if condicion in ("perdido", "dano_mayor"):
            # Reposicion: casi todas ya se cumplieron, algunas siguen pendientes (las mas recientes).
            reciente = devolucion > self.hoy - timedelta(days=150)
            pendiente = reciente and self.az.random() < 0.6
            m = Multa(
                usuario_id=estudiante.id, prestamo_detalle_id=detalle.id, tipo="reposicion", motivo=condicion,
                descripcion="Registrada al recibir el material", estado="pendiente" if pendiente else "cumplida",
                creada_por_id=personal.id,
            )
            if not pendiente:
                m.resolucion = self.az.choice(["devolvio_material", "entrego_nuevo", "pago_costo"])
                if m.resolucion == "pago_costo":
                    m.monto_pagado = self.az.randrange(30, 200) * 1000
                m.fecha_resolucion = devolucion + timedelta(days=self.az.randint(3, 45))
                m.resuelta_por_id = personal.id
            self._sello(m, devolucion)
            self.db.add(m)
            self.db.flush()
            self._registrar(personal, "MULTA_CREADA", "multas", m.id, devolucion,
                            {"usuario_id": str(estudiante.id), "tipo": "reposicion", "motivo": condicion})
            self.estadisticas["multas_reposicion"] += 1
            hasta = datetime.max if pendiente else m.fecha_resolucion  # una reposicion pendiente no vence sola
            self.bloqueado_hasta[estudiante.id] = max(hasta, self.bloqueado_hasta.get(estudiante.id, hasta))
        elif dias >= 3 and self.az.random() < 0.5:
            suspension = min(dias, 30)
            hasta = devolucion + timedelta(days=suspension)
            m = Multa(
                usuario_id=estudiante.id, prestamo_detalle_id=detalle.id, tipo="suspension", motivo="retraso",
                descripcion="Retraso al devolver", bloqueado_hasta=hasta, estado="pendiente",
                creada_por_id=personal.id,
            )
            if hasta < self.hoy:  # como la deja el sistema al llegar a su fecha
                m.estado = "cumplida"
                m.resolucion = "vencio_el_plazo"
                m.fecha_resolucion = hasta
            self._sello(m, devolucion)
            self.db.add(m)
            self.db.flush()
            self._registrar(personal, "MULTA_CREADA", "multas", m.id, devolucion,
                            {"usuario_id": str(estudiante.id), "tipo": "suspension", "motivo": "retraso"})
            self.estadisticas["multas_suspension"] += 1
            self.bloqueado_hasta[estudiante.id] = max(hasta, self.bloqueado_hasta.get(estudiante.id, hasta))

    def crear_prestamos_recientes(self, categorias_por_id: dict) -> None:
        """Lo que hay hoy: pendientes, una reserva, entregados y vencidos."""
        prestables = [m for m in self.materiales if m.es_prestable and m.cantidad_total >= 2]
        personal = self.personal[0]

        def estudiante_libre():
            while True:
                u = self.az.choice([u for u, a in self.estudiantes if u.activo and a < self.hoy - timedelta(days=60)])
                if self.bloqueado_hasta.get(u.id, self.hoy) > self.hoy:
                    continue  # tiene una multa vigente: ya sale en otra lista
                if not any(p.usuario_id == u.id for p in usados):
                    return u

        usados: list = []

        def tomar(material_lista, cuantos=1):
            return self.az.sample(material_lista, cuantos)

        # Pendientes (esperan que el personal los revise)
        for _ in range(6):
            u = estudiante_libre()
            hace = timedelta(hours=self.az.randint(1, 40))
            p = self._cabecera(u, "pendiente", self.hoy - hace)
            for m in tomar(prestables):
                self._detalle(p, m)
            usados.append(p)
            self._registrar(u, "CREATE", "prestamos_cabecera", p.id, p.fecha_solicitud, {"estado": "pendiente"})
            self.estadisticas["pendientes"] += 1

        # Reservas aprobadas por retirar
        for _ in range(4):
            u = estudiante_libre()
            solicitado = self.hoy - timedelta(hours=self.az.randint(3, 20))
            p = self._cabecera(
                u, "aprobado", solicitado, aprobado_por_id=personal.id,
                fecha_retiro_limite=self.hoy + timedelta(hours=self.az.randint(4, 20)),
            )
            for m in tomar(prestables):
                self._detalle(p, m)
            usados.append(p)
            self._registrar(personal, "UPDATE", "prestamos_cabecera", p.id, solicitado + timedelta(hours=1), {"estado": "aprobado"})
            self.estadisticas["reservas"] += 1

        # Entregados dentro del plazo y vencidos
        for vencido in [False] * 14 + [True] * 9:
            u = estudiante_libre()
            for _intento in range(30):
                cuantos = self.az.choice([1, 1, 2])
                materiales = tomar(prestables, cuantos)
                if all(m.cantidad_total - sum(1 for e, d in self.unidades_ocupadas[m.id] if d > self.hoy) > 0 for m in materiales):
                    break
            plazo = max(self._plazo(m, categorias_por_id) for m in materiales)
            if vencido:
                entrega = self.hoy - plazo - timedelta(days=self.az.randint(1, 18), hours=self.az.randint(0, 10))
            else:
                entrega = self.hoy - timedelta(hours=self.az.randint(1, max(2, int(plazo.total_seconds() // 3600) - 2)))
            limite = {m.id: entrega + self._plazo(m, categorias_por_id) for m in materiales}
            p = self._cabecera(
                u, "vencido" if vencido else "activo", entrega - timedelta(hours=self.az.randint(5, 30)),
                fecha_prestamo=entrega, fecha_devolucion_esperada=max(limite.values()),
                aprobado_por_id=personal.id, entregado_por_id=personal.id,
            )
            for m in materiales:
                self._detalle(p, m, limite[m.id])
                self.unidades_ocupadas[m.id].append((entrega, self.hoy + timedelta(days=365)))
            usados.append(p)
            self._registrar(personal, "UPDATE", "prestamos_cabecera", p.id, entrega, {"estado": "activo"})
            self.estadisticas["vencidos" if vencido else "en_curso"] += 1

        # Multas vigentes de hoy: suspensiones en curso y alguna reposicion pendiente
        for dias_restantes in (2, 5, 9, 14):
            u = estudiante_libre()
            m = Multa(
                usuario_id=u.id, tipo="suspension", motivo="retraso", descripcion="Retraso al devolver",
                bloqueado_hasta=self.hoy + timedelta(days=dias_restantes), estado="pendiente", creada_por_id=personal.id,
            )
            self._sello(m, self.hoy - timedelta(days=self.az.randint(1, 6)))
            self.db.add(m)
            self.db.flush()
            usados.append(type("U", (), {"usuario_id": u.id}))
            self._registrar(personal, "MULTA_CREADA", "multas", m.id, m.fecha_creacion,
                            {"usuario_id": str(u.id), "tipo": "suspension", "motivo": "retraso"})
            self.estadisticas["suspensiones_vigentes"] += 1

    # --- cierre -----------------------------------------------------------------------

    def actividad_de_sesion(self) -> None:
        """Inicios de sesion (la mayoria buenos, algunos fallidos) a lo largo de los 3 anios."""
        todos = [u for u, _ in self.estudiantes] + self.personal
        for _ in range(len(todos) * 25):
            u = self.az.choice(todos)
            dia = self._dia_habil(self.inicio + timedelta(days=30), self.hoy)
            if dia is None:
                continue
            cuando = hora_local_a_utc(dia, self.az.randint(7, 21), self.az.randint(0, 59))
            if cuando > self.hoy:
                continue
            if self.az.random() < 0.06:
                self._registrar(None, "LOGIN_FAILED", None, None, cuando, {"correo_o_usuario": u.username})
            else:
                self._registrar(u, "LOGIN", None, None, cuando)

    def recalcular_materiales(self) -> None:
        self.db.flush()
        material_estado_servicio.recalcular(self.db, self.materiales, self.hoy)

    def guardar_bitacora(self) -> None:
        self.bitacora.sort(key=lambda b: b.fecha_accion)
        self.db.add_all(self.bitacora)
        self.estadisticas["bitacora"] = len(self.bitacora)


def destino_legible() -> str:
    url = make_url(configuracion.BASE_DATOS_URL)
    if url.get_backend_name() == "sqlite":
        return f"SQLite ({url.database})"
    return f"{url.get_backend_name()} en {url.host}/{url.database}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--semilla", type=int, default=2026, help="mismo numero, mismos datos")
    p.add_argument("--estudiantes", type=int, default=450)
    p.add_argument("--libros", type=int, default=320)
    p.add_argument("--prestamos", type=int, default=5200, help="prestamos del historial (sin contar los de hoy)")
    p.add_argument("--clave", default="Demo-2026", help="contrasena de todos los usuarios inventados")
    p.add_argument("--forzar", action="store_true", help="cargar aunque la base ya tenga prestamos")
    p.add_argument("--si", action="store_true", help="no pedir confirmacion")
    args = p.parse_args()

    print(f"Base destino: {destino_legible()}")
    Base.metadata.create_all(bind=engine)  # no toca lo que ya existe
    with SesionLocal() as db:
        existentes = db.execute(select(func.count()).select_from(PrestamoCabecera)).scalar_one()
        if existentes and not args.forzar:
            print(f"La base ya tiene {existentes} prestamos. No se carga nada (usa --forzar para sumar igual).")
            return 1
        if not args.si:
            if input("Se agregaran miles de registros inventados a esa base. Escribe SI para seguir: ").strip() != "SI":
                print("Cancelado.")
                return 1

        hoy = reloj.ahora_utc().replace(microsecond=0)
        g = Generador(db, args.semilla, hoy)
        clave_hash = hashear_contrasena(args.clave)
        print("Creando catalogo y personas...")
        categorias = g.crear_categorias()
        por_id = {c.id: c for c in categorias.values()}
        g.crear_personal(clave_hash)
        g.crear_estudiantes(args.estudiantes, clave_hash)
        g.crear_materiales(categorias, args.libros)
        print(f"Creando {args.prestamos} prestamos del historial...")
        g.crear_prestamos(args.prestamos, por_id)
        g.crear_prestamos_recientes(por_id)
        g.actividad_de_sesion()
        g.recalcular_materiales()
        g.guardar_bitacora()
        db.commit()

    print("\nListo. Resumen:")
    for clave, valor in sorted(g.estadisticas.items()):
        print(f"  {clave}: {valor}")
    print(f"  estudiantes: {len(g.estudiantes)} | materiales: {len(g.materiales)}")
    print(f"\nUsuarios de personal de demostracion: bibliotecaria.demo y bibliotecario.demo (clave: {args.clave})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
