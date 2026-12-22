"""Interface do Organizador de Posts."""
import os
import sys
import zlib
from datetime import date, datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (QColor, QDesktopServices, QFont, QIcon, QKeySequence, QPainter,
                           QPalette, QPen, QPixmap, QPolygonF, QShortcut)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QCheckBox, QDialog,
                               QDialogButtonBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox,
                               QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox,
                               QSystemTrayIcon, QVBoxLayout, QWidget)

import inicio
from dados import (JANELAS, TIPOS, Dados, atrasado, hora_curta, ler_horarios, limpar_nome,
                   pendencias, usuario_valido)

VERSAO = "1.3.0"
NOME_APP = "Organizador de Posts"
CORES = {"storie": "#F472A6", "cta": "#F5B544", "reels": "#8EA2FF", "teste": "#3FC9B0"}
MAC = sys.platform == "darwin"
SISTEMA = "Mac" if MAC else "Windows"
FONTE = "" if MAC else "font-family: 'Segoe UI';"  # no Mac, a fonte do sistema
# No Mac o Qt troca Ctrl por ⌘, e ⌘H já é "ocultar app"
TECLA_HISTORICO = "Ctrl+Y" if MAC else "Ctrl+H"
TECLAS = {"storie": "S", "cta": "C", "reels": "R", "teste": "T"}
FUNDO, PAINEL, LINHA = "#15171C", "#1E2128", "#323743"
TEXTO, FRACO, OK = "#F1F3F7", "#A3AABA", "#5FD38D"
SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

ESTILO = f"""
* {{ {FONTE} font-size: 14px; color: {TEXTO}; }}
QMainWindow, QDialog, QMessageBox, #pagina {{ background: {FUNDO}; }}
QScrollArea {{ border: none; background: transparent; }}
#lateral {{ background: {PAINEL}; }}
#cartao {{ background: {PAINEL}; border-radius: 10px; }}
#titulo {{ font-size: 24px; font-weight: 600; }}
#numero {{ font-size: 22px; font-weight: 600; }}
#subtitulo {{ font-size: 16px; font-weight: 600; }}
#fraco {{ color: {FRACO}; }}
#divisor {{ background: {LINHA}; }}
QPushButton {{ background: #2A2E38; border: 1px solid {LINHA}; border-radius: 7px;
               padding: 7px 13px; }}
QPushButton:hover {{ background: #353A47; }}
QPushButton:focus {{ border-color: #8EA2FF; }}
QPushButton:disabled {{ color: #666D7C; background: {PAINEL}; }}
QPushButton:default {{ background: #4C5FD5; border-color: #4C5FD5; }}
QPushButton#nome {{ background: transparent; border: 1px solid transparent; text-align: left;
                    font-weight: 600; padding: 7px 4px; }}
QPushButton#nome:hover {{ text-decoration: underline; }}
QPushButton#nome:focus {{ border-color: #8EA2FF; }}
QProgressBar {{ background: {LINHA}; border: none; border-radius: 3px; max-height: 6px;
                min-height: 6px; }}
QProgressBar::chunk {{ background: #8EA2FF; border-radius: 3px; }}
QProgressBar[completo="true"]::chunk {{ background: {OK}; }}
QLineEdit, QPlainTextEdit {{ background: {PAINEL}; border: 1px solid {LINHA};
    border-radius: 7px; padding: 6px; selection-background-color: #4C5FD5; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid #7C8496; border-radius: 4px;
    background: {FUNDO}; }}
QCheckBox::indicator:checked {{ background: #8EA2FF; border-color: #8EA2FF; }}
QCheckBox:focus {{ text-decoration: underline; }}
QMenu {{ background: {PAINEL}; border: 1px solid {LINHA}; padding: 5px; }}
QMenu::item {{ padding: 7px 22px; border-radius: 5px; }}
QMenu::item:selected {{ background: #353A47; }}
QToolTip {{ background: #2A2E38; color: {TEXTO}; border: 1px solid {LINHA}; padding: 4px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #454B59; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
"""


def aplicar_tema(app):
    app.setStyle("Fusion")
    p = QPalette()
    for papel, cor in ((QPalette.Window, FUNDO), (QPalette.Base, PAINEL),
                       (QPalette.Button, "#4A5160"), (QPalette.WindowText, TEXTO),
                       (QPalette.Text, TEXTO), (QPalette.ButtonText, TEXTO),
                       (QPalette.PlaceholderText, "#8890A0"), (QPalette.Highlight, "#4C5FD5"),
                       (QPalette.HighlightedText, TEXTO)):
        p.setColor(papel, QColor(cor))
    app.setPalette(p)
    app.setStyleSheet(ESTILO)


def exibir(nome):
    return "@" + nome if usuario_valido(nome) else nome


def nome_tecla(tecla):
    """'Ctrl+N' no Windows, '⌘N' no Mac."""
    return QKeySequence(tecla).toString(QKeySequence.NativeText)


def data_curta(d):
    return f"{SEMANA[d.weekday()]}, {d:%d/%m}"


def janela_texto(tipo):
    inicio, fim = JANELAS[tipo]
    return f"entre {hora_curta(inicio)} e {hora_curta(fim)}"


def texto_lembrete(itens):
    """Título e texto do aviso para uma lista de (hora, tipo, perfil)."""
    linhas = []
    for tipo, (titulo, _) in TIPOS.items():
        nomes = [exibir(nome) for _, t, nome in itens if t == tipo]
        nomes = list(dict.fromkeys(nomes))
        if nomes:
            resto = f" e mais {len(nomes) - 3}" if len(nomes) > 3 else ""
            prazo = f" (até {hora_curta(JANELAS[tipo][1])})" if tipo in JANELAS else ""
            linhas.append(f"{titulo}{prazo}: {', '.join(nomes[:3])}{resto}")
    n = len(itens)
    return (f"{hora_curta(itens[-1][0])}: {n} {'post' if n == 1 else 'posts'} para fazer",
            "\n".join(linhas))


def rotulo(texto, nome="", cor=None, quebra=False):
    w = QLabel(texto)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(nome)
    w.setWordWrap(quebra)
    if cor:
        w.setStyleSheet(f"color: {cor}; font-weight: 600;")
    return w


def botao(texto, acao, dica="", nome=""):
    b = QPushButton(texto)
    b.setObjectName(nome)
    b.setToolTip(dica)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda: acao())
    return b


def barra(feitos, total):
    b = QProgressBar()
    b.setTextVisible(False)
    b.setRange(0, max(total, 1))
    b.setValue(feitos)
    b.setProperty("completo", total > 0 and feitos == total)
    return b


def cartao():
    f = QFrame()
    f.setObjectName("cartao")
    return f


def desenhar_check(p, r, cor, espessura):
    p.setPen(QPen(QColor(cor), espessura, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(QPolygonF([
        QPointF(r.x() + r.width() * .27, r.y() + r.height() * .52),
        QPointF(r.x() + r.width() * .43, r.y() + r.height() * .68),
        QPointF(r.x() + r.width() * .74, r.y() + r.height() * .34)]))


def icone_app():
    icone = QIcon()
    for lado in (16, 32, 48, 256):
        pix = QPixmap(lado, lado)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#4C5FD5"))
        r = QRectF(0, 0, lado, lado)
        p.drawRoundedRect(r, lado * .22, lado * .22)
        desenhar_check(p, r, "#FFFFFF", lado * .11)
        p.end()
        icone.addPixmap(pix)
    return icone


class Caixa(QAbstractButton):
    """Um post: contorno com horário = falta; destacado = passou da hora; ✓ = postado."""

    def __init__(self, post, indice, lado, acao, hora=None, passou=False):
        super().__init__()
        self.post, self.lado = post, lado
        self.atrasado = passou and not post["feito_em"]
        self.legenda = hora_curta(hora) if hora else str(indice)
        sugestao = f"sugerido às {self.legenda}"
        if hora and post["tipo"] in JANELAS:
            inicio, fim = JANELAS[post["tipo"]]
            self.legenda = f"{int(inicio[:2])}–{hora_curta(fim)}"
            sugestao = "postar " + janela_texto(post["tipo"])
        self.cor = CORES[post["tipo"]]
        self.setFixedSize(lado + 6, lado)
        self.setCursor(Qt.PointingHandCursor)
        feito = post["feito_em"]
        estado = "falta postar"
        if feito:
            quando = datetime.fromisoformat(feito)
            estado = "postado"
            if quando.date().isoformat() == post["dia"]:
                estado += f" às {quando:%H:%M}"
        elif hora:
            estado += f", {sugestao}"
            if self.atrasado:
                estado += " (passou da hora)"
        texto = f"{TIPOS[post['tipo']][0]} {indice}: {estado}"
        self.setToolTip(texto)
        self.setAccessibleName(texto)
        self.clicked.connect(lambda: acao(post["id"]))

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        cor = QColor(self.cor)
        if self.hasFocus():
            p.setPen(QPen(QColor(TEXTO), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 9, 9)
        fundo = QColor(cor)
        if self.post["feito_em"]:
            fundo = cor.lighter(112) if self.underMouse() else cor
        else:
            fundo.setAlpha(110 if self.underMouse() else 70 if self.atrasado else 14)
        borda = QColor(cor)
        borda.setAlpha(255 if self.post["feito_em"] or self.underMouse() or self.atrasado
                       else 150)
        p.setPen(QPen(borda, 1.5))
        p.setBrush(fundo)
        p.drawRoundedRect(r, 7, 7)
        if self.post["feito_em"]:
            meio = QRectF(r.center().x() - r.height() / 2, r.y(), r.height(), r.height())
            desenhar_check(p, meio, FUNDO, self.lado * .075)
        else:
            fonte = QFont(self.font())
            fonte.setPixelSize(14 if self.lado > 45 else 10 if len(self.legenda) > 5 else 11)
            fonte.setWeight(QFont.DemiBold if self.atrasado else QFont.Normal)
            p.setFont(fonte)
            p.setPen(QColor(TEXTO) if self.atrasado else cor)
            p.drawText(r, Qt.AlignCenter, self.legenda)


class ItemLateral(QAbstractButton):
    """Aba da lateral, com o progresso de hoje."""

    def __init__(self, texto, acao, feitos=None, total=0):
        super().__init__()
        self.feitos, self.total = feitos, total
        self.setText(texto)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44 if feitos is not None else 38)
        self.setToolTip(texto)
        self.setAccessibleName(texto if feitos is None else f"{texto}: {feitos} de {total}")
        self.clicked.connect(lambda: acao())

    def sizeHint(self):
        return QSize(200, self.height())

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.isChecked() or self.underMouse():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#353A47" if self.isChecked() else "#282C35"))
            p.drawRoundedRect(r, 7, 7)
        if self.hasFocus():
            p.setPen(QPen(QColor("#8EA2FF"), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r, 7, 7)
        fonte = QFont(self.font())
        fonte.setWeight(QFont.DemiBold if self.isChecked() else QFont.Normal)
        p.setFont(fonte)
        texto = r.adjusted(11, 0, -11, 0)
        if self.feitos is not None:
            texto.setBottom(r.bottom() - 7)
            completo = self.total > 0 and self.feitos == self.total
            p.setPen(QColor(OK if completo else FRACO))
            p.drawText(texto, Qt.AlignRight | Qt.AlignVCenter,
                       "Tudo ✓" if completo else f"{self.feitos}/{self.total}")
            trilho = QRectF(texto.x(), r.bottom() - 7, texto.width(), 3)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(LINHA))
            p.drawRoundedRect(trilho, 1.5, 1.5)
            if self.feitos:
                trilho.setWidth(trilho.width() * self.feitos / self.total)
                p.setBrush(QColor(OK if completo else "#8EA2FF"))
                p.drawRoundedRect(trilho, 1.5, 1.5)
            texto.setRight(texto.right() - 58)
        p.setPen(QColor(TEXTO))
        p.drawText(texto, Qt.AlignLeft | Qt.AlignVCenter,
                   p.fontMetrics().elidedText(self.text(), Qt.ElideRight, int(texto.width())))


class DialogoAdicionar(QDialog):
    def __init__(self, pai):
        super().__init__(pai)
        self.setWindowTitle("Adicionar perfis")
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.setSpacing(10)
        v.addWidget(rotulo("Escreva um perfil por linha. Pode colar o @ ou o link.", quebra=True))
        self.campo = QPlainTextEdit()
        self.campo.setPlaceholderText("@perfil1\n@perfil2\n@perfil3")
        self.campo.setTabChangesFocus(True)
        v.addWidget(self.campo)
        v.addWidget(rotulo("Cada perfil começa com 1 Storie, 1 CTA, 5 Reels e 5 Reels teste "
                           "por dia. Dá para mudar depois.", "fraco", quebra=True))
        v.addWidget(caixa_botoes(self, "Adicionar"))


class DialogoEditar(QDialog):
    def __init__(self, pai, nome, metas, horarios):
        super().__init__(pai)
        self.setWindowTitle("Editar perfil")
        self.setMinimumWidth(520)
        v = QVBoxLayout(self)
        v.setSpacing(12)
        form = QFormLayout()
        form.setSpacing(10)
        self.nome = QLineEdit(nome)
        form.addRow("Nome", self.nome)
        self.campos, self.horas = {}, {}
        for tipo, (titulo, _) in TIPOS.items():
            s = QSpinBox()
            s.setRange(0, 20)
            s.setValue(metas[tipo])
            s.setMinimumHeight(34)
            self.campos[tipo] = s
            s.setFixedWidth(64)
            if tipo in JANELAS:
                linha = QHBoxLayout()
                linha.addWidget(s)
                linha.addWidget(rotulo(f"sempre {janela_texto(tipo)}", "fraco"), 1)
                form.addRow(f"{titulo} por dia", linha)
                continue
            horas = QLineEdit(", ".join(hora_curta(x) for x in horarios[tipo]))
            horas.setPlaceholderText("Horários, ex.: 7h, 15h30")
            horas.setAccessibleName(f"Horários de {titulo}")
            self.horas[tipo] = horas
            linha = QHBoxLayout()
            linha.addWidget(s)
            linha.addWidget(rotulo("às", "fraco"))
            linha.addWidget(horas, 1)
            form.addRow(f"{titulo} por dia", linha)
        v.addLayout(form)
        self.todos = QCheckBox("Usar estas metas e horários em todos os perfis")
        v.addWidget(self.todos)
        v.addWidget(rotulo("As metas valem a partir de hoje. Os dias anteriores não mudam.",
                           "fraco", quebra=True))
        v.addWidget(caixa_botoes(self, "Salvar"))

    def accept(self):
        self.horarios = {}
        for tipo, campo in self.horas.items():
            try:
                self.horarios[tipo] = ler_horarios(campo.text())
            except ValueError as erro:
                QMessageBox.warning(self, NOME_APP, f"Não entendi o horário \"{erro}\" em "
                                    f"{TIPOS[tipo][0]}. Use, por exemplo: 7h, 15h30, 21h")
                campo.setFocus()
                return
        super().accept()


def caixa_botoes(dialogo, texto):
    b = QDialogButtonBox()
    ok = b.addButton(texto, QDialogButtonBox.AcceptRole)
    ok.setDefault(True)
    cancelar = b.addButton("Cancelar", QDialogButtonBox.RejectRole)
    # no Mac o Cancelar vem primeiro e viraria o botão do Enter
    cancelar.setAutoDefault(False)
    b.accepted.connect(dialogo.accept)
    b.rejected.connect(dialogo.reject)
    return b


class Janela(QMainWindow):
    def __init__(self, dados, relogio=datetime.now):
        super().__init__()
        self.dados, self.relogio = dados, relogio
        self.agora = relogio()
        self.hoje = self.agora.date()
        self.saindo = False
        dados.virar_dia(self.hoje)
        self.tela, self.dia, self.perfil_id = "geral", self.hoje, None
        self.so_pendentes = False
        self.setWindowTitle(NOME_APP)
        self.resize(1240, 780)
        self.setMinimumSize(1180, 560)

        raiz = QWidget()
        raiz.setObjectName("pagina")
        h = QHBoxLayout(raiz)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        lateral = QWidget()
        lateral.setObjectName("lateral")
        lateral.setFixedWidth(236)
        lv = QVBoxLayout(lateral)
        lv.setContentsMargins(10, 14, 10, 12)
        self.rolagem_lateral = self._rolagem()
        lv.addWidget(self.rolagem_lateral)
        lembretes = QCheckBox("Lembretes nos horários")
        lembretes.setToolTip("Avisa quando chega a hora de um post que falta")
        lembretes.setChecked(dados.config("lembretes", "1") == "1")
        lembretes.toggled.connect(
            lambda ligado: dados.definir_config("lembretes", "1" if ligado else "0"))
        lv.addWidget(lembretes)
        if inicio.disponivel():
            abrir_junto = QCheckBox(f"Abrir com o {SISTEMA}")
            ligado = dados.config("abrir_com_windows", "1") == "1"
            abrir_junto.setChecked(ligado)
            abrir_junto.toggled.connect(self.abrir_com_windows)
            lv.addWidget(abrir_junto)
            self.abrir_com_windows(ligado)  # corrige o caminho se o .exe mudou de pasta
        lv.addSpacing(6)
        lv.addWidget(botao("+ Adicionar perfis", self.adicionar, nome_tecla("Ctrl+N")))
        h.addWidget(lateral)
        self.rolagem = self._rolagem()
        h.addWidget(self.rolagem, 1)
        self.setCentralWidget(raiz)

        self._atalho("Ctrl+0", lambda: self.abrir("geral", self.hoje))
        for n in range(1, 10):
            self._atalho(f"Ctrl+{n}", lambda n=n: self._abrir_numero(n))
        self._atalho(TECLA_HISTORICO, lambda: self.abrir("historico"))
        self._atalho("Ctrl+N", self.adicionar)
        self._atalho("Alt+Left", lambda: self.mudar_dia(-1))
        self._atalho("Alt+Right", lambda: self.mudar_dia(1))
        for tipo, tecla in TECLAS.items():
            self._atalho(tecla, lambda t=tipo: self.marcar_proximo(t))

        # Ícone perto do relógio: mantém os lembretes com a janela fechada
        self.bandeja = QSystemTrayIcon(icone_app(), self)
        self.bandeja.setToolTip(NOME_APP)
        self.menu_bandeja = QMenu(self)
        self.menu_bandeja.addAction("Abrir", self.trazer)
        self.menu_bandeja.addAction("Sair", self.sair)
        self.bandeja.setContextMenu(self.menu_bandeja)
        if not MAC:  # no Mac, clicar no ícone já abre o menu
            self.bandeja.activated.connect(
                lambda motivo: motivo == QSystemTrayIcon.Trigger and self.trazer())
        self.bandeja.messageClicked.connect(self.abrir_do_aviso)
        self.bandeja.show()

        self.timer = QTimer(self, interval=15000)
        self.timer.timeout.connect(self.conferir)
        self.timer.start()
        self.desenhar()

    def _rolagem(self):
        s = QScrollArea()
        s.setWidgetResizable(True)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        s.setFocusPolicy(Qt.NoFocus)
        s.viewport().setAutoFillBackground(False)
        return s

    def _atalho(self, tecla, acao):
        QShortcut(QKeySequence(tecla), self).activated.connect(acao)

    # ---------- navegação e ações ----------
    def abrir(self, tela, dia=None, perfil_id=None):
        self.tela, self.perfil_id = tela, perfil_id
        self.dia = dia or self.dia
        self.desenhar(topo=True)

    def _abrir_numero(self, n):
        perfis = self.dados.perfis()
        if n <= len(perfis):
            self.abrir("perfil", self.hoje, perfis[n - 1]["id"])

    def mudar_dia(self, passo):
        novo = self.dia + timedelta(days=passo)
        if self.tela != "historico" and novo <= self.hoje:
            self.abrir(self.tela, novo, self.perfil_id)

    def conferir(self):
        """A cada poucos segundos: vira o dia e avisa os horários que chegaram."""
        antes, self.agora = self.agora, self.relogio()
        passaram = self._quantos_atrasados(antes)
        desde = f"{antes:%H:%M}"
        hoje = self.agora.date()
        virou = hoje != self.hoje
        if virou:
            self.dados.virar_dia(hoje)
            if self.dia == self.hoje or self.dia > hoje:
                self.dia = hoje
            self.hoje = hoje
            desde = ""
        chegaram = [i for i in self.dados.pendentes_com_hora(hoje)
                    if desde < i[0] <= f"{self.agora:%H:%M}"]
        if chegaram and self.dados.config("lembretes", "1") == "1":
            self.avisar(*texto_lembrete(chegaram))
        if virou or chegaram or self._quantos_atrasados(self.agora) != passaram:
            self.desenhar()

    def abrir_com_windows(self, ligado):
        self.dados.definir_config("abrir_com_windows", "1" if ligado else "0")
        try:
            inicio.configurar(ligado)
        except OSError:
            QMessageBox.warning(self, NOME_APP, f"O {SISTEMA} não deixou mudar a abertura "
                                                "automática.")

    def _quantos_atrasados(self, momento):
        return sum(atrasado(tipo, hora, f"{momento:%H:%M}")
                   for hora, tipo, _ in self.dados.pendentes_com_hora(self.hoje))

    def avisar(self, titulo, texto):
        self.bandeja.showMessage(titulo, texto, icone_app(), 10000)

    def abrir_do_aviso(self):
        self.trazer()
        self.abrir("geral", self.hoje)

    def trazer(self):
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    def sair(self):
        self.saindo = True
        self.bandeja.hide()
        QApplication.quit()

    def closeEvent(self, e):
        if self.saindo or not self.bandeja.isVisible():
            e.accept()
            QApplication.quit()
            return
        e.ignore()
        self.hide()
        if not self.dados.config("avisou_bandeja"):
            self.dados.definir_config("avisou_bandeja", "1")
            onde, como = (("na barra de menus", "clique no ícone") if MAC else
                          ("perto do relógio", "clique no ícone com o botão direito"))
            self.avisar("O app continua aberto", f"Ele fica {onde} para enviar os lembretes. "
                        f"Para fechar de vez, {como} e escolha Sair.")

    def alternar(self, post_id):
        self.dados.alternar(post_id)
        # espera o clique terminar antes de recriar os botões
        QTimer.singleShot(0, self.desenhar)

    def marcar_proximo(self, tipo):
        if self.tela != "perfil":
            return
        for p in self.dados.dia(self.dia, self.hoje):
            if p["id"] == self.perfil_id:
                for post in p["posts"][tipo]:
                    if not post["feito_em"]:
                        self.alternar(post["id"])
                        return

    def adicionar(self):
        d = DialogoAdicionar(self)
        if d.exec():
            nomes = [n for n in d.campo.toPlainText().splitlines() if n.strip()]
            repetidos = [n.strip() for n in nomes
                         if not self.dados.adicionar_perfil(n, self.hoje)]
            self.abrir("geral", self.hoje)
            if repetidos:
                QMessageBox.information(self, NOME_APP,
                                        "Já estavam na lista: " + ", ".join(repetidos))

    def editar(self, perfil_id, nome):
        d = DialogoEditar(self, nome, self.dados.metas(perfil_id),
                          self.dados.horarios(perfil_id))
        if not d.exec():
            return
        ids = [p["id"] for p in self.dados.perfis()] if d.todos.isChecked() else [perfil_id]
        self.dados.definir_metas(ids, {t: c.value() for t, c in d.campos.items()}, self.hoje)
        self.dados.definir_horarios(ids, d.horarios)
        if not self.dados.renomear(perfil_id, d.nome.text()):
            QMessageBox.warning(self, NOME_APP, "O nome não foi alterado: ele está vazio ou "
                                                "já é usado por outro perfil.")
        self.desenhar()

    def remover(self, perfil_id, nome):
        m = QMessageBox(QMessageBox.Question, "Remover perfil",
                        f"Remover {exibir(nome)} das tarefas?\n\nOs dias anteriores continuam "
                        "no histórico. Para voltar, adicione o mesmo nome.", parent=self)
        sim = m.addButton("Remover", QMessageBox.AcceptRole)
        nao = m.addButton("Cancelar", QMessageBox.RejectRole)
        m.setDefaultButton(nao)
        m.exec()
        if m.clickedButton() is sim:
            self.dados.remover_perfil(perfil_id, self.hoje)
            self.abrir("geral", self.hoje)

    def menu_perfil(self, perfil_id, nome, ponto):
        m = QMenu(self)
        m.addAction("Editar nome, metas e horários", lambda: self.editar(perfil_id, nome))
        if usuario_valido(nome):
            m.addAction("Abrir no Instagram", lambda: self.instagram(nome))
        m.addSeparator()
        m.addAction("Mover para cima", lambda: self.mover(perfil_id, -1))
        m.addAction("Mover para baixo", lambda: self.mover(perfil_id, 1))
        m.addSeparator()
        m.addAction("Remover perfil", lambda: self.remover(perfil_id, nome))
        m.exec(ponto)

    def mover(self, perfil_id, passo):
        self.dados.mover(perfil_id, passo)
        self.desenhar()

    def instagram(self, nome):
        QDesktopServices.openUrl(QUrl(f"https://www.instagram.com/{limpar_nome(nome)}/"))

    def filtrar(self, ligado):
        self.so_pendentes = ligado
        QTimer.singleShot(0, self.desenhar)

    # ---------- desenho ----------
    def desenhar(self, topo=False):
        foco = QApplication.focusWidget()
        post_foco = foco.post["id"] if isinstance(foco, Caixa) else None
        altura = 0 if topo else self.rolagem.verticalScrollBar().value()
        altura_lateral = self.rolagem_lateral.verticalScrollBar().value()
        self.setUpdatesEnabled(False)
        try:
            self._desenhar_lateral()
            pagina = QWidget()
            pagina.setObjectName("pagina")
            v = QVBoxLayout(pagina)
            v.setContentsMargins(26, 20, 26, 24)
            v.setSpacing(14)
            if not self.dados.perfis() and self.tela != "historico" and self.dia == self.hoje:
                self._tela_vazia(v)
            else:
                {"geral": self._tela_geral, "perfil": self._tela_perfil,
                 "historico": self._tela_historico}[self.tela](v)
            v.addStretch()
            self.rolagem.setWidget(pagina)
            pagina.layout().activate()
            self.rolagem.verticalScrollBar().setValue(altura)
            self.rolagem_lateral.verticalScrollBar().setValue(altura_lateral)
            for c in pagina.findChildren(Caixa):
                if c.post["id"] == post_foco:
                    c.setFocus()
        finally:
            self.setUpdatesEnabled(True)

    def _desenhar_lateral(self):
        w = QWidget()
        w.setObjectName("lateral")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 4, 0)
        v.setSpacing(3)
        grupo = QButtonGroup(w)
        dia = self.dados.dia(self.hoje, self.hoje)
        contas = {p["id"]: (p["feitos"], p["total"]) for p in dia}
        geral = ItemLateral("Visão geral", lambda: self.abrir("geral", self.hoje),
                            sum(p["feitos"] for p in dia), sum(p["total"] for p in dia))
        historico = ItemLateral("Histórico", lambda: self.abrir("historico"))
        geral.setChecked(self.tela == "geral")
        historico.setChecked(self.tela == "historico")
        for item in (geral, historico):
            grupo.addButton(item)
            v.addWidget(item)
        v.addSpacing(10)
        v.addWidget(rotulo("  Perfis", "fraco"))
        for p in self.dados.perfis():
            pid, nome = p["id"], p["nome"]
            item = ItemLateral(exibir(nome), lambda pid=pid: self.abrir("perfil", self.hoje, pid),
                               *contas.get(pid, (0, 0)))
            item.setChecked(self.tela == "perfil" and self.perfil_id == pid)
            item.setContextMenuPolicy(Qt.CustomContextMenu)
            item.customContextMenuRequested.connect(
                lambda ponto, i=item, pid=pid, nome=nome:
                self.menu_perfil(pid, nome, i.mapToGlobal(ponto)))
            grupo.addButton(item)
            v.addWidget(item)
        v.addStretch()
        self.rolagem_lateral.setWidget(w)

    def _tela_vazia(self, v):
        v.addSpacing(120)
        for w in (rotulo("Adicione seus perfis para começar", "titulo"),
                  rotulo("Cole todos de uma vez, um por linha. As tarefas de hoje são criadas "
                         "na hora e se repetem todos os dias.", "fraco")):
            v.addWidget(w, 0, Qt.AlignHCenter)
        v.addWidget(botao("Adicionar perfis", self.adicionar), 0, Qt.AlignHCenter)

    def _cabecalho(self, v, titulo, extras=()):
        h = QHBoxLayout()
        h.addWidget(rotulo(titulo, "titulo"))
        for w in extras:
            h.addWidget(w)
        h.addStretch()
        if self.dia != self.hoje:
            h.addWidget(botao("Voltar para hoje",
                              lambda: self.abrir(self.tela, self.hoje, self.perfil_id)))
        h.addWidget(botao("‹", lambda: self.mudar_dia(-1), f"Dia anterior ({nome_tecla('Alt+Left')})"))
        atraso = (self.hoje - self.dia).days
        prefixo = {0: "Hoje, ", 1: "Ontem, "}.get(atraso, "")
        d = rotulo(prefixo + data_curta(self.dia), "subtitulo")
        d.setAlignment(Qt.AlignCenter)
        d.setMinimumWidth(190)
        h.addWidget(d)
        proximo = botao("›", lambda: self.mudar_dia(1), f"Próximo dia ({nome_tecla('Alt+Right')})")
        proximo.setEnabled(atraso > 0)
        h.addWidget(proximo)
        v.addLayout(h)

    def _tela_geral(self, v):
        self._cabecalho(v, "Visão geral")
        linhas = self.dados.dia(self.dia, self.hoje)
        if self.dia == self.hoje:
            h = QHBoxLayout()
            h.setSpacing(14)
            h.addWidget(self._resumo_hoje(linhas), 1)
            h.addWidget(self._resumo_ontem(), 1)
            v.addLayout(h)
        if not linhas:
            v.addWidget(rotulo("Não há tarefas registradas neste dia.", "fraco"))
            return
        v.addWidget(self._tabela(linhas))

    def _resumo_hoje(self, linhas):
        f = cartao()
        v = QVBoxLayout(f)
        v.setContentsMargins(18, 14, 18, 16)
        feitos, total = sum(p["feitos"] for p in linhas), sum(p["total"] for p in linhas)
        falta = total - feitos
        v.addWidget(rotulo("Falta postar hoje", "fraco"))
        v.addWidget(rotulo(f"{falta} de {total} posts" if falta else "Nada, tudo postado ✓",
                           "numero"))
        v.addWidget(barra(feitos, total))
        g = QGridLayout()
        g.setHorizontalSpacing(18)
        for i, (tipo, (nome, _)) in enumerate(TIPOS.items()):
            n = sum(not x["feito_em"] for p in linhas for x in p["posts"][tipo])
            g.addWidget(rotulo(f"{nome}: {n}" if n else f"{nome} ✓", cor=CORES[tipo]), 0, i)
        g.setColumnStretch(len(TIPOS), 1)
        v.addLayout(g)
        itens = self.dados.pendentes_com_hora(self.hoje)
        agora = f"{self.agora:%H:%M}"
        passou = sum(atrasado(tipo, hora, agora) for hora, tipo, _ in itens)
        if passou:
            v.addWidget(rotulo(f"{passou} já {'passou' if passou == 1 else 'passaram'} da hora "
                               "(destacados na tabela)"))
        for tipo, (inicio, fim) in JANELAS.items():
            n = sum(t == tipo for _, t, _ in itens)
            if n and inicio <= agora <= fim:
                v.addWidget(rotulo(f"Agora: {n} {TIPOS[tipo][0]} para postar até "
                                   f"{hora_curta(fim)}", cor=CORES[tipo]))
        proximos = [i for i in itens if i[0] > agora]
        if proximos:
            hora = proximos[0][0]
            tipos = [t for h, t, _ in proximos if h == hora]
            v.addWidget(rotulo(f"Próximo horário: {hora_curta(hora)}, " + ", ".join(
                f"{tipos.count(t)} {TIPOS[t][0]}" for t in TIPOS if t in tipos), "fraco"))
        v.addStretch()
        return f

    def _resumo_ontem(self):
        f = cartao()
        v = QVBoxLayout(f)
        v.setContentsMargins(18, 14, 18, 16)
        ontem = self.hoje - timedelta(days=1)
        linhas = self.dados.dia(ontem, self.hoje)
        topo = QHBoxLayout()
        topo.addWidget(rotulo(f"Postado ontem ({data_curta(ontem)})", "fraco"))
        topo.addStretch()
        v.addLayout(topo)
        if not linhas:
            v.addWidget(rotulo("Ainda não há registro", "numero"))
            v.addWidget(rotulo("O resumo de ontem aparece aqui a partir de amanhã.", "fraco",
                               quebra=True))
            v.addStretch()
            return f
        topo.addWidget(botao("Ver ou corrigir", lambda: self.abrir("geral", ontem)))
        feitos, total = sum(p["feitos"] for p in linhas), sum(p["total"] for p in linhas)
        v.addWidget(rotulo(f"{feitos} de {total} posts", "numero"))
        v.addWidget(barra(feitos, total))
        faltou = [p for p in linhas if p["feitos"] < p["total"]]
        if not faltou:
            v.addWidget(rotulo("Todos os perfis completos ✓", cor=OK))
        for p in faltou[:3]:
            v.addWidget(rotulo(f"{exibir(p['nome'])} ficou sem {pendencias(p['posts'])}",
                               "fraco", quebra=True))
        if len(faltou) > 3:
            v.addWidget(rotulo(f"e mais {len(faltou) - 3} perfis incompletos", "fraco"))
        v.addStretch()
        return f

    def _tabela(self, linhas):
        f = cartao()
        fora = QVBoxLayout(f)
        fora.setContentsMargins(18, 12, 18, 14)
        topo = QHBoxLayout()
        topo.addWidget(rotulo("Clique no quadrado para marcar ou desmarcar.", "fraco"))
        topo.addStretch()
        filtro = QCheckBox("Mostrar só quem falta")
        filtro.setChecked(self.so_pendentes)
        filtro.toggled.connect(self.filtrar)
        topo.addWidget(filtro)
        fora.addLayout(topo)

        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(5)
        g.addWidget(rotulo("Perfil", "fraco"), 0, 0)
        for c, (tipo, (nome, _)) in enumerate(TIPOS.items(), 1):
            g.addWidget(rotulo(nome, cor=CORES[tipo]), 0, c)
        g.addWidget(rotulo("Progresso", "fraco"), 0, 5)
        visiveis = [p for p in linhas
                    if not self.so_pendentes or p["feitos"] < p["total"]]
        for i, p in enumerate(visiveis):
            r = i * 2 + 2
            divisor = QFrame()
            divisor.setObjectName("divisor")
            divisor.setFixedHeight(1)
            g.addWidget(divisor, r - 1, 0, 1, 6)
            nome = botao("", lambda pid=p["id"]: self.abrir("perfil", self.dia, pid),
                         f"Abrir {exibir(p['nome'])}", "nome")
            nome.setFixedWidth(160)
            nome.ensurePolished()
            nome.setText(nome.fontMetrics().elidedText(exibir(p["nome"]), Qt.ElideRight, 146))
            nome.setAccessibleName(exibir(p["nome"]))
            nome.setEnabled(bool(p["ativo"]))
            g.addWidget(nome, r, 0)
            horas = self.dados.horarios(p["id"])
            for c, tipo in enumerate(TIPOS, 1):
                g.addWidget(self._caixas(p["posts"][tipo], 36, horas[tipo]), r, c, Qt.AlignLeft)
            fim = QWidget()
            fv = QVBoxLayout(fim)
            fv.setContentsMargins(0, 0, 0, 0)
            fv.setSpacing(5)
            completo = p["feitos"] == p["total"]
            fv.addStretch()
            fv.addWidget(rotulo("Completo ✓" if completo else f"{p['feitos']} de {p['total']}",
                                cor=OK if completo else None))
            fv.addWidget(barra(p["feitos"], p["total"]))
            fv.addStretch()
            g.addWidget(fim, r, 5)
        g.setColumnStretch(5, 1)
        g.setColumnMinimumWidth(5, 90)
        fora.addLayout(g)
        if not visiveis:
            fora.addWidget(rotulo("Todos os perfis estão completos ✓", cor=OK))
        return f

    def _caixas(self, posts, lado, horas):
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(2)
        for i, post in enumerate(posts):
            hora = horas[i] if i < len(horas) else None
            passou = (bool(hora) and self.dia == self.hoje
                      and atrasado(post["tipo"], hora, f"{self.agora:%H:%M}"))
            g.addWidget(Caixa(post, i + 1, lado, self.alternar, hora, passou), i // 5, i % 5)
        if not posts:
            g.addWidget(rotulo("–", "fraco"))
        return w

    def _tela_perfil(self, v):
        perfil = next((p for p in self.dados.perfis() if p["id"] == self.perfil_id), None)
        if not perfil:
            self.tela = "geral"
            return self._tela_geral(v)
        pid, nome = perfil["id"], perfil["nome"]
        extras = [botao("Editar", lambda: self.editar(pid, nome), "Nome, metas e horários")]
        if usuario_valido(nome):
            extras.append(botao("Abrir no Instagram", lambda: self.instagram(nome)))
        self._cabecalho(v, exibir(nome), extras)

        p = next((x for x in self.dados.dia(self.dia, self.hoje) if x["id"] == pid), None)
        if not p:
            v.addWidget(rotulo("Este perfil não tem tarefas neste dia.", "fraco"))
        else:
            f = cartao()
            fv = QVBoxLayout(f)
            fv.setContentsMargins(18, 14, 18, 16)
            falta = p["total"] - p["feitos"]
            fv.addWidget(rotulo(f"{p['feitos']} de {p['total']} posts" if falta
                                else "Tudo postado ✓", "numero"))
            fv.addWidget(barra(p["feitos"], p["total"]))
            if falta:
                fv.addWidget(rotulo("Falta: " + pendencias(p["posts"]), "fraco", quebra=True))
            v.addWidget(f)
            g = QGridLayout()
            g.setSpacing(14)
            i = 0
            horas = self.dados.horarios(pid)
            for tipo, (titulo, _) in TIPOS.items():
                posts = p["posts"][tipo]
                if not posts:
                    continue
                c = cartao()
                cv = QVBoxLayout(c)
                cv.setContentsMargins(18, 14, 18, 16)
                cv.setSpacing(10)
                topo = QHBoxLayout()
                topo.addWidget(rotulo(titulo, cor=CORES[tipo]))
                topo.addStretch()
                feitos = sum(bool(x["feito_em"]) for x in posts)
                topo.addWidget(rotulo(f"{feitos} de {len(posts)}"))
                cv.addLayout(topo)
                cv.addWidget(self._caixas(posts, 52, horas[tipo]), 0, Qt.AlignLeft)
                cv.addWidget(rotulo(f"Tecla {TECLAS[tipo]} marca o próximo", "fraco"))
                cv.addStretch()
                g.addWidget(c, i // 2, i % 2)
                i += 1
            g.setColumnStretch(0, 1)
            g.setColumnStretch(1, 1)
            v.addLayout(g)

        v.addWidget(rotulo("Últimos 7 dias", "subtitulo"))
        semana = QHBoxLayout()
        semana.setSpacing(8)
        for atraso in range(6, -1, -1):
            d = self.hoje - timedelta(days=atraso)
            x = next((x for x in self.dados.dia(d, self.hoje) if x["id"] == pid), None)
            total = f"{x['feitos']}/{x['total']}" if x else "–"
            if x and x["feitos"] == x["total"]:
                total += " ✓"
            b = botao(f"{SEMANA[d.weekday()][:3]} {d:%d/%m}\n{total}",
                      lambda d=d: self.abrir("perfil", d, pid), data_curta(d))
            b.setEnabled(x is not None)
            if d == self.dia:
                b.setStyleSheet("border-color: #8EA2FF; background: #353A47;")
            semana.addWidget(b, 1)
        v.addLayout(semana)

    def _tela_historico(self, v):
        v.addWidget(rotulo("Histórico", "titulo"))
        dias = self.dados.dias(self.hoje)
        if not dias:
            v.addWidget(rotulo("O dia de hoje será salvo aqui automaticamente à meia-noite.",
                               "fraco"))
            return
        v.addWidget(rotulo("Últimos 90 dias salvos. Abra um dia para ver ou corrigir.", "fraco"))
        f = cartao()
        g = QGridLayout(f)
        g.setContentsMargins(18, 14, 18, 14)
        g.setHorizontalSpacing(20)
        g.setVerticalSpacing(8)
        g.addWidget(rotulo("Dia", "fraco"), 0, 0)
        for c, (tipo, (nome, _)) in enumerate(TIPOS.items(), 1):
            g.addWidget(rotulo(nome, cor=CORES[tipo]), 0, c)
        g.addWidget(rotulo("Total", "fraco"), 0, 5)
        for r, d in enumerate(dias, 1):
            g.addWidget(rotulo(f"{data_curta(d['dia'])}/{d['dia']:%y}"), r, 0)
            for c, tipo in enumerate(TIPOS, 1):
                feitos, total = d["tipos"].get(tipo, (0, 0))
                g.addWidget(rotulo(f"{feitos} de {total}" if total else "–"), r, c)
            completo = d["feitos"] == d["total"]
            g.addWidget(rotulo(f"{d['feitos']} de {d['total']}" + (" ✓" if completo else ""),
                               cor=OK if completo else None), r, 5)
            g.addWidget(barra(d["feitos"], d["total"]), r, 6, Qt.AlignVCenter)
            g.addWidget(botao("Abrir", lambda x=d["dia"]: self.abrir("geral", x)), r, 7)
        g.setColumnStretch(6, 1)
        v.addWidget(f)


class Aplicativo(QApplication):
    """Trata o que o Mac faz fora da janela: ⌘Q e clique no ícone do Dock."""
    janela = None

    def usar(self, janela):
        self.janela = janela
        self.commitDataRequest.connect(lambda _: setattr(janela, "saindo", True))
        if MAC:
            self.applicationStateChanged.connect(self.ativado)

    def ativado(self, estado):
        if estado == Qt.ApplicationActive and not self.janela.isVisible() \
                and not self.janela.saindo:
            self.janela.trazer()

    def event(self, e):
        # sem isto, o ⌘Q só esconderia a janela, como o botão de fechar
        if e.type() == QEvent.Quit and self.janela:
            self.janela.saindo = True
        return super().event(e)


def main():
    # ORGANIZADOR_PASTA permite testar sem tocar nos dados reais
    pasta = os.environ.get("ORGANIZADOR_PASTA") or Path.home() / NOME_APP
    app = Aplicativo(sys.argv)
    app.setApplicationName(NOME_APP)
    app.setApplicationVersion(VERSAO)
    aplicar_tema(app)
    app.setWindowIcon(icone_app())
    app.setQuitOnLastWindowClosed(False)  # fica perto do relógio até escolher Sair

    # Só uma janela por vez: abrir de novo traz a que já existe para a frente
    canal = f"organizador-posts-{zlib.crc32(str(pasta).lower().encode())}"
    outro = QLocalSocket()
    outro.connectToServer(canal)
    if outro.waitForConnected(300):
        return 0
    servidor = QLocalServer()
    QLocalServer.removeServer(canal)
    servidor.listen(canal)

    dados = Dados(pasta)
    janela = Janela(dados)

    def trazer():
        servidor.nextPendingConnection().close()
        janela.trazer()

    servidor.newConnection.connect(trazer)
    app.usar(janela)
    janela.show()
    codigo = app.exec()
    dados.fechar()
    return codigo


if __name__ == "__main__":
    sys.exit(main())
