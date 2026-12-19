"""Entry point for A.V.A. Reborn: polls, giveaways, dice rolls and quotes for Discord."""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
from typing import Any

from aiohttp import web
import discord
from discord.ext import commands
from dotenv import load_dotenv

from data import settings

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

EXTENSIONS = ("cogs.fun", "cogs.settings", "cogs.giveaways")


class FunBot(commands.Bot):
    def __init__(self) -> None:
        # Default intents are enough. Discord sends message text when the bot is mentioned or gets a DM.
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
            help_command=None,
        )

    async def setup_hook(self) -> None:
        for extension in EXTENSIONS:
            await self.load_extension(extension)

        guild_id = os.getenv("GUILD_ID", "").strip()
        if guild_id:
            guild = discord.Object(id=int(guild_id))
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            log.info("Synced %d slash commands to server %s. They are ready now.", len(synced), guild_id)
        else:
            synced = await self.tree.sync()
            log.info(
                "Synced %d slash commands for all servers. Discord can take up to 1 hour to show them.",
                len(synced),
            )

    async def on_ready(self) -> None:
        log.info("Logged in as %s (id=%s). In %d server(s).", self.user, self.user.id, len(self.guilds))
        await self.apply_identity()
        await self.change_presence(activity=discord.Game(name="Use /help"))

    async def apply_identity(self) -> None:
        """Set the name and avatar from /settings or env vars, but only when they differ."""
        name = settings.bot_name()

        changes: dict[str, Any] = {}
        if self.user.name != name:
            changes["username"] = name

        avatar = load_avatar(settings.avatar_file() or os.getenv("BOT_AVATAR", "").strip())
        if avatar is not None:
            try:
                current = await self.user.avatar.read() if self.user.avatar else None
            except discord.HTTPException:
                log.warning("Could not read the current bot avatar. Setting the configured one.")
                current = None
            if current != avatar:
                changes["avatar"] = avatar

        if not changes:
            return
        try:
            await self.user.edit(**changes)
            log.info("Updated bot profile: %s.", " and ".join(changes))
        except discord.HTTPException:
            log.exception(
                "Could not update the bot profile. Use a PNG or JPG image under 10 MB. "
                "Discord also limits how often the name and avatar can change."
            )


def load_avatar(value: str) -> bytes | None:
    """Read an avatar image from a file path. Return None when unset, unreadable or too big."""
    if not value:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent / path
    try:
        data = path.read_bytes()
    except OSError:
        log.exception("Could not read BOT_AVATAR %r. Keeping the current avatar.", value)
        return None
    if not data or len(data) > settings.MAX_AVATAR_BYTES:
        log.warning("Avatar %r must be an image up to 10 MB. Keeping the current avatar.", value)
        return None
    return data


async def start_health_server() -> web.AppRunner | None:
    """Serve a small health page when PORT is set. Render needs this to keep the service alive."""
    port = os.getenv("PORT", "").strip()
    if not port:
        return None

    async def health(_request: web.Request) -> web.Response:
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(port))
    await site.start()
    log.info("Health server listening on port %s.", port)
    return runner


async def main() -> None:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise SystemExit("DISCORD_TOKEN is not set. Copy .env.example to .env and add your bot token.")

    guild_id = os.getenv("GUILD_ID", "").strip()
    if guild_id and not guild_id.isdigit():
        raise SystemExit("GUILD_ID must be a server ID number. Leave it empty to use commands in every server.")

    bot = FunBot()
    runner = None
    try:
        runner = await start_health_server()
        await bot.start(token)
    except discord.LoginFailure:
        raise SystemExit("Discord rejected the bot token. Copy the token again from the Developer Portal.") from None
    finally:
        if runner is not None:
            await runner.cleanup()
        if not bot.is_closed():
            await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
