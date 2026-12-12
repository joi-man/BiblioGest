/// Una multa: sanción que impide pedir materiales mientras esté vigente.
class Multa {
  const Multa({
    required this.id,
    required this.tipo,
    required this.motivo,
    required this.estado,
    required this.vigente,
    this.descripcion,
    this.bloqueadoHasta,
    this.resolucion,
    this.montoPagado,
    this.observacionesResolucion,
    this.fechaCreacion,
    this.persona,
    this.username,
    this.numeroDocumento,
  });

  final String id;

  /// `reposicion` (hasta cumplirla) o `suspension` (hasta una fecha).
  final String tipo;
  final String motivo;
  final String estado;
  final bool vigente;
  final String? descripcion;
  final DateTime? bloqueadoHasta;
  final String? resolucion;

  /// Guaraníes pagados, solo si se cumplió pagando el costo.
  final double? montoPagado;
  final String? observacionesResolucion;
  final DateTime? fechaCreacion;

  /// Solo en la vista central: a quién pertenece.
  final String? persona;
  final String? username;
  final String? numeroDocumento;

  bool get esReposicion => tipo == 'reposicion';

  String get tipoTexto => esReposicion ? 'Reposición' : 'Suspensión';

  String get motivoTexto => switch (motivo) {
    'retraso' => 'Retraso',
    'dano_menor' => 'Daño menor',
    'dano_mayor' => 'Daño mayor',
    'perdido' => 'Material perdido',
    _ => 'Otro motivo',
  };

  /// Cómo se resolvió, en palabras; vacío si sigue pendiente.
  String get resolucionTexto => switch (resolucion) {
    null => '',
    'vencio_el_plazo' => 'Venció el plazo',
    'pago_costo' when montoPagado != null =>
      'Pagó el costo (${formatoGuaranies(montoPagado!)})',
    final r => resolucionesMulta[r] ?? '',
  };

  String get estadoTexto => switch (estado) {
    'cumplida' => 'Cumplida',
    'anulada' => 'Anulada',
    _ => vigente ? 'Vigente' : 'Vencida',
  };

  factory Multa.fromJson(Map<String, dynamic> json) => Multa(
    id: json['id'] as String,
    tipo: json['tipo'] as String,
    motivo: json['motivo'] as String,
    estado: json['estado'] as String,
    vigente: json['vigente'] as bool? ?? false,
    descripcion: json['descripcion'] as String?,
    bloqueadoHasta: _fecha(json['bloqueado_hasta']),
    resolucion: json['resolucion'] as String?,
    montoPagado: double.tryParse('${json['monto_pagado'] ?? ''}'),
    observacionesResolucion: json['observaciones_resolucion'] as String?,
    fechaCreacion: _fecha(json['fecha_creacion']),
    persona: json['persona'] as String?,
    username: json['username'] as String?,
    numeroDocumento: json['numero_documento'] as String?,
  );

  static DateTime? _fecha(Object? valor) =>
      valor == null ? null : DateTime.parse(valor as String).toLocal();
}

/// Las multas de una persona y, si no puede pedir materiales, el motivo.
class ResumenMultas {
  const ResumenMultas({required this.multas, this.restriccion});

  final String? restriccion;
  final List<Multa> multas;

  factory ResumenMultas.fromJson(Map<String, dynamic> json) => ResumenMultas(
    restriccion: json['restriccion'] as String?,
    multas: (json['multas'] as List)
        .map((m) => Multa.fromJson(m as Map<String, dynamic>))
        .toList(),
  );
}

/// Cómo se cumplió una multa de reposición, en palabras.
///
/// `repuso_material` ya no se ofrece (era lo mismo que "entregó uno nuevo"),
/// pero las multas viejas lo conservan y se muestran igual.
const resolucionesMulta = <String, String>{
  'devolvio_material': 'Devolvió el mismo material',
  'entrego_nuevo': 'Entregó uno nuevo',
  'pago_costo': 'Pagó el costo',
  'otra': 'Otra forma',
  'repuso_material': 'Entregó uno nuevo',
};

/// Lo que ve quien registra cómo se cumplió, debajo de cada opción.
const ayudaResolucionesMulta = <String, String>{
  'devolvio_material': 'Trajo el mismo ejemplar que faltaba o se daba por perdido.',
  'entrego_nuevo': 'Trajo otro ejemplar igual, comprado o conseguido por su cuenta.',
  'pago_costo': 'Pagó lo que cuesta el material. Hay que anotar el monto.',
  'otra': 'Cualquier otro arreglo con la institución.',
};

/// `85000` -> `Gs. 85.000` (guaraníes, sin decimales).
String formatoGuaranies(double monto) {
  final entero = monto.round().toString();
  final conPuntos = entero.replaceAllMapped(
    RegExp(r'\B(?=(\d{3})+(?!\d))'),
    (_) => '.',
  );
  return 'Gs. $conPuntos';
}
