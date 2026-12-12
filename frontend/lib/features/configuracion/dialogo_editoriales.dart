import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/configuracion/ajustes_repository.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';

final editorialesProvider = FutureProvider.autoDispose<List<Editorial>>(
  (ref) => ref.read(ajustesRepositoryProvider).editoriales(),
);

/// Editoriales con la cantidad de materiales; el administrador puede corregir
/// un nombre en todos los materiales a la vez (por ejemplo, unir duplicadas).
class DialogoEditoriales extends ConsumerWidget {
  const DialogoEditoriales({super.key});

  Future<void> _renombrar(
    BuildContext context,
    WidgetRef ref,
    Editorial editorial,
  ) async {
    final controlador = TextEditingController(text: editorial.nombre);
    final nuevo = await showDialog<String>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Renombrar editorial'),
        content: TextField(
          controller: controlador,
          autofocus: true,
          maxLength: 200,
          decoration: const InputDecoration(labelText: 'Nuevo nombre'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controlador.text.trim()),
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    controlador.dispose();
    if (nuevo == null || nuevo.isEmpty || nuevo == editorial.nombre) return;
    if (!context.mounted) return;
    await ejecutarAccion(
      context,
      () => ref
          .read(ajustesRepositoryProvider)
          .renombrarEditorial(editorial.nombre, nuevo),
      exito: 'Editorial actualizada',
    );
    ref.invalidate(editorialesProvider);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lista = ref.watch(editorialesProvider);
    return AlertDialog(
      title: const Text('Editoriales'),
      content: SizedBox(
        width: 520,
        height: 380,
        child: lista.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (_, _) => const Center(
            child: Text('No se pudieron cargar las editoriales.'),
          ),
          data: (items) => items.isEmpty
              ? const Center(
                  child: Text('Todavía no hay editoriales cargadas.'),
                )
              : ListView(
                  children: [
                    for (final e in items)
                      ListTile(
                        title: Text(e.nombre),
                        subtitle: Text(
                          e.materiales == 1
                              ? '1 material'
                              : '${e.materiales} materiales',
                        ),
                        trailing: IconButton(
                          tooltip: 'Renombrar',
                          icon: const Icon(Icons.edit_outlined),
                          onPressed: () => _renombrar(context, ref, e),
                        ),
                      ),
                  ],
                ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cerrar'),
        ),
      ],
    );
  }
}
