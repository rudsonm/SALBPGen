# Arquitetura do código

Como o pacote `salbpgen` está organizado, como os módulos se ligam e como estender o gerador.

## 1. Módulos

| Módulo | Responsabilidade | Principais nomes |
|---|---|---|
| `graph.py` | Grafo de precedência com fecho transitivo em bitsets (OS, alcance, ordem topológica, caminho mais longo) | `PrecedenceGraph` |
| `precedence.py` | Geração de arcos do SALBPGen: estágios, cadeias, gargalos, tarefas isoladas, ajuste da OS (Seção 5.1 do artigo) | `GraphParams`, `generate_precedence_graph`, `os_min`, `os_max`, `structure_preset` |
| `times.py` | Tempos das tarefas do SALBP (PB, BM, PM) | `generate_task_times`, `DISTRIBUTIONS` |
| `instance.py` | Instância SALBP e o formato `.alb` | `Instance` |
| `generator.py` | API de alto nível do SALBP: uma instância ou o desenho de 2013 | `InstanceParams`, `generate_instance`, `generate_dataset` |
| `modules.py` | Conector de módulos (matriz M) | `connect_modules` |
| `stats.py` | Medidas de estrutura (Tabela 2 do artigo) | `instance_stats`, `lower_bound` |
| `trickiness.py` | Trickiness por busca aleatória (Seção 4.2) | `trickiness`, `is_trivial` |
| `features.py` | **Gerador NRP-S**: features, features controladas, valores, clientes, formato `.nrp`/`.json` | `FeatureParams`, `generate_nrps`, `NRPSInstance`, `critical_path` |
| `data_tawos_epics.json` | Epics do TAWOS (tamanho e arcos internos) para `feature_pool="tawos"` | — |
| `cli.py` | Linha de comando `salbpgen {generate, dataset, stats, trickiness, nrps}` | `main` |

Fora do pacote:

| Caminho | Papel |
|---|---|
| `app/viewer.py` | Visualizador Streamlit das instâncias NRP-S |
| `notebooks/gerar_instancias.ipynb` | Geração de lotes de instâncias NRP-S |
| `tests/test_salbpgen.py` | Testes do SALBPGen (OS, estágios, estruturas, tempos, formato, trickiness) |
| `tests/test_features.py` | Testes do gerador NRP-S (alvo do CP, partição, valores, formato, leitura) |

## 2. Dependências entre módulos

```text
cli.py ──► generator.py ──► precedence.py ──► graph.py
   │            │                ▲
   │            ├──► times.py    │
   │            └──► instance.py ┘
   │
   ├──► stats.py, trickiness.py ──► instance.py
   │
   └──► features.py ──► precedence.py (grafos das features)
                    └─► data_tawos_epics.json

app/viewer.py ──► features.py (NRPSInstance.read)
```

O gerador NRP-S **não** usa `times.py` nem `instance.py`: as durações vêm dos story points do
TAWOS, e o formato de saída é o do NRP clássico.

## 3. Convenções

- **Índices.** Dentro do código, tarefas e arcos são 0-indexados. Nos arquivos (`.alb` e `.nrp`),
  1-indexados.
- **Arcos.** Sempre `(predecessor, sucessor)` em memória. A escrita do `.nrp` segue a convenção do
  leitor `nrp_instance.py` (ver [guia-nrps.md](guia-nrps.md), seção 5).
- **Aleatoriedade.** Toda função que sorteia recebe um `random.Random` ou uma semente. Não há estado
  global, então a mesma semente reproduz a mesma instância.
- **Dependências.** O pacote usa só a biblioteca padrão. Streamlit, pandas e Jupyter são extras
  opcionais (`app`, `notebook`).
- **Idioma.** Código, docstrings e mensagens de commit em inglês. Documentação em português.

## 4. Testes

```bash
pip install -e ".[dev]"
pytest              # todos
pytest tests/test_features.py -q
```

## 5. Como acrescentar um parâmetro ao gerador NRP-S

1. Adicione o campo em `FeatureParams` (`salbpgen/features.py`), com valor padrão que mantenha o
   comportamento atual. Valide em `__post_init__` se for preciso.
2. Use o campo na geração e escreva um teste em `tests/test_features.py`, incluindo um caso que
   confirme que o padrão não muda as instâncias existentes.
3. Se fizer sentido na linha de comando, adicione a opção em `cli.py` (subcomando `nrps`).
4. Documente:
   - em [guia-nrps.md](guia-nrps.md), na tabela de parâmetros;
   - em [geracao-instancias.md](geracao-instancias.md), com valor, referência, justificativa e
     status.

O campo entra automaticamente no `.json` (`params`), porque ele grava `asdict(FeatureParams)`.
