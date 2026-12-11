import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/features/multas/data/multa.dart';

final multaRepositoryProvider = Provider<MultaRepository>(
  (ref) => MultaRepository(ref.watch(dioClientProvider).dio),
);

class MultaRepository {
  MultaRepository(this._dio);

  final Dio _dio;

  Future<ResumenMultas> delUsuario(String usuarioId) async {
    final r = await _dio.get('/api/multas/usuario/$usuarioId');
    return ResumenMultas.fromJson(r.data);
  }

  Future<ResumenMultas> mias() async {
    final r = await _dio.get('/api/multas/mias');
    return ResumenMultas.fromJson(r.data);
  }

  Future<void> crear({
    required String usuarioId,
    required String tipo,
    required String motivo,
    String? descripcion,
    int? dias,
  }) async {
    await _dio.post(
      '/api/multas/',
      data: {
        'usuario_id': usuarioId,
        'tipo': tipo,
        'motivo': motivo,
        if (descripcion != null && descripcion.isNotEmpty)
          'descripcion': descripcion,
        if (dias != null) 'dias': dias,
      },
    );
  }

  Future<void> cumplir(
    String id, {
    required String resolucion,
    String? observaciones,
  }) async {
    await _dio.post(
      '/api/multas/$id/cumplir',
      data: {
        'resolucion': resolucion,
        if (observaciones != null && observaciones.isNotEmpty)
          'observaciones': observaciones,
      },
    );
  }

  Future<void> anular(String id, {required String motivo}) async {
    await _dio.post('/api/multas/$id/anular', data: {'motivo': motivo});
  }
}
