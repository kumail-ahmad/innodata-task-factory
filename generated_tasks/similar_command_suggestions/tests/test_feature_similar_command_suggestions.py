import click
from click.testing import CliRunner
from click.exceptions import NoSuchCommand, NoSuchOption


def test_hidden_command_not_suggested():
    @click.group()
    def cli():
        pass

    @cli.command(hidden=True)
    def secret_command():
        pass

    @cli.command()
    def secure():
        pass

    result = CliRunner().invoke(cli, ["secr"])
    assert result.exit_code == 2
    assert "secret-command" not in result.output
    assert "Did you mean 'secure'?" in result.output


def test_explicit_command_suggestions_api():
    exc = NoSuchCommand("foo", possibilities=["bar", "baz"], suggestions=["bar"])
    assert exc.possibilities == ["bar"]
    msg = exc.format_message()
    assert "Did you mean 'bar'?" in msg


def test_explicit_option_suggestions_api():
    exc = NoSuchOption("--foo", possibilities=["--bar", "--baz"], suggestions=["--baz"])
    assert exc.possibilities == ["--baz"]
    msg = exc.format_message()
    assert "--baz" in msg and "Did you mean" in msg


def test_explicit_empty_suggestions_suppresses_hint():
    exc = NoSuchCommand("comit", possibilities=["commit"], suggestions=[])
    assert exc.possibilities == []
    assert "Did you mean" not in exc.format_message()
