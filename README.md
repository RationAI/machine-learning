# Machine Learning Template

This project provides a machine learning quickstart template using PyTorch Lightning, Hydra, MLflow, and uv.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <your-repository-url>
    cd machine-learning
    ```
2.  **Install uv:**
    Follow the instructions on the [uv website](https://docs.astral.sh/uv/getting-started/installation/) if you don't have it installed.
3.  **Install dependencies:**
    This command creates a virtual environment and installs all necessary packages defined in [`pyproject.toml`](pyproject.toml).
    ```bash
    uv sync
    ```
    or if you need to submit a job to a cluster, use:
    ```bash
    uv sync --extra job
    ```

## Configuration

This project uses [Hydra](https://hydra.cc/) for configuration management.

-   Configuration files are located in the [`configs/`](configs) directory.
-   The configuration file [`configs/base.yaml`](configs/base.yaml) is the default project configuration which all other configurations inherit from.
-   You can override configuration parameters directly from the command line. For example, to change the batch size:
    ```bash
    uv run python -m <project_name> mode=fit data.batch_size=64
    ```
    Such approach is recomended throughtout development process, however, when submitting final changes to master branch it's recommended to create separate experiment configuration files in the `experiment` subdirectory for better organization and reproducibility.
-   The structure of the configs directory should follow the example below.
    ```plaintext
    configs
    ├── data                        # Data-related configurations
    ├── experiment                  # Experiment-specific configurations
    │   └── <some_experiment>
    ├── hydra
    │   ├── default.yaml
    │   └── job_logging
    │       └── custom.yaml
    ├── logger
    │   └── mlflow.yaml
    ├── preprocessing
    │   ├── qc.yaml
    │   ├── tiling.yaml
    │   └── tissue_masks.yaml
    ├── base.yaml
    ├── preprocessing.yaml
    ├── ml.yaml
    └── ml
        └── <some_configurations>   # Place your training configurations here
    ```
-   Please do not delete the `configs/hydra` directory as it is required for Hydra execution.
-   MLflow is configured as the default logger (see [`configs/default.yaml`](configs/default.yaml)).

## Usage

-   **Train the model:**
    ```bash
    uv run python -m <project_name> mode=fit
    ```

-   **Validate the model:**
    Requires a checkpoint path to be set in the configuration (e.g., `checkpoint=path/to/your/checkpoint.ckpt`) or passed via the command line.
    ```bash
    uv run python -m <project_name> mode=validate checkpoint=path/to/checkpoint.ckpt
    ```

-   **Test the model:**
    Requires a checkpoint path.
    ```bash
    uv run python -m <project_name> mode=test checkpoint=path/to/checkpoint.ckpt
    ```

-   **Run prediction:**
    Requires a checkpoint path.
    ```bash
    uv run python -m <project_name> mode=predict checkpoint=path/to/checkpoint.ckpt
    ```

### Quality Control

[`preprocessing/qc.py`](preprocessing/qc.py) sends your slides to the [QC Service](https://quality-control-rationai-digital-pathology-quali-82f7255ed88b44.gitlab-pages.ics.muni.cz/feature-deployment/), which detects residual artifacts (e.g., pen markings), tissue folds, and blur, so that you can exclude or flag the affected regions before training. We recommend running it for every new WSI dataset. Residual artifact and fold detection support H&E slides only.

1.  **Before running:**
    -   Set `data_path`, `project_path`, and `experiment_name` in [`configs/base.yaml`](configs/base.yaml). The slides and `project_path` must be on the shared storage (`/mnt/data`, `/mnt/projects`), because the service reads the slides and writes the masks itself.
    -   Create `configs/data/<dataset>.yaml` from [`configs/data/template.yaml`](configs/data/template.yaml). Keep its `# @package dataset` line.
    -   Load the slide paths in `preprocessing/qc.py`.
2.  **Run** from inside the cluster:
    ```bash
    uv run -m preprocessing.qc +data=<dataset>
    ```
    or submit it as a job with [`scripts/run_qc.py`](scripts/run_qc.py).

**Outputs** are saved to `output_path` (`<project_path>/qc_masks/<dataset name>` by default) and logged to MLflow:

-   artifact masks, in one directory per check,
-   `qc_metrics.csv` with the artifact coverage of each slide,
-   `report.html` with links to the slides and their masks in xOpat,
-   `qc_errors.log`, only if some slides or the report failed.

The report links to the masks in `output_path`, so do not move or delete them. To keep the masks only there and not upload them to MLflow, set `log_masks=false`.

**Options:** pass `config=SlideCheckConfig(...)` (from `rationai.types`) to `check_slides`, e.g., with `wb_correction=True` for slides with a darker background, or `tissue_mask_dir` to reuse existing tissue masks. See [all parameters](https://quality-control-rationai-digital-pathology-quali-82f7255ed88b44.gitlab-pages.ics.muni.cz/feature-deployment/interactions/processing_wsis/generating_masks/).

**Limits:** slide file names (without the extension) must be unique within a run, because the masks are named after them. Keep the default concurrency of 4 requests, as the service is shared.


## Linting, Formatting and Type Checking:

```bash
uvx ruff check  # Check and fix linting issues
uvx ruff format # Format code
uv run mypy .     # Run mypy
```
