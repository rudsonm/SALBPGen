"""Visualizador de instâncias NRP-S: ``streamlit run app/viewer.py [-- pasta]`` (a partir da raiz do repositório).

Lista os arquivos ``.nrp`` da pasta (padrão: ``instances``) com os parâmetros
do ``.json`` gerado por ``salbpgen nrps``. Ao selecionar uma instância, mostra
o grafo de precedência (uma feature por vez, ou a instância inteira, com o
caminho crítico em vermelho), a tabela de features e os clientes.

O horizonte T e o número de desenvolvedores da *execução* são escolhidos na
barra lateral: eles não mudam a instância, só quais features excedem T e a
sobrecarga θ = trabalho / (m·T).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

from salbpgen import NRPSInstance

MAX_NODES = 400  # acima disso o grafo da instância inteira fica lento no navegador

st.set_page_config(page_title="Instâncias NRP-S", layout="wide")


@st.cache_data
def load(path: str, mtime: float) -> NRPSInstance:
    return NRPSInstance.read(path)


def critical_nodes(n, arcs, w):
    """Nós e arcos de um caminho crítico (pesos nos nós)."""
    succ, pred, indeg = [[] for _ in range(n)], [[] for _ in range(n)], [0] * n
    for u, v in arcs:
        succ[u].append(v)
        pred[v].append(u)
        indeg[v] += 1
    stack, order = [v for v in range(n) if indeg[v] == 0], []
    while stack:
        u = stack.pop()
        order.append(u)
        for v in succ[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                stack.append(v)
    dist, back = [w(v) for v in range(n)], [None] * n
    for u in order:
        for v in succ[u]:
            if dist[u] + w(v) > dist[v]:
                dist[v], back[v] = dist[u] + w(v), u
    if not n:
        return set(), set(), 0
    v = max(range(n), key=dist.__getitem__)
    best, nodes, edges = dist[v], {v}, set()
    while back[v] is not None:
        edges.add((back[v], v))
        v = back[v]
        nodes.add(v)
    return nodes, edges, best


def dot(inst: NRPSInstance, tasks: list[int], speedup: float, clusters: bool) -> tuple[str, int]:
    idx = {r: k for k, r in enumerate(tasks)}
    arcs = [(idx[u], idx[v]) for u, v in inst.arcs if u in idx and v in idx]
    cn, ce, cp = critical_nodes(len(tasks), arcs, lambda k: math.ceil(inst.durations[tasks[k]] / speedup))
    vmax = max((inst.values[r] for r in tasks), default=1)
    feat_of = {r: i for i, f in enumerate(inst.features) for r in f.tasks}
    lines = ['digraph G { rankdir=LR; node [shape=box style="rounded,filled" fontsize=10 fontname=Helvetica];']

    def node(k):
        r = tasks[k]
        shade = 95 - round(45 * inst.values[r] / vmax)  # mais escuro = mais valor
        color = 'color="#d62728" penwidth=2' if k in cn else 'color="#888888"'
        return (f'n{r} [label="{r + 1}\\nh={inst.durations[r]} v={inst.values[r]}" '
                f'fillcolor="gray{shade}" {color}];')

    if clusters and inst.features:
        groups: dict[int, list[int]] = {}
        for k, r in enumerate(tasks):
            groups.setdefault(feat_of.get(r, -1), []).append(k)
        for i, ks in groups.items():
            f = inst.features[i] if i >= 0 else None
            label = f"F{i + 1}{' (controlada)' if f and f.controlled else ''}"
            style = 'color="#d62728"' if f and f.controlled else 'color="#bbbbbb"'
            lines.append(f'subgraph cluster_{i + 1} {{ label="{label}" {style};')
            lines += [node(k) for k in ks]
            lines.append("}")
    else:
        lines += [node(k) for k in range(len(tasks))]
    for u, v in arcs:
        ru, rv = tasks[u], tasks[v]
        inter = feat_of.get(ru) != feat_of.get(rv)
        attrs = 'color="#d62728" penwidth=2.5' if (u, v) in ce else (
            'color="#999999" style=dashed' if inter else 'color="#555555"')
        lines.append(f"n{ru} -> n{rv} [{attrs}];")
    lines.append("}")
    return "\n".join(lines), cp


def demand(inst: NRPSInstance) -> list[int] | None:
    """Demanda de cada feature: soma de W_s · importância dos clientes que a pedem."""
    if "clients" not in inst.meta or not inst.features:
        return None
    d = [0] * len(inst.features)
    for c in inst.meta["clients"]:
        for f, imp in c["requests"]:
            d[f] += c["weight"] * imp
    return d


def fmt(x) -> str:
    return f"{x:g}" if isinstance(x, (int, float)) else str(x)


folder = Path(sys.argv[1] if len(sys.argv) > 1 else "instances")
folder = Path(st.sidebar.text_input("Pasta das instâncias", str(folder)))
files = sorted(folder.glob("*.nrp"))
st.title("Instâncias NRP-S")
if not files:
    st.info(f"Nenhum arquivo .nrp em {folder.resolve()}. Gere com `salbpgen nrps ... -o {folder}/x.nrp`.")
    st.stop()

st.sidebar.markdown("**Execução** (não muda a instância)")
t_choice = st.sidebar.selectbox("Horizonte T da execução (h)", ["T de geração", 80, 160, 320])
m_devs = st.sidebar.number_input("Desenvolvedores MID (m), para θ", min_value=1, value=5)

rows = []
for f in files:
    inst = load(str(f), f.stat().st_mtime)
    p = inst.meta.get("params", {})
    T = inst.horizon if t_choice == "T de geração" else t_choice
    cp = inst.meta.get("critical_path_fast")
    dem = demand(inst)
    ctl = [x.controlled for x in inst.features]
    rows.append({
        "instância": f.stem, "perfil": f.stem.split("_")[0], "tarefas": inst.n,
        "clientes": p.get("n_clients") or (len(inst.meta["clients"]) if "clients" in inst.meta else None),
        "β": p.get("critical_preference"), "semente": inst.meta.get("seed"), "valor": p.get("value_mode"),
        "T geração": p.get("horizon"), "ρ": p.get("cp_ratio"), "features": len(inst.features) or None,
        "controladas": sum(ctl) or None,
        f"CP>T ({T})": sum(x.critical_path_fast > T for x in inst.features) if T else None,
        "arcos": len(inst.arcs), "CP": cp, "CP/T": round(cp / T, 2) if cp and T else None,
        "θ": round(sum(inst.durations) / (m_devs * T), 1) if T else None,
        "demanda nas controladas (%)": round(100 * sum(d for d, c in zip(dem, ctl) if c) / sum(dem), 1)
        if dem and sum(dem) else None,
        "controladas / features (%)": round(100 * sum(ctl) / len(ctl), 1) if ctl else None,
    })
table = pd.DataFrame(rows)

for col, label in (("perfil", "Perfil"), ("β", "β (preferência pelas controladas)"), ("semente", "Semente")):
    opts = sorted(table[col].dropna().unique().tolist())
    if len(opts) > 1:
        chosen = st.sidebar.multiselect(label, opts, default=opts, format_func=fmt)
        table = table[table[col].isin(chosen) | table[col].isna()]
table = table.dropna(axis=1, how="all")

st.caption(f"{len(table)} de {len(files)} instâncias. CP em horas, na velocidade de geração (MID quando "
           "speedup = 1). θ = trabalho / (m·T). Com β > 1 os clientes preferem as features controladas: "
           "compare a demanda nas controladas com a fração de controladas. Clique numa linha para ver os detalhes.")
sel = st.dataframe(table, hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row")
if not sel.selection.rows:
    st.stop()

f = folder / f"{table.iloc[sel.selection.rows[0]]['instância']}.nrp"
inst = load(str(f), f.stat().st_mtime)
p = inst.meta.get("params", {})
speedup = p.get("speedup", 1.4)
T = inst.horizon if t_choice == "T de geração" else t_choice
dem = demand(inst)
st.subheader(f.stem)
c = st.columns(6)
c[0].metric("Tarefas", inst.n)
c[1].metric("Features", len(inst.features) or "–")
c[2].metric("Arcos", len(inst.arcs))
c[3].metric("Horizonte T (execução)", T or "–")
c[4].metric("CP da instância", inst.meta.get("critical_path_fast", "–"))
c[5].metric("Clientes", len(inst.meta.get("clients", [])) or "–")
with st.expander("Parâmetros de geração (.json)"):
    st.json({**{k: v for k, v in p.items() if k != "sp_weights"}, "seed": inst.meta.get("seed")})

tab_graph, tab_feat, tab_cli = st.tabs(["Grafo", "Features", "Clientes"])

with tab_feat:
    if inst.features:
        ft = pd.DataFrame([{"feature": f"F{i + 1}", "controlada": x.controlled, f"CP>T ({T})": x.critical_path_fast > T,
                            "tarefas": len(x.tasks), "CP": x.critical_path_fast,
                            "CP/T": round(x.critical_path_fast / T, 2) if T else None,
                            "esforço (MID)": sum(inst.durations[r] for r in x.tasks),
                            "valor": sum(inst.values[r] for r in x.tasks),
                            **({"demanda (Σ W·imp)": dem[i]} if dem else {})}
                           for i, x in enumerate(inst.features)])
        st.dataframe(ft, hide_index=True, use_container_width=True)
        st.caption("Valor × esforço por feature.")
        st.scatter_chart(ft.assign(tipo=ft["controlada"].map({True: "controlada", False: "não controlada"})),
                         x="esforço (MID)", y="valor", color="tipo")
    else:
        st.info("Instância sem .json de features.")

with tab_cli:
    if dem is None:
        st.info("Esta instância não tem clientes no .json.")
    else:
        ctl = [x.controlled for x in inst.features]
        reqs = [(fi, imp, cl["weight"]) for cl in inst.meta["clients"] for fi, imp in cl["requests"]]
        k = st.columns(3)
        k[0].metric("Pedidos", len(reqs))
        k[1].metric("Pedidos em controladas", f"{100 * sum(ctl[fi] for fi, _, _ in reqs) / len(reqs):.1f}%")
        k[2].metric("Controladas entre as features", f"{100 * sum(ctl) / len(ctl):.1f}%")
        st.caption(f"β = {fmt(p.get('critical_preference', 1))}: cada pedido escolhe uma feature controlada com "
                   "peso β e as demais com peso 1 (β = 1 é o controle). Peso W e importância em U{1..5}.")
        st.dataframe(pd.DataFrame([{
            "cliente": f"S{s + 1}", "peso W": cl["weight"], "pedidos": len(cl["requests"]),
            "em controladas": sum(ctl[fi] for fi, _ in cl["requests"]),
            "features (importância)": ", ".join(f"F{fi + 1} ({imp})" for fi, imp in cl["requests"])}
            for s, cl in enumerate(inst.meta["clients"])]), hide_index=True, use_container_width=True)

with tab_graph:
    if inst.features:
        order = sorted(range(len(inst.features)), key=lambda i: (not inst.features[i].controlled, i))
        options = ["Instância inteira"] + [f"F{i + 1}{' (controlada)' if inst.features[i].controlled else ''} "
                                           f"– {len(inst.features[i].tasks)} tarefas" for i in order]
        choice = st.selectbox("Mostrar", options, index=1)
        if choice == "Instância inteira":
            tasks, clusters = list(range(inst.n)), True
        else:
            i = order[options.index(choice) - 1]
            tasks, clusters = inst.features[i].tasks, False
    else:
        tasks, clusters = list(range(inst.n)), False

    if len(tasks) > MAX_NODES and not st.checkbox(f"Desenhar {len(tasks)} nós mesmo assim (pode ficar lento)"):
        st.warning(f"O grafo tem {len(tasks)} nós. Escolha uma feature ou marque a opção acima.")
    else:
        src, cp = dot(inst, tasks, speedup, clusters)
        msg = f"Caminho crítico do recorte: **{cp}** h (speedup = {fmt(speedup)})"
        if T:
            msg += f", T = {T}: {'excede' if cp > T else 'cabe em'} T (CP/T = {cp / T:.2f})"
        st.markdown(msg + ". Vermelho: caminho crítico. Tracejado: arco entre features. Mais escuro: mais valor.")
        st.graphviz_chart(src, use_container_width=True)
