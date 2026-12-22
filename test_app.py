"""Testes da janela, sem abrir nada na tela. Rodar com: python -m unittest"""
import os
import tempfile
import unittest
from datetime import date, datetime, time, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from app import (Aplicativo, Caixa, DialogoAdicionar, DialogoEditar, Janela,
                 aplicar_tema)
from dados import Dados

app = QApplication.instance() or Aplicativo([])
aplicar_tema(app)


class TesteJanela(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.hoje = date(2026, 12, 22)
        self.hora = time(6, 0)
        self.d = Dados(self.tmp.name)
        self.j = Janela(self.d, lambda: datetime.combine(self.hoje, self.hora))
        self.avisos = []
        self.j.avisar = lambda *a: self.avisos.append(a)
        self.j.show()

    def tearDown(self):
        self.j.bandeja.hide()
        self.j.deleteLater()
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
        self.j.conferir()
        self.assertEqual(self.j.dia, self.hoje)
        self.assertEqual((self.feitos(ontem), self.feitos(self.hoje)), (1, 0))

    def test_todas_as_telas_e_filtro(self):
        self.adicionar("a", "b")
        self.hoje += timedelta(days=1)
        self.j.conferir()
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

    def test_lembrete_avisa_uma_vez_so_o_que_falta(self):
        self.adicionar("a", "b")
        primeiro = next(c for c in self.caixas() if c.post["tipo"] == "reels")
        self.d.alternar(primeiro.post["id"])
        self.hora = time(7, 0)
        self.j.conferir()
        self.j.conferir()
        self.assertEqual(self.avisos, [("7h: 1 post para fazer", "Reels: @b")])
        self.assertEqual(sum(c.atrasado for c in self.caixas()), 1)

    def test_lembrete_desligado_e_primeiro_minuto_do_dia(self):
        self.adicionar("a")
        pid = self.d.perfis()[0]["id"]
        self.d.definir_horarios([pid], {"storie": ["00:00"]})
        self.hoje, self.hora = self.hoje + timedelta(days=1), time(0, 0)
        self.j.conferir()
        self.assertEqual(len(self.avisos), 1)
        self.d.definir_config("lembretes", "0")
        self.hora = time(23, 0)
        self.j.conferir()
        self.assertEqual(len(self.avisos), 1)

    def test_cta_avisa_as_11h_e_atrasa_depois_das_12h(self):
        self.adicionar("a")
        self.hora = time(10, 59)
        self.j.conferir()
        self.avisos.clear()

        def cta():
            return next(c for c in self.caixas() if c.post["tipo"] == "cta").atrasado
        self.hora = time(11, 0)
        self.j.conferir()
        self.assertIn("CTA (até 12h): @a", self.avisos[0][1])
        self.assertFalse(cta())
        self.hora = time(12, 0)
        self.j.conferir()
        self.assertFalse(cta())
        self.hora = time(12, 1)
        self.j.conferir()
        self.assertTrue(cta())

    def test_fechar_esconde_mas_sair_encerra(self):
        self.j.avisar = lambda *a: self.avisos.append(a)
        self.j.bandeja.isVisible = lambda: True
        self.j.close()
        self.assertFalse(self.j.saindo)
        self.assertEqual(len(self.avisos), 1)
        app.usar(self.j)
        app.ativado(Qt.ApplicationActive)  # clique no Dock
        self.assertTrue(self.j.isVisible())
        QApplication.sendEvent(app, QEvent(QEvent.Quit))  # ⌘Q
        self.assertTrue(self.j.saindo)
        app.janela = None

    def test_enter_confirma_os_dialogos(self):
        self.adicionar("a")
        pid = self.d.perfis()[0]["id"]
        editar = DialogoEditar(self.j, "a", self.d.metas(pid), self.d.horarios(pid))
        for dialogo, texto in ((editar, "Salvar"), (DialogoAdicionar(self.j), "Adicionar")):
            dialogo.show()
            padrao = [b.text() for b in dialogo.findChildren(QPushButton) if b.isDefault()]
            self.assertEqual(padrao, [texto])
            dialogo.close()

    def test_dialogo_le_horarios(self):
        self.adicionar("a")
        pid = self.d.perfis()[0]["id"]
        d = DialogoEditar(self.j, "a", self.d.metas(pid), self.d.horarios(pid))
        d.horas["reels"].setText("21h, 6h30")
        d.accept()
        self.assertEqual(d.horarios["reels"], ["06:30", "21:00"])


if __name__ == "__main__":
    unittest.main()
