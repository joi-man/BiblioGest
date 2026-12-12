import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:frontend/core/archivos/formato_exportacion.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/core/orden_grilla.dart';

final multaRepositoryProvider = Provider<MultaRepository>(
  (ref) => MultaRepository(ref.watch(dioClientProvider).dio),
);

class MultaRepository {
  MultaRepository(this._dio);

  final Dio _dio;

  /// Vista central: multas de todas las personas, por páginas.
  Future<PaginaResultado<Multa>> listar({
    bool vigentes = true,
    String? estado,
    String? texto,
    int pagina = 1,
    int tamano = 10,
    OrdenGrilla orden = OrdenGrilla.ninguno,
  }) async {
    final r = await _dio.get(
      '/api/multas/',
      queryParameters: {
        'vigentes': vigentes,
        if (!vigentes && estado != null) 'estado': estado,
        if (texto != null && texto.trim().isNotEmpty) 'q': texto.trim(),
        ...orden.parametros,
        'pagina': pagina,
        'tamano': tamano,
      },
    );
    return PaginaResultado.desdeJson(r.data, Multa.fromJson);
  }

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
    String? prestamoDetalleId,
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
        if (prestamoDetalleId != null) 'prestamo_detalle_id': prestamoDetalleId,
      },
    );
  }

  Future<void> cumplir(
    String id, {
    required String resolucion,
    String? observaciones,
    int? monto,
  }) async {
    await _dio.post(
      '/api/multas/$id/cumplir',
      data: {
        'resolucion': resolucion,
        if (monto != null) 'monto': monto,
        if (observaciones != null && observaciones.isNotEmpty)
          'observaciones': observaciones,
      },
    );
  }

  Future<void> anular(String id, {required String motivo}) async {
    await _dio.post('/api/multas/$id/anular', data: {'motivo': motivo});
  }

  /// Descarga el listado completo con los mismos filtros y orden de la pantalla.
  Future<Uint8List> exportar(
    FormatoExportacion formato, {
    bool vigentes = true,
    String? estado,
    String? texto,
    OrdenGrilla orden = OrdenGrilla.ninguno,
  }) async {
    final respuesta = await _dio.get<List<int>>(
      '/api/multas/exportar',
      queryParameters: {
        'vigentes': vigentes,
        if (!vigentes && estado != null) 'estado': estado,
        if (texto != null && texto.trim().isNotEmpty) 'q': texto.trim(),
        ...orden.parametros,
        'formato': formato.extension,
      },
      options: Options(responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(respuesta.data!);
  }
}
