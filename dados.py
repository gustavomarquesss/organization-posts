"""Dados do Organizador de Posts (SQLite).

Cada post esperado é uma linha em `posts` (dia + perfil + tipo + número).
`feito_em` vazio = falta postar. Cada dia guarda as próprias linhas, então o
histórico não muda quando as metas mudam.
"""
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

TIPOS = {  # chave: (nome, meta padrão por dia)
    "storie": ("Storie", 1),
    "cta": ("CTA", 1),
    "reels": ("Reels", 5),
    "teste": ("Reels teste", 5),
}
HORARIOS = {  # sugestão inicial, na ordem dos posts; cada perfil pode ter os seus
    "storie": ["08:00"],
    "reels": ["07:00", "12:00", "15:30", "18:30", "21:00"],
    "teste": ["09:00", "11:00", "14:00", "17:00", "20:00"],
}
JANELAS = {"cta": ("11:00", "12:00")}  # regra fixa: sempre postar entre início e fim
MAX_DIAS_ATRASADOS = 31
MAX_BACKUPS = 14


def limpar_nome(texto):
    """Aceita 'perfil', '@perfil' ou o link do Instagram."""
    texto = texto.strip()
    link = re.search(r"instagram\.com/([A-Za-z0-9._]+)", texto)
    return link.group(1) if link else texto.lstrip("@").strip()


def usuario_valido(nome):
    return re.fullmatch(r"[A-Za-z0-9._]{1,30}", nome) is not None


def ler_horarios(texto):
    """'7h, 15h30, 21:00' -> ['07:00', '15:30', '21:00']. ValueError se algo for inválido."""
    horas = []
    for parte in re.split(r"[,;\s]+", texto.strip().lower()):
        if not parte:
            continue
        m = re.fullmatch(r"(\d{1,2})(?:[h:](\d{2})?)?", parte)
        if not m or int(m[1]) > 23 or int(m[2] or 0) > 59:
            raise ValueError(parte)
        horas.append(f"{int(m[1]):02}:{int(m[2] or 0):02}")
    return sorted(horas)


def hora_curta(hora):
    """'07:00' -> '7h', '15:30' -> '15h30'."""
    h, m = hora.split(":")
    return f"{int(h)}h" + (m if m != "00" else "")


def atrasado(tipo, hora, agora):
    """Post comum atrasa ao chegar a hora; com janela, só depois que ela termina."""
    return agora > JANELAS[tipo][1] if tipo in JANELAS else agora >= hora


class Dados:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.pasta / "dados.db")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS perfis (
                id INTEGER PRIMARY KEY,
                nome TEXT NOT NULL UNIQUE COLLATE NOCASE,
                ordem INTEGER NOT NULL,
                ativo INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE IF NOT EXISTS metas (
                perfil_id INTEGER NOT NULL REFERENCES perfis(id),
                tipo TEXT NOT NULL,
                quantidade INTEGER NOT NULL,
                PRIMARY KEY (perfil_id, tipo));
            CREATE TABLE IF NOT EXISTS horarios (
                perfil_id INTEGER NOT NULL REFERENCES perfis(id),
                tipo TEXT NOT NULL,
                horas TEXT NOT NULL,
                PRIMARY KEY (perfil_id, tipo));
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY,
                dia TEXT NOT NULL,
                perfil_id INTEGER NOT NULL REFERENCES perfis(id),
                tipo TEXT NOT NULL,
                numero INTEGER NOT NULL,
                feito_em TEXT,
                UNIQUE (dia, perfil_id, tipo, numero));
            CREATE TABLE IF NOT EXISTS config (chave TEXT PRIMARY KEY, valor TEXT);
        """)

    def fechar(self):
        self.db.close()

    # ---------- virada do dia ----------
    def virar_dia(self, hoje):
        """Cria as tarefas de hoje e dos dias em que o app ficou fechado."""
        linha = self.db.execute("SELECT valor FROM config WHERE chave='ultimo_dia'").fetchone()
        ultimo = date.fromisoformat(linha[0]) if linha else hoje
        if ultimo < hoje:
            self._backup(ultimo)
        dia = min(hoje, max(ultimo, hoje - timedelta(days=MAX_DIAS_ATRASADOS)))
        with self.db:
            while dia <= hoje:
                existentes = {r[0] for r in self.db.execute(
                    "SELECT DISTINCT perfil_id FROM posts WHERE dia=?", (dia.isoformat(),))}
                for p in self.perfis():
                    if p["id"] not in existentes:
                        self._ajustar(p["id"], dia)
                dia += timedelta(days=1)
            self.db.execute("INSERT OR REPLACE INTO config VALUES ('ultimo_dia', ?)",
                            (hoje.isoformat(),))

    def _backup(self, dia):
        pasta = self.pasta / "backups"
        pasta.mkdir(exist_ok=True)
        destino = sqlite3.connect(pasta / f"dados-{dia.isoformat()}.db")
        try:
            self.db.backup(destino)
        finally:
            destino.close()
        for antigo in sorted(pasta.glob("dados-*.db"))[:-MAX_BACKUPS]:
            antigo.unlink()

    def _ajustar(self, perfil_id, dia):
        """Deixa a quantidade de posts do dia igual à meta, sem apagar os já feitos."""
        metas = self.metas(perfil_id)
        for tipo in TIPOS:
            posts = self.db.execute(
                "SELECT * FROM posts WHERE dia=? AND perfil_id=? AND tipo=? ORDER BY numero",
                (dia.isoformat(), perfil_id, tipo)).fetchall()
            sobra = len(posts) - metas[tipo]
            if sobra > 0:
                pendentes = [p["id"] for p in reversed(posts) if not p["feito_em"]][:sobra]
                self.db.executemany("DELETE FROM posts WHERE id=?", [(i,) for i in pendentes])
            proximo = posts[-1]["numero"] + 1 if posts else 1
            for n in range(proximo, proximo - sobra):
                self.db.execute(
                    "INSERT INTO posts (dia, perfil_id, tipo, numero) VALUES (?,?,?,?)",
                    (dia.isoformat(), perfil_id, tipo, n))

    # ---------- perfis ----------
    def perfis(self):
        return self.db.execute("SELECT * FROM perfis WHERE ativo=1 ORDER BY ordem, id").fetchall()

    def adicionar_perfil(self, nome, hoje):
        """Adiciona (ou reativa) um perfil. Devolve False se já existe ou está vazio."""
        nome = limpar_nome(nome)
        if not nome:
            return False
        atual = self.db.execute("SELECT * FROM perfis WHERE nome=?", (nome,)).fetchone()
        if atual and atual["ativo"]:
            return False
        with self.db:
            ordem = self.db.execute("SELECT COALESCE(MAX(ordem),0)+1 FROM perfis").fetchone()[0]
            if atual:
                pid = atual["id"]
                self.db.execute("UPDATE perfis SET ativo=1, ordem=? WHERE id=?", (ordem, pid))
            else:
                pid = self.db.execute("INSERT INTO perfis (nome, ordem) VALUES (?,?)",
                                      (nome, ordem)).lastrowid
                self.db.executemany("INSERT INTO metas VALUES (?,?,?)",
                                    [(pid, t, meta) for t, (_, meta) in TIPOS.items()])
            self._ajustar(pid, hoje)
        return True

    def renomear(self, perfil_id, nome):
        nome = limpar_nome(nome)
        if not nome:
            return False
        try:
            with self.db:
                self.db.execute("UPDATE perfis SET nome=? WHERE id=?", (nome, perfil_id))
            return True
        except sqlite3.IntegrityError:
            return False

    def remover_perfil(self, perfil_id, hoje):
        """Tira o perfil das tarefas; os dias anteriores continuam no histórico."""
        with self.db:
            self.db.execute("UPDATE perfis SET ativo=0 WHERE id=?", (perfil_id,))
            self.db.execute("DELETE FROM posts WHERE perfil_id=? AND dia>=? AND feito_em IS NULL",
                            (perfil_id, hoje.isoformat()))

    def mover(self, perfil_id, passo):
        ids = [p["id"] for p in self.perfis()]
        i = ids.index(perfil_id)
        j = i + passo
        if 0 <= j < len(ids):
            ids[i], ids[j] = ids[j], ids[i]
            with self.db:
                self.db.executemany("UPDATE perfis SET ordem=? WHERE id=?",
                                    [(n, pid) for n, pid in enumerate(ids, 1)])

    def metas(self, perfil_id):
        return {r["tipo"]: r["quantidade"] for r in self.db.execute(
            "SELECT * FROM metas WHERE perfil_id=?", (perfil_id,))}

    def definir_metas(self, perfil_ids, metas, hoje):
        """Muda as metas a partir de hoje. Dias anteriores não mudam."""
        with self.db:
            for pid in perfil_ids:
                self.db.executemany("INSERT OR REPLACE INTO metas VALUES (?,?,?)",
                                    [(pid, t, q) for t, q in metas.items()])
                self._ajustar(pid, hoje)

    # ---------- horários e preferências ----------
    def horarios(self, perfil_id):
        """{tipo: ['07:00', ...]}; quem nunca mudou usa a sugestão inicial."""
        salvos = {r["tipo"]: r["horas"].split() for r in self.db.execute(
            "SELECT * FROM horarios WHERE perfil_id=?", (perfil_id,))}
        horas = {t: salvos.get(t, padrao) for t, padrao in HORARIOS.items()}
        # vale para qualquer quantidade de posts por dia (a meta vai até 20)
        return horas | {t: [inicio] * 20 for t, (inicio, _) in JANELAS.items()}

    def definir_horarios(self, perfil_ids, horarios):
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO horarios VALUES (?,?,?)",
                [(pid, t, " ".join(h)) for pid in perfil_ids for t, h in horarios.items()])

    def pendentes_com_hora(self, hoje):
        """[(hora, tipo, nome do perfil)] do que falta postar hoje, em ordem de horário."""
        itens = []
        for p in self.dia(hoje, hoje):
            horas = self.horarios(p["id"])
            for tipo, posts in p["posts"].items():
                itens += [(hora, tipo, p["nome"]) for post, hora in zip(posts, horas[tipo])
                          if not post["feito_em"]]
        return sorted(itens, key=lambda i: i[0])

    def config(self, chave, padrao=None):
        r = self.db.execute("SELECT valor FROM config WHERE chave=?", (chave,)).fetchone()
        return r[0] if r else padrao

    def definir_config(self, chave, valor):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO config VALUES (?,?)", (chave, valor))

    # ---------- posts ----------
    def alternar(self, post_id):
        with self.db:
            self.db.execute(
                "UPDATE posts SET feito_em = CASE WHEN feito_em IS NULL THEN ? END WHERE id=?",
                (datetime.now().isoformat(timespec="seconds"), post_id))

    def dia(self, dia, hoje):
        """[{id, nome, ativo, posts: {tipo: [linhas]}, feitos, total}] na ordem dos perfis."""
        linhas = self.db.execute("""
            SELECT posts.*, perfis.nome, perfis.ativo FROM posts
            JOIN perfis ON perfis.id = posts.perfil_id
            WHERE dia = ? AND (perfis.ativo = 1 OR dia < ?)
            ORDER BY perfis.ativo DESC, perfis.ordem, perfis.id, numero""",
            (dia.isoformat(), hoje.isoformat()))
        perfis = {}
        for r in linhas:
            p = perfis.setdefault(r["perfil_id"], {
                "id": r["perfil_id"], "nome": r["nome"], "ativo": r["ativo"],
                "posts": {t: [] for t in TIPOS}, "feitos": 0, "total": 0})
            p["posts"][r["tipo"]].append(r)
            p["total"] += 1
            p["feitos"] += bool(r["feito_em"])
        return list(perfis.values())

    def dias(self, hoje, limite=90):
        """Resumo dos dias anteriores, do mais novo para o mais antigo."""
        dias = {}
        for r in self.db.execute("""
                SELECT dia, tipo, COUNT(*) total, COUNT(feito_em) feitos FROM posts
                WHERE dia < ? AND dia IN (SELECT DISTINCT dia FROM posts WHERE dia < ?
                                          ORDER BY dia DESC LIMIT ?)
                GROUP BY dia, tipo ORDER BY dia DESC""",
                (hoje.isoformat(), hoje.isoformat(), limite)):
            d = dias.setdefault(r["dia"], {"dia": date.fromisoformat(r["dia"]),
                                           "tipos": {}, "feitos": 0, "total": 0})
            d["tipos"][r["tipo"]] = (r["feitos"], r["total"])
            d["feitos"] += r["feitos"]
            d["total"] += r["total"]
        return list(dias.values())


def pendencias(posts):
    """'1 Storie, 3 Reels' a partir de {tipo: [linhas]}."""
    partes = []
    for tipo, (nome, _) in TIPOS.items():
        n = sum(not p["feito_em"] for p in posts[tipo])
        if n:
            partes.append(f"{n} {nome}")
    return ", ".join(partes)
