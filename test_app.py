"""Testes da janela, sem abrir nada na tela. Rodar com: python -m unittest"""
import os
import tempfile
import unittest
from datetime import date, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app import Caixa, Janela, aplicar_tema
from dados import Dados

app = QApplication.instance() or QApplication([])
aplicar_tema(app)


class TesteJanela(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.hoje = date(2026, 12, 22)
        self.d = Dados(self.tmp.name)
        self.j = Janela(self.d, lambda: self.hoje)
        self.j.show()

    def tearDown(self):
        self.j.close()
        self.d.fechar()
        self.tmp.cleanup()

    def caixas(self):
        return self.j.rolagem.widget().findChildren(Caixa)

    def feitos(self, dia):
        return sum(p["feitos"] for p in self.d.dia(dia, self.hoje))

    def adicionar(self, *nomes):
        for n in nomes:
            self.d.adicionar_perfil(n, self.hoje)
        self.j.desenhar()

    def test_clique_marca_e_desmarca(self):
        self.adicionar("a", "b")
        self.assertEqual(len(self.caixas()), 24)
        for esperado in (1, 0):
            QTest.mouseClick(self.caixas()[0], Qt.LeftButton)
            QTest.qWait(20)
            self.assertEqual(self.feitos(self.hoje), esperado)

    def test_teclas_na_tela_do_perfil(self):
        self.adicionar("a")
        self.j._abrir_numero(1)
        self.j.marcar_proximo("reels")
        self.j.marcar_proximo("reels")
        QTest.qWait(20)
        self.assertEqual(self.feitos(self.hoje), 2)

    def test_meia_noite_com_app_aberto(self):
        self.adicionar("a")
        ontem = self.hoje
        self.d.alternar(self.caixas()[0].post["id"])
        self.hoje += timedelta(days=1)
        self.j.conferir_dia()
        self.assertEqual(self.j.dia, self.hoje)
        self.assertEqual((self.feitos(ontem), self.feitos(self.hoje)), (1, 0))

    def test_todas_as_telas_e_filtro(self):
        self.adicionar("a", "b")
        self.hoje += timedelta(days=1)
        self.j.conferir_dia()
        for post in [c.post["id"] for c in self.caixas()[:12]]:
            self.d.alternar(post)
        self.j.filtrar(True)
        QTest.qWait(20)
        self.assertEqual(len(self.caixas()), 12)
        self.j.abrir("historico")
        self.j.mudar_dia(-1)
        self.assertEqual(self.j.tela, "historico")
        self.j.abrir("geral", self.hoje - timedelta(days=1))
        self.j.mudar_dia(1)
        self.j.mudar_dia(1)  # não passa de hoje
        self.assertEqual(self.j.dia, self.hoje)


if __name__ == "__main__":
    unittest.main()
