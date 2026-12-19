"""Fun and social features: polls, dice, quotes, help, and replies to mentions."""

from __future__ import annotations

import contextlib
import datetime
import logging
import os
import random
import re

import discord
from discord import app_commands
from discord.ext import commands

from data import settings
from data.quotes import QUOTES

log = logging.getLogger("bot.fun")

DICE_RE = re.compile(r"^\s*(\d*)\s*[dD]\s*(\d+)\s*(?:([+-])\s*(\d+))?\s*$")
MAX_DICE = 20
MAX_SIDES = 1000
MAX_MODIFIER = 1000

BLURPLE = discord.Color.from_rgb(88, 101, 242)

GREETINGS = {"hi", "hello", "hey", "yo", "hiya", "howdy", "sup"}
THANKS = {"thanks", "thank", "thx", "ty"}

# Conversational replies for each BOT_TONE. {mention} is replaced with the sender's mention.
TONE_LINES: dict[str, dict[str, str]] = {
    "sassy": {
        "greet": "Hey {mention}. Fine, I'm happy to see you. Try `roll d20` or `quote`.",
        "thanks": "Yeah, yeah, you're welcome, {mention}. Don't make it weird.",
        "ping": "Pong. 🏓 Was that really necessary?",
        "fallback": "I heard that, {mention}, and I have opinions. Try `roll d20`, `quote`, or `help`.",
    },
    "casual": {
        "greet": "Hey {mention}! 👋 Want to play? Try `roll d20` or `quote`, or use `/help`.",
        "thanks": "You're welcome, {mention}! 😊",
        "ping": "Pong! 🏓",
        "fallback": "I heard you, {mention}! Try `roll d20`, `quote`, or `help`. Use `/help` to see all commands.",
    },
    "professional": {
        "greet": "Good day, {mention}. You can use `roll d20`, `quote`, or `/help`.",
        "thanks": "You are welcome, {mention}.",
        "ping": "Pong. The connection works as expected.",
        "fallback": "Thank you for your message, {mention}. Use `roll d20`, `quote`, or `help` for the list of commands.",
    },
    "nerdy": {
        "greet": "Salutations, {mention}! Cast `roll d20` or fetch a `quote`. `/help` lists all commands.",
        "thanks": "Your gratitude is logged, {mention}. May all your rolls be natural 20s.",
        "ping": "Pong! Latency is within acceptable parameters. 🏓",
        "fallback": "Input received, {mention}, but no handler matched. Try `roll d20`, `quote`, or `help`.",
    },
    "dorky": {
        "greet": "Hiiii {mention}! 🤓 Wanna play? Try `roll d20` or `quote`!",
        "thanks": "Aww, you're welcome, {mention}! *happy dance*",
        "ping": "Pong! 🏓 Hehe, that tickles.",
        "fallback": "Oops, I don't know that one, {mention}! Try `roll d20`, `quote`, or `help`. Hehe.",
    },
}
def get_tone() -> str:
    for value in (settings.saved("tone"), os.getenv("BOT_TONE", "")):
        tone = value.strip().casefold()
        if tone in TONE_LINES:
            return tone
        if tone:
            log.warning("Unknown tone %r. Using %s. Choose: %s.", tone, settings.DEFAULT_TONE, ", ".join(TONE_LINES))
    return settings.DEFAULT_TONE


HELP_TEXT = (
    "**Things I can do**\n"
    "`/poll` — make a poll with up to 5 options\n"
    "`/giveaway` — start a giveaway (needs Manage Server)\n"
    "`/roll` — roll dice, like `d20` or `2d6+1`\n"
    "`/quote` — get a random quote\n"
    "`/help` — show this message\n"
    "`/settings` — change my name, picture, or tone (needs Administrator)\n\n"
    "You can also mention me: try `roll d20`, `quote`, or `help`, or just say hi. I answer DMs too."
)


def random_quote() -> tuple[str, str]:
    return random.choice(QUOTES)


def format_quote(text: str, author: str) -> str:
    return f'💬 *"{text}"*\n— **{author}**'


def roll_dice(notation: str) -> str:
    """Roll dice in NdS+N notation and return a short text result."""
    match = DICE_RE.match(notation)
    if not match:
        raise ValueError("Use dice like `d20`, `2d6` or `1d20+3`.")
    count = int(match.group(1) or 1)
    sides = int(match.group(2))
    sign = match.group(3)
    modifier = int(match.group(4) or 0) * (-1 if sign == "-" else 1)
    if not 1 <= count <= MAX_DICE:
        raise ValueError(f"Roll between 1 and {MAX_DICE} dice.")
    if not 2 <= sides <= MAX_SIDES:
        raise ValueError(f"Dice need between 2 and {MAX_SIDES} sides.")
    if abs(modifier) > MAX_MODIFIER:
        raise ValueError(f"The bonus or penalty must be between -{MAX_MODIFIER} and +{MAX_MODIFIER}.")

    rolls = [random.randint(1, sides) for _ in range(count)]
    total = sum(rolls) + modifier
    label = f"{count}d{sides}"
    if modifier:
        label += f"{modifier:+d}"

    if count == 1 and not modifier:
        return f"🎲 **{label}** → **{total}**"

    details = ", ".join(str(roll) for roll in rolls)
    math = f"[{details}]"
    if modifier > 0:
        math += f" + {modifier}"
    elif modifier < 0:
        math += f" - {abs(modifier)}"
    return f"🎲 **{label}** → {math} = **{total}**"


class Fun(commands.Cog):
    """Polls, dice rolls, quotes, help, and chat replies when the bot is mentioned."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.tone = get_tone()

    @app_commands.command(name="roll", description="Roll dice, like d20, 2d6 or 1d20+3.")
    @app_commands.describe(dice="Dice in NdS form, with an optional +N or -N bonus (default: 1d6)")
    async def roll(self, interaction: discord.Interaction, dice: str = "1d6") -> None:
        try:
            result = roll_dice(dice)
        except ValueError as error:
            await interaction.response.send_message(f"⚠️ {error}", ephemeral=True)
            return
        await interaction.response.send_message(result)

    @app_commands.command(name="quote", description="Post a random quote.")
    async def quote(self, interaction: discord.Interaction) -> None:
        text, author = random_quote()
        embed = discord.Embed(description=f'*"{text}"*', color=BLURPLE)
        embed.set_footer(text=f"— {author}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="poll", description="Create a poll that members vote on inside Discord.")
    @app_commands.describe(
        question="The question to ask (up to 300 characters)",
        option1="First answer (up to 55 characters)",
        option2="Second answer (up to 55 characters)",
        option3="Third answer (optional)",
        option4="Fourth answer (optional)",
        option5="Fifth answer (optional)",
        hours="How long the poll stays open, in hours (default: 24)",
        multiple="Allow voting for more than one answer",
    )
    async def poll(
        self,
        interaction: discord.Interaction,
        question: app_commands.Range[str, 1, 300],
        option1: app_commands.Range[str, 1, 55],
        option2: app_commands.Range[str, 1, 55],
        option3: app_commands.Range[str, 1, 55] | None = None,
        option4: app_commands.Range[str, 1, 55] | None = None,
        option5: app_commands.Range[str, 1, 55] | None = None,
        hours: app_commands.Range[int, 1, 768] = 24,
        multiple: bool = False,
    ) -> None:
        answers: list[str] = []
        for option in (option1, option2, option3, option4, option5):
            if option is None:
                continue
            text = option.strip()
            if not text:
                continue
            if any(existing.casefold() == text.casefold() for existing in answers):
                await interaction.response.send_message(
                    f"⚠️ The option “{text}” is listed twice. Make every option different.",
                    ephemeral=True,
                )
                return
            answers.append(text)

        poll = discord.Poll(
            question=question.strip(),
            duration=datetime.timedelta(hours=hours),
            multiple=multiple,
        )
        for answer in answers:
            poll.add_answer(text=answer)

        try:
            await interaction.response.send_message(poll=poll)
        except discord.HTTPException:
            log.exception("Could not post poll")
            with contextlib.suppress(discord.HTTPException):
                await interaction.followup.send(
                    "⚠️ I could not post the poll. Check that I can send messages and polls in this channel.",
                    ephemeral=True,
                )

    @app_commands.command(name="help", description="Show what this bot can do.")
    async def help_command(self, interaction: discord.Interaction) -> None:
        embed = discord.Embed(
            title=self.bot.user.display_name if self.bot.user else settings.DEFAULT_NAME,
            description="Polls, giveaways, dice and quotes for your server.",
            color=BLURPLE,
        )
        embed.add_field(name="/poll", value="Make a poll with up to 5 options. Choose how long it stays open.", inline=False)
        embed.add_field(
            name="/giveaway",
            value="Start a 🎉 reaction giveaway. Needs the **Manage Server** permission.",
            inline=False,
        )
        embed.add_field(name="/roll", value="Roll dice, like `d20`, `2d6` or `1d20+3`.", inline=False)
        embed.add_field(name="/quote", value="Get a random quote.", inline=False)
        embed.add_field(
            name="/settings",
            value="Change the bot's name, profile picture, or tone. Needs the **Administrator** permission.",
            inline=False,
        )
        embed.add_field(
            name="Mention me",
            value="Mention me with `roll d20`, `quote`, or `help`, or just say hi. I also answer direct messages.",
            inline=False,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    def reply_for(self, text: str, author: discord.abc.User) -> str:
        """Pick a reply for a message that mentions the bot or was sent in a DM."""
        cleaned = text.strip()
        lowered = cleaned.casefold()
        words = lowered.split()
        parts = cleaned.split(maxsplit=1)
        first = words[0].strip("!?.,") if words else ""
        rest = parts[1].strip() if len(parts) > 1 else ""
        lines = TONE_LINES[self.tone]
        mention = author.mention

        if not words or first in GREETINGS or lowered.startswith(("how are you", "what's up", "whats up")):
            return lines["greet"].format(mention=mention)
        if first in THANKS:
            return lines["thanks"].format(mention=mention)
        if first == "ping":
            return lines["ping"].format(mention=mention)
        if first in {"help", "commands", "command", "?"}:
            return HELP_TEXT
        if first in {"roll", "dice"}:
            target = rest or "1d6"
            try:
                return roll_dice(target)
            except ValueError as error:
                return f"⚠️ {error}"
        if first in {"quote", "quotes"}:
            return format_quote(*random_quote())
        return lines["fallback"].format(mention=mention)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        me = self.bot.user
        if me is None or message.author.bot or message.author.id == me.id:
            return

        is_dm = message.guild is None
        mentioned = any(user.id == me.id for user in message.mentions)
        if not is_dm and not mentioned:
            return

        text = message.content.replace(f"<@{me.id}>", " ").replace(f"<@!{me.id}>", " ")
        reply = self.reply_for(text, message.author)
        try:
            await message.reply(reply, mention_author=False)
        except discord.HTTPException:
            log.exception("Could not reply to %s", message.author)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
