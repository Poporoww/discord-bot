import discord
from datetime import datetime

COLOR_ALERT = 0xF5A623
COLOR_OK = 0x57F287
COLOR_LIST = 0x5865F2
COLOR_PICK = 0xEB459E


def repeat_label(unit, every):
    if every == 1:
        return f"every {unit[:-1]}"
    else:
        return f"every {every} {unit}"

def _add_reminder(rid, topic, description, ts, repeat, every):
    embed = discord.Embed(title="✅ Reminder Set", color=COLOR_OK)
    embed.add_field(name="📑 Topic", value=topic, inline=False)

    if description:
        embed.add_field(name="Detail", value=description, inline=False)

    embed.add_field(name="📅 Time", value=f"<t:{ts}:F>\n<t:{ts}:R>", inline=True)

    if repeat:
        embed.add_field(name="🔁", value=repeat_label(repeat, every), inline=True)

    embed.set_footer(text=f"Memo #{rid} - `/list` to see all")
    return embed

def _alert(rid, topic, description, remind_at, repeat, every):
    embed = discord.Embed(
        title=f"⏰ {topic}",
        description=description,
        color=COLOR_ALERT,
    )
    
    embed.add_field(name="📅 Time", value=f"<t:{remind_at}:F>", inline=True)
    if repeat:
        embed.add_field(name="🔁", value=repeat_label(repeat, every or 1), inline=True)
    embed.set_footer(text=f"Memo #{rid}")

    return embed

def _list(rows):
    embed = discord.Embed(title="📌 My memos", color=COLOR_LIST)
    
    for rid, topic, description, remind_at, repeat, every in rows[:25]:
        value = f"<t:{remind_at}:f> - <t:{remind_at}:R>"
        if repeat:
            value += f"\n🔁 {repeat_label(repeat, every or 1)}"
        if description:
            value += f"\n{description[:100]}"
    embed.add_field(name=f"#{rid} - {topic}", value=value, inline=False)

    footer = f"{len(rows)} memos"
    if len(rows) > 25:
        footer += " - showing first 25"
    embed.set_footer(text=footer)

    return embed

def _calendar_picker(topic, year, month, days, hour, minute):
    month_name = datetime(year, month, 1).strftime("%B %Y")
    days_text = ", ".join(str(d) for d in days) or "--"

    embed = discord.Embed(title=f"📅 {topic}", color=COLOR_PICK)
    embed.add_field(name="Month", value=month_name, inline=True)
    embed.add_field(name="Time", value=f"{hour:02d}:{minute:02d}", inline=True)
    embed.add_field(name="Days", value=days_text, inline=False)
    embed.set_footer(text="Pick days, then press ✅ Confirm")

    return embed

def _calendar_done(topic, created, skipped):
    embed = discord.Embed(title=f"✅ {topic}", color=COLOR_OK)
    if created:
        embed.description = "\n".join(f"`#{rid}` <t:{ts}:F>" for rid, ts, in created)
    if skipped:
        embed.add_field(
            name="⚠️ Skipped",
            value=", ".join(str(d) for d in skipped),
            inline=False
        )    
    return embed