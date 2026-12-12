import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'dio_client.dart';
import 'reintento_interceptor.dart';

/// Despierta al servidor apenas se abre el inicio de sesión.
///
/// El servidor gratuito se duerme tras un rato sin uso y tarda cerca de un
/// minuto en responder. Avisarle antes de que la persona termine de escribir su
/// contraseña hace que el ingreso no espere ese tiempo. Vale `true` cuando
/// respondió; si no pudo, vale `false` (el ingreso lo vuelve a intentar).
final servidorDespiertoProvider = FutureProvider.autoDispose<bool>((ref) async {
  final dio = ref.read(dioClientProvider).dio;
  try {
    await dio.get<void>(
      '/',
      options: Options(
        extra: {extraSinReintento: true},
        receiveTimeout: const Duration(seconds: 90),
      ),
    );
    return true;
  } catch (_) {
    return false;
  }
});
