import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/features/materials/presentation/widgets/controladores_material.dart';

void main() {
  test('el punto de millares no se toma como decimal', () {
    expect(ControladoresMaterial.leerValor('150.000'), 150000);
    expect(ControladoresMaterial.leerValor('1.250.000,50'), 1250000.5);
    expect(ControladoresMaterial.leerValor('150000.0'), 150000);
    expect(ControladoresMaterial.leerValor('12,5'), 12.5);
    expect(ControladoresMaterial.leerValor('abc'), isNull);
  });
}
