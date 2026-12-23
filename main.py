import os
import json
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import discord
from discord.ext import commands

# ==============================
# إعدادات البوت
# ==============================

TOKEN = os.getenv("DISCORD_TOKEN")

ROLE_NAME = "اعرف مقامك وحجمك"
CHANNEL_NAME = "اعرف مقامك وحجمك"
CATEGORY_NAME = "اعرف مقامك وحجمك"

ROLES_COUNT = 100
CHANNELS_COUNT = 150
CATEGORIES_COUNT = 15

PROGRESS_FILE = "progress.json"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# ==============================
# سيرفر فحص المنفذ (Render)
# ==============================

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


# ==============================
# حفظ التقدم
# ==============================

def load_progress():
    if not os.path.exists(PROGRESS_FILE):
        return {
            "roles": 0,
            "channels": 0,
            "categories": 0
        }

    with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_progress(progress):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as file:
        json.dump(progress, file, ensure_ascii=False, indent=4)


# ==============================
# إنشاء الرتب
# ==============================

async def create_roles(guild, progress):
    while progress["roles"] < ROLES_COUNT:
        await guild.create_role(
            name=ROLE_NAME,
            permissions=discord.Permissions.none(),
            mentionable=False,
            reason="إنشاء الرتب الجديدة"
        )

        progress["roles"] += 1
        save_progress(progress)


# ==============================
# إنشاء الأقسام
# ==============================

async def create_categories(guild, progress):
    while progress["categories"] < CATEGORIES_COUNT:
        await guild.create_category(
            name=CATEGORY_NAME,
            reason="إنشاء الأقسام الجديدة"
        )

        progress["categories"] += 1
        save_progress(progress)


# ==============================
# إنشاء الرومات
# ==============================

async def create_channels(guild, progress):
    categories = [
        category for category in guild.categories
        if category.name == CATEGORY_NAME
    ]

    if not categories:
        return

    while progress["channels"] < CHANNELS_COUNT:
        category_index = (
            progress["channels"] % len(categories)
        )

        await guild.create_text_channel(
            name=CHANNEL_NAME,
            category=categories[category_index],
            reason="إنشاء الرومات الجديدة"
        )

        progress["channels"] += 1
        save_progress(progress)


# ==============================
# بدء العمل
# ==============================

async def setup_guild(guild):
    progress = load_progress()

    await create_roles(guild, progress)
    await create_categories(guild, progress)
    await create_channels(guild, progress)

    print(f"اكتمل التنفيذ في السيرفر: {guild.name}")


@bot.event
async def on_ready():
    print(f"تم تشغيل البوت: {bot.user}")

    for guild in bot.guilds:
        await setup_guild(guild)


@bot.event
async def on_guild_join(guild):
    await setup_guild(guild)


# ==============================
# تشغيل البوت
# ==============================

if not TOKEN:
    raise RuntimeError(
        "لم يتم العثور على DISCORD_TOKEN في Variables"
    )

start_health_server()
bot.run(TOKEN)
