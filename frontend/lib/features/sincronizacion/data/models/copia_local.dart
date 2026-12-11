/// Una copia de seguridad de los datos de este equipo.
class CopiaLocal {
  const CopiaLocal({
    required this.id,
    required this.creadaEn,
    required this.motivo,
    required this.conectado,
    required this.usuarios,
    required this.materiales,
    required this.prestamos,
  });

  final String id;
  final DateTime creadaEn;
  final String motivo;

  /// Al hacerla, el equipo estaba conectado: son datos de un servidor.
  final bool conectado;
  final int usuarios;
  final int materiales;
  final int prestamos;

  /// Por qué se hizo, en palabras.
  String get descripcion => switch (motivo) {
    'manual' => 'Guardada a mano',
    'programada' => 'Automática periódica',
    'antes_de_conectar' => 'Antes de conectar con el servidor',
    'antes_de_desconectar' => 'Antes de desconectar del servidor',
    'antes_de_restaurar' => 'Antes de restaurar otra copia',
    'importada' => 'Importada de un archivo',
    _ => motivo,
  };

  factory CopiaLocal.fromJson(Map<String, dynamic> json) => CopiaLocal(
    id: json['id'] as String,
    creadaEn: DateTime.parse('${json['creada_en']}Z'),
    motivo: json['motivo'] as String,
    conectado: json['conectado'] as bool,
    usuarios: json['usuarios'] as int,
    materiales: json['materiales'] as int,
    prestamos: json['prestamos'] as int,
  );
}

/// Las copias del equipo y cuál guarda los datos propios de antes de conectarlo.
class CopiasDelEquipo {
  const CopiasDelEquipo({required this.copias, this.localPrevia});

  final List<CopiaLocal> copias;
  final String? localPrevia;

  factory CopiasDelEquipo.fromJson(Map<String, dynamic> json) =>
      CopiasDelEquipo(
        copias: (json['copias'] as List)
            .map((c) => CopiaLocal.fromJson(c))
            .toList(),
        localPrevia: json['copia_local_previa'] as String?,
      );
}
