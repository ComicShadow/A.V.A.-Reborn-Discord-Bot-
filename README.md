# A.V.A. Reborn

A small Discord bot written in Python with [discord.py](https://github.com/Rapptz/discord.py).
It uses only free services: your PC for tests, Render for hosting, and UptimeRobot to keep the free Render service awake.

## What it does

| Command | What it does |
| --- | --- |
| `/poll` | Makes a poll with 2 to 5 answers. Members vote inside Discord. |
| `/giveaway` | Starts a giveaway. Members enter with the 🎉 reaction. The bot picks winners when time is up. Needs the Manage Server permission. |
| `/roll` | Rolls dice, like `d20`, `2d6` or `1d20+3`. |
| `/quote` | Posts a random quote. |
| `/help` | Shows this list (only you can see it). |
| `/settings` | Changes the bot's name, profile picture, or tone. Needs the Administrator permission. |

The bot also answers when someone mentions it in a server: `@A.V.A. Reborn roll d20`, `@A.V.A. Reborn quote`, `@A.V.A. Reborn help`, `@A.V.A. Reborn ping`, or just say hi. It gives the same replies in direct messages. It does not need any privileged intents.

## Add the bot to your server (no coding needed)

A running copy of the bot already exists. You can add it to your own Discord server in a few clicks. You do not need Python, Render, or a bot token.

What you need:
- Your own Discord server, or the **Manage Server** permission in a server you like.
- An invite link for the bot. Ask the bot owner for the link.

Steps:
1. Open the invite link in your browser.
2. If Discord asks, sign in.
3. Pick your server from the list. Click **Continue**.
4. Keep the permissions as they are. They let the bot read channels, send messages, add reactions, and post polls. The bot does not need Administrator.
5. Click **Authorize**.
6. Go back to your server. Type `/help` in any channel and press Enter.
   - If the commands do not show up, wait up to 1 hour and try again. Discord needs time to show new commands.
7. Try `/poll` to make a poll, or `/roll d20` to roll a die.

To remove the bot later: open **Server Settings**, then **Integrations**, find **A.V.A. Reborn**, and click **Manage** then **Kick**.

If you want your own private copy of the bot, with your own name and settings, follow Steps 1 to 4 below. This needs a Discord Developer account and a free Render account.

## Settings

You can change the bot's name, picture, and tone from Discord with `/settings`. Only server admins can use it. Changes apply at once and are saved in `data/settings.json` (the picture is saved as `data/avatar.png`, `.jpg`, `.gif`, or `.webp`). Saved changes win over the values below and stay after a restart.

Set the defaults in `.env` on your PC, or in the **Environment** tab of your Render service. `.env.example` has a copy.

| Setting | Default | What it does |
| --- | --- | --- |
| `BOT_NAME` | `A.V.A. Reborn` | The bot's username. Use 2 to 32 characters. |
| `BOT_AVATAR` | `ava.jpg` | Profile picture. Use a PNG or JPG file in the project folder, up to 10 MB. The project includes `ava.jpg`. Empty keeps the current picture. |
| `BOT_TONE` | `casual` | How the bot talks in replies to mentions and direct messages. Pick `sassy`, `casual`, `professional`, `nerdy`, or `dorky`. |

The bot sets the name and picture when it starts, and only when they differ from the current ones. Discord limits how often a bot can change its profile, so the bot does not send the same change again. To change the app name or icon shown in the Developer Portal, use the **General Information** page. After you change a setting on Render, the service restarts and applies it.

## Privacy

- **What the bot reads:** only messages that mention the bot, direct messages sent to the bot, and the text people type into its commands. The bot does not have the Message Content permission, so Discord does not send it any other messages.
- **What the bot saves:** the bot name, tone, and avatar from `/settings`; the prize text, winner count, end time, host user ID, and channel and message IDs for active giveaways; and the usernames of members who enter a giveaway. It does not save message text and does not keep chat logs.
- **Third parties:** the bot sends no chat data to other services. It has no AI service, no analytics, and no webhooks. Its only traffic is with Discord, plus a small health page that answers `ok` for uptime checks. Saved data stays on the computer that hosts the bot.

## Files

| File | Purpose |
| --- | --- |
| `bot.py` | Starts the bot, loads the commands, and serves the health page for Render. |
| `cogs/fun.py` | `/poll`, `/roll`, `/quote`, `/help`, and replies to mentions. |
| `cogs/settings.py` | `/settings`: change the bot's name, picture, and tone from Discord. |
| `cogs/giveaways.py` | `/giveaway`, timers, winner drawing, and saving active giveaways. |
| `data/settings.py` | Reads and saves the settings changed with `/settings`. |
| `data/quotes.py` | The list of quotes. Add or change quotes here. |
| `ava.jpg` | The default profile picture, used by `BOT_AVATAR`. |
| `render.yaml` | Render setup file. |
| `requirements.txt` | Python packages. |

## Step 1: Create the Discord bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**. Pick a name, like `A.V.A. Reborn`, and upload `ava.jpg` from this project as the icon on the same page.
2. Open **Bot** in the left menu. Click **Reset Token**, confirm, and copy the token. Keep the token secret.
3. Leave **Message Content Intent** and the other privileged intents **off**. The bot does not need them.

## Step 2: Invite the bot to your server

1. Open **OAuth2** in the left menu.
2. Under **OAuth2 URL Generator**, select the scopes `bot` and `applications.commands`.
3. Under **Bot Permissions**, select: View Channels, Send Messages, Embed Links, Add Reactions, Read Message History, Send Polls. It does not need Administrator.
4. Copy the generated URL, open it, pick your server, and approve.

Or use this link and replace `YOUR_CLIENT_ID` with the Application ID from the **General Information** page:

```
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=37091312&scope=bot%20applications.commands
```

## Step 3: Try it on your PC

The project already has a test environment in `.venv`. Commands below use Git Bash on Windows.
(To make the environment again: `python -m venv .venv` and `.venv/Scripts/python -m pip install -r requirements.txt`.)

1. Copy the settings file: `cp .env.example .env`
2. Open `.env` and paste your token after `DISCORD_TOKEN=`. The other settings (`BOT_NAME`, `BOT_AVATAR`, `BOT_TONE`) are in this file too. See Settings above.
   Optional: add your server ID as `GUILD_ID` so slash commands show up at once.
   To get the ID: Discord Settings, Advanced, turn on Developer Mode. Then right-click your server icon and click **Copy Server ID**.
3. Start the bot: `.venv/Scripts/python bot.py`
4. In your server, type `/help`. If you are a server admin, try `/settings`. Press `Ctrl+C` in the terminal to stop the bot.

`GUILD_ID` is for testing in one server. Leave `GUILD_ID` empty to register commands for every server the bot joins. Commands for all servers can take up to 1 hour to appear the first time.

## Step 4: Put the bot online with Render (free)

[Render](https://render.com) runs the bot in the cloud. `render.yaml` lets Render set up the service for you.

1. Put the project on GitHub. Create a new repository at [github.com/new](https://github.com/new) (private is fine, and do not add a README or .gitignore). Then run this in the project folder:
   ```
   git init -b main
   git add .
   git commit -m "Add fun Discord bot"
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
   git push -u origin main
   ```
   The `.gitignore` keeps `.env` and `.venv` out of the repository.
2. Sign in at [dashboard.render.com](https://dashboard.render.com), click **New +**, then **Blueprint**. Connect GitHub and pick your repository, then click **Apply**.
3. Render asks for `DISCORD_TOKEN`. Paste your bot token and click **Deploy Blueprint**.
4. Wait for the deploy to finish. The log shows `Logged in as ...` and `Synced ... slash commands`.
5. Open your service URL in a browser, for example `https://ava-reborn.onrender.com`. It shows `ok`. This is the health page.

If you prefer to make the service by hand: **New +**, **Web Service**, pick the repository, set Runtime to Python, Build Command to `pip install -r requirements.txt`, Start Command to `python bot.py`, Instance Type to Free, and add the environment variable `DISCORD_TOKEN`.

After that, each `git push` to the repository deploys the new code.

## Step 5: Keep the free Render service awake

Free Render web services go to sleep after 15 minutes with no incoming web traffic. A sleeping bot cannot answer Discord. A free uptime check calls the health page every 5 minutes and keeps the bot awake.

1. Create a free account at [UptimeRobot](https://uptimerobot.com).
2. Click **Add New Monitor**. Set Monitor Type to HTTP(s), Friendly Name to `A.V.A. Reborn`, URL to `https://YOUR-SERVICE.onrender.com/health`, and Monitoring Interval to 5 minutes. Click **Create Monitor**.

UptimeRobot's free plan checks every 5 minutes. One service that stays awake all month uses about 744 of Render's 750 free hours per month, so it fits. [cron-job.org](https://cron-job.org) also works: make a job that calls the same URL every 10 minutes.

## Free plan limits to know

- Render free web services have 512 MB of memory and no saved disk. Active giveaways are saved in `data/giveaways.json`. If Render restarts the service, that file is lost and an active giveaway can be lost. Delete the giveaway message to cancel it.
- Settings changed with `/settings` are saved in `data/settings.json` and `data/avatar.*`. On Render's free plan, a restart or deploy that wipes the disk resets them to the environment variables and `ava.jpg`.
- Slash commands without `GUILD_ID` can take up to 1 hour to appear the first time.
- Never share your bot token or commit `.env`. If the token leaks, click **Reset Token** in the Developer Portal and update `DISCORD_TOKEN` on Render.
- The bot uses only the default intents. If you add a feature that reads all messages, you must turn on **Message Content Intent** in the Developer Portal.
- When the bot is in 100 or more servers, Discord requires app verification.
