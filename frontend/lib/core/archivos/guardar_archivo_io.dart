import 'dart:io';
import 'dart:typed_data';

import 'package:file_selector/file_selector.dart';

/// Guarda [contenido] y devuelve la ruta del archivo, o `null` si la persona
/// cerró la ventana sin elegir dónde.
///
/// En escritorio (Windows, Linux, macOS) abre la ventana "Guardar como" para
/// elegir la carpeta y el nombre, como lo hace el navegador. En el teléfono
/// escribe en la carpeta Descargas.
///
/// En Descargas, si ya existe un archivo con ese nombre agrega un número
/// (`nombre (2).ext`) para no sobrescribirlo.
Future<String?> guardarArchivo(
  Uint8List contenido,
  String nombre,
  String tipoContenido,
) async {
  if (Platform.isWindows || Platform.isLinux || Platform.isMacOS) {
    return _guardarEligiendoDestino(contenido, nombre);
  }
  final carpeta = _carpetaDescargas();
  final archivo = _rutaLibre(carpeta, nombre);
  await archivo.writeAsBytes(contenido);
  return archivo.path;
}

Future<String?> _guardarEligiendoDestino(
  Uint8List contenido,
  String nombre,
) async {
  final punto = nombre.lastIndexOf('.');
  final extension = punto == -1 ? '' : nombre.substring(punto + 1);
  final destino = await getSaveLocation(
    suggestedName: nombre,
    acceptedTypeGroups: [
      if (extension.isNotEmpty)
        XTypeGroup(label: extension.toUpperCase(), extensions: [extension]),
    ],
  );
  if (destino == null) return null;
  // Si la persona escribió el nombre sin extensión, se la agregamos.
  final ruta =
      extension.isEmpty || destino.path.toLowerCase().endsWith('.$extension')
      ? destino.path
      : '${destino.path}.$extension';
  await File(ruta).writeAsBytes(contenido);
  return ruta;
}

/// Carpeta Descargas del usuario; si no existe usa la carpeta temporal.
Directory _carpetaDescargas() {
  final inicio =
      Platform.environment['USERPROFILE'] ?? Platform.environment['HOME'];
  if (inicio != null) {
    final descargas = Directory('$inicio${Platform.pathSeparator}Downloads');
    if (descargas.existsSync()) return descargas;
  }
  return Directory.systemTemp;
}

File _rutaLibre(Directory carpeta, String nombre) {
  final punto = nombre.lastIndexOf('.');
  final base = punto == -1 ? nombre : nombre.substring(0, punto);
  final extension = punto == -1 ? '' : nombre.substring(punto);

  var archivo = File('${carpeta.path}${Platform.pathSeparator}$nombre');
  for (var numero = 2; archivo.existsSync(); numero++) {
    archivo = File(
      '${carpeta.path}${Platform.pathSeparator}$base ($numero)$extension',
    );
  }
  return archivo;
}
