import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';
import 'package:frontend/features/core/orden_grilla.dart';

/// Multas de una persona (las ve el personal).
final multasDelUsuarioProvider = FutureProvider.autoDispose
    .family<ResumenMultas, String>(
      (ref, usuarioId) =>
          ref.read(multaRepositoryProvider).delUsuario(usuarioId),
    );

/// Las multas de quien tiene la sesión iniciada.
final misMultasProvider = FutureProvider.autoDispose<ResumenMultas>((
  ref,
) async {
  if (ref.watch(tokenSesionProvider) == null) {
    return const ResumenMultas(multas: []);
  }
  return ref.read(multaRepositoryProvider).mias();
});

/// Lo que se le pide a la vista central de multas (igualdad por valor).
typedef ConsultaMultas = ({
  String filtro, // vigentes, cumplida, anulada o todas
  String texto,
  int pagina,
  int tamano,
  OrdenGrilla orden,
});

/// Una página de la vista central de multas.
final multasCentralProvider = FutureProvider.autoDispose
    .family<PaginaResultado<Multa>, ConsultaMultas>((ref, consulta) {
      ref.watch(tokenSesionProvider);
      final vigentes = consulta.filtro == 'vigentes';
      return ref
          .read(multaRepositoryProvider)
          .listar(
            vigentes: vigentes,
            estado: switch (consulta.filtro) {
              'cumplida' => 'cumplida',
              'anulada' => 'anulada',
              _ => null,
            },
            texto: consulta.texto,
            pagina: consulta.pagina,
            tamano: consulta.tamano,
            orden: consulta.orden,
          );
    });
