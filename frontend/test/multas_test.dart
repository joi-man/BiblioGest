import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/presentation/aviso_multas.dart';
import 'package:frontend/features/multas/presentation/dialogo_multas.dart';
import 'package:frontend/features/multas/presentation/multas_provider.dart';
import 'package:intl/date_symbol_data_local.dart';

const _reposicion = Multa(
  id: '1',
  tipo: 'reposicion',
  motivo: 'perdido',
  estado: 'pendiente',
  vigente: true,
);

void main() {
  setUpAll(() => initializeDateFormatting('es'));

  testWidgets('el aviso del estudiante solo aparece si está restringido', (tester) async {
    Future<void> mostrar(ResumenMultas resumen) async {
      await tester.pumpWidget(
        ProviderScope(
          key: UniqueKey(),
          overrides: [misMultasProvider.overrideWith((ref) async => resumen)],
          child: const MaterialApp(home: Scaffold(body: AvisoMultas())),
        ),
      );
      await tester.pumpAndSettle();
    }

    await mostrar(const ResumenMultas(multas: []));
    expect(find.byIcon(Icons.gavel), findsNothing);

    await mostrar(
      const ResumenMultas(restriccion: 'Tiene una multa pendiente', multas: [_reposicion]),
    );
    expect(find.text('Tiene una multa pendiente'), findsOneWidget);
  });

  testWidgets('el personal ve la multa vigente y puede cumplirla o anularla', (tester) async {
    tester.view.physicalSize = const Size(1200, 1200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          multasDelUsuarioProvider('u1').overrideWith(
            (ref) async => const ResumenMultas(
              restriccion: 'Tiene una multa pendiente',
              multas: [_reposicion],
            ),
          ),
        ],
        child: MaterialApp(
          theme: TemaApp.claro,
          home: Builder(
            builder: (context) => TextButton(
              onPressed: () =>
                  abrirMultas(context, usuarioId: 'u1', nombre: 'Ana Prueba'),
              child: const Text('abrir'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('abrir'));
    await tester.pumpAndSettle();

    expect(find.text('Multas de Ana Prueba'), findsOneWidget);
    expect(find.text('Reposición · Vigente'), findsOneWidget);
    expect(find.byTooltip('Marcar como cumplida'), findsOneWidget);
    expect(find.byTooltip('Anular'), findsOneWidget);
  });
}
