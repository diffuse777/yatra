"""Native-PyTorch GCN and directed link-prediction head (no PyG dependency)."""
def build_gcn(input_dim, hidden_dim=32, embedding_dim=16, dropout=.20):
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise RuntimeError('PyTorch is required for GNN training. Install the project requirements first.') from exc
    class GCNLinkPredictor(nn.Module):
        def __init__(self):
            super().__init__(); self.layer1 = nn.Linear(input_dim, hidden_dim); self.layer2 = nn.Linear(hidden_dim, embedding_dim)
            self.dropout = nn.Dropout(dropout); self.head = nn.Sequential(nn.Linear(embedding_dim * 2, hidden_dim), nn.ReLU(), nn.Linear(hidden_dim, 1))
        def encode(self, features, normalized_adjacency):
            h = torch.relu(normalized_adjacency @ self.layer1(features)); h = self.dropout(h)
            return normalized_adjacency @ self.layer2(h)
        def decode(self, embeddings, pairs):
            return self.head(torch.cat([embeddings[pairs[:, 0]], embeddings[pairs[:, 1]]], dim=1)).squeeze(1)
        def forward(self, features, normalized_adjacency, pairs):
            return self.decode(self.encode(features, normalized_adjacency), pairs)
    return GCNLinkPredictor()

def normalized_adjacency(node_count, directed_edges, device='cpu'):
    import torch
    # Keep directed link labels but use a symmetrized message-passing graph for stable GCN neighborhoods.
    adj = torch.eye(node_count, dtype=torch.float32, device=device)
    for a, b in directed_edges: adj[a, b] = 1; adj[b, a] = 1
    degree = adj.sum(dim=1).clamp(min=1).pow(-.5)
    return degree[:, None] * adj * degree[None, :]
