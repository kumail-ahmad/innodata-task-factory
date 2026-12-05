import pytest
import click
from click.exceptions import UsageError

def test_mutually_exclusive_options_none_provided():
    @click.command()
    @click.option("--foo", mutually_exclusive=["--bar"])
    @click.option("--bar")
    def cli(foo, bar):
        pass

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0

def test_mutually_exclusive_options_both_provided():
    @click.command()
    @click.option("--foo", mutually_exclusive=["bar"])
    @click.option("--bar", "bar")
    def cli(foo, bar):
        pass

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["--foo", "val1", "--bar", "val2"], standalone_mode=False)
    assert isinstance(result.exception, UsageError)
    assert "mutually exclusive" in str(result.exception)

def test_mutually_exclusive_options_single_provided():
    @click.command()
    @click.option("--foo", mutually_exclusive=["--bar"])
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"foo={foo} bar={bar}")

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["--foo", "test"])
    assert result.exit_code == 0
    assert "foo=test bar=None" in result.output

def test_mutually_exclusive_with_defaults():
    @click.command()
    @click.option("--foo", default="default_foo", mutually_exclusive=["--bar"])
    @click.option("--bar", default="default_bar")
    def cli(foo, bar):
        pass

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0
