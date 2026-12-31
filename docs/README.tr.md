# ZedyKeys 1.0.0

ZedyKeys kaynak kodu [GPL-3.0-or-later](../LICENSE) lisansıyla açık kaynak ve ücretsizdir. Lisans koşullarına uyarak kullanabilir, değiştirebilir ve paylaşabilirsin. Üçüncü taraf bileşenler kendi lisanslarına tabidir.

**Ses ayarları:** Ayarlar → Ses bölümünden limiter, otomatik ses dengeleme, bas/orta/tiz/parlaklık, koro ayarlarını değiştirebilirsin. Çıtırtı varsa Kararlı tampon profilini dene. Çıkış göstergesindeki uyarı sık yanıyorsa ses seviyesini biraz azalt.

## Hazır kurulum

[Releases](https://github.com/TynX841/ZedyKeys/releases/latest) sayfasında Windows için Setup.exe, Mint için .deb, Fedora için .rpm seç. Diğer güncel x86-64 Linux sistemlerinde AppImage dosyasına çalıştırma izni ver. FUSE yoksa AppImage dosyasını `--appimage-extract-and-run` seçeneğiyle çalıştır. AppImage ve RPM için glibc 2.35 veya üzeri gerekir. Kaynak koddan kurulum aşağıda.

## Windows 10 ve 11 (x64)

ZIP dosyasını tamamen çıkar. Python 3.11 (64 bit) ve Python Launcher kuruluysa ana klasördeki Start-Windows.cmd dosyasını çalıştır. İlk açılışta internet gerekir. Paketler proje klasöründeki .venv içine kurulur. Zedy Audio Engine yerelde C++ ile derlenir. Visual Studio C++ Build Tools gerekir. Ayarlar ve istatistikler %APPDATA%\zedykeys altında tutulur.

Taşınabilir Windows sürümü için packaging\windows\build.cmd dosyasını çalıştır. dist\ZedyKeys klasörünün tamamını kopyala. GitHub Actions içindeki Windows portable iş akışı da aynı paketi oluşturur. Paketi tamamen çıkarıp ZedyKeys.exe dosyasını aç.

## Linux

Linux Mint 21/22 için Python 3, Qt 5 ve Zedy Audio Engine kullanan masaüstü sürümü. Program tarayıcı gerektirmez. Bu klasördeki komutları projenin ana dizininde çalıştırabilirsin.

## Derleme ve kurulum

```sh
make test
make deb
sudo apt install ./dist/ZedyKeys-1.0.0.deb
zedykeys
```

Paket bağımlılıkları packaging/deb/DEBIAN/control içinde. Kurulumda gerekirse Mint depolarından indirilir. Python sistem paketlerini kullanır. Ses için PulseAudio uyumlu çıkış veya ALSA, piyano için TimGM6mb.sf2 kullanılır.

## Yerel geliştirme

Bağımlılıklar kurulduktan sonra çalıştırma ve ekran gerektirmeyen testler

```sh
/usr/bin/python3 -B src/zedykeys/main.py
QT_QPA_PLATFORM=offscreen PYTHONPATH=src/zedykeys /usr/bin/python3 -B tests/test.py
```

## Kullanım

- İngilizce açılır. Sol alttaki listeden veya Settings içinden dil seçilir.
- Ayarlar altında Görünüm, Tema ve Ses sekmeleri bulunur. Tema renkleri RGB ile düzenlenir. Arka plan, JSON içine sıkıştırılmış JPEG olarak eklenir. Paylaşmadan önce özel görsellerini kaldır. Aynı isimde dosya varsa dışa aktarma numaralı kopya oluşturur.
- USB MIDI için cihazı bağla. Ayarlar → Ses altında yenile ve MIDI girişini seç. Sistem tarafından erişilebilir /dev/snd/midiC…D… bağlantıları desteklenir. Cihazı aynı anda kullanan başka bir uygulama erişimi engelleyebilir.
- A S D F G H J K ve W E T Y U tuşlarıyla çal. Sol ve sağ oklar oktavı değiştirir. Boşluk oynatır veya duraklatır. Kulak eğitiminde soruyu tekrar çalar. F11 tam ekran, Esc çıkış. Fareyi piyano alanında hareket ettirmek gizlenen kontrolleri getirir.
- Dışarıdan açılan dosyalar oturum boyunca listelenir. Kendi kayıtların sonraki oturumlarda da yüklenir. MIDI 0 ve 1, PPQ zamanlama ve tempo değişimleri desteklenir. Davul kanalı atlanır. Tüm partiler piyano olarak seslendirilir. Akademi akorları sırayla girilebilir. Tuş aralığı dar gelirse 88 tuşa otomatik geçilir.
- Ayarlar ~/.config/zedykeys/settings.json içinde veya XDG_CONFIG_HOME altında tutulur. HTML sürümünün tarayıcı ayarları otomatik taşınmaz.

## Canlı MIDI

Ana menüden Live MIDI veya Canlı MIDI seç. Bu ekran serbest çalma modunu da içerir. Tek bir kullanılabilir donanım girişi varsa otomatik bağlantı denenir. Giriş listesinden elle seçim yapabilirsin. Kapalı seçimi otomatik bağlantıyı kapatır. Pedal CC64 ve tuş şiddeti desteklenir. Ses iki kez duyulursa piyanonun kendi sesini kısabilirsin.

Kaydet ile başla, Kütüphaneye ekle ile bitir. Kütüphane üzerinden dinle veya pratik yap. Kayıtlar ~/ZedyKeys/Recordings dizinine tarih ve saatle .mid olarak yazılır. MIDI dosyasına ek olarak MP4 dışa aktarımı FFmpeg ile yapılabilir. DEB dışında FFmpeg sistemde kurulu ve PATH üzerinde olmalıdır.

QWERTY seçeneği ayarlardan etkinleştirilir: Default, Phrygian Dominant, Minor ve %WOHW düzenleri vardır. Space pedalında basılı tutma ve aç/kapat modları bulunur. Klavye testinde donanımsal rollover sınırlarını kontrol edebilirsin. Sheet defteri yerelde kaydedilir. Multiplayer için altı haneli oda kodu, renk ve sohbet kullanılabilir; uzak ağ bağlantıları NAT ve sinyalleşme hizmetine bağlıdır.

Salamander Grand Piano V3 isteğe bağlıdır: [SF2 indirme sayfası](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html). Yaklaşık 296 MiB sıkıştırılmış arşiv, 1,27 GB açılmış dosya. Varsayılan TimGM6mb daha hafiftir. [Lisanslar](licensing.md).

Varsayılan olarak nota adları açıktır. Görünüm içindeki Nota adları kutusuyla görünürlüğü ayarlayabilirsin. Çok sık tekrarlarda daha geniş bir görüntü için düşme hızını yükselt.

## 0.6.2

- İstatistikler bu sürümle başlar. Uygulama açık kalma süresi, günlük oturumlar, nota sayısı, aktif çalma, biten pratik ve isabet turları, kulak testi ve isabet oranları yalnızca cihazda tutulur. Her tuş 5 saniyelik etkinlik penceresi açar, örtüşen süre bir kez sayılır. Dinleme tek başına aktif çalma sayılmaz. Veriler 5 saniyede bir ve çıkarken ~/.config/zedykeys/statistics.sqlite3 dosyasına işlenir. XDG_CONFIG_HOME ayarlıysa o dizin kullanılır.
- Kütüphane → İsabet, parçayı durdurmadan zamanlamayı sınar. Her nota için en yakın tek eşleşme kabul edilir. Tolerans ±150 ms. Eksi değer erken, artı geç basıştır. |Δ| doğru basışların ortalama mutlak zaman hatasıdır. İsabet oranı doğru / (doğru + kaçan + fazladan) şeklinde hesaplanır. Genel isabet hesabına beklemeli pratikte basılan tuşlar da dahildir.
- Pratik veya İsabet modunda ♫ simgeli eli seç. Diğer partiyi uygulama çalar. El ayrımı MIDI parça veya enstrüman adındaki açık etiketleri kullanır.
- Canlı MIDI ekranında tanınan akor ve çevrimleri görünür. Aynı anda basılı sesler kullanılır. Birden çok yorum varsa tek isim gösterilir.
- ♩ ile bağımsız metronomu açıp kapat. Ayarlar → Ses altında 30–240 BPM, ölçü başına 2–7 vuruş ve tık sesini ayarla. Tıklama, MIDI tempo değişimlerini otomatik takip etmez.
- Ayarlar → Ses içinden yerel .sf2 seç. Banka 0, program 0 yüklenir. Dosyayı aynı yerde tut. ↺ ile varsayılan sese dönebilirsin.
- Görselleştirici tam ekranda ışık izleri ve parçacıkları açar. Esc ile normal görünüme dön. Boşluk ile oynatmayı yönet.
- Gam sonundaki durdurma ve yeniden konumlandırma döngüsü giderildi. İkinci test paketini çalıştırmak için proje dizininde şu komutu kullan.

```sh
QT_QPA_PLATFORM=offscreen PYTHONPATH=src/zedykeys /usr/bin/python3 -B tests/regression.py
```

## MIDI el bilgisi

0.6.2 sürümünde nota yüksekliği, kanal numarası ve parça sırası el tayininde kullanılmaz. Standart MIDI dosyasındaki parça adı (FF 03) ve enstrüman adı (FF 04) alanlarında Left Hand, Right Hand, LH, RH, Sol El ve Sağ El gibi etiketler aranır. Tek bir parçanın içindeki bütün notalar aynı etiketi alır. Eksik veya çelişkili bilgiler Bilinmiyor kabul edilir. Özel üretici verileri ve nota başına ek açıklamalar okunmaz.

El bilgisi yoksa seçim yerine Bilinmiyor görünür. Karma dosyalarda Tüm notalar ile hepsi çalınır. Etiketli eller ve varsa Bilinmiyor grubu ayrı çalışılabilir. Ayarlar → Tema → Bilinmiyor ile rengini değiştir. Canlı MIDI kayıtlarında el bilgisi bulunmaz. Yerleşik İki el egzersizinde partiler açıkça tanımlıdır.

Canlı MIDI ekranında nota çubuğu ve tuş ışığı fiziksel tuş bırakıldığında sona erer. Sustain sesi uzatır. Tuş süresi ve pedal hareketi ayrı kaydedilir.

## 0.8.0
Export MIDI is enabled for imported MIDI and saved MIDI recordings. It uses the original SMF bytes and the same pitch mapping as playback; preserves track/channel, delta ticks, velocity, controllers, tempo and percussion. Running status is expanded; key signatures are transposed, or inserted when absent. Reset export is byte-identical. Existing output paths are refused. Built-in exercises are not exportable via this control. Run `PYTHONPATH=src/zedykeys python3 tests/export_test.py`.
UI: refined controls, fixed hover geometry, eased page fade, cached keyboard geometry, deduplicated chord/time updates and bounded particles. Qt raster rendering remains; GPU acceleration and actual FPS/RAM/CPU measurements are not verified. Qt and Zedy Audio Engine GUI regression tests require the target dependencies.

## 0.9.0
Redesigned home and Academy navigation, tactile controls and transport surfaces. Removed full-page opacity compositing on home and Academy. No engine changes. Qt runtime verification pending.

## 0.9.1

Kaynak veya hedef seçicisini açıp majör ya da minör sıradan bir ton seç. Ok tuşları akoru önizler, Enter uygular, Esc kapatır. Sıfırla özgün tona döner.

Yeni kayıtlarda fiziksel Note Off ile CC64 ayrı tutulur. Eski kayıtlardaki eksik bırakma zamanları geri getirilemez. Genel MIDI davul kanalı canlı piyano kaydı sırasında uygun bir melodi kanalına taşınır. Oynatıcı bir perde için aynı anda tek ses bitişi izler.

Testler için proje dizininde aşağıdaki komutları çalıştır.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONPATH=src/zedykeys
for t in test regression hands_test export_test studio_test help_test; do /usr/bin/python3 -B "tests/$t.py" || exit 1; done
```

## 0.9.2
Localized startup SoundFont reminder, with optional persistent dismissal.

## 0.9.3

Ana menüdeki Yardım düğmesinden iletişim adresine ve GitHub deposuna ulaşabilirsin. SF2 uyarısındaki bağlantı aynı depoyu açar. E-posta bağlantısı varsayılan posta uygulamasını kullanır.
