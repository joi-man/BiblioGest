import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/modelos/pagina_resultado.dart';
import 'package:frontend/features/auth/data/models/usuario.dart';
import 'package:frontend/features/auth/data/repositories/usuario_repository.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/core/orden_grilla.dart';

/// Lo que se le pide a la grilla de usuarios: filtros y página.
///
/// Es inmutable y tiene igualdad por valor para que Riverpod reutilice el
/// resultado cuando la consulta no cambió.
@immutable
class ConsultaUsuarios {
  const ConsultaUsuarios({
    this.texto = '',
    this.rol,
    this.activo,
    this.multado,
    this.pagina = 1,
    this.tamano = 10,
    this.orden = OrdenGrilla.ninguno,
  });

  final String texto;
  final String? rol;
  final bool? activo;

  /// `true`: solo con multa vigente; `false`: solo sin ella; `null`: todos.
  final bool? multado;
  final int pagina;
  final int tamano;
  final OrdenGrilla orden;

  /// Cambia el filtro y vuelve a la primera página, porque la página anterior
  /// puede no existir con el nuevo filtro.
  ConsultaUsuarios conFiltros({
    String? texto,
    String? Function()? rol,
    bool? Function()? activo,
    bool? Function()? multado,
  }) {
    return ConsultaUsuarios(
      texto: texto ?? this.texto,
      rol: rol != null ? rol() : this.rol,
      activo: activo != null ? activo() : this.activo,
      multado: multado != null ? multado() : this.multado,
      tamano: tamano,
      orden: orden,
    );
  }

  ConsultaUsuarios enPagina(int nueva) => ConsultaUsuarios(
    texto: texto,
    rol: rol,
    activo: activo,
    multado: multado,
    pagina: nueva,
    tamano: tamano,
    orden: orden,
  );

  /// Cambia las filas por página y vuelve a la primera.
  ConsultaUsuarios conTamano(int nuevo) => ConsultaUsuarios(
    texto: texto,
    rol: rol,
    activo: activo,
    multado: multado,
    tamano: nuevo,
    orden: orden,
  );

  /// Cambia el orden y vuelve a la primera página.
  ConsultaUsuarios conOrden(OrdenGrilla nuevo) => ConsultaUsuarios(
    texto: texto,
    rol: rol,
    activo: activo,
    multado: multado,
    tamano: tamano,
    orden: nuevo,
  );

  @override
  bool operator ==(Object other) =>
      other is ConsultaUsuarios &&
      other.texto == texto &&
      other.rol == rol &&
      other.activo == activo &&
      other.multado == multado &&
      other.pagina == pagina &&
      other.tamano == tamano &&
      other.orden == orden;

  @override
  int get hashCode =>
      Object.hash(texto, rol, activo, multado, pagina, tamano, orden);
}

/// Una página de usuarios según la [ConsultaUsuarios]. Se recarga al cambiar la sesión.
final usuariosPaginadosProvider =
    FutureProvider.family<PaginaResultado<Usuario>, ConsultaUsuarios>((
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
          .read(usuarioRepositoryProvider)
          .buscar(
            texto: consulta.texto,
            rol: consulta.rol,
            activo: consulta.activo,
            multado: consulta.multado,
            pagina: consulta.pagina,
            tamano: consulta.tamano,
            orden: consulta.orden,
          );
    });
