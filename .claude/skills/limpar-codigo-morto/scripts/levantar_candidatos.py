"""Levanta candidatos a código morto num projeto Django (e Node, se houver package.json).

Só lê o projeto. Escreve um relatório em Markdown no caminho de --saida (fora do projeto).
Cada candidato é só suspeita: o agent auditor-de-codigo-morto confirma ou descarta com Grep.

Uso:
    python3 -I levantar_candidatos.py <raiz-do-projeto> --saida <arquivo.md> [--ferramentas <pasta>] [--sem-vulture] [--com-knip]
"""
import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

VERSAO_VULTURE = "2.16"
VERSAO_KNIP = "6.49.0"
PASTAS_IGNORADAS = {".venv", "venv", "env", "node_modules", "media", "staticfiles", "__pycache__", ".git", ".claude", "htmlcov", "dist", "build"}
EXTENSOES_DE_TEXTO = {".py", ".html", ".css", ".js", ".ts", ".tsx", ".jsx", ".json", ".txt", ".md", ".toml", ".cfg", ".ini", ".yml", ".yaml"}

# Nomes que o Django (ou o unittest) chama sozinho: o vulture não enxerga essas chamadas.
NOMES_CHAMADOS_PELO_DJANGO = [
    "Meta", "ordering", "verbose_name*", "default_auto_field", "ready", "clean*", "get_*", "form_valid", "form_invalid",
    "dispatch", "get", "post", "put", "patch", "delete", "handle", "add_arguments", "help", "urlpatterns", "app_name",
    "list_*", "search_fields", "readonly_fields", "inlines", "extra", "model", "fields", "exclude", "widgets", "labels",
    "help_texts", "template_name", "context_object_name", "queryset", "pk_url_kwarg", "slug_url_kwarg", "extra_context",
    "success_url", "login_url", "redirect_authenticated_user", "next_page", "paginate_by", "setUp*", "tearDown*",
    "test_*", "setUpTestData", "__str__", "__repr__", "dependencies", "operations", "initial", "atomic", "unique_together",
    "constraints", "indexes", "db_table", "abstract", "managed", "permissions", "save", "has_*_permission",
    "formfield_for_*", "empty_label", "raw_id_fields", "prepopulated_fields", "date_hierarchy", "actions", "fieldsets",
    "autocomplete_fields", "max_num", "min_num", "can_delete", "fk_name", "label", "requires_system_checks",
    "*Config", "Command", "sender", "options", "kwargs", "args",
]
DECORADORES_DO_DJANGO = ["@receiver", "@admin.register", "@admin.display", "@admin.action", "@register.*", "@property",
                         "@classmethod", "@staticmethod", "@cached_property"]
ARQUIVOS_DE_CONFIGURACAO = ["*/settings.py", "*/settings/*", "*/wsgi.py", "*/asgi.py", "*/migrations/*", "manage.py"]

# Templates que o Django procura pelo nome, sem ninguém citar.
TEMPLATES_IMPLICITOS = re.compile(r"^(registration/|admin/|40[034]\.html$|500\.html$|.*_(list|detail|form|confirm_delete)\.html$)")
NOMES_DE_BACKUP = re.compile(r"(\.bak|\.orig|\.old|~|\.swp)$|(_old|_velho|_antigo|_backup|_copia|_copy| \(\d\)|-copy)\.", re.I)
# Classes que o próprio Django escreve no HTML (form.as_p, admin): nenhum template do projeto as cita.
CLASSES_GERADAS_PELO_DJANGO = {"helptext", "errorlist", "nonfield", "required", "errornote", "messagelist"}

PACOTE_PARA_MODULO = {"pillow": "PIL", "pyyaml": "yaml", "beautifulsoup4": "bs4", "python-dotenv": "dotenv",
                      "djangorestframework": "rest_framework", "psycopg2-binary": "psycopg2", "psycopg2": "psycopg2",
                      "django-environ": "environ", "python-decouple": "decouple", "scikit-learn": "sklearn"}
# Pacote usado sem import direto: o motivo vai junto, para o agent não apagar.
PACOTE_SEM_IMPORT_ESPERADO = {"pillow": "o ImageField do Django exige", "asgiref": "dependência do Django",
                              "sqlparse": "dependência do Django", "tzdata": "dependência do Django no Windows",
                              "gunicorn": "servidor de produção, chamado pelo terminal", "whitenoise": "conferir MIDDLEWARE"}


def arquivos(raiz, extensoes=None):
    for caminho in raiz.rglob("*"):
        if any(parte in PASTAS_IGNORADAS for parte in caminho.relative_to(raiz).parts):
            continue
        if caminho.is_file() and (extensoes is None or caminho.suffix in extensoes):
            yield caminho


def ler(caminho):
    try:
        return caminho.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


class Projeto:
    def __init__(self, raiz):
        self.raiz = raiz
        self.textos = {c: ler(c) for c in arquivos(raiz, EXTENSOES_DE_TEXTO)}

    def citado_fora_de(self, termo, proprio=None, padrao=None):
        busca = padrao or re.compile(re.escape(termo))
        return [c for c, texto in self.textos.items() if c != proprio and busca.search(texto)]

    def rel(self, caminho):
        return str(caminho.relative_to(self.raiz))


def garantir_vulture(pasta):
    executavel = pasta / "bin" / "vulture"
    if not executavel.exists():
        subprocess.run([sys.executable, "-m", "venv", str(pasta)], check=True)
        subprocess.run([str(pasta / "bin" / "pip"), "install", "-q", f"vulture=={VERSAO_VULTURE}"], check=True)
    return executavel


def python_sem_uso(projeto, pasta_ferramentas):
    vulture = garantir_vulture(pasta_ferramentas)
    excluir = ",".join(sorted(PASTAS_IGNORADAS) + ARQUIVOS_DE_CONFIGURACAO)
    comando = [str(vulture), str(projeto.raiz), "--min-confidence", "60", "--exclude", excluir,
               "--ignore-names", ",".join(NOMES_CHAMADOS_PELO_DJANGO),
               "--ignore-decorators", ",".join(DECORADORES_DO_DJANGO)]
    saida = subprocess.run(comando, capture_output=True, text=True).stdout
    linhas = []
    for linha in saida.splitlines():
        linha = linha.replace(str(projeto.raiz) + "/", "")
        # Campo de model e opção de choices são dado gravado, não código: ficam fora (critérios, seção 2).
        if "unused variable" in linha and re.match(r"(.*/)?(models|choices)\.py:", linha):
            continue
        nome = re.search(r"'([^']+)'", linha)
        # Segunda opinião: nome citado como texto em outro arquivo (urls, templates) quase sempre está vivo.
        citado = nome and len(projeto.citado_fora_de(nome.group(1), padrao=re.compile(rf"\b{re.escape(nome.group(1))}\b"))) > 1
        linhas.append(f"- {linha}" + ("  ⟵ nome aparece em outro arquivo: conferir" if citado else ""))
    return linhas


def templates_sem_uso(projeto):
    linhas = []
    for pasta in [p for p in projeto.raiz.rglob("templates") if p.is_dir() and not set(p.relative_to(projeto.raiz).parts) & PASTAS_IGNORADAS]:
        for template in pasta.rglob("*.html"):
            nome = str(template.relative_to(pasta))
            if TEMPLATES_IMPLICITOS.match(nome):
                continue
            if not projeto.citado_fora_de(nome, proprio=template):
                linhas.append(f"- {projeto.rel(template)} (nome `{nome}` não aparece em view, extends nem include)")
    return linhas


def estaticos_sem_uso(projeto):
    linhas = []
    for pasta in [p for p in projeto.raiz.rglob("static") if p.is_dir() and not set(p.relative_to(projeto.raiz).parts) & PASTAS_IGNORADAS]:
        for arquivo in (a for a in pasta.rglob("*") if a.is_file()):
            # Pelo nome do arquivo, não pelo caminho: @import "toast.css" e url(../img/x.svg) são relativos.
            if not projeto.citado_fora_de(arquivo.name, proprio=arquivo):
                linhas.append(f"- {projeto.rel(arquivo)}")
    return linhas


def classes_css_sem_uso(projeto):
    usos = "\n".join(t for c, t in projeto.textos.items() if c.suffix in {".html", ".js", ".py", ".ts", ".tsx", ".jsx"})
    linhas = []
    # CSS do admin estiliza o HTML do próprio Django, que não está no projeto.
    for css, texto in ((c, t) for c, t in projeto.textos.items() if c.suffix == ".css" and "admin" not in c.name):
        sem_comentario = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
        seletores = " ".join(re.findall(r"([^{}]+)\{", sem_comentario))
        for classe in sorted(set(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", seletores))):
            if classe in CLASSES_GERADAS_PELO_DJANGO or re.search(rf"(?<![\w-]){re.escape(classe)}(?![\w-])", usos):
                continue
            prefixo = re.match(r"(.+?(--|__))", classe)
            # alerta--{{ tag }} ou `toast--${tipo}`: o nome é montado na hora, só a base aparece no código.
            montada = prefixo and re.search(rf"(?<![\w-]){re.escape(prefixo.group(1))}(\{{|\$|['\"]\s*\+)", usos)
            linhas.append(f"- `.{classe}` em {projeto.rel(css)}" + ("  ⟵ nome parece montado na hora: conferir" if montada else ""))
    return linhas


def codigo_comentado(projeto):
    linhas = []
    for arquivo in (c for c in projeto.textos if c.suffix == ".py"):
        bloco = []
        for numero, linha in enumerate(projeto.textos[arquivo].splitlines() + [""], start=1):
            conteudo = linha.strip()[1:].strip() if linha.strip().startswith("#") else None
            if conteudo and re.search(r"[=(]|^(import|from|def|class|return|if|for)\b", conteudo):
                try:
                    ast.parse(conteudo.rstrip(":") + (" pass" if conteudo.endswith(":") else ""))
                    bloco.append(numero)
                    continue
                except SyntaxError:
                    pass
            if len(bloco) >= 2:
                linhas.append(f"- {projeto.rel(arquivo)}: {len(bloco)} linhas de código comentado a partir da linha {bloco[0]}")
            bloco = []
    return linhas


def arquivos_suspeitos(projeto):
    linhas = []
    for arquivo in arquivos(projeto.raiz):
        if NOMES_DE_BACKUP.search(arquivo.name):
            linhas.append(f"- {projeto.rel(arquivo)} (nome de cópia ou backup)")
        elif arquivo.suffix == ".py" and arquivo.name != "__init__.py" and not ler(arquivo).strip():
            linhas.append(f"- {projeto.rel(arquivo)} (arquivo .py vazio)")
        elif arquivo.suffix == ".py" and "migrations" not in arquivo.parts and arquivo.parent == projeto.raiz \
                and arquivo.name != "manage.py" and not projeto.citado_fora_de(arquivo.stem, proprio=arquivo):
            linhas.append(f"- {projeto.rel(arquivo)} (script solto na raiz que nenhum doc ou código cita)")
    return linhas


def dependencias_sem_import(projeto):
    requisitos = projeto.raiz / "requirements.txt"
    if not requisitos.exists():
        return []
    codigo = "\n".join(t for c, t in projeto.textos.items() if c.suffix == ".py")
    linhas = []
    for linha in ler(requisitos).splitlines():
        pacote = re.split(r"[=<>~!\[; ]", linha.strip(), maxsplit=1)[0].lower()
        if not pacote or pacote.startswith(("#", "-")) or pacote == "django":
            continue
        modulo = PACOTE_PARA_MODULO.get(pacote, pacote.replace("-", "_"))
        if re.search(rf"^\s*(import|from)\s+{re.escape(modulo)}\b|['\"]{re.escape(modulo)}['\"]", codigo, re.M):
            continue
        motivo = PACOTE_SEM_IMPORT_ESPERADO.get(pacote)
        linhas.append(f"- {pacote} (sem import)" + (f": provável falso positivo, {motivo}" if motivo else ""))
    return linhas


def node_sem_uso(projeto):
    if not (projeto.raiz / "package.json").exists():
        return ["- sem package.json: parte Node não se aplica"]
    resultado = subprocess.run(["npx", "--yes", f"knip@{VERSAO_KNIP}", "--reporter", "json", "--no-progress"],
                               cwd=projeto.raiz, capture_output=True, text=True)
    try:
        dados = json.loads(resultado.stdout or "{}")
    except json.JSONDecodeError:
        return [f"- knip não rodou: {resultado.stderr.strip()[:300]}"]
    linhas = [f"- arquivo sem uso: {f}" for f in dados.get("files", [])]
    for problema in dados.get("issues", []):
        for tipo in ("dependencies", "devDependencies", "exports", "types"):
            for item in problema.get(tipo, []):
                linhas.append(f"- {tipo}: `{item.get('name')}` em {problema.get('file')}")
    return linhas or ["- knip não achou nada"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("raiz", type=Path)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--ferramentas", type=Path, default=Path.home() / ".cache" / "limpar-codigo-morto" / f"vulture-{VERSAO_VULTURE}")
    parser.add_argument("--sem-vulture", action="store_true")
    parser.add_argument("--com-knip", action="store_true")
    args = parser.parse_args()
    raiz = args.raiz.resolve()
    if args.saida.resolve().is_relative_to(raiz):
        parser.error("--saida fica fora do projeto, para o relatório não virar arquivo do projeto")
    projeto = Projeto(raiz)

    secoes = [
        ("Python sem uso (vulture, confiança mínima 60%)", ["- pulado (--sem-vulture)"] if args.sem_vulture else python_sem_uso(projeto, args.ferramentas)),
        ("Templates que nada cita", templates_sem_uso(projeto)),
        ("Arquivos estáticos que nada cita", estaticos_sem_uso(projeto)),
        ("Classes CSS que nenhum template, JS ou Python usa", classes_css_sem_uso(projeto)),
        ("Código comentado", codigo_comentado(projeto)),
        ("Arquivos suspeitos (backup, vazio, script solto)", arquivos_suspeitos(projeto)),
        ("Pacotes do requirements.txt sem import", dependencias_sem_import(projeto)),
        (f"Node (knip {VERSAO_KNIP})", node_sem_uso(projeto) if args.com_knip else ["- pulado (sem --com-knip)"]),
    ]
    corpo = [f"# Candidatos a código morto: {raiz.name}", "", "Suspeitas mecânicas. Nada aqui foi confirmado.", ""]
    for titulo, linhas in secoes:
        corpo += [f"## {titulo} ({len([l for l in linhas if not l.startswith('- pulado')])})", "", *(linhas or ["- nenhum"]), ""]
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text("\n".join(corpo), encoding="utf-8")
    print(f"Relatório: {args.saida}")
    for titulo, linhas in secoes:
        print(f"{len([l for l in linhas if l.startswith('- ') and 'pulado' not in l and 'não se aplica' not in l]):>4}  {titulo}")


if __name__ == "__main__":
    main()
