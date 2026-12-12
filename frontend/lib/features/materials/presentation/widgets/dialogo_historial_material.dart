import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/theme/colores_app.dart';
import 'package:frontend/features/core/widgets/boton_exportar.dart';
import 'package:frontend/features/core/widgets/controles_paginacion.dart';
import 'package:frontend/features/core/widgets/estado_vacio.dart';
import 'package:frontend/features/core/widgets/grilla_datos.dart';
import 'package:frontend/features/core/widgets/valor_asincrono.dart';
import 'package:frontend/features/materials/data/models/material.dart';
import 'package:frontend/features/reports/data/reporte_repository.dart';
import 'package:frontend/features/reports/presentation/providers/reporte_provider.dart';

/// Columnas que juntan varios datos y el servidor no ordena.
const _noOrdenables = {'Materiales', 'Materiales pendientes'};

/// Historial de préstamos de un material: todas las veces que se prestó, con
/// orden por columna, paginación y exportación (usa el reporte de préstamos
/// filtrado por ese material).
class DialogoHistorialMaterial extends ConsumerStatefulWidget {
  const DialogoHistorialMaterial({super.key, required this.material});

  final MaterialBiblioteca material;

  @override
  ConsumerState<DialogoHistorialMaterial> createState() =>
      _DialogoHistorialMaterialState();
}

class _DialogoHistorialMaterialState
    extends ConsumerState<DialogoHistorialMaterial> {
  late ConsultaReporte _consulta = ConsultaReporte(
    materialId: widget.material.id,
    tamano: 10,
  );

  @override
  Widget build(BuildContext context) {
    final material = widget.material;
    final resultado = ref.watch(
      reporteProvider((tipo: TipoReporte.prestamos, consulta: _consulta)),
    );
    final tamano = MediaQuery.sizeOf(context);

    return Dialog(
      child: SizedBox(
        width: (tamano.width * 0.92).clamp(320, 1100).toDouble(),
        height: (tamano.height * 0.85).clamp(360, 720).toDouble(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 20, 16, 8),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Historial de préstamos',
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${material.titulo} (${material.codigo})',
                          style: Theme.of(context).textTheme.bodyMedium
                              ?.copyWith(color: context.colores.tintaSuave),
                        ),
                      ],
                    ),
                  ),
                  BotonExportar(
                    nombreBase: 'historial_${material.codigo}',
                    obtenerArchivo: (formato) => ref
                        .read(reporteRepositoryProvider)
                        .exportar(TipoReporte.prestamos, _consulta, formato),
                  ),
                  IconButton(
                    tooltip: 'Cerrar',
                    icon: const Icon(Icons.close),
                    onPressed: () => Navigator.pop(context),
                  ),
                ],
              ),
            ),
            const Divider(height: 1),
            Expanded(
              child: ValorAsincrono(
                valor: resultado,
                alReintentar: () => ref.invalidate(reporteProvider),
                construir: _tabla,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _tabla(ResultadoReporte resultado) {
    final pagina = resultado.pagina;
    if (pagina.items.isEmpty && pagina.total == 0) {
      return const EstadoVacio(
        titulo: 'Este material todavía no se prestó',
        detalle: 'Cuando se preste, aparecerá aquí.',
        icono: Icons.history,
      );
    }
    return Column(
      children: [
        Expanded(
          child: GrillaDatos<List<String>>(
            filas: pagina.items,
            orden: _consulta.orden,
            alOrdenar: (c) => setState(
              () => _consulta = _consulta.conOrden(_consulta.orden.alPulsar(c)),
            ),
            columnas: [
              for (var i = 0; i < resultado.columnas.length; i++)
                ColumnaGrilla<List<String>>(
                  titulo: resultado.columnas[i],
                  clave: _noOrdenables.contains(resultado.columnas[i])
                      ? null
                      : resultado.columnas[i],
                  celda: (fila) => ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 300),
                    child: Text(
                      fila[i],
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
            ],
          ),
        ),
        ControlesPaginacion(
          pagina: pagina,
          alCambiarPagina: (numero) =>
              setState(() => _consulta = _consulta.enPagina(numero)),
          alCambiarTamano: (tamano) =>
              setState(() => _consulta = _consulta.conTamano(tamano)),
        ),
      ],
    );
  }
}
