import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/app/menu_lateral.dart';
import 'package:frontend/app/shell_navegacion.dart';
import 'package:frontend/core/local/modo_local.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:frontend/core/theme/tema_app.dart';
import 'package:frontend/features/core/widgets/menu_perfil.dart';
import 'package:frontend/features/sincronizacion/data/models/estado_local.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/indicador_modo_equipo.dart';
import 'package:shared_preferences/shared_preferences.dart';

EstadoLocal _estado({String? servidor, bool? conectado}) => EstadoLocal(
  configurado: true,
  servidorUrl: servidor,
  conectado: conectado,
  sincronizando: false,
  pendientes: 0,
  conflictos: 0,
  ultimaSincronizacion: null,
  ultimoError: null,
  requiereInicioDeSesion: false,
);

void main() {
  testWidgets('el menú lateral muestra siempre todos los títulos y se desplaza si no caben', (tester) async {
    tester.view.physicalSize = const Size(1280, 500);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      MaterialApp(
        theme: TemaApp.claro,
        home: Scaffold(
          body: Row(
            children: [
              MenuLateral(
                destinos: destinosPersonal,
                indice: 0,
                alSeleccionar: (_) {},
                encabezado: const Text('BiblioGest'),
                pie: const Icon(Icons.person),
              ),
            ],
          ),
        ),
      ),
    );

    expect(tester.takeException(), isNull);
    // Los de arriba se ven sin desplazarse, con su título aunque no estén activos.
    expect(find.text('Inicio'), findsOneWidget);
    expect(find.text('Materiales'), findsOneWidget);
    expect(find.text('Autores'), findsOneWidget);

    await tester.scrollUntilVisible(find.text('Multas'), 200);
    expect(find.text('Multas'), findsOneWidget);
  });

  testWidgets('el menú de perfil sigue abierto al cambiar entre modo claro y oscuro', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final preferencias = await SharedPreferences.getInstance();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [preferenciasProvider.overrideWithValue(preferencias)],
        child: MaterialApp(
          theme: TemaApp.claro,
          home: const Scaffold(body: Center(child: MenuPerfil())),
        ),
      ),
    );

    await tester.tap(find.byTooltip('Perfil'));
    await tester.pumpAndSettle();
    expect(find.text('Modo oscuro'), findsOneWidget);

    await tester.tap(find.text('Modo oscuro'));
    await tester.pumpAndSettle();

    expect(find.text('Modo claro'), findsOneWidget); // cambió y el menú sigue abierto
    expect(find.text('Cambiar contraseña'), findsOneWidget);
  });

  testWidgets('el inicio de sesión dice si el equipo está en local o sincronizado', (tester) async {
    Future<void> mostrar(EstadoLocal estado) async {
      modoLocalNotifier.iniciar(activo: true, requiereConfiguracion: false);
      addTearDown(() => modoLocalNotifier.iniciar(activo: false, requiereConfiguracion: false));
      await tester.pumpWidget(
        ProviderScope(
          key: UniqueKey(),
          overrides: [
            estadoLocalProvider.overrideWith((ref) => Stream.value(estado)),
          ],
          child: const MaterialApp(home: Scaffold(body: IndicadorModoEquipo())),
        ),
      );
      await tester.pumpAndSettle();
    }

    await mostrar(_estado());
    expect(find.text('Modo local'), findsOneWidget);

    await mostrar(_estado(servidor: 'https://x.test', conectado: true));
    expect(find.text('Sincronizado'), findsOneWidget);

    await mostrar(_estado(servidor: 'https://x.test', conectado: false));
    expect(find.text('Sincronizado · sin conexión'), findsOneWidget);
  });
}
