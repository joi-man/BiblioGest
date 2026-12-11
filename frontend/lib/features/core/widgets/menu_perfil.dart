import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/auth/presentation/widgets/dialogo_cambiar_contrasena.dart';

enum _Accion { tema, contrasena, configuracion, salir }

/// Botón de perfil con las opciones de la persona: tema, contraseña,
/// configuración (solo administradores) y cerrar sesión.
class MenuPerfil extends ConsumerWidget {
  const MenuPerfil({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final usuario = ref.watch(authProvider).value?.usuario;
    final esOscuro = ref.watch(modoTemaProvider) == ThemeMode.dark;
    final esAdmin = usuario?.rol == 'admin';

    return PopupMenuButton<_Accion>(
      tooltip: 'Perfil',
      position: PopupMenuPosition.under,
      icon: const CircleAvatar(
        radius: 16,
        child: Icon(Icons.person_outline, size: 20),
      ),
      onSelected: (accion) {
        switch (accion) {
          case _Accion.tema:
            ref.read(modoTemaProvider.notifier).alternar();
          case _Accion.contrasena:
            cambiarContrasena(context);
          case _Accion.configuracion:
            context.go('/configuracion');
          case _Accion.salir:
            ref.read(authProvider.notifier).logout();
            context.go('/login');
        }
      },
      itemBuilder: (context) => [
        if (usuario != null) ...[
          PopupMenuItem(
            enabled: false,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${usuario.nombre} ${usuario.apellido}',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                Text(
                  usuario.username,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ),
          ),
          const PopupMenuDivider(),
        ],
        PopupMenuItem(
          value: _Accion.tema,
          child: ListTile(
            leading: Icon(
              esOscuro ? Icons.light_mode_outlined : Icons.dark_mode_outlined,
            ),
            title: Text(esOscuro ? 'Modo claro' : 'Modo oscuro'),
          ),
        ),
        const PopupMenuItem(
          value: _Accion.contrasena,
          child: ListTile(
            leading: Icon(Icons.key_outlined),
            title: Text('Cambiar contraseña'),
          ),
        ),
        if (esAdmin)
          const PopupMenuItem(
            value: _Accion.configuracion,
            child: ListTile(
              leading: Icon(Icons.settings_outlined),
              title: Text('Configuración'),
            ),
          ),
        const PopupMenuDivider(),
        const PopupMenuItem(
          value: _Accion.salir,
          child: ListTile(
            leading: Icon(Icons.logout),
            title: Text('Cerrar sesión'),
          ),
        ),
      ],
    );
  }
}
