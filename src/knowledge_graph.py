import networkx as nx
import pandas as pd
from .data_collection import ROOT, SYMBOLS


def build_graph():
    edges = pd.read_csv(ROOT / "data/relationships.csv")
    graph = nx.DiGraph()
    graph.add_nodes_from(SYMBOLS)
    for row in edges.itertuples():
        if (row.customer not in graph or row.supplier not in graph
                or not 0 < row.share <= 1 or row.customer == row.supplier):
            raise ValueError(row)
        graph.add_edge(row.customer, row.supplier, share=row.share, status=row.status)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("This scenario requires an acyclic graph")
    for node in graph:
        if sum(d["share"] for _, _, d in graph.in_edges(node, data=True)) > 1:
            raise ValueError(node)
    return graph
