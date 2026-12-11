import 'package:flutter/material.dart';

/// Pregunta con qué datos seguir al dejar de usar el servidor.
///
/// Devuelve `true` para volver a los datos locales, `false` para seguir con los
/// del servidor y `null` si la persona cancela.
Future<bool?> preguntarDatosAlDesconectar(
  BuildContext context, {
  required bool hayDatosLocales,
}) {
  return showDialog<bool>(
    context: context,
    builder: (_) => _DialogoDesconectar(hayDatosLocales: hayDatosLocales),
  );
}

class _DialogoDesconectar extends StatefulWidget {
  const _DialogoDesconectar({required this.hayDatosLocales});

  final bool hayDatosLocales;

  @override
  State<_DialogoDesconectar> createState() => _DialogoDesconectarState();
}

class _DialogoDesconectarState extends State<_DialogoDesconectar> {
  bool _volverALocales = false;

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Trabajar solo en este equipo'),
      content: SizedBox(
        width: 460,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('¿Con qué datos quieres seguir?'),
            const SizedBox(height: 8),
            RadioListTile<bool>(
              value: false,
              groupValue: _volverALocales,
              onChanged: (v) => setState(() => _volverALocales = v!),
              title: const Text('Con los datos del servidor'),
              subtitle: const Text('Tal como están ahora en este equipo.'),
            ),
            RadioListTile<bool>(
              value: true,
              groupValue: _volverALocales,
              onChanged: widget.hayDatosLocales
                  ? (v) => setState(() => _volverALocales = v!)
                  : null,
              title: const Text('Con mis datos locales'),
              subtitle: Text(
                widget.hayDatosLocales
                    ? 'Los que tenía este equipo antes de conectarse.'
                    : 'Este equipo no tenía datos propios antes de conectarse.',
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Antes se intenta enviar lo pendiente y se guarda una copia.',
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(context, _volverALocales),
          child: const Text('Desconectar'),
        ),
      ],
    );
  }
}
