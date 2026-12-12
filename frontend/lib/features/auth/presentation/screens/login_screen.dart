import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:frontend/app/auth_state.dart';
import 'package:frontend/core/network/despertar_servidor.dart';
import 'package:frontend/core/network/mensaje_error.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/auth/presentation/widgets/descargas_aplicaciones.dart';
import 'package:frontend/features/auth/presentation/widgets/panel_autenticacion.dart';
import 'package:frontend/features/core/widgets/alertas.dart';

/// Pantalla de inicio de sesión con correo o nombre de usuario.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _correoController = TextEditingController();
  final _contrasenaController = TextEditingController();
  bool _ocultarContrasena = true;

  @override
  void initState() {
    super.initState();
    // Si se llegó aquí porque la sesión terminó, se explica el motivo una sola vez.
    final aviso = authStateNotifier.avisoAlLogin;
    if (aviso != null) {
      authStateNotifier.avisoAlLogin = null;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) context.mostrarInfo(aviso);
      });
    }
  }

  @override
  void dispose() {
    _correoController.dispose();
    _contrasenaController.dispose();
    super.dispose();
  }

  /// Solo un 401 dice que las credenciales están mal. Si el servidor no respondió
  /// (dormido, sin red) o falló, se dice eso: no se le echa la culpa a la clave.
  String _mensajeDeLogin(Object error) {
    if (error is DioException) {
      final codigo = error.response?.statusCode;
      final datos = error.response?.data;
      final detalle = datos is Map ? datos['detail'] : null;
      if (const [401, 403, 429].contains(codigo)) {
        return detalle is String ? detalle : 'Credenciales incorrectas';
      }
    }
    return mensajeDeError(error);
  }

  /// Valida el formulario e intenta iniciar sesión.
  Future<void> _iniciarSesion() async {
    if (!_formKey.currentState!.validate()) return;

    await ref
        .read(authProvider.notifier)
        .login(_correoController.text.trim(), _contrasenaController.text);

    final estado = ref.read(authProvider);
    if (!mounted) return;
    if (estado.hasValue && estado.value != null) {
      context.mostrarExito('Bienvenido ${estado.value!.usuario.nombre}');
      context.go('/');
    } else if (estado.hasError) {
      // Si el servidor explica el motivo (cuenta suspendida o bloqueada, intentos que
      // quedan) se muestra; si no, mensaje general.
      context.mostrarError(_mensajeDeLogin(estado.error!));
    }
  }

  @override
  Widget build(BuildContext context) {
    final cargando = ref.watch(authProvider).isLoading;
    final despertando = ref.watch(servidorDespiertoProvider).isLoading;

    return PanelAutenticacion(
      titulo: 'Iniciar sesión',
      subtitulo: 'Ingresa con tu correo o nombre de usuario.',
      hijo: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextFormField(
              controller: _correoController,
              keyboardType: TextInputType.emailAddress,
              textCapitalization: TextCapitalization.none,
              autocorrect: false,
              enableSuggestions: false,
              inputFormatters: LongitudesCampo.hasta(LongitudesCampo.usuario),
              decoration: const InputDecoration(
                labelText: 'Correo o usuario',
                prefixIcon: Icon(Icons.person_outline),
              ),
              validator: (valor) => (valor == null || valor.isEmpty)
                  ? 'El correo o usuario es obligatorio'
                  : null,
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: _contrasenaController,
              obscureText: _ocultarContrasena,
              inputFormatters: LongitudesCampo.hasta(LongitudesCampo.contrasena),
              onFieldSubmitted: (_) => _iniciarSesion(),
              decoration: InputDecoration(
                labelText: 'Contraseña',
                prefixIcon: const Icon(Icons.lock_outline),
                suffixIcon: IconButton(
                  icon: Icon(
                    _ocultarContrasena
                        ? Icons.visibility_outlined
                        : Icons.visibility_off_outlined,
                  ),
                  onPressed: () =>
                      setState(() => _ocultarContrasena = !_ocultarContrasena),
                ),
              ),
              validator: (valor) => (valor == null || valor.isEmpty)
                  ? 'La contraseña es obligatoria'
                  : null,
            ),
            if (despertando) ...[
              const SizedBox(height: 12),
              const _AvisoConectando(),
            ],
            const SizedBox(height: 24),
            FilledButton(
              onPressed: cargando ? null : _iniciarSesion,
              child: cargando
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('Iniciar sesión'),
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: () => context.go('/forgot-password'),
              child: const Text('¿Olvidaste tu contraseña?'),
            ),
            const DescargasAplicaciones(),
          ],
        ),
      ),
    );
  }
}

/// Explica la espera mientras el servidor despierta.
class _AvisoConectando extends StatelessWidget {
  const _AvisoConectando();

  @override
  Widget build(BuildContext context) {
    final estilo = Theme.of(context).textTheme.bodySmall;
    return Row(
      children: [
        const SizedBox(
          height: 14,
          width: 14,
          child: CircularProgressIndicator(strokeWidth: 2),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            'Conectando con el servidor… la primera vez puede tardar hasta un minuto.',
            style: estilo,
          ),
        ),
      ],
    );
  }
}
