"""Interface strings: Turkish and English here, the other eight languages in locales/."""
from __future__ import annotations

LANGS = {"tr": "Türkçe", "en": "English", "az": "Azərbaycan türkcəsi", "de": "Deutsch", "fr": "Français",
         "es": "Español", "ru": "Русский", "ar": "العربية", "fa": "فارسی", "zh": "中文"}
RTL = {"ar", "fa"}
_lang = "tr"
_loc: dict[str, dict[str, str]] = {}


def _locale(lang: str) -> dict:
    """UI strings of a language other than Turkish and English (loaded on first use)."""
    if lang not in _loc:
        try:
            import importlib
            mod = importlib.import_module(f"{__package__}.locales.{lang}")
            _loc[lang] = {"S": getattr(mod, "S", {}), "K": getattr(mod, "K", {})}
        except ImportError:
            _loc[lang] = {"S": {}, "K": {}}
    return _loc[lang]

S: dict[str, tuple[str, str]] = {
    # ---- app / menus
    "app.tagline": ("Bir arabanın her parçasını görün, anlayın, tasarlayın.",
                    "See, understand and design every part of a car."),
    "m.file": ("&Dosya", "&File"), "m.edit": ("Dü&zen", "&Edit"), "m.view": ("&Görünüm", "&View"),
    "m.sim": ("&Simülasyon", "&Simulation"), "m.help": ("&Yardım", "&Help"),
    "a.new": ("Yeni tasarım", "New design"), "a.open": ("Aç…", "Open…"), "a.save": ("Kaydet", "Save"),
    "a.save_as": ("Farklı kaydet…", "Save as…"), "a.recent": ("Son açılanlar", "Recent"),
    "a.export_png": ("Görünümü PNG olarak dışa aktar…", "Export view as PNG…"),
    "a.export_report": ("Raporu dışa aktar (HTML)…", "Export report (HTML)…"),
    "a.export_json": ("Sonuçları dışa aktar (JSON)…", "Export results (JSON)…"),
    "a.quit": ("Çıkış", "Quit"), "a.undo": ("Geri al", "Undo"), "a.redo": ("Yinele", "Redo"),
    "a.reset_page": ("Bu bölümü önayara döndür", "Reset this section"),
    "a.settings": ("Ayarlar…", "Settings…"), "a.theme": ("Tema", "Theme"), "a.language": ("Dil", "Language"),
    "a.fullscreen": ("Tam ekran", "Full screen"), "a.reset_zoom": ("Yakınlaştırmayı sıfırla", "Reset zoom"),
    "a.inspector": ("Parametre panelini göster", "Show parameter panel"),
    "a.play": ("Oynat / Duraklat", "Play / Pause"), "a.step_f": ("Bir adım ileri", "Step forward"),
    "a.step_b": ("Bir adım geri", "Step back"), "a.speed": ("Hız", "Speed"),
    "a.simple": ("Basit anlatım", "Plain explanations"),
    "a.howto": ("Nasıl kullanılır", "How to use"), "a.update": ("Güncellemeleri denetle…", "Check for updates…"),
    "a.about": ("torquez hakkında", "About torquez"), "a.website": ("GitHub sayfası", "GitHub page"),
    "a.presets": ("Hazır araçlar", "Preset cars"),
    "a.compare": ("Karşılaştır", "Compare with"), "a.compare_file": ("Tasarım dosyasıyla…", "A design file…"),
    "a.compare_current": ("Şu anki hâliyle (sonraki değişikliklere karşı)", "Its current state (against later changes)"),
    "a.compare_off": ("Karşılaştırmayı kapat", "Stop comparing"),
    # ---- presets
    "preset.hatch": ("Hatchback 2.0 atmosferik", "Hatchback 2.0 naturally aspirated"),
    "preset.hot_hatch": ("Hot hatch 2.0 turbo, DCT", "Hot hatch 2.0 turbo, DCT"),
    "preset.inline6_sedan": ("Sedan 3.0 sıralı 6 turbo, arkadan itiş", "Sedan 3.0 inline-6 turbo, RWD"),
    "preset.muscle_v8": ("Coupé 5.0 V8, arkadan itiş", "Coupé 5.0 V8, RWD"),
    "preset.boxer_awd": ("Sedan 2.5 boxer turbo, 4x4", "Sedan 2.5 boxer turbo, AWD"),
    "preset.diesel_suv": ("SUV 2.0 dizel turbo, otomatik 4x4", "SUV 2.0 turbo diesel, automatic AWD"),
    "preset.roadster": ("Roadster 1.6, hafif, arkadan itiş", "Roadster 1.6, light, RWD"),
    # ---- modules
    "mod.overview": ("Genel bakış", "Overview"), "mod.engine": ("Motor", "Engine"),
    "mod.transmission": ("Debriyaj ve şanzıman", "Clutch & gearbox"),
    "mod.driveline": ("Diferansiyel ve çekiş", "Differential & drive"),
    "mod.body": ("Kaporta ve aerodinamik", "Body & aerodynamics"),
    "mod.suspension": ("Süspansiyon", "Suspension"), "mod.brakes": ("Frenler", "Brakes"),
    "mod.steering": ("Direksiyon", "Steering"), "mod.tyres": ("Lastikler", "Tyres"),
    "mod.performance": ("Test pisti", "Test track"), "mod.garage": ("3B garaj", "3D garage"),
    "modsub.overview": ("Tüm araç, ağırlık ve yerleşim", "Whole car, mass and layout"),
    "modsub.engine": ("Dört zamanlı çevrim, krank, supaplar", "Four-stroke cycle, crank, valves"),
    "modsub.transmission": ("Kavrama, dişliler, senkromeç", "Clutch, gears, synchros"),
    "modsub.driveline": ("Diferansiyel, LSD, 4x4", "Differential, LSD, AWD"),
    "modsub.body": ("Profil, sürükleme, bastırma", "Profile, drag, downforce"),
    "modsub.suspension": ("Geometri, yay, amortisör", "Geometry, springs, dampers"),
    "modsub.brakes": ("Hidrolik, disk, fren dengesi", "Hydraulics, discs, bias"),
    "modsub.steering": ("Kremayer, Ackermann", "Rack, Ackermann"),
    "modsub.tyres": ("Ölçü, tutunma, Pacejka", "Size, grip, Pacejka"),
    "modsub.performance": ("0-100, 402 m, son hız", "0-100, quarter mile, top speed"),
    "modsub.garage": ("Döndürülebilir 3B model", "Rotatable 3D model"),
    # ---- header stats
    "st.power": ("Güç", "Power"), "st.torque": ("Tork", "Torque"), "st.mass": ("Ağırlık", "Mass"),
    "st.ptw": ("Güç/ağırlık", "Power/weight"), "st.0100": ("0–100", "0–100"),
    "st.vmax": ("Son hız", "Top speed"), "st.quarter": ("402 m", "¼ mile"), "st.cda": ("Cd·A", "Cd·A"),
    "st.displacement": ("Silindir hacmi", "Displacement"),
    # ---- playback
    "pb.play": ("Oynat", "Play"), "pb.pause": ("Duraklat", "Pause"), "pb.step_f": ("İleri", "Step"),
    "pb.step_b": ("Geri", "Back"), "pb.speed": ("Hız", "Speed"), "pb.rpm": ("Devir", "RPM"),
    "pb.throttle": ("Gaz", "Throttle"), "pb.restart": ("Baştan", "Restart"),
    # ---- generic
    "g.click_hint": ("Bir parçaya tıklayın: ne olduğunu ve nasıl çalıştığını anlatır.",
                     "Click any part to see what it is and how it works."),
    "g.simple": ("Basit anlat", "Plain words"), "g.detailed": ("Ayrıntılı", "In detail"),
    "g.values": ("Şu anki değerler", "Live values"), "g.close": ("Kapat", "Close"),
    "g.goto": ("Parametreye git", "Go to parameter"), "g.parameters": ("Parametreler", "Parameters"),
    "g.explain": ("Açıklama", "Explanation"), "g.results": ("Sonuçlar", "Results"),
    "g.warning": ("Uyarı", "Warning"), "g.ok": ("Tamam", "OK"), "g.cancel": ("Vazgeç", "Cancel"),
    "g.untitled": ("adsız", "untitled"), "g.saved": ("Kaydedildi", "Saved"),
    "g.unsaved": ("Kaydedilmemiş değişiklikler var. Kaydedilsin mi?", "There are unsaved changes. Save them?"),
    "g.design_files": ("torquez tasarımı (*.torquez)", "torquez design (*.torquez)"),
    "g.add_gear": ("Vites ekle", "Add gear"), "g.remove_gear": ("Son vitesi sil", "Remove last gear"),
    "g.gear": ("vites", "gear"), "g.reverse": ("Geri", "Reverse"),
    "g.yes": ("Evet", "Yes"), "g.no": ("Hayır", "No"),
    "g.recalc": ("hesaplanıyor…", "computing…"),
    "g.loaded": ("Yüklendi: {0}", "Loaded: {0}"),
    # ---- settings
    "set.title": ("Ayarlar", "Settings"), "set.general": ("Genel", "General"),
    "set.appearance": ("Görünüm", "Appearance"), "set.units": ("Birimler", "Units"),
    "set.updates": ("Güncellemeler", "Updates"), "set.language": ("Arayüz dili", "Interface language"),
    "set.theme": ("Tema", "Theme"), "set.ui_font": ("Arayüz yazı tipi", "Interface font"),
    "set.mono_font": ("Rakam yazı tipi", "Figures font"), "set.font_size": ("Yazı boyutu", "Font size"),
    "set.power_unit": ("Güç birimi", "Power unit"), "set.check_updates": ("Açılışta güncellemeleri denetle",
                                                                          "Check for updates at start"),
    "set.fps": ("Animasyon kare hızı", "Animation frame rate"), "set.simple_default": (
        "Açıklamalar basit anlatımla açılsın", "Open explanations in plain words"),
    "set.antialias": ("Kenar yumuşatma", "Antialiasing"),
    "set.restart_note": ("Yazı tipi değişikliği hemen uygulanır.", "Font changes apply immediately."),
    "theme.workshop": ("Atölye (koyu)", "Workshop (dark)"), "theme.blueprint": ("Mavi çizim", "Blueprint"),
    "theme.drafting": ("Teknik resim (açık)", "Drafting (light)"), "theme.carbon": ("Karbon", "Carbon"),
    # ---- updates / about
    "up.checking": ("PyPI denetleniyor…", "Checking PyPI…"),
    "up.latest": ("En güncel sürümü kullanıyorsunuz ({0}).", "You are on the latest version ({0})."),
    "up.available": ("Yeni sürüm var: {0} (kurulu: {1}). Şimdi güncellensin mi?",
                     "A new version is available: {0} (installed: {1}). Update now?"),
    "up.failed": ("Güncelleme denetlenemedi: {0}", "Could not check for updates: {0}"),
    "up.done": ("Güncellendi. Yeni sürüm uygulamayı yeniden açınca çalışır.",
                "Updated. The new version runs after restarting the app."),
    "up.running": ("pip ile güncelleniyor…", "Updating with pip…"),
    "about.text": ("<b>torquez</b> {0}<br>Arabanın motorundan lastiğine kadar her parçasını "
                   "çalışırken gösteren, açıklayan ve tasarlatan eğitsel simülatör.<br><br>"
                   "© 2026 Bayram Kotan · MIT lisansı<br>github.com/bayramkotan/torquez",
                   "<b>torquez</b> {0}<br>An educational simulator that shows, explains and lets you "
                   "design every part of a car, from the engine to the tyres.<br><br>"
                   "© 2026 Bayram Kotan · MIT licence<br>github.com/bayramkotan/torquez"),
    "howto.text": (
        "<h3>torquez nasıl kullanılır</h3>"
        "<p><b>Soldaki bölümler</b> arabanın sistemleridir. Her bölümün ortasında o sistemin "
        "çalışan bir kesiti, altında grafikleri, sağında parametreleri vardır.</p>"
        "<p><b>Herhangi bir parçaya tıklayın:</b> ne olduğunu, nasıl çalıştığını ve şu anki "
        "değerlerini anlatan bir pencere açılır. “Basit anlat” düğmesi aynı şeyi gündelik dille söyler.</p>"
        "<p><b>Sağdaki parametreleri değiştirin:</b> çap, strok, dişli oranları, yay sertliği… "
        "Her değişiklik bütün arabayı yeniden hesaplar; üst şeritteki güç, 0–100 ve son hız anında güncellenir.</p>"
        "<p><b>Alttaki oynatma çubuğu</b> animasyonu oynatır, durdurur, adım adım ilerletir ve yavaşlatır. "
        "Kaydırıcıyla çevrimin istediğiniz anına gidebilirsiniz.</p>"
        "<p><b>Kesit görünümünde</b> fare tekerleği yakınlaştırır, sürüklemek kaydırır, çift tık sıfırlar. "
        "<b>3B garajda</b> sürükleyerek döndürün, tekerlekle yakınlaştırın.</p>"
        "<p>Tasarımlar <code>.torquez</code> dosyası olarak kaydedilir.</p>",
        "<h3>How to use torquez</h3>"
        "<p><b>The sections on the left</b> are the car's systems. Each shows a working cutaway in the "
        "middle, charts below and its parameters on the right.</p>"
        "<p><b>Click any part:</b> a window explains what it is, how it works and its live values. "
        "“Plain words” says the same in everyday language.</p>"
        "<p><b>Change parameters on the right:</b> bore, stroke, gear ratios, spring rates… Every change "
        "recomputes the whole car; power, 0–100 and top speed in the top strip update at once.</p>"
        "<p><b>The playback bar</b> plays, pauses, steps and slows the animation. The scrubber jumps to "
        "any moment of the cycle.</p>"
        "<p><b>In cutaways</b> the mouse wheel zooms, dragging pans, double-click resets. <b>In the 3D "
        "garage</b> drag to orbit and use the wheel to zoom.</p>"
        "<p>Designs are saved as <code>.torquez</code> files.</p>"),
    # ---- views / tabs
    "v.cutaway": ("Kesit", "Cutaway"), "v.block3d": ("3B blok", "3D block"),
    "v.multicyl": ("Tüm silindirler", "All cylinders"),
    "v.mesh": ("Dişli kavraması", "Gear mesh"), "v.profile": ("Yan profil", "Side profile"),
    "v.front": ("Önden", "Front"), "v.body3d": ("3B", "3D"), "v.geometry": ("Ön görünüş geometrisi", "Front-view geometry"),
    "v.quarter": ("Çeyrek araç", "Quarter car"), "v.hydraulics": ("Fren sistemi", "Brake system"),
    "v.layout": ("Çekiş düzeni", "Drive layout"), "v.diff": ("Diferansiyel", "Differential"),
    "v.dct": ("Çift kavrama", "Dual clutch"), "v.planetary": ("Planet dişli (otomatik)", "Planetary (automatic)"),
    "v.rear": ("Arka aks", "Rear axle"), "v.body_motion": ("Yatma ve yunuslama", "Roll and pitch"),
    "v.track": ("Düz pist", "Drag strip"), "v.braking": ("Fren testi", "Braking test"),
    "v.skidpad": ("Viraj çemberi", "Skidpad"), "v.lap": ("Pist turu", "Circuit lap"),
    "pl.low": ("kısa oran", "reduction"), "pl.direct": ("doğrudan", "direct drive"),
    "pl.overdrive": ("overdrive", "overdrive"), "pl.reverse": ("geri", "reverse"),
    "pl.sun": ("güneş dişli", "sun"), "pl.carrier": ("taşıyıcı", "carrier"), "pl.ring": ("çember dişli", "ring"),
    "pl.lock": ("hepsi kilitli", "all locked"), "pl.input": ("Giriş", "Input"), "pl.held": ("Tutulan", "Held"),
    "pl.output": ("Çıkış", "Output"),
    "c.pv": ("P–V diyagramı", "P–V diagram"), "c.ptheta": ("Silindir basıncı", "Cylinder pressure"),
    "c.valves": ("Supap zamanlaması", "Valve timing"), "c.curve": ("Tork ve güç", "Torque & power"),
    "c.cranktorque": ("Krank torku", "Crank torque"), "c.balance": ("Denge", "Balance"),
    "c.ve": ("Dolum ve verim", "Breathing & efficiency"),
    "c.gearchart": ("Vites–hız diyagramı", "Gear/speed chart"),
    "c.traction": ("Çekiş kuvveti", "Tractive force"), "c.geartable": ("Vites tablosu", "Gear table"),
    "c.split": ("Tork dağılımı", "Torque split"), "c.aero": ("Aerodinamik kuvvetler", "Aero forces"),
    "c.camber": ("Kamber eğrisi", "Camber curve"), "c.quarter": ("Çeyrek araç yanıtı", "Quarter-car response"),
    "c.stopping": ("Durma mesafesi", "Stopping distance"), "c.bias": ("Fren dengesi", "Brake bias"),
    "c.ackermann": ("Ackermann eğrisi", "Ackermann curve"), "c.long": ("Boyuna kuvvet", "Longitudinal force"),
    "c.lat": ("Yanal kuvvet", "Lateral force"), "c.speedtime": ("Hız–zaman", "Speed vs time"),
    "c.rpmtime": ("Devir–zaman", "RPM vs time"), "c.results": ("Ölçümler", "Measurements"),
    "c.loads": ("Aks yükleri", "Axle loads"), "c.bumpsteer": ("Tümsek direksiyonu (bump steer)", "Bump steer"),
    "c.brakerun": ("Frenleme hız–mesafe", "Braking speed vs distance"), "c.skid": ("Viraj çemberi", "Skidpad"),
    "c.laptime": ("Tur hızı", "Lap speed"), "c.compare": ("Karşılaştırma", "Comparison"),
    # ---- axis / units
    "ax.rpm": ("devir/dk", "rpm"), "ax.nm": ("Nm", "Nm"), "ax.kw": ("kW", "kW"), "ax.bar": ("bar", "bar"),
    "ax.deg": ("krank açısı °", "crank angle °"), "ax.vol": ("hacim cm³", "volume cm³"),
    "ax.mm": ("mm", "mm"), "ax.kmh": ("km/s", "km/h"), "ax.s": ("s", "s"), "ax.n": ("N", "N"),
    "ax.kn": ("kN", "kN"), "ax.travel": ("tekerlek yolu mm", "wheel travel mm"),
    "ax.slip": ("patinaj %", "slip %"), "ax.slipangle": ("kayma açısı °", "slip angle °"),
    "ax.m": ("m", "m"), "ax.pct": ("%", "%"), "ax.g": ("g", "g"),
    # ---- strokes
    "stroke.intake": ("EMME", "INTAKE"), "stroke.compression": ("SIKIŞTIRMA", "COMPRESSION"),
    "stroke.power": ("İŞ (GÜÇ)", "POWER"), "stroke.exhaust": ("EGZOZ", "EXHAUST"),
    # ---- results labels
    "r.0_60": ("0–96 km/s (60 mph)", "0–60 mph"), "r.0_100": ("0–100 km/s", "0–100 km/h"),
    "r.0_200": ("0–200 km/s", "0–200 km/h"), "r.80_120": ("80–120 km/s", "80–120 km/h"),
    "r.quarter": ("402 m (¼ mil)", "Quarter mile"), "r.km": ("1000 m", "1 km"),
    "r.vmax": ("Son hız", "Top speed"), "r.vmax_by": ("Sınırlayan", "Limited by"),
    "r.drag": ("hava direnci", "drag"), "r.redline": ("devir sınırı", "redline"),
    "r.stop": ("100–0 km/s fren", "100–0 km/h braking"), "r.skid": ("Viraj tutuşu (40 m)", "Skidpad (40 m)"),
    "r.skid200": ("200 km/s'te yanal g", "Lateral g at 200 km/h"), "r.roll": ("Gövde yatması", "Body roll"),
    "r.balance": ("Viraj karakteri", "Handling balance"), "r.understeer": ("önden kaçırır", "understeer"),
    "r.oversteer": ("arkadan kaçırır", "oversteer"), "r.neutral": ("nötr", "neutral"),
    "r.cruise90": ("90 km/s tüketim", "Consumption at 90 km/h"),
    "r.cruise120": ("120 km/s tüketim", "Consumption at 120 km/h"),
    "r.gear": ("Vites", "Gear"), "r.wheelspin": ("PATİNAJ", "WHEELSPIN"), "r.shift": ("VİTES", "SHIFT"),
    "r.run": ("Kalkış testini oynat", "Play launch run"),
    "r.knock": ("Vuruntu riski!", "Knock risk!"),
    # ---- parameter groups
    "pg.geometry": ("Silindir geometrisi", "Cylinder geometry"), "pg.layout": ("Yerleşim", "Layout"),
    "pg.combustion": ("Yanma ve yakıt", "Combustion & fuel"), "pg.valvetrain": ("Supap mekanizması", "Valvetrain"),
    "pg.induction": ("Emme ve aşırı doldurma", "Induction & boost"), "pg.moving": ("Hareketli kütleler", "Moving masses"),
    "pg.limits": ("Devir sınırları", "Speed limits"), "pg.clutch": ("Debriyaj", "Clutch"),
    "pg.gearbox": ("Şanzıman", "Gearbox"), "pg.ratios": ("Dişli oranları", "Gear ratios"),
    "pg.drive": ("Çekiş", "Drive"), "pg.diff": ("Diferansiyel", "Differential"),
    "pg.dimensions": ("Ölçüler", "Dimensions"), "pg.mass": ("Kütle", "Mass"),
    "pg.aero": ("Aerodinamik", "Aerodynamics"), "pg.wing": ("Arka kanat", "Rear wing"),
    "pg.springs": ("Yaylar ve amortisörler", "Springs & dampers"), "pg.arb": ("Viraj demirleri", "Anti-roll bars"),
    "pg.linkage": ("Bağlantı geometrisi", "Linkage geometry"), "pg.alignment": ("Rot ayarı", "Alignment"),
    "pg.discs": ("Diskler ve kaliperler", "Discs & calipers"), "pg.hydraulics": ("Hidrolik", "Hydraulics"),
    "pg.steering": ("Direksiyon", "Steering"), "pg.tyres": ("Lastikler", "Tyres"),
    "pg.demo": ("Gösteri", "Demo"),
    # ---- parameter labels
    "p.layout": ("Silindir dizilişi", "Cylinder layout"), "p.cylinders": ("Silindir sayısı", "Cylinders"),
    "p.bank_angle": ("V açısı", "V angle"), "p.bore": ("Silindir çapı", "Bore"), "p.stroke": ("Strok", "Stroke"),
    "p.rod_length": ("Biyel boyu", "Rod length"), "p.compression_ratio": ("Sıkıştırma oranı", "Compression ratio"),
    "p.fuel": ("Yakıt", "Fuel"), "p.octane": ("Oktan (RON)", "Octane (RON)"),
    "p.lambda_": ("Lambda (λ)", "Lambda (λ)"), "p.spark_advance": ("Ateşleme avansı", "Ignition advance"),
    "p.burn_duration": ("Yanma süresi", "Burn duration"), "p.valves_per_cylinder": ("Supap / silindir", "Valves / cylinder"),
    "p.intake_valve_diameter": ("Emme supabı çapı", "Intake valve dia."),
    "p.exhaust_valve_diameter": ("Egzoz supabı çapı", "Exhaust valve dia."),
    "p.intake_open": ("Emme açılır (ÜÖN önce)", "Intake opens (BTDC)"),
    "p.intake_close": ("Emme kapanır (AÖN sonra)", "Intake closes (ABDC)"),
    "p.exhaust_open": ("Egzoz açılır (AÖN önce)", "Exhaust opens (BBDC)"),
    "p.exhaust_close": ("Egzoz kapanır (ÜÖN sonra)", "Exhaust closes (ATDC)"),
    "p.intake_lift": ("Emme supap kalkışı", "Intake lift"), "p.exhaust_lift": ("Egzoz supap kalkışı", "Exhaust lift"),
    "p.intake_runner": ("Emme kanalı boyu", "Intake runner length"),
    "p.piston_mass": ("Piston kütlesi", "Piston mass"), "p.rod_mass": ("Biyel kütlesi", "Rod mass"),
    "p.redline": ("Kırmızı çizgi", "Redline"), "p.idle": ("Rölanti", "Idle"),
    "p.flywheel_inertia": ("Volan ataleti", "Flywheel inertia"),
    "p.kind": ("Tür", "Type"), "p.boost": ("Turbo basıncı", "Boost pressure"),
    "p.spool_start": ("Basınç başlar", "Boost onset"), "p.spool_full": ("Tam basınç", "Full boost"),
    "p.intercooler": ("Ara soğutucu etkinliği", "Intercooler effectiveness"),
    "p.ambient_temp": ("Dış sıcaklık", "Ambient temperature"), "p.ambient_pressure": ("Hava basıncı", "Air pressure"),
    "p.final_drive": ("Diferansiyel oranı", "Final drive"), "p.shift_rpm": ("Vites değiştirme devri", "Shift rpm"),
    "p.shift_time": ("Vites değiştirme süresi", "Shift time"), "p.launch_rpm": ("Kalkış devri", "Launch rpm"),
    "p.clutch_outer": ("Balata dış çapı", "Disc outer dia."), "p.clutch_inner": ("Balata iç çapı", "Disc inner dia."),
    "p.clutch_mu": ("Balata sürtünmesi", "Facing friction"), "p.clutch_clamp": ("Baskı kuvveti", "Clamp load"),
    "p.clutch_surfaces": ("Sürtünme yüzeyi", "Friction surfaces"), "p.converter_stall": ("Konvertör kilitlenme devri", "Converter stall"),
    "p.converter_ratio": ("Konvertör tork artışı", "Converter torque ratio"),
    "p.mesh_efficiency": ("Dişli verimi", "Mesh efficiency"), "p.reverse": ("Geri vites", "Reverse"),
    "p.drive": ("Çekiş düzeni", "Drive layout"), "p.awd_front_split": ("Öne giden tork", "Front torque share"),
    "p.differential": ("Diferansiyel türü", "Differential type"), "p.lsd_preload": ("LSD ön yükü", "LSD preload"),
    "p.lsd_ramp": ("LSD kilitlenme oranı", "LSD ramp"), "p.torsen_bias": ("Torsen dağılım oranı", "Torsen bias ratio"),
    "p.style": ("Gövde tipi", "Body style"), "p.material": ("Gövde malzemesi", "Body material"),
    "p.paint": ("Boya rengi", "Paint colour"),
    "e.orange": ("Turuncu", "Orange"), "e.red": ("Kırmızı", "Red"), "e.yellow": ("Sarı", "Yellow"), "e.green": ("Yeşil", "Green"),
    "e.blue": ("Mavi", "Blue"), "e.white": ("Beyaz", "White"), "e.silver": ("Gümüş", "Silver"), "e.graphite": ("Grafit", "Graphite"),
    "p.length": ("Uzunluk", "Length"), "p.width": ("Genişlik", "Width"), "p.height": ("Yükseklik", "Height"),
    "p.wheelbase": ("Dingil mesafesi", "Wheelbase"), "p.track_front": ("Ön iz genişliği", "Front track"),
    "p.track_rear": ("Arka iz genişliği", "Rear track"), "p.ground_clearance": ("Yerden yükseklik", "Ground clearance"),
    "p.front_overhang": ("Ön çıkıntı", "Front overhang"), "p.curb_mass": ("Boş ağırlık", "Curb mass"),
    "p.driver_mass": ("Sürücü", "Driver"), "p.front_weight": ("Öne düşen ağırlık", "Front weight share"),
    "p.cog_height": ("Ağırlık merkezi yüksekliği", "CoG height"),
    "p.cd": ("Sürükleme katsayısı (Cd)", "Drag coefficient (Cd)"), "p.frontal_area": ("Ön alan (0 = hesapla)", "Frontal area (0 = estimate)"),
    "p.cl_front": ("Ön kaldırma katsayısı", "Front lift coefficient"), "p.cl_rear": ("Arka kaldırma katsayısı", "Rear lift coefficient"),
    "p.wing": ("Arka kanat", "Rear wing"), "p.wing_angle": ("Kanat açısı", "Wing angle"), "p.wing_area": ("Kanat alanı", "Wing area"),
    "p.air_density": ("Hava yoğunluğu", "Air density"),
    "p.front_type": ("Ön süspansiyon", "Front suspension"), "p.rear_type": ("Arka süspansiyon", "Rear suspension"),
    "p.spring_front": ("Ön yay", "Front spring"), "p.spring_rear": ("Arka yay", "Rear spring"),
    "p.motion_ratio_front": ("Ön hareket oranı", "Front motion ratio"), "p.motion_ratio_rear": ("Arka hareket oranı", "Rear motion ratio"),
    "p.damper_front": ("Ön amortisör", "Front damper"), "p.damper_rear": ("Arka amortisör", "Rear damper"),
    "p.arb_front": ("Ön viraj demiri", "Front anti-roll bar"), "p.arb_rear": ("Arka viraj demiri", "Rear anti-roll bar"),
    "p.unsprung_front": ("Ön yaysız kütle", "Front unsprung mass"), "p.unsprung_rear": ("Arka yaysız kütle", "Rear unsprung mass"),
    "p.tyre_rate": ("Lastik dikey sertliği", "Tyre vertical rate"), "p.upper_arm": ("Üst salıncak", "Upper arm"),
    "p.lower_arm": ("Alt salıncak", "Lower arm"), "p.upright": ("Aks taşıyıcı boyu", "Upright length"),
    "p.static_camber": ("Kamber", "Camber"), "p.caster": ("Kaster", "Caster"), "p.toe_front": ("Ön toe", "Front toe"),
    "p.disc_front": ("Ön disk çapı", "Front disc dia."), "p.disc_rear": ("Arka disk çapı", "Rear disc dia."),
    "p.disc_thickness_front": ("Ön disk kalınlığı", "Front disc thickness"),
    "p.pistons_front": ("Ön kaliper pistonu", "Front caliper pistons"), "p.pistons_rear": ("Arka kaliper pistonu", "Rear caliper pistons"),
    "p.piston_dia_front": ("Ön piston çapı", "Front piston dia."), "p.piston_dia_rear": ("Arka piston çapı", "Rear piston dia."),
    "p.pad_mu": ("Balata sürtünmesi", "Pad friction"), "p.master_cylinder": ("Ana merkez çapı", "Master cylinder dia."),
    "p.pedal_ratio": ("Pedal kaldıraç oranı", "Pedal ratio"), "p.booster": ("Hidrovak kazancı", "Booster gain"),
    "p.bias_front": ("Öne giden fren", "Front brake bias"), "p.abs": ("ABS", "ABS"),
    "p.ratio": ("Direksiyon oranı", "Steering ratio"), "p.lock_to_lock": ("Kilitten kilide tur", "Lock-to-lock turns"),
    "p.ackermann": ("Ackermann oranı", "Ackermann"), "p.assist": ("Direksiyon desteği", "Power assist"),
    "p.front": ("Ön lastik ölçüsü", "Front tyre size"), "p.rear": ("Arka lastik ölçüsü", "Rear tyre size"),
    "p.compound": ("Hamur", "Compound"), "p.pressure": ("Lastik basıncı", "Tyre pressure"),
    "p.rolling_resistance": ("Yuvarlanma direnci", "Rolling resistance"),
    "p.name": ("Tasarım adı", "Design name"),
    "p.crank": ("Krank yapısı", "Crank type"), "p.vvt_intake": ("Emme VVT aralığı", "Intake VVT range"),
    "p.vvt_exhaust": ("Egzoz VVT aralığı", "Exhaust VVT range"),
    "p.exhaust_primary": ("Egzoz manifoldu boru boyu", "Header primary length"),
    "p.heat_model": ("Isı kaybı modeli", "Heat-loss model"), "p.wall_temp": ("Silindir duvar sıcaklığı", "Cylinder wall temperature"),
    "p.lag": ("Turbo gecikmesi", "Turbo lag"), "p.tie_rod_offset": ("Rot iç mafsal sapması", "Tie-rod pivot offset"),
    # ---- enum values
    "e.inline": ("Sıralı", "Inline"), "e.v": ("V", "V"), "e.boxer": ("Boxer (karşılıklı)", "Boxer (flat)"),
    "e.petrol": ("Benzin", "Petrol"), "e.e85": ("E85 etanol", "E85 ethanol"), "e.diesel": ("Dizel", "Diesel"),
    "e.na": ("Atmosferik", "Naturally aspirated"), "e.turbo": ("Turbo", "Turbo"), "e.supercharger": ("Kompresör", "Supercharger"),
    "e.manual": ("Manuel", "Manual"), "e.dct": ("Çift kavrama (DCT)", "Dual clutch (DCT)"),
    "e.automatic": ("Tork konvertörlü otomatik", "Torque-converter automatic"),
    "e.fwd": ("Önden çekiş", "Front-wheel drive"), "e.rwd": ("Arkadan itiş", "Rear-wheel drive"), "e.awd": ("Dört çeker", "All-wheel drive"),
    "e.open": ("Açık", "Open"), "e.lsd": ("Kavramalı LSD", "Clutch LSD"), "e.locked": ("Kilitli", "Locked"), "e.torsen": ("Torsen", "Torsen"),
    "e.sedan": ("Sedan", "Sedan"), "e.hatchback": ("Hatchback", "Hatchback"), "e.coupe": ("Coupé", "Coupé"),
    "e.suv": ("SUV", "SUV"), "e.pickup": ("Pikap", "Pickup"), "e.roadster": ("Roadster", "Roadster"),
    "e.steel": ("Çelik", "Steel"), "e.aluminium": ("Alüminyum", "Aluminium"), "e.carbon": ("Karbon fiber", "Carbon fibre"),
    "e.macpherson": ("MacPherson", "MacPherson"), "e.double_wishbone": ("Çift salıncak", "Double wishbone"),
    "e.multilink": ("Çok bağlantılı", "Multi-link"), "e.torsion_beam": ("Burulmalı kiriş", "Torsion beam"),
    "e.none": ("Yok", "None"), "e.hydraulic": ("Hidrolik", "Hydraulic"), "e.electric": ("Elektrikli", "Electric"),
    "e.eco": ("Ekonomi", "Eco"), "e.street": ("Yol", "Street"), "e.sport": ("Spor", "Sport"),
    "e.semi_slick": ("Yarı slick", "Semi-slick"), "e.winter": ("Kış", "Winter"),
    "e.bump": ("Tümsek", "Bump"), "e.pothole": ("Çukur", "Pothole"), "e.step": ("Basamak", "Step"),
    "e.washboard": ("Çamaşır tahtası yol", "Washboard"), "e.speed_hump": ("Hız kesici", "Speed hump"),
    "e.even": ("Eşit aralıklı (ayrık muylu / çapraz düzlem)", "Even fire (split pins / cross-plane)"),
    "e.shared_pin": ("Ortak muylu (tek-ateşli V6 / düz düzlem V8)", "Shared pins (odd-fire V6 / flat-plane V8)"),
    "e.woschni": ("Woschni (duvar ısı geçişi)", "Woschni (wall heat transfer)"), "e.simple": ("Basit (sabit oran)", "Simple (fixed share)"),
    "e.kw": ("kW", "kW"), "e.ps": ("PS (beygir)", "PS (metric hp)"), "e.hp": ("hp", "hp"),
    # ---- demo controls
    "d.gear": ("Takılı vites", "Selected gear"), "d.clutch": ("Debriyaj pedalı", "Clutch pedal"),
    "d.turn": ("Viraj yarıçapı", "Turn radius"), "d.grip_left": ("Sol tekerlek tutunması", "Left wheel grip"),
    "d.road": ("Yol", "Road"), "d.speed": ("Hız", "Speed"), "d.travel": ("Tekerlek yolu", "Wheel travel"),
    "d.pedal": ("Fren pedalı", "Brake pedal"), "d.wheel": ("Direksiyon açısı", "Steering wheel angle"),
    "d.load": ("Tekerlek yükü", "Wheel load"), "d.explode": ("Patlatılmış görünüm", "Exploded view"),
    "d.xray": ("Kaportayı saydam yap", "See-through body"), "d.show_engine": ("Motoru göster", "Show engine"),
    "d.front_axle": ("Ön aks", "Front axle"), "d.rear_axle": ("Arka aks", "Rear axle"),
    "d.axle": ("Aks", "Axle"),
    "d.g": ("İvme genliği", "Acceleration amplitude"),
    "d.auto_shift": ("Vitesleri sırayla değiştir", "Cycle through the gears"),
    "d.syncing": ("SENKROMEÇ hızları eşitliyor", "SYNCHRO matching speeds"),
    "d.preselected": ("hazır bekleyen", "pre-selected"),
}


def set_lang(lang: str) -> None:
    global _lang
    _lang = lang if lang in LANGS else "tr"
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            app.setLayoutDirection(Qt.LayoutDirection.RightToLeft if _lang in RTL else Qt.LayoutDirection.LeftToRight)
    except ImportError:
        pass


def lang() -> str:
    return _lang


def t(key: str, *args: object) -> str:
    pair = S.get(key)
    if pair is None:
        return key
    if _lang == "tr":
        s = pair[0]
    elif _lang == "en":
        s = pair[1]
    else:
        s = _locale(_lang)["S"].get(key, pair[1])
    return s.format(*args) if args else s


def knowledge_entry(pid: str) -> tuple[str, str, str] | None:
    """Explanation of a part in the current language when a locale file provides it."""
    if _lang in ("tr", "en"):
        return None
    return _locale(_lang)["K"].get(pid)


def is_rtl() -> bool:
    return _lang in RTL


def has(key: str) -> bool:
    return key in S
