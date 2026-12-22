"""Salva imagens das telas com dados de exemplo: python telas.py PASTA"""
import random
import sys
import tempfile
from datetime import date, datetime, time, timedelta
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app import DialogoEditar, Janela, aplicar_tema
from dados import Dados

saida = Path(sys.argv[1])
saida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
aplicar_tema(app)
sorteio = random.Random(4)
dados = Dados(tempfile.mkdtemp())
hoje = date(2026, 12, 14)
janela = Janela(dados, lambda: datetime.combine(hoje, time(11, 20)))
janela.avisar = lambda *a: None
for nome in ("loja.principal", "receitas_da_ana", "fitness.diario", "viagens",
             "um.nome.de.usuario.bem.grande", "pets.fofos", "humor"):
    dados.adicionar_perfil(nome, hoje)
for i in range(9):
    for p in dados.dia(hoje, hoje):
        for post in (x for posts in p["posts"].values() for x in posts):
            if sorteio.random() < (.85 if i < 8 else .45):
                dados.alternar(post["id"])
    if i < 8:
        hoje += timedelta(days=1)
        janela.conferir()


def salvar(nome, w):
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.show()
    app.processEvents()
    app.processEvents()
    assert w.grab().save(str(saida / f"{nome}.png"))


janela.desenhar()
salvar("1-geral", janela)
janela._abrir_numero(1)
salvar("2-perfil", janela)
janela.abrir("historico")
salvar("3-historico", janela)
janela.resize(janela.minimumSize())
janela.abrir("geral", hoje - timedelta(days=1))
salvar("4-ontem-janela-minima", janela)
salvar("5-editar", DialogoEditar(janela, "loja.principal", dados.metas(1), dados.horarios(1)))
janela.bandeja.hide()
dados.fechar()
