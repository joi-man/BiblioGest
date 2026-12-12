import 'package:flutter/foundation.dart';

/// Columna por la que está ordenada una grilla y en qué sentido.
///
/// Sin columna, la grilla muestra el orden habitual de su listado. Tiene
/// igualdad por valor para que formar parte de una consulta no rompa el caché.
@immutable
class OrdenGrilla {
  const OrdenGrilla([this.clave, this.ascendente = true]);

  /// Sin orden elegido.
  static const OrdenGrilla ninguno = OrdenGrilla();

  final String? clave;
  final bool ascendente;

  /// Qué orden resulta de pulsar el título de la columna [columna]: una columna
  /// nueva empieza ascendente; la que ya estaba cambia de sentido.
  OrdenGrilla alPulsar(String columna) => clave == columna
      ? OrdenGrilla(columna, !ascendente)
      : OrdenGrilla(columna);

  /// Parámetros de la consulta al servidor (`orden` y `direccion`).
  Map<String, dynamic> get parametros => clave == null
      ? const {}
      : {'orden': clave, 'direccion': ascendente ? 'asc' : 'desc'};

  @override
  bool operator ==(Object other) =>
      other is OrdenGrilla &&
      other.clave == clave &&
      other.ascendente == ascendente;

  @override
  int get hashCode => Object.hash(clave, ascendente);
}
