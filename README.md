# Organizador de Posts

App de desktop para Windows que controla os posts diários de vários perfis do Instagram.

## O que faz

- **Visão geral:** todos os perfis em uma tabela, com um quadrado por post. Um clique marca, outro desmarca.
- **Uma aba por perfil:** progresso do dia e os últimos 7 dias.
- **Resumo:** o que falta postar hoje e o que ficou faltando ontem.
- **Virada automática:** à meia-noite o dia é salvo e as tarefas são criadas de novo. Se o app ficou fechado, ele registra os dias que passaram (até 31) quando for aberto.
- **Histórico:** últimos 90 dias, que podem ser abertos e corrigidos.
- **Metas por perfil:** o padrão é 1 Storie, 1 CTA, 5 Reels e 5 Reels teste por dia.
- **Horários sugeridos:** cada quadrado mostra a hora do post e fica destacado quando ela passa. Mude os horários em *Editar*, na aba do perfil.
- **CTA sempre entre 11h e 12h:** regra fixa para todos os perfis (`JANELAS`, em `dados.py`). O lembrete chega às 11h e o post só conta como atrasado depois das 12h.
- **Lembretes do Windows:** avisam quando chega a hora de um post que falta. Ao fechar a janela, o app continua perto do relógio; para encerrar, clique no ícone com o botão direito e escolha *Sair*.
- **Abre com o Windows:** ligado por padrão no `.exe`. Desmarque *Abrir com o Windows* na lateral para desligar. Se mudar o `.exe` de pasta, abra-o uma vez para atualizar o caminho.

O app não se conecta ao Instagram: você marca o que postou.

## Atalhos

| Tecla | Ação |
| --- | --- |
| `Ctrl+0` | Visão geral |
| `Ctrl+1` a `Ctrl+9` | Abrir o perfil 1 a 9 |
| `S` `C` `R` `T` | Na aba do perfil, marcar o próximo Storie, CTA, Reels ou Reels teste |
| `Alt+←` `Alt+→` | Dia anterior ou próximo |
| `Ctrl+H` | Histórico |
| `Ctrl+N` | Adicionar perfis |

Clique com o botão direito em um perfil na lateral para editar, mudar a ordem ou remover.

## Onde ficam os dados

Em `C:\Users\<você>\Organizador de Posts\dados.db`, fora do repositório. A cada novo dia o app guarda uma cópia em `backups` e mantém as 14 mais recentes. Para restaurar, feche o app e troque `dados.db` por uma dessas cópias.

## Desenvolvimento

Requer Python 3.12 ou mais novo.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python app.py
.venv\Scripts\python -m unittest
```

Para usar dados de teste, defina a variável de ambiente `ORGANIZADOR_PASTA` com outra pasta.

Para gerar o `.exe`:

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

| Arquivo | Conteúdo |
| --- | --- |
| `dados.py` | Banco de dados, virada do dia, metas e histórico |
| `app.py` | Interface |
| `inicio.py` | Abertura junto com o Windows |
| `test_dados.py`, `test_app.py`, `test_inicio.py` | Testes |

## Commits e versões

- Commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/): `feat:`, `fix:`, `docs:`, `test:`, `build:`.
- Versões no padrão [SemVer](https://semver.org/lang/pt-BR/): correção `1.0.1`, novidade `1.1.0`, mudança incompatível `2.0.0`.
- Para lançar uma versão: atualize `VERSAO` em `app.py` e o `CHANGELOG.md`, faça o commit e crie a tag (`git tag -a v1.1.0 -m "v1.1.0"`).
- O `.exe` não entra no git. Anexe-o a uma Release no GitHub.
