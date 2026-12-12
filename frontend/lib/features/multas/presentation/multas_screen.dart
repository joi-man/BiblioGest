import 'package:frontend/features/multas/data/multa_repository.dart';
import 'package:frontend/features/core/widgets/boton_exportar.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/utils/formato_fecha.dart';
import 'package:frontend/features/core/widgets/barra_busqueda.dart';
import 'package:frontend/features/core/widgets/controles_paginacion.dart';
import 'package:frontend/features/core/widgets/encabezado_pagina.dart';
import 'package:frontend/features/core/widgets/estado_vacio.dart';
import 'package:frontend/features/core/widgets/grilla_datos.dart';
import 'package:frontend/features/core/widgets/valor_asincrono.dart';
import 'package:frontend/features/multas/data/multa.dart';
import 'package:frontend/features/multas/presentation/acciones_multa.dart';
import 'package:frontend/features/multas/presentation/multas_provider.dart';
import 'package:frontend/features/core/orden_grilla.dart';

const _filtros = {
  'vigentes': 'Vigentes',
  'cumplida': 'Cumplidas',
  'anulada': 'Anuladas',
  'todas': 'Todas',
};

/// Vista central: las multas de todas las personas. Por defecto, las que hoy
/// impiden pedir materiales.
class MultasScreen extends ConsumerStatefulWidget {
  const MultasScreen({super.key});

  @override
  ConsumerState<MultasScreen> createState() => _MultasScreenState();
}

class _MultasScreenState extends ConsumerState<MultasScreen> {
  ConsultaMultas _consulta = (
    filtro: 'vigentes',
    texto: '',
    pagina: 1,
    tamano: 10,
    orden: OrdenGrilla.ninguno,
  );

  void _recargar() => ref.invalidate(multasCentralProvider);

  /// Ordena por la columna pulsada y vuelve a la primera página.
  void _ordenarPor(String columna) => setState(
    () => _consulta = (
      filtro: _consulta.filtro,
      texto: _consulta.texto,
      pagina: 1,
      tamano: _consulta.tamano,
      orden: _consulta.orden.alPulsar(columna),
    ),
  );

  Future<void> _tras(Future<bool> accion) async {
    if (await accion) _recargar();
  }

  @override
  Widget build(BuildContext context) {
    final multas = ref.watch(multasCentralProvider(_consulta));

    return Scaffold(
      body: Column(
        children: [
          EncabezadoPagina(
            titulo: 'Multas',
            subtitulo: 'Quién no puede pedir materiales y por qué',
            acciones: [
              BotonExportar(
                nombreBase: 'multas',
                obtenerArchivo: (formato) => ref
                    .read(multaRepositoryProvider)
                    .exportar(
                      formato,
                      vigentes: _consulta.filtro == 'vigentes',
                      estado: switch (_consulta.filtro) {
                        'cumplida' => 'cumplida',
                        'anulada' => 'anulada',
                        _ => null,
                      },
                      texto: _consulta.texto,
                      orden: _consulta.orden,
                    ),
              ),
              IconButton(
                tooltip: 'Actualizar',
                icon: const Icon(Icons.refresh),
                onPressed: _recargar,
              ),
            ],
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
            child: Wrap(
              spacing: 12,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                SizedBox(
                  width: 340,
                  child: BarraBusqueda(
                    sugerencia: 'Buscar por nombre, usuario o documento',
                    textoInicial: _consulta.texto,
                    alCambiar: (t) => setState(
                      () => _consulta = (
                        filtro: _consulta.filtro,
                        texto: t,
                        pagina: 1,
                        tamano: _consulta.tamano,
                        orden: _consulta.orden,
                      ),
                    ),
                  ),
                ),
                for (final e in _filtros.entries)
                  ChoiceChip(
                    label: Text(e.value),
                    selected: _consulta.filtro == e.key,
                    onSelected: (_) => setState(
                      () => _consulta = (
                        filtro: e.key,
                        texto: _consulta.texto,
                        pagina: 1,
                        tamano: _consulta.tamano,
                        orden: _consulta.orden,
                      ),
                    ),
                  ),
              ],
            ),
          ),
          Expanded(
            child: ValorAsincrono(
              valor: multas,
              alReintentar: _recargar,
              construir: (pagina) {
                if (pagina.total == 0) {
                  return EstadoVacio(
                    icono: Icons.gavel,
                    titulo: _consulta.filtro == 'vigentes'
                        ? 'Nadie tiene una multa vigente'
                        : 'No hay multas con este filtro',
                  );
                }
                return Column(
                  children: [
                    Expanded(
                      child: GrillaDatos<Multa>(
                        filas: pagina.items,
                        orden: _consulta.orden,
                        alOrdenar: _ordenarPor,
                        columnas: [
                          ColumnaGrilla(
                            titulo: 'Persona',
                            clave: 'persona',
                            celda: (m) => Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(m.persona ?? ''),
                                Text(
                                  m.username ?? '',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ],
                            ),
                          ),
                          ColumnaGrilla(
                            titulo: 'Documento',
                            clave: 'documento',
                            celda: (m) => Text(m.numeroDocumento ?? ''),
                          ),
                          ColumnaGrilla(
                            titulo: 'Tipo',
                            clave: 'tipo',
                            celda: (m) => Text(m.tipoTexto),
                          ),
                          ColumnaGrilla(
                            titulo: 'Motivo',
                            clave: 'motivo',
                            celda: (m) => Text(m.motivoTexto),
                          ),
                          ColumnaGrilla(
                            titulo: 'Desde',
                            clave: 'desde',
                            celda: (m) => Text(
                              m.fechaCreacion == null
                                  ? ''
                                  : FormatoFecha.fechaHora(m.fechaCreacion!),
                            ),
                          ),
                          ColumnaGrilla(
                            titulo: 'Estado',
                            clave: 'estado',
                            celda: (m) => Text(
                              m.tipo == 'suspension' &&
                                      m.vigente &&
                                      m.bloqueadoHasta != null
                                  ? 'Hasta ${FormatoFecha.fechaHora(m.bloqueadoHasta!)}'
                                  : m.estado == 'cumplida' &&
                                        m.resolucion != null
                                  ? '${m.estadoTexto} · ${m.resolucionTexto}'
                                  : m.estadoTexto,
                            ),
                          ),
                        ],
                        acciones: (m) => m.estado != 'pendiente'
                            ? const SizedBox.shrink()
                            : Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  if (m.esReposicion)
                                    IconButton(
                                      tooltip: 'Marcar como cumplida',
                                      icon: const Icon(Icons.task_alt),
                                      onPressed: () =>
                                          _tras(cumplirMulta(context, ref, m)),
                                    ),
                                  IconButton(
                                    tooltip: 'Anular',
                                    icon: const Icon(Icons.block),
                                    onPressed: () =>
                                        _tras(anularMulta(context, ref, m)),
                                  ),
                                ],
                              ),
                      ),
                    ),
                    ControlesPaginacion(
                      pagina: pagina,
                      alCambiarPagina: (n) => setState(
                        () => _consulta = (
                          filtro: _consulta.filtro,
                          texto: _consulta.texto,
                          pagina: n,
                          tamano: _consulta.tamano,
                          orden: _consulta.orden,
                        ),
                      ),
                      alCambiarTamano: (t) => setState(
                        () => _consulta = (
                          filtro: _consulta.filtro,
                          texto: _consulta.texto,
                          pagina: 1,
                          tamano: t,
                          orden: _consulta.orden,
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
