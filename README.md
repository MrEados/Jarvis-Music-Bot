# --- README_MD.PY ---

# Jarvis Botu İçin Nihai README Metni
README_CONTENT = """
# 🤖 JARVIS DISCORD MÜZİK BOTU

## ⚠️ UYARI: BOT ÇEVRİMDIŞI (OFFLINE)

Bu proje, kodlama ve dağıtım aşaması tamamlanmış olmasına rağmen, şu anda **aktif bir sunucuda (Render/Railway/VPS) çalıştırılmamaktadır**. Botu kullanmak için öncelikle bir sunucuya dağıtımını yapmanız gerekmektedir.

***

## 🌟 Proje Özeti

Bu proje, bir siber güvenlik öğrencisinin bakış açısıyla geliştirilmiş, **Python** tabanlı, **7/24 aktif** kalma yeteneğine sahip bir Discord Müzik Botudur. Bot, Spotify ve YouTube API'lerini kullanarak yüksek kaliteli ses akışı sağlar.

| Bileşen | Kullanılan Araç | Görev |
| :--- | :--- | :--- |
| **Geliştirme Dili** | `Python 3.x` | Ana bot mantığı. |
| **Arama Motoru** | `spotipy` (Spotify API) | Şarkı adlarını ve sanatçıları bulma. |
| **Ses Motoru** | `yt-dlp` / `FFmpeg` | YouTube'dan ses akışı ve işleme. |
| **7/24 Aktiflik** | `Flask` ve `Threading` | Botun uyku moduna geçmesini engelleme (Keep-Alive). |

---

## ⚙️ Kurulum ve Dağıtım (Deployment)

### 1. Kütüphane Bağımlılıkları

Projenin çalışması için gerekli tüm Python kütüphanelerini kurun:

```bash
pip install -r requirements.txt
