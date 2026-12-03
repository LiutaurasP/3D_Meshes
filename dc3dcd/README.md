# DC3DCD

Subdron Sonar Studio uses [DC3DCD](https://arxiv.org/abs/2305.05421) to suggest names for changes between aligned sonar scans. Use **Detect changes** for the measured areas and **Label changes with DC3DCD** for suggestions. **Clusters** lets you review paired examples and give each cluster a name. Several clusters can vote for the same name.

DC3DCD compares the earlier scan A with the later scan B and assigns clusters to B. The Urb3DCD simulator [labels demolition on the exposed footprint in B](https://www.mdpi.com/2072-4292/13/13/2629). The app shows the original change points from both scans and a separate overlay for model assignments.

## Desktop labeling

Place the inference model at **dc3dcd/work/models/sonar-whole-direction-15.npz**. A packaged app also looks for **models/sonar-whole-direction-15.npz** next to its executable. The app uses that file automatically. The native worker uses NumPy, SciPy and scikit-learn in the desktop environment. The model contains the network parameters and validation mapping.

If the portable file is absent, source checkouts can use the existing Docker GPU setup with the full training checkpoint. Set **SUBDRON_DC3DCD_BACKEND=docker** before launching the app to select the GPU container explicitly.

The app scopes a labeling run to the active aligned pair. It pools votes by semantic name and uses an 8-voxel minimum and 70% agreement. **Scan aligned pair** runs across the active pair and saves cluster examples for review.

## Export and distribute a model

Run from the repository root in PowerShell with the local training image and checkpoint available.

~~~powershell
docker run --rm --pull=never --network none --entrypoint python -v "$($PWD.Path):/project" -e PYTHONPATH=/dc3dcd:/project dc3dcd:sonar-paper -m dc3dcd.inference.export_model /project/dc3dcd/work/runs/sonar-whole-direction-15 /project/dc3dcd/work/models/sonar-whole-direction-15.npz
~~~

For a release, distribute the exported NPZ. The export stores inference weights and the cluster names in one file. Keep resumable checkpoints, metrics, generated data and local review libraries under the ignored **work/** directory. The desktop packager includes the NPZ when it is available during the build.

## Source layout

| Folder | Contents |
| --- | --- |
| [inference/](inference/) | Native model, Docker model, export, area votes and review crops |
| [data/](data/) | Sonar generators, feature extraction and Urb3DCD preprocessing |
| [training/](training/) | Training, validation, reporting and study launchers |
| [docker/](docker/) | Build recipes and container dependencies |
| [patches/](patches/) | Compatibility patches for the [authors' implementation](https://github.com/IdeGelis/torch-points3d-DC3DCD) |
| work/ | Local datasets, checkpoints, review examples and reports |

## Docker training

The Blackwell image targets RTX 50-series GPUs using PyTorch 2.7.1 and CUDA 12.8. The legacy image uses PyTorch 1.8.1 and CUDA 11.1. Use the existing images when available.

~~~powershell
docker build -f dc3dcd/docker/Dockerfile -t dc3dcd dc3dcd
docker build -f dc3dcd/docker/Dockerfile.blackwell -t dc3dcd:sonar-paper dc3dcd
docker build -f dc3dcd/docker/Dockerfile.urb3dcd-features -t dc3dcd:urb3dcd-features dc3dcd
~~~

Generate the whole-scan synthetic transfer dataset in the training image.

~~~powershell
docker run --rm --pull=never --network none --entrypoint python -v "$($PWD.Path):/project" -e PYTHONPATH=/dc3dcd:/project dc3dcd:sonar-paper -m dc3dcd.data.prepare_sonar_transfer /project/dc3dcd/work/data/sonar-whole-transfer
~~~

For the directional-feature checkpoint, add the signed surface displacement to that dataset.

~~~powershell
docker run --rm --pull=never --network none --entrypoint python -v "$($PWD.Path):/project" -e PYTHONPATH=/dc3dcd:/project dc3dcd:sonar-paper -m dc3dcd.data.transform_sonar_direction /project/dc3dcd/work/data/sonar-whole-transfer /project/dc3dcd/work/data/sonar-whole-direction
~~~

The upstream loader expects one directory per pair under **Train**, **Val** and **Test**. Each pair has two PLY files with x, y, z, feature columns and **label_ch**. Ground-truth change labels belong to the later scan and are used for scoring. Synthetic sonar exports use the same structure as the [IEEE DataPort Urb3DCD dataset](https://ieee-dataport.org/open-access/urb3dcd-urban-point-clouds-simulated-dataset-3d-change-detection).

Use [train_sonar.py](training/train_sonar.py) with a run configuration and a separate cache for each feature layout. Use [score_sonar.py](training/score_sonar.py) with **--mapping majority** for cluster naming. The scorer reports change mIoU with both validation-fixed names and a test-majority diagnostic. Use the validation-fixed result to measure transfer to unseen scans.

For a training smoke check, run the same trainer with **--epochs 1** and a fresh output directory.

The inference implementation uses the upstream KPConv architecture. See the [upstream BSD notice](inference/LICENSE.upstream).
