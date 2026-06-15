import click


@click.group(short_help="ngsild CLI.")
def ngsild():
    """ngsild CLI.
    """
    pass


@ngsild.command()
@click.argument("name", default="ngsild")
def command(name):
    """Docs.
    """
    click.echo("Hello, {name}!".format(name=name))


def get_commands():
    return [ngsild]
