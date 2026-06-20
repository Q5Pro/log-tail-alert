# 🚨 Log Tail Alert

Bir veya daha fazla log dosyasını gerçek zamanlı izleyen (`tail -f`
benzeri) ve belirttiğiniz desenler (örn. `ERROR`, `CRITICAL`, özel
regex) eşleştiğinde terminalde renkli uyarı gösteren, isteğe bağlı
olarak bir komut çalıştırabilen ve eşleşmeleri bir özet dosyasına
kaydedebilen hafif bir log izleme aracı.

## Özellikler

- 👀 Gerçek zamanlı log izleme, birden fazla dosya aynı anda
- 🎯 Özelleştirilebilir regex deseni (varsayılan: `ERROR|CRITICAL|FATAL|Exception|Traceback`)
- 🎨 Önem derecesine göre renklendirme (kritik = kırmızı, uyarı = sarı)
- 🔁 **Log rotasyonu tespiti** — logrotate gibi araçlar dosyayı yeniden
  oluşturduğunda otomatik olarak yeni dosyayı izlemeye başlar
- 📝 Eşleşmeleri zaman damgalı bir özet dosyasına kaydetme
- ⚡ Eşleşme anında özel bir komut çalıştırma (örn. bildirim göndermek için)

## Kurulum

Sadece Python standart kütüphanesi kullanılır, kurulum gerekmez.

## Kullanım

```bash
# Varsayılan desenle (ERROR/CRITICAL/Exception) izle
python3 log_alert.py /var/log/uygulama.log

# Özel regex deseni
python3 log_alert.py app.log --pattern "Exception|Traceback|5\d\d"

# Birden fazla dosyayı aynı anda izle
python3 log_alert.py app.log nginx-error.log

# Eşleşmede masaüstü bildirimi gönder (Linux, notify-send gerekir)
python3 log_alert.py app.log --on-match "notify-send 'Log Uyarısı!'"

# Eşleşmeleri bir özet dosyasına kaydet
python3 log_alert.py app.log --summary ozet.log

# Dosyanın başından oku (varsayılan: sadece yeni eklenen satırlar)
python3 log_alert.py app.log --from-start

# Kontrol aralığını ayarla (varsayılan: 0.5 saniye)
python3 log_alert.py app.log --interval 1.0
```

| Parametre | Açıklama |
|---|---|
| `files` | İzlenecek bir veya daha fazla log dosyası |
| `--pattern` | Aranacak regex deseni |
| `--on-match` | Eşleşme bulunduğunda çalıştırılacak kabuk komutu |
| `--summary` | Eşleşmelerin kaydedileceği dosya |
| `--from-start` | Dosyanın başından oku |
| `--interval` | Kontrol aralığı (saniye) |

## Nasıl çalışır?

Her dosya için son okunan pozisyon (`byte offset`) hafızada tutulur.
Her kontrol döngüsünde dosya o pozisyondan itibaren okunur — bu, büyük
log dosyalarında bile düşük CPU/disk kullanımı sağlar. Dosyanın
**inode** numarası takip edilerek log rotasyonu (dosyanın silinip
yeniden oluşturulması) tespit edilir; rotasyon algılandığında izleyici
otomatik olarak yeni dosyanın başından okumaya geçer.

## Lisans

MIT


---

> Made in [discord.gg/codeshare](https://discord.gg/codeshare) · [astra-dev.com.tr](https://astra-dev.com.tr)
