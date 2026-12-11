import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/configuracion/inactividad_provider.dart';
import 'package:frontend/features/sincronizacion/data/models/copia_local.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/dialogo_desconectar.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/tarjeta_copias.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _copia = CopiaLocal(
  id: '20261010-120000-000000_manual',
  creadaEn: DateTime.utc(2026, 10, 10, 12),
  motivo: 'manual',
  conectado: false,
  usuarios: 1,
  materiales: 4,
  prestamos: 2,
);

Future<void> _mostrarTarjeta(WidgetTester tester, {required bool conectado}) async {
  tester.view.physicalSize = const Size(1200, 900);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        copiasProvider.overrideWith((ref) async => CopiasDelEquipo(copias: [_copia])),
      ],
      child: MaterialApp(
        theme: TemaApp.claro,
        home: Scaffold(body: TarjetaCopias(conectado: conectado, alRestaurar: () {})),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

IconButton _botonRestaurar(WidgetTester tester) =>
    tester.widget<IconButton>(find.widgetWithIcon(IconButton, Icons.restore));

/// Abre el diálogo de desconexión y devuelve dónde quedará la respuesta.
Future<List<bool?>> _abrirDialogo(WidgetTester tester, {required bool hayDatosLocales}) async {
  final respuestas = <bool?>[];
  await tester.pumpWidget(
    MaterialApp(
      theme: TemaApp.claro,
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () async => respuestas.add(
            await preguntarDatosAlDesconectar(context, hayDatosLocales: hayDatosLocales),
          ),
          child: const Text('abrir'),
        ),
      ),
    ),
  );
  await tester.tap(find.text('abrir'));
  await tester.pumpAndSettle();
  return respuestas;
}

void main() {
  setUpAll(() => initializeDateFormatting('es'));

  testWidgets('conectado al servidor no se puede restaurar una copia', (tester) async {
    await _mostrarTarjeta(tester, conectado: true);

    expect(_botonRestaurar(tester).onPressed, isNull);
    expect(find.textContaining('primero desconecta'), findsOneWidget);
  });

  testWidgets('en local sí se puede restaurar', (tester) async {
    await _mostrarTarjeta(tester, conectado: false);

    expect(_botonRestaurar(tester).onPressed, isNotNull);
  });

  testWidgets('al desconectar se puede elegir volver a los datos locales', (tester) async {
    final respuestas = await _abrirDialogo(tester, hayDatosLocales: true);

    await tester.tap(find.text('Con mis datos locales'));
    await tester.pump();
    await tester.tap(find.text('Desconectar'));
    await tester.pumpAndSettle();

    expect(respuestas, [true]);
  });

  testWidgets('sin datos locales previos solo se puede seguir con los del servidor', (tester) async {
    final respuestas = await _abrirDialogo(tester, hayDatosLocales: false);

    await tester.tap(find.text('Con mis datos locales'));
    await tester.pump();
    await tester.tap(find.text('Desconectar'));
    await tester.pumpAndSettle();

    expect(respuestas, [false]);
  });

  test('los minutos de inactividad elegidos se recuerdan', () async {
    SharedPreferences.setMockInitialValues({});
    final preferencias = await SharedPreferences.getInstance();
    ProviderContainer nuevo() => ProviderContainer(
      overrides: [preferenciasProvider.overrideWithValue(preferencias)],
    );

    final primero = nuevo();
    expect(primero.read(inactividadProvider), 10);
    await primero.read(inactividadProvider.notifier).elegir(30);

    expect(nuevo().read(inactividadProvider), 30);
  });
}
