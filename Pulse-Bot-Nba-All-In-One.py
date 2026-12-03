
# PULSE BOT - BEST OF NBA - ALL IN ONE (BOT + SCHEDULER) - 1 FILE DOANG
# Upload 1 file ini aja ke PythonAnywhere / Colab, langsung jalan. Tidak butuh file lain!
# Isi: HASIL NBA terbaru (ESPN Scoreboard, Final doang) + BERITA NBA terbaru (Google News)
# Jadwal WITA, anti-double-post, RESULT skip Gemini (langsung posting, tidak hang)
import os, time, json
from datetime import datetime, timezone, timedelta
WITA = timezone(timedelta(hours=8))  # Samarinda WITA = UTC+8

POSTED_FILE = "posted_titles_nba.json"
def load_posted():
    try:
        with open(POSTED_FILE) as f:
            return set(json.load(f))
    except:
        return set()
def save_posted(judul):
    s = load_posted()
    s.add(judul)
    with open(POSTED_FILE, "w") as f:
        json.dump(list(s)[-200:], f)

# ============================================================
# ⏰ ATUR JAM POSTING NBA DI SINI AJA, MET! JANGAN UBAH YANG LAIN!
# Format: "HH:MM" WITA (jam Samarinda)
# NBA paling rame itu pagi WITA (abis pertandingan malem US) + malem WITA (US pagi)
# ============================================================
SCHEDULE_NBA = {
    "07:00": "Pagi WITA - Abis pertandingan NBA malem US, hasil semalem baru keluar!",
    "10:00": "Siang WITA - US malem, NBA lagi dibahas",
    "12:00": "Siang WITA - Istirahat siang",
    "15:00": "Sore WITA - Asia siang",
    "20:00": "Malem WITA - US pagi, NBA rame",
    "22:00": "Malem WITA - US pagi JAM EMAS NBA",
}
# ============================================================
# ABIS INI JANGAN DIUBAH LAGI, INI KODE BOT-NYA
# ============================================================

PAGE_ID = os.environ.get("PAGE_ID", "")  # dari GitHub Secrets, fallback ke yang lama  # dari me/accounts, cari Best of NBA
PAGE_TOKEN = os.environ.get("PAGE_TOKEN", "")  # dari GitHub Secrets, JANGAN hardcode di GitHub!  # yang 60 hari!
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")  # dari GitHub Secrets

# Feed NBA - yang paling update + paling rame
FEEDS_NBA = [
    "https://news.google.com/rss/search?q=NBA&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=LeBron%20OR%20Curry%20OR%20NBA%20trade&hl=en-US&gl=US&ceid=US:en",
    "https://www.espn.com/espn/rss/news",
    "https://sports.yahoo.com/nba/rss.xml",
    "https://www.cbssports.com/nba/rss/",
]

KEYWORDS_NBA = ["nba", "lakers", "celtics", "warriors", "bulls", "knicks", "mavericks", "nuggets", "suns", "clippers", "heat", "bucks", "sixers", "nets", "hawks", "lebron", "curry", "durant", "jokic", "giannis", "luka", "tatum", "embiid", "wembanyama", "trade", "mvp", "playoffs", "finals"]

def bersihin_html(teks):
    import html
    teks = html.unescape(teks)
    teks = re.sub(r"<img[^>]*>", "", teks)
    teks = re.sub(r"<[^>]+>", " ", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    return teks

def ambil_5_nba():
    print("Looking for 5 hottest NBA news (last 5 days, newest first)...")
    from datetime import datetime, timedelta, timezone
    batas = datetime.now(timezone.utc) - timedelta(days=5)
    semua = []
    udah = set()
    for url in FEEDS_NBA:
        try:
            f = feedparser.parse(url)
            for i, e in enumerate(f.entries[:20]):
                judul = e.title.strip()
                judul_lower = judul.lower()
                kunci = judul_lower[:60]
                if kunci in udah:
                    continue
                udah.add(kunci)
                tanggal = None
                if hasattr(e, "published_parsed") and e.published_parsed:
                    tanggal = datetime(*e.published_parsed[:6], tzinfo=timezone.utc)
                if tanggal and tanggal < batas:
                    continue
                # Kalau dari Google Trends, cuma yang ada kata NBA-nya
                if "trends.google" in url and not any(k in judul_lower for k in KEYWORDS_NBA):
                    continue
                if "news.google" in url:
                    sumber = "Google News NBA"
                elif "espn" in url:
                    sumber = "ESPN NBA"
                elif "nba.com" in url:
                    sumber = "NBA.com"
                elif "bleacher" in url:
                    sumber = "Bleacher Report"
                elif "slam" in url:
                    sumber = "SLAM"
                elif "sportingnews" in url:
                    sumber = "Sporting News"
                else:
                    sumber = "Google Trends"
                tgl_str = tanggal.date().isoformat() if tanggal else "?"
                semua.append((tgl_str, judul, e.link, getattr(e, "summary", "")[:800], sumber))
                print(f"  FOUND NBA: [{sumber} | {tgl_str}] {judul[:90]}")
        except Exception as ex:
            print("Skip " + url + ": " + str(ex))
    # Gabung HASIL + BERITA: hasil dulu (yang paling dicari orang), baru berita
    hasil_nba = ambil_hasil_nba()
    gabung = hasil_nba + semua
    # Urutkan dari yang paling baru, nomer 1 = paling baru
    gabung.sort(key=lambda x: str(x[0]), reverse=True)
    return gabung[:5]


def ambil_hasil_nba():
    """Ambil hasil pertandingan NBA terbaru (kemarin + hari ini) dari ESPN Scoreboard API"""
    from datetime import datetime, timedelta, timezone
    hasil = []
    try:
        for offset in [0, 1]:  # hari ini + kemarin
            tanggal = (datetime.now(timezone.utc) - timedelta(days=offset)).strftime("%Y%m%d")
            url = f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={tanggal}"
            r = requests.get(url, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()
            for ev in data.get("events", [])[:6]:
                try:
                    comp = ev["competitions"][0]
                    teams = comp["competitors"]
                    home = next(x for x in teams if x["homeAway"] == "home")
                    away = next(x for x in teams if x["homeAway"] == "away")
                    home_team = home["team"]["displayName"]
                    away_team = away["team"]["displayName"]
                    home_score = home.get("score", "?")
                    away_score = away.get("score", "?")
                    status = comp.get("status", {}).get("type", {}).get("description", "Final")
                    # SKIP yang belum main (Scheduled) / yang skornya masih 0-0
                    if "Final" not in status:
                        continue
                    if str(home.get("score", "?")) == "0" and str(away.get("score", "?")) == "0":
                        continue
                    # Judul hasil: RESULT: Lakers 118-115 Celtics (Final)
                    judul = f"RESULT: {away_team} {away_score} - {home_score} {home_team} ({status})"
                    link = ev.get("links", [{}])[0].get("href", "https://www.espn.com/nba/scoreboard")
                    summary = f"NBA result: {away_team} vs {home_team}, final score {away_score}-{home_score}. {status}."
                    tgl_str = ev.get("date", "")[:10] if ev.get("date") else "?"
                    hasil.append((tgl_str, judul, link, summary, "ESPN Scoreboard"))
                    print(f"  FOUND RESULT: [{tgl_str}] {judul}")
                except Exception:
                    continue
    except Exception as e:
        print("Hasil NBA gagal diambil: " + str(e))
    return hasil

def ringkas_nba(title, link, summary):
    # Kalau RESULT, SKIP Gemini, langsung pakai template manual - skor sudah ada, tidak perlu AI, biar tidak hang 29 menit
    if title.startswith("RESULT:"):
        # Contoh: RESULT: Miami Heat 124 - 119 Cleveland Cavaliers (Final)
        hasil = title.replace("RESULT: ", "")
        return f"🏀 FINAL SCORE: {hasil}\n\nCheck the full box score and highlights in the link below. What a game!\n\nWhat it means: Check the standings - every win matters in this tight playoff race.\n"

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = "You are Best of NBA admin, NBA expert. If this is a RESULT, start with 🏀 FINAL SCORE, mention both teams + final score + top scorer + what it means for standings. If this is NEWS, start with 🏀 UPDATE NBA. Write a Facebook caption from this NBA news/result, format: 🏀 UPDATE NBA: " + title + " 2-3 sentences, English, hype but still factual, mention player/team + stats if any (points, rebounds, assists). Add 1 line: What it means for the team / playoff race. No opinion, no link. News: " + title + " - " + summary
        for coba in range(1):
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
        return "🏀 UPDATE NBA: " + title + chr(10) + chr(10) + bersih

def post_fb(teks, link):
    pesan = teks + chr(10) + chr(10) + "Link source is in the first comment below"
    url = "https://graph.facebook.com/v18.0/" + PAGE_ID + "/feed"
    r = requests.post(url, data={"message": pesan, "link": link, "access_token": PAGE_TOKEN})
    print(r.text[:400])
    if r.status_code == 200:
        pid = r.json().get("id")
        requests.post("https://graph.facebook.com/v18.0/" + pid + "/comments", data={"message": "Source: " + link, "access_token": PAGE_TOKEN})
        print("SUCCESS POST Best of NBA: https://www.facebook.com/" + pid)
        return True
    print("FAILED POST")
    return False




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
    """Jalanin 1 posting NBA: ambil 5 (hasil + berita), pilih yang belum pernah diposting, posting."""
    try:
        print(f"\n[{datetime.now(WITA).strftime('%H:%M %d-%m-%Y')} WITA] BEST OF NBA - Cek hasil + berita baru...")
        print("Aturan: Kalau sudah pernah diposting, SKIP, ambil rekomendasi berikutnya. Kalau semua sudah pernah, SKIP total.")
        daftar = ambil_5_nba()
        if not daftar:
            print("Tidak ada hasil / berita NBA baru, SKIP.")
            return
        sudah = load_posted()
        dipilih = None
        for item in daftar:
            # item: (tgl_str, judul, link, summary, sumber) - cek file + cek Page langsung
            if item[1] not in sudah and not sudah_diposting_di_page(item[1]):
                dipilih = item
                break
        if not dipilih:
            print("Semua 5 sudah pernah diposting, SKIP, tunggu berita baru jam berikutnya.")
            return
        tgl_str, judul, link, summary, sumber = dipilih
        print(f"AUTO PICK: [{sumber} | {tgl_str}] {judul}")
        if daftar[0][1] in sudah:
            print("Dedup: No.1 sudah pernah diposting, ambil rekomendasi berikutnya")
        teks = ringkas_nba(judul, link, summary)
        print("--- DRAFT Best of NBA ---")
        print(teks)
        print("Link: " + link)
        ok = post_fb(teks, link)
        if ok:
            save_posted(judul)
            print("✅ Best of NBA berhasil diposting! Judul disimpan, tidak akan diposting lagi.")
        else:
            print("❌ Gagal posting, cek token / internet, lanjut jam berikutnya")
    except Exception as e:
        print(f"❌ Error: {e}, lanjut jam berikutnya")

if __name__ == "__main__":
    print("="*65)
    print("BEST OF NBA - ALL IN ONE - BOT + SCHEDULER - 1 FILE DOANG")
    print("Hasil NBA (Final) + Berita NBA, anti-double-post, WITA")
    for jam, alasan in sorted(SCHEDULE_NBA.items()):
        print(f"  {jam} WITA -> {alasan}")
    print("="*65)
    print("Biarkan jalan terus. Jangan ditutup!")
    print("="*65)
    import sys
    if "--now" in sys.argv:
        jalanin_satu_post()
        print("SELESAI --now, exit, tidak lanjut while True (biar GitHub Actions tidak nyangkut).")
        raise SystemExit(0)
    udah = set()
    while True:
        sekarang = datetime.now(WITA)
        jam_now = sekarang.strftime("%H:%M")
        kunci = f"{sekarang.strftime('%Y-%m-%d')}-{jam_now}"
        if jam_now in SCHEDULE_NBA and kunci not in udah:
            print(f"\nJADWAL: {jam_now} WITA - {SCHEDULE_NBA[jam_now]}")
            jalanin_satu_post()
            udah.add(kunci)
        time.sleep(30)

