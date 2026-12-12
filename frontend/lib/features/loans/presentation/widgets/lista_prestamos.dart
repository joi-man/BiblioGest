import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/features/core/widgets/controles_paginacion.dart';
import 'package:frontend/features/core/widgets/estado_vacio.dart';
import 'package:frontend/features/core/widgets/valor_asincrono.dart';
import 'package:frontend/features/loans/presentation/providers/prestamos_provider.dart';
import 'tarjeta_prestamo.dart';

/// Lista de préstamos que cumplen un filtro, por páginas, con sus estados de
/// carga y vacío.
class ListaPrestamos extends ConsumerStatefulWidget {
  const ListaPrestamos({
    super.key,
    required this.filtro,
    required this.mensajeVacio,
    this.mostrarBotones = true,
  });

  final FiltroPrestamos filtro;

  /// Texto que se muestra cuando no hay resultados.
  final String mensajeVacio;
  final bool mostrarBotones;

  @override
  ConsumerState<ListaPrestamos> createState() => _ListaPrestamosState();
}

class _ListaPrestamosState extends ConsumerState<ListaPrestamos> {
  int _pagina = 1;
  int _tamano = 10;

  @override
  void didUpdateWidget(ListaPrestamos anterior) {
    super.didUpdateWidget(anterior);
    // Otro filtro (por ejemplo, otra búsqueda) vuelve a la primera página.
    if (anterior.filtro != widget.filtro) _pagina = 1;
  }

  @override
  Widget build(BuildContext context) {
    final consulta = ConsultaPrestamos(
      widget.filtro,
      pagina: _pagina,
      tamano: _tamano,
    );

    return ValorAsincrono(
      valor: ref.watch(prestamosProvider(consulta)),
      alReintentar: () => ref.invalidate(prestamosProvider),
      construir: (pagina) {
        if (pagina.total == 0) {
          return EstadoVacio(
            titulo: widget.mensajeVacio,
            icono: Icons.inbox_outlined,
          );
        }
        // Si se vació la última página (por ejemplo, al devolver), retrocede.
        if (pagina.items.isEmpty && _pagina > 1) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) setState(() => _pagina = pagina.totalPaginas);
          });
        }
        return Column(
          children: [
            Expanded(
              child: ListView.separated(
                padding: const EdgeInsets.all(24),
                itemCount: pagina.items.length,
                separatorBuilder: (_, __) => const SizedBox(height: 12),
                itemBuilder: (_, i) => TarjetaPrestamo(
                  prestamo: pagina.items[i],
                  mostrarBotones: widget.mostrarBotones,
                ),
              ),
            ),
            ControlesPaginacion(
              pagina: pagina,
              alCambiarPagina: (n) => setState(() => _pagina = n),
              alCambiarTamano: (t) => setState(() {
                _tamano = t;
                _pagina = 1;
              }),
            ),
          ],
        );
      },
    );
  }
}
