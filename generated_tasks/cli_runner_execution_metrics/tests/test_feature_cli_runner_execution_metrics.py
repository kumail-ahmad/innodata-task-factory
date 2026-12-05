import time
import click
from click.testing import CliRunner


def test_runner_execution_metrics_success():
    @click.command()
    def cli():
        time.sleep(0.01)
        click.echo("hello")

    runner = CliRunner()
    result = runner.invoke(cli)

    assert result.exit_code == 0
    assert isinstance(result.start_time, float)
    assert isinstance(result.end_time, float)
    assert isinstance(result.duration, float)
    assert result.start_time > 0
    assert result.end_time >= result.start_time
    assert result.duration >= 0.01


def test_runner_execution_metrics_error():
    @click.command()
    def cli():
        raise RuntimeError("fail")

    runner = CliRunner()
    result = runner.invoke(cli, catch_exceptions=True)

    assert result.exit_code == 1
    assert isinstance(result.duration, float)
    assert result.duration >= 0.0
    assert result.end_time >= result.start_time


def test_runner_execution_metrics_usage_error():
    @click.command()
    @click.option("--required-opt", required=True)
    def cli(required_opt):
        pass

    runner = CliRunner()
    result = runner.invoke(cli, [])

    assert result.exit_code != 0
    assert isinstance(result.start_time, float)
    assert isinstance(result.end_time, float)
    assert isinstance(result.duration, float)
    assert result.duration >= 0.0


def test_runner_execution_metrics_fast():
    @click.command()
    def cli():
        pass

    runner = CliRunner()
    result = runner.invoke(cli)

    assert result.exit_code == 0
    assert result.duration >= 0.0
    assert result.end_time >= result.start_time
