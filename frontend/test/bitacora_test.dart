import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/bitacora/data/registro_bitacora.dart';
import 'package:frontend/features/bitacora/presentation/bitacora_provider.dart';
import 'package:frontend/features/bitacora/presentation/bitacora_screen.dart';
import 'package:intl/date_symbol_data_local.dart';

void main() {
  setUpAll(() => initializeDateFormatting('es'));

  testWidgets('la bitácora muestra quién hizo qué, con nombres comunes para las acciones', (tester) async {
    tester.view.physicalSize = const Size(1400, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    final registros = [
      RegistroBitacora(
        id: '1',
        fecha: DateTime.utc(2026, 10, 10, 15),
        accion: 'MULTA_CREADA',
        tabla: 'multas',
        detalles: const {'tipo': 'suspension', 'motivo': 'retraso'},
        ip: '10.0.0.5',
        persona: 'Ana Prueba',
        username: 'ana',
      ),
      RegistroBitacora(
        id: '2',
        fecha: DateTime.utc(2026, 10, 10, 14),
        accion: 'LOGIN_FAILED',
      ),
    ];

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          bitacoraProvider.overrideWith(
            (ref, consulta) async => PaginaResultado(
              items: registros,
              total: 2,
              pagina: 1,
              tamano: 10,
              totalPaginas: 1,
            ),
          ),
          accionesBitacoraProvider.overrideWith(
            (ref) async => ['LOGIN_FAILED', 'MULTA_CREADA'],
          ),
        ],
        child: MaterialApp(theme: TemaApp.claro, home: const BitacoraScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Bitácora'), findsOneWidget);
    expect(find.text('Multa registrada'), findsOneWidget);
    expect(find.text('Intento de acceso fallido'), findsOneWidget);
    expect(find.text('Ana Prueba'), findsOneWidget);
    expect(find.text('tipo: suspension, motivo: retraso'), findsOneWidget);
    expect(find.text('Rango de fechas'), findsOneWidget);
  });
}
