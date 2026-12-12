import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/mensaje_error.dart';
import 'package:frontend/features/materials/data/models/material.dart';
import 'package:frontend/features/reports/data/reporte_repository.dart';

/// Historial de préstamos de un material: todas las veces que se prestó.
///
/// Se obtiene del reporte de préstamos filtrado por el código del material.
final historialMaterialProvider = FutureProvider.autoDispose
    .family<ResultadoReporte, String>((ref, codigo) {
      return ref
          .read(reporteRepositoryProvider)
          .consultar(
            TipoReporte.prestamos,
            ConsultaReporte(texto: codigo, tamano: 100),
          );
    });

class DialogoHistorialMaterial extends ConsumerWidget {
  const DialogoHistorialMaterial({super.key, required this.material});

  final MaterialBiblioteca material;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final historial = ref.watch(historialMaterialProvider(material.codigo));
    return AlertDialog(
      title: Text('Historial de "${material.titulo}" (${material.codigo})'),
      content: SizedBox(
        width: 920,
        height: 380,
        child: historial.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (e, _) => Center(child: Text(mensajeDeError(e))),
          data: (r) => r.pagina.items.isEmpty
              ? const Center(child: Text('Este material todavía no se prestó.'))
              : SingleChildScrollView(
                  child: SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: DataTable(
                      columns: [
                        for (final c in r.columnas) DataColumn(label: Text(c)),
                      ],
                      rows: [
                        for (final fila in r.pagina.items)
                          DataRow(
                            cells: [for (final c in fila) DataCell(Text(c))],
                          ),
                      ],
                    ),
                  ),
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
