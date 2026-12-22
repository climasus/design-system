"""sync_authors.py — Sincroniza autores do design-system para DESCRIPTION e pyproject.toml.

Lê design-system/data/team/members.json e atualiza a seção de autores em:
  - climasus4r/DESCRIPTION              (campo Authors@R:)
  - climasus-data/r-pkg/DESCRIPTION     (campo Authors@R:)
  - climasus4py/pyproject.toml          (campo [project.authors] e maintainers)
  - climasus-data/pyproject.toml        (campo [project.authors] e maintainers)
  - climasus_readdbc_py/pyproject.toml  (campo [project.authors] e maintainers)

Uso:
    python design-system/sync_authors.py
    python design-system/sync_authors.py --teams core           # apenas core
    python design-system/sync_authors.py --teams core,advisory  # core + advisory (padrão)
    python design-system/sync_authors.py --dry-run              # mostra diff sem gravar

Convenção de papéis CRAN:
    team=core  + role contém "Coordinator"  → aut, cre, cph
    team=core  (demais)                     → aut
    team=advisory                           → ctb
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Resolução de caminhos
# ---------------------------------------------------------------------------

def _repo_root() -> Path:
    """Resolve a raiz do workspace (.CLIMA_SUS): pai de design-system/."""
    return Path(__file__).resolve().parent.parent


def _members_path(root: Path) -> Path:
    return root / "design-system" / "data" / "team" / "members.json"


def _description_path(root: Path) -> Path:
    return root / "climasus4r" / "DESCRIPTION"


def _pyproject_path(root: Path) -> Path:
    return root / "climasus4py" / "pyproject.toml"


def _description_data_path(root: Path) -> Path:
    return root / "bibliotecas" / "climasus-data" / "r-pkg" / "DESCRIPTION"


def _pyproject_data_path(root: Path) -> Path:
    return root / "bibliotecas" / "climasus-data" / "pyproject.toml"


def _pyproject_readdbc_path(root: Path) -> Path:
    return root / "bibliotecas" / "climasus_readdbc_py" / "pyproject.toml"


# ---------------------------------------------------------------------------
# Carregamento e filtragem
# ---------------------------------------------------------------------------

def load_members(members_path: Path, teams: list[str]) -> list[dict]:
    """Carrega membros ativos dos times especificados, ordenados por `order`."""
    data = json.loads(members_path.read_text(encoding="utf-8"))
    filtered = [
        m for m in data
        if m.get("active") and m.get("team") in teams
    ]
    return sorted(filtered, key=lambda m: m.get("order", 999))


# ---------------------------------------------------------------------------
# Inferência de papel CRAN
# ---------------------------------------------------------------------------

def _cran_roles(member: dict) -> list[str]:
    """Retorna lista de papéis CRAN para um membro."""
    team = member.get("team", "")
    role_text = member.get("role", "").lower()
    if team == "core" and ("coordinator" in role_text or "maintainer" in role_text):
        return ["aut", "cre", "cph"]
    if team == "core":
        return ["aut"]
    return ["ctb"]


def _split_name(full_name: str) -> tuple[str, str]:
    """Divide nome completo em (given, family).

    Trata prefixos honoríficos ('Dr.', 'Dra.') como parte do given.
    """
    # Remove títulos honoríficos do início para fins de separação
    clean = re.sub(r"^(Dr\.|Dra\.)\s*", "", full_name).strip()
    parts = clean.rsplit(" ", 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


# ---------------------------------------------------------------------------
# Geração do bloco Authors@R:
# ---------------------------------------------------------------------------

def _person_r(member: dict) -> str:
    """Gera uma entrada person() para o DESCRIPTION."""
    name = member["name"]
    # Remove título para given/family
    clean_name = re.sub(r"^(Dr\.|Dra\.)\s*", "", name).strip()
    parts = clean_name.rsplit(" ", 1)
    given = parts[0] if len(parts) > 1 else clean_name
    family = parts[1] if len(parts) > 1 else ""

    roles = _cran_roles(member)
    role_str = (
        f'c({", ".join(repr(r) for r in roles)})'
        if len(roles) > 1
        else repr(roles[0])
    )

    email = member.get("email") or ""
    orcid = member.get("orcid") or ""

    comment_parts = []
    if orcid:
        comment_parts.append(f'ORCID = "{orcid}"')

    lines = [
        f'      person(given = "{given}",',
        f'             family = "{family}",',
        f"             role = {role_str},",
        f'             email = "{email}"',
    ]
    if comment_parts:
        lines[-1] += ","
        lines.append(f'             comment = c({", ".join(comment_parts)}))')
    else:
        lines[-1] += ")"

    return "\n".join(lines)


def build_authors_r(members: list[dict]) -> str:
    """Gera o bloco completo Authors@R: com todos os membros + ClimaSUS Team."""
    person_blocks = [_person_r(m) for m in members]
    # Adiciona a entrada institucional ao final
    person_blocks.append(
        '      person("ClimaSUS Team",\n'
        '             role = "aut",\n'
        '             comment = c(url = "https://climasus.github.io/"))'
    )
    persons_str = ",\n".join(person_blocks)
    return f"Authors@R:\n    c({persons_str})"


def update_description(description_path: Path, members: list[dict], dry_run: bool) -> bool:
    """Atualiza o campo Authors@R: no DESCRIPTION. Retorna True se houve mudança."""
    content = description_path.read_text(encoding="utf-8")

    new_block = build_authors_r(members)

    # Regex que captura Authors@R: até o próximo campo de nível superior.
    # Suporta tanto «Authors@R:\n    c(» quanto «Authors@R: c(\n» (inline).
    pattern = re.compile(
        r"^Authors@R:[^\n]*\n(?:[ \t]+.*\n)*",
        re.MULTILINE,
    )
    if not pattern.search(content):
        print(f"[AVISO] Padrão Authors@R: não encontrado em {description_path}", file=sys.stderr)
        return False

    new_content = pattern.sub(new_block + "\n", content)

    if new_content == content:
        print(f"[OK] {description_path.name} — sem alterações.")
        return False

    if dry_run:
        print(f"[DRY-RUN] {description_path.name} seria atualizado:")
        print(new_block)
    else:
        description_path.write_text(new_content, encoding="utf-8")
        print(f"[OK] {description_path.name} atualizado.")
    return True


# ---------------------------------------------------------------------------
# Geração do bloco authors/maintainers para pyproject.toml
# ---------------------------------------------------------------------------

def _author_toml_entry(member: dict) -> str:
    name = member.get("name", "")
    email = member.get("email", "")
    return f'    {{ name = "{name}", email = "{email}" }}'


def build_authors_toml(members: list[dict]) -> str:
    """Gera o bloco authors = [...] para pyproject.toml."""
    entries = [_author_toml_entry(m) for m in members]
    return "authors = [\n" + ",\n".join(entries) + ",\n]"


def build_maintainers_toml(members: list[dict]) -> str:
    """Gera o bloco maintainers = [...] — apenas membros core com Coordinator/Maintainer."""
    maintainers = [
        m for m in members
        if m.get("team") == "core"
        and ("coordinator" in m.get("role", "").lower() or "maintainer" in m.get("role", "").lower())
    ]
    if not maintainers:
        # Fallback: primeiro membro core
        maintainers = [m for m in members if m.get("team") == "core"][:1]
    entries = [_author_toml_entry(m) for m in maintainers]
    return "maintainers = [\n" + ",\n".join(entries) + ",\n]"


def update_pyproject(pyproject_path: Path, members: list[dict], dry_run: bool) -> bool:
    """Atualiza authors e maintainers no pyproject.toml. Retorna True se houve mudança."""
    content = pyproject_path.read_text(encoding="utf-8")

    new_authors = build_authors_toml(members)
    new_maintainers = build_maintainers_toml(members)

    # Substituir bloco authors = [...]
    authors_pattern = re.compile(
        r"^authors\s*=\s*\[.*?\]",
        re.MULTILINE | re.DOTALL,
    )
    # Substituir bloco maintainers = [...]
    maintainers_pattern = re.compile(
        r"^maintainers\s*=\s*\[.*?\]",
        re.MULTILINE | re.DOTALL,
    )

    new_content = content
    if authors_pattern.search(new_content):
        new_content = authors_pattern.sub(new_authors, new_content)
    else:
        print(f"[AVISO] Campo authors não encontrado em {pyproject_path}", file=sys.stderr)

    if maintainers_pattern.search(new_content):
        new_content = maintainers_pattern.sub(new_maintainers, new_content)
    else:
        print(f"[AVISO] Campo maintainers não encontrado em {pyproject_path}", file=sys.stderr)

    if new_content == content:
        print(f"[OK] {pyproject_path.name} — sem alterações.")
        return False

    if dry_run:
        print(f"[DRY-RUN] {pyproject_path.name} seria atualizado:")
        print(new_authors)
        print(new_maintainers)
    else:
        pyproject_path.write_text(new_content, encoding="utf-8")
        print(f"[OK] {pyproject_path.name} atualizado.")
    return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sincroniza autores do design-system para DESCRIPTION e pyproject.toml."
    )
    parser.add_argument(
        "--teams",
        default="core",
        help="Times a incluir, separados por vírgula. Padrão: core",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra o que seria alterado sem gravar.",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="Raiz do workspace. Padrão: a pasta acima de design-system/.",
    )
    args = parser.parse_args()

    root = Path(args.root) if args.root else _repo_root()
    teams = [t.strip() for t in args.teams.split(",") if t.strip()]

    members_path = _members_path(root)
    if not members_path.exists():
        print(f"[ERRO] {members_path} não encontrado.", file=sys.stderr)
        sys.exit(1)

    members = load_members(members_path, teams)
    print(f"Membros carregados ({', '.join(teams)}): {len(members)}")
    for m in members:
        print(f"  [{m['team']}] {m['name']} <{m.get('email', '')}> — roles CRAN: {_cran_roles(m)}")

    # Mapa: descrição → (caminho, função de update)
    targets: list[tuple[str, Path, object]] = [
        ("climasus4r/DESCRIPTION",             _description_path(root),      update_description),
        ("climasus-data/r-pkg/DESCRIPTION",    _description_data_path(root), update_description),
        ("climasus4py/pyproject.toml",          _pyproject_path(root),        update_pyproject),
        ("climasus-data/pyproject.toml",        _pyproject_data_path(root),   update_pyproject),
        ("climasus_readdbc_py/pyproject.toml",  _pyproject_readdbc_path(root), update_pyproject),
    ]

    changed = False
    for label, path, updater in targets:
        if path.exists():
            changed |= updater(path, members, args.dry_run)
        else:
            print(f"[AVISO] {label} não encontrado em {path} — pulando.", file=sys.stderr)

    if not changed:
        print("Nenhuma alteração necessária.")


if __name__ == "__main__":
    main()
