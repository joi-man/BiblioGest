import threading
import time
from collections import defaultdict, deque


class LimitadorPorClave:
    """Permite como maximo `maximo` eventos por clave en cada ventana de `segundos` (en memoria)."""

    def __init__(self, maximo: int, segundos: int) -> None:
        self._maximo = maximo
        self._segundos = segundos
        self._eventos: dict[str, deque[float]] = defaultdict(deque)
        self._cerrojo = threading.Lock()

    def permitir(self, clave: str) -> bool:
        ahora = time.monotonic()
        with self._cerrojo:
            cola = self._eventos[clave]
            while cola and ahora - cola[0] > self._segundos:
                cola.popleft()
            if len(cola) >= self._maximo:
                return False
            cola.append(ahora)
            return True


class _AlmacenEnMemoria:
    """Guarda los fallos en el proceso: un reinicio los borra (pruebas y uso sin base)."""

    def __init__(self) -> None:
        self._datos: dict[str, tuple[int, float | None]] = {}

    def leer(self, clave: str) -> tuple[int, float | None]:
        return self._datos.get(clave, (0, None))

    def guardar(self, clave: str, fallos: int, bloqueado_hasta: float | None) -> None:
        self._datos[clave] = (fallos, bloqueado_hasta)

    def borrar(self, clave: str) -> None:
        self._datos.pop(clave, None)


class _AlmacenEnBaseDeDatos:
    """Guarda los fallos en la base: sobreviven a reinicios y a varias instancias.

    Cada operacion usa su propia sesion corta y confirma al terminar, para no
    depender de la transaccion de la peticion (que puede terminar en un error 401).
    """

    def __init__(self, sesion) -> None:
        self._sesion = sesion

    def leer(self, clave: str) -> tuple[int, float | None]:
        from app.modelos.intento_acceso import IntentoAcceso

        with self._sesion() as db:
            fila = db.get(IntentoAcceso, clave)
            return (fila.fallos, fila.bloqueado_hasta) if fila else (0, None)

    def guardar(self, clave: str, fallos: int, bloqueado_hasta: float | None) -> None:
        from app.modelos.intento_acceso import IntentoAcceso

        with self._sesion() as db:
            fila = db.get(IntentoAcceso, clave)
            if fila is None:
                fila = IntentoAcceso(clave=clave)
                db.add(fila)
            fila.fallos = fallos
            fila.bloqueado_hasta = bloqueado_hasta
            db.commit()

    def borrar(self, clave: str) -> None:
        from app.modelos.intento_acceso import IntentoAcceso

        with self._sesion() as db:
            fila = db.get(IntentoAcceso, clave)
            if fila is not None:
                db.delete(fila)
                db.commit()


class BloqueoPorIntentos:
    """Bloquea una clave durante `minutos` tras `maximo` fallos seguidos.

    Un acierto borra el conteo. Mientras dura el bloqueo no se aceptan intentos,
    ni siquiera con la contrasena correcta; al vencer, la clave vuelve a empezar
    con todos sus intentos.

    Con `sesion` (una fabrica de sesiones) y un `nombre` que lo distingue de otros
    bloqueos, los fallos se guardan en la base y un reinicio del servidor no los
    borra; sin ella viven en la memoria del proceso.
    """

    def __init__(
        self,
        maximo: int,
        minutos: int,
        reloj=None,
        sesion=None,
        nombre: str = "acceso",
    ) -> None:
        self._maximo = maximo
        self._segundos = minutos * 60
        self._nombre = nombre
        if sesion is None:
            self._reloj = reloj or time.monotonic
            self._almacen = _AlmacenEnMemoria()
        else:
            self._reloj = reloj or time.time  # el reloj de pared: tiene que valer tras un reinicio
            self._almacen = _AlmacenEnBaseDeDatos(sesion)
        self._cerrojo = threading.Lock()

    def _k(self, clave: str) -> str:
        return f"{self._nombre}:{clave}"[:300]

    def segundos_restantes(self, clave: str) -> int:
        """Segundos que faltan para poder reintentar; 0 si la clave no esta bloqueada."""
        with self._cerrojo:
            return self._restantes(self._k(clave))

    def registrar_fallo(self, clave: str) -> int:
        """Anota un fallo. Devuelve los segundos de bloqueo (0 si todavia quedan intentos)."""
        k = self._k(clave)
        with self._cerrojo:
            if self._restantes(k) > 0:
                return self._restantes(k)
            fallos = self._almacen.leer(k)[0] + 1
            if fallos >= self._maximo:
                self._almacen.guardar(k, 0, self._reloj() + self._segundos)
                return self._segundos
            self._almacen.guardar(k, fallos, None)
            return 0

    def intentos_restantes(self, clave: str) -> int:
        with self._cerrojo:
            return max(self._maximo - self._almacen.leer(self._k(clave))[0], 0)

    def limpiar(self, clave: str) -> None:
        with self._cerrojo:
            self._almacen.borrar(self._k(clave))

    def _restantes(self, k: str) -> int:
        hasta = self._almacen.leer(k)[1]
        if hasta is None:
            return 0
        faltan = hasta - self._reloj()
        if faltan <= 0:
            self._almacen.borrar(k)
            return 0
        return int(faltan) + 1
