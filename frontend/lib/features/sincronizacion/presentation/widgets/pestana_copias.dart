import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/core/utils/formato_fecha.dart';
import 'package:frontend/features/core/orden_grilla.dart';
import 'package:frontend/features/core/widgets/confirmacion.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/features/core/widgets/controles_paginacion.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/core/widgets/grilla_datos.dart';
import 'package:frontend/features/sincronizacion/data/models/copia_local.dart';
import 'package:frontend/features/sincronizacion/data/repositories/local_repository.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

const _archivosDeCopia = XTypeGroup(
  label: 'Copia de BiblioGest',
  extensions: ['db'],
);

/// Pestaña de copias de seguridad del equipo: guardar, exportar, importar,
/// restaurar y borrar, en una grilla con páginas.
class PestanaCopias extends ConsumerStatefulWidget {
  const PestanaCopias({
    super.key,
    required this.conectado,
    required this.alRestaurar,
  });

  /// Con servidor no se puede restaurar: mandan sus datos.
  final bool conectado;

  /// Se invoca al terminar de restaurar (los usuarios pueden ser otros).
  final VoidCallback alRestaurar;

  @override
  ConsumerState<PestanaCopias> createState() => _PestanaCopiasState();
}

class _PestanaCopiasState extends ConsumerState<PestanaCopias> {
  int _pagina = 1;
  int _tamano = 10;
  OrdenGrilla _orden = OrdenGrilla.ninguno;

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
    final cliente = ref.read(dioClientProvider);
    cliente.cambiandoDeDatos = true;
    try {
      final exito = await ejecutarAccion(
        context,
        () => ref.read(localRepositoryProvider).restaurarCopia(copia.id),
        exito: 'Copia restaurada',
      );
      if (exito) {
        ref.invalidate(estadoLocalProvider);
        widget.alRestaurar();
      }
    } finally {
      cliente.cambiandoDeDatos = false;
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

  /// Las copias son pocas y ya están en memoria: se ordenan aquí.
  List<CopiaLocal> _ordenadas(List<CopiaLocal> copias) {
    final criterio = switch (_orden.clave) {
      'fecha' => (CopiaLocal c) => c.creadaEn,
      'origen' => (CopiaLocal c) => c.descripcion.toLowerCase(),
      'datos' => (CopiaLocal c) => c.conectado ? 1 : 0,
      'usuarios' => (CopiaLocal c) => c.usuarios,
      'materiales' => (CopiaLocal c) => c.materiales,
      'prestamos' => (CopiaLocal c) => c.prestamos,
      _ => null,
    };
    if (criterio == null) return copias;
    final lista = [...copias]
      ..sort((a, b) => (criterio(a) as Comparable).compareTo(criterio(b)));
    return _orden.ascendente ? lista : lista.reversed.toList();
  }

  PaginaResultado<CopiaLocal> _paginar(List<CopiaLocal> copias) {
    copias = _ordenadas(copias);
    final totalPaginas = copias.isEmpty ? 1 : (copias.length / _tamano).ceil();
    final pagina = _pagina.clamp(1, totalPaginas);
    final desde = (pagina - 1) * _tamano;
    return PaginaResultado<CopiaLocal>(
      items: copias.skip(desde).take(_tamano).toList(),
      total: copias.length,
      pagina: pagina,
      tamano: _tamano,
      totalPaginas: totalPaginas,
    );
  }

  @override
  Widget build(BuildContext context) {
    final copias = ref.watch(copiasProvider);

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  conectado
                      ? 'Se guardan solo en este equipo. Para restaurar una, '
                            'primero desconecta el equipo: conectado mandan los '
                            'datos del servidor.'
                      : 'Se guardan solo en este equipo. Puedes exportarlas a '
                            'otra carpeta o a una memoria USB.',
                ),
              ),
              const SizedBox(width: 16),
              OutlinedButton.icon(
                onPressed: () => _importar(context, ref),
                icon: const Icon(Icons.upload_file_outlined),
                label: const Text('Importar copia'),
              ),
              const SizedBox(width: 12),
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
            ],
          ),
        ),
        Expanded(
          child: copias.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (_, _) =>
                const Center(child: Text('No se pudieron cargar las copias.')),
            data: (datos) {
              if (datos.copias.isEmpty) {
                return const Center(child: Text('Todavía no hay copias.'));
              }
              final pagina = _paginar(datos.copias);
              return Column(
                children: [
                  Expanded(
                    child: GrillaDatos<CopiaLocal>(
                      orden: _orden,
                      alOrdenar: (c) => setState(() {
                        _orden = _orden.alPulsar(c);
                        _pagina = 1;
                      }),
                      columnas: [
                        ColumnaGrilla(
                          titulo: 'Fecha',
                          clave: 'fecha',
                          celda: (c) =>
                              Text(FormatoFecha.fechaHora(c.creadaEn)),
                        ),
                        ColumnaGrilla(
                          titulo: 'Origen',
                          clave: 'origen',
                          celda: (c) => Text(c.descripcion),
                        ),
                        ColumnaGrilla(
                          titulo: 'Datos de',
                          clave: 'datos',
                          celda: (c) =>
                              Text(c.conectado ? 'Servidor' : 'Este equipo'),
                        ),
                        ColumnaGrilla(
                          titulo: 'Usuarios',
                          clave: 'usuarios',
                          numerica: true,
                          celda: (c) => Text('${c.usuarios}'),
                        ),
                        ColumnaGrilla(
                          titulo: 'Materiales',
                          clave: 'materiales',
                          numerica: true,
                          celda: (c) => Text('${c.materiales}'),
                        ),
                        ColumnaGrilla(
                          titulo: 'Préstamos',
                          clave: 'prestamos',
                          numerica: true,
                          celda: (c) => Text('${c.prestamos}'),
                        ),
                      ],
                      filas: pagina.items,
                      acciones: (c) => _acciones(context, ref, c),
                    ),
                  ),
                  ControlesPaginacion(
                    pagina: pagina,
                    alCambiarPagina: (p) => setState(() => _pagina = p),
                    alCambiarTamano: (t) => setState(() {
                      _tamano = t;
                      _pagina = 1;
                    }),
                  ),
                ],
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _acciones(BuildContext context, WidgetRef ref, CopiaLocal copia) {
    return Row(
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
    );
  }
}
