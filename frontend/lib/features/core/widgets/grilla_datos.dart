import 'package:flutter/material.dart';
import 'package:frontend/core/theme/colores_app.dart';
import 'package:frontend/features/core/orden_grilla.dart';

/// Una columna de [GrillaDatos]: su título y cómo dibujar la celda de cada fila.
class ColumnaGrilla<T> {
  const ColumnaGrilla({
    required this.titulo,
    required this.celda,
    this.numerica = false,
    this.clave,
  });

  final String titulo;

  /// Nombre con el que se pide ordenar por esta columna. Sin clave, la columna
  /// no se puede ordenar.
  final String? clave;
  final Widget Function(T fila) celda;

  /// Alinea el contenido a la derecha (cifras).
  final bool numerica;
}

/// Grilla de datos desplazable en ambos sentidos.
///
/// Solo dibuja; no sabe de filtros ni de páginas. Se adapta al ancho
/// disponible y, si las columnas no caben, permite desplazarse en horizontal.
class GrillaDatos<T> extends StatelessWidget {
  const GrillaDatos({
    super.key,
    required this.columnas,
    required this.filas,
    this.acciones,
    this.orden = OrdenGrilla.ninguno,
    this.alOrdenar,
  });

  /// Orden actual: se marca con una flecha en el título de su columna.
  final OrdenGrilla orden;

  /// Se llama con la clave de la columna cuyo título se pulsó. Sin esto, la
  /// grilla no ofrece ordenar.
  final ValueChanged<String>? alOrdenar;

  final List<ColumnaGrilla<T>> columnas;
  final List<T> filas;

  /// Última columna sin título con los botones de cada fila (por ejemplo un menú).
  final Widget Function(T fila)? acciones;

  @override
  Widget build(BuildContext context) {
    final colores = context.colores;
    final textos = Theme.of(context).textTheme;
    final indiceOrden = columnas.indexWhere(
      (c) => c.clave != null && c.clave == orden.clave,
    );

    return LayoutBuilder(
      builder: (context, restricciones) {
        return SingleChildScrollView(
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: ConstrainedBox(
              constraints: BoxConstraints(minWidth: restricciones.maxWidth),
              child: DataTable(
                headingRowHeight: 44,
                dataRowMinHeight: 56,
                dataRowMaxHeight: 64,
                columnSpacing: 24,
                horizontalMargin: 24,
                dividerThickness: 1,
                headingRowColor: WidgetStatePropertyAll(colores.superficie),
                headingTextStyle: textos.labelLarge?.copyWith(
                  color: colores.tintaSuave,
                  fontWeight: FontWeight.w600,
                ),
                sortColumnIndex: indiceOrden == -1 ? null : indiceOrden,
                sortAscending: orden.ascendente,
                columns: [
                  for (final columna in columnas)
                    DataColumn(
                      label: Text(columna.titulo),
                      numeric: columna.numerica,
                      tooltip: columna.clave != null && alOrdenar != null
                          ? 'Ordenar por ${columna.titulo}'
                          : null,
                      onSort: columna.clave != null && alOrdenar != null
                          ? (_, __) => alOrdenar!(columna.clave!)
                          : null,
                    ),
                  if (acciones != null)
                    const DataColumn(label: SizedBox.shrink()),
                ],
                rows: [
                  for (final fila in filas)
                    DataRow(
                      cells: [
                        for (final columna in columnas)
                          DataCell(columna.celda(fila)),
                        if (acciones != null) DataCell(acciones!(fila)),
                      ],
                    ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}
