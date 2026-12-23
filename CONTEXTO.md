# Contexto do projeto

> **Atualizado em:** 2026-12-23
> **Base adotada:** base-projetos 0.2.0

Este documento descreve a pilha, a estrutura real, os comandos e as armadilhas do repositório de identidade visual e dados institucionais. A finalidade e o público estão no [README](README.md).

## Stack e ambiente

| Componente | Escolha e versão | Fonte ou motivo |
|---|---|---|
| Estilos | CSS puro: `variables.css` (tokens), `style.css` (componentes), `theme.css` (ajustes para MkDocs Material e pkgdown) | README.md, listagem de `assets/css/` |
| Dados | JSON: equipe, projetos, documentação, i18n em pt, en e es | README.md, listagem de `data/` |
| Script | Python 3 com biblioteca padrão (`argparse`, `json`, `re`, `pathlib`) | sync_authors.py (imports no início do arquivo) |
| Publicação | GitHub Actions com `peaceiris/actions-gh-pages@v4`, branch `gh-pages`, `force_orphan: true` | .github/workflows/publish-assets.yml |
| Gatilho de publicação | Push em `main` ou `master`, ou execução manual | .github/workflows/publish-assets.yml |
| Documentação publicada | https://climasus.github.io/design-system/ | README.md |

## Estrutura real

- `assets/css/`: `variables.css`, `style.css`, `theme.css`.
- `assets/logos/`: logotipos em PNG e JPG (`climasuslogo.png`, `logo-symbol.png`, `logo-symbol.jpg`).
- `assets/icons/`: `favicon-16x16.png`.
- `assets/images/`: pasta existente, conteúdo não listado.
- `data/team/`: `members.json`, `teams.json`.
- `data/project/`: `organization.json`, `repositories.json`, `roadmap.json`, `architecture.json`.
- `data/i18n/`: `pt.json`, `en.json`, `es.json`.
- `data/docs/`: `navigation.json`, `footer.json`.
- `docs/mkdocs-integration.md`: guia para aplicar o design-system em MkDocs.
- `sync_authors.py`: atualiza autores em `DESCRIPTION` e `pyproject.toml` de outros repositórios (ver armadilhas).
- `.github/workflows/publish-assets.yml`: publica `assets/` e `data/` no GitHub Pages.
- `.git/`: não descrito aqui.

## Execução e verificações

| Finalidade | Comando e diretório | Pré-requisitos | Estado, data e resultado |
|---|---|---|---|
| Ver a mudança de autores sem gravar | `python sync_authors.py --dry-run` (a partir da raiz deste repositório, ou com `--root` apontando para a pasta pai) | Repositórios irmãos com os `DESCRIPTION` e `pyproject.toml` alvo | não executado |
| Atualizar autores (só núcleo) | `python sync_authors.py --teams core` | Idem | não executado |
| Atualizar autores (núcleo e consultivo) | `python sync_authors.py --teams core,advisory` (padrão) | Idem | não executado |
| Publicar assets | Automático no push para `main` ou `master` (workflow) | Permissão `contents: write` no GitHub | não executado |
| Validar JSON e CSS | Não há comando definido | — | não definido |

## Contratos e restrições

- Consumo por outros repositórios: os assets são baixados por `curl` do site publicado, nunca copiados (README, "Regra de ouro").
- Caminhos publicados: `assets/css/style.css`, `assets/logos/logo-symbol.png`, `data/i18n/{pt,en,es}.json` (README e workflow).
- Convenção de papéis CRAN no `sync_authors.py`: `core` com "Coordinator" vira `aut, cre, cph`; demais `core` viram `aut`; `advisory` vira `ctb`.
- Os dados de equipe em `data/team/members.json` são a fonte única de autores para os pacotes.

## Armadilhas verificadas

| Armadilha | Efeito observado | Como evitar | Evidência e data |
|---|---|---|---|
| `sync_authors.py` espera os repositórios irmãos (`climasus4r`, `climasus4py`, `climasus-data`, `climasus_readdbc_py`) na pasta pai | Nesta pasta `climasus/` esses repositórios não existem; o script não tem alvo para atualizar | Rodar o script só onde os repositórios irmãos estiverem presentes; começar sempre com `--dry-run` | sync_authors.py, docstring; listagem de `climasus/` em 2026-12-23 |

## Exceções às diretrizes

| Regra padrão | Exceção e motivo | Origem da decisão |
|---|---|---|
| Nenhuma registrada | — | — |

## Destinos dos registros

Não há pasta de handoff, decisões ou planos neste repositório. Serão criados sob demanda.
