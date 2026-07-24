import torch

from app.engine.subspace_ad import SubspaceADEngine


def projection_from_reference(feat_ref, ratio=0.5):
    _, _, vh_ref = torch.linalg.svd(feat_ref, full_matrices=False)
    max_rank = min(feat_ref.shape[0], feat_ref.shape[1])
    pca_rank = max(1, min(int(feat_ref.shape[1] * ratio), max_rank))
    vk = vh_ref[:pca_rank, :].T
    return vk @ vk.T


def residual_against_projection(feat_tgt, projection):
    return torch.norm(feat_tgt - feat_tgt @ projection, dim=1)


def expected_local_min_residual(feat_tgt, references):
    residuals = [residual_against_projection(feat_tgt, projection_from_reference(ref)) for ref in references]
    return torch.stack(residuals, dim=0).min(dim=0).values


def test_multi_reference_uses_best_local_subspace_instead_of_overwide_global_subspace():
    target = torch.tensor([[1.0, 1.0, 0.0, 0.0]])
    ref_x_axis = torch.tensor([[1.0, 0.0, 0.0, 0.0]])
    ref_y_axis = torch.tensor([[0.0, 1.0, 0.0, 0.0]])

    actual = SubspaceADEngine._compute_local_min_residual(target, [ref_x_axis, ref_y_axis], pca_ratio=0.5)
    expected = expected_local_min_residual(target, [ref_x_axis, ref_y_axis])

    assert torch.allclose(actual, expected)


if __name__ == '__main__':
    test_multi_reference_uses_best_local_subspace_instead_of_overwide_global_subspace()
    print('subspace residual math OK')
