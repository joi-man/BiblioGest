import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/utils/formato_fecha.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/data/multa_repository.dart';
import 'package:frontend/features/multas/presentation/acciones_multa.dart';
import 'package:frontend/features/multas/presentation/multas_provider.dart';

/// Multas de una persona: ver su estado, registrar una nueva, cumplirla o anularla.
Future<void> abrirMultas(
  BuildContext context, {
  required String usuarioId,
  required String nombre,
  VoidCallback? alCambiar,
}) {
  return showDialog<void>(
    context: context,
    builder: (_) =>
        _DialogoMultas(usuarioId: usuarioId, nombre: nombre, alCambiar: alCambiar),
  );
}

class _DialogoMultas extends ConsumerStatefulWidget {
  const _DialogoMultas({
    required this.usuarioId,
    required this.nombre,
    this.alCambiar,
  });

  final String usuarioId;
  final String nombre;
  final VoidCallback? alCambiar;

  @override
  ConsumerState<_DialogoMultas> createState() => _DialogoMultasState();
}

class _DialogoMultasState extends ConsumerState<_DialogoMultas> {
  bool _creando = false;
  String _tipo = 'reposicion';
  String _motivo = 'perdido';
  final _dias = TextEditingController(text: '7');
  final _descripcion = TextEditingController();

  @override
  void dispose() {
    _dias.dispose();
    _descripcion.dispose();
    super.dispose();
  }

  Future<void> _hacer(Future<void> Function() accion, String exito) async {
    final bien = await ejecutarAccion(context, accion, exito: exito);
    if (!bien) return;
    ref.invalidate(multasDelUsuarioProvider(widget.usuarioId));
    widget.alCambiar?.call();
    if (mounted) setState(() => _creando = false);
  }

  Future<void> _registrar() async {
    final dias = int.tryParse(_dias.text.trim());
    await _hacer(
      () => ref
          .read(multaRepositoryProvider)
          .crear(
            usuarioId: widget.usuarioId,
            tipo: _tipo,
            motivo: _motivo,
            descripcion: _descripcion.text.trim(),
            dias: _tipo == 'suspension' ? dias : null,
          ),
      'Multa registrada',
    );
  }

  Future<void> _tras(Future<bool> accion) async {
    if (!await accion) return;
    ref.invalidate(multasDelUsuarioProvider(widget.usuarioId));
    widget.alCambiar?.call();
  }

  @override
  Widget build(BuildContext context) {
    final resumen = ref.watch(multasDelUsuarioProvider(widget.usuarioId));

    return AlertDialog(
      title: Text('Multas de ${widget.nombre}'),
      content: SizedBox(
        width: 560,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              resumen.when(
                loading: () => const LinearProgressIndicator(),
                error: (_, _) => const Text('No se pudieron cargar las multas.'),
                data: _contenido,
              ),
              const Divider(height: 32),
              if (_creando) _formulario() else _botonNueva(),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cerrar'),
        ),
      ],
    );
  }

  Widget _contenido(ResumenMultas datos) {
    final colores = Theme.of(context).colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: datos.restriccion == null
                ? colores.surfaceContainerHighest
                : colores.errorContainer,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            datos.restriccion ?? 'Sin restricciones: puede pedir materiales.',
          ),
        ),
        const SizedBox(height: 12),
        if (datos.multas.isEmpty) const Text('No tiene multas registradas.'),
        for (final multa in datos.multas) _fila(multa),
      ],
    );
  }

  Widget _fila(Multa multa) {
    final detalle = [
      multa.motivoTexto,
      if (multa.tipo == 'suspension' && multa.bloqueadoHasta != null)
        'hasta ${FormatoFecha.fechaHora(multa.bloqueadoHasta!)}',
      if (multa.resolucion != null) resolucionesMulta[multa.resolucion] ?? '',
      if (multa.descripcion != null && multa.descripcion!.isNotEmpty)
        multa.descripcion!,
    ].where((t) => t.isNotEmpty).join(' · ');

    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(
        multa.vigente ? Icons.gavel : Icons.check_circle_outline,
        color: multa.vigente ? Theme.of(context).colorScheme.error : null,
      ),
      title: Text('${multa.tipoTexto} · ${multa.estadoTexto}'),
      subtitle: Text(detalle),
      trailing: multa.estado == 'pendiente'
          ? Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (multa.esReposicion)
                  IconButton(
                    tooltip: 'Marcar como cumplida',
                    icon: const Icon(Icons.task_alt),
                    onPressed: () => _tras(cumplirMulta(context, ref, multa)),
                  ),
                IconButton(
                  tooltip: 'Anular',
                  icon: const Icon(Icons.block),
                  onPressed: () => _tras(anularMulta(context, ref, multa)),
                ),
              ],
            )
          : null,
    );
  }

  Widget _botonNueva() {
    return Align(
      alignment: Alignment.centerLeft,
      child: OutlinedButton.icon(
        onPressed: () => setState(() => _creando = true),
        icon: const Icon(Icons.add),
        label: const Text('Registrar multa'),
      ),
    );
  }

  Widget _formulario() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Nueva multa', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: 8),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(
              value: 'reposicion',
              label: Text('Reposición'),
              icon: Icon(Icons.inventory_2_outlined),
            ),
            ButtonSegment(
              value: 'suspension',
              label: Text('Suspensión'),
              icon: Icon(Icons.timer_outlined),
            ),
          ],
          selected: {_tipo},
          onSelectionChanged: (s) => setState(() => _tipo = s.first),
        ),
        const SizedBox(height: 4),
        Text(
          _tipo == 'reposicion'
              ? 'No podrá pedir materiales hasta que se marque como cumplida.'
              : 'No podrá pedir materiales durante los días indicados.',
          style: Theme.of(context).textTheme.bodySmall,
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          initialValue: _motivo,
          decoration: const InputDecoration(labelText: 'Motivo'),
          items: const [
            DropdownMenuItem(value: 'perdido', child: Text('Material perdido')),
            DropdownMenuItem(value: 'dano_mayor', child: Text('Daño mayor')),
            DropdownMenuItem(value: 'dano_menor', child: Text('Daño menor')),
            DropdownMenuItem(value: 'retraso', child: Text('Retraso')),
            DropdownMenuItem(value: 'otro', child: Text('Otro')),
          ],
          onChanged: (v) => setState(() => _motivo = v ?? _motivo),
        ),
        if (_tipo == 'suspension') ...[
          const SizedBox(height: 12),
          TextField(
            controller: _dias,
            keyboardType: TextInputType.number,
            inputFormatters: [
              FilteringTextInputFormatter.digitsOnly,
              LengthLimitingTextInputFormatter(LongitudesCampo.dias),
            ],
            decoration: const InputDecoration(labelText: 'Días de suspensión'),
          ),
        ],
        const SizedBox(height: 12),
        TextField(
          controller: _descripcion,
          maxLength: LongitudesCampo.motivo,
          decoration: const InputDecoration(labelText: 'Detalle (opcional)'),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            FilledButton(onPressed: _registrar, child: const Text('Registrar')),
            const SizedBox(width: 8),
            TextButton(
              onPressed: () => setState(() => _creando = false),
              child: const Text('Cancelar'),
            ),
          ],
        ),
      ],
    );
  }
}
