import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/app/shell_navegacion.dart';

void main() {
  testWidgets('el menú lateral cabe en una ventana baja', (tester) async {
    tester.view.physicalSize = const Size(1280, 680);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      ProviderScope(
        child: MaterialApp(
          home: Scaffold(
            body: SizedBox(
              height: 680,
              child: NavigationRail(
                selectedIndex: 0,
                labelType: NavigationRailLabelType.selected,
                destinations: [
                  for (final d in destinosPersonal)
                    NavigationRailDestination(
                      icon: Icon(d.icono),
                      label: Text(d.etiqueta),
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );

    expect(tester.takeException(), isNull);
    expect(destinosPersonal.map((d) => d.etiqueta), contains('Multas'));
  });
}
