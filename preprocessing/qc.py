import asyncio
import traceback
from pathlib import Path

import hydra
import rationai
from omegaconf import DictConfig
from rationai.mlkit import autolog, with_cli_args
from rationai.mlkit.lightning.loggers import MLFlowLogger
from tqdm.asyncio import tqdm


def log_error(log_path: Path, message: str) -> None:
    with open(log_path, "a") as log_file:
        log_file.write(message)


async def qc_main(output_path: Path, slides: list[str]) -> None:
    error_log = output_path / "qc_errors.log"
    report = output_path / "report.html"
    # Do not mix in outputs of previous runs
    error_log.unlink(missing_ok=True)
    report.unlink(missing_ok=True)

    async with rationai.AsyncClient() as client:
        async for result in tqdm(
            client.qc.check_slides(slides, output_path),
            total=len(slides),
        ):
            if not result.success:
                await asyncio.to_thread(
                    log_error,
                    error_log,
                    f"Failed to process {result.wsi_path}: {result.error}\n",
                )

        try:
            await client.qc.generate_report(
                backgrounds=slides,
                mask_dir=output_path,
                save_location=report,
                compute_metrics=True,
                timeout=3600,
            )
        except Exception as e:
            details = "".join(traceback.format_exception_only(e))
            log_error(error_log, f"Failed to generate the report: {details}")
            raise


@with_cli_args(["+preprocessing=qc"])
@hydra.main(config_path="../configs", config_name="preprocessing", version_base=None)
@autolog
def main(config: DictConfig, logger: MLFlowLogger) -> None:
    output_path = Path(config.output_path)
    output_path.mkdir(exist_ok=True, parents=True)

    slides: list[str] = ...  # Load slide paths

    try:
        asyncio.run(qc_main(output_path, slides))
    finally:
        if config.log_masks:
            logger.log_artifacts(local_dir=output_path.as_posix())
        else:
            # The masks are in subdirectories, the other outputs are not
            for path in output_path.iterdir():
                if path.is_file():
                    logger.log_artifact(path.as_posix())


if __name__ == "__main__":
    main()  # pylint: disable=no-value-for-parameter
