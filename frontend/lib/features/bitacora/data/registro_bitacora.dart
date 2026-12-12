/// Una acción registrada en la bitácora de auditoría.
class RegistroBitacora {
  const RegistroBitacora({
    required this.id,
    required this.fecha,
    required this.accion,
    this.tabla,
    this.detalles,
    this.ip,
    this.persona = '',
    this.username = '',
  });

  final String id;
  final DateTime fecha;
  final String accion;
  final String? tabla;
  final Map<String, dynamic>? detalles;
  final String? ip;
  final String persona;
  final String username;

  factory RegistroBitacora.fromJson(Map<String, dynamic> json) =>
      RegistroBitacora(
        id: json['id'] as String,
        fecha: DateTime.parse(json['fecha_accion'] as String),
        accion: json['accion'] as String,
        tabla: json['tabla_afectada'] as String?,
        detalles: json['detalles'] as Map<String, dynamic>?,
        ip: json['ip_address'] as String?,
        persona: json['persona'] as String? ?? '',
        username: json['username'] as String? ?? '',
      );

  /// Nombre de la acción en lenguaje común; las desconocidas se muestran tal cual.
  static String nombreDeAccion(String accion) => switch (accion) {
    'LOGIN' => 'Inicio de sesión',
    'LOGIN_FAILED' => 'Intento de acceso fallido',
    'LOGOUT' => 'Cierre de sesión',
    'CREATE' => 'Creación',
    'UPDATE' => 'Modificación',
    'DELETE' => 'Eliminación',
    'PASSWORD_CHANGE' => 'Cambio de contraseña',
    'PASSWORD_RESET' => 'Contraseña restablecida',
    'PASSWORD_RESET_REQUEST' => 'Código de recuperación pedido',
    'MULTA_CREADA' => 'Multa registrada',
    'AJUSTE_CAMBIADO' => 'Ajuste cambiado',
    'PRESTAMO_POR_CESION' => 'Préstamo por cesión',
    'RESERVA_CEDIDA' => 'Reserva cedida',
    _ => accion,
  };

  String get accionTexto => nombreDeAccion(accion);

  /// Los detalles en una línea legible, por ejemplo `tipo: suspension, motivo: retraso`.
  String get detallesTexto {
    final d = detalles;
    if (d == null || d.isEmpty) return '';
    return d.entries.map((e) => '${e.key}: ${e.value}').join(', ');
  }
}
