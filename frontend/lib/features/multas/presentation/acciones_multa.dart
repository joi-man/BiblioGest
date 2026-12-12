import 'package:flutter/material.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';

/// Pregunta cómo se cumplió la multa y la marca como cumplida.
/// Devuelve `true` si se cumplió.
Future<bool> cumplirMulta(
  BuildContext context,
  WidgetRef ref,
  Multa multa,
) async {
  final resolucion = await showDialog<String>(
    context: context,
    builder: (contexto) => SimpleDialog(
      title: const Text('¿Cómo se cumplió?'),
      children: [
        for (final e in resolucionesMulta.entries)
          SimpleDialogOption(
            onPressed: () => Navigator.pop(contexto, e.key),
            child: Text(e.value),
          ),
      ],
    ),
  );
  if (resolucion == null || !context.mounted) return false;
  return ejecutarAccion(
    context,
    () => ref
        .read(multaRepositoryProvider)
        .cumplir(multa.id, resolucion: resolucion),
    exito: 'Multa cumplida',
  );
}

/// Pide el motivo y anula la multa. Devuelve `true` si se anuló.
Future<bool> anularMulta(
  BuildContext context,
  WidgetRef ref,
  Multa multa,
) async {
  final controlador = TextEditingController();
  final motivo = await showDialog<String>(
    context: context,
    builder: (contexto) => AlertDialog(
      title: const Text('Anular multa'),
      content: TextField(
        controller: controlador,
        autofocus: true,
        maxLength: LongitudesCampo.motivo,
        decoration: const InputDecoration(labelText: 'Motivo (obligatorio)'),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(contexto),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: () {
            if (controlador.text.trim().length >= 3) {
              Navigator.pop(contexto, controlador.text.trim());
            }
          },
          child: const Text('Anular'),
        ),
      ],
    ),
  );
  controlador.dispose();
  if (motivo == null || !context.mounted) return false;
  return ejecutarAccion(
    context,
    () => ref.read(multaRepositoryProvider).anular(multa.id, motivo: motivo),
    exito: 'Multa anulada',
  );
}
