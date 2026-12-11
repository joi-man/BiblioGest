import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/features/reports/data/rango_rapido.dart';

void main() {
  // Jueves 1 de octubre de 2026, 15:00 en Paraguay.
  final jueves = DateTime.utc(2026, 10, 1, 18);

  void comprobar(RangoRapido rango, DateTime desde, DateTime hasta, [DateTime? ahora]) {
    final dias = rango.dias(ahora ?? jueves);
    expect(dias.desde, desde);
    expect(dias.hasta, hasta);
  }

  test('hoy y ayer son un solo día, también al cambiar de mes', () {
    comprobar(RangoRapido.hoy, DateTime(2026, 10, 1), DateTime(2026, 10, 1));
    comprobar(RangoRapido.ayer, DateTime(2026, 9, 30), DateTime(2026, 9, 30));
  });

  test('la semana va de lunes a domingo', () {
    comprobar(RangoRapido.estaSemana, DateTime(2026, 9, 28), DateTime(2026, 10, 4));
    comprobar(RangoRapido.semanaPasada, DateTime(2026, 9, 21), DateTime(2026, 9, 27));
  });

  test('el mes va del primero al último día', () {
    comprobar(RangoRapido.esteMes, DateTime(2026, 10, 1), DateTime(2026, 10, 31));
  });

  test('el día es el de Paraguay aunque en UTC ya sea el siguiente', () {
    // 2 de octubre 01:00 UTC todavía es 1 de octubre 22:00 en Paraguay.
    comprobar(
      RangoRapido.hoy,
      DateTime(2026, 10, 1),
      DateTime(2026, 10, 1),
      DateTime.utc(2026, 10, 2, 1),
    );
  });
}
