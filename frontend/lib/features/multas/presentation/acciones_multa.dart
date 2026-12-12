import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';

/// Pregunta cómo se cumplió la multa (y cuánto se pagó, si fue en dinero) y la
/// marca como cumplida. Devuelve `true` si se cumplió.
Future<bool> cumplirMulta(
  BuildContext context,
  WidgetRef ref,
  Multa multa,
) async {
  final elegido = await showDialog<({String resolucion, int? monto})>(
    context: context,
    builder: (_) => const _DialogoCumplir(),
  );
  if (elegido == null || !context.mounted) return false;
  return ejecutarAccion(
    context,
    () => ref
        .read(multaRepositoryProvider)
        .cumplir(multa.id, resolucion: elegido.resolucion, monto: elegido.monto),
    exito: 'Multa cumplida',
  );
}

class _DialogoCumplir extends StatefulWidget {
  const _DialogoCumplir();

  @override
  State<_DialogoCumplir> createState() => _DialogoCumplirState();
}

class _DialogoCumplirState extends State<_DialogoCumplir> {
  final _monto = TextEditingController();
  String? _resolucion;
  String? _error;

  @override
  void dispose() {
    _monto.dispose();
    super.dispose();
  }

  void _aceptar() {
    final resolucion = _resolucion;
    if (resolucion == null) {
      setState(() => _error = 'Elige cómo se cumplió');
      return;
    }
    int? monto;
    if (resolucion == 'pago_costo') {
      monto = int.tryParse(_monto.text.trim());
      if (monto == null || monto <= 0) {
        setState(() => _error = 'Indica el monto que se pagó');
        return;
      }
    }
    Navigator.pop(context, (resolucion: resolucion, monto: monto));
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('¿Cómo se cumplió?'),
      content: SizedBox(
        width: 420,
        child: SingleChildScrollView(
          child: RadioGroup<String>(
            groupValue: _resolucion,
            onChanged: (v) => setState(() {
              _resolucion = v;
              _error = null;
            }),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (final e in ayudaResolucionesMulta.entries)
                  RadioListTile<String>(
                    value: e.key,
                    contentPadding: EdgeInsets.zero,
                    title: Text(resolucionesMulta[e.key]!),
                    subtitle: Text(e.value),
                  ),
                if (_resolucion == 'pago_costo')
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: TextField(
                      controller: _monto,
                      autofocus: true,
                      keyboardType: TextInputType.number,
                      maxLength: LongitudesCampo.monto,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: const InputDecoration(
                        labelText: 'Monto pagado',
                        prefixText: 'Gs. ',
                        counterText: '',
                      ),
                      onSubmitted: (_) => _aceptar(),
                    ),
                  ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _error!,
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.error,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancelar'),
        ),
        FilledButton(onPressed: _aceptar, child: const Text('Marcar cumplida')),
      ],
    );
  }
}

/// Pide el motivo y anula la multa. Devuelve `true` si se anuló.
Future<bool> anularMulta(
  BuildContext context,
  WidgetRef ref,
  Multa multa,
) async {
  final controlador = TextEditingController();
  final motivo = await showDialog<String>(
    context: context,
    builder: (contexto) => AlertDialog(
      title: const Text('Anular multa'),
      content: TextField(
        controller: controlador,
        autofocus: true,
        maxLength: LongitudesCampo.motivo,
        decoration: const InputDecoration(labelText: 'Motivo (obligatorio)'),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(contexto),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: () {
            if (controlador.text.trim().length >= 3) {
              Navigator.pop(contexto, controlador.text.trim());
            }
          },
          child: const Text('Anular'),
        ),
      ],
    ),
  );
  controlador.dispose();
  if (motivo == null || !context.mounted) return false;
  return ejecutarAccion(
    context,
    () => ref.read(multaRepositoryProvider).anular(multa.id, motivo: motivo),
    exito: 'Multa anulada',
  );
}
