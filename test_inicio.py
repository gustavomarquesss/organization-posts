"""Rodar com: python -m unittest"""
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path

import inicio

CHAVE = r"Software\OrganizadorDePostsTeste"  # nunca a lista de inicialização real


class TesteInicio(unittest.TestCase):
    def test_fora_do_app_gerado_nao_mexe_no_sistema(self):
        self.assertFalse(inicio.disponivel())

    def test_mac(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "LaunchAgents" / "teste.plist"
            app = Path("/Applications/Organizador de Posts.app")
            inicio.configurar_mac(True, app, arquivo)
            dados = plistlib.loads(arquivo.read_bytes())
            self.assertEqual(dados["ProgramArguments"], ["/usr/bin/open", str(app)])
            self.assertTrue(dados["RunAtLoad"])
            inicio.configurar_mac(False, app, arquivo)
            inicio.configurar_mac(False, app, arquivo)  # desligar de novo não dá erro
            self.assertFalse(arquivo.exists())

    @unittest.skipUnless(sys.platform == "win32", "só no Windows")
    def test_windows(self):
        import winreg
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, CHAVE)
        inicio.configurar_windows(True, r"C:\Área de Trabalho\a.exe", CHAVE)
        inicio.configurar_windows(True, r"C:\Nova pasta\a.exe", CHAVE)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE) as k:
            self.assertEqual(winreg.QueryValueEx(k, inicio.NOME)[0], r'"C:\Nova pasta\a.exe"')
            inicio.configurar_windows(False, "", CHAVE)
            inicio.configurar_windows(False, "", CHAVE)
            with self.assertRaises(FileNotFoundError):
                winreg.QueryValueEx(k, inicio.NOME)


if __name__ == "__main__":
    unittest.main()
