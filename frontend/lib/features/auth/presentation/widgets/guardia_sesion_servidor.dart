import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/app/auth_state.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

/// Cierra la sesión del ejecutable cuando el servidor deja de aceptar a la persona.
///
/// Si desde la web se elimina o suspende al usuario que tiene la sesión abierta
/// (o se le cambia la contraseña), el equipo se entera en su siguiente ronda de
/// sincronización. Este guardia consulta el estado del equipo y, en cuanto el
/// servidor rechaza la sesión, vuelve al inicio de sesión con un aviso, sin
/// esperar a que la persona toque la pantalla.
///
/// No hace nada fuera del ejecutable de escritorio (allí el estado no emite).
class GuardiaSesionServidor extends ConsumerWidget {
  const GuardiaSesionServidor({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.listen(estadoLocalProvider, (_, siguiente) {
      final motivo = siguiente.valueOrNull?.sesionRechazada;
      if (motivo == null || ref.read(authProvider).value == null) return;

      authStateNotifier.avisoAlLogin = motivo.contains('suspendida')
          ? motivo
          : 'Tu usuario ya no es válido en el servidor (fue eliminado o '
                'cambió su contraseña). Inicia sesión de nuevo para continuar.';
      ref.read(authProvider.notifier).logout();
      // Con la ventana minimizada Flutter no dibuja solo: se fuerza un cuadro para
      // que, al volver, ya se vea el inicio de sesión y no la pantalla anterior.
      SchedulerBinding.instance.scheduleForcedFrame();
    });
    return child;
  }
}
