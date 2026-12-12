import 'package:frontend/features/bitacora/data/bitacora_repository.dart';
import 'package:frontend/features/core/widgets/boton_exportar.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/utils/formato_fecha.dart';
import 'package:frontend/features/bitacora/data/registro_bitacora.dart';
import 'package:frontend/features/bitacora/presentation/bitacora_provider.dart';
import 'package:frontend/features/core/widgets/barra_busqueda.dart';
import 'package:frontend/features/core/widgets/controles_paginacion.dart';
import 'package:frontend/features/core/widgets/encabezado_pagina.dart';
import 'package:frontend/features/core/widgets/estado_vacio.dart';
import 'package:frontend/features/core/widgets/grilla_datos.dart';
import 'package:frontend/features/core/widgets/valor_asincrono.dart';
import 'package:frontend/features/core/orden_grilla.dart';

/// Bitácora de auditoría: quién hizo qué y cuándo. Solo para el administrador.
class BitacoraScreen extends ConsumerStatefulWidget {
  const BitacoraScreen({super.key});

  @override
  ConsumerState<BitacoraScreen> createState() => _BitacoraScreenState();
}

class _BitacoraScreenState extends ConsumerState<BitacoraScreen> {
  ConsultaBitacora _consulta = (
    accion: null,
    texto: '',
    desde: null,
    hasta: null,
    pagina: 1,
    tamano: 10,
    orden: OrdenGrilla.ninguno,
  );

  void _recargar() {
    ref.invalidate(bitacoraProvider);
    ref.invalidate(accionesBitacoraProvider);
  }

  void _cambiar({
    Object? accion = _igual,
    String? texto,
    Object? desde = _igual,
    Object? hasta = _igual,
    int? pagina,
    int? tamano,
  }) {
    setState(
      () => _consulta = (
        accion: identical(accion, _igual)
            ? _consulta.accion
            : accion as String?,
        texto: texto ?? _consulta.texto,
        desde: identical(desde, _igual) ? _consulta.desde : desde as DateTime?,
        hasta: identical(hasta, _igual) ? _consulta.hasta : hasta as DateTime?,
        // Cambiar un filtro vuelve a la primera página.
        pagina: pagina ?? 1,
        tamano: tamano ?? _consulta.tamano,
        orden: _consulta.orden,
      ),
    );
  }

  /// Ordena por la columna pulsada y vuelve a la primera página.
  void _ordenarPor(String columna) => setState(
    () => _consulta = (
      accion: _consulta.accion,
      texto: _consulta.texto,
      desde: _consulta.desde,
      hasta: _consulta.hasta,
      pagina: 1,
      tamano: _consulta.tamano,
      orden: _consulta.orden.alPulsar(columna),
    ),
  );

  Future<void> _elegirRango() async {
    final ahora = DateTime.now();
    final rango = await showDateRangePicker(
      context: context,
      firstDate: DateTime(ahora.year - 10),
      lastDate: ahora,
      initialDateRange: _consulta.desde != null && _consulta.hasta != null
          ? DateTimeRange(start: _consulta.desde!, end: _consulta.hasta!)
          : null,
      helpText: 'Rango de fechas',
    );
    if (rango != null) _cambiar(desde: rango.start, hasta: rango.end);
  }

  static const Object _igual = Object();

  @override
  Widget build(BuildContext context) {
    final registros = ref.watch(bitacoraProvider(_consulta));
    final acciones = ref.watch(accionesBitacoraProvider).valueOrNull ?? [];
    final hayRango = _consulta.desde != null && _consulta.hasta != null;

    return Scaffold(
      body: Column(
        children: [
          EncabezadoPagina(
            titulo: 'Bitácora',
            subtitulo: 'Quién hizo qué y cuándo',
            acciones: [
              BotonExportar(
                nombreBase: 'bitacora',
                obtenerArchivo: (formato) => ref
                    .read(bitacoraRepositoryProvider)
                    .exportar(
                      formato,
                      accion: _consulta.accion,
                      texto: _consulta.texto,
                      desde: _consulta.desde,
                      hasta: _consulta.hasta,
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
                  width: 300,
                  child: BarraBusqueda(
                    sugerencia: 'Buscar por nombre, usuario o documento',
                    textoInicial: _consulta.texto,
                    alCambiar: (t) => _cambiar(texto: t),
                  ),
                ),
                SizedBox(
                  width: 260,
                  child: DropdownButtonFormField<String?>(
                    value: _consulta.accion,
                    isExpanded: true,
                    decoration: const InputDecoration(labelText: 'Acción'),
                    items: [
                      const DropdownMenuItem(
                        value: null,
                        child: Text('Todas las acciones'),
                      ),
                      for (final a in acciones)
                        DropdownMenuItem(
                          value: a,
                          child: Text(RegistroBitacora.nombreDeAccion(a)),
                        ),
                    ],
                    onChanged: (a) => _cambiar(accion: a),
                  ),
                ),
                OutlinedButton.icon(
                  onPressed: _elegirRango,
                  icon: const Icon(Icons.date_range),
                  label: Text(
                    hayRango
                        ? '${FormatoFecha.soloFecha(_consulta.desde!)} – ${FormatoFecha.soloFecha(_consulta.hasta!)}'
                        : 'Rango de fechas',
                  ),
                ),
                if (hayRango)
                  TextButton(
                    onPressed: () => _cambiar(desde: null, hasta: null),
                    child: const Text('Quitar fechas'),
                  ),
              ],
            ),
          ),
          Expanded(
            child: ValorAsincrono(
              valor: registros,
              alReintentar: _recargar,
              construir: (pagina) {
                if (pagina.total == 0) {
                  return const EstadoVacio(
                    icono: Icons.history,
                    titulo: 'No hay acciones con este filtro',
                  );
                }
                return Column(
                  children: [
                    Expanded(
                      child: GrillaDatos<RegistroBitacora>(
                        filas: pagina.items,
                        orden: _consulta.orden,
                        alOrdenar: _ordenarPor,
                        columnas: [
                          ColumnaGrilla(
                            titulo: 'Fecha',
                            clave: 'fecha',
                            celda: (r) => Text(FormatoFecha.fechaHora(r.fecha)),
                          ),
                          ColumnaGrilla(
                            titulo: 'Persona',
                            clave: 'persona',
                            celda: (r) => r.persona.isEmpty
                                ? const Text('—')
                                : Column(
                                    mainAxisAlignment: MainAxisAlignment.center,
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(r.persona),
                                      Text(
                                        r.username,
                                        style: Theme.of(
                                          context,
                                        ).textTheme.bodySmall,
                                      ),
                                    ],
                                  ),
                          ),
                          ColumnaGrilla(
                            titulo: 'Acción',
                            clave: 'accion',
                            celda: (r) => Text(r.accionTexto),
                          ),
                          ColumnaGrilla(
                            titulo: 'Sobre',
                            clave: 'sobre',
                            celda: (r) => Text(r.tabla ?? ''),
                          ),
                          ColumnaGrilla(
                            titulo: 'Detalles',
                            celda: (r) => Tooltip(
                              message: r.detallesTexto,
                              child: Text(
                                r.detallesTexto,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ),
                          ColumnaGrilla(
                            titulo: 'Dirección',
                            clave: 'direccion',
                            celda: (r) => Text(r.ip ?? ''),
                          ),
                        ],
                      ),
                    ),
                    ControlesPaginacion(
                      pagina: pagina,
                      alCambiarPagina: (n) => setState(
                        () => _consulta = (
                          accion: _consulta.accion,
                          texto: _consulta.texto,
                          desde: _consulta.desde,
                          hasta: _consulta.hasta,
                          pagina: n,
                          tamano: _consulta.tamano,
                          orden: _consulta.orden,
                        ),
                      ),
                      alCambiarTamano: (t) => _cambiar(tamano: t),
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
