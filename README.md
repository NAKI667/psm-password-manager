# PSM Parola Yöneticisi

[English](README.en.md)

Kişisel kasayı açmadan denemek için kurulumdan sonra `python demo.py` çalıştırın. Demo kayıtları geçicidir. Gerçek parola girmeyin. **Ctrl+K** ile arayın, **Esc** ile geri dönün. Kasa beş dakika kullanılmadığında kilitlenir. Normal sürüm ve demo her zaman koyu temada açılır. Üst çubuktan Türkçe ve İngilizce arasında geçiş yapabilirsiniz.

Yerel çalışan, tek ana parola ile açılan masaüstü parola yöneticisi.

![Geçici örnek kasada kayıt görünümü](screenshot.png)

## Öne çıkanlar

- İlk kullanımda yeni bir kasa oluşturur.
- Ana parolayı geri çözülebilir biçimde saklamaz.
- Kayıt ekleme, düzenleme, silme ve arama destekler.
- Parola üretici ve geçici panoya kopyalama akışı içerir.
- Verileri varsayılan olarak Windows `LOCALAPPDATA\PSM\vault.db` altında tutar.

## Geliştirici olarak çalıştırma

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python psm.py
```

## Testler

```powershell
python -m unittest discover -s tests -v
```

## Windows `.exe` üretimi

Yalnız örnek kasa için `.\build.ps1 -Demo` komutunu kullanın. Çıktı `dist\PSM-Demo.exe` dosyasıdır. Derleme betiği Windows'ta ZIP olarak bulunan Tcl/Tk 9 kitaplıklarını da pakete ekler.

```powershell
.\build.ps1
```

Bu komut iki çıktı üretir:

- Klasörlü sürüm: `dist\PSM\PSM.exe`
- Tek dosya taşınabilir sürüm: `dist\PSM-Portable.exe`

## Demo görselleri

Windows üzerinde isteğe bağlı olarak `python -m pip install Pillow==12.2.0` ardından `python demo_screenshots.py` çalıştırın. Araç yalnızca geçici örnek kasanın üç görünümünü `build/demo/` altına kaydeder.

## Lisans

Kod ve belgeler [MIT Lisansı](LICENSE) kapsamındadır. Üçüncü taraf bileşenlerin kendi lisansları geçerlidir.
