import 'package:flutter/material.dart';
import 'package:frontend/app/shell_navegacion.dart';
import 'package:frontend/core/theme/colores_app.dart';

/// Menú lateral del personal: todos los destinos con su título siempre visible.
///
/// Si la ventana es baja, la lista de destinos se desplaza y el pie (conexión
/// y perfil) queda fijo abajo.
class MenuLateral extends StatelessWidget {
  const MenuLateral({
    super.key,
    required this.destinos,
    required this.indice,
    required this.alSeleccionar,
    required this.encabezado,
    required this.pie,
  });

  final List<DestinoNavegacion> destinos;
  final int indice;
  final ValueChanged<int> alSeleccionar;
  final Widget encabezado;
  final Widget pie;

  static const double ancho = 92;

  @override
  Widget build(BuildContext context) {
    final colores = context.colores;

    return Material(
      color: colores.superficie,
      child: SizedBox(
        width: ancho,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 20),
              child: encabezado,
            ),
            Expanded(
              child: ListView.builder(
                itemCount: destinos.length,
                itemBuilder: (context, i) => _Destino(
                  destino: destinos[i],
                  activo: i == indice,
                  alPulsar: () => alSeleccionar(i),
                ),
              ),
            ),
            Padding(padding: const EdgeInsets.only(top: 8, bottom: 16), child: pie),
          ],
        ),
      ),
    );
  }
}

class _Destino extends StatelessWidget {
  const _Destino({
    required this.destino,
    required this.activo,
    required this.alPulsar,
  });

  final DestinoNavegacion destino;
  final bool activo;
  final VoidCallback alPulsar;

  @override
  Widget build(BuildContext context) {
    final colores = context.colores;
    final textos = Theme.of(context).textTheme;
    final color = activo ? colores.acento : colores.tintaSuave;

    return Semantics(
      button: true,
      selected: activo,
      label: destino.etiqueta,
      child: InkWell(
        onTap: alPulsar,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 56,
                height: 32,
                decoration: BoxDecoration(
                  color: activo ? colores.acentoSuave : Colors.transparent,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Icon(
                  activo ? destino.iconoActivo : destino.icono,
                  color: color,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                destino.etiqueta,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                textAlign: TextAlign.center,
                style: textos.labelMedium?.copyWith(color: color),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
