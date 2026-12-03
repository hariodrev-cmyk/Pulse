
# PULSE GLOBAL - ALL IN ONE (BOT + SCHEDULER 6x) - 1 FILE DOANG
# Upload 1 file ini aja ke Colab / PythonAnywhere, langsung jalan. Tidak butuh file lain!
# Kalau file pulse_bot_global.py hilang, ini tetap jalan, soalnya bot-nya udah di dalam sini.
import os, time
from datetime import datetime, timezone, timedelta
WITA = timezone(timedelta(hours=8))  # Samarinda WITA = UTC+8

# ============================================================
# ⏰ ATUR JAM POSTING DI SINI AJA, MET! JANGAN UBAH YANG LAIN!
# ============================================================
# Format: "HH:MM" WITA (jam Samarinda) : "keterangan"
# Mau ganti jam? Ganti HH:MM-nya aja, save, jalanin lagi.
# Mau nambah? Tambah 1 baris baru, misal: "13:00": "siang",
# Mau ngurangin? Hapus 1 baris.
# JANGAN pakai jam UTC di sini, pakai jam WITA! Bot-nya sudah otomatis pakai WITA.
# ============================================================
SCHEDULE_GLOBAL = {
    "07:00": "Pagi WITA - US malem prime time",
    "10:00": "Siang WITA - US malem late",
    "12:00": "Siang WITA - Istirahat siang",
    "15:00": "Sore WITA - Asia siang",
    "20:00": "Malem WITA - US pagi JAM EMAS",
    "22:00": "Malem WITA - US pagi JAM EMAS",
}
# ============================================================
# ABIS INI JANGAN DIUBAH LAGI, INI KODE BOT-NYA
# ============================================================

# PULSE BOT - GLOBAL - PILIH 1 DARI 5 BERITA DUNIA PALING RAME, POST KE PULSE GLOBAL
# Khusus Pulse Global, bahasa Inggris, berita dunia
import os
import feedparser, requests, time, re
from google import genai

# --- ISI DI SINI (Pulse Global) ---
PAGE_ID = os.environ.get("PAGE_ID", "1415742934960207")  # dari GitHub Secrets, fallback ke yang lama  # dari me/accounts, cari Pulse Global
PAGE_TOKEN = os.environ.get("PAGE_TOKEN", "")  # dari GitHub Secrets, JANGAN hardcode di GitHub!  # yang 60 hari!
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")  # dari GitHub Secrets

# Feed dunia, bahasa Inggris
FEEDS_GLOBAL = [
    "https://trends.google.com/trends/trendingsearches/daily/rss?geo=US",
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.cnn.com/rss/edition_world.rss",
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://www.theguardian.com/world/rss",
    "https://feeds.reuters.com/reuters/worldNews",
]

def bersihin_html(teks):
    import html
    teks = html.unescape(teks)
    teks = re.sub(r"<img[^>]*>", "", teks)
    teks = re.sub(r"<[^>]+>", " ", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    return teks

def ambil_5_global():
    print("Looking for 5 most trending WORLD news (last 5 days)...")
    batas = datetime.now(timezone.utc) - timedelta(days=5)
    semua = []
    udah = set()
    for url in FEEDS_GLOBAL:
        try:
            f = feedparser.parse(url)
            for i, e in enumerate(f.entries[:20]):
                judul = e.title.strip()
                kunci = judul.lower()[:60]
                if kunci in udah:
                    continue
                udah.add(kunci)
                tanggal = None
                if hasattr(e, "published_parsed") and e.published_parsed:
                    tanggal = datetime(*e.published_parsed[:6], tzinfo=timezone.utc)
                if tanggal and tanggal < batas:
                    continue
                skor = 100 - (i*5)
                if "trends.google" in url:
                    skor += 100
                    sumber = "Google Trends US"
                elif "bbc" in url:
                    sumber = "BBC World"
                elif "cnn" in url:
                    sumber = "CNN World"
                elif "aljazeera" in url:
                    sumber = "Al Jazeera"
                elif "guardian" in url:
                    sumber = "The Guardian"
                else:
                    sumber = "Reuters"
                tgl_str = tanggal.date() if tanggal else "?"
                semua.append((skor, judul, e.link, getattr(e, "summary", "")[:800], sumber, tgl_str))
                print(f"  FOUND: [{sumber} | {tgl_str}] {judul[:90]}")
        except Exception as ex:
            print("Skip " + url + ": " + str(ex))
    # Urutkan dari yang paling baru, nomer 1 = paling baru
    semua.sort(key=lambda x: x[5], reverse=True)
    return semua[:5]

def ringkas_global(title, link, summary):
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = "You are Pulse Global journalist. Write a Facebook caption from this trending world news, format: UPDATE: " + title + " 2-3 sentences, English, clear, neutral, no opinion, no link. News: " + title + " - " + summary
        for coba in range(3):
            try:
                r = client.models.generate_content(model="gemini-3.8-flash", contents=prompt)
                return r.text.strip()
            except Exception:
                print("Gemini busy, waiting 10s...")
                time.sleep(10)
        raise Exception("Gemini still busy")
    except Exception as e:
        print("Gemini failed, using manual template: " + str(e))
        bersih = bersihin_html(summary)
        if len(bersih) > 300:
            bersih = bersih[:300] + "..."
        return "UPDATE: " + title + chr(10) + chr(10) + bersih

def post_fb(teks, link):
    pesan = teks + chr(10) + chr(10) + "Link source is in the first comment below"
    url = "https://graph.facebook.com/v18.0/" + PAGE_ID + "/feed"
    r = requests.post(url, data={"message": pesan, "link": link, "access_token": PAGE_TOKEN})
    print(r.text[:400])
    if r.status_code == 200:
        pid = r.json().get("id")
        requests.post("https://graph.facebook.com/v18.0/" + pid + "/comments", data={"message": "Source: " + link, "access_token": PAGE_TOKEN})
        print("SUCCESS POST Pulse Global: https://www.facebook.com/" + pid)
        return True
    print("FAILED POST")
    return False



# ============ JADWAL PULSE GLOBAL (WITA) ============



def sudah_diposting_di_page(judul):
    """Cek ke Page Facebook langsung: apakah judul ini sudah diposting 24 jam terakhir? Anti-double walau bot jalan 2x."""
    try:
        # Ambil 10 postingan terakhir dari Page
        url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed?fields=message&limit=10&access_token={PAGE_TOKEN}"
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            return False
        # Ambil kata kunci dari judul (3 kata pertama yang panjang)
        kata = [w.lower() for w in judul.replace("RESULT:", "").replace("UPDATE:", "").split() if len(w) > 4][:3]
        if not kata:
            return False
        for post in r.json().get("data", []):
            msg = post.get("message", "").lower()
            # Kalau 2 dari 3 kata kunci sudah ada di postingan terakhir, anggap sudah diposting
            cocok = sum(1 for k in kata if k in msg)
            if cocok >= 2:
                print(f"DEDUP API: Judul sudah ada di Page (kata cocok: {cocok}/3), SKIP: {judul[:60]}")
                return True
        return False
    except Exception as e:
        print(f"Dedup API gagal, lanjut pakai file aja: {e}")
        return False

def jalanin_satu_post():
    """Jalanin 1 posting: ambil 5 berita, pilih No.1 (paling baru), posting. Kalau gagal, skip."""
    try:
        print(f"\n[{datetime.now(WITA).strftime('%H:%M %d-%m-%Y')} WITA] PULSE GLOBAL - Cek berita baru...")
        print("Aturan: Kalau tidak ada berita BARU, SKIP, tidak maksa posting.")
        daftar = ambil_5_global()
        if not daftar:
            print("Tidak ada berita baru, SKIP.")
            return
        skor, judul, link, summary, sumber, tgl_str = daftar[0]
        print(f"AUTO PICK No.1 (newest): [{sumber} | {tgl_str}] {judul}")
        teks = ringkas_global(judul, link, summary)
        print("--- DRAFT ---")
        print(teks)
        print("Link: " + link)
        ok = post_fb(teks, link)
        if ok:
            print("✅ PULSE GLOBAL berhasil diposting!")
        else:
            print("❌ Gagal posting, cek token / internet, lanjut jam berikutnya")
    except Exception as e:
        print(f"❌ Error: {e}, lanjut jam berikutnya")

if __name__ == "__main__":
    print("="*65)
    print("PULSE GLOBAL - ALL IN ONE - BOT + SCHEDULER 6x - 1 FILE DOANG")
    print("Fokus 1 Page dulu: Pulse Global")
    for jam, alasan in sorted(SCHEDULE_GLOBAL.items()):
        print(f"  {jam} WITA -> {alasan}")
    print("Server time sekarang (WITA): " + datetime.now(WITA).strftime("%H:%M %d-%m-%Y"))
    print("="*65)
    print("Biarkan jalan terus. Jangan ditutup!")
    print("="*65)
    # Kalau dijalankan dengan --now, langsung posting 1x buat tes, tidak nunggu jam
    import sys
    if "--now" in sys.argv:
        jalanin_satu_post()
        print("SELESAI --now, exit, tidak lanjut while True (biar GitHub Actions tidak nyangkut).")
        raise SystemExit(0)
    udah = set()
    while True:
        sekarang = datetime.now(WITA)  # pakai WITA, bukan UTC server
        jam_now = sekarang.strftime("%H:%M")
        kunci = f"{sekarang.strftime('%Y-%m-%d')}-{jam_now}"
        if jam_now in SCHEDULE_GLOBAL and kunci not in udah:
            print(f"\nJADWAL: {jam_now} WITA - {SCHEDULE_GLOBAL[jam_now]}")
            jalanin_satu_post()
            udah.add(kunci)
        time.sleep(30)
