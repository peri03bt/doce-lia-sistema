---
name: limpar-codigo-morto
description: Audita o projeto atrás de código morto ou legado (Python/Django, templates, estáticos, classes CSS, dependências, Node) com script e o agent auditor-de-codigo-morto, e apaga só os lotes que o dono aprovar, rodando check e testes a cada lote. Use em /limpar-codigo-morto, "acha código sem uso", "limpa o código legado". Não use para refatorar código vivo.
disable-model-invocation: true
---

# limpar-codigo-morto

Acha o que ninguém usa, prova com evidência e tira por lote aprovado.

## Arquivos

| Caminho | Papel |
|---|---|
| `scripts/levantar_candidatos.py` | Suspeitas mecânicas: vulture 2.16, templates, estáticos, classes CSS, código comentado, backups, `requirements.txt` sem import, knip 6.49.0 (com `--com-knip`) |
| `references/criterios-de-codigo-morto.md` | Veredito, o que o Django chama sozinho, legado, o que sempre é pergunta, ordem dos lotes |
| `.claude/agents/auditor-de-codigo-morto.md` | O julgamento: confirma ou descarta cada candidato, só lendo |

## Fluxo

1. **Levantar.** Na raiz do projeto, com a pasta temporária da sessão (`$TMP`, nunca dentro do projeto):
   ```bash
   python3 -I .claude/skills/limpar-codigo-morto/scripts/levantar_candidatos.py . --saida $TMP/candidatos.md --ferramentas $TMP/vulture
   ```
   Tem `package.json`? Acrescente `--com-knip` (roda `npx knip@6.49.0`, sem instalar no projeto). O vulture fica num venv próprio em `--ferramentas`, nunca no `.venv` nem no `requirements.txt`.
2. **Auditar.** Acione o agent `auditor-de-codigo-morto` com a raiz do projeto, o caminho do `candidatos.md` e o escopo pedido (projeto inteiro ou um app).
3. **Mostrar.** Ao dono: o resumo (mortos, prováveis, legado, falsos positivos) e as perguntas. Nada é apagado ainda.
4. **Aprovar por lote.** Pergunte lote a lote (ordem da seção 5 dos critérios), com a lista do que sai. Lote recusado fica como está. Resposta a uma pergunta pode mover item para um lote.
5. **Aplicar cada lote aprovado**, um por vez:
   1. cópia dos arquivos que vão mudar em `$TMP/backup-limpeza-<lote>/`;
   2. apaga o código e ajusta o que fica órfão por causa dele (import, doc que o cita, `README.md`, `CLAUDE.md`, ADR com nota datada);
   3. `python manage.py check`, `python manage.py test`, `python manage.py makemigrations --check --dry-run`;
   4. falhou: restaura a cópia, conta ao dono o que quebrou e segue para o próximo lote só se ele mandar.
6. **Fechar.** Rode o script de novo e mostre o antes e depois. Diga onde estão as cópias.

## Limites

- Nunca apaga sem o lote aprovado no chat. Nunca apaga migração, `db.sqlite3`, `media/` nem `.venv/`.
- Campo de model, opção de choices, rota e comando de terminal: sempre pergunta.
- Sem commit (regra do `CLAUDE.md`). Agent que audita não escreve: quem apaga é a sessão principal.
- Relatório e ferramentas ficam fora do projeto; nada vai para rede além do download do vulture (PyPI) e do knip (npm).
