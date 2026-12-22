"""Abrir junto com o Windows, pela lista de inicialização do usuário (registro)."""
import os
import sys
import winreg

CHAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME = "Organizador de Posts"


def disponivel():
    """Só no .exe e com os dados reais, para testes não mexerem na inicialização."""
    return getattr(sys, "frozen", False) and not os.environ.get("ORGANIZADOR_PASTA")


def configurar(ligado, programa=None, chave=CHAVE):
    """Liga ou desliga. Ao ligar, grava o caminho atual do programa."""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, chave) as k:
        if ligado:
            winreg.SetValueEx(k, NOME, 0, winreg.REG_SZ, f'"{programa or sys.executable}"')
        else:
            try:
                winreg.DeleteValue(k, NOME)
            except FileNotFoundError:
                pass
