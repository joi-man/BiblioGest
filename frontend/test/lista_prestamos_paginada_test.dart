import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/loans/data/models/prestamo.dart';
import 'package:frontend/features/loans/presentation/providers/prestamos_provider.dart';
import 'package:frontend/features/loans/presentation/widgets/lista_prestamos.dart';
import 'package:intl/date_symbol_data_local.dart';

import 'ayudas/prestamo_de_prueba.dart';

void main() {
  setUpAll(() => initializeDateFormatting('es'));

  testWidgets('la lista de préstamos se recorre por páginas y vuelve a la primera al cambiar el filtro', (tester) async {
    tester.view.physicalSize = const Size(1200, 1400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    final pedidas = <int>[];
    var texto = const FiltroPrestamos(texto: '');
    late StateSetter cambiar;

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          prestamosProvider.overrideWith((ref, consulta) async {
            pedidas.add(consulta.pagina);
            return PaginaResultado<Prestamo>(
              items: [prestamoDePrueba(estado: 'devuelto')],
              total: 25,
              pagina: consulta.pagina,
              tamano: consulta.tamano,
              totalPaginas: 3,
            );
          }),
        ],
        child: MaterialApp(
          theme: TemaApp.claro,
          home: Scaffold(
            body: StatefulBuilder(
              builder: (context, setState) {
                cambiar = setState;
                return ListaPrestamos(filtro: texto, mensajeVacio: 'Nada');
              },
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('de 25'), findsOneWidget);
    expect(pedidas, [1]);

    await tester.tap(find.byTooltip('Página siguiente'));
    await tester.pumpAndSettle();
    expect(pedidas.last, 2);

    cambiar(() => texto = const FiltroPrestamos(texto: 'ana'));
    await tester.pumpAndSettle();
    expect(pedidas.last, 1); // otro filtro: primera página
  });
}
