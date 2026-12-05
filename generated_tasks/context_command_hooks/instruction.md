# Context Invocation Lifecycle Hooks

Implement lifecycle hook registration and execution for `Context` and `Command` in Click, enabling pre-invocation and post-invocation middleware execution.

## Requirements

1. **Context Methods**:
   - `Context.add_pre_invoke(self, callback: t.Callable[..., t.Any]) -> None`: Register a pre-invocation hook callback on the context instance.
   - `Context.add_post_invoke(self, callback: t.Callable[..., t.Any]) -> None`: Register a post-invocation hook callback on the context instance.

2. **Command Methods & Decorators**:
   - `Command.pre_invoke(self, callback: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]`: Decorator/method to register a pre-invoke hook on the command. When used as a decorator, it registers the function and returns it.
   - `Command.post_invoke(self, callback: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]`: Decorator/method to register a post-invoke hook on the command. When used as a decorator, it registers the function and returns it.

3. **Hook Execution Order & Lifecycle**:
   - **Pre-invoke hooks**: Executed before the main command callback runs using `ctx.invoke(hook)`. Pre-invoke hooks registered on both the command and the context execute properly.
   - **Post-invoke hooks**: Executed after the command callback completes successfully.
   - **Hierarchy & Subcommand Propagation**: Hooks registered on parent commands or groups properly execute across subcommand invocations within Group hierarchies.

4. **Edge Cases**:
   - A pre-invoke hook raising an `Abort`, `ClickException`, or `UsageError` should cleanly bypass command execution and post-invoke hooks.
   - Multiple hooks registered in varying orders across decorators and imperative setup.
