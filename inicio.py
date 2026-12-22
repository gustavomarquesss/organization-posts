"""Abrir o app junto com o sistema.

Windows: lista de inicialização do usuário (registro).
Mac: arquivo em ~/Library/LaunchAgents.
"""
import os
import plistlib
import sys
from pathlib import Path

MAC = sys.platform == "darwin"
NOME = "Organizador de Posts"
CHAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
IDENTIFICADOR = "com.gustavomarquesss.organizador-posts"


def disponivel():
    """Só no app gerado e com os dados reais, para testes não mexerem na inicialização."""
    if not getattr(sys, "frozen", False) or os.environ.get("ORGANIZADOR_PASTA"):
        return False
    # O Mac abre de uma pasta temporária enquanto o app não sai de Downloads
    return sys.platform == "win32" or (MAC and "/AppTranslocation/" not in sys.executable)


def configurar(ligado):
    """Liga ou desliga. Ao ligar, grava o caminho atual do app."""
    if MAC:
        # .../Organizador de Posts.app/Contents/MacOS/Organizador de Posts
        configurar_mac(ligado, Path(sys.executable).parents[2],
                       Path.home() / "Library/LaunchAgents" / f"{IDENTIFICADOR}.plist")
    else:
        configurar_windows(ligado, sys.executable, CHAVE)


def configurar_mac(ligado, app, arquivo):
    if ligado:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_bytes(plistlib.dumps({
            "Label": IDENTIFICADOR,
            "ProgramArguments": ["/usr/bin/open", str(app)],
            "RunAtLoad": True}))
    else:
        arquivo.unlink(missing_ok=True)


def configurar_windows(ligado, programa, chave):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, chave) as k:
        if ligado:
            winreg.SetValueEx(k, NOME, 0, winreg.REG_SZ, f'"{programa}"')
        else:
            try:
                winreg.DeleteValue(k, NOME)
            except FileNotFoundError:
                pass
