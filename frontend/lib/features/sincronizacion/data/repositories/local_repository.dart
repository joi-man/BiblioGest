import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';
import '../models/copia_local.dart';
import '../models/estado_local.dart';

final localRepositoryProvider = Provider<LocalRepository>((ref) {
  return LocalRepository(ref.watch(dioClientProvider).dio);
});

/// Acceso a la API propia del ejecutable de escritorio (`/api/local`).
class LocalRepository {
  LocalRepository(this._dio);

  final Dio _dio;

  Future<EstadoLocal> estado() async {
    final respuesta = await _dio.get('/api/local/estado');
    return EstadoLocal.fromJson(respuesta.data);
  }

  /// Crea el administrador de un equipo que trabajará sin servidor.
  Future<EstadoLocal> configurarSoloLocal(Map<String, dynamic> datos) async {
    final respuesta = await _dio.post(
      '/api/local/configurar-solo-local',
      data: datos,
    );
    return EstadoLocal.fromJson(respuesta.data);
  }

  /// Une el equipo a un servidor y descarga sus datos.
  ///
  /// Con [reemplazarDatosLocales] se descartan los datos que ya tuviera el equipo.
  Future<EstadoLocal> conectar({
    required String servidorUrl,
    required String usuario,
    required String contrasena,
    bool reemplazarDatosLocales = false,
  }) async {
    final respuesta = await _dio.post(
      '/api/local/conectar',
      data: {
        'servidor_url': servidorUrl,
        'usuario': usuario,
        'contrasena': contrasena,
        'reemplazar_datos_locales': reemplazarDatosLocales,
      },
      // La primera descarga puede tardar más que una petición normal.
      options: Options(receiveTimeout: const Duration(minutes: 3)),
    );
    return EstadoLocal.fromJson(respuesta.data);
  }

  /// Deja de usar el servidor. Con [volverALocales] recupera los datos que el
  /// equipo tenía antes de conectarse; sin él sigue con los del servidor.
  Future<EstadoLocal> desconectar({bool volverALocales = false}) async {
    final respuesta = await _dio.post(
      '/api/local/desconectar',
      data: {'volver_a_locales': volverALocales},
      options: Options(receiveTimeout: const Duration(minutes: 3)),
    );
    return EstadoLocal.fromJson(respuesta.data);
  }

  Future<CopiasDelEquipo> copias() async {
    final respuesta = await _dio.get('/api/local/copias');
    return CopiasDelEquipo.fromJson(respuesta.data);
  }

  Future<void> guardarCopia() async {
    await _dio.post('/api/local/copias');
  }

  /// Escribe la copia en el archivo [destino] (otra carpeta, una memoria USB).
  Future<void> exportarCopia(String id, String destino) async {
    await _dio.post(
      '/api/local/copias/$id/exportar',
      data: {'destino': destino},
    );
  }

  Future<void> importarCopia(String ruta) async {
    await _dio.post('/api/local/copias/importar', data: {'ruta': ruta});
  }

  Future<void> restaurarCopia(String id) async {
    await _dio.post(
      '/api/local/copias/$id/restaurar',
      options: Options(receiveTimeout: const Duration(minutes: 3)),
    );
  }

  Future<void> eliminarCopia(String id) async {
    await _dio.delete('/api/local/copias/$id');
  }

  /// Cada cuántas horas se guarda una copia automática (0 = nunca).
  Future<int> horasEntreCopias() async {
    final respuesta = await _dio.get('/api/local/ajustes');
    return respuesta.data['copia_cada_horas'] as int;
  }

  Future<void> guardarHorasEntreCopias(int horas) async {
    await _dio.put('/api/local/ajustes', data: {'copia_cada_horas': horas});
  }

  Future<ResumenSincronizacion> sincronizar() async {
    final respuesta = await _dio.post(
      '/api/local/sincronizar',
      options: Options(receiveTimeout: const Duration(minutes: 3)),
    );
    return ResumenSincronizacion.fromJson(respuesta.data);
  }

  Future<List<ConflictoLocal>> conflictos() async {
    final respuesta = await _dio.get('/api/local/conflictos');
    return (respuesta.data as List)
        .map((json) => ConflictoLocal.fromJson(json))
        .toList();
  }

  Future<void> reintentarConflicto(String id) async {
    await _dio.post('/api/local/conflictos/$id/reintentar');
  }

  Future<void> descartarConflicto(String id) async {
    await _dio.post('/api/local/conflictos/$id/descartar');
  }
}
