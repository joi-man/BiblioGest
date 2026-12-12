import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/bitacora/data/bitacora_repository.dart';
import 'package:frontend/features/bitacora/data/registro_bitacora.dart';
import 'package:frontend/features/core/orden_grilla.dart';

/// Lo que se le pide a la bitácora (igualdad por valor).
typedef ConsultaBitacora = ({
  String? accion,
  String texto,
  DateTime? desde,
  DateTime? hasta,
  int pagina,
  int tamano,
  OrdenGrilla orden,
});

final bitacoraProvider = FutureProvider.autoDispose
    .family<PaginaResultado<RegistroBitacora>, ConsultaBitacora>((ref, c) {
      ref.watch(tokenSesionProvider);
      return ref
          .read(bitacoraRepositoryProvider)
          .listar(
            accion: c.accion,
            texto: c.texto,
            desde: c.desde,
            hasta: c.hasta,
            pagina: c.pagina,
            tamano: c.tamano,
            orden: c.orden,
          );
    });

/// Tipos de acción que ya aparecen en la bitácora.
final accionesBitacoraProvider = FutureProvider.autoDispose<List<String>>((
  ref,
) {
  ref.watch(tokenSesionProvider);
  return ref.read(bitacoraRepositoryProvider).acciones();
});
