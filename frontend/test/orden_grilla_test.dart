import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/auth/presentation/providers/usuarios_paginados_provider.dart';
import 'package:frontend/features/core/orden_grilla.dart';
import 'package:frontend/features/core/widgets/grilla_datos.dart';

void main() {
  group('OrdenGrilla', () {
    test('una columna nueva empieza ascendente y al repetirla cambia de sentido', () {
      var orden = OrdenGrilla.ninguno.alPulsar('nombre');
      expect(orden.clave, 'nombre');
      expect(orden.ascendente, isTrue);

      orden = orden.alPulsar('nombre');
      expect(orden.ascendente, isFalse);

      orden = orden.alPulsar('nombre');
      expect(orden.ascendente, isTrue);
    });

    test('al cambiar de columna vuelve a ascendente', () {
      final orden = const OrdenGrilla('nombre', false).alPulsar('rol');
      expect(orden, const OrdenGrilla('rol'));
    });

    test('manda al servidor orden y direccion, y nada si no hay orden', () {
      expect(OrdenGrilla.ninguno.parametros, isEmpty);
      expect(const OrdenGrilla('rol', false).parametros, {
        'orden': 'rol',
        'direccion': 'desc',
      });
      expect(const OrdenGrilla('rol').parametros, {
        'orden': 'rol',
        'direccion': 'asc',
      });
    });

    test('ordenar vuelve a la primera página y cuenta como otra consulta', () {
      const consulta = ConsultaUsuarios(pagina: 3);
      final ordenada = consulta.conOrden(const OrdenGrilla('rol'));

      expect(ordenada.pagina, 1);
      expect(ordenada, isNot(consulta));
      expect(ordenada, consulta.conOrden(const OrdenGrilla('rol')));
      // Cambiar de página o de filtro conserva el orden elegido.
      expect(ordenada.enPagina(2).orden, const OrdenGrilla('rol'));
      expect(ordenada.conFiltros(texto: 'ana').orden, const OrdenGrilla('rol'));
    });
  });

  group('GrillaDatos', () {
    Widget grilla({
      OrdenGrilla orden = OrdenGrilla.ninguno,
      ValueChanged<String>? alOrdenar,
    }) {
      return MaterialApp(
        theme: TemaApp.claro,
        home: Scaffold(
          body: GrillaDatos<String>(
            filas: const ['uno', 'dos'],
            orden: orden,
            alOrdenar: alOrdenar,
            columnas: [
              ColumnaGrilla(
                titulo: 'Nombre',
                clave: 'nombre',
                celda: (f) => Text(f),
              ),
              ColumnaGrilla(titulo: 'Detalle', celda: (f) => Text('$f!')),
            ],
            acciones: (f) => const SizedBox.shrink(),
          ),
        ),
      );
    }

    testWidgets('al pulsar el título de una columna ordenable avisa su clave', (
      tester,
    ) async {
      final pedidas = <String>[];
      await tester.pumpWidget(grilla(alOrdenar: pedidas.add));

      await tester.tap(find.text('Nombre'));
      await tester.pump();

      expect(pedidas, ['nombre']);
    });

    testWidgets('una columna sin clave no se puede ordenar', (tester) async {
      final pedidas = <String>[];
      await tester.pumpWidget(grilla(alOrdenar: pedidas.add));

      await tester.tap(find.text('Detalle'));
      await tester.pump();

      expect(pedidas, isEmpty);
    });

    testWidgets('marca con una flecha la columna ordenada y su sentido', (
      tester,
    ) async {
      await tester.pumpWidget(
        grilla(orden: const OrdenGrilla('nombre', false), alOrdenar: (_) {}),
      );

      final tabla = tester.widget<DataTable>(find.byType(DataTable));
      expect(tabla.sortColumnIndex, 0);
      expect(tabla.sortAscending, isFalse);
    });

    testWidgets('sin orden elegido no marca ninguna columna', (tester) async {
      await tester.pumpWidget(grilla(alOrdenar: (_) {}));

      final tabla = tester.widget<DataTable>(find.byType(DataTable));
      expect(tabla.sortColumnIndex, isNull);
    });
  });
}
