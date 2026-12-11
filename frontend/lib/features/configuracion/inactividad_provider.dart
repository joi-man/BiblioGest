import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Minutos por defecto sin actividad antes de cerrar la sesión.
///
/// Se puede cambiar al compilar (`--dart-define=INACTIVIDAD_MINUTOS=1`).
const minutosInactividadPorDefecto = int.fromEnvironment(
  'INACTIVIDAD_MINUTOS',
  defaultValue: 10,
);

const _clave = 'inactividad_minutos';

/// Minutos de inactividad elegidos para este equipo (o este navegador).
final inactividadProvider = StateNotifierProvider<InactividadNotifier, int>(
  (ref) => InactividadNotifier(ref.watch(preferenciasProvider)),
);

class InactividadNotifier extends StateNotifier<int> {
  InactividadNotifier(this._preferencias)
    : super(_preferencias.getInt(_clave) ?? minutosInactividadPorDefecto);

  final SharedPreferences _preferencias;

  Future<void> elegir(int minutos) async {
    state = minutos;
    await _preferencias.setInt(_clave, minutos);
  }
}
