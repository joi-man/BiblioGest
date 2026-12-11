import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/local/modo_local.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

/// Pequeña etiqueta del inicio de sesión que dice si el equipo trabaja solo o
/// sincronizado con un servidor. No aparece fuera del ejecutable de escritorio.
class IndicadorModoEquipo extends ConsumerWidget {
  const IndicadorModoEquipo({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (!ref.watch(modoLocalProvider)) return const SizedBox.shrink();
    final estado = ref.watch(estadoLocalProvider).valueOrNull;
    if (estado == null) return const SizedBox.shrink();

    final (icono, texto, detalle) = !estado.tieneServidor
        ? (
            Icons.computer_outlined,
            'Modo local',
            'Este equipo trabaja solo, con sus propios datos',
          )
        : estado.conectado == false
        ? (
            Icons.cloud_off_outlined,
            'Sincronizado · sin conexión',
            'Conectado a ${estado.servidorUrl}; ahora sin internet',
          )
        : (
            Icons.cloud_done_outlined,
            'Sincronizado',
            'Sincronizado con ${estado.servidorUrl}',
          );

    return Tooltip(
      message: detalle,
      child: Chip(
        avatar: Icon(icono, size: 18),
        label: Text(texto),
        visualDensity: VisualDensity.compact,
      ),
    );
  }
}
