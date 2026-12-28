# PSM password manager

[Türkçe](README.md)

Install Python with Tk on Windows and run `python -m pip install -r requirements.txt`. Start with `python demo.py` for temporary sample entries. Never use real passwords in the demo. Use Ctrl+K to search and Esc to return. The vault locks after five minutes of inactivity. Both the regular app and the demo use dark mode exclusively. Switch between Turkish and English in the top bar.

![Temporary sample vault](screenshot.png)


Run `python psm.py` to access a local vault. Windows stores the database under `%LOCALAPPDATA%\PSM\vault.db`. The demo executable has no personal vault option.

Run `python -m unittest discover -s tests -v` to test. Run `.\build.ps1 -Demo` for the sample-only Windows executable or `.\build.ps1` for the regular folder and portable builds. The packager includes ZIP-based Tcl/Tk 9 libraries when present.

## Demo screenshots

On Windows, optionally run `python -m pip install Pillow==12.2.0` followed by `python demo_screenshots.py`. Only the three temporary demo views are saved to `build/demo/`.

## License

Code and documentation are available under the [MIT License](LICENSE). Third-party components retain their own licenses.
