import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import database
import main
from filter import avaliar_vaga


class AutomacaoTest(unittest.TestCase):
    def test_perfil(self):
        for titulo, descricao, esperada in [
            ("Marketing", "English teamwork", False),
            ("Python júnior", "Mentoria com sênior", True),
            ("Python sênior", "", False),
        ]:
            with self.subTest(titulo=titulo):
                self.assertEqual(avaliar_vaga(dict(titulo=titulo, descricao=descricao))
                                 ["aprovada"], esperada)

    def test_reenvio_independente_e_deduplicacao(self):
        vaga = dict(link="https://example.org/vaga/1", titulo="Python")
        config = SimpleNamespace(TELEGRAM_BOT_TOKEN="teste", TELEGRAM_CHAT_ID="teste")
        with tempfile.TemporaryDirectory() as pasta, \
                patch.object(database, "DB_NAME", str(Path(pasta) / "teste.db")), \
                patch.dict(sys.modules, config=config), \
                patch.object(main, "buscar_vagas_remotar", side_effect=[
                    [vaga], RuntimeError("coleta indisponível"), [vaga]
                ]), patch.object(main, "enviar_alerta_telegram", side_effect=[
                    (False, "timeout"), (True, None)
                ]) as enviar:
            self.assertFalse(main.executar_automacao())
            self.assertFalse(main.executar_automacao())
            self.assertTrue(main.executar_automacao())
            self.assertEqual(enviar.call_count, 2)
            self.assertEqual(database.status_vaga(vaga["link"]), "enviada")
            conn = sqlite3.connect(database.DB_NAME)
            try:
                self.assertEqual(conn.execute(
                    "SELECT vagas_unicas, enviadas, falhas_envio FROM execucoes ORDER BY id"
                ).fetchall(), [(1, 0, 1), (None, 1, 0), (1, 0, 0)])
            finally:
                conn.close()
