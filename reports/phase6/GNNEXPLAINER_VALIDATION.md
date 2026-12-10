# Phase 6 GNNExplainer Validation

Status: unavailable

Attempted method: PyTorch Geometric GNNExplainer on the Ames GCN checkpoint.

Exact blocker:
`At least one stride in the given numpy array is negative, and tensors with negative strides are not currently supported. (You can probably work around this by making a copy of your array  with array.copy().) `

No graph atom/bond attribution is presented as validated. Node masks, edge masks and perturbation tests are not
reported as successful unless the installed runtime can produce finite, stable explanations.
