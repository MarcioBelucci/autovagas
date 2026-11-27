import unittest

from filter import PADRAO, avaliar_vaga, validar


class PrioridadesTest(unittest.TestCase):
    def test_aprovacao_e_ordem(self):
        for titulo, pontos, aprovada in [
            ("Python Git", 11, True), ("IA AI Git", 6, False),
            ("SQL AI", 10, True), ("Python sênior", 0, False),
        ]:
            with self.subTest(titulo=titulo):
                resultado = avaliar_vaga({"titulo": titulo})
                self.assertEqual((resultado["score"], resultado["aprovada"]), (pontos, aprovada))

    def test_variacao_repetida(self):
        with self.assertRaises(ValueError):
            validar(dict(PADRAO, baixa="ai"))
