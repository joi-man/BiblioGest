import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/features/bitacora/data/registro_bitacora.dart';
import 'package:frontend/features/core/orden_grilla.dart';

final bitacoraRepositoryProvider = Provider<BitacoraRepository>(
  (ref) => BitacoraRepository(ref.watch(dioClientProvider).dio),
);

class BitacoraRepository {
  BitacoraRepository(this._dio);

  final Dio _dio;

  static String _dia(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  /// Una página de la bitácora, de lo más reciente a lo más antiguo.
  Future<PaginaResultado<RegistroBitacora>> listar({
    String? accion,
    String? texto,
    DateTime? desde,
    DateTime? hasta,
    int pagina = 1,
    int tamano = 10,
    OrdenGrilla orden = OrdenGrilla.ninguno,
  }) async {
    final r = await _dio.get(
      '/api/bitacora/',
      queryParameters: {
        if (accion != null) 'accion': accion,
        if (texto != null && texto.trim().isNotEmpty) 'q': texto.trim(),
        if (desde != null) 'desde': _dia(desde),
        if (hasta != null) 'hasta': _dia(hasta),
        ...orden.parametros,
        'pagina': pagina,
        'tamano': tamano,
      },
    );
    return PaginaResultado.desdeJson(r.data, RegistroBitacora.fromJson);
  }

  /// Tipos de acción que existen, para el filtro.
  Future<List<String>> acciones() async {
    final r = await _dio.get('/api/bitacora/acciones');
    return (r.data as List).cast<String>();
  }
}
