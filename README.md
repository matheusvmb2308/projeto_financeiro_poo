# 💰 Projeto Financeiro POO

Projeto da disciplina **Programação Orientada a Objetos II** (entrega final, Módulo 6). É um sistema de controle financeiro pessoal em Python: contas, categorias em árvore, lançamentos, metas de gasto, fechamento mensal, conciliação, extrato, importação de extratos de banco, relatórios exportáveis e simulação de investimentos.

## ▶️ Como executar

Requisitos: Python 3.10+.

```bash
pip install -r requirements.txt

python main.py                          # todos os cenários (SQLite em memória)
python main.py --cenario mes            # mes | importacao | investimentos | falha
python main.py --armazenamento memoria  # mesmos cenários com repositórios em memória
python main.py menu                     # menu de terminal
python main.py menu --banco fin.db      # menu com dados guardados em arquivo

pytest                                   # 400 testes
```

**Para ver a persistência:** rode `python main.py menu --banco fin.db`, registre um lançamento (opção 5) e saia (0). Rode de novo e use a opção 6: o lançamento continua lá.

## 📁 Estrutura

```text
main.py                       ponto de entrada
financeiro/
├── composicao.py             raiz de composição (único lugar que conhece as 3 camadas)
├── dominio/                  regras de negócio, estratégias, eventos e contratos dos repositórios
├── aplicacao/                casos de uso, portas e manipuladores de eventos
├── infraestrutura/           SQLite, memória, leitores, importadores, exportadores, barramento
└── entrada/                  cenários e menu de terminal
tests/                        espelha as pastas + test_arquitetura.py
```

Regra de dependência (garantida por `tests/test_arquitetura.py`): `dominio` não importa nenhuma outra camada; `aplicacao` importa só `dominio`; `infraestrutura` importa `dominio` e `aplicacao`; `entrada` não importa `infraestrutura` (usa a raiz de composição).

## 🧩 Domínio

| Classe | Papel |
| --- | --- |
| `Conta` | Nome e saldo inicial. O saldo atual é **calculado** a partir dos lançamentos. |
| `Categoria` / `CategoriaComposta` | Árvore de categorias (Composite, ver bônus). |
| `Lancamento` | Débito ou crédito em uma conta, com valor `Decimal` > 0, data e categoria. |
| `Fechamento` | Consolida os lançamentos de um mês. Estados `ABERTO ⇄ FECHADO`; fechado não aceita alterações. |
| `Conciliacao` | Confere se débitos e créditos batem; `validar()` dá erro claro com a diferença. |
| `Extrato` | Resume os fechamentos de um mês/ano. |
| `Meta` | Limite de gasto de uma categoria (incluindo subcategorias) em um mês. |
| `Investimento` | Aplicação com uma estratégia de rendimento. |

---

# 📝 Decisões do projeto

## 1. Padrões usados e por quê

| Padrão | Onde | Problema que resolve |
| --- | --- | --- |
| Strategy | `EstrategiaRendimento`, `EstrategiaJuros`, `EstrategiaCorrecao` | Evitar um `if/elif` que cresce a cada produto ou índice |
| Simple Factory | `CriadorLeitor`, `CriadorImportador`, `CriadorExportador` | Concentrar "qual classe criar" num lugar só |
| Factory Method | `ExportadorRelatorio.criar_documento()` | Fluxo igual para todo formato, documento diferente em cada um |
| Template Method | `Importador.importar()` | Laço de conversão e mensagem de erro por linha iguais; só `converter_linha` varia |
| Injeção de dependências | `composicao.py` | Poder trocar repositórios, barramento e fábricas sem editar os serviços |
| Repository | `Repositorio*` | Domínio sem saber onde os dados ficam |
| Ports & Adapters | contratos em `aplicacao/`, implementações em `infraestrutura/` | Separar regra de negócio de detalhe técnico |
| Eventos de domínio | `BarramentoEventos` + manipuladores | O caso de uso não precisar conhecer metas, auditoria e alertas |
| Composite (bônus) | categorias | Somar gastos de uma categoria e de tudo que está abaixo dela |

**Recusados:** Singleton (a raiz de composição já dá uma instância compartilhada); State (só dois estados e o comportamento não muda por estado, então uma tabela de transições basta); Command com handler (sem fila ou "desfazer" seria só cerimônia).

## 2. Rendimento, juros e correção

São **três interfaces**, com reaproveitamento por composição:

- `EstrategiaJuros.calcular(capital, meses)` devolve os juros (simples e compostos).
- `EstrategiaRendimento.calcular(valor_aplicado, meses)` devolve o rendimento. Poupança e CDB pré reaproveitam `JurosCompostos`; CDB pós reaproveita `CorrecaoPorIndices`.
- `EstrategiaCorrecao.corrigir(valor, meses)` devolve o valor corrigido por uma série de índices (IPCA, INPC, Selic).

Não uni as três porque respondem perguntas diferentes: uma devolve o valor final e as outras o ganho. O que é igual de verdade (juros compostos, série de índices) é compartilhado.

Em `Investimento` a estratégia é **atributo** (a taxa é contratada na aplicação). Em `Lancamento.valor_atualizado(...)` é **parâmetro** (depende de quem pergunta). Um produto novo é uma subclasse nova, sem mexer nas existentes.

## 3. Leitor, importador e exportador

- **Leitor** (CSV, JSON, OFX): Simple Factory pela extensão do arquivo.
- **Importador** (Banco A, Banco B, OFX): Simple Factory pela origem. Formato do arquivo e layout do banco são independentes: o leitor devolve linhas em texto e o importador sabe o que cada campo significa.
- **Exportador** (CSV, HTML, texto): **Factory Method**. `exportar()` é o fluxo comum e cada subclasse decide qual `Documento` criar. Escolher qual exportador usar é uma Simple Factory.

O leitor devolve linhas em texto (e não lançamentos) porque um lançamento exige `Conta` e `Categoria`, que um leitor de arquivo não conhece. Não implementei exportação em PDF para não adicionar dependência.

## 4. Injeção de dependências

Pelo construtor entram repositórios, barramento, fábricas e a conexão SQLite. Dentro dos casos de uso crio apenas objetos de domínio (`Lancamento`, `Fechamento`, `Meta`). A montagem fica em `financeiro/composicao.py`. Dá para trocar sem editar serviço: qualquer repositório, o barramento, leitor, importador, exportador e auditoria (os testes de `ImportarExtrato` usam dublês).

## 5. Eventos

| Evento | Quem publica | Quem reage |
| --- | --- | --- |
| `LancamentoRegistrado` | `RegistrarLancamento`, `ImportarExtrato` | `RegistrarAuditoria`, `VerificarMetas` |
| `MetaEstourada` | `VerificarMetas` | `RegistrarAuditoria`, `AlertarMetaEstourada` |
| `PeriodoFechado` | `FecharPeriodo` | `RegistrarAuditoria` |
| `ExtratoImportado` | `ImportarExtrato` | `RegistrarAuditoria` |

Guardar o lançamento faz parte de "registrar"; checar meta, auditar e avisar são reações. Os eventos são imutáveis e carregam **identificadores e valores**, não entidades, porque tudo é persistido e o manipulador busca o que precisa no repositório.

**Se uma reação falha:** isolo e registro. O lançamento já foi guardado (o fato é verdade), as outras reações continuam, e a falha vai para o log e para a auditoria como `FALHA: ...`. Sem `ao_falhar`, o barramento propaga o erro (testado). Veja `python main.py --cenario falha`. Limite: a auditoria é em memória.

## 6. O que precisa ser atômico

- **Importar extrato:** tudo ou nada. `adicionar_varios` valida tudo antes e grava em uma transação; uma linha inválida não deixa nada e não gera evento.
- **Lançamento + saldo:** o problema não existe, porque o saldo é calculado e não guardado.
- Guardar árvore de categorias e atualizar fechamento também usam uma transação.

## 7. Persistência

**Guardado no SQLite:** contas, categorias, lançamentos, metas e fechamentos. **Não guardado:** auditoria, alertas e simulações de investimento (completar significaria tabelas novas atrás das mesmas portas).

Dinheiro é `Decimal` no domínio e **centavos inteiros** no banco (nunca `REAL`, por causa do erro de ponto flutuante). Datas são texto ISO, que ordena e compara certo em consultas por intervalo.

**Trocar por ORM:** mudam `infraestrutura/` (repositórios novos), `composicao.py` e a fixture `infra` dos testes. Não mudam `dominio/`, `aplicacao/`, `entrada/` nem a suíte de contrato.

**Consultas além de `obter`/`listar`:** `listar_por_conta`, `listar_por_periodo` (o `WHERE` por data fica no banco), `adicionar_varios` (atomicidade), `buscar_por_nome` (categoria padrão "Importados").

**Contrato dos repositórios:** os mesmos testes rodam em memória e em SQLite. Em memória `obter` devolve a mesma instância; no SQLite, uma nova a cada leitura. Por isso os testes de `atualizar` precisam chamar `atualizar` de verdade. Também virou regra do contrato que um lançamento só é guardado se conta e categoria já foram guardadas (o SQLite tem chaves estrangeiras, a memória não teria nada que impedisse).

## 8. Testes de arquitetura

`tests/test_arquitetura.py` verifica as dependências entre camadas, proíbe `sqlite3`, `csv`, `json`, `pathlib` e `os` no domínio e na aplicação, e proíbe módulos soltos além de `composicao.py`.

## 9. Interface

Cenários com dados fixos (`entrada/cenario.py`) e menu de terminal (`entrada/menu.py`). A entrada só chama casos de uso e traduz as exceções em mensagens de uma linha. Se fosse REST, só `entrada/` ganharia um arquivo novo, e `ErroDeDominio` seria traduzido em 404/422. REST não foi implementado.

## 10. Se virasse mensageria de verdade

Mudariam `infraestrutura/` (um barramento com fila, que serializa o evento, e um consumidor) e `composicao.py`. Casos de uso, manipuladores e domínio ficam iguais. O que passa a importar: a entrega deixa de ser imediata, e a decisão de falhas viraria reentrega/descarte.

## 11. O que eu faria diferente

Persistir a auditoria desde o início; decidir cedo se uma folha pode virar categoria agrupadora; fechar o período por conta; calcular saldo por SQL com muitos lançamentos; e oferecer uma interface REST.

---

# 🌟 Bônus: Composite

**O problema:** metas de gasto por categoria. "Quanto gastei em Alimentação?" precisa somar a categoria e tudo abaixo dela, em qualquer profundidade. Sem o padrão, a checagem "é pai ou filha?" se repetiria em `Meta`, no relatório e no extrato.

**Como ficou:** `Categoria` é a folha e `CategoriaComposta` é o nó. As duas respondem a `total(lancamentos, tipo)`, `todas()`, `abrange(categoria)` e `caminho`. `Meta.gasto` chama `categoria.total(...)` sem saber se é folha ou árvore. No banco a árvore é uma tabela com `pai_id`.

**Referências:** capítulo 23 do curso, [Composite em Python no Refactoring.Guru](https://refactoring.guru/design-patterns/composite/python/example) e o livro *Design Patterns* (GoF).

**Adaptações:**
1. Na referência, `add`/`remove` ficam na base e a folha os ignora. Aqui só `CategoriaComposta` tem `adicionar_filha`, e o caso de uso dá uma mensagem clara quando o pai é folha.
2. O nó também recebe lançamentos: seu total é o próprio mais o das filhas.
3. Ciclos e nomes repetidos entre irmãs são recusados.
4. A identidade é por `id` guardado, porque o SQLite devolve instâncias novas.

**Custo:** mais classes e uma indireção; uma folha não vira nó depois (`agrupadora` é decidido no cadastro); a persistência é mais complexa e ler carrega todas as linhas (ok para dezenas de categorias); `total()` e `todas()` são recursivas.

**Por que não outro:** Chain of Responsibility (o projeto não categoriza automaticamente), Builder (argumentos nomeados e o helper `novo_lancamento` bastam), Decorator (sem dor atual), State (seção 1).

**Testes:** `test_categoria.py`, `test_meta.py`, a suíte de contrato dos repositórios e `test_reacoes_e_falhas.py`.
