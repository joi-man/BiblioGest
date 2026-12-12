import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/features/auth/presentation/providers/usuarios_paginados_provider.dart';
import 'package:frontend/features/core/orden_grilla.dart';

void main() {
  group('filtro de multados en usuarios', () {
    test('es parte de la consulta y se conserva al ordenar o paginar', () {
      const base = ConsultaUsuarios();
      final con = base.conFiltros(multado: () => true);

      expect(con.multado, isTrue);
      expect(con, isNot(base));
      expect(con.conOrden(const OrdenGrilla('rol')).multado, isTrue);
      expect(con.enPagina(2).multado, isTrue);
      expect(con.conTamano(25).multado, isTrue);
      expect(con.conFiltros(texto: 'ana').multado, isTrue);
    });

    test('se puede quitar y vuelve a pedir a todos', () {
      final con = const ConsultaUsuarios().conFiltros(multado: () => true);

      expect(con.conFiltros(multado: () => null).multado, isNull);
      expect(con.conFiltros(multado: () => false).multado, isFalse);
    });

    test('cambiar el filtro vuelve a la primera página', () {
      final pagina3 = const ConsultaUsuarios().enPagina(3);

      expect(pagina3.conFiltros(multado: () => true).pagina, 1);
    });
  });
}
