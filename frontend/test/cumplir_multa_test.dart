import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';
import 'package:frontend/features/multas/presentation/acciones_multa.dart';

class _RepoFalso extends MultaRepository {
  _RepoFalso() : super(Dio());
  final pedidos = <({String resolucion, int? monto})>[];

  @override
  Future<void> cumplir(
    String id, {
    required String resolucion,
    String? observaciones,
    int? monto,
  }) async => pedidos.add((resolucion: resolucion, monto: monto));
}

const _multa = Multa(
  id: '1',
  tipo: 'reposicion',
  motivo: 'perdido',
  estado: 'pendiente',
  vigente: true,
);

Future<_RepoFalso> _abrir(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1000, 1400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final repo = _RepoFalso();
  await tester.pumpWidget(
    ProviderScope(
      overrides: [multaRepositoryProvider.overrideWithValue(repo)],
      child: MaterialApp(
        theme: TemaApp.claro,
        home: Scaffold(
          body: Consumer(
            builder: (context, ref, _) => TextButton(
              onPressed: () => cumplirMulta(context, ref, _multa),
              child: const Text('abrir'),
            ),
          ),
        ),
      ),
    ),
  );
  await tester.tap(find.text('abrir'));
  await tester.pumpAndSettle();
  return repo;
}

void main() {
  testWidgets('ofrece cuatro formas, cada una con su explicación', (
    tester,
  ) async {
    await _abrir(tester);

    expect(find.text('Devolvió el mismo material'), findsOneWidget);
    expect(find.text('Entregó uno nuevo'), findsOneWidget);
    expect(find.text('Pagó el costo'), findsOneWidget);
    expect(find.text('Otra forma'), findsOneWidget);
    expect(find.text('Repuso el material'), findsNothing);
    expect(find.textContaining('mismo ejemplar'), findsOneWidget);
  });

  testWidgets('pagar el costo permite anotar el monto y se puede omitir', (
    tester,
  ) async {
    final repo = await _abrir(tester);

    await tester.tap(find.text('Pagó el costo'));
    await tester.pump();
    await tester.tap(find.text('Marcar cumplida'));
    await tester.pumpAndSettle();
    expect(repo.pedidos, [(resolucion: 'pago_costo', monto: null)]);
    repo.pedidos.clear();

    final repo2 = await _abrir(tester);
    await tester.tap(find.text('Pagó el costo'));
    await tester.pump();
    await tester.enterText(find.byType(TextField), '85000');
    await tester.tap(find.text('Marcar cumplida'));
    await tester.pumpAndSettle();

    expect(repo2.pedidos, [(resolucion: 'pago_costo', monto: 85000)]);
  });

  testWidgets('las otras formas no piden monto', (tester) async {
    final repo = await _abrir(tester);

    await tester.tap(find.text('Entregó uno nuevo'));
    await tester.pump();
    expect(find.byType(TextField), findsNothing);
    await tester.tap(find.text('Marcar cumplida'));
    await tester.pumpAndSettle();

    expect(repo.pedidos, [(resolucion: 'entrego_nuevo', monto: null)]);
  });

  test('el monto se muestra en guaraníes con puntos', () {
    expect(formatoGuaranies(85000), 'Gs. 85.000');
    expect(formatoGuaranies(1234567), 'Gs. 1.234.567');
    const pagada = Multa(
      id: '1',
      tipo: 'reposicion',
      motivo: 'perdido',
      estado: 'cumplida',
      vigente: false,
      resolucion: 'pago_costo',
      montoPagado: 85000,
    );
    expect(pagada.resolucionTexto, 'Pagó el costo (Gs. 85.000)');
    // Las multas viejas con "repuso" se leen como "entregó uno nuevo".
    expect(resolucionesMulta['repuso_material'], 'Entregó uno nuevo');
  });
}
