import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';

/// Multas de una persona (las ve el personal).
final multasDelUsuarioProvider = FutureProvider.autoDispose
    .family<ResumenMultas, String>(
      (ref, usuarioId) =>
          ref.read(multaRepositoryProvider).delUsuario(usuarioId),
    );

/// Las multas de quien tiene la sesión iniciada.
final misMultasProvider = FutureProvider.autoDispose<ResumenMultas>((ref) async {
  if (ref.watch(tokenSesionProvider) == null) {
    return const ResumenMultas(multas: []);
  }
  return ref.read(multaRepositoryProvider).mias();
});
