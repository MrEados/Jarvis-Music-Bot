import os
import random
import asyncio
from dotenv import load_dotenv
import discord
from discord.ext import commands
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import yt_dlp
import threading  # 7/24 çalıştırma için gerekli
from flask import Flask  # Web sunucusu için gerekli

# --- 1. GİZLİ ANAHTARLARI YÜKLEME ---
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
SPOTIPY_CLIENT_ID = os.getenv("SPOTIPY_CLIENT_ID")
SPOTIPY_CLIENT_SECRET = os.getenv("SPOTIPY_CLIENT_SECRET")

# --- 2. BOTUN YAPILANDIRILMASI ---
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
bot = commands.Bot(command_prefix='!', intents=intents)

# --- 3. GLOBAL DEĞİŞKENLER ---
user_search_memory = {}

# --- 4. SPOTIFY KİMLİK DOĞRULAMASI ---
try:
    auth_manager = SpotifyClientCredentials(
        client_id=SPOTIPY_CLIENT_ID,
        client_secret=SPOTIPY_CLIENT_SECRET
    )
    spotify = spotipy.Spotify(auth_manager=auth_manager)
    print("✅ Spotify API bağlantısı için yetkilendirme nesnesi oluşturuldu.")
except Exception as e:
    print(f"❌ Spotify Yetkilendirme Hatası: {e}")
    spotify = None

# --- 5. YOUTUBE VE FFmpeg AYARLARI ---
# --- 5. YOUTUBE VE FFmpeg AYARLARI ---
YTDL_OPTIONS = {
    # ... (Diğer ayarlar)
    'quiet': True,
    'no_warnings': True,
    
    # YOUTUBE BOT KISITLAMASI ÇÖZÜMÜ:
    'cookiefile': 'youtube_cookies.txt', # BU SATIRI EKLEYİN!
    
    'default_search': 'auto',
    # ... (Diğer ayarlar)
}
YTDL_OPTIONS = {
    'format': 'bestaudio/best',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'auto',
    'source_address': '0.0.0.0'
}

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn'
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)


class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')
        self.url = data.get('url')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=not stream))

        if 'entries' in data:
            data = data['entries'][0]

        filename = data['url'] if stream else ytdl.prepare_filename(data)

        return cls(discord.FFmpegPCMAudio(filename, **FFMPEG_OPTIONS), data=data)


# --- 6. SPOTIFY ARAMA FONKSİYONU ---
def search_spotify_track(query):
    if not spotify:
        return None
    try:
        results = spotify.search(q=query, type='track', limit=1)
        if results and results['tracks']['items']:
            track = results['tracks']['items'][0]
            track_info = {
                'title': track['name'],
                'artist': track['artists'][0]['name'],
                'url': track['external_urls']['spotify']
            }
            return track_info
        else:
            return None
    except Exception as e:
        print(f"Spotify arama sırasında hata oluştu: {e}")
        return None


# --- 7. RASTGELE KARŞILAMA SÖZLERİ ---
greetings = [
    "Buyurun. Size nasıl yardımcı olabilirim?",
    "Merhaba. Emrinizdeyim.",
    "Dinliyorum. İstediğiniz neydi?",
    "Ne çalmamı istersiniz?",
    "Buradayım. Ne yapmamı istiyorsunuz?"
]


# --- 8. BOT HAZIR OLDUĞUNDA ---
@bot.event
async def on_ready():
    print(f'🥳 Jarvis Hazır! Giriş yapan kullanıcı: {bot.user}')
    await bot.change_presence(activity=discord.Game(name="Müziğiniz İçin Hazır!"))


# --- 9. !JARVİS KOMUTU ---
@bot.command(name='jarvis')
async def jarvis_komutu(ctx, *, arg=None):
    if arg is None:
        return await ctx.send("Lütfen çalmamı istediğiniz şarkının adını **!jarvis <şarkı adı>** formatında yazın.")

    # 1. Bağlanma Mantığı (Sessiz)
    if ctx.voice_client is None:
        if ctx.author.voice:
            await ctx.author.voice.channel.connect()
        else:
            return await ctx.send("Lütfen önce bir ses kanalına katılın.")

    query = arg.strip()

    # 2. Spotify Aramasını Tetikle (Sessiz)
    track_info = search_spotify_track(query)

    if track_info:
        title = track_info['title']
        artist = track_info['artist']
        search_query = f"{artist} - {title} official audio"

        # 3. Şarkıyı Çalma
        try:
            if ctx.voice_client.is_playing():
                ctx.voice_client.stop()

            player = await YTDLSource.from_url(search_query, loop=bot.loop, stream=True)
            ctx.voice_client.play(player, after=lambda e: print(f'Player error: {e}') if e else None)

            await ctx.send(f"▶️ **{artist} - {title}** çalıyorum.")

        except Exception as e:
            if "No such file or directory" in str(e) or "ffmpeg" in str(e):
                await ctx.send(
                    f"❌ Kritik Hata: FFMPEG dosyası bulunamadı. Lütfen programın kurulu olduğundan emin olun.")
            else:
                await ctx.send(f"❌ Şarkı çalma sırasında beklenmedik hata oluştu. Hata: `{e}`")

    else:
        await ctx.send(f"❌ Üzgünüm, '{query}' sorgusu için bir sonuç bulamadım.")


# --- 10. YARDIMCI SES VE KONTROL KOMUTLARI ---
@bot.command(name='katıl')
async def join(ctx):
    if not ctx.author.voice:
        await ctx.send("Ses kanalında değilsiniz efendim. Lütfen bir kanala katılın.")
        return

    channel = ctx.author.voice.channel

    if ctx.voice_client is not None:
        await ctx.voice_client.move_to(channel)
    else:
        await channel.connect()

    await ctx.send(f"Ses kanalı **{channel.name}**'a bağlandım efendim.")


@bot.command(name='durdur')
async def pause(ctx):
    """Çalan şarkıyı duraklatır."""
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.send("⏸️ Şarkı duraklatıldı efendim.")
    else:
        await ctx.send("Şu anda bir şey çalmıyorum ki?")


@bot.command(name='başlat')
async def resume(ctx):
    """Duraklatılmış şarkıyı devam ettirir."""
    if ctx.voice_client and ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.send("▶️ Şarkıya devam ediliyor efendim.")
    else:
        await ctx.send("Zaten bir şey çalmıyorum veya duraklatılmamış.")


@bot.command(name='çık')
async def stop_and_leave(ctx):
    """Çalan müziği durdurur ve botu kanaldan çıkarır."""
    if ctx.voice_client:
        await ctx.send("⏹️ Müzik durduruluyor ve kanaldan ayrılıyorum efendim.")
        if ctx.voice_client.is_playing() or ctx.voice_client.is_paused():
            ctx.voice_client.stop()
        await ctx.voice_client.disconnect()
    else:
        await ctx.send("Zaten ses kanalında değilim efendim.")


@bot.command(name='ayrıl')
async def leave(ctx):
    """Sadece kanaldan ayrılır (Müziği durdurur ve ayrılır)."""
    await ctx.invoke(bot.get_command('çık'))


# --- 11. BOTU 7/24 TUTMAK İÇİN WEB SUNUCUSU VE ÇALIŞTIRMA ---
app = Flask(__name__)


# Render/Railway sunucularının botun ayakta olduğunu kontrol edeceği ana sayfa
@app.route('/')
def home():
    return "Jarvis Müzik Botu Aktif ve Çalışıyor!"


# Flask sunucusunu ayrı bir iş parçacığında başlatmak için fonksiyon
def run_flask():
    port = os.environ.get('PORT', 5000)
    app.run(host='0.0.0.0', port=port)


# Botu ve Flask uygulamasını eş zamanlı çalıştırma
if DISCORD_TOKEN:
    # Flask'ı ayrı bir iş parçacığında başlat
    threading.Thread(target=run_flask).start()

    # Botu ana iş parçacığında çalıştır
    bot.run(DISCORD_TOKEN)
else:
    print("❌ Kritik Hata: DISCORD_TOKEN bulunamadı. .env dosyasını kontrol edin.")
