"""Rodar com: python -m unittest"""
import tempfile
import unittest
from datetime import date, timedelta

from dados import (HORARIOS, Dados, atrasado, hora_curta, ler_horarios, limpar_nome,
                   pendencias)

D1 = date(2026, 12, 30)
UM = timedelta(days=1)


class TesteDados(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Dados(self.tmp.name)
        self.d.virar_dia(D1)
        self.d.adicionar_perfil("@loja", D1)
        self.pid = self.d.perfis()[0]["id"]

    def tearDown(self):
        self.d.fechar()
        self.tmp.cleanup()

    def fazer(self, dia, tipo, quantos, hoje=D1):
        for p in self.d.dia(dia, hoje)[0]["posts"][tipo][:quantos]:
            self.d.alternar(p["id"])

    def test_perfil_novo_recebe_metas_padrao(self):
        p = self.d.dia(D1, D1)[0]
        self.assertEqual({t: len(v) for t, v in p["posts"].items()},
                         {"storie": 1, "cta": 1, "reels": 5, "teste": 5})
        self.assertEqual(pendencias(p["posts"]), "1 Storie, 1 CTA, 5 Reels, 5 Reels teste")

    def test_virada_salva_ontem_e_recria_hoje(self):
        self.fazer(D1, "reels", 3)
        hoje = D1 + UM
        self.d.virar_dia(hoje)
        self.d.virar_dia(hoje)  # repetir não duplica
        self.assertEqual(self.d.dia(D1, hoje)[0]["feitos"], 3)
        p = self.d.dia(hoje, hoje)[0]
        self.assertEqual((p["feitos"], p["total"]), (0, 12))
        self.assertEqual(self.d.dias(hoje)[0]["tipos"]["reels"], (3, 5))
        self.assertTrue((self.d.pasta / "backups" / f"dados-{D1}.db").exists())

    def test_app_fechado_varios_dias(self):
        hoje = D1 + 4 * UM  # atravessa o ano
        self.d.virar_dia(hoje)
        self.assertEqual([x["feitos"] for x in self.d.dias(hoje)], [0, 0, 0, 0])
        self.assertEqual(self.d.dia(hoje, hoje)[0]["total"], 12)

    def test_desmarcar(self):
        self.fazer(D1, "cta", 1)
        self.fazer(D1, "cta", 1)
        self.assertEqual(self.d.dia(D1, D1)[0]["feitos"], 0)

    def test_metas_mudam_hoje_mas_nao_ontem(self):
        hoje = D1 + UM
        self.d.virar_dia(hoje)
        self.fazer(hoje, "reels", 3, hoje)
        self.d.definir_metas([self.pid], {"storie": 2, "cta": 0, "reels": 2, "teste": 5}, hoje)
        p = self.d.dia(hoje, hoje)[0]["posts"]
        # reels já feitos nunca são apagados
        self.assertEqual([len(p[t]) for t in p], [2, 0, 3, 5])
        self.assertEqual(self.d.dia(D1, hoje)[0]["total"], 12)

    def test_remover_preserva_historico_e_reativar(self):
        hoje = D1 + UM
        self.d.virar_dia(hoje)
        self.fazer(hoje, "reels", 1, hoje)
        self.d.remover_perfil(self.pid, hoje)
        self.assertEqual(self.d.dia(hoje, hoje), [])
        self.assertEqual(len(self.d.dia(D1, hoje)), 1)
        self.assertTrue(self.d.adicionar_perfil("LOJA", hoje))
        p = self.d.dia(hoje, hoje)[0]
        self.assertEqual((p["feitos"], p["total"]), (1, 12))

    def test_nomes(self):
        self.assertEqual(limpar_nome(" https://www.instagram.com/minha.loja/?hl=pt "), "minha.loja")
        self.assertFalse(self.d.adicionar_perfil("Loja", D1))
        self.assertFalse(self.d.adicionar_perfil("  ", D1))
        self.d.adicionar_perfil("outra", D1)
        self.assertFalse(self.d.renomear(self.pid, "outra"))

    def test_mover(self):
        self.d.adicionar_perfil("b", D1)
        self.d.mover(self.pid, 1)
        self.d.mover(self.pid, 1)  # já é o último
        self.assertEqual([p["nome"] for p in self.d.perfis()], ["b", "loja"])

    def test_ler_horarios(self):
        self.assertEqual(ler_horarios("21:00, 7h  15h30;9"), ["07:00", "09:00", "15:30", "21:00"])
        self.assertEqual(ler_horarios(""), [])
        for ruim in ("25h", "7h75", "abc", "12:5"):
            with self.assertRaises(ValueError):
                ler_horarios(ruim)
        self.assertEqual([hora_curta(h) for h in ("07:00", "15:30")], ["7h", "15h30"])

    def test_horarios_por_perfil(self):
        self.assertEqual(len(self.d.pendentes_com_hora(D1)), 12)
        self.d.definir_horarios([self.pid], {**HORARIOS, "reels": ["10:00"], "cta": ["19:00"]})
        # posts sem horário não geram lembrete
        self.assertEqual(len(self.d.pendentes_com_hora(D1)), 8)
        # o CTA é sempre entre 11h e 12h, mesmo se houver outro horário salvo
        self.assertEqual(self.d.horarios(self.pid)["cta"][0], "11:00")

    def test_cta_so_atrasa_depois_das_12h(self):
        self.assertEqual([atrasado("cta", "11:00", h) for h in ("11:00", "12:00", "12:01")],
                         [False, False, True])
        self.assertTrue(atrasado("reels", "07:00", "07:00"))


if __name__ == "__main__":
    unittest.main()
