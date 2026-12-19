"""Giveaways: /giveaway with 🎉 reaction entry, timed end, and winner drawing."""

from __future__ import annotations

import asyncio
import contextlib
import datetime
import json
import logging
import random
import re
import time
from pathlib import Path
from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger("bot.giveaways")

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "giveaways.json"
EMOJI = "🎉"
GOLD = discord.Color.from_rgb(255, 193, 7)

DURATION_RE = re.compile(r"^(\d+)\s*([smhd])$", re.IGNORECASE)
UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
MIN_SECONDS = 10
MAX_SECONDS = 30 * 86400


def parse_duration(text: str) -> int:
    """Turn text like '30m', '2h' or '3d' into seconds."""
    match = DURATION_RE.match(text.strip())
    if not match:
        raise ValueError("Use a number and a unit, like `30m`, `2h` or `3d`.")
    amount, unit = match.groups()
    seconds = int(amount) * UNIT_SECONDS[unit.lower()]
    if seconds < MIN_SECONDS or seconds > MAX_SECONDS:
        raise ValueError("Use a time between 10 seconds and 30 days.")
    return seconds


class Giveaways(commands.Cog):
    """Timed giveaways that pick winners from the users who reacted with 🎉."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.giveaways: dict[int, dict[str, Any]] = {}
        self.tasks: dict[int, asyncio.Task[None]] = {}

    async def cog_load(self) -> None:
        self._load()
        for giveaway in list(self.giveaways.values()):
            self._schedule(giveaway)

    async def cog_unload(self) -> None:
        for task in self.tasks.values():
            task.cancel()
        self.tasks.clear()

    def _load(self) -> None:
        if not DATA_FILE.exists():
            return
        try:
            raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            loaded: dict[int, dict[str, Any]] = {}
            for item in raw:
                message_id = int(item["message_id"])
                loaded[message_id] = {
                    "message_id": message_id,
                    "channel_id": int(item["channel_id"]),
                    "guild_id": int(item.get("guild_id", 0)),
                    "prize": str(item["prize"]),
                    "winners": int(item["winners"]),
                    "end_time": float(item["end_time"]),
                    "host_id": int(item.get("host_id", 0)),
                }
            self.giveaways = loaded
        except (OSError, ValueError, KeyError, TypeError):
            log.exception("Could not read %s. Starting with no active giveaways.", DATA_FILE)
            self.giveaways = {}

    def _save(self) -> None:
        try:
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            temp = DATA_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps(list(self.giveaways.values()), indent=2), encoding="utf-8")
            temp.replace(DATA_FILE)
        except OSError:
            log.exception("Could not save giveaways to %s.", DATA_FILE)

    def _schedule(self, giveaway: dict[str, Any]) -> None:
        message_id = giveaway["message_id"]
        old = self.tasks.get(message_id)
        if old is not None and not old.done():
            old.cancel()
        self.tasks[message_id] = asyncio.create_task(self._run(giveaway))

    async def _run(self, giveaway: dict[str, Any]) -> None:
        message_id = giveaway["message_id"]
        delay = max(0.0, giveaway["end_time"] - time.time())
        try:
            await asyncio.sleep(delay)
            await self._finish(giveaway)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Giveaway %s failed.", message_id)
        finally:
            self.tasks.pop(message_id, None)

    async def _finish(self, giveaway: dict[str, Any]) -> None:
        message_id = giveaway["message_id"]
        self.giveaways.pop(message_id, None)
        self._save()

        channel = self.bot.get_channel(giveaway["channel_id"])
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(giveaway["channel_id"])
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                log.warning("Giveaway %s: channel %s is not available.", message_id, giveaway["channel_id"])
                return

        try:
            message = await channel.fetch_message(message_id)
        except discord.NotFound:
            log.info("Giveaway %s: message was deleted, so no winner was drawn.", message_id)
            return
        except discord.HTTPException:
            log.exception("Giveaway %s: could not fetch the giveaway message.", message_id)
            return

        reaction = discord.utils.get(message.reactions, emoji=EMOJI)
        entrants: list[discord.User | discord.Member] = []
        if reaction is not None:
            async for user in reaction.users():
                if not user.bot:
                    entrants.append(user)

        winners = random.sample(entrants, k=min(giveaway["winners"], len(entrants)))
        prize = giveaway["prize"]
        if winners:
            mentions = ", ".join(user.mention for user in winners)
            text = f"🎉 Giveaway ended! {mentions} won **{prize}**! Congratulations!"
        else:
            text = f"🎉 Giveaway ended for **{prize}**, but nobody entered."

        try:
            await message.reply(text, mention_author=False)
        except discord.HTTPException:
            log.exception("Giveaway %s: could not announce the winners.", message_id)

    @app_commands.command(name="giveaway", description="Start a giveaway. Members enter by reacting with 🎉.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(
        prize="What the winner gets",
        duration="How long it runs, like 30m, 2h or 3d (10 seconds to 30 days)",
        winners="How many winners to pick (1-5, default: 1)",
        details="Optional extra text shown under the prize",
    )
    async def giveaway(
        self,
        interaction: discord.Interaction,
        prize: app_commands.Range[str, 1, 200],
        duration: str,
        winners: app_commands.Range[int, 1, 5] = 1,
        details: app_commands.Range[str, 1, 500] | None = None,
    ) -> None:
        try:
            seconds = parse_duration(duration)
        except ValueError as error:
            await interaction.response.send_message(f"⚠️ {error}", ephemeral=True)
            return

        prize = prize.strip()
        if not prize:
            await interaction.response.send_message("⚠️ Tell me what the prize is.", ephemeral=True)
            return
        description = (details.strip() if details else "") or "React with 🎉 to enter the giveaway!"

        end_time = time.time() + seconds
        ends_unix = int(end_time)
        embed = discord.Embed(
            title=f"🎉 {prize}",
            description=description,
            color=GOLD,
            timestamp=datetime.datetime.fromtimestamp(end_time, tz=datetime.timezone.utc),
        )
        embed.add_field(name="Winners", value=str(winners))
        embed.add_field(name="Ends", value=f"<t:{ends_unix}:f> (<t:{ends_unix}:R>)")
        embed.set_footer(text=f"Hosted by {interaction.user.display_name} • React with 🎉 to enter")

        await interaction.response.send_message(embed=embed)
        message = await interaction.original_response()

        try:
            await message.add_reaction(EMOJI)
        except discord.HTTPException:
            log.exception("Could not add the giveaway reaction")
            with contextlib.suppress(discord.HTTPException):
                await message.delete()
            with contextlib.suppress(discord.HTTPException):
                await interaction.followup.send(
                    "⚠️ I could not add the 🎉 reaction. Give me the **Add Reactions** permission in this channel, then try again.",
                    ephemeral=True,
                )
            return

        giveaway: dict[str, Any] = {
            "message_id": message.id,
            "channel_id": message.channel.id,
            "guild_id": message.guild.id if message.guild else 0,
            "prize": prize,
            "winners": winners,
            "end_time": end_time,
            "host_id": interaction.user.id,
        }
        self.giveaways[message.id] = giveaway
        self._save()
        self._schedule(giveaway)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Giveaways(bot))
