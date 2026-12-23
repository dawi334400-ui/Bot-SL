import os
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

DELETE_ROLES = True
DELETE_CHANNELS = True
DELETE_CATEGORIES = True

DELAY_SECONDS = 0.6

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

running_guilds = set()

# ==============================
# سيرفر فحص المنفذ (Render)
# ==============================

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


# ==============================
# حذف القديم
# ==============================

async def delete_old_data(guild: discord.Guild):
    if DELETE_CHANNELS:
        for channel in list(guild.channels):
            if isinstance(channel, discord.CategoryChannel):
                continue
            try:
                await channel.delete(reason="تنظيف قبل إعادة الإنشاء")
                await asyncio.sleep(0.25)
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass

    if DELETE_CATEGORIES:
        for category in list(guild.categories):
            try:
                await category.delete(reason="تنظيف الأقسام القديمة")
                await asyncio.sleep(0.25)
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass

    if DELETE_ROLES:
        bot_member = guild.me
        for role in list(guild.roles):
            if role.is_default() or role.managed:
                continue
            if bot_member is not None and role >= bot_member.top_role:
                continue
            try:
                await role.delete(reason="تنظيف الرتب القديمة")
                await asyncio.sleep(0.25)
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass


# ==============================
# إنشاء بدون حد
# ==============================

async def create_roles_forever(guild: discord.Guild):
    count = 0
    while True:
        try:
            await guild.create_role(
                name=ROLE_NAME,
                permissions=discord.Permissions.none(),
                mentionable=False,
                reason="إنشاء رتب بدون حد"
            )
            count += 1
            if count % 25 == 0:
                print(f"[{guild.name}] تم إنشاء {count} رتبة")
            await asyncio.sleep(DELAY_SECONDS)
        except discord.Forbidden:
            print(f"[{guild.name}] نقص صلاحيات في إنشاء الرتب")
            await asyncio.sleep(5)
        except discord.NotFound:
            return
        except discord.HTTPException as e:
            retry_after = getattr(e, "retry_after", None)
            if e.status == 429:
                await asyncio.sleep(float(retry_after) if retry_after else 5.0)
            else:
                await asyncio.sleep(1.5)


async def create_channels_forever(guild: discord.Guild):
    count = 0
    cat_count = 0
    current_category = None

    while True:
        try:
            if current_category is None or count % 40 == 0:
                current_category = await guild.create_category(
                    name=CATEGORY_NAME,
                    reason="إنشاء قسم جديد"
                )
                cat_count += 1
                await asyncio.sleep(DELAY_SECONDS)

            await guild.create_text_channel(
                name=CHANNEL_NAME,
                category=current_category,
                reason="إنشاء روم بدون حد"
            )
            count += 1
            if count % 25 == 0:
                print(f"[{guild.name}] تم إنشاء {count} روم و {cat_count} قسم")
            await asyncio.sleep(DELAY_SECONDS)
        except discord.Forbidden:
            print(f"[{guild.name}] نقص صلاحيات في إنشاء الرومات/الأقسام")
            await asyncio.sleep(5)
        except discord.NotFound:
            current_category = None
            await asyncio.sleep(1.0)
        except discord.HTTPException as e:
            retry_after = getattr(e, "retry_after", None)
            if e.status == 429:
                await asyncio.sleep(float(retry_after) if retry_after else 5.0)
            else:
                await asyncio.sleep(1.5)


# ==============================
# بدء العمل
# ==============================

async def setup_guild(guild: discord.Guild):
    if guild.id in running_guilds:
        return
    running_guilds.add(guild.id)

    try:
        print(f"بدء التنظيف والإنشاء في: {guild.name}")
        await delete_old_data(guild)

        asyncio.create_task(create_roles_forever(guild))
        asyncio.create_task(create_channels_forever(guild))
    finally:
        pass


@bot.event
async def on_ready():
    print(f"تم تشغيل البوت: {bot.user}")
    for guild in list(bot.guilds):
        asyncio.create_task(setup_guild(guild))


@bot.event
async def on_guild_join(guild: discord.Guild):
    asyncio.create_task(setup_guild(guild))


# ==============================
# تشغيل البوت
# ==============================

if not TOKEN:
    raise RuntimeError("لم يتم العثور على DISCORD_TOKEN في Variables")

start_health_server()
bot.run(TOKEN)
