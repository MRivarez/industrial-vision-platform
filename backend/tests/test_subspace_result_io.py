import base64
import tempfile
from pathlib import Path

import cv2
import numpy as np

from app.engine.subspace_result_io import save_subspace_result_images, _format_anomaly_label


def png_data_url(image):
    ok, buffer = cv2.imencode('.png', image)
    assert ok
    return 'data:image/png;base64,' + base64.b64encode(buffer.tobytes()).decode('utf-8')


def run_save_subspace_result_images_case(tmp_path):
    target_path = tmp_path / 'target.png'
    target = np.zeros((64, 64, 3), dtype=np.uint8)
    target[:, :] = (20, 20, 20)
    assert cv2.imwrite(str(target_path), target)

    heatmap = np.zeros((64, 64, 3), dtype=np.uint8)
    heatmap[:, :] = (0, 0, 255)
    contours = [
        {
            'label': 'crack',
            'score': 0.8765,
            'points': [[10, 10], [50, 10], [50, 40], [10, 40]],
        }
    ]

    paths = save_subspace_result_images(
        image_id=42,
        target_image_path=str(target_path),
        heatmap_base64=png_data_url(heatmap),
        defect_contours=contours,
        output_root=str(tmp_path / 'data'),
    )

    heatmap_path = Path(paths['heatmap_path'])
    result_path = Path(paths['result_image_path'])
    figure_path = Path(paths['figure_path'])
    assert set(paths) == {'heatmap_path', 'result_image_path', 'figure_path'}
    assert _format_anomaly_label(contours[0]) == 'Anomaly 0.876'
    assert heatmap_path.exists()
    assert result_path.exists()
    assert figure_path.exists()
    assert heatmap_path.parent.name == 'heatmaps'
    assert result_path.parent.name == 'subspace_results'
    assert figure_path.parent.name == 'subspace_figures'

    saved_heatmap = cv2.imread(str(heatmap_path))
    saved_result = cv2.imread(str(result_path))
    saved_figure = cv2.imread(str(figure_path))
    assert saved_heatmap.shape == (64, 64, 3)
    assert saved_result.shape == (64, 64, 3)
    assert saved_figure.shape[0] > 64
    assert saved_figure.shape[1] > saved_figure.shape[0] * 2
    assert not np.array_equal(saved_heatmap[0, 0], heatmap[0, 0])
    assert not np.array_equal(saved_heatmap[0, 0], target[0, 0])
    assert saved_heatmap[0, 0, 2] > target[0, 0, 2]
def test_save_subspace_result_images_writes_heatmap_and_annotated_result(tmp_path):
    run_save_subspace_result_images_case(tmp_path)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp_dir:
        run_save_subspace_result_images_case(Path(temp_dir))
    print('subspace result IO OK')
