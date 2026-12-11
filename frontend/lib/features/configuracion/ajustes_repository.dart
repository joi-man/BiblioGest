import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';

final ajustesRepositoryProvider = Provider<AjustesRepository>(
  (ref) => AjustesRepository(ref.watch(dioClientProvider).dio),
);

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
}
