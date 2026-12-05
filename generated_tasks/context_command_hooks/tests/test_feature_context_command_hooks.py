import pytest
import click

def test_basic_pre_post_hooks():
    executed = []

    @click.command()
    @click.option('--name', default='World')
    @click.pass_context
    def cli(ctx, name):
        executed.append(('main', name))
        return f"Hello {name}"

    @cli.pre_invoke
    @click.pass_context
    def pre_hook(ctx):
        executed.append(('pre', ctx.params.get('name')))
        ctx.params['name'] = 'Click'

    @cli.post_invoke
    @click.pass_context
    def post_hook(ctx, rv):
        executed.append(('post', rv))
        return rv.upper()

    result = cli.main(['--name', 'Alice'], standalone_mode=False)
    assert executed == [('pre', 'Alice'), ('main', 'Click'), ('post', 'Hello Click')]
    assert result == 'HELLO CLICK'


def test_context_imperative_hooks():
    order = []

    @click.command()
    def cli2():
        order.append('main2')

    ctx = click.Context(cli2)
    ctx.add_pre_invoke(lambda: order.append('pre2'))
    ctx.add_post_invoke(lambda rv: order.append('post2'))
    
    with ctx:
        cli2.invoke(ctx)

    assert order == ['pre2', 'main2', 'post2']


def test_pre_invoke_abort_bypass():
    main_run = False

    @click.command()
    def cli():
        nonlocal main_run
        main_run = True

    @cli.pre_invoke
    def fail_pre():
        raise click.Abort()

    @cli.post_invoke
    def post_fail():
        pytest.fail("Post invoke should not run on abort")

    with pytest.raises(click.Abort):
        cli.main([], standalone_mode=False)

    assert not main_run


def test_group_hook_propagation():
    calls = []

    @click.group()
    def cli():
        calls.append('group-main')

    @cli.pre_invoke
    def group_pre():
        calls.append('group-pre')

    @cli.post_invoke
    def group_post(rv):
        calls.append('group-post')

    @cli.command()
    def sub():
        calls.append('sub-main')

    @sub.pre_invoke
    def sub_pre():
        calls.append('sub-pre')

    cli.main(['sub'], standalone_mode=False)

    assert 'group-pre' in calls
    assert 'sub-pre' in calls
    assert 'sub-main' in calls
    assert calls.index('group-pre') < calls.index('sub-pre')
    assert calls.index('sub-pre') < calls.index('sub-main')
