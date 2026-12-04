# ADR 0001 — Opções moram no choices.py do app, em classes de escolhas do Django

Data: 2026-12-04 · Status: aceito · Commits/Branch: projeto sem git

> Nota de 2026-12-04: o `cardapio/catalogo.py` citado abaixo foi apagado; a página inicial passou a ler o `Produto` do banco.

## 1. Contexto
`loja/models.py`, `loja/regras.py` e `cardapio/catalogo.py` guardavam opções em constantes soltas (`FORMAS`, `ZONAS`, `STATUS`, `TAXAS`, `KG_VALIDOS`, `CATEGORIAS`), e as comparações usavam texto solto (`"festa"`). A mesma opção aparecia em mais de um lugar, e um erro de digitação passava sem aviso.

## 2. Decisão
Toda lista de opções mora em `<app>/choices.py`, numa classe do Django: `models.TextChoices` (texto), `models.IntegerChoices` (inteiro) ou `class X(Decimal, models.Choices)` (dinheiro, kg). Quem usa importa a classe e compara pelo membro (`Categoria.FESTA`, `StatusEncomenda.CANCELADA`). Valor ligado a outra opção vira classe com os mesmos nomes de membro e uma `@property` (`Zona.ZONA_2.taxa` lê `TaxaEntrega.ZONA_2`).

Hoje: `cardapio/choices.py` (`Categoria`) e `loja/choices.py` (`Forma`, `Zona`, `TaxaEntrega`, `StatusEncomenda`, `TamanhoBolo`).

## 3. Alternativas descartadas
- **Lista de tuplas no próprio models.py** (padrão dos tutoriais): a regra e o form não teriam de onde importar sem depender do model.
- **Constante de texto por opção** (`FESTA = "festa"`): não traz rótulo nem `.choices` para o campo e o form.

## 4. Consequências
- Ao migrar uma constante antiga, valores, rótulos e ordem ficam iguais, para o `makemigrations` não gerar migração.
- Opção nova é um membro novo da classe; campo, form e regra enxergam juntos.
