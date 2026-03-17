"""symphony/cli.py"""
import click

from symphony import __version__


@click.group()
@click.version_option(version=__version__)
def main():
    """Symphony-CC — autonomous coding agent orchestrator."""
    pass


@main.command()
def start():
    """Start the Symphony orchestrator."""
    click.echo("Symphony starting... (not implemented)")


@main.command()
def status():
    """Show current orchestrator status."""
    click.echo("Status: not implemented")


@main.command()
def stop():
    """Stop the running orchestrator."""
    click.echo("Stop: not implemented")
