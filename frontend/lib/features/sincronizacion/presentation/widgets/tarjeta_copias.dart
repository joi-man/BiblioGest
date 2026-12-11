import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/utils/formato_fecha.dart';
import 'package:frontend/features/core/widgets/confirmacion.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/sincronizacion/data/models/copia_local.dart';
import 'package:frontend/features/sincronizacion/data/repositories/local_repository.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

const _archivosDeCopia = XTypeGroup(
  label: 'Copia de BiblioGest',
  extensions: ['db'],
);

/// Copias de seguridad del equipo: guardar, exportar, importar, restaurar y borrar.
const _copiasPorPagina = 5;

class TarjetaCopias extends ConsumerStatefulWidget {
  const TarjetaCopias({
    super.key,
    required this.conectado,
    required this.alRestaurar,
  });

  /// Con servidor no se puede restaurar: mandan sus datos.
  final bool conectado;

  /// Se invoca al terminar de restaurar (los usuarios pueden ser otros).
  final VoidCallback alRestaurar;

  @override
  ConsumerState<TarjetaCopias> createState() => _TarjetaCopiasState();
}

class _TarjetaCopiasState extends ConsumerState<TarjetaCopias> {
  /// Cuántas copias se muestran; el resto se pide con «Mostrar más».
  int _visibles = _copiasPorPagina;

  bool get conectado => widget.conectado;

  Future<void> _hacer(
    BuildContext context,
    WidgetRef ref,
    Future<void> Function() accion,
    String exito,
  ) async {
    await ejecutarAccion(context, accion, exito: exito);
    ref.invalidate(copiasProvider);
  }

  Future<void> _exportar(
    BuildContext context,
    WidgetRef ref,
    CopiaLocal copia,
  ) async {
    final destino = await getSaveLocation(
      suggestedName: 'bibliogest-copia-${copia.id.substring(0, 8)}.db',
      acceptedTypeGroups: [_archivosDeCopia],
    );
    if (destino == null || !context.mounted) return;
    final ruta = destino.path.toLowerCase().endsWith('.db')
        ? destino.path
        : '${destino.path}.db';
    await _hacer(
      context,
      ref,
      () => ref.read(localRepositoryProvider).exportarCopia(copia.id, ruta),
      'Copia guardada en $ruta',
    );
  }

  Future<void> _importar(BuildContext context, WidgetRef ref) async {
    final archivo = await openFile(acceptedTypeGroups: [_archivosDeCopia]);
    if (archivo == null || !context.mounted) return;
    await _hacer(
      context,
      ref,
      () => ref.read(localRepositoryProvider).importarCopia(archivo.path),
      'Copia importada',
    );
  }

  Future<void> _restaurar(
    BuildContext context,
    WidgetRef ref,
    CopiaLocal copia,
  ) async {
    final confirmado = await confirmarAccion(
      context,
      titulo: 'Restaurar copia',
      mensaje:
          'Los datos de este equipo se reemplazarán por los del '
          '${FormatoFecha.fechaHora(copia.creadaEn)}. Antes se guarda una copia '
          'de lo actual. Tendrás que iniciar sesión de nuevo. ¿Continuar?',
      etiquetaConfirmar: 'Restaurar',
    );
    if (!confirmado || !context.mounted) return;
    final exito = await ejecutarAccion(
      context,
      () => ref.read(localRepositoryProvider).restaurarCopia(copia.id),
      exito: 'Copia restaurada',
    );
    if (exito) {
      ref.invalidate(estadoLocalProvider);
      widget.alRestaurar();
    }
  }

  Future<void> _eliminar(
    BuildContext context,
    WidgetRef ref,
    CopiaLocal copia,
  ) async {
    final confirmado = await confirmarEliminar(
      context,
      titulo: 'Eliminar copia',
      mensaje:
          'La copia del ${FormatoFecha.fechaHora(copia.creadaEn)} no se podrá recuperar.',
    );
    if (!confirmado || !context.mounted) return;
    await _hacer(
      context,
      ref,
      () => ref.read(localRepositoryProvider).eliminarCopia(copia.id),
      'Copia eliminada',
    );
  }

  @override
  Widget build(BuildContext context) {
    final copias = ref.watch(copiasProvider);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Copias locales', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            Text(
              conectado
                  ? 'Se guardan solo en este equipo. Para restaurar una, primero '
                        'desconecta el equipo: conectado mandan los datos del servidor.'
                  : 'Se guardan solo en este equipo. Puedes exportarlas a otra '
                        'carpeta o a una memoria USB.',
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  onPressed: () => _hacer(
                    context,
                    ref,
                    ref.read(localRepositoryProvider).guardarCopia,
                    'Copia guardada',
                  ),
                  icon: const Icon(Icons.save_outlined),
                  label: const Text('Guardar copia ahora'),
                ),
                OutlinedButton.icon(
                  onPressed: () => _importar(context, ref),
                  icon: const Icon(Icons.upload_file_outlined),
                  label: const Text('Importar copia'),
                ),
              ],
            ),
            const SizedBox(height: 8),
            copias.when(
              loading: () => const LinearProgressIndicator(),
              error: (_, _) => const Text('No se pudieron cargar las copias.'),
              data: (datos) => datos.copias.isEmpty
                  ? const Text('Todavía no hay copias.')
                  : Column(
                      children: [
                        for (final copia in datos.copias.take(_visibles))
                          _fila(context, ref, copia),
                        if (datos.copias.length > _visibles)
                          TextButton(
                            onPressed: () =>
                                setState(() => _visibles += _copiasPorPagina),
                            child: Text(
                              'Mostrar más (${datos.copias.length - _visibles} restantes)',
                            ),
                          ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _fila(BuildContext context, WidgetRef ref, CopiaLocal copia) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(FormatoFecha.fechaHora(copia.creadaEn)),
      subtitle: Text(
        '${copia.descripcion} · '
        '${copia.conectado ? 'datos del servidor' : 'datos locales'}\n'
        'Usuarios: ${copia.usuarios} · Materiales: ${copia.materiales} · '
        'Préstamos: ${copia.prestamos}',
      ),
      isThreeLine: true,
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          IconButton(
            tooltip: conectado
                ? 'Desconecta el equipo para restaurar'
                : 'Restaurar',
            icon: const Icon(Icons.restore),
            onPressed: conectado ? null : () => _restaurar(context, ref, copia),
          ),
          IconButton(
            tooltip: 'Exportar',
            icon: const Icon(Icons.download_outlined),
            onPressed: () => _exportar(context, ref, copia),
          ),
          IconButton(
            tooltip: 'Eliminar',
            icon: const Icon(Icons.delete_outline),
            onPressed: () => _eliminar(context, ref, copia),
          ),
        ],
      ),
    );
  }
}
