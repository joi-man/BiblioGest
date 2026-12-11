/// Reglas que debe cumplir toda contraseña nueva.
///
/// Son las mismas que exige el servidor (`backend/app/core/politica_contrasena.py`):
/// si se cambian, hay que cambiarlas en los dos lados.
const longitudMinimaContrasena = 8;
const longitudMaximaContrasena = 72;

class ReglaContrasena {
  const ReglaContrasena(this.texto, this.cumple);

  /// Cómo se le muestra a la persona.
  final String texto;
  final bool Function(String contrasena) cumple;
}

final reglasContrasena = <ReglaContrasena>[
  ReglaContrasena(
    'Al menos $longitudMinimaContrasena caracteres',
    (c) => c.length >= longitudMinimaContrasena,
  ),
  ReglaContrasena('Una letra minúscula', (c) => c.contains(RegExp('[a-z]'))),
  ReglaContrasena('Una letra mayúscula', (c) => c.contains(RegExp('[A-Z]'))),
  ReglaContrasena('Un número', (c) => c.contains(RegExp(r'\d'))),
  ReglaContrasena(
    'Un símbolo (por ejemplo - # ! @ \$ %)',
    (c) => c.contains(RegExp(r'[^A-Za-z0-9\s]')),
  ),
  ReglaContrasena(
    'Sin espacios al inicio ni al final',
    (c) => c == c.trim(),
  ),
  ReglaContrasena(
    'No más de $longitudMaximaContrasena caracteres',
    (c) => c.length <= longitudMaximaContrasena,
  ),
];

/// Reglas que [contrasena] no cumple.
List<ReglaContrasena> reglasIncumplidas(String contrasena) =>
    reglasContrasena.where((r) => !r.cumple(contrasena)).toList();

/// Validador para un campo de contraseña nueva.
String? validarContrasenaNueva(String? valor) {
  final faltan = reglasIncumplidas(valor ?? '');
  if (faltan.isEmpty) return null;
  return 'Falta: ${faltan.first.texto.toLowerCase()}';
}
