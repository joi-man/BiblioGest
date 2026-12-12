import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';

final ajustesRepositoryProvider = Provider<AjustesRepository>(
  (ref) => AjustesRepository(ref.watch(dioClientProvider).dio),
);

/// Una editorial y cuántos materiales la usan.
class Editorial {
  const Editorial(this.nombre, this.materiales);

  final String nombre;
  final int materiales;
}

/// Ajustes del sistema que cambia un administrador y valen para todos.
class AjustesRepository {
  AjustesRepository(this._dio);

  final Dio _dio;

  /// Cuántos materiales puede tener una persona a la vez.
  Future<int> limitePrestamos() async {
    final r = await _dio.get('/api/ajustes/prestamos');
    return r.data['max_prestamos_activos'] as int;
  }

  Future<void> guardarLimitePrestamos(int limite) async {
    await _dio.put(
      '/api/ajustes/prestamos',
      data: {'max_prestamos_activos': limite},
    );
  }

  /// Todos los datos del sistema en un archivo comprimido (solo administrador).
  Future<Uint8List> descargarRespaldo() async {
    final r = await _dio.get<List<int>>(
      '/api/respaldo/',
      options: Options(
        responseType: ResponseType.bytes,
        receiveTimeout: const Duration(minutes: 3),
      ),
    );
    return Uint8List.fromList(r.data!);
  }

  Future<List<Editorial>> editoriales() async {
    final r = await _dio.get('/api/editoriales/');
    return (r.data as List)
        .map((e) => Editorial(e['nombre'] as String, e['materiales'] as int))
        .toList();
  }

  Future<void> renombrarEditorial(String actual, String nuevo) async {
    await _dio.put(
      '/api/editoriales/',
      data: {'actual': actual, 'nuevo': nuevo},
    );
  }
}
