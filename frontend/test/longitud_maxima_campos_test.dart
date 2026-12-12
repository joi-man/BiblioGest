import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Ningún campo de texto debe admitir texto sin límite: cada `TextField` o
/// `TextFormField` declara `maxLength` o `inputFormatters` (o es uno de los
/// campos compartidos, que ya traen su tope).
void main() {
  test('todos los campos de texto tienen una longitud máxima tipeable', () {
    final sinTope = <String>[];
    final compartidos = RegExp(
      r'widgets[\\/](campo_texto|campo_validado|campo_contrasena)\.dart$',
    );

    for (final archivo in Directory('lib')
        .listSync(recursive: true)
        .whereType<File>()
        .where((f) => f.path.endsWith('.dart'))) {
      if (compartidos.hasMatch(archivo.path)) continue;
      final texto = archivo.readAsStringSync();
      for (final m in RegExp(r'\b(TextFormField|TextField)\(').allMatches(texto)) {
        var i = m.end;
        var profundidad = 1;
        while (profundidad > 0 && i < texto.length) {
          if (texto[i] == '(') profundidad++;
          if (texto[i] == ')') profundidad--;
          i++;
        }
        final bloque = texto.substring(m.start, i);
        if (!bloque.contains('maxLength') && !bloque.contains('inputFormatters')) {
          final linea = '\n'.allMatches(texto.substring(0, m.start)).length + 1;
          sinTope.add('${archivo.path}:$linea');
        }
      }
    }

    expect(sinTope, isEmpty, reason: 'Campos sin longitud máxima: $sinTope');
  });
}
