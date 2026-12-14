import os
import discord
import db

from discord import app_commands
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from discord.ext import tasks
from dateutil.relativedelta import relativedelta

# read .env
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
TH_timezone = timezone(timedelta(hours=7))

def next_time(remind_at, unit, every):
    when = datetime.fromtimestamp(remind_at, TH_timezone)
    now = datetime.now(TH_timezone)
    step = relativedelta(**{unit: every})

    while when <= now:
        when += step

    return int(when.timestamp())

def repeat_label(unit, every):
    if every == 1:
        return f"every {unit[:-1]}"
    else:
        return f"every {every} {unit}"

class MemoBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        db.init_db()
        check_reminders.start()
        await self.tree.sync()

bot = MemoBot()

@bot.event
async def on_ready():
    print(f"✅ {bot.user} online")

@bot.tree.command(name="ping", description="check bot running?")
async def ping(interaction: discord.Interaction):
    ms = round(bot.latency * 1000)
    await interaction.response.send_message(f"running {ms} ms")

@bot.tree.command(name="hello", description="say hello! to Memo")
async def hello(interaction: discord.Interaction):
    name = interaction.user.display_name
    await interaction.response.send_message(f"Hello {name}!👋 My name is Memo. Let me help you remember!")

@bot.tree.command(name="remind", description="Set reminder")
@app_commands.describe(
    topic="What's the topic?",
    description="Describe a little bit",
    date="date e.g. 1/1/2026",
    time="time (24 hours) e.g. 06:00",
    repeat="Repeat unit",
    every="Repeat every how many units?"
)
@app_commands.choices(repeat=[
    app_commands.Choice(name="Minutes", value="minutes"),
    app_commands.Choice(name="Hours", value="hours"),
    app_commands.Choice(name="Days", value="days"),
    app_commands.Choice(name="Weeks", value="weeks"),
    app_commands.Choice(name="Months", value="months"),
    app_commands.Choice(name="Years", value="years"),
])
async def remind(
    interaction: discord.Interaction, 
    topic: str, 
    date: str, 
    time: str, 
    description: str | None = None, 
    repeat: app_commands.Choice[str] | None = None,
    every: app_commands.Range[int, 1, 999] = 1,
):

    try:
        when = datetime.strptime(f"{date} {time}", "%d/%m/%Y %H:%M")
    except ValueError:
        await interaction.response.send_message(
            "Incorrect format", ephemeral=True
        )
        return

    if when.year > 2400: 
        when = when.replace(year=when.year - 543)

    when = when.replace(tzinfo=TH_timezone)

    now = datetime.now(TH_timezone)
    if when <= now:
        await interaction.response.send_message("Time is pass", ephemeral=True)
        return

    unit = repeat.value if repeat else None

    ts = int(when.timestamp())

    rid = db.add_reminder(interaction.user.id, interaction.channel_id, topic, description, ts, unit, every if unit else None,)

    await interaction.response.send_message(
        f"`#{rid}` **{topic}** is set at {date} {time},\n you can check it on `/list`"
    )

@bot.tree.command(name="list", description="Show my all memos")
async def list_command(interaction: discord.Interaction):
    rows = db.list_reminders(interaction.user.id)

    if not rows:
        await interaction.response.send_message("No memos yet", ephemeral=True)
        return

    lines = []
    for rid, topic, description, remind_at, repeat, every in rows:
        text = f"`#{rid}` **{topic}** - <t:{remind_at}:f> (<t:{remind_at}:R>)"
        if repeat:
            text += f"\n🔁 {repeat_label(repeat, every)}"
        if description:
            text += f"\n{description}"
        lines.append(text)

    await interaction.response.send_message("\n".join(lines), ephemeral=True)

@bot.tree.command(name="delete", description="Delete a memo")
@app_commands.describe(reminder_id="Reminder id from `/list`")
async def delete_command(interaction: discord.Interaction, reminder_id: int):
    if db.delete_reminder(reminder_id, interaction.user.id):
        await interaction.response.send_message(f"Deleted `#{reminder_id}`", ephemeral=True)
    else:
        await interaction.response.send_message(f"`#{reminder_id}` not found", ephemeral=True)

@tasks.loop(seconds=30)
async def check_reminders():
    now_ts = int(datetime.now(TH_timezone).timestamp())

    for rid, user_id, channel_id, topic, description, remind_at, repeat, every in db.get_due_reminders(now_ts):
        try:
            channel = bot.get_channel(channel_id) or await bot.fetch_channel(channel_id)
            text = f"⏰ <@{user_id}> **{topic}**\n<t:{remind_at}:F>"
            if description:
                text += f"\n{description}"
            await channel.send(text)
            print(f"Sent #{rid}")
        except discord.HTTPException as e:
            print(f"Could not send #{rid}: {e}")

        try:
            if repeat:
                db.update_remind_at(rid, next_time(remind_at, repeat, every or 1))
            else:
                db.remove_reminder(rid)
        except Exception as e:
            print(f"Error Updating #{rid} : {e}")
            db.remove_reminder(rid)

@check_reminders.before_loop
async def before_check():
    await bot.wait_until_ready()

bot.run(TOKEN)

