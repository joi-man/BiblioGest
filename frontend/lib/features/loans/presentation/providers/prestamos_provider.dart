import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/loans/data/models/prestamo.dart';
import 'package:frontend/features/loans/data/repositories/prestamo_repository.dart';

/// Criterios para listar préstamos. Tiene igualdad por valor para que Riverpod
/// reutilice el resultado cuando el filtro no cambió.
@immutable
class FiltroPrestamos {
  const FiltroPrestamos({
    this.estados = const [],
    this.texto = '',
    this.masAntiguosPrimero = false,
  });

  final List<EstadoPrestamo> estados;
  final String texto;
  final bool masAntiguosPrimero;

  @override
  bool operator ==(Object other) =>
      other is FiltroPrestamos &&
      listEquals(other.estados, estados) &&
      other.texto == texto &&
      other.masAntiguosPrimero == masAntiguosPrimero;

  @override
  int get hashCode =>
      Object.hash(Object.hashAll(estados), texto, masAntiguosPrimero);
}

/// Un [FiltroPrestamos] y la página que se pide (igualdad por valor).
@immutable
class ConsultaPrestamos {
  const ConsultaPrestamos(this.filtro, {this.pagina = 1, this.tamano = 10});

  final FiltroPrestamos filtro;
  final int pagina;
  final int tamano;

  @override
  bool operator ==(Object other) =>
      other is ConsultaPrestamos &&
      other.filtro == filtro &&
      other.pagina == pagina &&
      other.tamano == tamano;

  @override
  int get hashCode => Object.hash(filtro, pagina, tamano);
}

/// Una página de los préstamos del personal que cumplen un [FiltroPrestamos].
final prestamosProvider =
    FutureProvider.family<PaginaResultado<Prestamo>, ConsultaPrestamos>((
      ref,
      consulta,
    ) async {
      if (ref.watch(tokenSesionProvider) == null) {
        return const PaginaResultado(
          items: [],
          total: 0,
          pagina: 1,
          tamano: 10,
          totalPaginas: 0,
        );
      }
      return ref
          .read(prestamoRepositoryProvider)
          .buscar(
            estados: consulta.filtro.estados,
            texto: consulta.filtro.texto,
            masAntiguosPrimero: consulta.filtro.masAntiguosPrimero,
            pagina: consulta.pagina,
            tamano: consulta.tamano,
          );
    });

/// Solicitudes y préstamos de la persona que tiene la sesión iniciada.
final misSolicitudesProvider = FutureProvider<List<Prestamo>>((ref) async {
  if (ref.watch(tokenSesionProvider) == null) return [];
  return ref.read(prestamoRepositoryProvider).listarMias();
});
