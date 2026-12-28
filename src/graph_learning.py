"""Optional PyTorch directed message-passing classifier for supplier graphs.

Rows are receiving nodes and columns are sending nodes. Callers must construct
graphs from evidence available at the forecast date. Training and graph
construction are deliberately separate so retrospective links cannot leak in.
"""
import torch
from torch import nn


class DirectedRiskGNN(nn.Module):
    def __init__(self, features=4, hidden=8):
        super().__init__()
        self.self1 = nn.Linear(features, hidden)
        self.message1 = nn.Linear(features, hidden, bias=False)
        self.self2 = nn.Linear(hidden, hidden)
        self.message2 = nn.Linear(hidden, hidden, bias=False)
        self.output = nn.Linear(hidden, 1)

    def forward(self, features, adjacency):
        if adjacency.shape != (len(features), len(features)):
            raise ValueError("Adjacency must have one row and column per node")
        if not torch.isfinite(adjacency).all() or (adjacency < 0).any():
            raise ValueError("Edge weights must be finite and nonnegative")
        adjacency = adjacency / adjacency.sum(dim=1, keepdim=True).clamp(min=1)
        hidden = torch.tanh(self.self1(features) + self.message1(adjacency @ features))
        hidden = torch.tanh(self.self2(hidden) + self.message2(adjacency @ hidden))
        return self.output(hidden).squeeze(-1)


def fit_graphs(graphs, *, seed=7, epochs=150):
    """Fit only supplied training graphs; labels for the source are excluded."""
    torch.manual_seed(seed)
    model = DirectedRiskGNN(features=graphs[0][0].shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=.01, weight_decay=.01)
    for _ in range(epochs):
        optimizer.zero_grad()
        loss = torch.stack([nn.functional.binary_cross_entropy_with_logits(
            model(x, adjacency)[1:], labels) for x, adjacency, labels in graphs]).mean()
        loss.backward()
        optimizer.step()
    return model.eval()
