import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:frontend/features/core/politica_contrasena.dart';

/// Campo de contraseña con su propio botón para ver u ocultar lo escrito.
///
/// Cada campo se muestra u oculta por separado. Con [mostrarRequisitos] enseña,
/// mientras se escribe, qué reglas de la política ya se cumplen.
class CampoContrasena extends StatefulWidget {
  const CampoContrasena({
    super.key,
    required this.controlador,
    required this.etiqueta,
    this.validator,
    this.autofocus = false,
    this.alEnviar,
    this.mostrarRequisitos = false,
    this.decoracionBase,
  });

  final TextEditingController controlador;
  final String etiqueta;
  final String? Function(String?)? validator;
  final bool autofocus;
  final VoidCallback? alEnviar;
  final bool mostrarRequisitos;

  /// Para formularios que usan otro estilo de borde.
  final InputDecoration? decoracionBase;

  @override
  State<CampoContrasena> createState() => _CampoContrasenaState();
}

class _CampoContrasenaState extends State<CampoContrasena> {
  bool _oculta = true;

  @override
  Widget build(BuildContext context) {
    final base = widget.decoracionBase ?? const InputDecoration();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextFormField(
          controller: widget.controlador,
          obscureText: _oculta,
          inputFormatters: [
            LengthLimitingTextInputFormatter(LongitudesCampo.contrasena),
          ],
          autofocus: widget.autofocus,
          onFieldSubmitted: widget.alEnviar == null
              ? null
              : (_) => widget.alEnviar!(),
          decoration: base.copyWith(
            labelText: widget.etiqueta,
            prefixIcon: const Icon(Icons.lock_outline),
            suffixIcon: IconButton(
              tooltip: _oculta ? 'Mostrar contraseña' : 'Ocultar contraseña',
              icon: Icon(
                _oculta
                    ? Icons.visibility_outlined
                    : Icons.visibility_off_outlined,
              ),
              onPressed: () => setState(() => _oculta = !_oculta),
            ),
          ),
          validator: widget.validator,
        ),
        if (widget.mostrarRequisitos)
          ValueListenableBuilder<TextEditingValue>(
            valueListenable: widget.controlador,
            builder: (context, valor, _) =>
                RequisitosContrasena(contrasena: valor.text),
          ),
      ],
    );
  }
}

/// Lista de reglas de la política con una marca en las que ya se cumplen.
class RequisitosContrasena extends StatelessWidget {
  const RequisitosContrasena({super.key, required this.contrasena});

  final String contrasena;

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    final escribio = contrasena.isNotEmpty;

    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 8, 4, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (final regla in reglasContrasena)
            _fila(context, regla, escribio, colores),
        ],
      ),
    );
  }

  Widget _fila(
    BuildContext context,
    ReglaContrasena regla,
    bool escribio,
    ColorScheme colores,
  ) {
    final cumple = regla.cumple(contrasena);
    // Hasta que se empieza a escribir no se marca nada como mal.
    final color = !escribio
        ? colores.onSurfaceVariant
        : cumple
        ? Colors.green.shade700
        : colores.error;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 1),
      child: Row(
        children: [
          Icon(
            cumple && escribio
                ? Icons.check_circle_outline
                : Icons.radio_button_unchecked,
            size: 16,
            color: color,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              regla.texto,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: color),
            ),
          ),
        ],
      ),
    );
  }
}
