"""Admin settings: /settings changes the bot's name, avatar, and tone from Discord."""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.fun import BLURPLE, TONE_LINES
from data import settings

log = logging.getLogger("bot.settings")


class Settings(commands.Cog):
    """Change the bot's name, avatar, and tone. Only server admins can use it."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="settings", description="Change the bot's name, avatar, or tone. Needs Administrator.")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.choices(tone=[app_commands.Choice(name=tone.capitalize(), value=tone) for tone in TONE_LINES])
    @app_commands.describe(
        name="New bot name (2 to 32 characters)",
        avatar="New profile picture (PNG, JPG, GIF, or WebP, up to 10 MB)",
        tone="How the bot talks in replies to mentions and direct messages",
    )
    async def settings_command(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 2, 32] | None = None,
        avatar: discord.Attachment | None = None,
        tone: str | None = None,
    ) -> None:
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("⚠️ Only server admins can change the bot settings.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)

        fun = self.bot.get_cog("Fun")
        changed: list[str] = []
        failed: list[str] = []

        if name is not None:
            await self._set_name(name.strip(), changed, failed)
        if avatar is not None:
            await self._set_avatar(avatar, changed, failed)
        if tone is not None:
            if tone not in TONE_LINES:
                failed.append("Pick a tone from the list.")
            elif settings.save(tone=tone):
                if fun is not None:
                    fun.tone = tone
                changed.append(f"Tone set to **{tone}**.")
            else:
                failed.append("I could not save the tone for the next restart.")

        embed = discord.Embed(
            title="Settings",
            description="\n".join(changed + [f"⚠️ {line}" for line in failed])
            or "Pick `name`, `avatar`, or `tone` to change.",
            color=BLURPLE,
        )
        embed.add_field(name="Name", value=settings.bot_name())
        embed.add_field(name="Tone", value=fun.tone if fun is not None else settings.DEFAULT_TONE)
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def _set_name(self, name: str, changed: list[str], failed: list[str]) -> None:
        if not 2 <= len(name) <= 32:
            failed.append("The name must be 2 to 32 characters.")
            return
        if name == settings.bot_name():
            changed.append(f"Name is already **{name}**.")
            return
        try:
            await self.bot.user.edit(username=name)
        except discord.HTTPException:
            log.exception("Could not change the bot name.")
            failed.append("Discord did not accept the new name. Discord allows 2 name changes per hour.")
            return
        if settings.save(name=name):
            changed.append(f"Name changed to **{name}**.")
        else:
            failed.append("The name changed, but I could not save it for the next restart.")

    async def _set_avatar(self, attachment: discord.Attachment, changed: list[str], failed: list[str]) -> None:
        try:
            data = await attachment.read()
        except discord.HTTPException:
            log.exception("Could not download the avatar upload.")
            failed.append("I could not read the uploaded image. Try again.")
            return
        if len(data) > settings.MAX_AVATAR_BYTES:
            failed.append("The avatar image must be 10 MB or smaller.")
            return
        extension = settings.image_extension(data)
        if extension is None:
            failed.append("Upload a PNG, JPG, GIF, or WebP image for the avatar.")
            return
        try:
            await self.bot.user.edit(avatar=data)
        except discord.HTTPException:
            log.exception("Could not change the bot avatar.")
            failed.append("Discord did not accept the new avatar. Try again in a bit.")
            return
        if settings.save_avatar(data, extension):
            changed.append("Avatar changed.")
        else:
            failed.append("The avatar changed, but I could not save it for the next restart.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
