import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/app/auth_state.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/core/sesion/sesion_guardada.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:frontend/features/auth/data/models/login_request.dart';
import 'package:frontend/features/auth/data/models/login_response.dart';
import 'package:frontend/features/auth/data/repositories/auth_repository.dart';

/// Sesión recuperada al abrir la aplicación (ver [SesionGuardada]); `main` la fija.
final sesionRestauradaProvider = Provider<LoginResponse?>((ref) => null);

/// Sesión que se conserva al cerrar la ventana sin cerrar sesión.
final sesionGuardadaProvider = Provider<SesionGuardada>((ref) {
  return SesionGuardada(
    ref.watch(preferenciasProvider),
    vigencia: vigenciaSesionWeb,
  );
});

final authProvider =
    StateNotifierProvider<AuthNotifier, AsyncValue<LoginResponse?>>((ref) {
      return AuthNotifier(ref);
    });

/// Token de la sesión actual, o `null` si no hay sesión.
///
/// Los proveedores de datos lo observan para volver a cargar cuando cambia
/// la persona que usa la aplicación.
final tokenSesionProvider = Provider<String?>((ref) {
  return ref.watch(authProvider).value?.accessToken;
});

/// Si la persona de la sesión es administradora. Las pantallas lo usan para no
/// ofrecer acciones que el servidor solo permite a ese rol.
final esAdminProvider = Provider<bool>((ref) {
  return ref.watch(authProvider).value?.usuario.rol == 'admin';
});

class AuthNotifier extends StateNotifier<AsyncValue<LoginResponse?>> {
  final Ref _ref;

  AuthNotifier(this._ref)
    : super(AsyncValue.data(_ref.read(sesionRestauradaProvider))) {
    final cliente = _ref.read(dioClientProvider);
    cliente.alSesionExpirada = _alSesionExpirada;
    final restaurada = state.value;
    if (restaurada != null) cliente.setToken(restaurada.accessToken);
  }

  /// El servidor ya no acepta la sesión: se cierra y se avisa en el login.
  void _alSesionExpirada(String? motivo) {
    if (state.value == null) return;
    // Si el servidor explicó el motivo (por ejemplo, cuenta suspendida), se muestra.
    authStateNotifier.avisoAlLogin =
        (motivo != null && motivo.contains('suspendida'))
        ? motivo
        : 'Tu sesión terminó. Inicia sesión de nuevo.';
    logout();
  }

  String? get token => state.value?.accessToken;

  Future<void> login(String correoOUsuario, String contrasena) async {
    state = const AsyncValue.loading();
    try {
      final repository = _ref.read(authRepositoryProvider);
      final loginResponse = await repository.login(
        LoginRequest(correoOUsuario: correoOUsuario, contrasena: contrasena),
      );
      // Desde aquí todas las peticiones llevan el token sin que cada
      // repositorio tenga que pasarlo.
      _ref.read(dioClientProvider).setToken(loginResponse.accessToken);
      state = AsyncValue.data(loginResponse);
      if (kIsWeb)
        await _ref.read(sesionGuardadaProvider).guardar(loginResponse);
      authStateNotifier.iniciarSesion(loginResponse.usuario.rol);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  void logout() {
    _ref.read(dioClientProvider).clearToken();
    if (kIsWeb) _ref.read(sesionGuardadaProvider).borrar();
    state = const AsyncValue.data(null);
    authStateNotifier.cerrarSesion();
  }
}
