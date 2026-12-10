# Phase 7 GNNExplainer Report

Status: unavailable

Dependency versions:
- NumPy 2.5.1
- PyTorch 2.13.0+cpu
- PyTorch Geometric 2.8.0.post1

Exact blocker:
`At least one stride in the given numpy array is negative, and tensors with negative strides are not currently supported. (You can probably work around this by making a copy of your array  with array.copy().) `

Contiguous NumPy mask conversion was tested, but the installed PyG explanation path still attempts tensor conversion
with negative-stride arrays. Atom masks, bond masks and perturbation validation remain unavailable.
