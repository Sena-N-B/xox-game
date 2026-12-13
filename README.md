# XOX (Tic-Tac-Toe) — Çok Modlu Masaüstü ve Ağ Tabanlı Oyun

Python, Tkinter ve TCP Soket programlama kullanılarak geliştirilmiş; yerel iki oyunculu (hot-seat), bilgisayara karşı (AI) ve istemci-sunucu mimarisi üzerinden çok oyunculu oynanabilen masaüstü XOX (Tic-Tac-Toe) uygulaması.

---

## Özellikler

- **3 Farklı Oyun Modu:**
  - **Yerel (Hot-Seat) Mod:** Aynı cihaz üzerinden iki oyuncunun sırayla (`X` ve `O`) oynayabildiği yerel mod.
  - **Bilgisayara Karşı Mod (AI):** Oyuncunun `X` sembolüyle bilgisayara (`O`) karşı mücadele ettiği tek oyunculu mod.
  - **Ağ Üzerinden (Socket) Mod:** TCP soket bağlantısı üzerinden iki farklı istemcinin merkezi bir sunucuya bağlanarak gerçek zamanlı oynadığı çok oyunculu mod.
- **8 Saniyelik Hamle Süresi (Turn Timer):** Her turda aktif oyuncu için 8 saniyelik geri sayım çalışır. Süre dolduğunda hamle sırası otomatik olarak rakibe devredilir (`TIMEOUT`).
- **Çok İş Parçacıklı (Multi-Threaded) Sunucu:** Sunucu, her bağlanan oyuncuyu ayrı bir iş parçacığı (`threading`) üzerinde yönetir ve oyun durumunu iki tarafa eş zamanlı yayınlar (`broadcast`).
- **JSON Tabanlı Haberleşme Protokolü:** İstemci ve sunucu arasındaki tüm durum geçişleri yapılandırılmış JSON mesajları üzerinden yürütülür.
- **Harici Bağımlılık Gerektirmez:** Tamamen Python standart kütüphaneleri (`socket`, `threading`, `json`, `tkinter`, `random`, `time`) ile geliştirilmiştir.

---

## Proje Yapısı

```text
xox-game/
├── server.py     # Çok iş parçacıklı TCP oyun sunucusu ve merkezi oyun durumu yönetimi
├── client.py     # Tkinter tabanlı grafik arayüz, oyun modları, zamanlayıcı ve soket istemcisi
└── README.md     # Proje dokümantasyonu
```

---

## Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.8 veya üzeri
- Tkinter (Windows ve macOS Python kurulumlarıyla birlikte gelir; Linux dağıtımlarında `sudo apt install python3-tk` komutuyla kurulabilir)

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/Sena-N-B/xox-game.git
cd xox-game
```

### 2. Yerel veya Bilgisayara Karşı Modda Çalıştırma
Sunucu başlatmaya gerek kalmadan doğrudan istemci uygulamasını çalıştırabilirsiniz:
```bash
python client.py
```
Açılan menüden **Yerel (Hot-Seat) Mod** veya **Bilgisayara Karşı Mod** seçeneklerinden birini seçerek oyuna başlayabilirsiniz.

### 3. Ağ Üzerinden (Çok Oyunculu) Modda Çalıştırma
1. İlk terminal penceresinde sunucuyu başlatın:
   ```bash
   python server.py
   ```
   *(Varsayılan olarak `127.0.0.1:5555` adresinde dinlemeye başlar.)*
2. İkinci ve üçüncü terminal pencerelerinde iki ayrı istemci başlatın:
   ```bash
   python client.py
   ```
3. Her iki istemcide de **Ağ Üzerinden (Socket) Mod** seçeneğini seçin. İlk bağlanan oyuncu `X`, ikinci bağlanan oyuncu `O` sembolünü alır ve oyun otomatik olarak başlar.

---

## İstemci-Sunucu Haberleşme Protokolü

İstemci (`client.py`) ve sunucu (`server.py`) arasında UTF-8 kodlamalı JSON paketleri iletilir:

| Mesaj Tipi (`type`) | Yön | Açıklama |
| :--- | :--- | :--- |
| `WAIT` | Sunucu $\rightarrow$ İstemci | İlk oyuncu bağlandığında ikinci rakip beklenirken gönderilir. |
| `START` | Sunucu $\rightarrow$ İstemci | İki oyuncu bağlandığında sembol ataması (`X` / `O`) ve başlangıç tahtasıyla gönderilir. |
| `MOVE` | İstemci $\rightarrow$ Sunucu | Oyuncunun seçtiği kare indeksini (`0-8`) sunucuya iletir. |
| `MOVE_MADE` | Sunucu $\rightarrow$ İstemci | Geçerli hamle sonrası güncellenen tahtayı ve sıra bilgisini yayınlar. |
| `TIMEOUT` | Çift Yönlü | 8 saniyelik hamle süresi dolduğunda sıranın diğer oyuncuya geçtiğini bildirir. |
| `GAME_OVER` | Sunucu $\rightarrow$ İstemci | Kazanan sembolü (`X`, `O`) veya beraberlik (`TIE`) durumunu bildirir. |
| `ERROR` | Sunucu $\rightarrow$ İstemci | Sıra dışı veya dolu kareye yapılan geçersiz hamlelerde uyarı döner. |
| `EXIT` / `FULL` | Çift Yönlü | Oyuncu ayrıldığında veya sunucu kapasitesi (2 oyuncu) dolduğunda bilgi verir. |

---

## Yapılandırma

Farklı bir IP adresi veya port üzerinden oynamak isterseniz `server.py` ve `client.py` dosyalarının üst kısmındaki ağ sabitlerini güncelleyebilirsiniz:

```python
HOST = "127.0.0.1"  # Yerel ağda oynamak için sunucu makinenin yerel IP adresini girin
PORT = 5555
```
