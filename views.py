import calendar
import discord
import db
import embeds

from datetime import datetime
from config import TH_timezone

MINUTES = (0, 15, 30, 45)

def next_months(count=12):
    now = datetime.now(TH_timezone)
    year, month = now.year, now.month
    months = []

    for _ in range(count):
        months.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1
    return months

class CalendarView(discord.ui.View):
    def __init__(self, owner_id, topic, description):
        super().__init__(timeout=300)
        self.owner_id = owner_id
        self.topic = topic
        self.description = description

        now = datetime.now(TH_timezone)
        self.year = now.year
        self.month = now.month
        self.days = set()
        self.hour = 9
        self.minute = 0

        self.build()

    # --------------------------------------------------
    def summary(self):
        return embeds._calendar_picker(
            self.topic, self.year, self.month, sorted(self.days), self.hour, self.minute
        )

    def build(self):
        self.clear_items()

        month_select = discord.ui.Select(custom_id="month", placeholder="Month", row=0)
        for y, m in next_months():
            month_select.add_option(
                label=datetime(y, m, 1).strftime("%B %Y"),
                value=f"{y}-{m}",
                default=(y, m) == (self.year, self.month),
            )
        month_select.callback = self.on_month
        self.add_item(month_select)

        # Row1: day 1-16
        first = discord.ui.Select(
            custom_id="days1", placeholder="Days 1-16",
            min_values=0, max_values=16, row=1
        )
        for d in range(1, 17):
            first.add_option(label=str(d), value=str(d), default=d in self.days)
        first.callback = self.on_days
        self.add_item(first)

        # Row2: day 17-31
        second = discord.ui.Select(
            custom_id="days2", placeholder="Days 17-31",
            min_values=0, max_values=15, row=2
        )
        for d in range(17, 32):
            second.add_option(label=str(d), value=str(d), default=d in self.days)
        second.callback = self.on_days
        self.add_item(second)

        # Row3: hour
        hour_select = discord.ui.Select(
            custom_id="hour", placeholder="Hour", row=3
        )
        for h in range(24):
            hour_select.add_option(label=f"{h:02d}:xx", value=str(h), default=h == self.hour)
        hour_select.callback = self.on_hour
        self.add_item(hour_select)

        # Row4: minute + confirm
        for m in MINUTES:
            style = discord.ButtonStyle.success if m == self.minute else discord.ButtonStyle.secondary
            button = discord.ui.Button(label=f":{m:02d}", custom_id=f"minute:{m}", style=style, row=4)
            button.callback = self.on_minute
            self.add_item(button)

        confirm = discord.ui.Button(
            label="Confirm", emoji="✅", custom_id="confirm",
            style=discord.ButtonStyle.primary, row=4,
        )
        confirm.callback = self.on_confirm
        self.add_item(confirm)

    async def update_message(self, interaction):
        self.build()
        await interaction.response.edit_message(embed=self.summary(), view=self)

    # ---------------------------------------------

    async def interaction_check(self, interaction):
        return interaction.user.id == self.owner_id

    async def on_month(self, interaction):
        year, month = interaction.data["values"][0].split("-")
        self.year, self.month = int(year), int(month)
        await self.update_message(interaction)

    async def on_days(self, interaction):
        picked = {int(v) for v in interaction.data["values"]}
        if interaction.data["custom_id"] == "days1":
            keep = {d for d in self.days if d >= 17}
        else:
            keep = {d for d in self.days if d <= 16}
        self.days = keep | picked
        await self.update_message(interaction)

    async def on_hour(self, interaction):
        self.hour = int(interaction.data["values"][0])
        await self.update_message(interaction)

    async def on_minute(self, interaction):
        self.minute = int(interaction.data["custom_id"].split(":")[1])
        await self.update_message(interaction)

    async def on_confirm(self, interaction):
        if not self.days:
            await interaction.response.send_message("Pick at least one day", ephemeral=True)
            return

        now = datetime.now(TH_timezone)
        last_day = calendar.monthrange(self.year, self.month)[1]
        created = []
        skipped = []

        for d in sorted(self.days):
            if d > last_day:
                skipped.append(d)
                continue
            when = datetime(self.year, self.month, d, self.hour, self.minute, tzinfo=TH_timezone)
            if when <= now:
                skipped.append(d)
                continue
            ts = int(when.timestamp())
            rid = db.add_reminder(
                self.owner_id, interaction.channel_id,
                self.topic, self.description, ts, None, None,
            )
            created.append((rid, ts))

        self.stop()
        await interaction.response.edit_message(
            embed=embeds._calendar_done(self.topic, created, skipped), view=None,
        )
    