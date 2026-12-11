import 'package:frontend/core/utils/formato_fecha.dart';

/// Períodos que se eligen con un toque en los reportes.
///
/// Los días son los de Paraguay y la semana va de lunes a domingo.
enum RangoRapido {
  hoy('Hoy'),
  ayer('Ayer'),
  estaSemana('Esta semana'),
  semanaPasada('Semana pasada'),
  esteMes('Este mes');

  const RangoRapido(this.etiqueta);

  final String etiqueta;

  /// Primer y último día (ambos incluidos) del período, contado desde [ahora].
  ({DateTime desde, DateTime hasta}) dias([DateTime? ahora]) {
    final pared = FormatoFecha.enParaguay(ahora ?? DateTime.now());
    // DateTime(año, mes, día) acomoda solo los días que se salen del mes.
    DateTime dia(int desplazamiento) =>
        DateTime(pared.year, pared.month, pared.day + desplazamiento);
    final lunes = 1 - pared.weekday;

    return switch (this) {
      RangoRapido.hoy => (desde: dia(0), hasta: dia(0)),
      RangoRapido.ayer => (desde: dia(-1), hasta: dia(-1)),
      RangoRapido.estaSemana => (desde: dia(lunes), hasta: dia(lunes + 6)),
      RangoRapido.semanaPasada => (
        desde: dia(lunes - 7),
        hasta: dia(lunes - 1),
      ),
      RangoRapido.esteMes => (
        desde: DateTime(pared.year, pared.month),
        hasta: DateTime(pared.year, pared.month + 1, 0),
      ),
    };
  }
}
