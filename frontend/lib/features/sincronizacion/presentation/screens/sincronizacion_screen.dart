import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:go_router/go_router.dart';
import 'package:frontend/features/auth/presentation/providers/auth_provider.dart';
import 'package:frontend/app/auth_state.dart';
import 'package:frontend/core/network/mensaje_error.dart';
import 'package:frontend/features/actualizaciones/presentation/widgets/tarjeta_actualizaciones.dart';
import 'package:frontend/features/core/widgets/alertas.dart';
import 'package:frontend/features/core/widgets/ejecutar_accion.dart';
import 'package:frontend/features/core/widgets/encabezado_pagina.dart';
import 'package:frontend/features/core/widgets/valor_asincrono.dart';
import 'package:frontend/features/sincronizacion/data/models/copia_local.dart';
import 'package:frontend/features/sincronizacion/data/models/estado_local.dart';
import 'package:frontend/features/sincronizacion/data/repositories/local_repository.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/dialogo_desconectar.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/pestana_copias.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/formulario_servidor.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/lista_conflictos.dart';
import 'package:frontend/features/sincronizacion/presentation/widgets/tarjeta_estado_sincronizacion.dart';

/// Estado de la sincronización del equipo, conexión con el servidor y cambios por revisar.
class SincronizacionScreen extends ConsumerStatefulWidget {
  const SincronizacionScreen({super.key});

  @override
  ConsumerState<SincronizacionScreen> createState() =>
      _SincronizacionScreenState();
}

class _SincronizacionScreenState extends ConsumerState<SincronizacionScreen> {
  bool _sincronizando = false;

  Future<void> _sincronizarAhora() async {
    setState(() => _sincronizando = true);
    try {
      final resumen = await ref.read(localRepositoryProvider).sincronizar();
      if (!mounted) return;
      context.mostrarExito(
        'Enviados: ${resumen.enviados} · Recibidos: ${resumen.recibidos}'
        '${resumen.conflictos > 0 ? ' · Por revisar: ${resumen.conflictos}' : ''}',
      );
    } catch (error) {
      if (mounted) context.mostrarError(mensajeDeError(error));
    } finally {
      ref.invalidate(estadoLocalProvider);
      ref.invalidate(conflictosProvider);
      if (mounted) setState(() => _sincronizando = false);
    }
  }

  Future<void> _desconectar() async {
    // Solo se ofrece volver a los datos locales si el equipo los tenía.
    final CopiasDelEquipo copias;
    try {
      copias = await ref.read(localRepositoryProvider).copias();
    } catch (error) {
      if (mounted) context.mostrarError(mensajeDeError(error));
      return;
    }
    if (!mounted) return;
    final volverALocales = await preguntarDatosAlDesconectar(
      context,
      hayDatosLocales: copias.localPrevia != null,
    );
    if (volverALocales == null || !mounted) return;

    // Al volver a los datos locales la sesión actual deja de valer a propósito.
    final cliente = ref.read(dioClientProvider);
    cliente.cambiandoDeDatos = volverALocales;
    final bool exito;
    try {
      exito = await ejecutarAccion(
        context,
        () => ref
            .read(localRepositoryProvider)
            .desconectar(volverALocales: volverALocales),
        exito: 'El equipo trabaja ahora por su cuenta',
      );
      if (!exito || !mounted) return;
      ref.invalidate(estadoLocalProvider);
      ref.invalidate(copiasProvider);
      // Con los datos locales vuelven sus usuarios: hay que entrar con uno de ellos.
      if (volverALocales) {
        _volverAlLogin(
          'El equipo volvió a sus datos locales. Inicia sesión con tu usuario de este equipo.',
        );
      }
    } finally {
      cliente.cambiandoDeDatos = false;
    }
  }

  void _volverAlLogin(String aviso) {
    authStateNotifier.avisoAlLogin = aviso;
    ref.read(authProvider.notifier).logout();
    context.go('/login');
    // Con la ventana minimizada Flutter no dibuja solo: fuerza el cuadro para que
    // el inicio de sesión aparezca al instante.
    SchedulerBinding.instance.scheduleForcedFrame();
  }

  @override
  Widget build(BuildContext context) {
    final estado = ref.watch(estadoLocalProvider);
    final tieneServidor = estado.valueOrNull?.tieneServidor ?? false;

    final esAdmin = authStateNotifier.rol == 'admin';

    final estadoDelEquipo = ValorAsincrono(
      valor: estado,
      alReintentar: () => ref.invalidate(estadoLocalProvider),
      construir: _contenido,
    );

    final encabezado = EncabezadoPagina(
      titulo: 'Sincronización',
      subtitulo: 'Estado de este equipo y su servidor',
      acciones: [
        if (tieneServidor)
          FilledButton.icon(
            onPressed: _sincronizando ? null : _sincronizarAhora,
            icon: _sincronizando
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.sync),
            label: const Text('Sincronizar ahora'),
          ),
      ],
    );

    // Las copias las administra solo un administrador, en su propia pestaña.
    if (!esAdmin) {
      return Scaffold(
        body: Column(children: [encabezado, Expanded(child: estadoDelEquipo)]),
      );
    }

    return DefaultTabController(
      length: 2,
      child: Scaffold(
        body: Column(
          children: [
            encabezado,
            const TabBar(
              tabs: [
                Tab(text: 'Estado'),
                Tab(text: 'Copias'),
              ],
            ),
            Expanded(
              child: TabBarView(
                children: [
                  estadoDelEquipo,
                  PestanaCopias(
                    conectado: tieneServidor,
                    alRestaurar: () => _volverAlLogin(
                      'Copia restaurada. Inicia sesión con un usuario de esos datos.',
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _contenido(EstadoLocal estado) {
    final conflictos = ref.watch(conflictosProvider).valueOrNull ?? const [];
    final esAdmin = authStateNotifier.rol == 'admin';

    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        TarjetaEstadoSincronizacion(estado: estado),
        const SizedBox(height: 24),
        const TarjetaActualizaciones(),
        if (conflictos.isNotEmpty) ...[
          const SizedBox(height: 24),
          ListaConflictos(conflictos: conflictos),
        ],
        if (esAdmin) ...[
          const SizedBox(height: 24),
          _seccionServidor(estado),
        ],
      ],
    );
  }

  /// Los datos de este equipo se reemplazaron por los del servidor, así que la
  /// persona que estaba conectada (un usuario local) ya no existe: debe entrar de nuevo.
  void _alConectarConServidor() {
    _volverAlLogin(
      'Equipo conectado al servidor. Inicia sesión con tu cuenta del servidor.',
    );
  }

  /// Conectar con un servidor o dejar de usarlo (solo administradores).
  Widget _seccionServidor(EstadoLocal estado) {
    final textos = Theme.of(context).textTheme;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              estado.tieneServidor ? 'Servidor' : 'Conectar con un servidor',
              style: textos.titleLarge,
            ),
            const SizedBox(height: 12),
            if (estado.tieneServidor)
              OutlinedButton.icon(
                onPressed: _desconectar,
                icon: const Icon(Icons.link_off),
                label: const Text('Trabajar solo en este equipo'),
              )
            else
              FormularioServidor(
                hayDatosLocales: true,
                alConectar: _alConectarConServidor,
              ),
          ],
        ),
      ),
    );
  }
}
