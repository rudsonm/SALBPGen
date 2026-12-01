# SALBPGen

Geradores de instâncias para o mestrado *Next Release Problem with Precedence and Scheduling
Constraints* (Mendes, PPGCC/UFSC):

1. **SALBPGen**: reprodução em Python do gerador de Otto, Otto & Scholl (2013) para o *Simple
   Assembly Line Balancing Problem* (SALBP-1). Gera grafos de precedência com order strength,
   estágios, cadeias e gargalos controlados, e grava no formato `.alb`.
2. **Gerador NRP-S** (`salbpgen nrps`): monta instâncias do *Next Release Problem with Scheduling*
   como um conjunto de features, cada uma um grafo do SALBPGen, calibradas com o dataset TAWOS. Pelo
   menos uma feature tem caminho crítico maior que o horizonte T, o que garante **inviabilidade
   temporal**. Grava no formato clássico do NRP lido por `nrp_instance.py`, mais um `.json`.

O pacote usa só a biblioteca padrão (Python ≥ 3.10).

> Otto, A., Otto, C., Scholl, A. (2013). *Systematic data generation and test design for solution
> algorithms on the example of SALBPGen for assembly line balancing*. EJOR 228(1), 33–45.
> doi:10.1016/j.ejor.2012.12.029

## Instalação

```bash
python -m venv .venv
.venv\Scripts\activate             # Windows (Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"            # pacote + pytest
pip install -e ".[app,notebook]"   # opcional: visualizador e notebook
pytest
```

`pip install -r requirements.txt` instala tudo de uma vez.

## Início rápido

```bash
# SALBP: uma instância .alb
salbpgen generate -n 50 --os 0.6 --structure BN --times PM --seed 1 -o inst.alb

# NRP-S: 600 tarefas, T = 80, duas features com caminho crítico de 1,2·T
salbpgen nrps -n 600 -T 80 --critical 2 --cp-ratio 1.2 --alpha 1 --seed 1 -o instances/x.nrp

# visualizar as instâncias NRP-S de uma pasta
streamlit run app/viewer.py -- instances
```

```python
from salbpgen import FeatureParams, generate_nrps, critical_path

inst = generate_nrps(FeatureParams(n_tasks=600, horizon=80, n_critical=2, cp_ratio=1.2), seed=1)
inst.write("instances/x.nrp")     # x.nrp (formato clássico) + x.json (parâmetros e features)
print(critical_path(inst))        # caminho crítico com o desenvolvedor mais rápido
```

## Estrutura do repositório

```text
SALBPGen/
├── salbpgen/                    # pacote Python
│   ├── precedence.py, graph.py  #   grafos do SALBPGen
│   ├── times.py, instance.py    #   tempos e formato .alb (SALBP)
│   ├── generator.py             #   API do SALBP e desenho de 2013
│   ├── stats.py, trickiness.py  #   medidas de estrutura e dificuldade
│   ├── modules.py               #   conector de módulos
│   ├── features.py              #   gerador NRP-S
│   ├── data_tawos_epics.json    #   epics do TAWOS (feature_pool="tawos")
│   └── cli.py                   #   linha de comando `salbpgen`
├── app/viewer.py                # visualizador Streamlit das instâncias NRP-S
├── notebooks/gerar_instancias.ipynb  # geração de lotes de instâncias NRP-S
├── tests/                       # pytest
├── docs/                        # documentação (índice em docs/README.md)
└── instances/                   # saída local (ignorada pelo git)
```

## Documentação

| Documento | Conteúdo |
|---|---|
| [docs/guia-nrps.md](docs/guia-nrps.md) | Uso do gerador NRP-S: linha de comando, API, parâmetros, formatos, notebook e visualizador |
| [docs/geracao-instancias.md](docs/geracao-instancias.md) | Fonte, referência e justificativa de cada parâmetro das instâncias NRP-S |
| [docs/guia-salbpgen.md](docs/guia-salbpgen.md) | Uso do SALBPGen e o que ele reproduz do artigo |
| [docs/salbp-fatores.md](docs/salbp-fatores.md) | Os fatores do SALBP e do SALBPGen explicados |
| [docs/arquitetura.md](docs/arquitetura.md) | Módulos, convenções e como estender o código |

O índice completo está em [docs/README.md](docs/README.md).

## Licença e dados

- **Código:** MIT (ver [LICENSE](LICENSE)).
- **`salbpgen/data_tawos_epics.json`:** derivado do TAWOS (Tawosi et al., MSR 2022; figshare
  10.5522/04/21308124), que é distribuído sob Apache License 2.0.
