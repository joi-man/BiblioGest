import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/multas/presentation/multas_provider.dart';

/// Aviso para quien no puede pedir materiales por una multa. No ocupa lugar si no hay restricción.
class AvisoMultas extends ConsumerWidget {
  const AvisoMultas({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final restriccion = ref.watch(misMultasProvider).valueOrNull?.restriccion;
    if (restriccion == null) return const SizedBox.shrink();

    final colores = Theme.of(context).colorScheme;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(16, 8, 16, 0),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colores.errorContainer,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        children: [
          Icon(Icons.gavel, color: colores.onErrorContainer),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              restriccion,
              style: TextStyle(color: colores.onErrorContainer),
            ),
          ),
        ],
      ),
    );
  }
}
