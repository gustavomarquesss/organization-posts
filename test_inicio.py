"""Rodar com: python -m unittest"""
import unittest
import winreg

import inicio

CHAVE = r"Software\OrganizadorDePostsTeste"  # nunca a lista de inicialização real


class TesteInicio(unittest.TestCase):
    def setUp(self):
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE).Close()

    def tearDown(self):
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CHAVE)

    def valor(self):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE) as k:
            try:
                return winreg.QueryValueEx(k, inicio.NOME)[0]
            except FileNotFoundError:
                return None

    def test_liga_atualiza_e_desliga(self):
        inicio.configurar(True, r"C:\Área de Trabalho\a.exe", CHAVE)
        inicio.configurar(True, r"C:\Nova pasta\a.exe", CHAVE)
        self.assertEqual(self.valor(), r'"C:\Nova pasta\a.exe"')
        inicio.configurar(False, chave=CHAVE)
        inicio.configurar(False, chave=CHAVE)  # desligar de novo não dá erro
        self.assertIsNone(self.valor())

    def test_fora_do_exe_nao_mexe_no_windows(self):
        self.assertFalse(inicio.disponivel())


if __name__ == "__main__":
    unittest.main()
