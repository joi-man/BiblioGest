import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/archivos/guardar_archivo.dart';
import 'package:frontend/core/local/modo_local.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/configuracion/ajustes_repository.dart';
import 'package:frontend/features/configuracion/dialogo_editoriales.dart';
import 'package:frontend/features/configuracion/inactividad_provider.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/core/widgets/encabezado_pagina.dart';
import 'package:frontend/features/sincronizacion/data/repositories/local_repository.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

const _minutosPosibles = [1, 5, 10, 15, 30, 60];
const _horasPosibles = [0, 1, 3, 6, 12, 24, 48, 168];

String _textoMinutos(int m) => m == 1 ? '1 minuto' : '$m minutos';

String _textoHoras(int h) => switch (h) {
  0 => 'Nunca',
  1 => 'Cada hora',
  24 => 'Una vez al día',
  168 => 'Una vez por semana',
  _ => 'Cada $h horas',
};

/// Ajustes del administrador: cierre por inactividad y copias automáticas.
class ConfiguracionScreen extends ConsumerWidget {
  const ConfiguracionScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      body: Column(
        children: [
          const EncabezadoPagina(
            titulo: 'Configuración',
            subtitulo: 'Ajustes de este equipo',
          ),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                _Ajuste(
                  titulo: 'Cierre por inactividad',
                  explicacion:
                      'Tiempo sin usar la aplicación tras el cual se cierra la sesión.',
                  selector: _Selector(
                    etiqueta: 'Cerrar sesión tras',
                    valor: ref.watch(inactividadProvider),
                    opciones: _minutosPosibles,
                    texto: _textoMinutos,
                    alElegir: ref.read(inactividadProvider.notifier).elegir,
                  ),
                ),
                const SizedBox(height: 24),
                const _AjusteLimitePrestamos(),
                const SizedBox(height: 24),
                const _AjusteRespaldo(),
                const SizedBox(height: 24),
                _Ajuste(
                  titulo: 'Editoriales',
                  explicacion:
                      'Revise las editoriales cargadas y corrija un nombre en todos los '
                      'materiales a la vez (por ejemplo, para unir dos escritas distinto).',
                  selector: OutlinedButton.icon(
                    onPressed: () => showDialog(
                      context: context,
                      builder: (_) => const DialogoEditoriales(),
                    ),
                    icon: const Icon(Icons.business_outlined),
                    label: const Text('Ver editoriales'),
                  ),
                ),
                // Las copias existen solo en el ejecutable de escritorio.
                if (ref.watch(modoLocalProvider)) ...[
                  const SizedBox(height: 24),
                  const _AjusteCopias(),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Materiales que una persona puede tener a la vez (vale para todos los equipos).
final limitePrestamosProvider = FutureProvider.autoDispose<int>((ref) {
  ref.watch(tokenSesionProvider);
  return ref.read(ajustesRepositoryProvider).limitePrestamos();
});

class _AjusteLimitePrestamos extends ConsumerWidget {
  const _AjusteLimitePrestamos();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return _Ajuste(
      titulo: 'Materiales por persona',
      explicacion:
          'Cuántos materiales puede tener una persona a la vez entre pendientes, '
          'reservados y prestados. Vale para todos, en la web y en la aplicación.',
      selector: ref
          .watch(limitePrestamosProvider)
          .when(
            loading: () => const LinearProgressIndicator(),
            error: (_, _) => const Text('No se pudo cargar este ajuste.'),
            data: (limite) => _Selector(
              etiqueta: 'Límite',
              valor: limite,
              opciones: const [1, 2, 3, 4, 5, 6, 8, 10],
              texto: (n) => n == 1 ? '1 material' : '$n materiales',
              alElegir: (nuevo) async {
                await ejecutarAccion(
                  context,
                  () => ref
                      .read(ajustesRepositoryProvider)
                      .guardarLimitePrestamos(nuevo),
                  exito: 'Límite guardado',
                );
                ref.invalidate(limitePrestamosProvider);
              },
            ),
          ),
    );
  }
}

/// Respaldo de toda la base de datos, para guardarlo fuera del sistema.
class _AjusteRespaldo extends ConsumerStatefulWidget {
  const _AjusteRespaldo();

  @override
  ConsumerState<_AjusteRespaldo> createState() => _AjusteRespaldoState();
}

class _AjusteRespaldoState extends ConsumerState<_AjusteRespaldo> {
  bool _descargando = false;

  Future<void> _descargar() async {
    setState(() => _descargando = true);
    var guardado = false;
    final ok = await ejecutarAccion(context, () async {
      final bytes = await ref
          .read(ajustesRepositoryProvider)
          .descargarRespaldo();
      final hoy = DateTime.now();
      final fecha =
          '${hoy.year}${hoy.month.toString().padLeft(2, '0')}'
          '${hoy.day.toString().padLeft(2, '0')}';
      final destino = await guardarArchivo(
        bytes,
        'respaldo_bibliogest_$fecha.json.gz',
        'application/gzip',
      );
      guardado = destino != null;
    }, exito: 'Respaldo listo');
    if (mounted) setState(() => _descargando = false);
    // Si cerró la ventana de "Guardar como", el aviso de éxito sobra.
    if (ok && !guardado && mounted)
      ScaffoldMessenger.of(context).clearSnackBars();
  }

  @override
  Widget build(BuildContext context) {
    return _Ajuste(
      titulo: 'Respaldo de la base de datos',
      explicacion:
          'Descarga un archivo con todos los datos del sistema (materiales, usuarios, '
          'préstamos, devoluciones, multas y bitácora). Contiene datos personales: '
          'guárdelo en un lugar seguro.',
      selector: FilledButton.icon(
        onPressed: _descargando ? null : _descargar,
        icon: _descargando
            ? const SizedBox(
                width: 16,
                height: 16,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            : const Icon(Icons.download_outlined),
        label: const Text('Descargar respaldo'),
      ),
    );
  }
}

class _AjusteCopias extends ConsumerWidget {
  const _AjusteCopias();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return _Ajuste(
      titulo: 'Copias automáticas',
      explicacion:
          'Cada cuánto se guarda una copia mientras el programa está abierto. '
          'Las copias se ven en Sincronización.',
      selector: ref
          .watch(horasEntreCopiasProvider)
          .when(
            loading: () => const LinearProgressIndicator(),
            error: (_, _) => const Text('No se pudo cargar este ajuste.'),
            data: (horas) => _Selector(
              etiqueta: 'Guardar una copia',
              valor: horas,
              opciones: _horasPosibles,
              texto: _textoHoras,
              alElegir: (nuevas) async {
                await ejecutarAccion(
                  context,
                  () => ref
                      .read(localRepositoryProvider)
                      .guardarHorasEntreCopias(nuevas),
                  exito: 'Ajuste guardado',
                );
                ref.invalidate(horasEntreCopiasProvider);
              },
            ),
          ),
    );
  }
}

class _Ajuste extends StatelessWidget {
  const _Ajuste({
    required this.titulo,
    required this.explicacion,
    required this.selector,
  });

  final String titulo;
  final String explicacion;
  final Widget selector;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(titulo, style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            Text(explicacion),
            const SizedBox(height: 16),
            SizedBox(width: 280, child: selector),
          ],
        ),
      ),
    );
  }
}

class _Selector extends StatelessWidget {
  const _Selector({
    required this.etiqueta,
    required this.valor,
    required this.opciones,
    required this.texto,
    required this.alElegir,
  });

  final String etiqueta;
  final int valor;
  final List<int> opciones;
  final String Function(int) texto;
  final ValueChanged<int> alElegir;

  @override
  Widget build(BuildContext context) {
    // Un valor puesto por fuera de la lista también debe poder mostrarse.
    final todas = {...opciones, valor}.toList()..sort();
    return DropdownButtonFormField<int>(
      value: valor,
      isExpanded: true,
      decoration: InputDecoration(labelText: etiqueta),
      items: [
        for (final o in todas)
          DropdownMenuItem(value: o, child: Text(texto(o))),
      ],
      onChanged: (v) {
        if (v != null) alElegir(v);
      },
    );
  }
}
