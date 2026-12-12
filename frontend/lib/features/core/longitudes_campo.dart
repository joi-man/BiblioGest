import 'package:flutter/services.dart';

/// Longitudes máximas que se pueden escribir, alineadas con lo que acepta el
/// servidor, para que nadie pegue un texto enorme que luego se rechace.
class LongitudesCampo {
  const LongitudesCampo._();

  static const int correo = 255;
  static const int usuario = 255; // en el acceso puede ser usuario o correo
  static const int contrasena = 72; // límite de la política de contraseñas
  static const int busqueda = 100;
  static const int url = 255;
  static const int motivo = 500;
  static const int dias = 3;
  static const int monto = 9; // guaraníes: hasta 999.999.999

  /// Tope para campos que no usan `CampoTexto`.
  static List<TextInputFormatter> hasta(int maximo) => [
    LengthLimitingTextInputFormatter(maximo),
  ];
}
