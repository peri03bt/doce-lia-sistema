# rodar_sql.py · roda comandos SQL no db.sqlite3 do Django
# Funciona em qualquer Python 3 (não precisa do "python -m sqlite3", que só existe no 3.12+)
#
# Como usar (terminal na pasta doce-lia-sistema, ao lado do manage.py):
#   python rodar_sql.py sql\01_espiar.sql    -> roda um arquivo .sql inteiro
#   python rodar_sql.py                      -> modo conversa: digite um comando por vez, "sair" para fechar

import sqlite3
import sys
from pathlib import Path

BANCO = Path(__file__).parent / "db.sqlite3"


def mostrar(cursor):
    """Mostra o resultado de um SELECT em forma de tabela simples."""
    if cursor.description is None:  # INSERT, UPDATE, CREATE... não devolvem linhas
        if cursor.rowcount >= 0:
            print(f"   ok · {cursor.rowcount} linha(s) afetada(s)")
        else:
            print("   ok")
        return
    colunas = [c[0] for c in cursor.description]
    linhas = cursor.fetchall()
    larguras = [len(c) for c in colunas]
    for linha in linhas:
        for i, valor in enumerate(linha):
            larguras[i] = max(larguras[i], len(str(valor)))
    print("   " + " | ".join(c.ljust(larguras[i]) for i, c in enumerate(colunas)))
    print("   " + "-+-".join("-" * w for w in larguras))
    for linha in linhas:
        print("   " + " | ".join(str(v).ljust(larguras[i]) for i, v in enumerate(linha)))
    print(f"   ({len(linhas)} linha(s))")


def rodar(conexao, comando):
    """Roda um comando e mostra o resultado ou o erro."""
    print("\n>> " + " ".join(comando.split()))
    try:
        cursor = conexao.execute(comando)
        mostrar(cursor)
        conexao.commit()
    except sqlite3.Error as erro:
        print(f"   ERRO: {type(erro).__name__}: {erro}")


def rodar_arquivo(conexao, caminho):
    """Lê o .sql e roda cada comando (o que termina em ;), na ordem."""
    texto = Path(caminho).read_text(encoding="utf-8")
    pedaco = ""
    for linha in texto.splitlines():
        if linha.strip().startswith("--") and not pedaco.strip():
            continue  # pula comentários soltos
        pedaco += linha + "\n"
        if sqlite3.complete_statement(pedaco):
            rodar(conexao, pedaco.strip())
            pedaco = ""
    if pedaco.strip() and not all(l.strip().startswith("--") or not l.strip() for l in pedaco.splitlines()):
        print("\n   AVISO: sobrou um comando sem ponto e vírgula no fim, e ele não rodou:")
        print("   " + " ".join(pedaco.split()))


def modo_conversa(conexao):
    print("Digite um comando SQL terminado em ; (ou 'sair')")
    pedaco = ""
    while True:
        linha = input("sql> " if not pedaco else "...> ")
        if not pedaco and linha.strip().lower() in ("sair", "exit", ".quit"):
            break
        pedaco += linha + "\n"
        if sqlite3.complete_statement(pedaco):
            rodar(conexao, pedaco.strip())
            pedaco = ""


if __name__ == "__main__":
    if not BANCO.exists():
        print(f"Não achei o banco em {BANCO}. Rode antes: python manage.py migrate")
        sys.exit(1)
    print(f"Conectado a {BANCO.name} · Python {sys.version.split()[0]} · SQLite {sqlite3.sqlite_version}")
    conexao = sqlite3.connect(BANCO)
    try:
        if len(sys.argv) > 1:
            rodar_arquivo(conexao, sys.argv[1])
        else:
            modo_conversa(conexao)
    finally:
        conexao.close()
