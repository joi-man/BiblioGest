import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:frontend/core/platform/plataforma.dart';
import 'package:frontend/core/theme/modo_tema_provider.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/features/auth/presentation/widgets/dialogo_cambiar_contrasena.dart';

/// Botón de perfil con las opciones de la persona: tema, contraseña,
/// configuración (solo administradores) y cerrar sesión.
///
/// Cambiar entre modo claro y oscuro no cierra el menú, para ver el resultado
/// sin volver a abrirlo; las demás opciones sí lo cierran.
class MenuPerfil extends ConsumerWidget {
  const MenuPerfil({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final usuario = ref.watch(authProvider).value?.usuario;
    final esOscuro = ref.watch(modoTemaProvider) == ThemeMode.dark;
    final esAdmin = usuario?.rol == 'admin';
    final textos = Theme.of(context).textTheme;

    return MenuAnchor(
      alignmentOffset: const Offset(0, 4),
      builder: (context, controlador, _) => IconButton(
        tooltip: 'Perfil',
        icon: const CircleAvatar(
          radius: 16,
          child: Icon(Icons.person_outline, size: 20),
        ),
        onPressed: () =>
            controlador.isOpen ? controlador.close() : controlador.open(),
      ),
      menuChildren: [
        if (usuario != null) ...[
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${usuario.nombre} ${usuario.apellido}',
                  style: textos.titleSmall,
                ),
                Text(usuario.username, style: textos.bodySmall),
              ],
            ),
          ),
          const Divider(height: 1),
        ],
        MenuItemButton(
          closeOnActivate: false,
          leadingIcon: Icon(
            esOscuro ? Icons.light_mode_outlined : Icons.dark_mode_outlined,
          ),
          onPressed: () => ref.read(modoTemaProvider.notifier).alternar(),
          child: Text(esOscuro ? 'Modo claro' : 'Modo oscuro'),
        ),
        MenuItemButton(
          leadingIcon: const Icon(Icons.key_outlined),
          onPressed: () => cambiarContrasena(context),
          child: const Text('Cambiar contraseña'),
        ),
        if (esAdmin)
          MenuItemButton(
            leadingIcon: const Icon(Icons.settings_outlined),
            onPressed: () => context.go('/configuracion'),
            child: const Text('Configuración'),
          ),
        if (esAdmin && !esDispositivoMovil)
          MenuItemButton(
            leadingIcon: const Icon(Icons.history),
            onPressed: () => context.go('/bitacora'),
            child: const Text('Bitácora'),
          ),
        const Divider(height: 1),
        MenuItemButton(
          leadingIcon: const Icon(Icons.logout),
          onPressed: () {
            ref.read(authProvider.notifier).logout();
            context.go('/login');
          },
          child: const Text('Cerrar sesión'),
        ),
      ],
    );
  }
}
