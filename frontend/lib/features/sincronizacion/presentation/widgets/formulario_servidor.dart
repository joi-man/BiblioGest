import 'package:flutter/material.dart';
import 'package:frontend/features/core/longitudes_campo.dart';
import 'package:frontend/features/core/widgets/campo_contrasena.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend/core/network/dio_client.dart';
import 'package:frontend/core/network/mensaje_error.dart';
import 'package:frontend/features/core/widgets/alertas.dart';
import 'package:frontend/features/core/widgets/confirmacion.dart';
import 'package:frontend/features/sincronizacion/data/repositories/local_repository.dart';
import 'package:frontend/features/sincronizacion/presentation/providers/estado_local_provider.dart';

/// Formulario para unir el equipo a un servidor (en internet o en la red local).
class FormularioServidor extends ConsumerStatefulWidget {
  const FormularioServidor({
    super.key,
    required this.alConectar,
    this.hayDatosLocales = false,
    this.etiquetaBoton = 'Conectar y descargar datos',
  });

  /// Se invoca cuando el equipo quedó unido al servidor.
  final VoidCallback alConectar;

  /// El equipo ya tiene datos propios: se pide confirmar que serán reemplazados.
  final bool hayDatosLocales;
  final String etiquetaBoton;

  @override
  ConsumerState<FormularioServidor> createState() => _FormularioServidorState();
}

class _FormularioServidorState extends ConsumerState<FormularioServidor> {
  final _formKey = GlobalKey<FormState>();
  final _urlController = TextEditingController(text: 'http://');
  final _usuarioController = TextEditingController();
  final _contrasenaController = TextEditingController();
  bool _conectando = false;

  @override
  void dispose() {
    _urlController.dispose();
    _usuarioController.dispose();
    _contrasenaController.dispose();
    super.dispose();
  }

  Future<void> _conectar() async {
    if (!_formKey.currentState!.validate()) return;
    if (widget.hayDatosLocales && !await _confirmarReemplazo()) return;

    // Mientras se descargan los datos, el equipo ya figura como conectado y la
    // pantalla puede quitar este formulario: todo lo que se necesite después de
    // esperar se toma ahora, sin depender de que el formulario siga en pantalla.
    final contenedor = ProviderScope.containerOf(context);
    final alConectar = widget.alConectar;
    final repositorio = ref.read(localRepositoryProvider);
    final cliente = ref.read(dioClientProvider);
    final url = _urlController.text.trim();
    final usuario = _usuarioController.text.trim();
    final contrasena = _contrasenaController.text;
    final hayDatosLocales = widget.hayDatosLocales;

    setState(() => _conectando = true);
    cliente.cambiandoDeDatos = true;
    try {
      await repositorio.conectar(
        servidorUrl: url,
        usuario: usuario,
        contrasena: contrasena,
        reemplazarDatosLocales: hayDatosLocales,
      );
      contenedor.invalidate(estadoLocalProvider);
      // Cierra la sesión y muestra el inicio de sesión en cuanto todo salió bien.
      alConectar();
    } catch (error) {
      if (mounted) context.mostrarError(mensajeDeError(error));
    } finally {
      cliente.cambiandoDeDatos = false;
      if (mounted) setState(() => _conectando = false);
    }
  }

  Future<bool> _confirmarReemplazo() {
    return confirmarAccion(
      context,
      titulo: 'Conectar con el servidor',
      mensaje:
          'Se guardará una copia de los datos de este equipo y se mostrarán los '
          'del servidor. Tus datos locales no se envían a internet y podrás '
          'recuperarlos al desconectarte. Tendrás que iniciar sesión de nuevo '
          'con una cuenta del servidor. ¿Continuar?',
      etiquetaConfirmar: 'Conectar',
    );
  }

  @override
  Widget build(BuildContext context) {
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            controller: _urlController,
            keyboardType: TextInputType.url,
            inputFormatters: LongitudesCampo.hasta(LongitudesCampo.url),
            decoration: const InputDecoration(
              labelText: 'Dirección del servidor',
              hintText: 'http://192.168.1.10:8000',
              helperText:
                  'En una red local sin internet usa la IP del servidor.',
              prefixIcon: Icon(Icons.dns_outlined),
            ),
            validator: (valor) {
              final texto = valor?.trim() ?? '';
              if (!texto.startsWith('http://') &&
                  !texto.startsWith('https://')) {
                return 'Debe empezar con http:// o https://';
              }
              return texto.length > 8 ? null : 'Escribe la dirección completa';
            },
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _usuarioController,
            inputFormatters: LongitudesCampo.hasta(LongitudesCampo.usuario),
            decoration: const InputDecoration(
              labelText: 'Usuario o correo del servidor',
              helperText:
                  'Una cuenta del personal en el servidor, no la de este equipo.',
              helperMaxLines: 2,
              prefixIcon: Icon(Icons.person_outline),
            ),
            validator: (valor) =>
                (valor == null || valor.trim().isEmpty) ? 'Obligatorio' : null,
          ),
          const SizedBox(height: 16),
          CampoContrasena(
            controlador: _contrasenaController,
            etiqueta: 'Contraseña',
            alEnviar: _conectar,
            validator: (valor) =>
                (valor == null || valor.isEmpty) ? 'Obligatoria' : null,
          ),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: _conectando ? null : _conectar,
            child: _conectando
                ? const SizedBox(
                    height: 20,
                    width: 20,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : Text(widget.etiquetaBoton),
          ),
        ],
      ),
    );
  }
}
