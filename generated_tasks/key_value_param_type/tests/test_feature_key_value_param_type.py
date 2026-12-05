from __future__ import annotations

import click
from click.types import KeyValue


def test_key_value_basic():
    kv_type = KeyValue()
    assert kv_type("foo=bar") == {"foo": "bar"}
    assert kv_type("a=1,b=2") == {"a": "1", "b": "2"}


def test_key_value_type_coercion():
    kv_type = KeyValue(key_type=str, value_type=int, separator=":")
    assert kv_type("age:30,count:5") == {"age": 30, "count": 5}


def test_key_value_extra_separator_in_value():
    # Values containing the assignment separator character (e.g. key=val=ue)
    kv_type = KeyValue(separator="=")
    assert kv_type("url=http://example.com?foo=bar") == {"url": "http://example.com?foo=bar"}


def test_key_value_malformed_input():
    kv_type = KeyValue()
    with pytest_bad_parameter():
        kv_type("missingseparator")

    with pytest_bad_parameter():
        kv_type("=value")

    with pytest_bad_parameter():
        kv_type("")


def test_key_value_click_integration():
    @click.command()
    @click.option("--config", type=KeyValue(key_type=str, value_type=int))
    def cli(config):
        click.echo(f"Config: {config}")

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["--config", "timeout=60,retries=3"])
    assert result.exit_code == 0
    assert "Config: {'timeout': 60, 'retries': 3}" in result.output


def pytest_bad_parameter():
    import pytest
    return pytest.raises(click.BadParameter)
