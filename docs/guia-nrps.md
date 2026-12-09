# Guia do gerador NRP-S (`salbpgen nrps`)

Gera instâncias do *Next Release Problem with Scheduling* (NRP-S) com **inviabilidade temporal
controlada**: pelo menos uma feature tem caminho crítico maior que o horizonte T, mesmo com todas as
tarefas feitas pelo desenvolvedor mais rápido. O código está em `salbpgen/features.py`.

Este guia explica **como usar** o gerador. **Por que** cada valor foi escolhido (fonte, referência e
status de cada decisão) está em [geracao-instancias.md](geracao-instancias.md).

## 1. Conceitos

| Termo | Significado |
|---|---|
| Tarefa (requisito) | Unidade selecionada e escalonada pelo NRP-S. Tem duração h (períodos, dev MID) e valor v. |
| Feature | Conjunto de tarefas com precedências internas, como um Epic do Jira. Cada feature é um grafo do SALBPGen ou, com `feature_pool="tawos"`, a cópia de um epic real. |
| Feature **controlada** | Construída pelo gerador para ter caminho crítico em [ρ·T, ρ·T + d), onde ρ = `cp_ratio` e d é a maior duração com o dev mais rápido. Há `n_critical` delas. |
| Feature **crítica** | Qualquer feature, controlada ou não, cujo caminho crítico passa de T. Não pode ser entregue inteira dentro de T. |
| Caminho crítico "rápido" | Σ ⌈h/speedup⌉ ao longo do maior caminho. Com `speedup` = 1,4 (SENIOR em `nrp_instance.py`), é o menor tempo possível para a cadeia. |
| Profundidade | Número de tarefas do maior caminho que termina na tarefa, dentro da feature. Define o valor quando α > 0. |

## 2. Linha de comando

```bash
salbpgen nrps -n 600 -T 80 --critical 2 --cp-ratio 1.2 --alpha 1 --periods-per-sp 8 --seed 1 -o instances/x.nrp
```

| Opção | Padrão | Campo de `FeatureParams` |
|---|---|---|
| `-n` | obrigatório | `n_tasks` |
| `-T`, `--horizon` | obrigatório | `horizon` |
| `--critical` | 1 | `n_critical` |
| `--cp-ratio` | 1,2 | `cp_ratio` |
| `--speedup` | 1,4 | `speedup` |
| `--critical-width` | 2 | `critical_width` |
| `--feature-os` | 0,1 | `feature_os` |
| `--inter-share` | 0,35 | `inter_share` |
| `--alpha` | 1,0 | `alpha` |
| `--periods-per-sp` | 1 | `periods_per_sp` |
| `--seed` | nenhuma | semente |
| `-o`, `--output` | obrigatório | arquivo `.nrp` (o `.json` vai ao lado) |

O comando imprime um resumo em JSON: tarefas, features, arcos, o CP das features controladas e o
CP da instância.

**Só pela API:** `value_mode`, `feature_pool`, `clients`, `client_coverage`, `size_*`,
`value_scale` e `sp_weights` ainda não têm opção na linha de comando. Use Python ou o notebook.

## 3. API em Python

```python
from salbpgen import FeatureParams, NRPSInstance, critical_path, generate_nrps

p = FeatureParams(n_tasks=600, horizon=80, n_critical=2, cp_ratio=1.2, alpha=1.0, periods_per_sp=8)
inst = generate_nrps(p, seed=1)          # mesmos (parâmetros, semente) -> mesma instância
inst.write("instances/x.nrp")            # grava x.nrp e x.json
print(critical_path(inst, p.speedup))    # CP da instância inteira, dev mais rápido

same = NRPSInstance.read("instances/x.nrp")   # lê o .nrp e o .json
```

### Parâmetros (`FeatureParams`)

| Parâmetro | Padrão | O que controla | Origem do valor |
|---|---|---|---|
| `n_tasks` | — | Número de tarefas \|R\| | Faixa das clássicas nrp1–5 (140–3.250) |
| `horizon` | — | T, em períodos | Fator do experimento |
| `n_critical` | 1 | Número de features controladas | Fator do experimento |
| `cp_ratio` | 1,2 | ρ = CP alvo da feature controlada / T | Fator. ρ > 1 garante inviabilidade temporal |
| `speedup` | 1,4 | Fator de velocidade do dev mais rápido | SENIOR em `nrp_instance.py` |
| `critical_width` | 2 | Tarefas por estágio de uma feature controlada | Convenção (largura pequena, cadeia profunda) |
| `feature_os` | 0,1 | Order strength das features não controladas | TAWOS: a maioria dos epics é rasa |
| `size_median`, `size_p90`, `size_max` | 6, 23, 200 | Lognormal do tamanho das features não controladas | Tarefas por epic no TAWOS |
| `inter_share` | 0,35 | Fração dos arcos que liga features diferentes | TAWOS |
| `alpha` | 1,0 | Valor por profundidade: v_r ∝ (prof_r / prof_max)^α. 0 é uniforme, alto põe o valor no fim | Fator. MMF (Denne & Cleland-Huang, 2004) |
| `value_scale` | 10 | Escala dos valores inteiros | Técnico |
| `value_mode` | `"correlated"` | `"correlated"`: V_f ∝ esforço da feature. `"uncorrelated"`: V_f ∝ \|f\|·duração média | Fator. Pisinger (2005) |
| `feature_pool` | `None` | `"tawos"`: features não controladas copiam tamanho e arcos de um epic real sorteado (`data_tawos_epics.json`) | Bootstrap do TAWOS |
| `clients` | `False` | Clientes pedem features: peso U{1..5}, 1–5 pedidos, importância U{1..5}. Toda feature controlada recebe ao menos um pedido | Bagnall et al. (2001); Greer & Ruhe (2004) |
| `client_coverage` | 2,0 | Clientes por feature, em média | Medido nas nrp1–5 |
| `periods_per_sp` | 1 | Períodos de T por story point (inteiro). Com T em horas, 8 = 1 SP ≈ 1 dia | Convenção (SAFe) |
| `sp_weights` | `TAWOS_SP` | Distribuição dos story points (1–13) | SP das tarefas planejadas no TAWOS |

Os detalhes, as referências completas e o que ainda está pendente de decisão estão na seção 5 de
[geracao-instancias.md](geracao-instancias.md).

## 4. Como a instância é montada

1. **Features controladas.** Para cada uma, o gerador cria um grafo do SALBPGen com K estágios e
   `critical_width` tarefas por estágio. K aumenta, e o grafo é sorteado de novo, até o CP rápido
   cair em [ρ·T, ρ·T + d).
2. **Demais features.** São sorteadas (lognormal + SALBPGen, ou epics do TAWOS) até completar
   `n_tasks`.
3. **Ordem.** As features são embaralhadas.
4. **Valores.** O valor V_f de cada feature (esforço, ou demanda dos clientes) é dividido entre as
   tarefas pela profundidade, com expoente α.
5. **Arcos entre features.** São adicionados sempre de uma feature anterior para uma posterior, o que
   mantém o grafo acíclico.

O pseudocódigo completo está na seção 4 de [geracao-instancias.md](geracao-instancias.md).

**Cuidado:** os arcos entre features só podem *aumentar* o caminho crítico. O CP da instância
inteira pode passar bastante de ρ·T, e features não controladas também podem ficar críticas,
principalmente com T pequeno. Os valores reais ficam registrados no `.json`.

## 5. Arquivos de saída

### `.nrp`: formato clássico do NRP, lido por `nrp_instance.py`

```text
1                          # número de níveis (sempre 1)
600                        # tarefas no nível
8 16 24 ...                # duração h_r de cada tarefa (dev MID), em períodos
596                        # número de dependências
12 3                       # "a b": a tarefa b precede a tarefa a (ver abaixo)
...
87                         # número de stakeholders
1 4 10 55 301 420          # peso, nº de tarefas pedidas, tarefas (1-indexadas)
...
```

- **Direção das dependências.** O leitor atual (`_parse_file` em `nrp_instance.py`) transforma a
  linha `a b` no par (predecessor, sucessor) = (b, a). O gerador grava o arco u → v como
  `v+1 u+1`, para seguir esse leitor. Nas clássicas, porém, `a b` significa "a precede b". Essa
  divergência está registrada como pendência na seção 7 de
  [geracao-instancias.md](geracao-instancias.md). **Se o leitor for corrigido, o gerador precisa ser
  corrigido junto.**
- **Stakeholders.** Cada valor distinto vira um stakeholder com peso igual ao valor, pedindo as
  tarefas com esse valor. Assim Σ_s W_s·I_rs = v_r exatamente. Com `clients=True`, os clientes de
  verdade ficam no `.json`.

### `.json`: metadados

| Chave | Conteúdo |
|---|---|
| `seed` | Semente usada |
| `params` | Todos os campos de `FeatureParams` |
| `critical_path_fast` | CP rápido da instância inteira |
| `features` | Lista com `tasks` (ids 0-indexados), `critical`, `critical_path_fast` e `controlled` |
| `clients` | Só com `clients=True`: `[{"weight": W_s, "requests": [[feature, importância], ...]}]` |

## 6. Notebook e visualizador

- **`notebooks/gerar_instancias.ipynb`** gera um lote de instâncias (produto de |R|, T, críticas,
  ρ, α e sementes) em `instances/` na raiz do repositório, e mostra uma tabela-resumo. Instale com
  `pip install -e ".[notebook]"`.
- **`app/viewer.py`** é o visualizador Streamlit. Ele lista as instâncias de uma pasta com os
  parâmetros e desenha o grafo da instância selecionada: uma feature ou a instância inteira, com o
  caminho crítico em vermelho e os arcos entre features tracejados. Acima de 400 nós, pede
  confirmação antes de desenhar. A aba **Features** traz CP, CP/T, esforço, valor e demanda de cada
  feature, e a aba **Clientes** traz os pedidos (peso W, importância) e a fração de pedidos nas
  features controladas, que é o efeito de β (`critical_preference`). Na barra lateral escolhem-se o
  horizonte T e o número de desenvolvedores da *execução* (não mudam a instância; mudam as colunas
  CP>T, CP/T e θ = trabalho/(m·T)) e filtros por perfil, β e semente (prefixo do nome do arquivo e
  `.json`).

```bash
pip install -e ".[app]"
streamlit run app/viewer.py -- instances     # a partir da raiz do repositório
```

Para ver o conjunto final de 60 instâncias (`nrps{1..5}_b{1,2,4}_s{0..3}`), extraia os `.nrp` e
`.json` numa pasta, por exemplo `instances/nrps`, e rode `streamlit run app/viewer.py --
instances/nrps`.

## 7. Reprodutibilidade

- A mesma combinação de `FeatureParams` e semente sempre gera a mesma instância (`random.Random`
  com a semente). Não use `None` como semente num conjunto final.
- O `.json` guarda todos os parâmetros e a semente, então qualquer instância pode ser regenerada a
  partir dele.
- A pasta `instances/` é ignorada pelo git. Um conjunto final deve ser publicado à parte, com a
  versão do gerador (commit) usada.
