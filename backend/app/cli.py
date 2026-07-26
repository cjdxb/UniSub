"""Command-line interface commands for administrative tasks.

These commands are intended to be run by the administrator during deployment,
e.g. to perform the one-time system initialization instead of doing it from a
web page.
"""
import re

import click

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,32}$")
MIN_PASSWORD_LENGTH = 8


def register_cli(app):
    """Register custom CLI commands on the Flask app."""

    @app.cli.command("init-admin", help="初始化系统并创建管理员账户。")
    @click.option(
        "--username",
        prompt="管理员用户名",
        help="管理员用户名（3-32 个字符，仅字母、数字、下划线）。",
    )
    @click.option(
        "--password",
        prompt="管理员密码",
        hide_input=True,
        confirmation_prompt="再次输入密码",
        help="管理员密码（至少 8 个字符）。",
    )
    def init_admin(username: str, password: str):
        """Perform first-time system initialization and create the admin user."""
        # Import here so the database session is already configured by create_app.
        from app.services.setup_service import is_initialized, initialize_system

        username = (username or "").strip()
        if not USERNAME_PATTERN.match(username):
            raise click.ClickException(
                "用户名必须为 3-32 个字符，且仅包含字母、数字、下划线。"
            )
        if len(password) < MIN_PASSWORD_LENGTH:
            raise click.ClickException(
                f"密码至少需要 {MIN_PASSWORD_LENGTH} 个字符。"
            )

        if is_initialized():
            raise click.ClickException("系统已初始化，已存在可用的管理员账户。")

        admin = initialize_system(username, password)
        click.echo(
            f"系统初始化完成，已创建管理员账户：{admin['username']} (id={admin['id']})"
        )

    @app.cli.command("setup-status", help="查看系统是否已初始化。")
    def setup_status():
        """Report whether the system has been initialized."""
        from app.services.setup_service import is_initialized

        if is_initialized():
            click.echo("系统已初始化。")
        else:
            click.echo(
                "系统尚未初始化，请运行 "
                "`uv run flask --app run init-admin` 完成初始化。"
            )

    @app.cli.command(
        "install-missing-seeds",
        help="为旧部署补装数据库中缺失的系统规则和输出模板。",
    )
    def install_missing_seeds():
        """Explicitly install missing seed records without overwriting DB data."""
        from app.services.setup_service import install_missing_seed_data

        if install_missing_seed_data():
            click.echo("已补装缺失的系统种子数据。")
        else:
            click.echo("数据库中的系统规则和输出模板均已存在，未做修改。")
