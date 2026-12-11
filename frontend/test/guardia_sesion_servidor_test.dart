import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/app/auth_state.dart';
import 'package:frontend/features/auth/data/models/login_response.dart';
import 'package:frontend/features/auth/data/models/usuario.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/auth/presentation/widgets/guardia_sesion_servidor.dart';
import 'package:frontend/features/sincronizacion/data/models/estado_local.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

LoginResponse _sesion() => LoginResponse(
  accessToken: 'token',
  tokenType: 'bearer',
  usuario: const Usuario(
    id: '1',
    username: 'marta',
    correoElectronico: 'marta@prueba.com',
    numeroDocumento: '123',
    nombre: 'Marta',
    apellido: 'Gomez',
    rol: 'bibliotecario',
  ),
);

EstadoLocal _estado({String? sesionRechazada}) => EstadoLocal(
  configurado: true,
  servidorUrl: 'https://servidor',
  conectado: true,
  sincronizando: false,
  pendientes: 0,
  conflictos: 0,
  ultimaSincronizacion: null,
  ultimoError: null,
  requiereInicioDeSesion: sesionRechazada != null,
  sesionRechazada: sesionRechazada,
);

void main() {
  late StreamController<EstadoLocal> estados;
  late ProviderContainer contenedor;

  Future<void> montar(WidgetTester tester, {LoginResponse? sesion}) async {
    authStateNotifier.avisoAlLogin = null;
    estados = StreamController<EstadoLocal>();
    addTearDown(estados.close);
    contenedor = ProviderContainer(
      overrides: [
        sesionRestauradaProvider.overrideWithValue(sesion),
        estadoLocalProvider.overrideWith((ref) => estados.stream),
      ],
    );
    addTearDown(contenedor.dispose);
    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: contenedor,
        child: const Directionality(
          textDirection: TextDirection.ltr,
          child: GuardiaSesionServidor(child: SizedBox.expand()),
        ),
      ),
    );
  }

  testWidgets('si el servidor rechaza a la persona, cierra la sesión sin tocar nada', (tester) async {
    await montar(tester, sesion: _sesion());

    estados.add(_estado(sesionRechazada: 'El servidor ya no reconoce tu usuario o contraseña'));
    await tester.pump();

    expect(contenedor.read(authProvider).value, isNull);
    expect(authStateNotifier.avisoAlLogin, contains('ya no es válido'));
  });

  testWidgets('una cuenta suspendida muestra el motivo del servidor', (tester) async {
    await montar(tester, sesion: _sesion());

    estados.add(_estado(sesionRechazada: 'Tu cuenta está suspendida. Contacta al administrador.'));
    await tester.pump();

    expect(contenedor.read(authProvider).value, isNull);
    expect(authStateNotifier.avisoAlLogin, contains('suspendida'));
  });

  testWidgets('sin rechazo la sesión sigue abierta', (tester) async {
    await montar(tester, sesion: _sesion());

    estados.add(_estado());
    await tester.pump();

    expect(contenedor.read(authProvider).value, isNotNull);
    expect(authStateNotifier.avisoAlLogin, isNull);
  });

  testWidgets('sin sesión iniciada no avisa de nada', (tester) async {
    await montar(tester);

    estados.add(_estado(sesionRechazada: 'rechazada'));
    await tester.pump();

    expect(authStateNotifier.avisoAlLogin, isNull);
  });
}
